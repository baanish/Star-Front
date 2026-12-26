"""The slim carrier that holds one ASM-9A Mjolnir close under an aircraft's belly and pushes it down before its motor lights.

A faired beam lies along the belly and follows its curve. Its open underside holds two hooks for the missile's lugs, two
ejector rams and the gas bottle that feeds them. Sway braces reach out either side to steady the missile. The braces,
rams, finishes and markings are the back carrier's own, turned over to face down.

The finished meshes have their nose along +Z, their top along +Y and their origin at the missile's centre.
"""
import numpy as np

import asat_missile
from asat_carrier import (HOOKS, Strips, _row, _triangle, _wash, beam_along, brace, curve, metal_skin, missile_radius, ram, slab, tube,
                          turned, turning)
from asat_missile import Shape, triangles
from missile_materials import GRIME, MIRRORED, RED, STARBOARD, STEEL, STENCIL, Skin, plain_material, skin_material

# The belly above the missile's centre, as (z, height on the centreline, .10 out, .20 out).
CENTRE = (0, -1.50, 1.85)
BELLY = ((-1.85, .402, .403, .410), (-1.45, .402, .403, .408), (-.05, .402, .403, .409), (.55, .402, .404, .411), (1.15, .402, .404, .413),
         (1.55, .403, .405, .414))
SEAT = .002

FACE, DEEP, FLOOR = .343, .291, .392
SLOT, SLOT_HALF = (-1.270, .062), .062
BRACES, STEADY = (-.892, -.314), .838
BREECH = sum(BRACES) / 2
PLUG = -1.385
CUT = -.190


def belly(z, x=0.0):
    at, *heights = np.array(BELLY).T
    return np.interp(abs(x), (0, .10, .20), [np.interp(z, at, h) for h in heights])


def _ease(z, a, b):
    f = np.clip((z - a) / (b - a), 0, 1)
    return f * f * (3 - 2 * f)


def face(z):
    """Height of the beam's underside: flat along the slot, deeper where the missile narrows, and swept up at both ends."""
    return FACE + .016 * _ease(z, -1.36, -1.50) - (FACE - DEEP) * _ease(z, .13, .58) + .062 * _ease(z, .84, 1.10)


# The beam from its underside up to the belly: (half width, tail, nose, height at (z, x)).
RINGS = ((.097, -1.500, 1.100, lambda z, x: face(z)),
         (.110, -1.508, 1.110, lambda z, x: face(z) + .010),
         (.114, -1.548, 1.160, lambda z, x: belly(z, x) - .025),
         (.122, -1.562, 1.176, lambda z, x: belly(z, x) - .011),
         (.146, -1.594, 1.214, lambda z, x: belly(z, x) - .0065),
         (.150, -1.600, 1.220, lambda z, x: belly(z, x) - .0035),
         (.150, -1.600, 1.220, lambda z, x: belly(z, x) - SEAT))


def _stations():
    """Shares of the beam's length, close together where its plan or the slot's end curves."""
    ends = [SLOT[0] + SLOT_HALF * k for k in (0, .03, .12, .28, .50, .75, 1)] + [SLOT[1] - SLOT_HALF * k for k in (1, .75, .50, .28, .12, .03, 0)]
    along = [-1.500, -1.494, -1.480, -1.455, -1.420, -1.375, -1.325, *ends, -.90, -.55, CUT, .13, .22, .31, .40, .49, .58, .70, .80, .87, .93, .98, 1.025, 1.06, 1.083, 1.095, 1.100]
    _, tail, nose, _ = RINGS[0]
    return np.array([(z - tail) / (nose - tail) for z in sorted(along)])


SHARES = _stations()
SPLIT = int(np.argmin(np.abs(SHARES * 2.6 - 1.5 - CUT)))


def plan(f, half, end=.006):
    """Half width at a share of the length: a boat's plan, blunter aft."""
    d = np.clip(np.minimum(f / .165, (1 - f) / .27), 0, 1)
    return end + (half - end) * (1 - (1 - d) ** 2.3)


def half_width(z, ring=2):
    half, tail, nose, _ = RINGS[ring]
    return float(plan((z - tail) / (nose - tail), half))


