using System;

namespace StarFront;

/// <summary>How many of its ground radars and ballistic launchers a side has lost, against the most it has had.</summary>
internal sealed class SideLosses
{
    static readonly string[] BallisticLaunchers = { "HLT-TBM", "HLT-TBM-N", "Truck2-TBM", "Truck2-TBM-N" };

    readonly FactionHQ side;
    int mostRadars, radars, mostLaunchers, launchers;

    /// <summary>The share of its launchers the side had lost before the mission began.</summary>
    public float LaunchersLostBefore { private get; set; }

    public SideLosses(FactionHQ side) => this.side = side;

    public float RadarShareLeft => mostRadars == 0 ? 1 : (float)radars / mostRadars;
    public float LauncherShareLost => mostLaunchers == 0 ? LaunchersLostBefore : 1 - (1 - LaunchersLostBefore) * launchers / mostLaunchers;

    public void Count()
    {
        radars = launchers = 0;
        foreach (Unit unit in UnitRegistry.allUnits)
        {
            if (unit == null || unit.disabled || unit is not (GroundVehicle or Building) || unit.NetworkHQ != side)
            {
                continue;
            }

            if (unit.radar is Radar radar && radar.GetAttachedUnit() == unit)
            {
                radars++;
            }
            else if (Array.IndexOf(BallisticLaunchers, unit.definition.jsonKey) >= 0)
            {
                launchers++;
            }
        }

        mostRadars = Math.Max(mostRadars, radars);
        mostLaunchers = Math.Max(mostLaunchers, launchers);
    }
}
