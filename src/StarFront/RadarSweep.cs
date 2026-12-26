using System.Linq;
using UnityEngine;

namespace StarFront;

/// <summary>
/// One server sweep gives the side its radar contacts and warns the same aircraft.
/// </summary>
internal static class RadarSweep
{
    internal const float Seconds = 15f;

    static bool Enemy(Unit unit, FactionHQ side) => unit != null && unit is Aircraft or Ship && !unit.disabled
        && unit.NetworkHQ != null && unit.NetworkHQ != side;

    internal static int LiveContacts() => GameManager.GetLocalHQ(out FactionHQ side) && LaunchPad.All.Any(pad => pad.Side == side && pad.State.ReconUp)
        ? UnitRegistry.allUnits.Count(unit => Enemy(unit, side) && side.IsTargetBeingTracked(unit)) : 0;

    internal static void Send(Unit radar, float radius)
    {
        FactionHQ side = radar.NetworkHQ;
        GlobalPosition over = radar.GlobalPosition();
        foreach (Unit unit in UnitRegistry.allUnits.Where(unit => Enemy(unit, side) && Apart(unit.GlobalPosition(), over) < radius).ToArray())
        {
            side.RpcUpdateTrackingInfo(unit.persistentID);
            if (unit is Aircraft jet)
            {
                jet.RpcGetRadarWarning(radar);
            }
        }
    }

    static float Apart(GlobalPosition one, GlobalPosition other) => new Vector2(one.x - other.x, one.z - other.z).magnitude;
}
