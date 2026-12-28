using UnityEngine;

namespace StarFront;

internal sealed class SatelliteClimb
{
    internal readonly GlobalPosition Insertion;
    Unit target;
    readonly Vector3 outbound;
    internal readonly float PatrolEnds;
    bool inbound, zoom, fired, awaitingOrbit;

    internal SatelliteClimb(LaunchPad pad, Unit vehicle, float headStart = 0)
    {
        target = vehicle;
        awaitingOrbit = headStart > 0;
        PatrolEnds = LaunchPad.Now + headStart + 360;
        Insertion = OrbitalAscent.End(pad.transform);
        Vector3 radial = new Vector3(Insertion.x, 0, Insertion.z).normalized;
        outbound = (-radial - Vector3.Cross(Vector3.up, radial)).normalized;
    }

    internal void ReachOrbit(Unit satellite)
    {
        target = satellite;
        awaitingOrbit = false;
    }

    internal bool Finished => fired || target == null || target.disabled;

    internal bool Returning(Aircraft jet) =>
        Finished || jet.GetFuelLevel() < 0.08f || (zoom && jet.rb.linearVelocity.y < -5);

    internal void Fly(AIPilotCombatModes ai)
    {
        Aircraft jet = ai.aircraft;
        GlobalPosition pos = jet.GlobalPosition();
        ai.SetCombatMode(AIPilotCombatModes.AttackMode.NoTarget);
        ai.controlInputs.throttle = 1;
        ai.aimVelocity = true;
        ai.aimEffort = 0.9f;
        ai.followTerrain = jet.radarAlt < 250;
        ai.targetHeight = 800;
        Vector3 bearing = outbound;
        float rise = Mathf.Min(3700, 11500 - pos.y);
        if (pos.y > 11100) inbound = true;
        if (inbound)
        {
            Vector3 toOrbit = Insertion - pos;
            bearing = Vector3.ProjectOnPlane(toOrbit, Vector3.up).normalized;
            if (!awaitingOrbit && jet.NetworkHQ.IsTargetBeingTracked(target) && jet.NetworkHQ.TryGetKnownPosition(target, out var fix))
            {
                Vector3 offset = fix - pos;
                Vector3 horizontal = Vector3.ProjectOnPlane(offset, Vector3.up);
                bearing = horizontal.normalized;
                if (jet.speed >= 445 && offset.magnitude < 112000 && Vector3.Dot(jet.transform.forward, bearing) > 0.94f)
                    zoom = true;
                if (zoom)
                    rise = 10000 * Mathf.Clamp(offset.y / Mathf.Max(horizontal.magnitude, 1), 0.43f, 1.1f);
                if (CentreCarrier.CanFire(jet, target, fix) &&
                    jet.weaponStations.Find(s => s.Ammo > 0 && s.WeaponInfo == RaceWeapons.Mjolnir.info) is { } missile)
                {
                    jet.weaponManager.currentWeaponStation = missile;
                    jet.weaponManager.ClearTargetList();
                    jet.weaponManager.AddTargetList(target);
                    ai.pilot.Fire();
                    fired = true;
                }
            }
        }
        ai.destination = pos + 10000 * bearing + rise * Vector3.up;
    }
}
