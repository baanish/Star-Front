using System.Collections.Generic;
using System.Linq;
using HarmonyLib;
using Mirage;
using UnityEngine;

namespace StarFront;

/// <summary>
/// The units this mod adds. Each is a copy of a stock unit made while the game builds its unit list, with its own key,
/// hit box, model and behaviour, so every peer has the same units without any game file being shipped.
/// </summary>
[HarmonyPatch(typeof(Encyclopedia), "AfterLoad", new System.Type[0])]
internal static class RaceUnits
{
    public const string StockRocketKey = "orbitalRocket1", PadKey = "SF_LaunchPad";

    /// <summary>The stock rocket's core and its engine bells, in metres. One bell is in the middle, six stand round it, and each of the three boosters has one.</summary>
    const float RocketRadius = 4.5f, CoreBells = 2.79f, BoosterBells = 5.72f;

    /// <summary>
    /// The stock missile's flame and smoke at a size where a flame leaves a bell as wide as it. Their streaks are drawn
    /// back from where they start, so they start this many metres under the bells to keep clear of the rocket.
    /// </summary>
    const float FlameScale = 4, FlameGap = 9, SmokeScale = 4, SmokeGap = 50;

    /// <summary>The share of the stock motor's light kept, so the base of the rocket isn't lit as if it were burning.</summary>
    const float LightShare = 0.2f;

    /// <summary>Under this blast yield the game's point defences leave a missile without a target alone.</summary>
    const float IgnoredByPointDefence = 300f;

    /// <summary>A climbing rocket is a thin tank of fuel, so any one air-to-air missile that hits it is enough.</summary>
    const float RocketArmor = 5f;

    /// <summary>One impactor's blast in kilograms: enough to level the hangar it lands on, and conventional.</summary>
    const float ImpactorYield = 1500f;

    /// <summary>More than any blast or shell does, so only the antisatellite missile's own hit counts against a satellite.</summary>
    const float SatelliteArmor = 1e8f;

    /// <summary>Anything above 1 shows up on every radar out to twice its listed range, which is as far as the game lets a radar look.</summary>
    const float SatelliteRadarSize = 100;

    /// <summary>Out of every weapon's class, so the AI never spends a missile on a satellite.</summary>
    const float SatelliteArmorTier = 1000;

    /// <summary>The game draws a burning missile's visible range from its thrust: this gives 60 km.</summary>
    const float ShownThrust = 2_000_000f;

    static readonly int BaseColor = Shader.PropertyToID("_BaseColor");

    /// <summary>An inactive parent, so nothing on a prefab built under it wakes up.</summary>
    internal static Transform shelf = null!;

    public static BuildingDefinition Pad = null!, PadRocket = null!;
    public static MissileDefinition Rocket = null!, EyeballMk3 = null!, StrikeSatellite = null!, Impactor = null!;

    static void Prefix(Encyclopedia __instance)
    {
        if (shelf == null)
        {
            var holder = new GameObject("StarFrontPrefabs");
            holder.SetActive(false);
            Object.DontDestroyOnLoad(holder);
            shelf = holder.transform;
            Create(__instance);
        }

        AddMissing(__instance.buildings, Pad, PadRocket);
        AddMissing(__instance.missiles, Rocket, EyeballMk3, StrikeSatellite, Impactor);
        RaceWeapons.Register(__instance);
    }

    [HarmonyPatch(typeof(EncyclopediaBrowser), nameof(EncyclopediaBrowser.SelectMissiles))]
    static class HideMissionObjects
    {
        static void Postfix(EncyclopediaBrowser __instance)
        {
            __instance.browseList.RemoveAll(unit => unit == Rocket || unit == EyeballMk3 || unit == StrikeSatellite || unit == Impactor);
        }
    }

    internal static void AddMissing<T>(List<T> list, params T[] added)
    {
        foreach (T unit in added)
        {
            if (!list.Contains(unit))
            {
                list.Add(unit);
            }
        }
    }

