using System.Collections.Generic;
using System.Linq;
using HarmonyLib;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using NuclearOption.SavedMission;
using UnityEngine;

namespace StarFront;

/// <summary>
/// Adds the Star Front mission and its practice missions to the game's own mission list. They are made from the player's
/// copy of Cold Front when the list loads, with a launch pad for each side, so they follow game updates and none of the
/// game's data is shipped.
/// </summary>
[HarmonyPatch(typeof(MissionGroup.ResourceGroup), MethodType.Constructor, typeof(string), typeof(string))]
internal static class StarFrontMission
{
    internal const string Name = "Star Front";

    const string Base = "Cold Front", BuiltInFolder = "Missions";

    const string Briefing = "The war for the Inverno Highlands has reached orbit.\n\n"
        + "Both sides launch orbital rockets from pads beside Lahar Airbase and Turowicz Spaceport. One can put an Eyeball MkIII - Heimdall radar satellite over the battlefield. "
        + "A side that has lost many of its TBM launchers may answer with Gungnir, a strike satellite that drops rods on an enemy airbase. Destroy a rocket on its pad, shoot it down in the climb, or bring the satellite down with an ASM-9A Mjolnir.\n\n";

    static void Postfix(MissionGroup.ResourceGroup __instance, string path, ref TextAsset[] ___assets, ref MissionKey[] ___names)
    {
        if (path != BuiltInFolder || ___assets.FirstOrDefault(asset => asset.name == Base) is not { } stock)
        {
            return;
        }

        TextAsset[] added = Missions(stock.text).ToArray();
        ___assets = ___assets.Concat(added).ToArray();
        ___names = ___names.Concat(added.Select(mission => new MissionKey(mission.name, __instance))).ToArray();
    }

    static IEnumerable<TextAsset> Missions(string coldFront)
    {
        JObject starFront = Expand(coldFront);
        yield return new TextAsset(starFront.ToString(Formatting.None)) { name = Name };
        foreach ((string name, JObject mission) in PracticeMission.All(starFront))
        {
            yield return new TextAsset(mission.ToString(Formatting.None)) { name = name };
        }
    }

    static JObject Expand(string coldFront)
    {
        JObject mission = JObject.Parse(coldFront);
        JToken settings = mission["missionSettings"]!;
        settings["description"] = Briefing + settings["description"];
        var buildings = (JArray)mission["buildings"]!;
        buildings.Add(Pad("Boscali", 55660, 583.3f, 62120, 190));
        buildings.Add(Pad("Primeva", -53961.7f, 740, -63571.3f, -30));
        var vehicles = (JArray)mission["vehicles"]!;
        for (int i = 0; i < PadDefences.Length; i++)
        {
            (string type, string side, float x, float y, float z, float heading) = PadDefences[i];
            JObject defence = Placed(type, side, $"SF_Defence_{side}_{i + 1}", x, y, z, heading);
            defence["holdPosition"] = true;
            defence["skill"] = 0.7f;
            defence["waypoints"] = new JArray();
            vehicles.Add(defence);
        }

        return mission;
    }

    /// <summary>
    /// The point defences within about 900 m of each rocket. Both pads end up with a laser, an Anvil and two infrared missile
    /// vehicles, each side with its own types; the base beside the pad covers the rest. Cold Front already has the Anvil and
    /// a Linebreaker at Primeva's.
    /// </summary>
    static readonly (string Type, string Side, float X, float Y, float Z, float Heading)[] PadDefences =
    {
        ("AFV8_SAM", "Boscali", 54865.5f, 490.3f, 62022.4f, 263),
        ("AFV8_SAM", "Boscali", 56512.6f, 491.7f, 62409.0f, 71),
        ("SPAAG2", "Boscali", 55885.7f, 504.8f, 61499.8f, 160),
        ("LaserTrailer1", "Boscali", 55953.7f, 493.5f, 62716.4f, 26),
        ("Linebreaker_SAM", "Primeva", -54574.9f, 641.6f, -64233.4f, 223),
        ("Truck2-LADS", "Primeva", -53783.5f, 644.9f, -64072.6f, 160),
    };

    /// <summary>Boscali's stands on open ground between the lines of Lahar's two runways, Primeva's where the map's scenery rocket does.</summary>
    static JObject Pad(string side, float x, float y, float z, float heading)
    {
        JObject pad = Placed(RaceUnits.PadKey, side, "SF_Pad_" + side, x, y, z, heading);
        pad["capturable"] = false;
        return pad;
    }

    static JObject Placed(string type, string side, string name, float x, float y, float z, float heading) => JObject.FromObject(new
    {
        type,
        faction = side,
        UniqueName = name,
        globalPosition = new { x, y, z },
        rotation = new { x = 0f, y = Mathf.Sin(heading / 2 * Mathf.Deg2Rad), z = 0f, w = Mathf.Cos(heading / 2 * Mathf.Deg2Rad) },
        CaptureStrength = new { IsOverride = false, Value = 0f },
        CaptureDefense = new { IsOverride = false, Value = 0f },
    });
}
