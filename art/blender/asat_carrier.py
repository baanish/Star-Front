"""The carrier that holds one ASM-9A Mjolnir on an aircraft's back and pushes it clear before its motor lights.

A launch cradle (a slim beam with ejector rams, sway braces and hooks) stands on a faired post on the spine, steadied by
faired struts out to feet on the wings. The cradle is the same on every aircraft. A Fit says where one aircraft is
touched, and shapes the posts, struts and feet to it.

The finished meshes have their nose along +Z, their top along +Y and their origin at the missile's centre. Nothing
reaches above the missile's middle, so it leaves straight up and the carrier stays behind. The hooks take the lugs
under the missile's belly.
"""
from typing import NamedTuple

import numpy as np

import asat_missile
from asat_missile import Shape, triangles
from missile_materials import (GRIME, MIRRORED, PORT, RED, STARBOARD, STEEL, STENCIL, Skin, plain_material, polygon_distance, skin_material)


class Post(NamedTuple):
    """A faired post on the spine. skin rows are (z, height on the centreline, height .16 out)."""
    aft: float
    fore: float
    skin: tuple


class Strut(NamedTuple):
    """Where a strut leaves the beam and where it meets its foot, both as z. line is its middle in between, as rows of
    (x, height), and lies a hand's breadth over the skin."""
    root: float
    foot: float
    line: tuple


class Fit(NamedTuple):
    """One aircraft's contact points, in metres from that aircraft's origin. foot_skin rows are (z, wing height)."""
    centre: tuple
    posts: tuple
    struts: tuple
    foot_x: float
    foot_skin: tuple


RAPTOR_BRACE = ((.38, 1.115), (.58, 1.075), (.80, 1.006), (1.02, .917), (1.34, .779), (1.63, .660),
                (1.80, .612), (2.05, .580), (2.36, .560), (2.80, .535), (3.25, .515))

FITS = {
    "ifrit": Fit(
        centre=(0, 1.27, -.80),
        posts=(Post(-2.70, .10, ((-2.70, .500, .493), (-2.30, .501, .494), (-1.90, .512, .495), (-1.50, .523, .501), (-1.10, .538, .513),
                                 (-.70, .556, .531), (-.30, .578, .555), (.10, .615, .593))),),
        struts=(Strut(-.36, -.52, ((0.364, 0.801), (0.616, 0.774), (0.868, 0.769), (1.300, 0.797), (1.468, 0.799), (1.660, 0.792), (1.744, 0.771),
                                  (1.816, 0.733), (1.936, 0.640), (2.344, 0.276), (2.416, 0.230), (2.500, 0.205), (2.752, 0.185), (3.352, 0.175))),
                Strut(-1.60, -1.34, ((0.364, 0.817), (0.520, 0.814), (0.664, 0.818), (1.036, 0.851), (1.612, 0.840), (1.720, 0.828), (1.804, 0.795),
                                  (1.888, 0.731), (2.200, 0.400), (2.344, 0.218), (2.404, 0.169), (2.476, 0.139), (2.572, 0.127), (3.304, 0.145)))),
        foot_x=3.93,
        foot_skin=((-1.70, .036), (-1.60, .043), (-1.50, .050), (-1.40, .057), (-1.30, .061), (-1.10, .069), (-.90, .075), (-.70, .079),
                   (-.50, .080), (-.30, .077), (-.15, .076))),
    "raptor": Fit(
        centre=(0, 1.57, -2.52),
        posts=(Post(-4.42, -1.62, ((-4.42, .770, .828), (-4.02, .797, .847), (-3.62, .824, .864), (-3.22, .850, .885),
                                    (-2.82, .876, .907), (-2.42, .902, .926), (-2.02, .925, .936), (-1.62, .946, .950))),),
        struts=(Strut(-2.08, -2.24, RAPTOR_BRACE), Strut(-3.32, -3.06, RAPTOR_BRACE)),
        foot_x=3.55,
        foot_skin=((-3.42, .397), (-3.23, .397), (-3.03, .397), (-2.84, .398), (-2.65, .398), (-2.45, .399),
                   (-2.26, .397), (-2.06, .396), (-1.87, .389))),
}

# The cradle, in metres from the missile's centre.
DECK, KEEL = -.365, -.523
NOSE, TAIL = 1.75, -2.15
BEAM_HALF, SLOT_HALF, SLOT_DEPTH = .125, .068, .080
SLOT = (-1.46, .26)
HOOKS = tuple(s + asat_missile.TAIL for s in asat_missile.LUGS)
BRACES, STEADY = (-.965, -.245), 1.25
PAD_ANGLE = 38
POST_HALF = .092
CHORD, THICK = .300, .062
STRUT_HEIGHT = -.440
PIN_RISE = .112
SEAT = .006

GREY = (.352, .356, .364)
IFRIT_GREY = (.3280, .3315, .3360)
PALE = (.640, .645, .645)
CREAM = (.700, .680, .600)


def missile_radius(z):
    return float(asat_missile.body_radius(z - asat_missile.TAIL))


# Building blocks


def turned(shape, outward):
    """Turn every face so that it looks along outward(its middle)."""
    points, at = np.array(shape.vertices), 0
    for n, face in enumerate(shape.faces):
        ring = points[face]
        normal = np.cross(ring, np.roll(ring, -1, 0)).sum(0)
        if normal @ outward(ring.mean(0)) < 0:
            shape.faces[n] = face[::-1]
            shape.uvs[at:at + len(face)] = shape.uvs[at:at + len(face)][::-1]
        at += len(face)
    return shape


