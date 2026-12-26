"""ASM-9A Mjolnir, the antisatellite missile: two solid motors behind a jettisoned nose shroud, nose along +Z, top along +Y.

Stations are metres from the tail; the finished model has its origin at the middle. The wide first motor runs into the slimmer second through one drawn
fairing, so the outline has no step in it. Everything above the fairing works outside the air and has no fins.
"""
import numpy as np

from missile_materials import (AROUND, BROWN, CERAMIC, GHOST_GREY, GRIME, HANGING, MIRRORED, MOTOR_GREY, PORT, RED,
                               STARBOARD, STEEL, STENCIL, YELLOW, Folded, Skin,
                               polygon_distance)

LENGTH, WIDE, SLIM = 6.5, .3186, .2549
SIZE = (.85, .85, LENGTH)
# The finished model's origin is its middle: the tail's place along Z, and where the flame starts.
TAIL = -LENGTH / 2
EXHAUST = (0, 0, TAIL)
AFT, CONTROL, CASE, SPLIT, GUIDANCE, SHROUD, OGIVE = .02, .772, 3.321, 4.01, 4.772, 5.225, 5.271
SWELL = (3.349, 3.982)
TIP_RADIUS, TIP_JOINT = .042, 6.373
LUGS = (2.107, 3.186)
FIN_ANGLES = (45, 135, 225, 315)
FIN_ROOT, FIN_TIP, FIN_FOOT = .3399, .5955, .1204
FIN_CHORD, FIN_TIP_CHORD, FIN_TRAIL = .5877, .2903, .0368
NOZZLE_EXIT = .201
RACEWAY = 113
SEGMENTS = 72
# Where a ground trolley carries it, and views worth taking besides the studio's own.
SADDLES = (1.133, 3.137)
CLOSE_UPS = {
    "hero": ((-5.18, -4.05, 1.96), (-.79, 0, .57), 41, 9, (2560, 1600)),
    "side": ((0, -20, 1.45), (0, 0, .65), 96, 16, (2560, 900)),
    "tail": ((5.60, -2.90, 1.56), (1.63, .07, .63), 45, 11, (1600, 1000), (.70, -.66, .62)),
    "starboard": ((.35, 4.60, 1.42), (.42, 0, .70), 42, 9, (2560, 1200), (.50, .72, .72)),
}


def _ogive():
    """A tangent ogive blunted by a small ball: the profile from the shroud's shoulder to the tip."""
    total, r, b = LENGTH - OGIVE, SLIM, TIP_RADIUS
    lo, hi = total, total * 1.6
    for _ in range(60):
        sharp = (lo + hi) / 2
        arc = (r * r + sharp * sharp) / (2 * r)
        ball = sharp - np.sqrt((arc - b) ** 2 - (arc - r) ** 2)
        lo, hi = (sharp, hi) if sharp - ball + b < total else (lo, sharp)
    touch = ball - b * (sharp - ball) / (arc - b)
    x = (1 - np.linspace(1, 0, 15) ** 1.35) * (sharp - touch)
    points = [(OGIVE + d, np.sqrt(arc * arc - d * d) - (arc - r)) for d in x]
    first = np.arcsin(points[-1][1] / b)
    points += [(LENGTH - b + b * np.cos(a), b * np.sin(a)) for a in np.linspace(first, 0, 7)[1:]]
    return points


def outline():
    """(station, radius) for the whole painted skin, tail to tip."""
    a, b = SWELL
    # A cone with its ends rolled in: the slope rises and falls over the first and last third.
    f, roll = np.linspace(0, 1, 151), .30
    slope = np.clip(np.minimum(f, 1 - f) / roll, 0, 1)
    slope = np.cumsum(slope * slope * (3 - 2 * slope))
    swell = [(a + (b - a) * f[k], WIDE + (SLIM - WIDE) * slope[k] / slope[-1]) for k in range(0, 151, 10)]
    clamp = [(SPLIT - .014, SLIM), (SPLIT - .013, SLIM + .0031), (SPLIT + .013, SLIM + .0031), (SPLIT + .014, SLIM)]
    return [(AFT, .3016), (.0637, .3059), (.1133, .3115), (.1841, WIDE), (CONTROL, WIDE), (1.4161, WIDE), (2.4074, WIDE),
            *swell, *clamp, (4.39, SLIM), (GUIDANCE, SLIM), (SHROUD, SLIM), *_ogive()]


