using UnityEngine;

namespace StarFront;

/// <summary>
/// The server steers the antisatellite missile toward its one launch target. A short burn without
/// a lock leaves it ballistic and unarmed, even if a climbing rocket crosses its path.
/// </summary>
public sealed class AsatSeeker : MissileSeeker
{
    const float ArmSeconds = 1f, TurnRate = 25f, LongestFlight = 150f, SlowestFlight = 150f, HitDistance = 12f, HitDamage = 1e12f, MostLead = 90f;

    Rigidbody? targetBody;

    void Start()
    {
        if (missile.targetID.IsValid) return;
        missile.motors[0].burnTime = 2;
        missile.motors[0].thrust *= 0.25f;
        missile.motors[1].fuelMass = 0;
        missile.warhead.Armed = false;
    }

    /// <summary>Whether it can bring this down: a satellite in orbit or a rocket on its way there.</summary>
    internal static bool Hits(Unit? target) => target != null && target is Missile { disabled: false, seeker: SatelliteOrbit or OrbitalAscent };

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
        if (!missile.targetID.IsValid)
        {
            if (missile.timeSinceSpawn > 12) missile.Detonate(missile.rb.linearVelocity, false, false);
            return;
        }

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
        if (!Hits(targetUnit) || targetBody == null || spent)
        {
            missile.Detonate(missile.rb.linearVelocity, false, false);
            return;
        }

        Vector3 away = targetUnit.GlobalPosition() - missile.GlobalPosition();
        Vector3 velocity = missile.rb.linearVelocity, closing = velocity - targetBody.linearVelocity;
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
