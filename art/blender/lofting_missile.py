"""The lofting air-to-air missile: one straight body behind a long pointed radome, steered by four tail fins.

Stations are metres from the tail. The finished meshes have their nose along +Z, their top along +Y and their
origin at the middle of the length. There are no strakes or mid wings on purpose: the long clean body carries the lift.
"""
import numpy as np

from asat_missile import Shape, radial, triangles
from missile_materials import (AROUND, BROWN, CERAMIC, GHOST_GREY, GRIME, HANGING, MIRRORED, MOTOR_GREY, PORT,
                               STARBOARD, STEEL, STENCIL, YELLOW, Folded, Skin, plain_material, skin_material)

DESIGNATION, NAME, SERIAL = "AAM-44", "BIFROST", "00263"
LENGTH, RADIUS = 4.40, .180
FIN_SQUARE, FIN_SPAN = .566, .800
TRIANGLES = 13732
EXHAUST_POINT, EXHAUST_RADIUS = (0, 0, -LENGTH / 2), .100

AFT, RING, DRAW_IN = .003, .056, .165
CONTROL, CASE, GUIDANCE, RADOME = .540, 2.420, 2.900, 3.370
TIP_JOINT, TIP_RADIUS = 4.372, .009
LUGS = (1.550, 2.312)
FIN_ANGLES = (45, 135, 225, 315)
FIN_ROOT, FIN_TIP, FIN_FOOT, HUB = .186, FIN_SPAN / 2, .135, .305
FIN_CHORD, FIN_TIP_CHORD, FIN_SWEEP = .355, .190, -.090
COVER_ANGLES, COVER_LENGTH = (-38, 38), .454
COVERS = tuple(.572 + i * (COVER_LENGTH + .0035) for i in range(5))
SEGMENTS, BODY_SCALE = 72, 1800

# Where a ground trolley carries it, and views worth taking besides the studio's own.
SADDLES = (.98, 2.66)
CLOSE_UPS = {
    "name": ((-.62, -1.90, 1.28), (.18, 0, .75), 50, 11, (1600, 1000)),
    "starboard": ((-.75, 5.20, 1.40), (.02, 0, .66), 36, 11, (2560, 1060), (-.55, .62, .70)),
    "nose": ((-2.75, -1.45, 1.20), (-1.42, 0, .75), 50, 11, (1600, 1000)),
    "aft": ((3.30, -.62, 1.02), (2.02, .02, .735), 50, 11, (1600, 1000), (.86, -.46, .36)),
}


def _ogive():
    """A tangent ogive with a very small round tip: the profile from the radome joint forward."""
    total, r, b = LENGTH - RADOME, RADIUS, TIP_RADIUS
    lo, hi = total, total * 1.6
    for _ in range(60):
        sharp = (lo + hi) / 2
        arc = (r * r + sharp * sharp) / (2 * r)
        ball = sharp - np.sqrt((arc - b) ** 2 - (arc - r) ** 2)
        lo, hi = (sharp, hi) if sharp - ball + b < total else (lo, sharp)
    touch = ball - b * (sharp - ball) / (arc - b)
    x = (1 - np.linspace(1, 0, 17) ** 1.25) * (sharp - touch)
    points = [(RADOME + d, np.sqrt(arc * arc - d * d) - (arc - r)) for d in x]
    first = np.arcsin(points[-1][1] / b)
    return points + [(LENGTH - b + b * np.cos(a), b * np.sin(a)) for a in np.linspace(first, 0, 6)[1:]]


def outline():
    """(station, radius) for the whole painted skin, tail to tip."""
    f = np.linspace(0, 1, 7)
    draw = [(RING + .002 + (DRAW_IN - RING - .002) * k, .1655 + (RADIUS - .1655) * (1 - (1 - k) ** 2)) for k in f]
    return [(AFT, .1620), (AFT + .003, .1650), (RING - .002, .1650), *draw, (CONTROL, RADIUS), (1.4, RADIUS),
            (LENGTH / 2, RADIUS), (CASE, RADIUS), (GUIDANCE, RADIUS), *_ogive()]


_STATIONS, _RADII = np.array(outline()).T


def body_radius(s):
    return np.interp(s, _STATIONS, _RADII)


def _spread(first, last, pitch):
    return np.linspace(first, last, max(round((last - first) / pitch), 1) + 1)


