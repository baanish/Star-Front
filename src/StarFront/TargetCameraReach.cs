using System.Collections.Generic;
using HarmonyLib;

namespace StarFront;

/// <summary>
/// The cockpit's target camera draws nothing farther than 60 km, which is less than the distance to most satellites. The game
/// asks for it every frame that something is targeted.
/// </summary>
[HarmonyPatch(typeof(TargetCam), nameof(TargetCam.SetTargetCam))]
static class TargetCameraReach
{
    const float Stock = 60000, ToSatellite = 250000;

    static void Postfix(TargetCam __instance)
    {
        if (__instance.currentMode != TargetCam.CamMode.landingMode)
        {
            __instance.cam.farClipPlane = HasSpacecraft(__instance.targetList) ? ToSatellite : Stock;
        }
    }

    static bool HasSpacecraft(List<Unit> targets)
    {
        foreach (Unit target in targets)
        {
            if (target is Missile { seeker: SatelliteOrbit or OrbitalAscent })
            {
                return true;
            }
        }

        return false;
    }
}
