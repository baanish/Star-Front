using Mirage;
using UnityEngine;

namespace StarFront;

/// <summary>
/// Frees a camera that follows this unit before the unit is removed from flight whole, as a rocket is on reaching orbit.
/// The game does it only once the unit is being destroyed, which switches the camera off and on and stops its set-up half way.
/// </summary>
public sealed class CameraRelease : MonoBehaviour
{
    void Awake() => GetComponent<NetworkIdentity>().OnStopClient.AddListener(() =>
    {
        CameraStateManager cameras = SceneSingleton<CameraStateManager>.i;
        if (cameras != null && cameras.followingUnit == GetComponent<Unit>())
        {
            cameras.SetFollowingUnit(null);
        }
    });
}
