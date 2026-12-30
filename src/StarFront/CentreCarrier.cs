using System;
using System.Collections.Generic;
using System.Linq;
using System.Runtime.CompilerServices;
using HarmonyLib;
using NuclearOption.PhysicalHUD;
using NuclearOption.SavedMission;
using UnityEngine;

namespace StarFront;

/// <summary>
/// Carries one antisatellite missile on a jet's centreline, even when the selected station is a pair of wing pylons.
/// </summary>
static class CentreCarrier
{
    internal const string Eclipse = "Aryx_Interceptor1";
    internal const string StrikeRaptor = "Aryx_KingRaptor";
    internal const string Ternion = "P_Trisurface1";

    const string IfritVariant = "JP_KR";

    static readonly (string Pylons, Vector3 Middle, MountedMissile.RailDirection Push, float PushSpeed, float Weight) IfritBack =
        ("Inner Wing Pylons", new Vector3(0, 1.27f, -0.8f), MountedMissile.RailDirection.Up, 8, 250);

    /// <summary>
    /// Where each jet takes it, by prefab: the pylons' name, the missile's middle from the jet's origin in metres, which way
    /// it is pushed clear and at how many metres a second, and the carrier's weight in kilograms, which stays on the jet after the launch.
    /// </summary>
    static readonly Dictionary<string, (string Pylons, Vector3 Middle, MountedMissile.RailDirection Push, float PushSpeed, float Weight)> Places = new()
    {
        ["Multirole1"] = IfritBack,
        ["JP_KR67_B"] = IfritBack,
        ["JP_KR67_NGAD"] = IfritBack,
        ["JP_KR67_U"] = IfritBack,
        ["JP_KR67_X2"] = IfritBack,
        ["JP_KR67_Z"] = IfritBack,
        ["JP_KR67_EKT"] = IfritBack,
        ["JP_KRB67_A"] = IfritBack with { Pylons = "Wing Pylons 1 (Inner)" },
        ["JP_KRB67_B"] = IfritBack with { Pylons = "Wing Pylons 1 (Inner)" },
        ["Fighter1"] = ("Wing Pylons", new Vector3(0, -1.5f, 1.85f), MountedMissile.RailDirection.Down, 4, 120),
        [Eclipse] = ("Centreline Pylon", new Vector3(0, -1.234f, 0.15f), MountedMissile.RailDirection.Down, 4, 120),
        [StrikeRaptor] = ("Outer Wing Pylons", new Vector3(0, 1.57f, -2.52f), MountedMissile.RailDirection.Up, 8, 250),
        [Ternion] = ("Combined Weapon Bay", new Vector3(0, -1.296f, -1.5f), MountedMissile.RailDirection.Down, 4, 120),
    };

    /// <summary>The carrier on each jet that has one, for as long as the jet lasts.</summary>
    static readonly ConditionalWeakTable<HardpointSet, Carrier> Carriers = new();

    sealed class Carrier
    {
        public Hardpoint Point = null!;
        public float Weight;
    }

    static WeaponMount mount = null!;

    internal static void Register(AircraftDefinition jet, WeaponMount carried)
    {
        mount = carried;
        if (Places.TryGetValue(jet.unitPrefab.name, out var place) &&
            jet.unitPrefab.GetComponent<Aircraft>().weaponManager.hardpointSets.FirstOrDefault(set => set.name == place.Pylons) is { } station)
        {
            RaceUnits.AddMissing(station.weaponOptions, carried);
        }
    }

    /// <summary>A jet that another mod copies from a listed one inherits its weapon list, and may repeat it on more pylons.</summary>
    static bool Takes(HardpointSet set)
    {
        Unit? jet = set.hardpoints.Count == 0 || set.hardpoints[0].part == null ? null : set.hardpoints[0].part.parentUnit;
        return jet != null && Places.TryGetValue(jet.definition.unitPrefab.name, out var place) && set.name == place.Pylons;
    }

    [HarmonyPatch(typeof(WeaponChecker), nameof(WeaponChecker.GetAvailableWeaponsNonAlloc))]
    static class Offer
    {
        static void Postfix(HardpointSet hardpointSet, List<WeaponMount> outAvailable)
        {
            if (outAvailable.Contains(mount) && !Takes(hardpointSet)) outAvailable.Remove(mount);
        }
    }

    [HarmonyPatch(typeof(WeaponChecker), nameof(WeaponChecker.MountAllowedHardpoint))]
    static class Allow
    {
        static void Postfix(WeaponMount mount, HardpointSet hardpointSet, ref bool __result)
        {
            if (__result && mount == CentreCarrier.mount) __result = Takes(hardpointSet);
        }
    }

    static bool Holds(HardpointSet set) => set.mount.MountType != MountType.Empty && set.mount.WeaponMount == mount;