_STATIONS, _RADII = np.array(outline()).T


def body_radius(s):
    return np.interp(s, _STATIONS, _RADII)


def _spread(first, last, pitch):
    return np.linspace(first, last, max(round((last - first) / pitch), 1) + 1)


# A short-handled hammer, head up, on a disc of radius 1.
HAMMER = [(-.62, .20), (-.52, .56), (.52, .56), (.62, .20), (.46, .08), (.13, .08), (.10, -.52), (.17, -.56), (.17, -.68),
          (-.17, -.68), (-.17, -.56), (-.10, -.52), (-.13, .08), (-.46, .08)]


def hammer_patch(k, s, t, size, side):
    """The missile's emblem, size metres across: muted, a few plain shapes, a little worn."""
    p = k.window(s, t, size * .56, size * .56)
    x, y = p.x * side[0][0] / (size / 2), p.y * side[1][1] / (size / 2)
    r, shape = np.hypot(x, y), (len(p.rows), len(p.cols))
    worn = 1 - .30 * np.clip(k.noise(.0022, .0022, shape) * 1.5 - 2.3, 0, 1) - .10 * np.clip(k.noise(.02, .02, shape), 0, 1)
    fill = lambda d: p.fill(d * size / 2) * worn
    field = (.225, .255, .290)
    k.lay(p, fill(r - 1), field, .47, lift=.03)
    k.lay(p, fill(np.abs(r - .905) - .038), (.610, .620, .610))
    k.lay(p, fill(polygon_distance(x, y, HAMMER)), (.655, .660, .645))
    for cut in (np.maximum(np.abs(np.abs(x) - .36) - .025, np.abs(y - .32) - .25),
                np.maximum(np.minimum(np.minimum(np.abs(y + .10), np.abs(y + .24)), np.abs(y + .38)) - .022, np.abs(x) - .13)):
        k.lay(p, fill(cut), field)


BODY_SCALE, FOLD = 1016, SPLIT - .014


