using HarmonyLib;
using NuclearOption.Networking;
using UnityEngine;

namespace StarFront;

/// <summary>Pay the player's share after tax without counting the extra reward toward the sortie bonus.</summary>
[HarmonyPatch(typeof(FactionHQ), nameof(FactionHQ.ReportKillAction))]
static class LaunchRewards
{
    static bool Prefix(FactionHQ __instance, Player player, Unit target, float factor)
    {
        UnitDefinition unit = target.definition;
        bool onPad = unit == RaceUnits.PadRocket;
        if (!onPad && unit != RaceUnits.Rocket && unit != RaceUnits.EyeballMk3 && unit != RaceUnits.StrikeSatellite)
        {
            return true;
        }

        float score = (onPad ? 25 : 55) * factor;
        player.AddAllocation((onPad ? 50 : 100) * factor);
        player.AddScore(score);
        Aircraft aircraft = player.Aircraft;
        if (aircraft != null && !aircraft.disabled)
        {
            float value = Mathf.Sqrt(unit.value);
            aircraft.NetworksortieScore = aircraft.sortieScore + Mathf.Max(__instance.killReward * factor * value, factor * value);
        }
        NetworkSceneSingleton<MessageManager>.i.TargetCreditMessage(player.Owner, target.persistentID, score, FactionHQ.RewardType.Kill);
        return false;
    }
}
