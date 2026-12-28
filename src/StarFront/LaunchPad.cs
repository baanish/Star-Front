using System.Collections;
using System.Collections.Generic;
using Mirage;
using Mirage.Serialization;
using UnityEngine;

namespace StarFront;

/// <summary>
/// One side's launch pad, placed where its rockets stand. A mission gives a side its rockets by placing a
/// <c>SF_LaunchPad</c> building for it; the game's launch complex stands around it. The server runs the side's launches here, whether players or the AI hold the side, and sends the result to every peer.
/// </summary>
public sealed class LaunchPad : NetworkBehaviour
{
    internal static readonly List<LaunchPad> All = new();

    const float TickSeconds = 0.5f;

    Building building = null!;
    RaceRules rules = null!;
    LaunchState state;
    byte announced;
    int launches;
    internal LaunchIntercept? Intercept { get; private set; }
    internal LaunchIntercept? SatelliteIntercept { get; private set; }
    SatelliteClimb? inboundStrike;
    /// <summary>Mission time from which the side may launch again, and how long the match had run before the mission began.</summary>
    float nextLaunch, ranBefore;
    SideLosses losses = null!;
    /// <summary>The rocket of the launch under way, then the strike satellite it carried; and the side's Heimdall.</summary>
    Unit? rocket, recon;

    Coroutine? circle;
    float nextSweep;

    internal LaunchState State => state;
    internal float SceneTimeOffset { get; private set; }

    /// <summary>How far this peer sees the climbing rocket from its pad in metres, for the in-game checks: along the ground, then up. Zero without one.</summary>
    internal (float Ground, float Up) RocketOffset
    {
        get
        {
            Unit? seen = UnitRegistry.allUnits.Find(unit => unit != null && unit.definition == RaceUnits.Rocket && unit.NetworkHQ == Side);
            Vector3 offset = seen == null ? Vector3.zero : seen.transform.position - transform.position;
            return (new Vector2(offset.x, offset.z).magnitude, offset.y);
        }
    }

    /// <summary>The side's radar satellite as this peer sees it.</summary>
    internal Unit? Radar => UnitRegistry.allUnits.Find(unit => unit != null && !unit.disabled && unit.definition == RaceUnits.EyeballMk3 && unit.NetworkHQ == Side);

    internal FactionHQ? Side => building == null ? null : building.NetworkHQ;
    internal string SideName => Side == null ? "" : Side.faction.factionName;
    internal static float Now => NetworkSceneSingleton<MissionManager>.i.MissionTime;

    void Awake()
    {
        building = GetComponent<Building>();
        Identity.OnStartServer.AddListener(() => StartCoroutine(RunLaunches()));
    }

    void OnEnable()
    {
        All.Add(this);
        RaceHud.PadsChanged();
    }

    void OnDisable()
    {
        EndIntercept();
        SatelliteIntercept?.StopListening();
        All.Remove(this);
    }

    void Start()
    {
        LaunchComplex.Place(transform);
        if (!IsServer)
        {
            HideStockRocket();
        }
    }

    IEnumerator RunLaunches()
    {
        while (!MissionManager.IsRunning || Side == null)
        {
            yield return null;
        }

        rules = RaceRules.Read();
        RemoveStockRocket();
        LaunchComplex.PlaceBirdshot(transform, Side);
        losses = new SideLosses(Side);
        var tick = new WaitForSeconds(TickSeconds);
        yield return tick;
        PracticeMission.Current?.Begin(this);
        while (true)
        {
            Step();
            yield return tick;
        }
    }

    /// <summary>Starts a launch at this stage, with this many seconds of it left.</summary>
    internal void StartPartway(LaunchStage stage, Payload payload, float seconds)
    {
        switch (stage)
        {
            case LaunchStage.Waiting:
                nextLaunch = Now + seconds;
                ranBefore = payload == Payload.Strike ? rules.StrikeFrom : rules.ReconFrom;
                losses.LaunchersLostBefore = payload == Payload.Strike ? rules.StrikeLaunchersLost : 0;
                break;
            case LaunchStage.OnPad:
                RollOut(payload, seconds);
                break;
            case LaunchStage.Climbing:
                RollOut(payload, 0);
                LiftOff(seconds);
                break;
            case LaunchStage.Deploying:
                launches++;
                state.Payload = payload;
                rocket = SatelliteOrbit.Insert(OrbitalAscent.End(transform), payload, Side!, UnitName("Satellite"), rules.ReconAway);
                Enter(LaunchStage.Deploying, seconds, LaunchEvent.ReachedOrbit);
                break;
        }
    }