def body_skin(scale=BODY_SCALE):
    k = Skin(LENGTH, 2 * np.pi * WIDE, scale, body_radius, seed=7)
    # Structure is ghost grey; the two wound motor cases take a lighter thermal paint, and the shroud is bare ceramic.
    k.section(0, CONTROL, np.array(GHOST_GREY) * .965, .45)
    k.section(CONTROL, CASE, MOTOR_GREY, .40)
    k.section(CASE, SPLIT - .014, GHOST_GREY, .43)
    k.section(SPLIT - .014, SPLIT + .014, (.60, .59, .57), .36)
    k.section(SPLIT + .014, GUIDANCE, MOTOR_GREY, .40)
    k.section(GUIDANCE, SHROUD, np.array(GHOST_GREY) * 1.015, .43)
    k.section(SHROUD, LENGTH, CERAMIC, .34)
    k.section(TIP_JOINT, LENGTH, np.array(CERAMIC) * (.86, .85, .84), .30)
    clamp = k.hoop(SPLIT - .014, SPLIT + .014)
    k.lay(clamp, 1, metal=.9)

    k.winding(CONTROL + .012, CASE - .012, .0052, .020, 0)
    k.winding(SPLIT + .040, GUIDANCE - .040, .0044, .034, 0)
    k.winding(SPLIT + .040, GUIDANCE - .040, .0210, .018, 24)

    # Markings
    k.band(3.023, 3.077, BROWN)
    k.band(4.815, 4.869, YELLOW)
    for a, b in ((1.383, 1.463), (2.743, 2.823), (4.598, 4.670)):
        k.pinline(a)
        k.pinline(b)
        for t in (78, 160, 258, 340):
            k.text("LIFT HERE", (a + b) / 2, t, .0155, AROUND)
    for side, t, turn in ((PORT, 80, 1), (STARBOARD, 280, -1)):
        low = lambda s, drop: t + turn * np.degrees(drop / body_radius(s))
        k.text("ASM-9A MJOLNIR", 2.039, low(2.124, -.034), .046, side, weight=.17)
        k.text("GUIDED MISSILE, SPACE INTERCEPT", 2.039, low(2.124, .026), .0135, side)
        k.text("SERNO 00417", 2.039, low(2.124, .072), .034, side)
        begin = 2.648 if turn > 0 else 2.478
        k.note(["ROCKET MOTOR SECTION", "PN 71860-4410022-3", "SERNO 00417", "LOADED WT 1622 KG"], begin, t + turn * 4, .0105, side)
        begin = 3.782 if turn > 0 else 3.582
        k.note(["INTERSTAGE ASSY", "71860-4410130-1", "SERNO 00431"], begin, t + turn * 9, .0092, side)
        begin = 4.464 if turn > 0 else 4.274
        k.note(["SECOND STAGE MOTOR", "PN 71860-4410057-1", "SERNO 00398", "NO STEP"], begin, t + turn * 2, .0100, side)
        begin = 5.123 if turn > 0 else 4.973
        k.note(["GUIDANCE SECTION", "71860-4420010-7", "SERNO 00417"], begin, t + turn * 7, .0088, side)
        begin = 1.282 if turn > 0 else 1.112
        k.note(["CONTROL SECTION END", "TORQUE 14 NM", "SEE TO 21M-ASM9-2"], begin, t - turn * 16, .0085, side)
        hammer_patch(k, 4.128, t - turn * 4, .078, side)
    for t in (92, 212, 332):
        k.text("NO LIFT", .153, t, .020, AROUND)
        k.text("NO HANDLING", SHROUD + .042, t - 14, .0125, AROUND)
    for t in (38, 322):
        side = PORT if t < 180 else STARBOARD
        for s in (2.358, 2.936):
            k.outline(s, t, .059, .059)
            k.text("SWAY BRACE", s, t, .0062, side, cut=False)
    k.placard(1.575, 86, .048, .026, lines=5)
    k.placard(4.964, 118, .026, .016, lines=3)
    k.placard(1.575, 274, .048, .026, lines=5, basis=STARBOARD)
    k.placard(.913, 66, .030, .014, face=RED, metal=0, rough=.4, lines=2)

    # Aft control section
    k.joint(CONTROL)
    k.ring_of(k.screw, CONTROL - .016, 56, 3.2, size=.0115, painted=.35)
    k.joint(.088, .0012)
    k.ring_of(k.screw, .088 + .014, 40, 4.5, size=.0070, painted=.8)
    k.panel(.425, 88, .135, .088, painted=.45, shade=.02)
    k.panel(.425, 270, .135, .088, painted=.45, shade=-.02)
    k.panel(.425, 180, .099, .071, painted=.45)
    k.fade(.595, AFT, amount=.26)

    # Joints of the first motor and the fairing
    k.joint(CASE)
    k.ring_of(k.screw, CASE + .016, 56, 3.2, size=.0115, painted=.35)
    k.ring_of(k.screw, CASE - .017, 56, 0, size=.0085, painted=.75)
    for s in (CASE + .051, CASE + .067, SPLIT - .099, SPLIT - .083):
        k.ring_of(k.rivet, s, 84, 2.1 if s in (CASE + .067, SPLIT - .083) else 0)
    for t in (30, 120, 210, 300):
        k.seam(CASE, SPLIT - .016, t)
        for s in _spread(CASE + .092, SPLIT - .124, .0235):
            for side in (-1, 1):
                k.rivet(s, t + side * 1.9)
    k.panel(3.661, 58, .088, .065, corner=.028, pitch=.040, size=.0070)
    k.panel(3.661, 240, .088, .065, corner=.028, pitch=.040, size=.0070)

    # Stage separation plane and the second motor
    k.joint(SPLIT - .0148, .0010)
    k.joint(SPLIT + .0148, .0010)
    k.ring_of(k.screw, SPLIT + .028, 52, 0, size=.0075, painted=.6)
    k.joint(GUIDANCE)
    k.ring_of(k.screw, GUIDANCE - .014, 46, 3.5, size=.0095, painted=.45)
    k.ring_of(k.screw, GUIDANCE + .014, 46, 0, size=.0095, painted=.35)

    # Guidance section: covers, flush antennas and the ports of the attitude thrusters
    k.panel(5.05, 78, .139, .105, corner=.020, pitch=.036, size=.0078, painted=.35, shade=.025)
    k.panel(5.05, 200, .139, .105, corner=.020, pitch=.036, size=.0078, painted=.35)
    k.panel(5.05, 282, .139, .105, corner=.020, pitch=.036, size=.0078, painted=.35, shade=-.02)
    for t in (32, 144, 250, 346):
        p = k.window(5.155, t, .046, .031)
        d = p.box(0, 0, .034, .018, .006)
        k.lay(p, .3 * np.exp(-np.abs(d) / .002), GRIME)
        k.lay(p, p.fill(d), (.30, .305, .30), .55, lift=.15)
        for x in (-.027, .027):
            k.screw(5.155 + x, t, .0042, 0, False)
    for t in (45, 135, 225, 315):
        for s in (4.92, 4.956):
            p = k.window(s, t, .028, .028)
            d = p.disc(.0088)
            k.lay(p, np.exp(-np.maximum(d, 0) / .004) * .25, GRIME)
            k.lay(p, p.fill(d - .0042), STEEL, .35, .9)
            k.lay(p, p.fill(d), (.03, .03, .03), .7, 0, -.8)

    # Shroud: a two-piece shell with its tip cap
    k.joint(SHROUD, .0013)
    k.ring_of(k.screw, SHROUD + .012, 34, 5, size=.0065, painted=0, tail=False)
    for t in (58, 238):
        k.seam(SHROUD, TIP_JOINT, t, .0006, .25)
    k.joint(TIP_JOINT, .0010, wear=.4)
    k.ring_of(k.screw, TIP_JOINT - .008, 12, 13, size=.0045, painted=0, tail=False)
    k.fade(6.174, LENGTH, amount=.10)
    k.finish()
    return k