SIDE_TALL, UNDER_WIDE = .184, .214
FAIRING = Strips(1.462, 1400, port_aft=SIDE_TALL, port_fore=SIDE_TALL, starboard_aft=SIDE_TALL, starboard_fore=SIDE_TALL,
                 under_aft=UNDER_WIDE, under_fore=UNDER_WIDE)
AFT_END, FORE_END = -1.600 - .02, CUT - .025


def _across(end, z):
    return z - (AFT_END if end == "aft" else FORE_END)


def _ring(ring, side, shares=SHARES):
    half, tail, nose, height = ring
    points = []
    for f in shares:
        x, z = side * plan(f, half), tail + (nose - tail) * f
        points.append((x, height(z, x), z))
    return np.array(points)


def opening(z):
    d = min(z - SLOT[0], SLOT[1] - z) / SLOT_HALF
    return SLOT_HALF * np.sqrt(max(1 - (1 - min(d, 1)) ** 2, 0)) if d > 1e-6 else 0.0


def beam():
    """The faired body: two sides and a flange on the belly, the underside round its slot, the slot, and the lid against the belly."""
    ends = (("aft", slice(None, SPLIT + 1)), ("fore", slice(SPLIT, None)))
    sides = Shape()
    for side, hand in ((1, "port"), (-1, "starboard")):
        net = np.array([_ring(ring, side) for ring in RINGS])
        # Measured down from the belly, so the paint's rows follow the flange.
        down = np.concatenate([np.cumsum(np.linalg.norm(np.diff(net, axis=0), axis=2)[::-1], 0)[::-1], np.zeros((1, len(SHARES)))])
        for end, part in ends:
            a, d = net[:, part], down[:, part]
            sides.grid(a, lambda i, j: FAIRING.uv(f"{hand}_{end}", _across(end, a[i, j, 2]), max(SIDE_TALL - .002 - d[i, j], .001)))
    for f in (0, -1):
        net = np.array([[_ring(ring, side)[f] for side in (-1, 1)] for ring in RINGS])
        sides.grid(net, lambda i, j: FAIRING.uv("port_aft", .30 + .01 * j, .02 + .005 * i))
    turned(sides, lambda q: np.array((q[0], -.01, .03 * np.sign(q[2]) * (abs(q[0]) < .007))))
    under = Shape()
    for end, part in ends:
        for side in (1, -1):
            edge = _ring(RINGS[0], side)[part]
            net = np.array([edge, [(side * opening(z), y, z) for _, y, z in edge]])
            under.grid(net, lambda i, j: FAIRING.uv(f"under_{end}", _across(end, net[i, j, 2]), UNDER_WIDE / 2 + net[i, j, 0]))
    turned(under, lambda q: (0, -1, 0))
    span = [z for z in _ring(RINGS[0], 1)[:, 2] if SLOT[0] - 1e-6 <= z <= SLOT[1] + 1e-6]
    trough = Shape().grid([[(side * opening(z), y, z) for z in span] for side, y in ((1, FACE), (1, FLOOR), (-1, FLOOR), (-1, FACE))],
                          lambda i, j: (.02 + .55 * (span[j] - SLOT[0]), .60 + (0, .049, .173, .222)[i]))
    turned(trough, lambda q: np.array((-q[0], -.02 if q[1] > FLOOR - .001 else 0, 0)))
    lid = Shape().grid([_ring(RINGS[-1], side) for side in (-1, 1)], lambda i, j: FAIRING.uv("port_aft", .30 + .01 * j, .02 + .01 * i))
    return [("beam", sides, "fairing"), ("face", under, "fairing"), ("trough", trough, "cream"), ("lid", turned(lid, lambda q: (0, 1, 0)), "fairing")]


# The release gear, drawn as the back carrier's is, facing up at a missile above it, then hung.


def hung(parts, roof=None):
    """Turn parts over to hang under the belly. roof trims whatever would stand above that height."""
    for _, shape, _ in parts:
        shape.vertices = [(-x, -y if roof is None else min(-y, roof), z) for x, y, z in shape.vertices]
    return parts