def bridge_emblem(k, s, t, size, basis):
    """The unit patch: a pale arched bridge over two lines of water on a navy disc."""
    navy, rim, pale = (.225, .255, .290), (.610, .620, .610), (.655, .660, .645)
    p = k.window(s, t, size * .56, size * .56)
    (ax, ay), (bx, by) = basis
    half = size / 2
    u, v = (ax * p.x + ay * p.y) / half, (bx * p.x + by * p.y) / half
    edge = np.hypot(u, v) - 1
    worn = 1 - .30 * np.clip(k.noise(.0022, .0022, edge.shape) * 1.5 - 2.3, 0, 1) - .10 * np.clip(k.noise(.02, .02, edge.shape), 0, 1)
    k.lay(p, p.fill(edge * half) * worn, navy, .47, lift=.03)
    k.lay(p, p.fill((np.abs(edge + .095) - .038) * half) * worn, rim)
    road = v - (.36 - .46 * u * u)
    opening = np.hypot(u / .36, (v + .40) / .50) - 1
    for side in (-1, 1):
        opening = np.minimum(opening, np.hypot((u - side * .625) / .150, (v + .40) / .25) - 1)
    bridge = np.maximum.reduce([road, -.40 - v, edge + .20, -opening * .30, .026 - np.abs(road + .125)])
    water = np.minimum.reduce([np.maximum(np.abs(v + .545) - .034, np.abs(u) - .60), np.maximum(np.abs(v + .690) - .034, np.abs(u) - .36)])
    k.lay(p, p.fill(np.minimum(bridge, water) * half) * worn, pale)


