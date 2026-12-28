using System.Linq;
using System.Reflection;
using BepInEx.Bootstrap;
using HarmonyLib;
using UnityEngine;

namespace StarFront;

/// <summary>
/// The two missiles this mod adds, each a copy of the stock Scimitar with its own flight. A jet carries the lofting missile
/// on the first pair of pylons that takes the heavy AShM-300 class, so two at most, and one antisatellite missile on
/// its back or under its belly.
/// </summary>
internal static class RaceWeapons
{
    const string StockMissile = "AAM4", StockMount = "AAM4_single", HeavyPylonMount = "AShM3_single";

    const float AsatLength = 6.5f, AsatWidth = 0.64f, AsatMass = 2000;

    static WeaponMount loft = null!, asat = null!;
    internal static WeaponMount Bifrost => loft;
    internal static WeaponMount Mjolnir => asat;
    static MissileDefinition loftMissile = null!, asatMissile = null!;

    public static void Register(Encyclopedia game)
    {
        if (loft == null)
        {
            MissileDefinition stock = game.missiles.Find(unit => unit.jsonKey == StockMissile);
            WeaponMount stockMount = game.weaponMounts.Find(mount => mount.jsonKey == StockMount);
            loftMissile = LoftMissile(stock);
            asatMissile = AsatMissile(stock);
            loft = Mount(stockMount, loftMissile, 4.40f, 0.36f);
            asat = Mount(stockMount, asatMissile, AsatLength, AsatWidth);
            asat.drag = 0.3f;
            asat.emptyDrag = 0.1f;
            asat.emptyMass = 0;
            asat.mass = AsatMass;
            var held = asat.prefab.GetComponentInChildren<MountedMissile>(true);
            Object.DestroyImmediate(held.transform.parent.GetComponent<MeshRenderer>());
            held.railLength = 2;
            held.transform.position = asat.prefab.transform.position;
            foreach (AircraftDefinition jet in game.aircraft)
            {
                RegisterMounts(jet);
            }
        }

        RaceUnits.AddMissing(game.missiles, loftMissile, asatMissile);
        RaceUnits.AddMissing(game.weaponMounts, loft, asat);
    }

    static void RegisterMounts(AircraftDefinition jet)
    {
        CentreCarrier.Register(jet, asat);
        var sets = jet.unitPrefab.GetComponent<Aircraft>().weaponManager.hardpointSets;
        HardpointSet? heavy = jet.unitPrefab.name == CentreCarrier.Eclipse
            ? sets.FirstOrDefault(set => set.name == "Wing Glove Pylons")
            : sets.FirstOrDefault(set => set.weaponOptions.Any(option => option != null && option.jsonKey == HeavyPylonMount));
        if (heavy != null)
        {
            RaceUnits.AddMissing(heavy.weaponOptions, loft);
        }
    }

    /// <summary>Blueprinter adds aircraft after the game's encyclopedia has loaded.</summary>
    [HarmonyPatch]
    static class BlueprinterMounts
    {
        static readonly MethodInfo? ApplyAllOps = Chainloader.PluginInfos["com.nikkorap.blueprinter"].Instance.GetType().Assembly
            .GetType("Blueprinter.PatchRunner")?.GetMethod("ApplyAllOps", new[] { typeof(Encyclopedia) });

        static bool Prepare()
        {
            if (ApplyAllOps != null) return true;
            StarFrontPlugin.Log.LogWarning("Blueprinter's aircraft registration method was not found. Star Front weapons are available on stock aircraft only.");
            return false;
        }

        static MethodBase TargetMethod() => ApplyAllOps!;

        static void Postfix(Encyclopedia __0)
        {
            foreach (AircraftDefinition jet in __0.aircraft)
            {
                if (jet.unitPrefab.name is CentreCarrier.Eclipse or CentreCarrier.StrikeRaptor or CentreCarrier.Ternion)
                {
                    RegisterMounts(jet);
                }
            }
        }
    }

