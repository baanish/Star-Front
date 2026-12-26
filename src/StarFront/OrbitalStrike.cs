using System.Collections;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace StarFront;

/// <summary>The strike satellite's one attack: impactors on the buildings of the enemy airbase beside the enemy's launch pad.</summary>
internal static class OrbitalStrike
{
    const int Impacts = 8;
    const float SecondsBetween = 1.5f, FromHeight = 20000f, Slant = 6000f, Speed = 2000f;

    /// <summary>Seconds from an impactor's release to its hit.</summary>
    public static readonly float FallSeconds = Mathf.Sqrt(FromHeight * FromHeight + Slant * Slant) / Speed;

    public static Airbase? Target(LaunchPad pad)
    {
        LaunchPad beside = LaunchPad.All.FirstOrDefault(other => other.Side != null && other.Side != pad.Side) ?? pad;
        return FactionRegistry.airbaseLookup.Values
            .Where(airbase => airbase != null && !airbase.disabled && airbase.CurrentHQ != null && airbase.CurrentHQ != pad.Side && airbase.buildings.Any(Standing))
            .OrderBy(airbase => (airbase.center.position - beside.transform.position).sqrMagnitude).FirstOrDefault();
    }

    /// <summary>An airbase keeps its destroyed buildings in its list, since they can be repaired.</summary>
    static bool Standing(Building building) => building != null && !building.disabled;

    public static IEnumerator Release(Airbase target, FactionHQ side, string name)
    {
        List<GlobalPosition> aims = target.buildings.Where(Standing)
            .OrderByDescending(building => building is { } hangar && hangar.TryGetComponent<Hangar>(out _)).ThenByDescending(building => building.definition.value)
            .Select(building => building.GlobalPosition()).Take(Impacts).ToList();
        var wait = new WaitForSeconds(SecondsBetween);
        for (int i = 0; i < Impacts && aims.Count > 0; i++)
        {
            GlobalPosition aim = aims[i % aims.Count];
            GlobalPosition start = aim + new Vector3(Slant, FromHeight, 0);
            OrbitalAscent.Spawn(RaceUnits.Impactor, start, (aim - start).normalized * Speed, Vector3.up, side, $"{name}_{i + 1}");
            yield return wait;
        }
    }
}

/// <summary>Keeps an impactor on the straight line it was released on. It takes the place of a missile's seeker, so only the server runs it.</summary>
public sealed class ImpactorFall : MissileSeeker
{
    public override string GetSeekerType() => "INS";

    public override void Initialize(Unit target, GlobalPosition aimpoint) => OrbitalAscent.MakeTarget(missile);

    public override void Seek() => OrbitalAscent.Follow(missile, missile.startingVelocity * Time.fixedDeltaTime);
}