FIN_SHEET = (.623, .283)


def fin_skin(scale=1800):
    """Four faces up one sheet: both sides of an upper fin, then of a lower one, whose lettering is turned to read upright.
    Across is chord from the trailing edge, up is span."""
    w, h = FIN_SHEET
    k = Skin(w, 4 * h, scale, base=np.array(GHOST_GREY) * .985, rough=.43, seed=11)
    for floor, basis in ((0, MIRRORED), (h, STARBOARD), (2 * h, HANGING), (3 * h, PORT)):
        k.text("NO STEP", .212, floor + .167, .0145, basis)
        k.note(["71860-4430021-3"], .180 if basis[0][0] > 0 else .345, floor + .042, .0060, basis)
        k.seam(0, w, floor + .012, .0007, .3)
        for s in _spread(.040, .540, .030):
            k.screw(s, floor + .006, .0052, .7, False)
        k.lay(*(lambda p: (p, p.fill(p.y + .008) * .55))(k.window(w / 2, floor + FIN_TIP - FIN_ROOT, w / 2, .02)), STENCIL, .5)
        # A bare titanium strip along the swept edge, where paint would burn off.
        p = k.window(w / 2, floor + h / 2, w / 2, h / 2)
        ax, ay, bx, by = FIN_CHORD, 0, FIN_TRAIL + FIN_TIP_CHORD, FIN_TIP - FIN_ROOT
        run = np.hypot(bx - ax, by - ay)
        inside = ((ax - (p.x + w / 2)) * (by - ay) + (p.y + h / 2 - ay) * (bx - ax)) / run
        k.lay(p, p.fill(inside - .0075), (.585, .570, .545), .36, .85)
    k.finish(1.3)
    return k


def race_reach(half_width, height):
    """Metres round the cable cover's section to each of its corners."""
    return np.cumsum([0] + [np.hypot((b[0] - a[0]) * half_width, (b[1] - a[1]) * height) for a, b in zip(RACE_SECTION, RACE_SECTION[1:])])


def raceway_skin(half_width, height, scale=2400):
    """One length of cable cover unrolled, repeated along both of them: flange, side, top, side, flange."""
    reach = race_reach(half_width, height)
    girth, flange = reach[-1], (reach[1] + reach[2]) / 2
    k = Skin(RACE_LENGTH, girth, scale, base=np.array(GHOST_GREY) * .99, rough=.45, seed=20)
    for s in (0, RACE_LENGTH):
        p = k.window(s, girth / 2, .02, girth / 2)
        d = np.abs(p.x)
        k.lay(p, .35 * np.exp(-d / .004), GRIME)
        k.lay(p, p.fill(d - .0006), (.06, .06, .06), .8, lift=-.5)
    for t in (flange, girth - flange):
        for s in _spread(.0367, RACE_LENGTH - .0367, .0734):
            k.screw(s, t, .0068, .35)
    k.finish(1.2)
    return k


