using System.Collections.Generic;
using System.Linq;
using HarmonyLib;
using NuclearOption.SavedMission;
using UnityEngine;

namespace StarFront;

[HarmonyPatch]
internal sealed class LaunchIntercept
{
    const int PatrolKm = 60;
    const float FiringRange = 46000;
    const float DefenderOpeningRange = 22000;
    readonly FactionHQ launcher;
    readonly GlobalPosition patrol;
    readonly int degrees;
    readonly SatelliteClimb? climb;
    Loadout? attack, defense;
    Aircraft? interceptor;
    internal Unit? Rocket;

    LaunchIntercept(LaunchPad pad, SatelliteClimb? climb)
    {
        launcher = pad.Side!;
        this.climb = climb;
        if (climb != null)
        {
            patrol = climb.Insertion.x < 0
                ? new GlobalPosition(-47000, 150, -48000)
                : new GlobalPosition(54000, 150, 50000);
            return;
        }
        GlobalPosition start = pad.transform.GlobalPosition();
        Vector3 inward = new Vector3(-start.x, 0, -start.z).normalized;
        Vector3 bearing = Quaternion.Euler(0, -50, 0) * inward;
        patrol = start + PatrolKm * 1000 * bearing;
        degrees = Mathf.RoundToInt(Quaternion.LookRotation(bearing).eulerAngles.y) % 360;
    }

    internal static LaunchIntercept? Scramble(LaunchPad pad, bool firstLaunch, SatelliteClimb? climb = null)
    {
        foreach (FactionHQ side in FactionRegistry.GetAllHQs())
        {
            if (side == pad.Side) continue;
            PracticeMission? practice = PracticeMission.Current;
            if (practice != null && (!firstLaunch || !practice.PlayerDefends(pad.Side!, side))) return null;
            var order = new LaunchIntercept(pad, climb);
            order.attack = order.Send(side);
            if (climb != null) order.defense = order.Send(order.launcher);
            if (order.attack == null && order.defense == null) return null;
            if (practice == null && order.attack != null && (climb == null || order.defense != null))
                order.launcher.onDiscoverUnit += order.Contact;
            return order;
        }
        return null;
    }

    internal void StopListening() => launcher.onDiscoverUnit -= Contact;

    void Contact(PersistentID id)
    {
        if (!id.TryGetUnit(out var unit) || unit is not Aircraft jet || jet.disabled || jet.Networkloadout != attack) return;
        StopListening();
        interceptor = jet;
        if (climb == null) defense = Send(launcher);
    }