def block(at, reach, wide, tall):
    """A cast box with broken edges, lying along the beam."""
    x, y, z = at
    path = [(x, y, z + k * (reach - e)) for k, e in ((-1, 0), (-1, .005), (1, .005), (1, 0))]
    shape = beam_along(path, [(wide - .004, tall - .004), (wide, tall), (wide, tall), (wide - .004, tall - .004)], (1, 0, 0))
    return turned(shape, lambda q: q - np.array(at))


# From its pin, as (across the beam, towards the missile). The bill's back is an arc about the pin, so it swings out of the lug
# without rubbing the missile.
HOOK = [(-.012, -.009), (.014, -.009), (.0190, .010), (.0198, .045), (.0170, .0550), (.0095, .0610), (0, .0620), (-.0142, .0602), (-.0230, .0572),
        (-.0292, .0535), (-.0292, .0480), (-.0142, .0458), (.0026, .0478), (.0026, .026), (-.004, .020), (-.012, .009)]
HOOK_PIN = (.0142, -.383)


def hook(z, n):
    """A low hook between two cheeks. The lugs' holes face sideways, so it swings across the beam on a pin that runs along it."""
    at, along, across = np.array((*HOOK_PIN, z)), (1, 0, 0), (0, 0, 1)
    cheek = [(-.034, -.009), (.034, -.009), (.034, -.004), (.018, .011), (-.013, .011), (-.034, -.004)]
    crank = [(-.007, -.006), (.004, -.008), (.040, .007), (.044, .014), (.038, .020), (.002, .008)]
    parts = [("hook", slab(HOOK, .011, at, across, along), "bright")]
    parts += [(f"cheek_{k}", slab(cheek, .0045, at + (0, 0, side * .0185), across, along), "forging") for k, side in enumerate((-1, 1))]
    parts.append(("pin", turning([(-.031, 0), (-.031, .0065), (.031, .0065), (.031, 0)], at, across, 10), "steel"))
    parts.append(("crank", slab(crank, .0035, at + (0, 0, .0285 * (1 if n else -1)), across, along), "steel"))
    return [(f"hook_{n}_{name}", shape, look) for name, shape, look in parts]


def ram_foot(z, n):
    """The foot that pushes the missile: a rubbed rim round a dished face, held by one bolt."""
    at, up = (0, -missile_radius(z), z), (0, 1, 0)
    return [(f"ram_{n}_foot", turning([(-.0155, .020), (-.0125, .034), (-.0090, .0440), (-.0035, .0440), (-.0010, .0420), (-.0010, .0350), (-.0050, .0325), (-.0050, 0)], at, up, 20), "forging"),
            (f"ram_{n}_bolt", turning([(-.0055, .0135), (-.0020, .0135), (-.0012, .0120), (-.0012, 0)], at, up, 6), "bright")]


def release_gear():
    """What lies in the slot: the bed, the gas bottle with its two cartridges, the gas lines, the hooks' shaft, the latch and the wiring."""
    low = -FLOOR
    parts = []
    for n, z in enumerate((SLOT[0] + .3575, SLOT[1] - .3575)):
        parts.append((f"bed_{n}", block((0, low + .0055, z), .3075, .046, .0055), "cream"))
    parts.append(("bottle", turning([(-.165, 0), (-.165, .013), (-.152, .0185), (.134, .0185), (.138, .0150), (.160, .0150), (.163, .012), (.163, 0)],
                                    (0, -.3620, BREECH), (0, 0, 1), 16), "steel"))
    for n, k in enumerate((-.112, .100)):
        parts.append((f"strap_{n}", turning([(-.009, .0185), (-.009, .0212), (.009, .0212), (.009, .0185)], (0, -.3620, BREECH + k), (0, 0, 1), 16), "forging"))
    for n, k in enumerate((-.050, .038)):
        parts += [(f"cartridge_{n}", turning([(0, .0165), (.021, .0165), (.0225, .0150), (.0225, 0)], (0, -.3570, BREECH + k), (0, 1, 0), 14), "forging"),
                  (f"cap_{n}", turning([(.022, 0), (.022, .0095), (.0285, .0095), (.0285, 0)], (0, -.3570, BREECH + k), (0, 1, 0), 6), "bright")]
    for n, (side, start, stop) in enumerate(((1, BRACES[0] + .03, BREECH - .15), (-1, BREECH + .15, BRACES[1] - .03))):
        run = [(0, -.362, stop if side > 0 else start), (side * .026, -.361, (start + stop) / 2), (side * .030, -.362, start if side > 0 else stop)]
        parts.append((f"gas_line_{n}", tube(curve(run, 9), .0055, 8), "bright"))
    parts.append(("shaft", tube([(.0535, -.369, HOOKS[0] - .045), (.0535, -.369, HOOKS[1] + .045)], .0060, 8, True), "steel"))
    parts.append(("latch", block((.004, -.3700, -1.021), .041, .030, .014), "forging"))
    parts.append(("latch_key", turning([(0, .012), (.006, .012), (.008, .0105), (.008, 0)], (.004, -.3565, -1.020), (0, 1, 0), 6), "bright"))
    parts.append(("safety", block((.002, -.3690, -.200), .032, .024, .014), "forging"))
    parts.append(("safety_pin", turning([(0, .0085), (.008, .0085), (.0095, .0070), (.0095, 0)], (.002, -.3555, -.200), (0, 1, 0), 10), "red"))
    loom = [(-.049, -.374, SLOT[0] + .07), (-.052, -.366, -.98), (-.053, -.370, -.75), (-.049, -.364, -.45), (-.053, -.371, -.16), (-.049, -.374, SLOT[1] - .07)]
    parts.append(("loom", tube(curve(loom, 16), .0062, 8, True), "cable"))
    return parts