class Shape:
    """Vertices, faces and texture coordinates gathered for one mesh."""

    def __init__(self):
        self.vertices, self.faces, self.uvs = [], [], []

    def grid(self, points, uv, flip=False):
        """Quads over a rows by columns net, dropping the corners that meet at a point."""
        points = np.asarray(points, float)
        rows, cols = points.shape[:2]
        start = len(self.vertices)
        self.vertices.extend(points.reshape(-1, 3).tolist())
        for i in range(rows - 1):
            for j in range(cols - 1):
                corners = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                kept = [c for n, c in enumerate(corners) if np.linalg.norm(points[c] - points[corners[n - 1]]) > 1e-7]
                if len(kept) < 3:
                    continue
                if flip:
                    kept.reverse()
                self.faces.append([start + a * cols + b for a, b in kept])
                self.uvs.extend(tuple(uv(a, b)) for a, b in kept)
        return self

    def lathe(self, profile, segments=SEGMENTS, uv=None, at=None):
        """Revolve (station, radius) points. The outside is on the right of travel towards the nose."""
        angles = np.linspace(0, 2 * np.pi, segments + 1)
        net = np.array([[(r * np.sin(a), r * np.cos(a), s) for a in angles] for s, r in profile])
        if at is not None:
            net = net @ np.asarray(at)[:3, :3].T + np.asarray(at)[:3, 3]
        return self.grid(net, uv or (lambda i, j: (i / len(profile), j / segments)))


def radial(angle, station, height):
    """A frame standing on the body at an angle: its Z points outwards, its X towards the nose."""
    a = np.radians(angle)
    m = np.eye(4)
    out = np.array((np.sin(a), np.cos(a), 0))
    m[:3, 0], m[:3, 2] = (0, 0, 1), out
    m[:3, 1] = np.cross(m[:3, 2], m[:3, 0])
    m[:3, 3] = out * height + (0, 0, station)
    return m


def body(skin=None):
    """The painted airframe in two lengths that meet under the clamp band, matching the fold in its skin."""
    skin = skin or Folded(Skin(LENGTH, 2 * np.pi * WIDE, 60, body_radius), FOLD)
    profile = outline()
    cut = next(i for i, (s, r) in enumerate(profile) if abs(s - FOLD) < 1e-6)
    shape = Shape()
    for ahead, first, points in ((False, 0, profile[:cut + 1]), (True, cut, profile[cut:])):
        shape.lathe(points, uv=lambda i, j, a=ahead, f=first: skin.uv(_STATIONS[f + i], j / SEGMENTS, a))
    return shape


def _aft_profile():
    """From the hidden middle of the motor out through throat, exit cone and lip, then across the aft plate to the skirt."""
    bell = [(.3399 * k, .0708 + (NOZZLE_EXIT - .0708) * (1 - k) ** .80) for k in np.linspace(1, 0, 11)]
    return [(.4418, 0), (.439, .1105), (.3852, .0736), (.3597, .0687), *bell,
            (-.0008, NOZZLE_EXIT + .005), (.0008, NOZZLE_EXIT + .0071), (.034, NOZZLE_EXIT + .0021), (.0347, .2124),
            (.0347, .2875), (.0304, .2914), (AFT, .2929), (AFT - .0007, .3005), (AFT, .3016)]


_AFT_POINTS = np.array(_aft_profile())
_AFT_REACH = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(_AFT_POINTS, axis=0).T))])


def aft_end():
    return Shape().lathe(_AFT_POINTS.tolist(), 64, uv=lambda i, j: (_AFT_REACH[i] / _AFT_REACH[-1], j / 64))


def aft_skin(scale=1130):
    """The nozzle and aft plate opened out: across runs from the motor's middle, out of the cone, to the skirt."""
    k = Skin(_AFT_REACH[-1], 2 * np.pi * .283, scale, lambda s: np.interp(s, _AFT_REACH, _AFT_POINTS[:, 1]),
             base=np.array(GHOST_GREY) * .95, rough=.46, seed=31)
    throat, cone, lip, foot, plate = _AFT_REACH[[3, 4, 14, 17, 19]]
    k.section(0, cone + .014, (.200, .195, .190), .55)
    k.section(cone + .014, lip, (.345, .315, .280), .82)
    k.section(lip, foot, (.560, .530, .490), .38)
    k.lay(k.hoop(lip, foot), 1, metal=.9)
    # Laps of the ablative cone, darkening towards the throat. The round is unfired, so nothing is sooted.
    k.winding(cone + .017, lip - .006, .0072, .10)
    for s in (cone + .014, cone + .163):
        k.joint(s, .0009, .5, 0)
    p = k.hoop(throat, lip)
    k.lay(p, .44 + .022 * k.noise(.31, .0075, (len(p.rows), len(p.cols))) - .20 * (p.x - throat) / (lip - throat), (.090, .085, .080), .85)
    k.ring_of(k.screw, plate - .014, 34, 5, size=.0095, painted=.3, tail=False)
    k.finish()
    return k