def body_skin():
    k = Skin(LENGTH, 2 * np.pi * RADIUS, BODY_SCALE, body_radius, seed=17)
    grey = np.array(GHOST_GREY)
    k.section(0, RING, grey * .955, .46)
    k.section(RING, CONTROL, grey * .985, .45)
    k.section(CONTROL, CASE, MOTOR_GREY, .40)
    k.section(CASE, GUIDANCE, grey * 1.005, .43)
    k.section(GUIDANCE, RADOME, grey * 1.045, .43)
    k.section(RADOME, LENGTH, np.array(CERAMIC) * (.985, .972, .945), .33)
    k.winding(CONTROL + .034, CASE - .034, .0060, .012, 0)

    # Bands and section joints, each joint with its screws inside a pair of lift lines.
    for a in (.690, 2.222):
        k.band(a, a + .046, BROWN)
    k.band(2.478, 2.528, YELLOW)
    for a, b in ((.584, .660), (2.300, 2.376), (2.944, 3.020)):
        k.pinline(a)
        k.pinline(b)
        for t in (84, 156, 204, 276):
            k.text("LIFT HERE", (a + b) / 2, t, .0155, AROUND)
    for s, bare in ((CONTROL, .35), (CASE, .55), (GUIDANCE, .45)):
        k.joint(s)
        k.ring_of(k.screw, s - .015, 36, 5, size=.0112, painted=bare)
        k.ring_of(k.screw, s + .015, 36, 0, size=.0088, painted=.75)

    for side, t, turn in ((PORT, 82, 1), (STARBOARD, 278, -1)):
        low = lambda drop: t + turn * np.degrees(drop / RADIUS)
        k.text(f"{DESIGNATION} {NAME}", 1.500, low(-.034), .054, side, weight=.17)
        k.text("GUIDED MISSILE, AIR INTERCEPT", 1.500, low(.022), .0135, side)
        k.text(f"SERNO {SERIAL}", 1.500, low(.064), .034, side)
        begin = lambda fore, aft: fore if turn > 0 else aft
        k.note(["PROPULSION SECTION", "PN 71860-5510022-1", f"SERNO {SERIAL}", "DO NOT ROLL ON FINS"], begin(2.170, 1.985), t + turn * 5, .0105, side)
        k.note(["WARHEAD SECTION", "71860-5530104-2", "SERNO 00251"], begin(2.850, 2.655), t + turn * 2, .0120, side)
        k.note(["GUIDANCE SECTION", "71860-5520010-3", f"SERNO {SERIAL}"], begin(3.330, 3.180), t + turn * 1, .0095, side)
        k.note(["CONTROL SECTION", "71860-5540021-5", "SERNO 00277"], begin(.480, .345), t + turn * 8, .0090, side)
        bridge_emblem(k, 3.092, t, .078, side)
        k.placard(1.070, low(.010), .044, .024, lines=5, basis=side)
    for t in (90, 180, 270):
        k.text("NO LIFT", .108, t, .026, AROUND)
    for t in (90, 270):
        k.text("NO LIFT", 3.424, t, .013, AROUND)
    for t in (22, 338):
        for s in (1.735, 2.127):
            k.outline(s, t, .034, .017)

    # Strongback along the top, tying the two lug plates together
    for t in (9.6, 350.4):
        k.seam(LUGS[0] + .062, LUGS[1] - .062, t, .0009, .4)
    for t in (6, 354):
        for s in _spread(LUGS[0] + .080, LUGS[1] - .080, .026):
            k.screw(s, t, .0072, .55, False)
    for s in LUGS:
        p = k.window(s, 0, .07, .05)
        k.lay(p, p.fill(p.box(0, 0, .062, .042, .006)), np.array(GHOST_GREY) * 1.02, .42)
        k.panel(s, 0, .062, .042, corner=.006, pitch=.040, size=.0095, painted=.15, shade=.03)
    p = k.window(1.931, 0, .05, .02)
    d = p.box(0, 0, .030, .009, .004)
    k.lay(p, p.fill(d - .002), STEEL, .4, .85)
    k.lay(p, p.fill(d), (.045, .045, .045), .7, 0, -.5)

    # Tail: the separate end ring, the fin hubs' clearance and two servo covers
    k.joint(RING, .0016, 1.0, .5)
    for t in FIN_ANGLES:
        p = k.window(HUB, t, .06, .06)
        d = p.disc(.0415)
        k.lay(p, .34 * np.exp(-np.abs(d) / .004), GRIME)
        k.lay(p, p.fill(d), (.07, .068, .065), .8, 0, -.6)
    for t in (90, 270):
        k.panel(.245, t, .060, .044, corner=.008, pitch=.036, size=.0085, painted=.4, shade=.02)
    k.panel(.300, 180, .090, .044, corner=.008, pitch=.040, size=.0085, painted=.4)

    # Warhead: lengthwise skin laps and four flush fuze antennas
    for t in (36, 144, 216, 324):
        k.seam(CASE + .030, GUIDANCE - .030, t, .0006, .22)
    for t in (58, 122, 238, 302):
        p = k.window(2.700, t, .10, .025)
        d = p.box(0, 0, .078, .0065, .002)
        k.lay(p, .28 * np.exp(-np.abs(d) / .0022), GRIME)
        k.lay(p, p.fill(d), (.400, .398, .380), .38, 0, .10)
        k.lay(p, p.fill(np.abs(d) - .0004), (.12, .12, .115), .8, 0, -.3)
        for s in (2.618, 2.782):
            k.screw(s, t, .0050, .3, False)

    # Guidance section and radome
    k.panel(3.180, 124, .095, .048, corner=.010, pitch=.040, size=.0082, painted=.35, shade=.02)
    k.panel(3.180, 236, .095, .048, corner=.010, pitch=.040, size=.0082, painted=.35, shade=-.02)
    k.joint(RADOME, .0014, .8, .5)
    k.ring_of(k.screw, RADOME - .013, 24, 7, size=.0075, painted=.5, tail=False)
    k.section(RADOME, RADOME + .026, (.690, .675, .640), .42)
    k.joint(RADOME + .026, .0008, .4, .25)
    p = k.hoop(RADOME, TIP_JOINT)
    shape = (len(p.rows), len(p.cols))
    rubs = np.clip(k.noise(.16, .0035, shape) + .5 * k.noise(.03, .0035, shape) - 1.3, 0, 1.2)
    k.lay(p, .042 * rubs, GRIME)
    belly = np.clip(-np.cos(p.y / RADIUS) * 1.4 - .1, 0, 1) * np.clip(.6 + .5 * k.noise(.09, .05, shape), 0, 1.4)
    k.lay(p, .09 * belly, GRIME, .42)
    nicks = np.clip((k.noise(.0045, .0028, shape) - 3.25) * 5, 0, 1)
    k.lay(p, .45 * nicks, (.30, .275, .24), .6, lift=-.05)
    k.fade(4.10, TIP_JOINT, amount=.12)
    k.section(TIP_JOINT, LENGTH, (.560, .540, .505), .30)
    k.lay(k.hoop(TIP_JOINT, LENGTH), 1, metal=.9)
    k.joint(TIP_JOINT, .0010, .4, 0)
    # Handling: dirt drawn aft of each joint, a few stains, and scuffs low on the body where it rides on cradles
    for s in (CONTROL, CASE, GUIDANCE, RADOME):
        p = k.hoop(s - .20, s)
        run = np.clip(k.noise(.30, .0055, (len(p.rows), len(p.cols))) - .55, 0, 1.6)
        k.lay(p, .10 * run * np.exp((p.x - s) / .060), GRIME)
    p = k.hoop(RING, RADOME)
    shape = (len(p.rows), len(p.cols))
    low = np.clip(-np.cos(p.y / RADIUS) + .35, 0, 1)
    k.lay(p, np.clip(k.noise(.075, .020, shape) + .5 * k.noise(.012, .006, shape) - 1.75, 0, 1) * (.02 + .10 * low), GRIME)
    k.lay(p, np.clip((k.noise(.0040, .0022, shape) - 3.3) * 6, 0, 1) * .7, STEEL, .45, .5, -.06)
    k.fade(.34, AFT, amount=.07)
    k.finish()
    return k


