using Mirage.Serialization;

namespace StarFront;

internal enum LaunchStage : byte { Waiting, OnPad, Climbing, Deploying, Falling }

internal enum Payload : byte { Recon, Strike }

internal enum LaunchEvent : byte { None, RolledOut, LostOnPad, LiftedOff, ShotDown, ReachedOrbit, SatelliteLost, StrikeLost, StrikeReleased }

/// <summary>
/// One side's launch as every peer sees it. The server writes it whole on each change, and a late joiner gets it with
/// the pad's spawn message. <see cref="EventCount"/> goes up with each event, so a peer announces each one once.
/// </summary>
internal struct LaunchState
{
    public LaunchStage Stage;
    public Payload Payload;
    /// <summary>Mission time the stage ends.</summary>
    public float StageEnds;
    public bool ReconUp;
    /// <summary>How far from the point below it the radar satellite sees, in metres.</summary>
    public float ReconRadius;
    public LaunchEvent LastEvent;
    public byte EventCount;

    public readonly void Write(NetworkWriter writer)
    {
        writer.WriteByte((byte)Stage);
        writer.WriteByte((byte)Payload);
        writer.WriteSingleConverter(StageEnds);
        writer.WriteBooleanExtension(ReconUp);
        writer.WriteSingleConverter(ReconRadius);
        writer.WriteByte((byte)LastEvent);
        writer.WriteByte(EventCount);
    }

    public static LaunchState Read(NetworkReader reader) => new()
    {
        Stage = (LaunchStage)reader.ReadByte(),
        Payload = (Payload)reader.ReadByte(),
        StageEnds = reader.ReadSingleConverter(),
        ReconUp = reader.ReadBooleanExtension(),
        ReconRadius = reader.ReadSingleConverter(),
        LastEvent = (LaunchEvent)reader.ReadByte(),
        EventCount = reader.ReadByte(),
    };
}
