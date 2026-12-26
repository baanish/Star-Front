using UnityEngine;

namespace StarFront;

/// <summary>
/// Steers a missile that has fins onto its target where the air is too thin for them, above the height jets fight at.
/// It pushes the missile sideways by the distance it would otherwise miss by. Only the server runs it.
/// </summary>
public sealed class ThinAirThrusters : MonoBehaviour
{
    const float FromHeight = 20000f, FromTarget = 20000f, MostPush = 50f, ShortestTime = 0.05f;

    public Missile missile = null!;

    void FixedUpdate()
    {
        Unit target = missile.target;
        if (!missile.LocalSim || missile.disabled || target == null || target.rb == null || missile.GlobalPosition().y < FromHeight)
        {
            return;
        }

        Vector3 away = target.GlobalPosition() - missile.GlobalPosition(), closing = missile.rb.linearVelocity - target.rb.linearVelocity;
        float seconds = Vector3.Dot(away, closing) / closing.sqrMagnitude;
        if (seconds > 0 && away.magnitude < FromTarget)
        {
            seconds = Mathf.Max(seconds, ShortestTime);
            missile.rb.AddForce(Vector3.ClampMagnitude(3 / (seconds * seconds) * (away - seconds * closing), MostPush), ForceMode.Acceleration);
        }
    }
}
