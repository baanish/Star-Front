using System.Linq;
using UnityEngine;

namespace StarFront;

/// <summary>
/// Flies the rocket from its pad to orbit along a fixed arc across the whole map: straight up at first, over the middle,
/// and level on the far side, as far out as it started. It picks up speed early, which takes it above the reach of ordinary
/// air-to-air missiles within a minute, and then keeps it. It takes the place of a missile's seeker, so only the server runs it.
/// </summary>
public sealed class OrbitalAscent : MissileSeeker
{
    const float OrbitHeight = 60000f, FirstSpeed = 5f, SpeedingUp = 0.15f, TrackSeconds = 2f;

    GlobalPosition start;
    Vector3 heading;
    float downrange, seconds, cruise, elapsed, leaned, nextTrack;

    /// <summary>Starts a climb of this many seconds, or with fewer left, part of the way along it.</summary>
    internal static Missile Launch(Transform pad, FactionHQ side, string uniqueName, float seconds, float left)
    {
        GlobalPosition start = pad.GlobalPosition();
        Missile rocket = Spawn(RaceUnits.Rocket, start, Vector3.up * FirstSpeed, -pad.forward, side, uniqueName);
        var ascent = rocket.GetComponent<OrbitalAscent>();
        ascent.start = start;
        ascent.heading = Heading(start);
        ascent.downrange = Downrange(start);
        ascent.seconds = seconds;
        ascent.cruise = (ascent.Length() - FirstSpeed * SpeedingUp * seconds / 2) / (seconds * (1 - SpeedingUp / 2));
        while (seconds - ascent.elapsed > left)
        {
            ascent.Advance();
        }

        rocket.transform.position = rocket.rb.position = ascent.Position().ToLocalPosition();
        return rocket;
    }

    /// <summary>
    /// Creates the unit at its position. The game's own spawn for a missile without a launcher moves it there afterwards,
    /// and the missile's first physics step then puts it back at the middle of the scene.
    /// </summary>
    internal static Missile Spawn(MissileDefinition unit, GlobalPosition position, Vector3 velocity, Vector3 top, FactionHQ side, string uniqueName)
    {
        Missile missile = Instantiate(unit.unitPrefab, position.ToLocalPosition(), Quaternion.LookRotation(velocity, top)).GetComponent<Missile>();
        missile.NetworkHQ = side;
        missile.NetworkUniqueName = uniqueName;
        missile.NetworkstartingVelocity = velocity;
        side.ServerObjectManager.Spawn(missile.Identity);
        return missile;
    }

    static Vector3 Heading(GlobalPosition start) => new Vector3(-start.x, 0, -start.z).normalized;

    static float Downrange(GlobalPosition start) => 2 * new Vector2(start.x, start.z).magnitude;

    /// <summary>Where a rocket from this pad reaches orbit.</summary>
    internal static GlobalPosition End(Transform pad)
    {
        GlobalPosition start = pad.GlobalPosition();
        return start + OrbitHeight * Vector3.up + Downrange(start) * Heading(start);
    }

    public override string GetSeekerType() => "INS";

    public override void Initialize(Unit target, GlobalPosition aimpoint) => MakeTarget(missile);

    public override void Seek()
    {
        GlobalPosition from = Position();
        Advance();
        Follow(missile, Position() - from);
        if (elapsed >= nextTrack)
        {
            nextTrack = elapsed + TrackSeconds;
            ShowToOtherSides(missile);
        }
    }

    /// <summary>The arc is a quarter of an ellipse, and this is the point it has leaned over to: from 0, upright, to a quarter turn, level.</summary>
    GlobalPosition Position() => start + OrbitHeight * Mathf.Sin(leaned) * Vector3.up + downrange * (1 - Mathf.Cos(leaned)) * heading;

    void Advance()
    {
        elapsed += Time.fixedDeltaTime;
        float speed = Mathf.Lerp(FirstSpeed, cruise, elapsed / (SpeedingUp * seconds));
        leaned = Mathf.Min(leaned + speed * Time.fixedDeltaTime / Stretch(leaned), Mathf.PI / 2);
    }

    /// <summary>Metres of the arc for each radian it leans.</summary>
    float Stretch(float at) => new Vector2(downrange * Mathf.Sin(at), OrbitHeight * Mathf.Cos(at)).magnitude;

    float Length()
    {
        const int parts = 200;
        const float part = Mathf.PI / 2 / parts;
        return Enumerable.Range(0, parts).Sum(i => Stretch((i + 0.5f) * part)) * part;
    }

    /// <summary>Weapons can hit it from the first moment, and it explodes when they do.</summary>
    internal static void MakeTarget(Missile missile)
    {
        missile.NetworkseekerMode = Missile.SeekerMode.passive;
        missile.rb.useGravity = false;
        missile.SetTangible(true);
        missile.Arm();
    }

    /// <summary>
    /// Covers this physics step's part of the path, and the game sends the velocity to clients. The path starts where the
    /// missile does and nothing else moves it, so there is no error to correct.
    /// </summary>
    internal static void Follow(Missile missile, Vector3 step)
    {
        Vector3 velocity = step / Time.fixedDeltaTime;
        missile.rb.linearVelocity = velocity;
        if (velocity != Vector3.zero)
        {
            missile.rb.MoveRotation(Quaternion.LookRotation(velocity, missile.transform.up));
        }
    }

    /// <summary>A launch is seen by everyone, so every other side keeps a live track of it.</summary>
    static void ShowToOtherSides(Missile missile)
    {
        foreach (FactionHQ side in FactionRegistry.GetAllHQs())
        {
            if (side != missile.NetworkHQ)
            {
                side.RpcUpdateTrackingInfo(missile.persistentID);
            }
        }
    }
}