def boxed(shape, half=.4, about=None):
    """Lay each face on the bare metal sheet from the side it faces most, so the grain keeps one size on every part."""
    points = np.array(shape.vertices)
    middle = (points.min(0) + points.max(0)) / 2 if about is None else about
    shape.uvs = []
    for face in shape.faces:
        ring = points[face]
        normal = np.abs(np.cross(ring, np.roll(ring, -1, 0)).sum(0))
        a, b = {0: (2, 1), 1: (2, 0), 2: (0, 1)}[int(np.argmax(normal))]
        shape.uvs += [tuple(np.clip(.5 + (q - middle)[[a, b]] / (2 * half), .002, .998)) for q in ring]
    return shape


def standing(at, up, ahead=(0, 0, 1)):
    """A frame at a point whose Z is up."""
    m = np.eye(4)
    z = np.array(up, float) / np.linalg.norm(up)
    ahead = np.array(ahead if abs(np.array(ahead) @ z) < .9 else (0, 1, 0), float)
    x = ahead - z * (ahead @ z)
    m[:3, 0], m[:3, 2], m[:3, 3] = x / np.linalg.norm(x), z, at
    m[:3, 1] = np.cross(m[:3, 2], m[:3, 0])
    return m


def turning(profile, at, up, sides=16):
    """A lathed part standing at a point."""
    return boxed(Shape().lathe(profile, sides, at=standing(at, up)))


def _ears(flat, way):
    """Triangles filling an outline that may be hollow, as rows of its point numbers."""
    left, out = list(range(len(flat))), []
    cross = lambda a, b, c: way * ((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))
    while len(left) > 3:
        for k, b in enumerate(left):
            a, c = left[k - 1], left[(k + 1) % len(left)]
            p, q, r = flat[[a, b, c]]
            if cross(p, q, r) > 1e-12 and not any(min(cross(p, q, flat[n]), cross(q, r, flat[n]), cross(r, p, flat[n])) >= 0 for n in left if n not in (a, b, c)):
                break
        else:
            raise ValueError("the outline crosses itself")
        out.append([a, b, c])
        left.remove(b)
    return out + [left]


def slab(outline, half, at, across, along):
    """An upright plate cut to an outline of (along, up) points, half thick each way, with a small chamfer."""
    across, along = np.array(across, float), np.array(along, float)
    rise = np.cross(across, along)
    hand = 1 if rise[1] > 0 else -1
    rise = rise * hand
    flat = np.array(outline, float)
    inner = flat.mean(0) + (flat - flat.mean(0)) * (1 - .0025 / np.abs(flat - flat.mean(0)).max())
    rings = [(inner, -half), (flat, .0025 - half), (flat, half - .0025), (inner, half)]
    net = [[np.array(at) + along * u + rise * v + across * w for u, v in np.vstack([ring, ring[:1]])] for ring, w in rings]
    u, v = flat.T
    spin = 1 if (u * np.roll(v, -1) - v * np.roll(u, -1)).sum() > 0 else -1
    way = spin * hand
    shape = Shape().grid(net, lambda i, j: (0, 0), way > 0)
    count = len(flat)
    for row, turn in ((0, -hand), (3, hand)):
        shape.faces += [[row * (count + 1) + j for j in ear][::turn] for ear in _ears(flat, spin)]
    return boxed(shape)


def _away(path):
    """Which way is out from a swept part: away from its path, and off its ends."""
    def out(q):
        n = np.argmin(np.linalg.norm(path - q, axis=1))
        end = path[0] - path[1] if n == 0 else path[-1] - path[-2] if n == len(path) - 1 else 0
        return q - path[n] + 1e-3 * np.asarray(end)
    return out


def beam_along(path, sections, across):
    """Sweep chamfered rectangles (half width, half height) along a path. across is the width's direction."""
    path, across = np.array(path, float), np.array(across, float)
    ahead = np.gradient(path, axis=0)
    rows = []
    for p, d, (w, h) in zip(path, ahead, sections):
        up = np.cross(d / np.linalg.norm(d), across)
        c = min(w, h) * .28
        ring = [(w, c - h), (w, h - c), (w - c, h), (c - w, h), (-w, h - c), (-w, c - h), (c - w, -h), (w - c, -h), (w, c - h)]
        rows.append([p + across * u + up * v for u, v in ring])
    shape = Shape().grid(rows, lambda i, j: (0, 0))
    for row, flip in ((0, True), (len(rows) - 1, False)):
        shape.faces.append([row * 9 + j for j in range(8)][::-1 if flip else 1])
        shape.uvs += [(0, 0)] * 8
    return boxed(turned(shape, _away(path)))


def tube(path, radius, sides=8, capped=False):
    """A round line along a path. capped closes ends that lie in the open."""
    path = np.array(path, float)
    ahead = np.gradient(path, axis=0)
    side = np.array((0, 0, 1.0)) if abs(ahead[0][2]) < .7 * np.linalg.norm(ahead[0]) else np.array((1.0, 0, 0))
    rows = []
    for p, d in zip(path, ahead):
        d = d / np.linalg.norm(d)
        side = side - d * (side @ d)
        side /= np.linalg.norm(side)
        other = np.cross(d, side)
        rows.append([p + radius * (np.cos(a) * side + np.sin(a) * other) for a in np.linspace(0, 2 * np.pi, sides + 1)])
    shape = Shape().grid(rows, lambda i, j: (0, 0))
    if capped:
        shape.faces += [[row * (sides + 1) + j for j in range(sides)] for row in (0, len(rows) - 1)]
        shape.uvs += [(0, 0)] * 2 * sides
    return boxed(turned(shape, _away(path)))


def curve(points, count):
    """A smooth line through points."""
    points = np.array(points, float)
    knots = np.vstack([2 * points[0] - points[1], points, 2 * points[-1] - points[-2]])
    out = []
    for t in np.linspace(0, len(points) - 1, count):
        i = min(int(t), len(points) - 2)
        f, (a, b, c, d) = t - i, knots[i:i + 4]
        out.append(.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3))
    return np.array(out)