    Loadout? Send(FactionHQ side)
    {
        bool defending = side == launcher;
        bool satellite = !defending && climb != null;
        string task = $"{LaunchPad.Now:F2} {side.faction.factionName} {(defending ? "defend" : "intercept")}{(climb != null ? " satellite" : "")}";
        if (side.AIAircraftLimit <= 0) return null;
        int reserve = side.reserveAirframes + side.factionPlayers.Count * side.extraReservesPerPlayer;
        Vector3 station = (satellite ? climb!.Insertion : patrol).ToLocalPosition();
        float distance = defending || satellite ? 0 : 80000;
        string preferred = side.faction.factionName == "Primeva" ? "Multirole1" : "SmallFighter1";
        foreach (string key in satellite ? new[] { "Fighter1" } : new[] { preferred, "Fighter1" })
        {
            AircraftDefinition jet = Encyclopedia.i.aircraft.Find(plane => plane.jsonKey == key);
            if (jet == null || side.restrictedAircraft.Contains(key)) continue;
            int supply = side.GetUnitSupply(jet);
            float funds = side.factionFunds;
            var manager = jet.unitPrefab.GetComponent<Aircraft>().weaponManager;
            Loadout loadout = defending ? jet.aircraftParameters.DefaultPlayerLoadout.Clone() : new Loadout();
            if (defending)
            {
                int pods = loadout.mounts.FindIndex(m => m.WeaponMount != null && m.WeaponMount.jsonKey == "Rocket2_4Pod");
                if (pods >= 0)
                {
                    var missiles = manager.hardpointSets[pods].weaponOptions.FirstOrDefault(w => w != null && w.jsonKey == "AAM1_double");
                    if (missiles == null) continue;
                    loadout.mounts[pods] = new Loadout.Mount(missiles);
                }
            }
            else if (satellite)
            {
                if (manager.hardpointSets.Length != PracticeMission.RevokerMjolnir.Length) continue;
                foreach (HardpointSet set in manager.hardpointSets)
                {
                    string id = PracticeMission.RevokerMjolnir[loadout.mounts.Count];
                    WeaponMount mount = set.weaponOptions.FirstOrDefault(w => w != null && w.jsonKey == id);
                    if (mount == null) break;
                    loadout.mounts.Add(new Loadout.Mount(mount));
                }
                if (loadout.mounts.Count != PracticeMission.RevokerMjolnir.Length) continue;
            }
            else
            {
                WeaponMount weapon = RaceWeapons.Bifrost;
                HardpointSet pylons = manager.hardpointSets.FirstOrDefault(set => set.weaponOptions.Contains(weapon));
                if (pylons == null) continue;
                foreach (HardpointSet set in manager.hardpointSets)
                    loadout.mounts.Add(set == pylons ? new Loadout.Mount(weapon) : Loadout.Mount.Empty);
            }
            if (!loadout.AllowedByHQ(manager, side)) continue;
            bool buy = supply <= reserve;
            float price = buy ? jet.value : 0;
            for (int i = 0; i < loadout.mounts.Count; i++)
            {
                WeaponMount mount = loadout.mounts[i].WeaponMount;
                if (mount != null) price += WeaponChecker.GetMountCost(mount, manager.hardpointSets[i]);
            }
            if (funds < price)
            {
                StarFrontPlugin.Log.LogInfo($"{task}: {key} unavailable, supply {supply} reserve {reserve} funds {funds:F2} cost {price:F2}");
                continue;
            }
            foreach (Airbase airbase in side.GetAirbases().OrderBy(a => Mathf.Abs(Vector3.Distance(a.center.position, station) - distance)))
            {
                if (!airbase.CanSpawnAircraft(jet)) continue;
                var livery = new LiveryKey(jet.aircraftParameters.GetRandomLiveryForFaction(side.faction));
                if (buy) side.ModifyUnitSupply(jet, 1);
                float fuel = satellite ? 1 : jet.aircraftParameters.DefaultFuelLevel;
                if (!airbase.TrySpawnAircraft(null, jet, livery, loadout, null, fuel).Allowed)
                {
                    if (buy) side.ModifyUnitSupply(jet, -1);
                    continue;
                }
                side.AddFunds(-price);
                StarFrontPlugin.Log.LogInfo($"{task}: {key} from {airbase.SavedAirbase.DisplayName}, supply {supply} to {side.GetUnitSupply(jet)} funds {funds:F2} to {side.factionFunds:F2} cost {price:F2} {(buy ? "bought" : "stock")} reserve {reserve}");
                return loadout;
            }
        }
        StarFrontPlugin.Log.LogInfo($"{task}: no eligible fighter");
        return null;
    }

    static LaunchIntercept? Orders(Aircraft jet)
    {
        if (jet.Networkloadout == null) return null;
        foreach (LaunchPad pad in LaunchPad.All)
        {
            if (pad.Intercept is { } rocket && rocket.Assigned(jet)) return rocket;
            if (pad.SatelliteIntercept is { } satellite && satellite.Assigned(jet)) return satellite;
        }
        return null;
    }

    bool Assigned(Aircraft jet) => jet.Networkloadout == attack || jet.Networkloadout == defense;

    [HarmonyPostfix, HarmonyPatch(typeof(AIPilotCombatModes), nameof(AIPilotCombatModes.EnterState))]
    static void Takeoff(Pilot pilot)
    {
        Aircraft jet = pilot.aircraft;
        if (Orders(jet) is not { } order || order.climb != null || jet.Networkloadout != order.attack) return;
        string warning = $"Warning: {jet.definition.unitName} airborne to intercept {order.launcher.faction.factionName}'s rocket. Patrol {PatrolKm} km from the pad, bearing {order.degrees:000}.";
        StarFrontPlugin.Log.LogInfo(warning);
    }