def umbilical():
    """A spring stay beside the beam that holds the plug against the missile until it pulls out."""
    a = np.radians(42)
    out, side = np.array((np.sin(a), np.cos(a), 0)), half_width(PLUG)
    plug, box = out * missile_radius(PLUG) + (0, 0, PLUG), np.array((side + .006, .372, PLUG + .085))
    parts = [("socket", block(box, .062, .027, .019), "forging"),
             ("stay", beam_along(curve([box + (.018, -.004, -.045), box + (.070, .004, -.070), plug + out * .058], 6), [(.014, .0035)] * 6, (0, 0, 1)), "steel"),
             ("plug", turning([(.002, 0), (.002, .022), (.018, .022), (.018, .026), (.034, .026), (.034, .020), (.060, .020), (.064, .014), (.064, 0)], plug, out, 14), "bright")]
    lead = curve([plug + out * .058, plug + out * .088 + (0, .002, .020), box + (.092, .002, -.020), box + (.060, -.004, .010), box + (.018, -.004, .015)], 17)
    parts.append(("lead", tube(lead, .0095, 8), "cable"))
    return [(f"umbilical_{name}", shape, look) for name, shape, look in parts]


def shapes():
    """Every mesh by name, with the material it wears."""
    parts = release_gear()
    for n, z in enumerate(BRACES):
        parts += brace(z, f"brace_{n}") + ram(z, f"ram_{n}")[:2] + ram_foot(z, n)
    parts += brace(STEADY, "steady")
    for n, z in enumerate(HOOKS):
        parts += hook(z, n)
    return beam() + hung(parts, FLOOR + .001) + umbilical()


# Paint
#
# The sheets are drawn in the missile's tones, then brought down together, since the game's sunlight is far stronger than the
# tones assume. PAINT_LEVEL is the middle value of the aircraft's own skin, in linear light.
PAINT = (.612, .604, .600)
PAINT_LEVEL, METAL_LEVEL, PRIMER_LEVEL = .137, .078, .180


def _toned(skin, level):
    """Scale a sheet's colour so that its middle value is level, in linear light."""
    linear = np.where(skin.color > .04045, ((skin.color + .055) / 1.055) ** 2.4, skin.color / 12.92)
    linear = np.clip(linear * (level / np.median(linear)), 0, 1)
    skin.color = np.where(linear > .0031308, 1.055 * linear ** (1 / 2.4) - .055, linear * 12.92).astype(np.float32)
    return skin


def forging_skin():
    """The back carrier's bare metal, with its bright chips held down: small parts would show the same ones over and over."""
    k = metal_skin()
    k.color = np.minimum(k.color, np.median(k.color, (0, 1)) * 1.16)
    return _toned(k, METAL_LEVEL)


