using System.Collections.Generic;
using System.Linq;
using NuclearOption.Effects;
using UnityEngine;
using UnityEngine.Rendering;

namespace StarFront;

/// <summary>
/// The roads of a launch complex that stands away from the map's own: laid out as they are round the one at Turowicz,
/// in the map's own road materials, following the ground. They are only seen, since the ground under them carries traffic.
/// </summary>
internal static class SiteRoads
{
    /// <summary>
    /// One kind of road, in metres: the map material, its width, how much wider it gets at its end, the part of the texture
    /// across it, and the length one texture covers.
    /// </summary>
    readonly struct Paving
    {
        internal readonly string Material;
        internal readonly float Width, Flare, Across, Length;
        internal Paving(string material, float width, float flare, float across, float length) => (Material, Width, Flare, Across, Length) = (material, width, flare, across, length);
    }

    static readonly Paving Concrete = new("runway1", 24, 0, 0.502f, 515), Asphalt = new("roads1", 9.9f, 0, 0.115f, 72), Junction = new("asphalt", 9.9f, 18, 0.155f, 64);

    /// <summary>The ramp's direction in the complex. The road plan below is in metres along it and to its left, from the rocket.</summary>
    static readonly Quaternion RampTurn = Quaternion.Euler(0, -30, 0);

    const float LoopEnd = -1060, LoopSide = -205;

    static readonly Vector2[] Loop = { new(-400, 107), new(188, 107), new(188, LoopSide), new(LoopEnd, LoopSide), new(LoopEnd, 107), new(-400, 107) };
    static readonly Vector2[] Ring = { new(-60, 293), new(504, 293), new(504, -293), new(-624, -293), new(-624, 293), new(-60, 293) };
    static readonly Vector2[] Service = { new(LoopEnd, -130), new(504, -130) };

    /// <summary>Where the approach road from Boscali's site meets the near edge of the road round Lahar Airbase, squarely.</summary>
    static readonly GlobalPosition LaharRoad = new(56942.7f, 0, 62148.6f);

    /// <summary>Where the approach road starts, just under the outer edge of the loop's far corner, and where it turns towards Lahar.</summary>
    static readonly Vector2 ApproachStart = new(LoopEnd, 84), ApproachTurn = new(LoopEnd, 227);

    /// <summary>The map's trees stand in clumps, which reach about this far from their middle, in metres.</summary>
    const float ClumpReach = 60;

    const float LongestApproach = 1500, Step = 3, SkirtDepth = 4, FlareLength = 15;
    const int CornerSegments = 10;

    /// <summary>How many steps either way the road's height is averaged over, so it bridges bumps that are too short to drive on.</summary>
    const int Smoothing = 12;

    internal static void Lay(Transform pad)
    {
        if (GameManager.IsHeadless)
        {
            return;
        }

        var laid = new List<GlobalPosition>();
        Road(pad, Concrete, Rounded(Loop, 60), 0.3f, laid);
        Road(pad, Asphalt, Rounded(Ring, 90), 0.4f, laid);
        Road(pad, Asphalt, Service, 0.45f, laid);
        Vector3 end = Quaternion.Inverse(RampTurn) * pad.InverseTransformPoint(LaharRoad.ToLocalPosition());
        var lahar = new Vector2(end.x, end.z);
        if (Vector2.Distance(ApproachTurn, lahar) < LongestApproach)
        {
            Vector2[] approach = Rounded(new[] { ApproachStart, ApproachTurn, lahar }, 80);
            Road(pad, Asphalt, approach, 0.25f, laid);
            Road(pad, Junction, new[] { lahar + FlareLength * (ApproachTurn - lahar).normalized, lahar }, 0.2f, laid);
        }

        ClearTrees(laid);
    }

    static Vector3 Ground(Vector2 plan) => RampTurn * new Vector3(plan.x, 0, plan.y);

    /// <summary>The path with a bend in place of each corner, starting and ending the given distance from it.</summary>
    static Vector2[] Rounded(Vector2[] path, float reach)
    {
        var points = new List<Vector2> { path[0] };
        for (int i = 1; i < path.Length - 1; i++)
        {
            Vector2 from = path[i] + reach * (path[i - 1] - path[i]).normalized, to = path[i] + reach * (path[i + 1] - path[i]).normalized;
            for (int s = 0; s <= CornerSegments; s++)
            {
                float part = (float)s / CornerSegments;
                points.Add(Vector2.Lerp(Vector2.Lerp(from, path[i], part), Vector2.Lerp(path[i], to, part), part));
            }
        }

        points.Add(path[^1]);
        return points.ToArray();
    }