def fin(angle):
    """A thin six-sided fin with sharp edges, standing just clear of its foot."""
    base = 2 * FIN_SHEET[1] if 90 < angle < 270 else 0
    chord = lambda f: FIN_CHORD + (FIN_TIP_CHORD - FIN_CHORD) * f
    thick = lambda f: .0096 + (.0042 - .0096) * f
    m = radial(angle, FIN_FOOT, 0)
    span = np.array((0, 1))
    stations = ((0, .0006), (.26, 1), (.70, 1), (1, .0004))
    shape = Shape()
    w, h = FIN_SHEET
    tall = FIN_TIP - FIN_ROOT

    def point(f, c, side):
        half = max(stations[c][1] * thick(f), .0004) if stations[c][1] == 1 else stations[c][1]
        return m[:3, :3] @ (FIN_TRAIL * f + chord(f) * stations[c][0], side * half, FIN_ROOT + tall * f) + m[:3, 3]

    for side, floor in ((-1, h), (1, 0)):
        net = [[point(f, c, side) for c in range(4)] for f in span]
        shape.grid(net, lambda i, j: ((FIN_TRAIL * i + chord(i) * stations[j][0]) / w, (base + floor + tall * i) / (4 * h)), side < 0)
    for f in (0, 1):
        net = [[point(f, c, side) for c in range(4)] for side in (-1, 1)]
        shape.grid(net, lambda i, j: (.8, .048), f == 1)
    for c in (0, 3):
        net = [[point(f, c, side) for f in span] for side in (-1, 1)]
        shape.grid(net, lambda i, j: (.8, .048), c == 0)
    return shape


def strip(angle, stations, section, uv):
    """Sweep a (half width, height) section along the body's own curve. Stations give width and height factors."""
    rows = []
    for s, wide, tall in stations:
        r = body_radius(s)
        rows.append([((r + y * tall) * np.sin(a), (r + y * tall) * np.cos(a), s)
                     for x, y in section for a in (np.radians(angle) + x * wide / r,)])
    net = np.array(rows)
    shape = Shape().grid(net, uv)
    for end, flip in ((0, True), (len(net) - 1, False)):
        foot = net[end].copy()
        foot[:, :2] *= ((body_radius(stations[end][0]) - .004) / np.linalg.norm(foot[:, :2], axis=1))[:, None]
        shape.grid(np.array([net[end], foot]) if not flip else np.array([foot, net[end]]), lambda i, j: (.01, .5))
    return shape


def fin_foot(angle):
    """The low fairing over a fin actuator, tapering into the body at both ends."""
    f = np.linspace(-1, 1, 11)
    section = [(np.sin(a), np.cos(a) ** .8 * 1.0 - .08) for a in np.linspace(-1.5, 1.5, 11)]
    middle, half = .406, .314
    stations = []
    for k in f:
        x = np.sign(k) * abs(k) ** .7
        ease = np.sqrt(max(1 - abs(x) ** 2.6, .0025))
        stations.append((middle + half * x, .034 * max(ease, .12), .019 * ease))
    return strip(angle, stations, section, lambda i, j: (.30 + .003 * i, .01 + .002 * j))


RACE_SECTION = [(-1, -.1), (-1, .13), (-.60, .15), (-.54, .72), (-.47, .90), (-.36, 1),
                (.36, 1), (.47, .90), (.54, .72), (.60, .15), (1, .13), (1, -.1)]


def raceway(s0, s1, half_width, height):
    reach = race_reach(half_width, height)
    reach = reach / reach[-1]
    inner = [s for s in _STATIONS if s0 + .11 < s < s1 - .11 and abs(s - SPLIT) > .028]
    stations = [(s0, .86, .10), (s0 + .017, .95, .22), (s0 + .099, 1, 1), *((s, 1, 1) for s in inner), (s1 - .099, 1, 1), (s1 - .017, .95, .22), (s1, .86, .10)]
    section = [(x * half_width, y * height) for x, y in RACE_SECTION]
    tile = (s1 - s0) / max(round((s1 - s0) / RACE_LENGTH), 1)
    return strip(RACEWAY, stations, section, lambda i, j: ((stations[i][0] - s0) / tile, reach[j]))