    [HarmonyPrefix, HarmonyPatch(typeof(AIPilotCombatModes), nameof(AIPilotCombatModes.ChooseCombatMode))]
    static bool Patrol(AIPilotCombatModes __instance)
    {
        Aircraft jet = __instance.aircraft;
        if (jet.disabled || Orders(jet) is not { } order) return true;
        if (order.climb != null && jet.Networkloadout == order.attack)
        {
            if (order.climb.Returning(jet))
            {
                order.StopListening();
                if (CanEvade(__instance)) return true;
                __instance.pilot.SwitchState(__instance.pilot.AILandingState);
            }
            else if (__instance.currentTarget != null && jet.NetworkHQ.IsTargetBeingTracked(__instance.currentTarget) && UnderAttack(jet))
                return true;
            else order.climb.Fly(__instance);
            return false;
        }
        if (jet.Networkloadout == order.defense && (order.StandDown() ||
            !jet.weaponStations.Exists(s => s.Ammo > 0 && s.WeaponInfo.missile)))
        {
            order.StopListening();
            if (order.climb != null && CanEvade(__instance)) return true;
            __instance.pilot.SwitchState(__instance.pilot.AILandingState);
            return false;
        }
        GlobalPosition destination = order.patrol;
        Unit target = __instance.currentTarget;
        if (target != null && order.climb == null) return true;
        if (order.climb != null)
        {
            bool chasing = target != null && order.launcher.IsTargetBeingTracked(target) &&
                order.launcher.TryGetKnownPosition(target, out destination);
            GlobalPosition start = jet.GlobalPosition();
            if (chasing && FastMath.InRange(start, destination, DefenderOpeningRange)) return true;
            if (!order.Sidestep(start, chasing ? destination : order.patrol, out destination) && chasing) return true;
        }
        __instance.SetCombatMode(AIPilotCombatModes.AttackMode.NoTarget);
        __instance.destination = destination;
        __instance.targetHeight = order.climb != null ? order.patrol.y : jet.Networkloadout == order.attack ? 1250 : 150;
        __instance.followTerrain = true;
        __instance.aimEffort = 0.4f;
        __instance.controlInputs.throttle = FastMath.InRange(order.patrol, __instance.aircraft.GlobalPosition(), 10000) ? 0.7f : 1;
        return false;
    }

    readonly List<(Vector3 center, float radius)> rings = new();
    bool Sidestep(GlobalPosition start, GlobalPosition goal, out GlobalPosition destination)
    {
        destination = goal;
        Vector3 route = goal - start;
        route.y = 0;
        Vector3 forward = route.normalized;
        float nearest = route.magnitude;
        Vector3 offset = default;
        float clearance = 0;
        rings.Clear();
        foreach (TrackingInfo track in launcher.trackingDatabase.Values)
        {
            if (!track.TryGetUnit(out var unit) || unit == null || unit.disabled || unit.NetworkHQ == launcher ||
                unit.definition.jsonKey is not ("RadarSAM1" or "SAMTrailer1" or "Truck2-RSAM")) continue;
            float radius = unit.GetMaxRangeAntiAir();
            Vector3 center = track.lastKnownPosition - start;
            center.y = 0;
            if (radius <= 0 || (unit.definition.jsonKey != "RadarSAM1" &&
                (FastMath.InRange(track.lastKnownPosition, patrol, radius) || (center - route).magnitude <= radius))) continue;
            rings.Add((center, radius));
            float along = Vector3.Dot(center, forward);
            if (along <= 0 || along >= nearest || (center - along * forward).magnitude >= radius) continue;
            nearest = along;
            offset = center;
            clearance = radius + 2500;
        }
        if (clearance == 0) return false;
        Vector3 step = Vector3.Cross(Vector3.up, forward) * clearance;
        Vector3 left = offset - step, right = offset + step;
        float direct = Exposure(Vector3.zero, route);
        float a = Exposure(Vector3.zero, left) + Exposure(left, route);
        float b = Exposure(Vector3.zero, right) + Exposure(right, route);
        if (Mathf.Min(a, b) >= direct) return false;
        destination = start + (a < b || (a == b && left.sqrMagnitude < right.sqrMagnitude) ? left : right);
        return true;
    }

    float Exposure(Vector3 from, Vector3 to)
    {
        Vector3 direction = (to - from).normalized;
        float length = (to - from).magnitude, total = 0;
        foreach (var (center, radius) in rings)
        {
            float along = Vector3.Dot(center - from, direction);
            float halfSquared = radius * radius - (center - from - along * direction).sqrMagnitude;
            if (halfSquared <= 0) continue;
            float half = Mathf.Sqrt(halfSquared);
            total += Mathf.Clamp(along + half, 0, length) - Mathf.Clamp(along - half, 0, length);
        }
        return total;
    }

    static bool CanEvade(AIPilotCombatModes ai) => ai.missileAlerts.Count > 0 && ai.fuelChecker.HasEnoughFuel();

