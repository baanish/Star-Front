using UnityEngine;

namespace StarFront;

/// <summary>
/// Guides the antisatellite missile. The game's fins and motor fly it; above the air this turns it instead, straight onto
/// where its target will be. It hits only this mod's satellites and climbing rockets. Only the server runs it.
/// </summary>
public sealed class AsatSeeker : MissileSeeker
{
    const float ArmSeconds = 1f, TurnRate = 25f, LongestFlight = 150f, SlowestFlight = 150f, HitDistance = 12f, HitDamage = 1e12f, MostLead = 90f;

    Rigidbody? targetBody;

    /// <summary>Whether it can bring this down: a satellite in orbit or a rocket on its way there.</summary>
    internal static bool Hits(Unit? target) => target is Missile { disabled: false, seeker: SatelliteOrbit or OrbitalAscent };

    public override string GetSeekerType() => "IIR";

    public override void Initialize(Unit target, GlobalPosition aimpoint)
    {
        missile.NetworkseekerMode = Missile.SeekerMode.passive;
        if (Hits(target))
        {
            targetUnit = target;
            targetBody = target.rb;
        }
    }

    public override void Seek()
    {
        if (missile.timeSinceSpawn < ArmSeconds)
        {
            return;
        }

        if (!missile.IsArmed())
        {
            missile.Arm();
            missile.SetTangible(true);
        }

        bool spent = missile.timeSinceSpawn > LongestFlight || (missile.timeSinceSpawn > 5 && missile.speed < SlowestFlight);
        if (targetUnit == null || targetUnit.disabled || spent)
        {
            missile.Detonate(missile.rb.linearVelocity, false, false);
            return;
        }

        Vector3 away = targetUnit.GlobalPosition() - missile.GlobalPosition();
        Vector3 velocity = missile.rb.linearVelocity, closing = velocity - targetBody!.linearVelocity;
        if (away.magnitude < closing.magnitude * Time.fixedDeltaTime + HitDistance)
        {
            missile.transform.position = missile.rb.position = targetUnit.transform.position;
            ((Missile)targetUnit).TakeDamage(HitDamage, 0, 1, 0, 0, missile.ownerID);
            missile.Detonate(velocity, true, false);
            return;
        }

        float lead = Mathf.Min(away.magnitude / Mathf.Max(velocity.magnitude, 500f), MostLead);
        Vector3 course = Vector3.RotateTowards(velocity, away + lead * targetBody.linearVelocity, TurnRate * Mathf.Deg2Rad * Time.fixedDeltaTime, 0);
        missile.rb.linearVelocity = course;
        missile.rb.MoveRotation(Quaternion.LookRotation(course, missile.transform.up));
        missile.SetAimpoint(targetUnit.GlobalPosition(), targetBody.linearVelocity);
    }
}