    static void Create(Encyclopedia game)
    {
        BuildingDefinition stockRocket = game.buildings.Find(unit => unit.jsonKey == StockRocketKey);
        MissileDefinition stockMissile = game.missiles.Find(unit => unit.jsonKey == "ballisticMissile1");

        Bounds shape = stockRocket.unitPrefab.GetComponent<MeshFilter>().sharedMesh.bounds;
        Pad = Copy(stockRocket, PadKey, "Launch Pad", "PAD", shape.size);
        RemoveShape(Pad.unitPrefab);
        Object.DestroyImmediate(Pad.unitPrefab.GetComponent<UnitPart>());
        Pad.unitPrefab.GetComponent<Building>().hideOnMap = true;
        Pad.unitPrefab.AddComponent<LaunchPad>();

        PadRocket = Copy(stockRocket, "SF_PadRocket", stockRocket.unitName, stockRocket.code, shape.size);

        Rocket = Spacecraft(stockMissile, "SF_Rocket", stockRocket.unitName, stockRocket.code, new Vector3(shape.size.x, shape.size.z, shape.size.y));
        Rocket.unitPrefab.AddComponent<OrbitalAscent>().missile = Rocket.unitPrefab.GetComponent<Missile>();
        AddRocketBody(Rocket.unitPrefab, stockRocket.unitPrefab, shape);
        Missile rocket = Rocket.unitPrefab.GetComponent<Missile>();
        rocket.armorProperties.pierceArmor = rocket.armorProperties.blastArmor = RocketArmor;
        rocket.armorProperties.pierceTolerance = rocket.armorProperties.blastTolerance = 0.1f;
        Missile.Motor motor = rocket.motors[0];
        motor.thrust = ShownThrust;
        motor.topSpeed = 0;
        motor.burnTime = 10000;
        motor.fuelMass = 1;
        float bells = -shape.min.y;
        MoveExhaust(Rocket.unitPrefab, "FireParticles", bells + FlameGap, FlameScale);
        MoveExhaust(Rocket.unitPrefab, "smokeParticles", bells + SmokeGap, SmokeScale);
        rocket.GetComponentInChildren<Light>(true).intensity *= LightShare;
        Transform flame = rocket.transform.Find("FireParticles");
        for (int i = 0; i < 9; i++)
        {
            Transform copy = Object.Instantiate(flame, rocket.transform, false);
            copy.localPosition += Quaternion.Euler(0, 0, i < 6 ? 60 * i : 120 * i) * ((i < 6 ? CoreBells : BoosterBells) * Vector3.right);
            motor.particleSystems = motor.particleSystems.Append(copy.GetComponent<ParticleSystem>()).ToArray();
        }

        foreach (ParticleSystem exhaust in motor.particleSystems)
        {
            ParticleSystem.MainModule main = exhaust.main;
            main.loop = true;
        }

        EyeballMk3 = Satellite(stockMissile, "SF_EyeballMk3", "Eyeball MkIII - Heimdall", "HEIMDALL", new Vector3(24.5f, 4, 10), new Color(0.75f, 0.7f, 0.4f));
        StrikeSatellite = Satellite(stockMissile, "SF_StrikeSatellite", "Gungnir", "GUNGNIR", new Vector3(8, 9, 1.9f), new Color(0.35f, 0.35f, 0.4f));

        Impactor = Spacecraft(stockMissile, "SF_Impactor", "Gungnir Rod", "ROD", new Vector3(0.58f, 0.58f, 8));
        GameObject impactor = Impactor.unitPrefab;
        impactor.AddComponent<ImpactorFall>().missile = impactor.GetComponent<Missile>();
        impactor.GetComponent<Missile>().blastYield = ImpactorYield;
        impactor.GetComponent<Missile>().impactFuseDelay = 0;
        impactor.AddComponent<CapsuleCollider>().radius = 0.29f;
        impactor.GetComponent<CapsuleCollider>().height = 8;
        impactor.GetComponent<CapsuleCollider>().direction = 2;
        MoveExhaust(impactor, "FireParticles", 4, 1);
        MoveExhaust(impactor, "smokeParticles", 4, 1);
        Shape(Model(impactor, "SF_Impactor", Quaternion.identity), PrimitiveType.Cube, Vector3.zero, new Vector3(0.38f, 0.38f, 8), new Color(0.25f, 0.2f, 0.2f));
    }

    /// <summary>Puts the stock motor's flame or smoke at the tail of a longer or shorter body.</summary>
    static void MoveExhaust(GameObject prefab, string exhaust, float tail, float scale)
    {
        Transform effect = prefab.transform.Find(exhaust);
        effect.localPosition = tail * Vector3.back;
        effect.localScale *= scale;
    }

    static MissileDefinition Satellite(MissileDefinition stock, string key, string name, string code, Vector3 size, Color color)
    {
        MissileDefinition satellite = Spacecraft(stock, key, name, code, size);
        satellite.radarSize = SatelliteRadarSize;
        satellite.armorTier = SatelliteArmorTier;
        GameObject prefab = satellite.unitPrefab;
        ArmorProperties armor = prefab.GetComponent<Missile>().armorProperties;
        armor.pierceArmor = armor.blastArmor = armor.fireArmor = SatelliteArmor;
        prefab.AddComponent<SatelliteOrbit>().missile = prefab.GetComponent<Missile>();
        prefab.GetComponent<Missile>().motors = new Missile.Motor[0];
        prefab.AddComponent<BoxCollider>().size = size;
        Shape(Model(prefab, key, Quaternion.identity), PrimitiveType.Cube, Vector3.zero, size, color);
        return satellite;
    }