    bool StandDown()
    {
        if (climb == null) return interceptor == null || interceptor.disabled;
        if (climb.Finished) return true;
        return ReferenceEquals(interceptor, null) ? LaunchPad.Now >= climb.PatrolEnds : interceptor == null || interceptor.disabled;
    }

    static bool UnderAttack(Aircraft jet)
    {
        foreach (Missile missile in jet.GetMissileWarningSystem().knownMissiles)
            if (missile != null && missile.targetID == jet.persistentID) return true;
        return false;
    }

    [HarmonyPostfix, HarmonyPatch(typeof(CombatAI), nameof(CombatAI.ChooseHQTarget))]
    static void Target(Unit searcher, ref CombatAI.TargetSearchResults __result)
    {
        if (searcher is not Aircraft jet || Orders(jet) is not { } order) return;
        bool defending = jet.Networkloadout == order.defense;
        if (!defending && order.climb != null)
        {
            if (__result.target == null || __result.chosenWeaponStation == null ||
                __result.chosenWeaponStation.WeaponInfo == RaceWeapons.Mjolnir.info ||
                !jet.NetworkHQ.IsTargetBeingTracked(__result.target) || !UnderAttack(jet)) __result = default;
            return;
        }
        __result = default;
        Unit? target = defending ? order.interceptor : order.Rocket;
        if (target == null || target.disabled || !jet.NetworkHQ.IsTargetBeingTracked(target)) return;
        WeaponStation? station = defending ? AirToAirStation(jet, target)
            : jet.weaponStations.Find(s => s.Ammo > 0 && s.WeaponInfo == RaceWeapons.Bifrost.info);
        if (station != null) __result = new CombatAI.TargetSearchResults(target, station, 1, false, false);
    }

    static WeaponStation? AirToAirStation(Aircraft jet, Unit target)
    {
        TrackingInfo track = jet.NetworkHQ.GetTrackingData(target.persistentID);
        float range = FastMath.Distance(track.GetPosition(), jet.GlobalPosition());
        WeaponStation? best = null;
        float bestScore = 0;
        foreach (WeaponStation station in jet.weaponStations)
        {
            if (station.Ammo <= 0 || !station.WeaponInfo.missile) continue;
            var limits = station.WeaponInfo.targetRequirements;
            if (range < limits.minRange) continue;
            var rating = CombatAI.AnalyzeTarget(station, jet, track, out _, 0, range, 100);
            float score = rating.opportunity * (1 + rating.threat);
            if (range > limits.maxRange * 1.2f) score *= 0.5f;
            if (score <= bestScore) continue;
            bestScore = score;
            best = station;
        }
        return best;
    }

    [HarmonyPrefix, HarmonyPatch(typeof(CombatAI), nameof(CombatAI.LookForMissileTargets))]
    static bool AssignedTarget(Aircraft aircraft, Unit currentTarget, List<Unit> outTargets, ref int __result)
    {
        if (Orders(aircraft) is not { } order || aircraft.Networkloadout != order.defense) return true;
        if (currentTarget == order.interceptor && order.launcher.IsTargetBeingTracked(currentTarget) &&
            order.launcher.TryGetKnownPosition(currentTarget, out var position) &&
            (FastMath.InRange(position, aircraft.GlobalPosition(), DefenderOpeningRange) ||
                aircraft.weaponStations.Exists(s => s.WeaponInfo.missile && s.Ammo < s.FullAmmo)))
            outTargets.Add(currentTarget);
        __result = outTargets.Count;
        return false;
    }

    [HarmonyPrefix, HarmonyPatch(typeof(AIPilotCombatModes), nameof(AIPilotCombatModes.SetCombatMode))]
    static bool Release(AIPilotCombatModes __instance, AIPilotCombatModes.AttackMode newCombatMode)
    {
        if (newCombatMode != AIPilotCombatModes.AttackMode.UsingMissiles || Orders(__instance.aircraft) is not { } order) return true;
        if (__instance.aircraft.Networkloadout == order.defense)
            return order.interceptor != null && order.launcher.IsTargetBeingTracked(order.interceptor) &&
                (__instance.targetDist <= DefenderOpeningRange || __instance.aircraft.weaponStations.Exists(s => s.WeaponInfo.missile && s.Ammo < s.FullAmmo));
        if (order.climb != null) return UnderAttack(__instance.aircraft);
        return __instance.targetDist <= FiringRange && order.Rocket != null && __instance.aircraft.NetworkHQ.IsTargetBeingTracked(order.Rocket);
    }
}