def taper(f, half, ends=.007):
    """Half width of a faired plan at f from 0 at the tail to 1 at the nose."""
    d = np.minimum(np.asarray(f, float) / .24, (1 - np.asarray(f, float)) / .28)
    return ends + (half - ends) * (1 - (1 - np.clip(d, 0, 1)) ** 2.3)


# The two painted sheets. Each part's strip has its own floor, in metres up the sheet.


class Strips:
    """Named strips stacked up one painted sheet."""

    def __init__(self, wide, scale, **heights):
        self.wide, self.scale, self.heights, self.floors = wide, scale, heights, {}
        self.tall = 0.0
        for name, height in heights.items():
            self.floors[name] = self.tall
            self.tall += height + .006

    def uv(self, name, s, t):
        return s / self.wide, (self.floors[name] + t) / self.tall


FACES = ("port_aft", "port_fore", "starboard_aft", "starboard_fore")
POST_TALL, BEAM_TALL, DECK_WIDE = .305, .186, .270
FAIRING = Strips(2.08, 790, **{f"beam_{f}": BEAM_TALL for f in FACES}, **{f"post_{f}": POST_TALL for f in FACES},
                 deck_aft=DECK_WIDE, deck_fore=DECK_WIDE)
STRUT_GIRTH, STRUT_EDGE, FOOT_GIRTH, FOOT_LONG = .500, .360, .330, 1.60
STRUTS = Strips(2.30, 860, port_inner=STRUT_GIRTH, port_outer=STRUT_GIRTH, starboard_inner=STRUT_GIRTH, starboard_outer=STRUT_GIRTH, foot=FOOT_GIRTH)
CUT = .5

_ENDS = np.array([0, .006, .020, .045, .085, .140, .210, .300, .400])
_FRACTIONS = np.concatenate([_ENDS, [CUT], 1 - _ENDS[::-1]])


def wall(rings, half, strip, height, low):
    """The two sides and two edges of a faired plan. Rings are (y or y(z, x), inset, tail z, nose z), from the bottom up."""
    shape = Shape()
    split = len(_ENDS)
    s0 = [min(tail + (nose - tail) * f for _, _, tail, nose in rings) for f in (0, CUT)]

    def point(ring, f, side):
        y, inset, tail, nose = ring
        x, z = side * taper(f, half - inset), tail + (nose - tail) * f
        return x, y(z, x) if callable(y) else y, z

    for side, hand in ((1, "port"), (-1, "starboard")):
        for end, columns in enumerate((_FRACTIONS[:split + 1], _FRACTIONS[split:])):
            net = np.array([[point(ring, f, side) for f in columns] for ring in rings])
            reach = np.concatenate([np.zeros((1, len(columns))), np.cumsum(np.linalg.norm(np.diff(net, axis=0), axis=2), 0)])
            base = np.clip(net[0, :, 1] - low, 0, None)
            name = f"{strip}_{hand}_{('aft', 'fore')[end]}"
            shape.grid(net, lambda i, j: FAIRING.uv(name, net[i, j, 2] - s0[end] + .02, min(base[j] + reach[i, j], height - .002)))
    for f in (0, 1):
        net = np.array([[point(ring, f, side) for side in (-1, 1)] for ring in rings])
        shape.grid(net, lambda i, j: FAIRING.uv(f"{strip}_port_aft", .021, .02 + .01 * i))
    return turned(shape, lambda q: np.array((q[0], 0, .02 * np.sign(q[2] - (rings[0][2] + rings[0][3]) / 2))))


def skin_height(rows, z, x=0.0):
    """Height of the aircraft's skin from a Fit's rows, straight between them."""
    at, *heights = np.array(rows).T
    middle = np.interp(z, at, heights[0])
    return middle if len(heights) == 1 else middle + (np.interp(z, at, heights[1]) - middle) * min(abs(x) / .16, 1.3)


BEAM_RINGS = ((KEEL, .012, TAIL + .15, NOSE - .33), (KEEL + .012, 0, TAIL + .14, NOSE - .30), (DECK - .012, 0, TAIL + .005, NOSE - .01),
              (DECK, .012, TAIL + .01, NOSE - .02))


def beam():
    """The cradle's body, open along the top where the release gear lies."""
    shape = wall(BEAM_RINGS, BEAM_HALF, "beam", BEAM_TALL, KEEL)
    _, inset, tail, nose = BEAM_RINGS[-1]
    round_end = [SLOT[0] + SLOT_HALF * k for k in (0, .07, .25, .55, 1)] + [SLOT[1] - SLOT_HALF * k for k in (1, .55, .25, .07, 0)]
    stations = sorted({round(tail + (nose - tail) * f, 6) for f in _FRACTIONS} | {round(z, 6) for z in round_end})
    cut = round(tail + (nose - tail) * CUT, 6)

    def opening(z):
        d = min(z - SLOT[0], SLOT[1] - z) / SLOT_HALF
        return SLOT_HALF * np.sqrt(max(1 - (1 - min(d, 1)) ** 2, 0)) if d > 0 else 0.0

    top = Shape()
    for name, part, first in (("deck_aft", [z for z in stations if z <= cut], tail), ("deck_fore", [z for z in stations if z >= cut], cut)):
        for side in (1, -1):
            net = np.array([[(side * x, DECK, z) for z in part for x in (taper((z - tail) / (nose - tail), BEAM_HALF - inset) if row == 0 else opening(z),)]
                            for row in (0, 1)])
            top.grid(net, lambda i, j: FAIRING.uv(name, net[i, j, 2] - first + .02, DECK_WIDE / 2 + net[i, j, 0]))
    under = Shape()
    _, inset, tail, nose = BEAM_RINGS[0]
    net = [[(side * taper(f, BEAM_HALF - inset), KEEL, tail + (nose - tail) * f) for f in _FRACTIONS] for side in (-1, 1)]
    under.grid(net, lambda i, j: FAIRING.uv("beam_port_aft", .3 + .02 * j, .03 + .1 * i))
    trough, span = Shape(), [z for z in stations if SLOT[0] - 1e-6 <= z <= SLOT[1] + 1e-6]
    rings = [[(side * opening(z), y, z) for z in span] for side, y in ((1, DECK), (1, DECK - SLOT_DEPTH), (-1, DECK - SLOT_DEPTH), (-1, DECK))]
    trough.grid(rings, lambda i, j: (.02 + .55 * (span[j] - SLOT[0]), .60 + .10 * i))
    turned(trough, lambda q: np.array((-q[0], .02 if q[1] < DECK - SLOT_DEPTH + .001 else 0, 0)))
    return [("beam", shape, "fairing"), ("deck", turned(top, lambda q: (0, 1, 0)), "fairing"),
            ("keel", turned(under, lambda q: (0, -1, 0)), "fairing"), ("trough", trough, "cream")]


