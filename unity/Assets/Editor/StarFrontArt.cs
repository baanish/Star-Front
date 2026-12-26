// Turns the exported models into the visual prefabs named in docs/ART.md and packs them with Blueprinter.
//
//   Unity -batchmode -quit -projectPath unity -executeMethod StarFrontArt.Build -artOut <folder> -artVersion <1.2.3>

using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Blueprinter;
using UnityEditor;
using UnityEngine;

public static class StarFrontArt
{
    const string Mod = "starfront-art";
    const string Folder = "Assets/Blueprinter/Mods/" + Mod;
    const float Tolerance = 0.02f;

    [Serializable] class Child { public string name; public float[] position; }
    [Serializable] class Surface { public string name, wrap; public bool normal; }
    [Serializable] class Model { public string name; public int triangles; public float[] min, max; public Surface[] materials; public Child[] children; }
    [Serializable] class Record { public Model[] models; }

    public static void Build()
    {
        var output = Path.GetFullPath(Argument("-artOut"));
        var version = Argument("-artVersion");
        Directory.CreateDirectory(output);
        MakePrefabs();
        ModBuilder.Build(Mod, Mod, version, output);
        var built = Path.Combine(output, $"{Mod}_{version}.nobp");
        if (!File.Exists(built))
            throw new InvalidOperationException($"Blueprinter wrote no {built}");
        Debug.Log($"[art] built {built} ({new FileInfo(built).Length} bytes)");
    }

    static void MakePrefabs()
    {
        var record = JsonUtility.FromJson<Record>(File.ReadAllText(Folder + "/Models/models.json"));
        foreach (var model in record.models)
        {
            var path = $"{Folder}/Models/{model.name}_model.fbx";
            var importer = (ModelImporter)AssetImporter.GetAtPath(path);
            importer.importAnimation = importer.importCameras = importer.importLights = false;
            importer.animationType = ModelImporterAnimationType.None;
            importer.addCollider = false;
            importer.isReadable = false;
            importer.importNormals = ModelImporterNormals.Import;
            importer.importTangents = ModelImporterTangents.CalculateMikk;
            foreach (var surface in model.materials)
                importer.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), surface.name), MakeMaterial(surface));
            importer.SaveAndReimport();

            var instance = UnityEngine.Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(path));
            instance.name = model.name;
            Check(instance, model);
            PrefabUtility.SaveAsPrefabAsset(instance, $"{Folder}/{model.name}.prefab");
            UnityEngine.Object.DestroyImmediate(instance);
        }
        AssetDatabase.SaveAssets();
    }

    static Material MakeMaterial(Surface surface)
    {
        var path = $"{Folder}/Materials/{surface.name}.mat";
        var material = AssetDatabase.LoadAssetAtPath<Material>(path);
        if (material == null)
        {
            Directory.CreateDirectory(Folder + "/Materials");
            material = new Material(Shader.Find("Universal Render Pipeline/Lit"));
            AssetDatabase.CreateAsset(material, path);
        }
        material.SetTexture("_BaseMap", ImportMap(surface, "color"));
        material.SetTexture("_MetallicGlossMap", ImportMap(surface, "mask"));
        material.SetFloat("_Smoothness", 1f);
        material.EnableKeyword("_METALLICSPECGLOSSMAP");
        if (surface.normal)
        {
            material.SetTexture("_BumpMap", ImportMap(surface, "normal"));
            material.EnableKeyword("_NORMALMAP");
        }
        EditorUtility.SetDirty(material);
        return material;
    }

    static Texture2D ImportMap(Surface surface, string kind)
    {
        var path = $"{Folder}/Models/{surface.name}_{kind}.png";
        var importer = (TextureImporter)AssetImporter.GetAtPath(path);
        var palette = surface.name.EndsWith("_plain");
        importer.textureType = kind == "normal" ? TextureImporterType.NormalMap : TextureImporterType.Default;
        importer.sRGBTexture = kind == "color";
        importer.alphaIsTransparency = false;
        importer.wrapMode = (TextureWrapMode)Enum.Parse(typeof(TextureWrapMode), surface.wrap);
        importer.maxTextureSize = 4096;
        importer.anisoLevel = 8;
        // Palette swatches would bleed into each other in smaller mips and in compressed blocks.
        importer.mipmapEnabled = !palette;
        importer.textureCompression = palette ? TextureImporterCompression.Uncompressed : TextureImporterCompression.CompressedHQ;
        importer.SaveAndReimport();
        return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
    }

    static void Check(GameObject instance, Model model)
    {
        var renderers = instance.GetComponentsInChildren<MeshRenderer>(true);
        var bounds = renderers[0].bounds;
        foreach (var renderer in renderers)
        {
            bounds.Encapsulate(renderer.bounds);
            if (renderer.sharedMaterials.Any(m => m == null || !m.name.StartsWith("SF_")))
                throw new InvalidOperationException($"{model.name}/{renderer.name} has an unmapped material");
        }
        Near(model.name + " min", bounds.min, model.min);
        Near(model.name + " max", bounds.max, model.max);
        foreach (var child in model.children)
        {
            var found = instance.transform.Find(child.name);
            if (found == null)
                throw new InvalidOperationException($"{model.name} has no child {child.name}");
            Near($"{model.name}/{child.name}", found.position, child.position);
        }
        var triangles = instance.GetComponentsInChildren<MeshFilter>(true).Sum(f => (int)f.sharedMesh.triangles.LongLength / 3);
        if (triangles != model.triangles)
            throw new InvalidOperationException($"{model.name} has {triangles} triangles, exported {model.triangles}");
        Debug.Log($"[art] {model.name}: {bounds.size.x:F2} x {bounds.size.y:F2} x {bounds.size.z:F2} m, {triangles} triangles");
    }

    static void Near(string what, Vector3 actual, float[] expected)
    {
        var wanted = new Vector3(expected[0], expected[1], expected[2]);
        if ((actual - wanted).magnitude > Tolerance)
            throw new InvalidOperationException($"{what} is at {actual:F3}, exported {wanted:F3}");
    }

    static string Argument(string name)
    {
        var args = Environment.GetCommandLineArgs();
        var at = Array.IndexOf(args, name);
        return at >= 0 && at + 1 < args.Length ? args[at + 1] : throw new ArgumentException($"pass {name} <value>");
    }
}
