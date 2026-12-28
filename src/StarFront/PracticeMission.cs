using System.Collections;
using System.Collections.Generic;
using System.Linq;
using HarmonyLib;
using Newtonsoft.Json.Linq;
using NuclearOption.Networking;
using NuclearOption.SavedMission;
using UnityEngine;

namespace StarFront;

/// <summary>
/// A Star Front mission that starts partway through a launch, with the next step <see cref="Lead"/> seconds away and an
/// armed jet in the air for whoever joins. Only the starting point differs: every time and condition after it is the
/// normal mission's. Primeva launches, so joining Primeva shows a launch from its own side and joining Boscali shows it from the other.
/// </summary>
internal sealed class PracticeMission
{
    /// <summary>Seconds from the start of a practice mission to the launch step it is about.</summary>
    internal const float Lead = 150;

    const string Launcher = "Primeva", Prefix = StarFrontMission.Name + " Practice ";

    const string Ifrit = "Multirole1", Revoker = "Fighter1", Mjolnir = "SF_AsatMissile_single", Bifrost = "SF_LoftMissile_single", Scimitars = "AAM4_double";

    /// <summary>What each jet carries, in the order of its pylons.</summary>
    static readonly string[] IfritMjolnir = { "autocannon_27mm_internal", "AAM4_triple_internal", "AAM2_triple_internal", "AAM3_single_internal", Mjolnir, Scimitars, "" },
        IfritPadAttack = { "autocannon_27mm_internal", "AAM4_triple_internal", "AAM2_triple_internal", "AAM3_single_internal", Bifrost, "AShM3_single", "" },
        RevokerBifrost = { "gun_20mm_internal", "AAM4_double_internal_compact", Bifrost, "AAM2_single" },
        RevokerEscort = { "gun_20mm_internal", "AAM4_double_internal_compact", Scimitars, "AAM2_single" };
    internal static readonly string[] RevokerMjolnir = { "gun_20mm_internal", "AAM4_double_internal_compact", Mjolnir, "AAM2_single" };
    internal static bool IsPractice => MissionManager.CurrentMission?.Name.StartsWith(Prefix) == true;

    const string Escort = "\n\nJoin Primeva to launch it: you start about 14 km from the pad in an FS-12 Revoker with Scimitars. ";
    const string Protect = "If nobody joins Boscali, stop its fighter before it fires about 7 minutes 45 seconds after rollout. Look 60 km from the pad on bearing 350°.";
    const string West = "\n\nJoin Boscali to stop it: you start 78 km north of the pad, outside the reach of its air defences, in ";
    const string NearLahar = "\n\nJoin Boscali to stop it: you start 60 km west of Lahar, in ";
    const string Ahead = " Fire a Bifrost from ahead of the climbing rocket, within 50 km and with at least 90 seconds to orbit.";
    const string PadAttack = "a KR-67 Ifrit with two Tusko-B and two AAM-44 Bifrosts. To target the rocket on its pad with a Tusko-B, someone on your side must fly within 3 km of it." + Ahead;

    const string Climb = " For a satellite, get within 120 km and climb past 60,000 ft with your nose at least 20 degrees up and within 15 degrees of the target. Wait for OPTIMAL or the missile will fall short.";