    static void Road(Transform pad, Paving paving, Vector2[] path, float raise, List<GlobalPosition> laid)
    {
        Material? material = Resources.FindObjectsOfTypeAll<Material>().FirstOrDefault(found => found.name == paving.Material);
        if (material == null)
        {
            StarFrontPlugin.Log.LogWarning($"This map has no {paving.Material} material, so a road is left out.");
            return;
        }

        int across = Mathf.CeilToInt((paving.Width + paving.Flare) / Step) + 3;
        var vertices = new List<Vector3>();
        var texture = new List<Vector2>();
        var triangles = new List<int>();
        float travelled = 0;
        foreach ((Vector2 point, Vector2 direction, float length) in Steps(path))
        {
            travelled += length;
            var side = new Vector2(-direction.y, direction.x);
            float width = paving.Width + paving.Flare * Mathf.Pow(Mathf.Clamp01(1 - Vector2.Distance(point, path[^1]) / FlareLength), 2);
            for (int i = 0; i < across; i++)
            {
                float part = Mathf.Clamp01((i - 1f) / (across - 3));
                Vector3 spot = pad.TransformPoint(Ground(point + (0.5f - part) * width * side));
                if (Physics.Raycast(spot + 2000 * Vector3.up, Vector3.down, out RaycastHit hit, 4000, PhysicsLayers.StaticsMask))
                {
                    spot = hit.point;
                }

                vertices.Add(pad.InverseTransformPoint(spot));
                texture.Add(new Vector2(part * paving.Across, travelled / paving.Length));
            }
        }

        float[] ground = vertices.Select(vertex => vertex.y).ToArray();
        for (int i = 0; i < vertices.Count; i++)
        {
            int before = Mathf.Min(Smoothing, i / across), after = Mathf.Min(Smoothing, (vertices.Count - 1 - i) / across), reach = Mathf.Min(before, after);
            float smooth = Enumerable.Range(-reach, 2 * reach + 1).Average(row => ground[i + row * across]);
            bool skirt = i % across == 0 || i % across == across - 1;
            vertices[i] = new Vector3(vertices[i].x, Mathf.Max(ground[i], smooth) + (skirt ? raise - SkirtDepth : raise), vertices[i].z);
        }

        for (int row = 0; row + across < vertices.Count; row += across)
        {
            for (int i = row; i < row + across - 1; i++)
            {
                triangles.AddRange(new[] { i, i + across, i + 1, i + 1, i + across, i + across + 1 });
            }
        }

        var mesh = new Mesh { indexFormat = IndexFormat.UInt32 };
        mesh.SetVertices(vertices);
        mesh.SetUVs(0, texture);
        mesh.SetColors(Enumerable.Repeat(Color.white, vertices.Count).ToArray());
        mesh.SetTriangles(triangles, 0);
        mesh.RecalculateNormals();
        mesh.RecalculateTangents();
        var road = new GameObject("Road");
        road.transform.SetParent(pad, false);
        road.AddComponent<MeshFilter>().sharedMesh = mesh;
        var renderer = road.AddComponent<MeshRenderer>();
        renderer.sharedMaterial = material;
        laid.AddRange(vertices.Where((_, i) => i % across == across / 2).Select(vertex => pad.TransformPoint(vertex).ToGlobalPosition()));
        if (SceneSingleton<TerrainHeightMap>.i != null)
        {
            SceneSingleton<TerrainHeightMap>.i.RegisterObject(renderer);
        }
    }

    /// <summary>Drops the clumps of trees that stand on the roads out of sight.</summary>
    static void ClearTrees(List<GlobalPosition> laid)
    {
        foreach (TreeRenderer trees in Object.FindObjectsByType<TreeRenderer>(FindObjectsSortMode.None))
        {
            if (trees.treePositionBuffer == null)
            {
                continue;
            }

            var clumps = new Vector3[trees.treePositionBuffer.count];
            trees.treePositionBuffer.GetData(clumps);
            float west = laid.Min(spot => spot.x) - ClumpReach, east = laid.Max(spot => spot.x) + ClumpReach;
            float south = laid.Min(spot => spot.z) - ClumpReach, north = laid.Max(spot => spot.z) + ClumpReach;
            for (int i = 0; i < clumps.Length; i++)
            {
                Vector3 clump = clumps[i];
                if (clump.x > west && clump.x < east && clump.z > south && clump.z < north
                    && laid.Exists(spot => new Vector2(spot.x - clump.x, spot.z - clump.z).sqrMagnitude < ClumpReach * ClumpReach))
                {
                    clumps[i].y = -100000;
                }
            }

            trees.treePositionBuffer.SetData(clumps);
        }
    }

    /// <summary>Points along the path no more than a step apart, each with its direction and its distance from the one before.</summary>
    static IEnumerable<(Vector2 Point, Vector2 Direction, float Length)> Steps(Vector2[] path)
    {
        yield return (path[0], (path[1] - path[0]).normalized, 0);
        for (int i = 1; i < path.Length; i++)
        {
            Vector2 leg = path[i] - path[i - 1];
            int steps = Mathf.CeilToInt(leg.magnitude / Step);
            for (int s = 1; s <= steps; s++)
            {
                bool turning = s == steps && i + 1 < path.Length;
                Vector2 direction = turning ? (leg.normalized + (path[i + 1] - path[i]).normalized).normalized : leg.normalized;
                yield return (path[i - 1] + leg * s / steps, direction, leg.magnitude / steps);
            }
        }
    }
}