def primer_skin():
    """The epoxy primer inside the slot, screwed down along both edges and stained by gas and hands."""
    k = Skin(.8, .8, 1280, base=(.700, .680, .600), rough=.50, seed=89)
    for s in np.arange(.04, .8, .06):
        for t in (.365, .435):
            k.screw(s, t, .0085, .2, False)
    p = k.hoop(0, .8)
    k.lay(p, .16 * np.clip(k.noise(.05, .025) - .2, 0, 2), np.array(GRIME) * .7, .6)
    k.lay(p, np.clip((k.noise(.004, .004) - 2.9) * 4, 0, 1) * .8, STEEL, .42, .8, -.04)
    k.finish(2.0)
    return _toned(k, PRIMER_LEVEL)


def fairing_skin():
    """The beam's sides, then its underside, each in two lengths. Across is metres forward from the strip's aft end."""
    k = Skin(FAIRING.wide, FAIRING.tall, FAIRING.scale, base=PAINT, rough=.52, seed=83)
    wide = FAIRING.wide
    for hand, basis in (("port", MIRRORED), ("starboard", STARBOARD)):
        turn = basis[0][0]
        for end in ("aft", "fore"):
            top = FAIRING.floors[f"{hand}_{end}"] + SIDE_TALL
            at = lambda z: _across(end, z)
            # A sealing bead against the belly, then the flange with its bolts, then the wall.
            p = k.window(wide / 2, top, wide / 2, .0065)
            k.lay(p, p.fill(np.abs(p.y) - .0042), (.12, .118, .112), .78)
            _row(k, .10 if end == "aft" else .04, wide - (.05 if end == "aft" else .12), top - .0185, .062, size=.0115, painted=.25)
            k.seam(0, wide, top - .040, .0007, .22)
            if end == "aft":
                # Where each brace leaves the beam: a cut edge, dirt and two bolts.
                for z in BRACES:
                    p = k.window(at(z), top - .068, .075, .030)
                    d = p.box(0, 0, .040, .021, .010)
                    k.lay(p, .38 * np.exp(-np.maximum(d, 0) / .006), GRIME)
                    k.lay(p, p.fill(np.abs(d - .004) - .0008), STEEL, .42, .7)
                    k.lay(p, p.fill(d), (.055, .054, .052), .85, 0, -.6)
                    for s in (-.056, .056):
                        k.screw(at(z) + s, top - .058, .0125, .15, False)
                k.panel(at(BREECH), top - .063, .105, .0155, corner=.006, pitch=.30, size=.0066, painted=.3, shade=.03)
                k.text("CARTRIDGES", at(BREECH), top - .063, .0098, basis, STENCIL)
                _triangle(k, at(BREECH + .150), top - .062, .028, basis)
                k.text("ASM-9A", at(-1.045), top - .060, .0170, basis, STENCIL, weight=.17)
                k.text("HOOK", at(HOOKS[0] - .040), top - .060, .0095, basis, STENCIL)
            else:
                k.text("HOOK", at(HOOKS[1]), top - .060, .0095, basis, STENCIL)
                k.panel(at(.420), top - .092, .115, .030, corner=.010, pitch=.050, size=.0075, painted=.3, shade=.025)
                k.text("BATTERY", at(.420), top - .092, .0125, basis, STENCIL)
                k.placard(at(.625), top - .088, .034, .019, lines=5, basis=basis)
                k.text("ASM-9A CARRIER", at(.215), top - .058, .0110, basis, STENCIL)
                k.note(["PN 71860-4490006-2", "SERNO 00012"], at(.055 - turn * .055), top - .060, .0074, basis, STENCIL)
                p = k.window(at(STEADY), top - .090, .070, .045)
                d = p.box(0, -.002, .034, .026, .010)
                k.lay(p, .36 * np.exp(-np.maximum(d, 0) / .006), GRIME)
                k.lay(p, p.fill(np.abs(d - .004) - .0008), STEEL, .42, .7)
                k.lay(p, p.fill(d), (.055, .054, .052), .85, 0, -.6)
                k.text("STEADY", at(.940), top - .070, .0095, basis, STENCIL)
                k.seam(at(.690), at(1.12), top - .125, .0007, .2)
    for end in ("aft", "fore"):
        middle = FAIRING.floors[f"under_{end}"] + UNDER_WIDE / 2
        at = lambda z: _across(end, z)
        a, b = (at(-1.20), wide - .02) if end == "aft" else (.04, at(.02))
        for t in (-.0800, .0800):
            _row(k, a, b, middle + t, .052, size=.0088, painted=.3)
        # The slot's rim is bare where hands and lugs rub it.
        p = k.window(wide / 2, middle, wide / 2, .085)
        reach = np.array([opening(z) for z in (p.x[0] + wide / 2 + (AFT_END if end == "aft" else FORE_END))])
        rim = np.abs(p.y) - reach - .0022 - .0008 * k.noise(.010, .02, (len(p.rows), len(p.cols)))
        k.lay(p, p.fill(rim) * (reach > .004), STEEL, .40, .8)
    middle = FAIRING.floors["under_fore"] + UNDER_WIDE / 2
    at = lambda z: _across("fore", z)
    k.panel(at(.300), middle, .130, .058, corner=.016, pitch=.050, size=.0085, painted=.25, shade=.03)
    k.note(["EJECTOR CARRIER", "ONE STORE ONLY", "MAX 2100 KG"], at(.375), middle, .0125, MIRRORED, STENCIL)
    for t in (-.0735, .0735):
        _row(k, at(.18), at(.70), middle + t, .058, size=.0088, painted=.3)
    k.panel(at(.600), middle, .085, .044, corner=.014, pitch=.050, size=.0085, painted=.25, shade=-.02)
    k.placard(at(.600), middle, .042, .020, lines=5, basis=MIRRORED)
    _triangle(k, at(.112), middle, .040, MIRRORED)
    middle = FAIRING.floors["under_aft"] + UNDER_WIDE / 2
    k.text("PUSH TEST", _across("aft", -1.385), middle, .0085, MIRRORED, STENCIL)
    p = k.window(_across("aft", -1.335), middle, .02, .02)
    k.lay(p, p.fill(p.disc(.0085)), STEEL, .4, .85)
    k.lay(p, p.fill(p.disc(.0058)), RED, .5)
    _wash(k)
    k.lay(k.hoop(0, wide), np.clip((k.noise(.0045, .0035) - 3.1) * 5, 0, 1) * .8, STEEL, .45, .7, -.05)
    k.finish(1.3)
    return _toned(k, PAINT_LEVEL)


