using UnityEngine;

namespace StarFront;

/// <summary>Tells the local player what a side's launch just did: a line in the message feed and, at liftoff, a banner.</summary>
internal static class LaunchAnnouncer
{
    public const string Radar = "Heimdall radar satellite", Strike = "Gungnir strike satellite";

    public static void Announce(LaunchPad pad, LaunchEvent raised)
    {
        if (GameManager.IsHeadless || Line(pad, raised) is not { } line)
        {
            return;
        }

        SoundManager.PlayInterfaceOneShot(GameAssets.i.radioStatic);
        SceneSingleton<GameplayUI>.i.GameMessage(line);
        if (raised == LaunchEvent.LiftedOff)
        {
            RaceHud.ShowBanner("ORBITAL ROCKET LAUNCH", $"{pad.SideName} rocket climbing with a {Satellite(pad.State)}");
        }
    }

    static string? Line(LaunchPad pad, LaunchEvent raised)
    {
        LaunchState state = pad.State;
        return raised switch
        {
            LaunchEvent.RolledOut => $"{pad.SideName} orbital rocket is on the pad. Launch in {Clock(state.StageEnds)}.",
            LaunchEvent.LostOnPad => $"{pad.SideName} orbital rocket destroyed on the pad.",
            LaunchEvent.LiftedOff => $"Warning: {pad.SideName} rocket launch detected, carrying a {Satellite(state)}.",
            LaunchEvent.ShotDown => $"{pad.SideName} orbital rocket shot down.",
            LaunchEvent.ReachedOrbit => $"{pad.SideName} {Satellite(state)} is in orbit.",
            LaunchEvent.SatelliteLost => $"{pad.SideName} {Radar} destroyed.",
            LaunchEvent.StrikeLost => $"{pad.SideName} {Strike} destroyed before it could fire.",
            LaunchEvent.StrikeReleased => $"{pad.SideName} {Strike} has released its rods.",
            _ => null,
        };
    }

    public static string Satellite(LaunchState state) => state.Payload == Payload.Recon ? Radar : Strike;

    public static string Clock(float missionTime)
    {
        int left = Mathf.Max(0, Mathf.CeilToInt(missionTime - LaunchPad.Now));
        return $"{left / 60}:{left % 60:00}";
    }
}