def body(skin):
    shape, points = Shape(), outline()
    middle = int(np.argmin(np.abs(_STATIONS - LENGTH / 2)))
    for ahead, part in enumerate((points[:middle + 1], points[middle:])):
        shape.lathe(part, SEGMENTS, lambda i, j: skin.uv(part[i][0], j / SEGMENTS, ahead))
    return shape


FIN_SHEET, FIN_LEFT = (.470, .232), .100


def _fin_chord(f):
    return FIN_CHORD + (FIN_TIP_CHORD - FIN_CHORD) * f


def fin_skin(scale=2200):
    """Four faces up one sheet: both sides of an upper fin, then of a lower one, whose lettering is turned to read upright.
    Across is chord, trailing edge to the left, up is span. All four fins wear it, so it carries a part number and no serial."""
    w, h = FIN_SHEET
    tall = FIN_TIP - FIN_ROOT
    k = Skin(w, 4 * h, scale, base=np.array(GHOST_GREY) * 1.01, rough=.43, seed=41)
    for floor, basis in ((0, MIRRORED), (h, STARBOARD), (2 * h, HANGING), (3 * h, PORT)):
        middle = lambda up: FIN_LEFT + FIN_SWEEP * up / tall + _fin_chord(up / tall) / 2
        k.text("NO STEP", middle(.128), floor + .128, .0150, basis)
        k.text("71860-5540033-1", FIN_LEFT + .058, floor + .018, .0060, basis, cut=False, weight=.14)
        # Skin lap over the root rib, stepping round the fitting, and the leading edge cap.
        for a, b in ((.005, .118), (.228, .350)):
            k.seam(FIN_LEFT + a, FIN_LEFT + b, floor + .044, .0007, .35)
            for s in _spread(FIN_LEFT + a + .018, FIN_LEFT + b - .018, .026):
                k.screw(s, floor + .036, .0052, .7, False)
        p = k.window(w / 2, floor + h / 2, w / 2, h / 2)
        shape = (len(p.rows), len(p.cols))
        x, y = p.x + w / 2 - FIN_LEFT, p.y + h / 2
        back = FIN_SWEEP + FIN_TIP_CHORD - FIN_CHORD
        inside = ((FIN_CHORD - x) * tall + y * back) / np.hypot(back, tall)
        k.lay(p, p.fill(np.abs(inside - .021) - .0004) * (y < tall), (.15, .147, .14), .8, 0, -.30)
        k.lay(p, np.clip(.22 - inside / .040, 0, .22) * np.clip(1 + .8 * k.noise(.02, .02, shape), 0, 2), GRIME, .5)
        chips = np.clip((k.noise(.0035, .0035, shape) - 3.2 + 2.3 * np.exp(-np.maximum(inside, 0) / .0024)) * 3, 0, 1) * (inside > -.003)
        k.lay(p, chips * .9, STEEL, .42, .8)
        k.lay(p, p.fill(tall - .010 - y) * .55, STENCIL, .5)
    k.finish(1.3)
    return k