def post(fit, where):
    """A faired post from the spine up to the beam, flared where it stands on the skin."""
    _, high, middle = fit.centre
    aft, fore = where.aft - middle, where.fore - middle
    ground = lambda lift: lambda z, x: skin_height(where.skin, z + middle, x) - high - SEAT + lift
    lean = min(.30, NOSE - .34 - fore)
    low = min(row[1] for row in where.skin) - high - .02
    rings = ((ground(0), -.050, aft, fore), (ground(.020), -.050, aft, fore), (ground(.026), -.044, aft + .004, fore - .004),
             (ground(.034), -.018, aft + .02, fore - .01), (ground(.060), 0, aft + .025, fore + .01), (KEEL + .002, 0, aft - .02, fore + lean))
    shape = wall(rings, POST_HALF, "post", POST_TALL, low)
    sole = [[(side * taper(f, POST_HALF + .050), ground(0)(aft + (fore - aft) * f, taper(f, POST_HALF + .050)), aft + (fore - aft) * f) for f in _FRACTIONS] for side in (-1, 1)]
    return _closed(shape, sole, "post_port_aft", FAIRING)


def _closed(shape, sole, strip, sheet):
    """Shut the underside that lies on the skin, so the part is solid from below."""
    lid = turned(Shape().grid(sole, lambda i, j: sheet.uv(strip, .3 + .02 * j, .02 + .01 * i)), lambda q: np.array((0, -1, 0)))
    start = len(shape.vertices)
    shape.vertices += lid.vertices
    shape.faces += [[start + n for n in face] for face in lid.faces]
    shape.uvs += lid.uvs
    return shape


def _aerofoil(chord, thick):
    """A closed streamlined section from the trailing edge, over the top, round the leading edge and back underneath."""
    over = [(0, .015), (.16, .20), (.40, .42), (.66, .50), (.86, .39), (.965, .21), (1, 0)]
    under = [(.93, -.29), (.60, -.50), (0, -.015)]
    return np.array([(chord * (a - .5), thick * b) for a, b in over + under + over[:1]])


def strut_path(fit, strut):
    """The strut's middle line from inside the beam to its foot pin, as rows of (x, y, z, chord, thickness)."""
    pin, end = skin_height(fit.foot_skin, strut.foot) + PIN_RISE, fit.foot_x - .026
    root = STRUT_HEIGHT + fit.centre[1]
    rows = []
    for x, y in ((.105, root), (.160, root), (.240, root), *strut.line, (end, pin)):
        near, tip = np.clip((.40 - x) / .295, 0, 1) ** 1.6, np.clip((x - end + .36) / .36, 0, 1) ** 1.5
        z = strut.root + (strut.foot - strut.root) * np.clip((x - .30) / (end - .30), 0, 1)
        rows.append((x, y - fit.centre[1], z - fit.centre[2], CHORD * (1 + .40 * near - .45 * tip), THICK * (1 + .36 * near - .05 * tip)))
    return np.array(rows)


def strut_shape(fit, strut, side):
    rows = strut_path(fit, strut)
    ahead = np.diff(rows[:, :2], axis=0)
    ahead /= np.linalg.norm(ahead, axis=1, keepdims=True)
    ahead = np.vstack([ahead[:1], ahead[1:] + ahead[:-1], ahead[-1:]])
    ahead /= np.linalg.norm(ahead, axis=1, keepdims=True)
    net = np.array([[(side * (x - d[1] * v), y + d[0] * v, z + u) for u, v in _aerofoil(chord, thick)] for (x, y, z, chord, thick), d in zip(rows, ahead)])
    along = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(rows[:, :2], axis=0).T))])
    middle = int(np.argmin(np.abs(along - along[-1] / 2)))
    hand, shape = "port" if side > 0 else "starboard", Shape()
    for name, first, last in ((f"{hand}_inner", 0, middle), (f"{hand}_outer", middle, len(rows) - 1)):
        part = net[first:last + 1]
        reach = np.concatenate([np.zeros((len(part), 1)), np.cumsum(np.linalg.norm(np.diff(part, axis=1), axis=2), 1)], 1)
        # Every station is centred on the leading edge, so the section can shrink without the paint sliding. The underside
        # faces the skin a hand's breadth away, so it gets less of the sheet.
        reach -= reach[:, 6:7]
        reach = np.where(reach > 0, np.minimum(reach * .32, STRUT_GIRTH - STRUT_EDGE - .003), np.maximum(reach, .003 - STRUT_EDGE))
        shape.grid(part, lambda i, j: STRUTS.uv(name, along[first + i] - along[first] + .02, STRUT_EDGE + reach[i, j]))
    for n, uv in ((0, .01), (len(net) - 1, .02)):
        shape.faces.append([len(shape.vertices) + j for j in range(len(net[n]) - 1)])
        shape.vertices += net[n][:-1].tolist()
        shape.uvs += [STRUTS.uv(f"{hand}_outer", uv, .02)] * (len(net[n]) - 1)
    steps = np.linspace(0, along[-1], 400)
    centres = np.stack([side * np.interp(steps, along, rows[:, 0]), np.interp(steps, along, rows[:, 1])], 1)
    ends = side * rows[[0, -1], 0]

    def outward(q):
        x, y = q[:2] - centres[np.argmin(np.linalg.norm(centres - q[:2], axis=1))]
        off = np.sign(q[0] - ends.mean()) * 1e-6 if np.abs(ends - q[0]).min() < 1e-3 else 0
        return np.array((x + off, y, q[2] - np.interp(abs(q[0]), rows[:, 0], rows[:, 2])))
    return turned(shape, outward)