    static readonly PracticeMission[] Launches =
    {
        new("2 - Radar rocket rolls out", LaunchStage.Waiting, Payload.Recon, IfritPadAttack,
            "Primeva's rocket with a Heimdall radar satellite reaches its pad two and a half minutes after the start, stands there for seven, then climbs across the map for five."
            + Escort + Protect + West + PadAttack),
        new("3 - Radar rocket lifts off", LaunchStage.OnPad, Payload.Recon, IfritMjolnir,
            "Primeva's rocket with a Heimdall radar satellite is on its pad and lifts off two and a half minutes after the start. It crosses the map and reaches orbit over Lahar five minutes later."
            + Escort + "Follow it up. Once in orbit, Heimdall reports enemy aircraft and ships inside its radar circle every 15 seconds." + West + "a KR-67 Ifrit with one ASM-9A Mjolnir. Close in and point at the climbing rocket. You can fire from level flight when the sight says OPTIMAL." + Climb),
        new("4 - Heimdall reaches orbit", LaunchStage.Climbing, Payload.Recon, RevokerMjolnir,
            "Primeva's rocket is halfway through its climb. Heimdall reaches orbit over Lahar, leaves the map and returns on another line."
            + Escort + "Open the map once it is up. Every 15 seconds Heimdall reports enemy aircraft and ships inside its radar circle." + NearLahar + "an FS-12 Revoker with one ASM-9A Mjolnir. Fly level at full throttle on heading 135 and turn left to 045 at 1:20. At 3:05 climb towards Heimdall and fire when you see OPTIMAL around 4:00, even off the map."),
        new("5 - Strike rocket rolls out", LaunchStage.Waiting, Payload.Strike, IfritPadAttack,
            "Primeva has lost half of its ballistic launchers and it is nearly minute 50. Its rocket with a Gungnir strike satellite reaches the pad two and a half minutes after the start, stands there for seven, then climbs across the map for five. The rods land on Lahar Airbase five minutes after that."
            + Escort + Protect + West + PadAttack),
        new("6 - Strike rocket lifts off", LaunchStage.OnPad, Payload.Strike, RevokerBifrost,
            "Primeva's rocket with a Gungnir strike satellite is on its pad and lifts off two and a half minutes after the start. It crosses the map and reaches orbit over Lahar five minutes later, and the rods land on Lahar Airbase five minutes after that."
            + Escort + "Follow it up." + West + "an FS-12 Revoker with two AAM-44 Bifrosts. They can't reach the satellite." + Ahead),
        new("7 - Gungnir strikes", LaunchStage.Deploying, Payload.Strike, IfritMjolnir,
            "Primeva's Gungnir strike satellite is in orbit over Lahar and its rods land on Lahar Airbase two and a half minutes after the start."
            + "\n\nJoin Primeva to watch it land: you start 52 km south of Lahar in an FS-12 Revoker with Scimitars. Lahar's radar missiles reach 50 km."
            + NearLahar + "a KR-67 Ifrit with one ASM-9A Mjolnir. Fly straight in at full throttle and start a steep climb towards Gungnir at 0:30. Fire as soon as the sight says OPTIMAL above 60,000 ft."),
    };

    readonly string name, briefing;
    readonly LaunchStage stage;
    readonly Payload payload;
    readonly string[] facing;
    int given;

    PracticeMission(string name, LaunchStage stage, Payload payload, string[] facing, string briefing) =>
        (this.name, this.stage, this.payload, this.facing, this.briefing) = (Prefix + name, stage, payload, facing, briefing);

    /// <summary>The practice launch being played, or null in every other mission.</summary>
    internal static PracticeMission? Current => Launches.FirstOrDefault(launch => launch.name == MissionManager.CurrentMission?.Name);

    internal bool PlayerDefends(FactionHQ launcher, FactionHQ enemy) =>
        stage == LaunchStage.Waiting && launcher.faction.factionName == Launcher &&
        launcher.factionPlayers.Count > 0 && enemy.factionPlayers.Count == 0;

    [HarmonyPatch(typeof(MissionManager), nameof(MissionManager.StartMission))]
    static class Restart
    {
        static void Prefix()
        {
            if (Current is { } practice)
            {
                practice.given = 0;
            }
        }
    }

    /// <summary>Every practice mission by name, each made from the whole Star Front mission.</summary>
    internal static IEnumerable<(string Name, JObject Mission)> All(JObject starFront)
    {
        yield return (Prefix + "1 - Free flight", FreeFlight((JObject)starFront.DeepClone()));
        foreach (PracticeMission launch in Launches)
        {
            starFront["missionSettings"]!["description"] = launch.briefing;
            yield return (launch.name, starFront);
        }
    }