def fin(angle):
    """A thin swept fin with flat faces and bevelled edges, clear of the body by the height of its hub."""
    w, h = FIN_SHEET
    base = 2 * h if 90 < angle < 270 else 0
    tall = FIN_TIP - FIN_ROOT
    thick = lambda f: .0092 + (.0030 - .0092) * f
    m = radial(angle, FIN_FOOT, 0)
    stations = ((0, False), (.15, True), (.76, True), (1, False))
    shape = Shape()

    def along(f, c):
        return FIN_SWEEP * f + _fin_chord(f) * stations[c][0]

    def point(f, c, side):
        half = thick(f) if stations[c][1] else .0006
        return m[:3, :3] @ (along(f, c), side * half, FIN_ROOT + tall * f) + m[:3, 3]

    for side, floor in ((-1, h), (1, 0)):
        net = [[point(f, c, side) for c in range(4)] for f in (0, 1)]
        shape.grid(net, lambda i, j: ((FIN_LEFT + along(i, j)) / w, (base + floor + tall * i) / (4 * h)), side < 0)
    plain = lambda i, j: (.62, .16)
    for f in (0, 1):
        shape.grid([[point(f, c, side) for c in range(4)] for side in (-1, 1)], plain, f == 1)
    for c in (0, 3):
        shape.grid([[point(f, c, side) for f in (0, 1)] for side in (-1, 1)], plain, c == 0)
    return shape


def fin_hub(angle):
    """The round hub a fin turns on, flush in the body, with the forged fitting that carries the fin."""
    m = radial(angle, HUB, 0)
    shape = Shape().lathe([(RADIUS - .010, .0395), (RADIUS + .0022, .0395), (RADIUS + .0036, .0380), (RADIUS + .0036, 0)], 28, at=m)
    rows, corner = [], .0032
    for up, long, wide in ((RADIUS + .002, .042, .0140), (RADIUS + .024, .040, .0130), (RADIUS + .056, .025, .0112), (RADIUS + .0585, .0225, .0088)):
        ring = [(long, wide - corner), (long - corner, wide), (corner - long, wide), (-long, wide - corner),
                (-long, corner - wide), (corner - long, -wide), (long - corner, -wide), (long, corner - wide)]
        rows.append([m[:3, :3] @ (x + (up - RADIUS) * -.22, y, up) + m[:3, 3] for x, y in ring + ring[:1]])
    return shape.grid(rows, lambda i, j: (i / 3, j / 8), True)


def hub_bolts(angle):
    """Three bolts through the hub on each side of the fin, and the lock pin through the fitting."""
    shape, m = Shape(), radial(angle, HUB, 0)
    for side in (-1, 1):
        pin = np.eye(4)
        pin[:3, 0], pin[:3, 1], pin[:3, 2] = m[:3, 0], m[:3, 2] * -side, m[:3, 1] * side
        pin[:3, 3] = m[:3, 3] + m[:3, :3] @ (-.008, side * .0122, RADIUS + .034)
        shape.lathe([(-.003, .0072), (.0010, .0072), (.0018, .0064), (.0018, .0030), (.0004, .0026), (.0004, 0)], 12, at=pin)
        for x, y in ((-.021, .021), (0, .0285), (.021, .021)):
            at = m.copy()
            at[:3, 3] += m[:3, :3] @ (x, side * y, RADIUS + .0036)
            shape.lathe([(-.001, .0052), (.0024, .0052), (.0032, .0044), (.0032, .0024), (.0014, .0022), (.0014, 0)], 10, at=at)
    return shape


COVER_SECTION = [(-1, -.1), (-1, .14), (-.66, .16), (-.58, .80), (-.50, .95), (-.40, 1),
                 (.40, 1), (.50, .95), (.58, .80), (.66, .16), (1, .14), (1, -.1)]
COVER_HALF, COVER_HEIGHT = .0225, .0125


def _cover_reach():
    return np.cumsum([0] + [np.hypot((b[0] - a[0]) * COVER_HALF, (b[1] - a[1]) * COVER_HEIGHT)
                            for a, b in zip(COVER_SECTION, COVER_SECTION[1:])])