    /// <summary>Climbs high on a long burn to reach very far, and turns too slowly for anything that can dodge.</summary>
    static MissileDefinition LoftMissile(MissileDefinition stock)
    {
        MissileDefinition unit = Weapon(stock, "SF_LoftMissile", "AAM-44 Bifrost", "AAM-44", 4.40f, 0.36f, 600, 14,
            "Long-range missile for climbing rockets and large, slow aircraft. After a short boost it gains speed as the air thins. It turns slowly. Above 65,000 ft small thrusters help it steer. Fire from ahead of the rocket, within 50 km and with at least 90 seconds to orbit. It can't reach a satellite.");
        Missile missile = unit.unitPrefab.GetComponent<Missile>();
        missile.mass = 600;
        missile.blastYield = 80;
        missile.finArea = 2;
        missile.gLimit = 9;
        missile.maxTurnRate = 5;
        missile.motors[0].thrust = 60000;
        missile.motors[0].burnTime = 5;
        missile.motors[0].fuelMass = 75;
        missile.motors[1].thrust = 12000;
        missile.motors[1].burnTime = 55;
        missile.motors[1].fuelMass = 85;
        missile.motors[1].topSpeed = 1180;
        ShowWholeBurn(missile);
        missile.info.targetRequirements.minRange = 8000;
        missile.info.targetRequirements.maxRange = 50000;
        missile.info.effectiveness = new RoleIdentity { antiAir = 0.2f };
        var seeker = unit.unitPrefab.GetComponent<ARHSeeker>();
        seeker.loftAmount = 0.3f;
        seeker.terminalRange = 20000;
        seeker.radarParameters.maxRange = 22000;
        seeker.jinkEvasion.amount = 0;
        // The stock seeker steers for where it first locked on for two seconds. Near orbit there is no time left to correct that.
        seeker.homingLockDelay = 0;
        unit.unitPrefab.AddComponent<ThinAirThrusters>().missile = missile;
        return unit;
    }

    static MissileDefinition AsatMissile(MissileDefinition stock)
    {
        MissileDefinition unit = Weapon(stock, "SF_AsatMissile", "ASM-9A Mjolnir", "ASM-9A", AsatLength, AsatWidth, AsatMass, 18,
            "One per jet. Targets only climbing rockets and satellites. Wait for OPTIMAL or the missile will fall short. A nearby rocket needs no loft. For a satellite, build speed and climb towards it. The Ifrit and F-22E carry it on top in place of the Ifrit's inner pylons or the F-22E's outer pair. Underneath, it replaces the Revoker's wing pylons, the Eclipse's main bays or both weapon bays on the FS-3 Ternion.");
        GameObject prefab = unit.unitPrefab;
        Object.DestroyImmediate(prefab.GetComponent<ARHSeeker>());
        prefab.AddComponent<AsatSeeker>().missile = prefab.GetComponent<Missile>();
        Missile missile = prefab.GetComponent<Missile>();
        const float heavier = AsatMass / 700;
        missile.mass = AsatMass;
        missile.finArea = 0.05f * heavier;
        missile.torque = 0;
        missile.motors[0].thrust = 75000 * heavier;
        missile.motors[0].burnTime = 14;
        missile.motors[0].fuelMass = 200 * heavier;
        missile.motors[1].thrust = 9000 * heavier;
        missile.motors[1].burnTime = 35;
        missile.motors[1].fuelMass = 60 * heavier;
        missile.motors[1].topSpeed = 3000;
        ShowWholeBurn(missile);
        missile.info.targetRequirements.minRange = 5000;
        missile.info.targetRequirements.maxRange = CentreCarrier.SatelliteRange;
        missile.info.targetRequirements.minAlignment = 60;
        missile.info.effectiveness = default;
        return unit;
    }