def foot(fit, side):
    """A low faired shoe on the wing: a flange on the skin and a ridge along it for the strut pins."""
    x0, high, middle = fit.foot_x, fit.centre[1], fit.centre[2]
    aft, fore = fit.foot_skin[0][0], fit.foot_skin[-1][0]
    f = np.concatenate([_ENDS[:-1], [.40, .60], 1 - _ENDS[-2::-1]])
    rows = [(.112, -SEAT, 0), (.112, .010, 0), (.107, .013, .004), (.064, .016, .045), (.056, .028, .055), (.047, .066, .10), (.036, .074, .13), (0, .076, .14)]

    def across(sign):
        return [[(side * (x0 + sign * taper(k, half, 0)), skin_height(fit.foot_skin, z) + lift - high, z - middle)
                 for k in f for z in (aft + trim + (fore - aft - 2 * trim) * k,)] for half, lift, trim in rows]
    shape = Shape()
    for sign in (1, -1):
        net = np.array(across(sign))
        reach = np.concatenate([np.zeros((1, len(f))), np.cumsum(np.linalg.norm(np.diff(net, axis=0), axis=2), 0)])
        reach = reach / reach[-1].max() * (FOOT_GIRTH / 2)
        shape.grid(net, lambda i, j: STRUTS.uv("foot", net[i, j, 2] + middle - aft + .02, FOOT_GIRTH / 2 + sign * (FOOT_GIRTH / 2 - .001 - reach[i, j])))
    turned(shape, lambda q: np.array(((q[0] - side * x0) * 2, .02, 0)))
    return _closed(shape, [across(sign)[0] for sign in (1, -1)], "foot", STRUTS)


def foot_joint(fit, strut, side):
    """The eye at a strut's end, held by a pin between two ears on the shoe."""
    z = strut.foot - fit.centre[2]
    ground = skin_height(fit.foot_skin, strut.foot) - fit.centre[1]
    at = np.array((side * fit.foot_x, ground + PIN_RISE, z))
    ear = [(-.062, -.068), (.062, -.068), (.056, -.030), *[(.036 * np.cos(a), .036 * np.sin(a)) for a in np.linspace(0, np.pi, 7)], (-.056, -.030)]
    parts = [(f"ear_{n}", slab(ear, .010, at + (0, 0, k * .090), (0, 0, 1), (1, 0, 0)), "forging") for n, k in enumerate((-1, 1))]
    parts.append(("eye", turning([(-.076, 0), (-.076, .027), (-.073, .031), (.073, .031), (.076, .027), (.076, 0)], at, (0, 0, 1), 12), "forging"))
    head = [(.099, .021), (.109, .021), (.109, 0)]
    parts.append(("pin", turning([(-z_, r) for z_, r in head[::-1]] + head, at, (0, 0, 1), 10), "steel"))
    return parts


# The release gear


def brace(z, name):
    """A forged cross beam with a pad on a screw jack at each end, bearing on the missile's belly."""
    r, a = missile_radius(z), np.radians(PAD_ANGLE)
    away = np.array((np.sin(a), -np.cos(a), 0))
    end = away * (r + .078) + (0, 0, z)
    crown = DECK + .014
    lift = end[1] - crown
    half = [(0, crown), (.055, crown), (end[0] * .52, crown + lift * .22), (end[0] * .78, crown + lift * .60), (end[0], end[1])]
    path = [(-x, y, z) for x, y in half[:0:-1]] + [(x, y, z) for x, y in half]
    size = [(.021, .017), (.024, .019), (.029, .022), (.040, .026)]
    parts = [("arm", beam_along(path, size + [(.044, .027)] + size[::-1], (0, 0, 1)), "forging")]
    for n, side in enumerate((1, -1)):
        out = away * (side, 1, 1)
        base = out * r + (0, 0, z)
        parts += [(f"boss_{n}", turning([(.052, 0), (.052, .024), (.101, .024), (.104, .021), (.104, 0)], base, out, 12), "forging"),
                  (f"jack_{n}", turning([(.014, .010), (.020, .0165), (.030, .0165), (.034, .0115), (.131, .0115), (.131, 0)], base, out, 8), "steel"),
                  (f"nut_{n}", turning([(.040, 0), (.040, .021), (.051, .021), (.051, 0)], base, out, 6), "steel"),
                  (f"pad_{n}", turning([(.002, 0), (.002, .041), (.0045, .044), (.0085, .044), (.0125, .040), (.0165, .016), (.0165, 0)], base, out, 16), "steel"),
                  (f"liner_{n}", turning([(.0004, 0), (.0004, .0385), (.0024, .0385)], base, out, 16), "rubber")]
    return [(f"{name}_{part}", shape, look) for part, shape, look in parts]


def ram(z, name):
    """An ejector ram: its collar in the cross beam, a bright rod and the foot that pushes the missile."""
    top = -missile_radius(z)
    at = (0, DECK, z)
    rise = top - DECK
    return [(f"{name}_collar", turning([(-.07, .034), (.018, .034), (.018, .0385), (.040, .0385), (.0425, .036), (.0425, .024), (.036, .023)], at, (0, 1, 0), 16), "steel"),
            (f"{name}_rod", turning([(.030, .0200), (rise - .010, .0200)], at, (0, 1, 0), 16), "bright"),
            (f"{name}_foot", turning([(rise - .0160, .020), (rise - .0130, .034), (rise - .0100, .0445), (rise - .0045, .0445), (rise - .0010, .042), (rise - .0010, 0)],
                                     at, (0, 1, 0), 20), "steel")]