    /// <summary>Leaves the side without a launch until its next turn.</summary>
    internal void SitOut() => nextLaunch = Now + rules.BetweenLaunches;

    void Step()
    {
        if (state.ReconUp && Lost(recon))
        {
            state.ReconUp = false;
            Raise(LaunchEvent.SatelliteLost);
        }

        bool timeUp = Now >= state.StageEnds;
        switch (state.Stage)
        {
            case LaunchStage.Waiting when Now >= nextLaunch && Opportunity() is { } payload:
                RollOut(payload, rules.OnPad);
                break;
            case LaunchStage.OnPad when Lost(rocket):
                End(LaunchEvent.LostOnPad);
                break;
            case LaunchStage.OnPad when timeUp:
                LiftOff(rules.Climb);
                break;
            case LaunchStage.Climbing when Lost(rocket):
                inboundStrike = null;
                End(LaunchEvent.ShotDown);
                break;
            case LaunchStage.Climbing when timeUp:
                ReachOrbit();
                break;
            case LaunchStage.Climbing when state.Payload == Payload.Strike && inboundStrike == null &&
                rules.AIIntercepts && !PracticeMission.IsPractice && state.StageEnds - Now <= 150:
                inboundStrike = new SatelliteClimb(this, rocket!, state.StageEnds - Now);
                SendSatelliteJets(inboundStrike);
                break;
            case LaunchStage.Deploying when Lost(rocket):
                End(LaunchEvent.StrikeLost);
                break;
            case LaunchStage.Deploying when Now >= state.StageEnds - OrbitalStrike.FallSeconds:
                Strike();
                break;
            case LaunchStage.Falling when timeUp:
                Settle();
                break;
        }

        if (state.ReconUp && Now >= nextSweep)
        {
            RadarSweep.Send(recon!, state.ReconRadius);
            nextSweep += RadarSweep.Seconds;
        }
    }

    Payload? Opportunity()
    {
        losses.Count();
        float ran = ranBefore + Now;
        if (ran >= rules.StrikeFrom && losses.LauncherShareLost >= rules.StrikeLaunchersLost && OrbitalStrike.Target(this) != null)
        {
            return Payload.Strike;
        }

        bool reconDue = ran >= rules.ReconFrom || (rules.ReconRadarsLeft > 0 && losses.RadarShareLeft <= rules.ReconRadarsLeft);
        return reconDue && !state.ReconUp ? Payload.Recon : null;
    }

    void RollOut(Payload payload, float secondsOnPad)
    {
        launches++;
        nextLaunch = Now + rules.BetweenLaunches;
        state.Payload = payload;
        rocket = NetworkSceneSingleton<Spawner>.i.SpawnBuilding(RaceUnits.PadRocket.unitPrefab, transform.GlobalPosition(), transform.rotation, Side, null, UnitName("PadRocket"), false, null);
        if (rules.AIIntercepts)
            Intercept = LaunchIntercept.Scramble(this, launches == 1);
        Enter(LaunchStage.OnPad, secondsOnPad, LaunchEvent.RolledOut);
    }

    void LiftOff(float secondsToOrbit)
    {
        ServerObjectManager.Destroy(rocket!.gameObject);
        rocket = OrbitalAscent.Launch(transform, Side!, UnitName("Rocket"), rules.Climb, secondsToOrbit);
        if (Intercept != null) Intercept.Rocket = rocket;
        Enter(LaunchStage.Climbing, secondsToOrbit, LaunchEvent.LiftedOff);
    }

    void SendSatelliteJets(SatelliteClimb climb)
    {
        SatelliteIntercept?.StopListening();
        SatelliteIntercept = LaunchIntercept.Scramble(this, false, climb);
    }

    void ReachOrbit()
    {
        Unit satellite = SatelliteOrbit.Insert(rocket!.GlobalPosition(), state.Payload, Side!, UnitName("Satellite"), rules.ReconAway);
        if (inboundStrike != null)
        {
            inboundStrike.ReachOrbit(satellite);
            inboundStrike = null;
        }
        else if (rules.AIIntercepts && !PracticeMission.IsPractice)
            SendSatelliteJets(new SatelliteClimb(this, satellite));
        ServerObjectManager.Destroy(rocket!.gameObject);
        if (state.Payload == Payload.Strike)
        {
            rocket = satellite;
            Enter(LaunchStage.Deploying, rules.Deploy, LaunchEvent.ReachedOrbit);
            return;
        }

        rocket = null;
        recon = satellite;
        state.ReconUp = true;
        state.ReconRadius = rules.ReconRadius;
        nextSweep = Now;
        End(LaunchEvent.ReachedOrbit);
    }

