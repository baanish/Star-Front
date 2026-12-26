using UnityEngine;

namespace StarFront;

/// <summary>
/// Keeps a satellite at a fixed height a missile can reach: the strike satellite circling beside the point where it
/// reached orbit, the radar satellite on its passes across the map. It takes the place of a missile's seeker, so only the server runs it.
/// </summary>
public sealed class SatelliteOrbit : MissileSeeker
{
    const float RadarSpeed = 600f, StrikeSpeed = 300f, CircleRadius = 12000f;

    GlobalPosition start;
    Vector3 along;
    float elapsed, nextPulse;
    RadarPasses? passes;

    internal static Missile Insert(GlobalPosition from, Payload payload, FactionHQ side, string uniqueName, float secondsAway)
    {
        MissileDefinition satellite = payload == Payload.Recon ? RaceUnits.EyeballMk3 : RaceUnits.StrikeSatellite;
        Vector3 along = new Vector3(from.x, 0, from.z).normalized;
        float speed = payload == Payload.Recon ? RadarSpeed : StrikeSpeed;
        Missile missile = OrbitalAscent.Spawn(satellite, from, along * speed, Vector3.up, side, uniqueName);
        var orbit = missile.GetComponent<SatelliteOrbit>();
        orbit.start = from;
        orbit.along = along;
        orbit.passes = payload == Payload.Recon ? new RadarPasses(from, speed, secondsAway) : null;
        return missile;
    }

    GlobalPosition At(float time)
    {
        if (passes != null)
        {
            Vector2 over = passes.At(time);
            return new GlobalPosition(over.x, start.y, over.y);
        }

        float turned = StrikeSpeed / CircleRadius * time;
        return start + CircleRadius * (Mathf.Sin(turned) * along + (1 - Mathf.Cos(turned)) * Vector3.Cross(Vector3.up, along));
    }

    public override string GetSeekerType() => "INS";

    public override void Initialize(Unit target, GlobalPosition aimpoint) => OrbitalAscent.MakeTarget(missile);

    public override void Seek()
    {
        GlobalPosition from = At(elapsed);
        elapsed += Time.fixedDeltaTime;
        OrbitalAscent.Follow(missile, At(elapsed) - from);
        if (passes != null && missile.timeSinceSpawn >= nextPulse)
        {
            nextPulse = missile.timeSinceSpawn + RadarPulse.Seconds;
            RadarPulse.Send(missile);
        }
    }
}