def cover_skin(scale=2800):
    """One length of the cable cover unrolled: flange, side, top, side, flange. Every length wears it."""
    reach = _cover_reach()
    k = Skin(COVER_LENGTH, reach[-1], scale, base=np.array(GHOST_GREY), rough=.45, seed=53)
    for t in ((reach[1] + reach[2]) / 2, reach[-1] - (reach[1] + reach[2]) / 2):
        for s in _spread(.022, COVER_LENGTH - .022, .068):
            k.screw(s, t, .0062, .35, False)
    p = k.window(COVER_LENGTH / 2, reach[-1] / 2, COVER_LENGTH / 2, reach[-1] / 2)
    k.lay(p, .45 * np.exp(-(COVER_LENGTH / 2 - np.abs(p.x)) / .0035), GRIME)
    k.finish(1.2)
    return k


def cover(angle, s0, foremost):
    """One length of cable cover, cut square. The foremost ends in a short ramp."""
    reach = _cover_reach()
    s1 = s0 + COVER_LENGTH
    stations = [(s0, 1), *([(s1 - .040, 1), (s1 - .004, .42), (s1, .30)] if foremost else [(s1, 1)])]
    rows = [[((RADIUS + y * COVER_HEIGHT * tall) * np.sin(a), (RADIUS + y * COVER_HEIGHT * tall) * np.cos(a), s)
             for x, y in COVER_SECTION for a in (np.radians(angle) + x * COVER_HALF / RADIUS,)] for s, tall in stations]
    shape = Shape().grid(rows, lambda i, j: ((stations[i][0] - s0) / COVER_LENGTH, reach[j] / reach[-1]))
    for row, front in ((rows[0], False), (rows[-1], True)):
        net = np.array(row)
        foot = net.copy()
        foot[:, :2] *= ((RADIUS - .003) / np.linalg.norm(foot[:, :2], axis=1))[:, None]
        shape.grid(np.array([net, foot] if front else [foot, net]), lambda i, j: (.5, .5))
    return shape


def _aft_profile():
    """From the hidden middle of the motor out through throat and exit cone, over the clearance gap,
    across the sunk retaining ring and the end ring's flat face."""
    bell = [(.024 + .236 * k, .042 + (EXHAUST_RADIUS - .042) * (1 - k) ** .82) for k in np.linspace(1, 0, 11)]
    return [(.330, 0), (.328, .066), (.292, .044), (.274, .0405), *bell,
            (.0225, EXHAUST_RADIUS + .0030), (.0240, EXHAUST_RADIUS + .0042), (.0500, EXHAUST_RADIUS + .0044), (.0500, .1070),
            (.0070, .1075), (.0055, .1090), (.0055, .1290), (.0004, .1296), (0, .1302), (0, .1585), (AFT, .1620)]


_AFT_POINTS = np.array(_aft_profile())
_AFT_REACH = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(_AFT_POINTS, axis=0).T))])


def aft_end():
    return Shape().lathe(_AFT_POINTS.tolist(), 64, uv=lambda i, j: (_AFT_REACH[i] / _AFT_REACH[-1], j / 64))


def aft_skin(scale=2200):
    """The nozzle and end face opened out: across runs from the motor's middle, out of the cone, to the skirt."""
    k = Skin(_AFT_REACH[-1], 2 * np.pi * .140, scale, lambda s: np.interp(s, _AFT_REACH, _AFT_POINTS[:, 1]),
             base=np.array(GHOST_GREY) * .955, rough=.46, seed=61)
    cone, lip, gap, ring, face = _AFT_REACH[[4, 14, 17, 19, 22]]
    k.section(0, cone + .008, (.180, .176, .172), .60)
    k.section(cone + .008, lip, (.345, .315, .280), .82)
    k.section(lip, gap, (.480, .455, .420), .42)
    k.lay(k.hoop(lip, gap), 1, metal=.85)
    k.section(gap, ring, (.200, .196, .190), .65)
    k.section(ring, face, (.415, .405, .385), .46)
    k.lay(k.hoop(ring, face), 1, metal=.75)
    k.winding(cone + .010, lip - .004, .0066, .10)
    k.joint(cone + .008, .0009, .5, 0)
    k.joint(cone + .090, .0008, .4, 0)
    p = k.hoop(cone, gap)
    shape = (len(p.rows), len(p.cols))
    # The round has never been fired: clean lapped lining, only darker with depth.
    depth = .40 - .24 * (p.x - cone) / (lip - cone) + .025 * k.noise(.05, .04, shape)
    k.lay(p, np.clip(depth, 0, .6), (.105, .100, .095), .85)
    k.ring_of(k.screw, (ring + face) / 2 - .0015, 12, 11, size=.0092, painted=0, tail=False)
    k.finish()
    return k