    /// <summary>The game works out a range from a missile's motors and drag, which comes to thousands of kilometres above the air.</summary>
    [HarmonyPatch(typeof(Missile), nameof(Missile.CalcRange))]
    static class MissileRange
    {
        static void Postfix(Missile __instance, ref float __result, ref float noEscapeDistance)
        {
            if (__instance.info == asat.info) __result = CentreCarrier.SightRange;
            else if (__instance.info == loft.info) __result = Mathf.Min(__result, loft.info.targetRequirements.maxRange);
            else return;
            noEscapeDistance = Mathf.Min(noEscapeDistance, __result);
        }
    }

    /// <summary>The stock flames and smoke are timed to the stock motors, whose boost lasts 3 seconds. Anything shorter only marks the ignition.</summary>
    static void ShowWholeBurn(Missile missile)
    {
        const float stockBoost = 3;
        foreach (Missile.Motor motor in missile.motors)
        {
            foreach (ParticleSystem exhaust in motor.particleSystems.SelectMany(system => system.GetComponentsInChildren<ParticleSystem>(true)))
            {
                ParticleSystem.MainModule main = exhaust.main;
                if (main.duration >= stockBoost)
                {
                    main.duration = motor.burnTime;
                }
            }

            foreach (TrailEmitter smoke in motor.trailEmitters)
            {
                smoke.emitLifetime = motor.burnTime;
            }
        }
    }

    static MissileDefinition Weapon(MissileDefinition stock, string key, string name, string code, float length, float width, float mass, float value, string description)
    {
        MissileDefinition unit = RaceUnits.CopyMissile(stock, key, name, code, new Vector3(width, width, length));
        unit.mass = mass;
        unit.value = value;
        unit.description = description;
        GameObject prefab = unit.unitPrefab;
        WeaponInfo info = prefab.GetComponent<Missile>().info;
        info.shortName = code;
        info.description = description;
        info.weaponIcon = WeaponIcon(code);
        var hitBox = prefab.AddComponent<CapsuleCollider>();
        hitBox.direction = 2;
        hitBox.radius = width / 2;
        hitBox.height = length;
        AddShape(prefab, key, length, width);
        return unit;
    }

    static Sprite WeaponIcon(string code)
    {
        using var stream = typeof(RaceWeapons).Assembly.GetManifestResourceStream(code + ".png")!;
        using var buffer = new System.IO.MemoryStream();
        stream.CopyTo(buffer);
        var texture = new Texture2D(2, 2) { name = code, wrapMode = TextureWrapMode.Clamp };
        texture.LoadImage(buffer.ToArray(), markNonReadable: true);
        var sprite = Sprite.Create(texture, new Rect(0, 0, texture.width, texture.height), new Vector2(0.5f, 0.5f), 50);
        sprite.name = code;
        return sprite;
    }

    static WeaponMount Mount(WeaponMount stock, MissileDefinition missile, float length, float width)
    {
        WeaponMount mount = Object.Instantiate(stock);
        mount.name = mount.jsonKey = missile.jsonKey + "_single";
        mount.hideFlags = HideFlags.DontUnloadUnusedAsset;
        mount.prefab = Object.Instantiate(stock.prefab, RaceUnits.shelf, false);
        mount.prefab.name = mount.jsonKey;
        mount.info = missile.unitPrefab.GetComponent<Missile>().info;
        mount.drag *= 2;
        var held = mount.prefab.GetComponentInChildren<MountedMissile>(true);
        held.info = mount.info;
        Object.DestroyImmediate(held.GetComponent<MeshRenderer>());
        AddShape(held.gameObject, missile.jsonKey, length, width);
        return mount;
    }

    static void AddShape(GameObject holder, string model, float length, float width)
    {
        Transform shape = RaceUnits.Shape(RaceUnits.Model(holder, model, Quaternion.identity), PrimitiveType.Cylinder, Vector3.zero, new Vector3(width, length / 2, width), Color.white);
        shape.localRotation = Quaternion.Euler(90, 0, 0);
    }
}