RACE_LENGTH = .3435
RACEWAYS = ((.857, 3.974, .040, .019), (4.053, 4.737, .033, .016))


def lug(station, angle):
    """A forged bail lug screwed into its flush boss."""
    boss = Shape().lathe([(-.0142, .0524), (.0031, .0524), (.0048, .0503), (.0048, .0269), (.0014, .0255), (.0014, 0)], 32,
                         at=radial(angle, station, WIDE))
    # The lathe turns about its own Z, which the frame points outwards.
    turns = np.linspace(-.18, np.pi + .18, 13)
    section = [(np.cos(a) * .0088, np.sin(a) * .0142) for a in np.linspace(0, 2 * np.pi, 9)]
    m = radial(angle, station, WIDE + .0021)
    net = np.array([[m[:3, :3] @ (np.cos(t) * (.029 + u), v, np.sin(t) * (.029 + u)) + m[:3, 3] for u, v in section] for t in turns])
    bail = Shape().grid(net, lambda i, j: (i / 12, j / 8), True)
    return boss, bail


def shapes(skin=None):
    """Every mesh by name, with the material it wears."""
    parts = [("body", body(skin), "body")]
    parts.append(("aft_end", aft_end(), "aft_end"))
    for n, angle in enumerate(FIN_ANGLES):
        parts += [(f"fin_{n}", fin(angle), "fin"), (f"fin_foot_{n}", fin_foot(angle), "fin"),
                  (f"fin_shaft_{n}", Shape().lathe([(-.006, .0177), (.0234, .0177), (.0234, 0)], 16, at=radial(angle, .411, WIDE)), "steel")]
    for n, (s0, s1, half, tall) in enumerate(RACEWAYS):
        parts.append((f"raceway_{n}", raceway(s0, s1, half, tall), "raceway"))
    # One pair on top for a carrier above it, one underneath for a carrier below it.
    for n, (station, angle) in enumerate((station, angle) for angle in (0, 180) for station in LUGS):
        boss, bail = lug(station, angle)
        parts += [(f"lug_boss_{n}", boss, "boss"), (f"lug_{n}", bail, "steel")]
    return parts


def triangles(parts):
    return sum(len(f) - 2 for _, shape, _ in parts for f in shape.faces)


def materials():
    """Four painted sheets and two plain tones, as (material by name, the folded body skin)."""
    from missile_materials import plain_material, skin_material
    half, tall = RACEWAYS[0][2:]
    skin = Folded(body_skin(), FOLD)
    return {"body": skin_material("asat_body", skin), "fin": skin_material("asat_fin", fin_skin()),
            "aft_end": skin_material("asat_aft_end", aft_skin()), "raceway": skin_material("asat_raceway", raceway_skin(half, tall)),
            "steel": plain_material("asat_steel", (.355, .335, .305), .40, .9),
            "boss": plain_material("asat_boss", (.52, .52, .51), .42, .7)}, skin


def build(collection, scale=None):
    """The root object at the missile's middle, whose children are the meshes, and the triangle count.
    The sheets have one fixed size, so scale is unused."""
    import bpy
    wear, skin = materials()
    parts = shapes(skin)
    root = bpy.data.objects.new("asat_missile", None)
    collection.objects.link(root)
    for name, shape, look in parts:
        mesh = bpy.data.meshes.new(f"asat_{name}")
        mesh.from_pydata([(x, y, z + TAIL) for x, y, z in shape.vertices], [], shape.faces)
        layer = mesh.uv_layers.new(name="skin")
        layer.data.foreach_set("uv", np.array(shape.uvs, np.float32).ravel())
        mesh.materials.append(wear[look])
        mesh.shade_smooth()
        obj = bpy.data.objects.new(f"asat_{name}", mesh)
        _weld(mesh)
        mesh.set_sharp_from_angle(angle=np.radians(24 if look in ("fin", "raceway") else 32))
        obj.parent = root
        collection.objects.link(obj)
    return root, triangles(parts)


def _weld(mesh):
    import bmesh
    b = bmesh.new()
    b.from_mesh(mesh)
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-6)
    b.to_mesh(mesh)
    b.free()
