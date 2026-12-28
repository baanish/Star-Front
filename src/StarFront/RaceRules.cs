using BepInEx.Configuration;

namespace StarFront;

/// <summary>
/// Every timing and launch condition, read from the config file. The server's values decide the match; a client's are
/// not used. Times are seconds of mission time.
/// </summary>
internal sealed class RaceRules
{
    public readonly float ReconFrom, ReconRadarsLeft, ReconRadius, ReconAway, StrikeFrom, StrikeLaunchersLost, BetweenLaunches, OnPad, Climb, Deploy;
    public readonly bool AIIntercepts;

    static ConfigEntry<bool> fast = null!;
    static ConfigEntry<bool> aiIntercepts = null!;
    static ConfigEntry<float> reconFrom = null!, reconRadarsLeft = null!, circleWidth = null!, minutesAway = null!, strikeFrom = null!, strikeLaunchersLost = null!, betweenLaunches = null!, onPad = null!, climb = null!, deploy = null!;

    public static void Bind(ConfigFile config)
    {
        const string recon = "Recon launch", radar = "Radar satellite", strike = "Strike launch", launch = "Every launch", test = "Testing";
        reconFrom = config.Bind(recon, "FromMinute", 25f, "Mission minute from which each side may launch its Eyeball MkIII - Heimdall radar satellite.");
        reconRadarsLeft = config.Bind(recon, "OrRadarsLeft", 0.4f, "A side may launch early once this share or less of its ground radars is left. 0 turns the early launch off.");
        circleWidth = config.Bind(radar, "CircleWidthKm", 75f, "Diameter in kilometres of Heimdall's radar coverage. Every 15 seconds it reports enemy aircraft and ships inside the circle to its side. Inverno Highlands is 164 km wide.");
        minutesAway = config.Bind(radar, "MinutesAway", 5f, new ConfigDescription("Minutes the Heimdall spends off the map between one pass across it and the next. The longer it is away, the farther out it swings, and in less than 3 it could not swing round without crossing the map.", new AcceptableValueRange<float>(3, 60)));
        strikeFrom = config.Bind(strike, "FromMinute", 50f, "Mission minute from which a side that has lost enough of its ballistic launchers may launch its Gungnir strike satellite.");
        strikeLaunchersLost = config.Bind(strike, "LaunchersLost", 0.5f, "Share of its ballistic launchers a side must have lost before it may launch a strike. 0.5 is half, 1 is all of them.");
        deploy = config.Bind(strike, "DeployMinutes", 5f, "Minutes from reaching orbit to the first impact.");
        betweenLaunches = config.Bind(launch, "MinutesBetween", 30f, "Minutes from one of a side's rockets reaching its pad to that side's next opportunity.");
        onPad = config.Bind(launch, "PadMinutes", 7f, "Minutes a rocket stands on its pad before liftoff.");
        climb = config.Bind(launch, "ClimbSeconds", 300f, "Seconds from liftoff on one side of the map to orbit over the other.");
        aiIntercepts = config.Bind(launch, "AIIntercepts", true, "Send a fighter against the climbing rocket and a defender once it is spotted. Send a Revoker and a defending fighter 150 seconds before Gungnir reaches orbit or when Heimdall reaches orbit. Each side pays for weapons and buys a fighter if none is spare. Turn off to leave attacks to the game's usual AI and players.");
        fast = config.Bind(test, "FastTimings", false, "Replaces every time above with a short one: recon at 20 s, strike at 60 s, 30 s on the pad, a 60 s climb, 30 s to deploy and 150 s between launches.");
    }

    RaceRules(float reconFrom, float strikeFrom, float betweenLaunches, float onPad, float climb, float deploy)
    {
        ReconFrom = reconFrom;
        ReconRadarsLeft = reconRadarsLeft.Value;
        ReconRadius = circleWidth.Value * 500;
        ReconAway = minutesAway.Value * 60;
        StrikeFrom = strikeFrom;
        StrikeLaunchersLost = strikeLaunchersLost.Value;
        BetweenLaunches = betweenLaunches;
        OnPad = onPad;
        Climb = climb;
        AIIntercepts = aiIntercepts.Value;
        Deploy = deploy;
    }

    public static RaceRules Read() => fast.Value
        ? new RaceRules(20, 60, 150, 30, 60, 30)
        : new RaceRules(reconFrom.Value * 60, strikeFrom.Value * 60, betweenLaunches.Value * 60, onPad.Value * 60, climb.Value, deploy.Value * 60);
}
