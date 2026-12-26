using System.Linq;
using HarmonyLib;
using UnityEngine;

namespace StarFront;

/// <summary>Makes a Heimdall count as a radar that is switched on, for the jets it pings and for a Medusa listening from farther away.</summary>
internal static class RadarPulse
{
    /// <summary>A track goes stale after 4 seconds, so this keeps the one a listening Medusa holds.</summary>
    internal const float Seconds = 3.5f;

    /// <summary>How far away a Medusa hears it, in metres.</summary>
    const float HeardFrom = 150000f;

    /// <summary>A Medusa that hears it reports where it is, as the game has it do with any radar. Nobody gets a warning from this. Only the server runs it.</summary>
    internal static void Send(Missile radar)
    {
        GlobalPosition over = radar.GlobalPosition();
        foreach (Aircraft jet in UnitRegistry.allUnits.OfType<Aircraft>())
        {
            if (!jet.disabled && jet.NetworkHQ != null && jet.NetworkHQ != radar.NetworkHQ && (jet.GlobalPosition() - over).magnitude < HeardFrom
                && jet.GetComponentInChildren<RadarLocator>() is { } locator && !locator.essentialParts.Any(part => part == null || part.IsDetached()))
            {
                locator.RadarLocator_OnRadarWarning(new Aircraft.OnRadarWarning { emitter = radar });
            }
        }
    }

    static bool IsHeimdall(Unit unit) => unit.definition == RaceUnits.EyeballMk3;

    /// <summary>
    /// The game works out a radar warning's colour on the warned player's own peer: white for a radar that can't see the
    /// jet, yellow for one that can, red for one that has it as its target. It would show a Heimdall in white, because the
    /// satellite carries no stock radar, so these two answers make each ping red.
    /// </summary>
    [HarmonyPatch(typeof(Aircraft), nameof(Aircraft.EstimateDetection))]
    static class SeesTheJet
    {
        static void Postfix(Unit emitter, ref float returnSignal, ref bool __result)
        {
            if (IsHeimdall(emitter))
            {
                returnSignal = 1;
                __result = true;
            }
        }
    }

    [HarmonyPatch(typeof(Missile), nameof(Missile.CheckIsTarget))]
    static class HasTheJetAsTarget
    {
        static void Postfix(Missile __instance, ref bool __result) => __result |= IsHeimdall(__instance);
    }
}