# From its pin, as (across the beam, up). The bill's back is an arc about the pin, so it draws out of a lug without lifting.
HOOK = [(-.014, -.012), (.016, -.012), (.0205, .010), (.0215, .050), (.0185, .060), (.010, .0667), (0, .0675), (-.0142, .0660),
        (-.0230, .0635), (-.0292, .0600), (-.0292, .0560), (.0025, .0560), (.0025, .031), (-.004, .024), (-.014, .012)]
HOOK_PIN, HOOK_OPEN = (.0142, DECK - .0275), 40


def hook(z, facing, opened=0):
    """A hook on its pin between two cheeks, worked by a crank from the shaft beside it. A lug's hole faces sideways, so the
    hook swings across the beam: towards port if facing is 1, by opened degrees, and HOOK_OPEN clears the lug."""
    at, across, along = np.array((facing * HOOK_PIN[0], HOOK_PIN[1], z)), (0, 0, 1), (facing, 0, 0)
    c, s = np.cos(np.radians(opened)), np.sin(np.radians(opened))
    cheek = [(-.034, -.026), (.034, -.026), (.034, -.008), (.018, .013), (-.013, .013), (-.034, -.008)]
    crank = [(-.008, -.006), (.004, -.009), (.040, -.013), (.043, -.005), (.038, .001), (.004, .009), (-.006, .007)]
    parts = [("hook", slab([(u * c + v * s, v * c - u * s) for u, v in HOOK], .011, at, across, along), "bright")]
    parts += [(f"cheek_{n}", slab(cheek, .0045, at + (0, 0, k * .0185), across, along), "forging") for n, k in enumerate((-1, 1))]
    parts.append(("pin", turning([(-.034, 0), (-.034, .0075), (.034, .0075), (.034, 0)], at, across, 10), "steel"))
    parts.append(("crank", slab(crank, .0035, at + (0, 0, .029 if z > sum(HOOKS) / 2 else -.029), across, along), "steel"))
    return parts


def release_gear():
    """What lies in the beam's slot: the bed, the gas bottle, the shaft that opens both hooks together and the gas lines to the rams."""
    floor, gap = DECK - SLOT_DEPTH, (BRACES[0] + BRACES[1]) / 2
    parts = [("bed", beam_along([(0, floor + .014, z) for z in (SLOT[0] + .05, gap, SLOT[1] - .05)], [(.050, .014)] * 3, (1, 0, 0)), "cream")]
    parts.append(("breech", turning([(-.150, 0), (-.150, .020), (-.140, .030), (.120, .030), (.124, .024), (.150, .024), (.153, .020), (.153, 0)],
                                    (0, DECK - .038, gap), (0, 0, 1), 12), "steel"))
    for k in (-.105, .085):
        parts.append((f"strap_{len(parts)}", turning([(-.010, .0300), (-.010, .0335), (.010, .0335), (.010, .0300)], (0, DECK - .038, gap + k), (0, 0, 1), 12), "forging"))
    for side, start, stop in ((1, BRACES[0] + .03, gap - .13), (-1, gap + .13, BRACES[1] - .03)):
        line = curve([(0, DECK - .040, stop if side > 0 else start), (side * .030, DECK - .030, (start + stop) / 2), (side * .036, DECK - .030, start if side > 0 else stop)], 7)
        parts.append((f"gas_line_{len(parts)}", tube(line, .0055, 6), "bright"))
    x, y = HOOK_PIN[0] + .040, HOOK_PIN[1] - .006
    parts.append(("shaft", tube([(x, y, HOOKS[0] - .045), (x, y, HOOKS[1] + .045)], .0060, 6, True), "steel"))
    parts.append(("loom", tube(curve([(-.052, DECK - .052, SLOT[0] + .10), (-.054, DECK - .046, -.9), (-.050, DECK - .054, -.5), (-.055, DECK - .048, SLOT[1] - .10)], 8), .008, 6, True), "cable"))
    return parts


def umbilical(z=-1.70):
    """A spring stay beside the beam that holds the plug against the missile's belly until it pulls out."""
    a, r = np.radians(48), missile_radius(z)
    out = np.array((np.sin(a), -np.cos(a), 0))
    plug = out * r + (0, 0, z)
    box = np.array((BEAM_HALF - .004, (DECK + KEEL) / 2 + .020, z - .10))
    parts = [("socket", beam_along([box + (0, 0, k) for k in (-.075, -.069, .069, .075)], [(.026, .030), (.032, .036), (.032, .036), (.026, .030)], (1, 0, 0)), "forging"),
             ("stay", beam_along(curve([box + (.028, .020, .045), box + (.090, .060, .075), plug + out * .060], 6), [(.016, .0045)] * 6, (0, 0, 1)), "steel"),
             ("plug", turning([(.002, 0), (.002, .022), (.018, .022), (.018, .026), (.034, .026), (.034, .020), (.062, .020), (.066, .014), (.066, 0)], plug, out, 14), "bright")]
    lead = curve([plug + out * .060, plug + out * .105 + (0, 0, -.03), box + (.120, -.012, -.02), box + (.075, -.040, -.03), box + (.024, -.006, -.03)], 12)
    parts.append(("lead", tube(lead, .0115, 7), "cable"))
    return [(f"umbilical_{name}", shape, look) for name, shape, look in parts]