    /// <summary>The satellite has done its work once its impactors are away, so it leaves with them. With nothing left to hit it leaves unannounced.</summary>
    void Strike()
    {
        Airbase? target = OrbitalStrike.Target(this);
        ServerObjectManager.Destroy(rocket!.gameObject);
        rocket = null;
        if (target == null)
        {
            Settle();
            return;
        }

        StartCoroutine(OrbitalStrike.Release(target, Side!, UnitName("Impactor")));
        Enter(LaunchStage.Falling, OrbitalStrike.FallSeconds, LaunchEvent.StrikeReleased);
    }

    /// <summary>What a mission or a test finds one of this pad's units by, such as SF_Rocket_Primeva_1.</summary>
    string UnitName(string part) => $"SF_{part}_{SideName}_{launches}";

    static bool Lost(Unit? unit) => unit == null || unit.disabled;

    void Enter(LaunchStage stage, float seconds, LaunchEvent raised)
    {
        if (stage == LaunchStage.Deploying) EndIntercept();
        state.Stage = stage;
        state.StageEnds = Now + seconds;
        Raise(raised);
    }

    void Settle()
    {
        state.Stage = LaunchStage.Waiting;
        SetDirtyBit(1);
        Changed(announce: false);
    }

    void End(LaunchEvent raised)
    {
        EndIntercept();
        state.Stage = LaunchStage.Waiting;
        state.StageEnds = 0;
        Raise(raised);
    }

    void Raise(LaunchEvent raised)
    {
        state.LastEvent = raised;
        state.EventCount++;
        SetDirtyBit(1);
        Changed(announce: true);
    }

    void EndIntercept()
    {
        Intercept?.StopListening();
        Intercept = null;
    }

    /// <summary>
    /// The map's own scenery rocket would look like one waiting to launch. The game brings a building down with the one it
    /// stands on, so the pad on that spot has to let go of the rocket first.
    /// </summary>
    void RemoveStockRocket()
    {
        foreach (Unit unit in UnitRegistry.allUnits.ToArray())
        {
            if (unit is Building && unit.definition.jsonKey == RaceUnits.StockRocketKey)
            {
                foreach (LaunchPad pad in All)
                {
                    unit.onDisableUnit -= pad.building.OnBuildingBelowCollapse;
                }

                ServerObjectManager.Destroy(unit.gameObject);
            }
        }
    }

    /// <summary>The server only tells the players it has at the time that the scenery rocket is gone, so one who joins later still has it from the map.</summary>
    static void HideStockRocket()
    {
        foreach (Building stock in FindObjectsByType<Building>(FindObjectsSortMode.None))
        {
            if (!stock.Identity.IsSpawned && stock.definition.jsonKey == RaceUnits.StockRocketKey)
            {
                stock.gameObject.SetActive(false);
            }
        }
    }

    public override bool SerializeSyncVars(NetworkWriter writer, bool initialState)
    {
        state.Write(writer);
        if (initialState)
        {
            writer.WriteSingleConverter(Time.timeSinceLevelLoad);
        }
        return true;
    }

    public override void DeserializeSyncVars(NetworkReader reader, bool initialState)
    {
        bool hadRadar = state.ReconUp;
        state = LaunchState.Read(reader);
        if (initialState)
        {
            SceneTimeOffset = Time.timeSinceLevelLoad - reader.ReadSingleConverter();
        }
        else if (hadRadar && !state.ReconUp && state.LastEvent != LaunchEvent.SatelliteLost)
        {
            LaunchAnnouncer.Announce(this, LaunchEvent.SatelliteLost);
        }
        Changed(announce: !initialState);
    }

    IEnumerator ShowCircle()
    {
        yield return RadarCircle.Run(this);
        circle = null;
    }

    void Changed(bool announce)
    {
        if (announce && state.EventCount != announced)
        {
            StarFrontPlugin.Log.LogInfo($"{SideName}: {state.LastEvent}, {state.Payload}, mission time {Now:F0} s");
            LaunchAnnouncer.Announce(this, state.LastEvent);
        }

        if (state.ReconUp && !GameManager.IsHeadless)
        {
            circle ??= StartCoroutine(ShowCircle());
        }

        announced = state.EventCount;
        RaceHud.PadsChanged();
    }
}
