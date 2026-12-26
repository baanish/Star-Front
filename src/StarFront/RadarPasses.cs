using UnityEngine;

namespace StarFront;

/// <summary>
/// The radar satellite's path over the ground: straight across the whole map, away beyond its edge for a while, then
/// back across on another line. The first pass carries on the way the rocket came, from the middle of the map outwards.
/// </summary>
internal sealed class RadarPasses
{
    /// <summary>Degrees between one pass and the next, on top of the turn back.</summary>
    const float Turn = 50;

    /// <summary>How wide it swings while away, as a multiple of its speed. Five minutes away takes it 44 to 81 km past the edge, which an antisatellite missile reaches.</summary>
    const float Swing = 2;

    /// <summary>How far each pass runs from the middle of the map, in metres, over and over.</summary>
    static readonly float[] Offsets = { 0, 20000, -20000 };

    readonly float speed, secondsAway, edge, firstHeading;
    int pass;
    bool away;
    float legStart, legSeconds;
    Vector2 start, end, along, next, nextAlong;

    internal RadarPasses(GlobalPosition from, float speed, float secondsAway)
    {
        this.speed = speed;
        this.secondsAway = secondsAway;
        edge = NetworkSceneSingleton<LevelInfo>.i.mapSize / 2;
        firstHeading = Mathf.Atan2(from.x, from.z) * Mathf.Rad2Deg;
        start = new Vector2(from.x, from.z);
        (_, end, along) = Line(0);
        legSeconds = (end - start).magnitude / speed;
    }

    /// <summary>Where it is over the ground this many seconds after reaching orbit. Asked for in order of time.</summary>
    internal Vector2 At(float time)
    {
        while (time - legStart >= legSeconds)
        {
            legStart += legSeconds;
            away = !away;
            if (away)
            {
                pass++;
                (next, _, nextAlong) = Line(pass);
                legSeconds = secondsAway;
            }
            else
            {
                (start, end, along) = Line(pass);
                legSeconds = (end - start).magnitude / speed;
            }
        }

        float part = (time - legStart) / legSeconds;
        return away ? Loop(part) : Vector2.Lerp(start, end, part);
    }

    /// <summary>A smooth curve out from the end of one pass and in to the start of the next.</summary>
    Vector2 Loop(float part)
    {
        float square = part * part, cube = square * part, reach = Swing * speed * secondsAway;
        return (2 * cube - 3 * square + 1) * end + (cube - 2 * square + part) * reach * along
            + (3 * square - 2 * cube) * next + (cube - square) * reach * nextAlong;
    }

    /// <summary>Where a pass crosses onto the map and off it, and its direction.</summary>
    (Vector2 On, Vector2 Off, Vector2 Along) Line(int number)
    {
        float heading = (firstHeading + number * (180 + Turn)) * Mathf.Deg2Rad;
        var direction = new Vector2(Mathf.Sin(heading), Mathf.Cos(heading));
        Vector2 middle = Offsets[number % Offsets.Length] * new Vector2(direction.y, -direction.x);
        float on = Mathf.Max(Crossing(middle.x, direction.x, -1), Crossing(middle.y, direction.y, -1));
        float off = Mathf.Min(Crossing(middle.x, direction.x, 1), Crossing(middle.y, direction.y, 1));
        return (middle + on * direction, middle + off * direction, direction);
    }

    /// <summary>How far along the line one pair of the map's edges is crossed, going on (-1) or off (1).</summary>
    float Crossing(float middle, float direction, int side) =>
        Mathf.Abs(direction) < 1e-5f ? side * float.MaxValue : (side * Mathf.Sign(direction) * edge - middle) / direction;
}