def shapes(fit="ifrit"):
    """Every mesh by name, with the material it wears."""
    fit = FITS[fit] if isinstance(fit, str) else fit
    parts = beam() + release_gear() + umbilical()
    for n, z in enumerate(BRACES):
        parts += brace(z, f"brace_{n}") + ram(z, f"ram_{n}")
    parts += brace(STEADY, "steady")
    for n, (z, facing) in enumerate(zip(HOOKS, (1, 1))):
        parts += [(f"hook_{n}_{name}", shape, look) for name, shape, look in hook(z, facing)]
    parts += [(f"post_{n}", post(fit, where), "fairing") for n, where in enumerate(fit.posts)]
    for hand, side in (("port", 1), ("starboard", -1)):
        parts.append((f"foot_{hand}", foot(fit, side), "strut"))
        for n, strut in enumerate(fit.struts):
            parts.append((f"strut_{hand}_{n}", strut_shape(fit, strut, side), "strut"))
            parts += [(f"joint_{hand}_{n}_{name}", shape, look) for name, shape, look in foot_joint(fit, strut, side)]
    return parts


# Paint


def _row(k, s0, s1, t, pitch, **how):
    for s in np.linspace(s0, s1, max(round(abs(s1 - s0) / pitch), 1) + 1):
        k.screw(s, t, tail=False, **how)


def _wash(k, amount=.10):
    """Rain and hand dirt, drawn along the airflow."""
    k.color += (np.array(GRIME, np.float32) * .55 - k.color) * (amount * np.clip(k.noise(.30, .012) - .4, 0, 1.6))[..., None]


def _triangle(k, s, t, size, basis):
    """The red warning triangle for a cartridge fired unit."""
    p = k.window(s, t, size, size)
    (ax, _), (_, by) = basis
    d = polygon_distance(p.x * ax, p.y * by, [(-size * .5, size * .42), (size * .5, size * .42), (0, -size * .45)])
    k.lay(p, p.fill(d), RED, .45, lift=.02)
    k.lay(p, p.fill(d + size * .11), PALE, .45)


def fairing_skin():
    """Beam sides, post sides and the beam's top, each in two lengths. Across is metres forward from the strip's aft end."""
    k = Skin(FAIRING.wide, FAIRING.tall, FAIRING.scale, base=np.array(IFRIT_GREY), rough=.62, seed=61)
    wide = FAIRING.wide
    for name, tone in ((n, 1.05 if n.startswith("beam") else .975 if n.startswith("post") else 1.0) for n in FAIRING.heights):
        p = k.window(wide / 2, FAIRING.floors[name] + FAIRING.heights[name] / 2, wide / 2, FAIRING.heights[name] / 2 + .003)
        k.color[p.at] *= tone
    for hand, basis in (("port", MIRRORED), ("starboard", STARBOARD)):
        turn = basis[0][0]
        for end in ("aft", "fore"):
            floor = FAIRING.floors[f"beam_{hand}_{end}"]
            for t in (.026, .152):
                _row(k, .10, wide - .10, floor + t, .060, size=.0085, painted=.6)
            k.seam(.03, wide - .03, floor + .040, .0008, .3)
            low = FAIRING.floors[f"post_{hand}_{end}"]
            k.seam(.03, wide - .03, low + .250, .0008, .25)
            _row(k, .10, wide - .10, low + .050, .072, size=.0100, painted=.45)
        floor, low = FAIRING.floors[f"beam_{hand}_aft"], FAIRING.floors[f"post_{hand}_aft"]
        k.text("ASM-9A CARRIER", .93, floor + .112, .026, basis, PALE, weight=.17)
        k.note(["PN 71860-4480011-1", "SERNO 00058"], .93 - turn * .155, floor + .074, .0115, basis, PALE)
        k.placard(.58, floor + .096, .046, .024, lines=5, basis=basis)
        k.panel(1.72, floor + .096, .110, .042, corner=.010, pitch=.050, size=.0078, painted=.35, shade=.03)
        k.text("GAS LINE", 1.72, floor + .096, .0110, basis, PALE)
        k.panel(.62, low + .172, .120, .050, corner=.012, pitch=.048, size=.0085, painted=.35, shade=.025)
        k.panel(1.18, low + .172, .085, .050, corner=.012, pitch=.048, size=.0085, painted=.35, shade=-.03)
        k.text("CARTRIDGE", .62, low + .182, .0130, basis, PALE)
        k.text("ACCESS", .62, low + .160, .0130, basis, PALE)
        _triangle(k, .82, low + .172, .046, basis)
        floor, low = FAIRING.floors[f"beam_{hand}_fore"], FAIRING.floors[f"post_{hand}_fore"]
        k.text("NO STEP", 1.08, floor + .100, .021, basis, PALE)
        k.panel(.27, floor + .096, .090, .042, corner=.010, pitch=.050, size=.0078, painted=.35, shade=-.03)
        k.panel(.36, low + .196, .130, .044, corner=.012, pitch=.048, size=.0085, painted=.35, shade=.02)
        k.text("HOIST POINT", 1.36, floor + .100, .0125, basis, PALE)
        p = k.window(1.36, floor + .070, .02, .02)
        k.lay(p, p.fill(p.disc(.0095)), STEEL, .4, .85)
        k.lay(p, p.fill(p.disc(.0060)), (.03, .03, .03), .8, 0, -.8)
    for end in ("aft", "fore"):
        middle = FAIRING.floors[f"deck_{end}"] + DECK_WIDE / 2
        for t in (-.098, .098):
            _row(k, .30, wide - .12, middle + t, .064, size=.0085, painted=.4)
    middle = FAIRING.floors["deck_fore"] + DECK_WIDE / 2
    k.panel(.86, middle, .20, .056, corner=.020, pitch=.050, size=.0085, painted=.25, shade=.03)
    k.text("STEADY", .60, middle, .0130, PORT, PALE)
    middle = FAIRING.floors["deck_aft"] + DECK_WIDE / 2
    k.panel(.42, middle, .16, .050, corner=.020, pitch=.050, size=.0085, painted=.25, shade=.03)
    _wash(k)
    k.lay(k.hoop(0, wide), np.clip((k.noise(.0045, .0035) - 3.15) * 5, 0, 1) * .8, STEEL, .45, .7, -.05)
    k.finish(1.3)
    return k


