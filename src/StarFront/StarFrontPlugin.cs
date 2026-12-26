using System.Collections.Generic;
using System.Linq;
using BepInEx;
using BepInEx.Logging;
using HarmonyLib;
using UnityEngine;

namespace StarFront;

[BepInPlugin(Guid, "Star Front", "0.1.5")]
[BepInDependency("com.nikkorap.blueprinter")]
public sealed class StarFrontPlugin : BaseUnityPlugin
{
    public const string Guid = "com.baanish.nuclearoption.starfront";

    internal static ManualLogSource Log = null!;

    void Awake()
    {
        Log = Logger;
        RaceRules.Bind(Config);
        new Harmony(Guid).PatchAll();
        Log.LogInfo("Star Front loaded");
    }

    /// <summary>
    /// The game lets only the same version into a lobby, and Blueprinter adds just the art pack to it. This adds the plugin,
    /// by a number the compiler gives each different build, so rules that differ never meet. Blueprinter's own part goes on after.
    /// </summary>
    [HarmonyPatch(typeof(Application), nameof(Application.version), MethodType.Getter)]
    static class LobbyVersion
    {
        static readonly string Build = "_starfront-" + typeof(StarFrontPlugin).Module.ModuleVersionId.ToString("N").Substring(0, 8);

        static void Postfix(ref string __result) => __result += Build;
    }

    /// <summary>Each side's launch as this peer sees it, for the in-game checks.</summary>
    public Dictionary<string, object> AgenticState() => LaunchPad.All.Where(pad => pad.Side != null).SelectMany(pad => new Dictionary<string, object>
    {
        [$"{pad.SideName}_stage"] = pad.State.Stage.ToString(),
        [$"{pad.SideName}_payload"] = pad.State.Payload.ToString(),
        [$"{pad.SideName}_event"] = pad.State.LastEvent.ToString(),
        [$"{pad.SideName}_events"] = (int)pad.State.EventCount,
        [$"{pad.SideName}_recon_up"] = pad.State.ReconUp,
        [$"{pad.SideName}_rocket_ground_m"] = pad.RocketOffset.Ground,
        [$"{pad.SideName}_rocket_up_m"] = pad.RocketOffset.Up,
    }).Append(new KeyValuePair<string, object>("pings", RadarSweep.LiveContacts())).ToDictionary(entry => entry.Key, entry => entry.Value);
}
