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
/// Carries the antisatellite missile on a jet's centreline. It is an option of one pair of wing pylons, so it takes both of
/// them, and what they carry rules it out. The game would put one on each pylon: this puts a single one on the jet itself.
/// </summary>
static class CentreCarrier
{
    /// <summary>
    /// Where each jet takes it, by prefab: the pylons' name, the missile's middle from the jet's origin in metres, which way
    /// it is pushed clear and at how many metres a second, the most g it gets clear of the jet at, and the carrier's weight
    /// in kilograms, which stays on the jet after the launch.
    /// </summary>
    static readonly Dictionary<string, (string Pylons, Vector3 Middle, MountedMissile.RailDirection Push, float PushSpeed, float MostG, float Weight)> Places = new()
    {
        ["Multirole1"] = ("Inner Wing Pylons", new Vector3(0, 1.27f, -0.8f), MountedMissile.RailDirection.Up, 8, 5, 250),
        ["Fighter1"] = ("Wing Pylons", new Vector3(0, -1.5f, 1.85f), MountedMissile.RailDirection.Down, 4, float.PositiveInfinity, 120),
    };

    /// <summary>
    /// The least height above the sea in feet, and the least degrees of nose above the horizon, a jet can launch it from,
    /// and the most degrees the target may be off the nose, because the seeker is on from launch and gets no help from the jet. A pilot has to zoom past where the engines go out, which leaves
    /// the jet slow and exposed, and has only that moment to line up.
    /// </summary>
    internal const float LeastFeet = 60000, LeastNose = 20, MostOffTarget = 15;

    const float LeastHeight = LeastFeet * 0.3048f;

    /// <summary>The carrier on each jet that has one, for as long as the jet lasts.</summary>
    static readonly ConditionalWeakTable<HardpointSet, Carrier> Carriers = new();

    sealed class Carrier
    {
        public Hardpoint Point = null!;
        public float Weight;
    }

    static WeaponMount mount = null!;

    internal static void Register(IEnumerable<AircraftDefinition> jets, WeaponMount carried)
    {
        mount = carried;
        foreach (AircraftDefinition jet in jets)
        {
            if (Places.TryGetValue(jet.unitPrefab.name, out var place))
            {
                jet.unitPrefab.GetComponent<Aircraft>().weaponManager.hardpointSets.First(set => set.name == place.Pylons).weaponOptions.Add(carried);
            }
        }
    }

    static bool Holds(HardpointSet set) => set.mount.MountType != MountType.Empty && set.mount.WeaponMount == mount;

    [HarmonyPatch(typeof(HardpointSet), nameof(HardpointSet.SpawnMounts))]
    static class Load
    {
        static bool Prefix(HardpointSet __instance, Aircraft aircraft, Loadout.Mount mount)
        {
            if (mount.MountType == MountType.Empty || mount.WeaponMount != CentreCarrier.mount || !Places.TryGetValue(aircraft.definition.unitPrefab.name, out var place))
            {
                return true;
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
                RaceUnits.Model(frame, "SF_AsatCarrier_" + aircraft.definition.unitPrefab.name, Quaternion.identity);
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

    /// <summary>
    /// Refuses a launch that would waste the only missile: at anything but a satellite or a climbing rocket, from too low, with the
    /// nose too level or without pointing at the target. In a hard pull a jet would also fly up into a missile on its back before the motor takes it clear.
    /// </summary>
    [HarmonyPatch(typeof(WeaponManager), nameof(WeaponManager.Fire))]
    static class HoldFire
    {
        static bool Prefix(WeaponManager __instance)
        {
            if (MayLaunch(__instance))
            {
                return true;
            }

            if (GameManager.GetLocalAircraft(out Aircraft flown) && flown == __instance.aircraft)
            {
                SceneSingleton<AircraftActionsReport>.i.ReportText($"{mount.info.shortName} held: {string.Join(", ", Needed(__instance.aircraft))}", 3);
            }

            return false;
        }

        /// <summary>Whether the weapon a jet has selected may launch now. The sights ask this every time they draw.</summary>
        internal static bool MayLaunch(WeaponManager weapons) => weapons.currentWeaponStation?.WeaponInfo != mount.info || !Needed(weapons.aircraft).Any();

        /// <summary>What a jet still has to do before its antisatellite missile will launch.</summary>
        static IEnumerable<string> Needed(Aircraft aircraft)
        {
            // The game launches it at the first of the selected targets.
            Unit? target = aircraft.weaponManager.GetTargetList().FirstOrDefault();
            if (!AsatSeeker.Hits(target))
            {
                yield return "select a satellite or a climbing rocket";
            }
            else if (Vector3.Angle(target!.transform.position - aircraft.transform.position, aircraft.transform.forward) > MostOffTarget)
            {
                yield return $"point at the target, within {MostOffTarget:F0} degrees";
            }

            if (aircraft.GlobalPosition().y < LeastHeight)
            {
                yield return $"climb above {UnitConverter.AltitudeReading(LeastHeight)}";
            }

            if (Mathf.Asin(aircraft.transform.forward.y) * Mathf.Rad2Deg < LeastNose)
            {
                yield return $"raise the nose above {LeastNose:F0} degrees";
            }

            if (Places.TryGetValue(aircraft.definition.unitPrefab.name, out var place) && Vector3.Dot(aircraft.pilots[0].GetAccel() + Vector3.up, aircraft.transform.up) > place.MostG)
            {
                yield return $"ease below {place.MostG:F0} g";
            }
        }
    }

    /// <summary>The game's own sights know nothing of the launch rule. They say HOLD in place of SHOOT while it isn't met.</summary>
    [HarmonyPatch(typeof(HUDMissileState), nameof(HUDMissileState.DisplayText))]
    static class HoldOnFlatSight
    {
        static void Postfix(HUDMissileState __instance)
        {
            if (__instance.allRequirementsMet && !__instance.hidden && !HoldFire.MayLaunch(__instance.aircraft.weaponManager))
            {
                __instance.allRequirementsMet = false;
                __instance.hint.text = "HOLD";
                __instance.hint.enabled = __instance.noShoot.enabled = true;
            }
        }
    }

    [HarmonyPatch(typeof(PhysicalHUDMissileState), nameof(PhysicalHUDMissileState.DisplayText))]
    static class HoldOnCockpitSight
    {
        static void Postfix(PhysicalHUDMissileState __instance, Aircraft aircraft)
        {
            if (__instance.allRequirementsMet && !__instance.hidden && !HoldFire.MayLaunch(aircraft.weaponManager))
            {
                __instance.allRequirementsMet = false;
                __instance.hint.text = "HOLD";
                __instance.hint.enabled = __instance.noShoot.enabled = true;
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