    /// <summary>Both pads and every base, with nothing that fires on anyone and every aircraft in stock.</summary>
    static JObject FreeFlight(JObject mission)
    {
        JToken settings = mission["missionSettings"]!;
        settings["description"] = "Fly anything from any base on either side. Nobody attacks, and there is no enemy on the ground or in the air."
            + "\n\nThe launch pads are beside Lahar Airbase for Boscali and at Turowicz Spaceport for Primeva. Each side's radar rocket reaches its pad 25 minutes in.";
        settings["playerStartingRank"] = 6;
        foreach (string emptied in new[] { "vehicles", "ships", "unitGroups", "outcomes" })
        {
            mission[emptied] = new JArray();
        }

        JToken start = mission["objectives"]!.First(objective => (string)objective["UniqueName"]! == MissionObjectivesFactory.MissionStartName);
        start["Outcomes"] = new JArray();
        mission["objectives"] = new JArray(start);

        var buildings = (JArray)mission["buildings"]!;
        foreach (JToken armed in buildings.Where(building => ((string)building["type"]!).StartsWith("Emplacement")).ToArray())
        {
            armed.Remove();
        }

        string[] aircraft = { "COIN", "trainer", "VTOLTrainer1", "UCAV1", "UtilityHelo1", "AttackHelo1", "CAS1", Revoker, "SmallFighter1", "QuadVTOL1", Ifrit, "EW1", "Darkreach", "CargoJet1", "FastBomber1" };
        foreach (JToken side in mission["factions"]!)
        {
            side["supplies"] = JArray.FromObject(aircraft.Select(type => new { UnitType = type, Count = 50 }));
            side["AIAircraftLimit"] = 0;
            side["addAIPerEnemyPlayer"] = 0;
            side["startingBalance"] = 100000;
            side["playerJoinAllowance"] = 20000;
        }

        return mission;
    }

    /// <summary>Puts a pad at the mission's starting point. The side that isn't launching has just had its turn, so there is one launch to follow.</summary>
    internal void Begin(LaunchPad pad)
    {
        if (pad.SideName == Launcher)
        {
            pad.StartPartway(stage, payload, Lead);
        }
        else
        {
            pad.SitOut();
        }
    }

    SavedAircraft Jet(string side)
    {
        bool launching = side == Launcher, watching = launching && stage == LaunchStage.Deploying;
        string[] load = launching ? RevokerEscort : facing;
        (float x, float height, float z, float heading) = watching ? (62000f, 5000f, 12000f, 355f) : launching ? (-50000f, 2500f, -50000f, 196f)
            : stage is LaunchStage.Climbing or LaunchStage.Deploying ? (0f, 9000f, 45000f, 73f) : (-58000f, 9000f, 14000f, 165f);
        given++;
        return new SavedAircraft($"SF_Practice_{side}_{given}")
        {
            type = load.Length == RevokerEscort.Length ? Revoker : Ifrit,
            faction = side,
            globalPosition = new GlobalPosition(x + 300 * (given % 8), height, z),
            rotation = Quaternion.Euler(0, heading, 0),
            startingSpeed = !launching && stage == LaunchStage.Deploying ? 400 : 250,
            savedLoadout = new SavedLoadout { Selected = load.Select(key => (SavedMount)new SavedWeaponMount(key)).ToList() },
        };
    }

    /// <summary>The game only has a jet ready for a player before a side is chosen. The wait lets the side menu open the map first, which the jet then closes.</summary>
    IEnumerator GiveJet(Player player)
    {
        yield return new WaitForSeconds(0.5f);
        if (player.Aircraft == null)
        {
            NetworkSceneSingleton<Spawner>.i.TrySpawnPlayerAircraft(Jet(player.HQ.faction.factionName), player, out _);
        }
    }

    [HarmonyPatch(typeof(Player), nameof(Player.ServerApplyFaction))]
    static class Joined
    {
        static void Postfix(Player __instance)
        {
            if (Current is { } practice && __instance.HQ != null)
            {
                __instance.StartCoroutine(practice.GiveJet(__instance));
            }
        }
    }
}