def lug(station):
    """A forged bail lug standing on its bolted plate."""
    boss = Shape().lathe([(-.010, .0300), (.0030, .0300), (.0044, .0286), (.0044, .0165), (.0020, .0155), (.0020, 0)], 28,
                         at=radial(0, station, RADIUS))
    m = radial(0, station, RADIUS + .0015)
    section = [(np.cos(a) * .0062, np.sin(a) * .0095) for a in np.linspace(0, 2 * np.pi, 9)]
    net = [[m[:3, :3] @ (np.cos(t) * (.0195 + u), v, np.sin(t) * (.0195 + u)) + m[:3, 3] for u, v in section]
           for t in np.linspace(-.18, np.pi + .18, 13)]
    return boss, Shape().grid(net, lambda i, j: (i / 12, j / 8), True)


def shapes(skin=None):
    """Every mesh by name, with the material it wears. skin is the folded body skin, and a blank one serves for its layout."""
    skin = skin or Folded(Skin(LENGTH, 2 * np.pi * RADIUS, BODY_SCALE, body_radius), LENGTH / 2)
    parts = [("body", body(skin), "body"), ("aft_end", aft_end(), "aft_end")]
    for n, angle in enumerate(FIN_ANGLES):
        parts += [(f"fin_{n}", fin(angle), "fin"), (f"fin_hub_{n}", fin_hub(angle), "forging"), (f"fin_bolts_{n}", hub_bolts(angle), "steel")]
    for side, angle in enumerate(COVER_ANGLES):
        parts += [(f"cover_{side}_{n}", cover(angle, s, n == len(COVERS) - 1), "cover") for n, s in enumerate(COVERS)]
    for n, station in enumerate(LUGS):
        boss, bail = lug(station)
        parts += [(f"lug_boss_{n}", boss, "boss"), (f"lug_{n}", bail, "dark_steel")]
    return parts


PLAIN = {"forging": (np.array(GHOST_GREY) * .99, .44, 0), "steel": ((.520, .505, .475), .38, .9),
         "dark_steel": ((.420, .402, .372), .42, .9), "boss": ((.500, .500, .490), .42, .7)}


def materials(skin):
    skins = {"body": skin, "fin": fin_skin(), "cover": cover_skin(), "aft_end": aft_skin()}
    made = {name: skin_material(f"loft_{name}", sheet) for name, sheet in skins.items()}
    return made | {name: plain_material(f"loft_{name}", *values) for name, values in PLAIN.items()}


def build(collection, scale=None):
    """Blender objects under one empty at the middle of the length, plus the triangle count. Map sizes are fixed, so scale is ignored."""
    import bmesh
    import bpy
    skin = Folded(body_skin(), LENGTH / 2)
    wear, parts = materials(skin), shapes(skin)
    root = bpy.data.objects.new("lofting_missile", None)
    collection.objects.link(root)
    for name, shape, look in parts:
        mesh = bpy.data.meshes.new(f"loft_{name}")
        mesh.from_pydata((np.array(shape.vertices) - (0, 0, LENGTH / 2)).tolist(), [], shape.faces)
        mesh.uv_layers.new(name="skin").data.foreach_set("uv", np.array(shape.uvs, np.float32).ravel())
        mesh.materials.append(wear[look])
        mesh.shade_smooth()
        welded = bmesh.new()
        welded.from_mesh(mesh)
        bmesh.ops.remove_doubles(welded, verts=welded.verts, dist=1e-6)
        welded.to_mesh(mesh)
        welded.free()
        mesh.set_sharp_from_angle(angle=np.radians(20 if look in ("fin", "cover", "forging") else 32))
        obj = bpy.data.objects.new(f"loft_{name}", mesh)
        obj.parent = root
        collection.objects.link(obj)
    return root, triangles(parts)
