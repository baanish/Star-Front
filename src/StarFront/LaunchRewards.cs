using HarmonyLib;
using NuclearOption.Networking;

namespace StarFront;

/// <summary>Pay the player's share after tax without counting the extra reward toward the sortie bonus.</summary>
[HarmonyPatch(typeof(FactionHQ), nameof(FactionHQ.ReportKillAction))]
static class LaunchRewards
{
    static void Prefix(Player player, Unit target, float factor, out (float Allocation, float Score) __state)
    {
        UnitDefinition unit = target.definition;
        if (unit == RaceUnits.PadRocket)
        {
            __state = (player.Allocation + 50 * factor, player.PlayerScore + 25 * factor);
        }
        else if (unit == RaceUnits.Rocket || unit == RaceUnits.EyeballMk3 || unit == RaceUnits.StrikeSatellite)
        {
            __state = (player.Allocation + 100 * factor, player.PlayerScore + 55 * factor);
        }
        else
        {
            __state = default;
        }
    }

    static void Postfix(Player player, (float Allocation, float Score) __state)
    {
        if (__state != default)
        {
            player.AddAllocation(__state.Allocation - player.Allocation);
            player.AddScore(__state.Score - player.PlayerScore);
        }
    }
}