def strut_skin():
    """Port and starboard struts in two lengths, then the foot. Up is round the section: trailing edge, top, leading edge, underside."""
    k = Skin(STRUTS.wide, STRUTS.tall, STRUTS.scale, base=np.array(IFRIT_GREY), rough=.66, seed=67)
    for hand, ahead in (("port", -1), ("starboard", 1)):
        # Lettering runs across the strut, to be read from the wingtip.
        basis = ((0, ahead), (-1, 0))
        inner, outer = (STRUTS.floors[f"{hand}_{end}"] + STRUT_EDGE for end in ("inner", "outer"))
        for edge in (inner, outer):
            for t, screws in ((-.276, -.262), (-.040, -.049), (.070, .060)):
                k.seam(0, STRUTS.wide, edge + t, .0008, .3)
                _row(k, .10, STRUTS.wide - .12, edge + screws, .070, size=.0075, painted=.6)
            # The leading edge, where paint wears through.
            p = k.window(STRUTS.wide / 2, edge, STRUTS.wide / 2, .03)
            worn = .0030 + .0012 * k.noise(.012, .02, (len(p.rows), len(p.cols)))
            k.lay(p, p.fill(np.abs(p.y) - worn) * .7, STEEL, .50, .75)
            k.text("NO STEP", 1.10, edge - .155, .032, basis, PALE)
        k.note(["STRUT ASSY", "71860-4480027-3"], 1.50, inner - .155 - ahead * .070, .0110, basis, PALE)
        k.panel(.70, inner - .155, .075, .050, corner=.010, pitch=.045, size=.0075, painted=.35, shade=.03)
        for edge, s in ((inner, .285), (outer, .060)):
            p = k.window(s, edge - .11, .03, STRUT_GIRTH / 2)
            k.lay(p, .30 * np.exp(-np.abs(p.x) / .004), GRIME)
            k.lay(p, p.fill(np.abs(p.x) - .0008), (.07, .07, .068), .85, 0, -.6)
            for t in np.linspace(-.33, .10, 10):
                for d in (-.016, .016):
                    k.screw(s + d, edge + t, .0090, .25, False)
    floor = STRUTS.floors["foot"]
    for t in (.022, FOOT_GIRTH - .022):
        _row(k, .12, FOOT_LONG - .09, floor + t, .078, size=.0150, painted=.2)
    k.panel(.80, floor + FOOT_GIRTH / 2, .11, .024, corner=.008, pitch=.055, size=.0070, painted=.3)
    _wash(k)
    k.finish(1.3)
    return k


def metal_skin():
    """Cadmium plate and machined faces gone dull: worn bright in places and dirty in others. Parts sample it by the way they face."""
    k = Skin(.8, .8, 1280, base=(.430, .428, .412), rough=.44, seed=71)
    k.metal[:] = .82
    k.color *= (1 + .045 * k.noise(.04, .03) + .045 * k.noise(.006, .006))[..., None]
    k.rough += .07 * k.noise(.03, .03) + .04 * k.noise(.05, .0012)
    p = k.hoop(0, .8)
    k.lay(p, .30 * np.clip(k.noise(.05, .03) - .8, 0, 1), GRIME, .60, .5)
    k.lay(p, np.clip((k.noise(.005, .004) - 2.2) * 3, 0, 1) * .7, (.68, .67, .64), .30, .95)
    k.finish(2.5)
    return k


def cream_skin():
    """The epoxy primer inside the release gear, stained by gas and hands."""
    k = Skin(.8, .8, 1280, base=CREAM, rough=.50, seed=73)
    for s in np.arange(.04, .8, .06):
        for t in (.365, .435):
            k.screw(s, t, .0085, .2, False)
    k.text("71860-4480040-1", .40, .40, .018, STARBOARD, STENCIL)
    p = k.hoop(0, .8)
    k.lay(p, .45 * np.clip(k.noise(.05, .025) - .5, 0, 1.3), np.array(GRIME) * .7, .6)
    k.lay(p, np.clip((k.noise(.004, .004) - 2.7) * 4, 0, 1) * .8, STEEL, .42, .8, -.04)
    k.finish(2.0)
    return k


PLAIN = {"steel": ((.545, .530, .500), .36, .95), "bright": ((.700, .690, .665), .22, 1.0), "rubber": ((.085, .083, .080), .72, 0),
         "cable": ((.110, .108, .104), .62, 0)}
SHEETS = {"fairing": fairing_skin, "strut": strut_skin, "forging": metal_skin, "cream": cream_skin}


def build(collection, scale=None, fit="ifrit"):
    """The root object at the missile's centre, whose children are the meshes, and the triangle count. Map sizes are fixed, so scale is ignored."""
    import bpy
    wear = {name: skin_material(f"carrier_{name}", sheet()) for name, sheet in SHEETS.items()}
    wear |= {name: plain_material(f"carrier_{name}", *values) for name, values in PLAIN.items()}
    parts = shapes(fit)
    root = bpy.data.objects.new("asat_carrier", None)
    collection.objects.link(root)
    for name, shape, look in parts:
        mesh = bpy.data.meshes.new(f"carrier_{name}")
        mesh.from_pydata(shape.vertices, [], shape.faces)
        mesh.uv_layers.new(name="skin").data.foreach_set("uv", np.array(shape.uvs, np.float32).ravel())
        mesh.materials.append(wear[look])
        mesh.shade_smooth()
        asat_missile._weld(mesh)
        mesh.set_sharp_from_angle(angle=np.radians(30))
        obj = bpy.data.objects.new(f"carrier_{name}", mesh)
        obj.parent = root
        collection.objects.link(obj)
    return root, triangles(parts)


def build_raptor(collection):
    return build(collection, fit="raptor")