    [HarmonyPatch(typeof(HardpointSet), nameof(HardpointSet.SpawnMounts))]
    static class Load
    {
        static bool Prefix(HardpointSet __instance, Aircraft aircraft, Loadout.Mount mount)
        {
            if (mount.MountType == MountType.Empty || mount.WeaponMount != CentreCarrier.mount)
            {
                return true;
            }

            // The rail has no speed until it is set below, so on a stock pylon the missile would never leave.
            if (!Places.TryGetValue(aircraft.definition.unitPrefab.name, out var place) || __instance.name != place.Pylons)
            {
                return false;
            }

            __instance.mount = mount;
            UnitPart part = aircraft.GetComponent<UnitPart>();
            Transform spot = new GameObject("CentreCarrier").transform;
            spot.SetParent(part.transform, false);
            spot.SetPositionAndRotation(aircraft.transform.TransformPoint(place.Middle), aircraft.transform.rotation);
            var carrier = new Hardpoint
            {
                transform = spot,
                part = part,
                bayDoors = Array.Empty<BayDoor>(),
                BuiltInWeapons = Array.Empty<Weapon>(),
                BuiltInTurrets = Array.Empty<Turret>(),
            };
            Carriers.AddOrUpdate(__instance, new Carrier { Point = carrier, Weight = place.Weight });
            GameObject carried = carrier.SpawnMount(aircraft, mount, __instance);
            if (carried != null)
            {
                carrier.ModifyMass(place.Weight);
                var held = carried.GetComponentInChildren<MountedMissile>(true);
                held.railDirection = place.Push;
                held.railSpeed = place.PushSpeed;
                var frame = new GameObject("Carrier");
                frame.SetActive(false);
                frame.transform.SetParent(carried.transform, false);
                string jet = aircraft.definition.unitPrefab.name;
                bool useRevokerBeam = jet is Eclipse or Ternion;
                RaceUnits.Model(frame, "SF_AsatCarrier_" + (useRevokerBeam ? "Fighter1" : jet.StartsWith(IfritVariant) ? "Multirole1" : jet),
                    useRevokerBeam ? Quaternion.Euler(0.8f, 0, 0) : Quaternion.identity);
                frame.SetActive(true);
            }

            return false;
        }
    }

    [HarmonyPatch(typeof(HardpointSet), nameof(HardpointSet.RemoveMounts))]
    static class Unload
    {
        static void Prefix(HardpointSet __instance)
        {
            if (Carriers.TryGetValue(__instance, out Carrier carrier) && Carriers.Remove(__instance) && carrier.Point.transform != null)
            {
                carrier.Point.ModifyMass(-carrier.Weight);
                carrier.Point.RemoveMount();
                UnityEngine.Object.Destroy(carrier.Point.transform.gameObject);
            }
        }
    }

    static bool Selected(WeaponManager weapons) =>
        weapons.currentWeaponStation is { Ammo: > 0 } station && station.WeaponInfo == mount.info;

    static Unit? FirstTarget(WeaponManager weapons)
    {
        List<Unit> targets = weapons.GetTargetList();
        return targets.Count == 0 ? null : targets[0];
    }

    [HarmonyPatch(typeof(WeaponManager), nameof(WeaponManager.Fire))]
    static class HoldFire
    {
        static float expires;

        static bool Prefix(WeaponManager __instance)
        {
            if (!Selected(__instance) || AsatSeeker.Hits(FirstTarget(__instance))) return true;

            if (Time.time >= expires && GameManager.GetLocalAircraft(out Aircraft flown) && flown == __instance.aircraft)
            {
                expires = Time.time + 3;
                SceneSingleton<AircraftActionsReport>.i.ReportText("ASM-9A: select a satellite or a climbing rocket", 3);
            }
            return false;
        }
    }

    const string Optimal = "OPTIMAL";
    const string OutsideCone = "TARGET OUT OF SEEKER CONE";
    static readonly string OutsideConeHint = OutsideCone.Replace(" SEEKER", "\nSEEKER");
    internal const float SatelliteRange = 120000;
    static Aircraft? sightJet;
    static Unit? sightTarget;
    static int sightFrame;
    static GlobalPosition sightAim;

    static float Range(Unit? target) => target is Missile { seeker: OrbitalAscent } ? 60000 : SatelliteRange;

    internal static float SightRange => GameManager.GetLocalAircraft(out Aircraft jet)
        ? Range(FirstTarget(jet.weaponManager)) : SatelliteRange;