TONES = {"steel": ((.372, .362, .342), .38, .95), "bright": ((.475, .468, .452), .30, 1.0), "rubber": ((.115, .112, .108), .72, 0),
         "cable": ((.085, .083, .080), .60, 0), "red": ((.400, .070, .055), .45, 0)}
SHEETS = {"fairing": fairing_skin, "forging": forging_skin, "cream": primer_skin}
# Turned parts and lines, whose few sides should shade as round.
ROUND = ("bottle", "cartridge", "strap", "gas_line", "shaft", "loom", "plug", "lead", "boss", "jack", "pad", "liner", "collar", "rod", "foot", "pin")


def build(collection, scale=None):
    """The root object at the missile's centre, whose children are the meshes, and the triangle count. Map sizes are fixed, so scale is ignored."""
    import bpy
    wear = {name: skin_material(f"belly_carrier_{name}", sheet()) for name, sheet in SHEETS.items()}
    wear |= {name: plain_material(f"belly_carrier_{name}", *values) for name, values in TONES.items()}
    parts = shapes()
    root = bpy.data.objects.new("asat_belly_carrier", None)
    collection.objects.link(root)
    for name, shape, look in parts:
        mesh = bpy.data.meshes.new(f"belly_carrier_{name}")
        mesh.from_pydata(shape.vertices, [], shape.faces)
        mesh.uv_layers.new(name="skin").data.foreach_set("uv", np.array(shape.uvs, np.float32).ravel())
        mesh.materials.append(wear[look])
        mesh.shade_smooth()
        asat_missile._weld(mesh)
        mesh.set_sharp_from_angle(angle=np.radians(50 if name.rstrip("_0123456789").endswith(ROUND) else 30))
        obj = bpy.data.objects.new(f"belly_carrier_{name}", mesh)
        obj.parent = root
        collection.objects.link(obj)
    return root, triangles(parts)