    static T Copy<T>(T stock, string key, string name, string code, Vector3 size) where T : UnitDefinition
    {
        T unit = Object.Instantiate(stock);
        unit.name = unit.jsonKey = key;
        unit.unitName = name;
        unit.code = code;
        unit.width = size.x;
        unit.height = size.y;
        unit.length = size.z;
        unit.hideFlags = HideFlags.DontUnloadUnusedAsset;
        unit.unitPrefab = Object.Instantiate(stock.unitPrefab, shelf, false);
        unit.unitPrefab.name = key;
        unit.unitPrefab.GetComponent<Unit>().definition = unit;
        unit.unitPrefab.GetComponent<NetworkIdentity>().PrefabHash = key.GetStableHashCode();
        return unit;
    }

    static void RemoveShape(GameObject prefab)
    {
        foreach (MeshRenderer renderer in prefab.GetComponentsInChildren<MeshRenderer>(true))
        {
            Object.DestroyImmediate(renderer);
        }

        foreach (Collider collider in prefab.GetComponentsInChildren<Collider>(true))
        {
            Object.DestroyImmediate(collider);
        }
    }

    /// <summary>A copy that a component on it flies along a set path, in place of a seeker and fins.</summary>
    static MissileDefinition Spacecraft(MissileDefinition stock, string key, string name, string code, Vector3 size)
    {
        MissileDefinition unit = CopyMissile(stock, key, name, code, size);
        Object.DestroyImmediate(unit.unitPrefab.GetComponent<MissileSeeker>());
        Missile missile = unit.unitPrefab.GetComponent<Missile>();
        missile.blastYield = IgnoredByPointDefence;
        missile.finArea = 0;
        missile.torque = 0;
        unit.unitPrefab.AddComponent<CameraRelease>();
        return unit;
    }

    internal static MissileDefinition CopyMissile(MissileDefinition stock, string key, string name, string code, Vector3 size)
    {
        MissileDefinition unit = Copy(stock, key, name, code, size);
        RemoveShape(unit.unitPrefab);
        Missile missile = unit.unitPrefab.GetComponent<Missile>();
        missile.info = Object.Instantiate(missile.info);
        missile.info.name = key;
        missile.info.weaponName = missile.info.shortName = name;
        missile.info.weaponPrefab = unit.unitPrefab;
        missile.info.hideFlags = HideFlags.DontUnloadUnusedAsset;
        return unit;
    }

    /// <summary>The stock rocket's own mesh and materials, laid nose forward. Its hit box passes through the launch tower's arms.</summary>
    static void AddRocketBody(GameObject prefab, GameObject stock, Bounds shape)
    {
        var body = new GameObject("Body");
        body.transform.SetParent(prefab.transform, false);
        body.transform.localRotation = Quaternion.Euler(90, 0, 0);
        body.AddComponent<MeshFilter>().sharedMesh = stock.GetComponent<MeshFilter>().sharedMesh;
        body.AddComponent<MeshRenderer>().sharedMaterials = stock.GetComponent<MeshRenderer>().sharedMaterials;
        var hitBox = prefab.AddComponent<CapsuleCollider>();
        hitBox.direction = 2;
        hitBox.radius = RocketRadius;
        hitBox.height = shape.size.y;
        hitBox.center = shape.center.y * Vector3.forward;
        hitBox.excludeLayers = PhysicsLayers.StaticsMask;
    }

    /// <summary>Where a unit's model goes: the content pack's own, or the placeholder shapes under the returned object.</summary>
    internal static Transform Model(GameObject prefab, string model, Quaternion rotation)
    {
        var mount = new GameObject("Model");
        mount.transform.SetParent(prefab.transform, false);
        mount.transform.localRotation = rotation;
        var placeholder = new GameObject("Placeholder");
        placeholder.transform.SetParent(mount.transform, false);
        var slot = prefab.AddComponent<ArtSlot>();
        slot.Model = model;
        slot.Placeholder = placeholder;
        return placeholder.transform;
    }

    internal static Transform Shape(Transform parent, PrimitiveType type, Vector3 position, Vector3 scale, Color color)
    {
        GameObject shape = GameObject.CreatePrimitive(type);
        Object.DestroyImmediate(shape.GetComponent<Collider>());
        shape.transform.SetParent(parent, false);
        shape.transform.localPosition = position;
        shape.transform.localScale = scale;
        var material = new Material(Shader.Find("Universal Render Pipeline/Lit")) { hideFlags = HideFlags.DontUnloadUnusedAsset };
        material.SetColor(BaseColor, color);
        shape.GetComponent<MeshRenderer>().sharedMaterial = material;
        return shape.transform;
    }
}