    static string Cue(Aircraft jet, Unit target, GlobalPosition position, bool remote = false)
    {
        bool satellite = ((Missile)target).seeker is SatelliteOrbit;
        GlobalPosition from = jet.GlobalPosition();
        Vector3 offset = position - from;
        float angle = remote ? 5 : 0;
        if (satellite && from.y < 60000 * 0.3048f - (remote ? 300 : 0)) return "CLIMB";
        if (satellite && jet.transform.forward.y < Mathf.Sin((20 - angle) * Mathf.Deg2Rad)) return "NOSE UP";
        if (Vector3.Angle(offset, jet.transform.forward) > (satellite ? 15 : 35) + angle) return OutsideCone;
        float range = offset.magnitude;
        if (range < mount.info.targetRequirements.minRange - (remote ? 1500 : 0)) return "TOO CLOSE";
        if (range > Range(target) + (remote ? 1500 : 0)) return "CLOSE IN";
        if (!satellite || target.definition == RaceUnits.StrikeSatellite)
        {
            foreach (LaunchPad pad in LaunchPad.All)
            {
                if (pad.Side != target.NetworkHQ) continue;
                float left = pad.State.StageEnds - LaunchPad.Now - (satellite ? OrbitalStrike.FallSeconds : 0);
                if (left < 12 + range / 1300 - (remote ? 2 : 0)) return "TOO LATE";
            }
        }
        return Optimal;
    }

    internal static bool CanFire(Aircraft jet, Unit target, GlobalPosition fix) => Cue(jet, target, fix) == Optimal;

    static string Sight(Aircraft jet, Unit target)
    {
        GlobalPosition position = default;
        string cue = jet.NetworkHQ.IsTargetBeingTracked(target) && jet.NetworkHQ.TryGetKnownPosition(target, out position)
            ? Cue(jet, target, position) : "NO TRACK";
        sightJet = jet;
        sightTarget = target;
        sightFrame = Time.frameCount;
        sightAim = cue == Optimal ? position : default;
        return cue;
    }

    [HarmonyPatch(typeof(WeaponStation), nameof(WeaponStation.LaunchMount))]
    static class Launch
    {
        static bool Prefix(WeaponStation __instance, Unit owner, ref Unit target, ref GlobalPosition aimpoint)
        {
            if (__instance.WeaponInfo != mount.info || owner is not Aircraft jet) return true;
            if (!jet.IsServer && jet.remoteSim) return true;
            if (!AsatSeeker.Hits(target)) return false;

            // The rail ignores the stock aimpoint. Send the sighted position only for an optimal shot.
            if (jet.LocalSim)
            {
                if (sightJet != jet || sightTarget != target || sightFrame < Time.frameCount - 1) Sight(jet, target);
                aimpoint = sightAim;
            }

            // Decide before the rail delay. Allow for motion between the last client and server samples.
            if (jet.IsServer && (aimpoint == default || (jet.remoteSim &&
                ((aimpoint - target.GlobalPosition()).sqrMagnitude > 1500 * 1500 || Cue(jet, target, aimpoint, true) != Optimal))))
            {
                target = null!;
            }
            return true;
        }
    }

    static bool ShowCue(Aircraft jet, TMPro.TMP_Text hint)
    {
        Unit? target = FirstTarget(jet.weaponManager);
        bool ready = AsatSeeker.Hits(target);
        string cue = ready ? Sight(jet, target!) : "NO LOCK";
        hint.text = cue == OutsideCone ? OutsideConeHint : cue;
        hint.enabled = true;
        return ready;
    }

    [HarmonyPatch(typeof(HUDMissileState), nameof(HUDMissileState.DisplayText))]
    static class FlatSight
    {
        static void Postfix(HUDMissileState __instance)
        {
            if (!__instance.hidden && Selected(__instance.aircraft.weaponManager))
            {
                __instance.allRequirementsMet = ShowCue(__instance.aircraft, __instance.hint);
                __instance.noShoot.enabled = !__instance.allRequirementsMet;
            }
        }
    }

    [HarmonyPatch(typeof(PhysicalHUDMissileState), nameof(PhysicalHUDMissileState.DisplayText))]
    static class CockpitSight
    {
        static void Postfix(PhysicalHUDMissileState __instance, Aircraft aircraft)
        {
            if (!__instance.hidden && Selected(aircraft.weaponManager))
            {
                __instance.allRequirementsMet = ShowCue(aircraft, __instance.hint);
                __instance.noShoot.enabled = !__instance.allRequirementsMet;
            }
        }
    }

    /// <summary>The game counts a mount's price once for each pylon.</summary>
    [HarmonyPatch(typeof(WeaponChecker), nameof(WeaponChecker.GetMountCost))]
    static class Price
    {
        static void Postfix(WeaponMount mount, HardpointSet hardpointSet, ref float __result)
        {
            if (mount == CentreCarrier.mount)
            {
                __result /= hardpointSet.hardpoints.Count;
            }
        }
    }

    [HarmonyPatch(typeof(WeaponChecker), nameof(WeaponChecker.GetLoadoutFullValue))]
    static class RearmPrice
    {
        static void Postfix(WeaponManager weaponManager, ref float __result)
        {
            foreach (HardpointSet set in weaponManager.hardpointSets.Where(Holds))
            {
                __result -= (set.hardpoints.Count - 1) * mount.info.costPerRound;
            }
        }
    }
}
