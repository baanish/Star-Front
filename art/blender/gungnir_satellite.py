"""Gungnir: a strike satellite that carries eight tungsten rods, and the Gungnir Rod itself.

Eight bare rods stand in a ring round a slim metal core, noses down, and make up nearly the whole length. A small round
service module sits over their tails with the engine, two solar wings and the electronics. Metres, Z up; the rods leave
straight down. The rod lies along Y with its nose towards -Y.

Run: blender -b --factory-startup -P gungnir_satellite.py -- --out <folder> --cache <folder> [--views hero side rod ...]
"""
import argparse
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import radar_satellite as studio
from radar_satellite import Hull, shift, turn
import spacecraft_materials as skin

ROD_LENGTH, ROD_RADIUS, ROD_SPAN = 8.0, .19, .58
FIN_FOOT, FIN_ROOT = .115, .95          # where a fin starts and ends along the body, from the tail
GROOVE_START, GROOVE_PITCH, GROOVES = .98, .062, 36
JOINT = 4.60                            # where the two forged billets meet
NOSE_START, TIP_START = 6.4, 7.72

RODS, RING = 8, .67                     # rod axes stand on a circle of this radius
ROLL = 20                               # one fin points this far off straight out, which leaves the widest gaps between neighbours
RAISE = 3.5                             # height of the rods' tails above the origin; everything on the satellite is measured from the tails
CORE, CORE_FOOT = .27, -7.10
FRAMES = [-.20 - .90 * n for n in range(8)]
CLAMPS = FRAMES[2], FRAMES[6]
REELS = {1: (.29, .080), -1: (.35, .080)}   # band reel on each side of a rod's arm: back from the rod axis, and aside
DRUM = .030
SADDLE = 170                            # middle of the saddle, from straight out: halfway between two fins
HOOK_PIN = (.060, .055)                 # release hook pin: beside the rod axis, and above the tail
HOOK_OPEN = 30                          # degrees a release hook turns to let a rod go; the model has them closed

DECK, DECK_EDGE = (.26, .30), .86       # the plate the release units hang from
DRUM_WALL, DRUM_TOP = .625, .72
SKIN = .655                             # radius of the white plates round the module
RADIATOR = (1.14, .36)
PLATE = (.84, .26)
WING_Z = .50
PANEL, PANEL_GAP, PANELS = (.74, .80), .02, 4
WING_ROOT = 4.0 - PANELS * PANEL[0] - (PANELS - 1) * PANEL_GAP
WING_SUN = (0, -.45, .85)               # where the cells face: the sun stands above the satellite
CELL_MAP = (1.42, 1.90)                 # the cell map covers four of these small panels

SIZE = (8.0, 1.82, 9.0)                 # metres: X, Y, up
TRIANGLES = 19982                       # with its eight rods
EXHAUST = (0, 0, 4.5)                   # main engine, firing up
ROD_SIZE = (.58, 8.0, .58)
ROD_TRIANGLES = 826


# ---------------------------------------------------------------- drawn maps

def black_film(sheets):
    """Black insulation film for the few parts that carry no copper or amber: smooth, with soft creases."""
    face = skin.foil_face(sheets, "crumple", "black", scale=850, gain=.8, tile=True)
    face.color[:], face.metallic[:] = (.020, .020, .021), 0
    return face


def looped_noise(rng, down, across, rows, cols):
    """Smooth noise, 0 to 1, that repeats without a seam."""
    grid = np.pad(rng.random((down, across)).astype(np.float32), 2, mode="wrap")
    y, x = rows * 2 // down, cols * 2 // across
    grown = skin.resized(grid, rows + 2 * y, cols + 2 * x)
    return grown[y:y + rows, x:x + cols]


def rack_metal():
    """Bare aluminium bar: once round it in x, a metre along it in y. Repeats."""
    face = skin.Sheet((.5, 1), 1024, (.185, .187, .190), .70, .62)
    rng = np.random.default_rng(17)
    rows, cols = face.height.shape
    grain, cloud = looped_noise(rng, 6, 128, rows, cols), looped_noise(rng, 9, 5, rows, cols) * .6 + looped_noise(rng, 40, 20, rows, cols) * .4
    face.color *= (1 + .08 * (grain - .5) + .40 * (cloud - .5))[..., None] * np.array((1.01, 1, .985), np.float32)
    face.roughness += .10 * (grain - .5) + .22 * (cloud - .5)
    face.normal = skin.slopes((grain - .5) * .00005, face.size)
    return face


FITTINGS = {  # corner and size of each part on the sheet, metres
    "bay_plain": (.005, .005, .90, .106), "bay_cover": (.005, .116, .90, .106),
    "unit_front": (.005, .230, .14, .20), "unit_side": (.150, .230, .14, .20), "unit_plate": (.295, .230, .17, .17),
    "deck": (.005, .442, .590, .212), "saddle": (.470, .230, .07, .09), "tab": (.545, .230, .052, .056), "band": (.605, .230, .045, .42),
    "box_front": (.660, .230, .18, .22), "box_side": (.845, .230, .10, .22)}
FITTINGS_SIZE = .95, .66


def rack_fittings(scale=2000):
    """Core skin panels, release units, clamp bands and control boxes, with their bolts, lids and brackets."""
    face = skin.Sheet(FITTINGS_SIZE, scale, (.20, .20, .20), 0, .5)
    rng = np.random.default_rng(23)
    rows, cols = face.height.shape
    noise = lambda down, across: skin.resized(rng.random((down, across)).astype(np.float32), rows, cols)
    cloud = noise(20, 28) * .6 + noise(96, 140) * .4

    def bolt(x, y, radius=.0055):
        face.disc(x, y, radius * 1.7, color=(.13, .13, .13), roughness=.55)
        face.disc(x, y, radius * 1.45, color=(.36, .355, .34), metallic=.8, roughness=.42, height=.0008)
        face.disc(x, y, radius, color=(.46, .45, .43), metallic=.9, roughness=.36, height=.0040)

    def outline(x, y, w, h, wide=.0012, color=(.07, .07, .07), drop=-.0012):
        for box in ((x, y, x + w, y + wide), (x, y + h - wide, x + w, y + h), (x, y, x + wide, y + h), (x + w - wide, y, x + w, y + h)):
            face.paint(face.area(*box), color, 0, .6, drop)
    for name, (x, y, w, h) in FITTINGS.items():
        area = face.area(x, y, x + w, y + h)
        if name.startswith(("unit_front", "unit_side", "box")):
            face.paint(area, (.165, .168, .170), 0, .52)
            for edge in ((x, y, x + w, y + .0022), (x, y + h - .0022, x + w, y + h), (x, y, x + .0022, y + h), (x + w - .0022, y, x + w, y + h)):
                face.paint(face.area(*edge), (.24, .24, .235), .35, .45)       # paint thin on the edges
        elif name.startswith("bay"):
            face.paint(area, (.34, .34, .335), .40, .50)
        elif name in ("unit_plate", "saddle", "deck"):
            face.paint(area, (.250, .245, .236), .80, .50)
            outline(x, y, w, h, .0015, (.16, .155, .15), -.0006)
    for name in ("bay_plain", "bay_cover"):                                  # one bay of the core: rivets along each frame and down one seam
        x, y, w, h = FITTINGS[name]
        for px in (.018, .036, w - .036, w - .018):
            for py in np.arange(.010, h, .0212):
                face.disc(x + px, y + py, .0034, color=(.44, .44, .43), metallic=.40, roughness=.42, height=.0012)
        for px in np.arange(.060, w - .05, .030):
            face.disc(x + px, y + .008, .0030, color=(.43, .43, .42), metallic=.40, roughness=.42, height=.0010)
        face.paint(face.area(x, y, x + w, y + .0012), (.06, .06, .06), .3, .6, -.0010)
        for a, b, shade in ((.05, .31, .93), (.31, .62, 1.06), (.62, w - .05, .98)):
            face.color[face.area(x + a, y + .016, x + b, y + h)] *= shade
    x, y, w, h = FITTINGS["bay_cover"]
    face.paint(face.area(x + .36, y + .022, x + .56, y + .094), (.39, .39, .385), .40, .44, .003)
    outline(x + .36, y + .022, .20, .072)
    for px in np.linspace(.370, .550, 6):
        for py in (.030, .086):
            bolt(x + px, y + py, .0034)
    for px in (.16, .74):                                                    # vent holes
        face.disc(x + px, y + .058, .015, color=(.30, .30, .29), metallic=.8, roughness=.42, height=.0015)
        face.disc(x + px, y + .058, .011, color=(.008, .008, .009), metallic=0, roughness=.8, height=-.004)
    x, y, w, h = FITTINGS["unit_front"]
    face.paint(face.area(x + .012, y + .100, x + w - .012, y + .188), (.145, .148, .150), 0, .54, .0025)     # access lid
    outline(x + .012, y + .100, w - .024, .088)
    for px in (.021, w - .021):
        for py in (.109, .144, .179):
            bolt(x + px, y + py, .0038)
        bolt(x + px, y + .020)
    face.paint(face.area(x + .044, y + .020, x + .096, y + .088), (.250, .246, .238), .80, .46, .005)       # lever bracket
    outline(x + .044, y + .020, .052, .068, .001)
    bolt(x + .070, y + .034)
    bolt(x + .070, y + .074)
    face.paint(face.area(x + .040, y + .130, x + .100, y + .156), (.30, .30, .29), 0, .5, .003)            # blank data plate
    x, y, w, h = FITTINGS["unit_side"]
    face.paint(face.area(x + .018, y + .070, x + w - .018, y + .130), (.250, .246, .238), .80, .46, .004)    # strap to the deck
    outline(x + .018, y + .070, w - .036, .060, .001)
    for px in (.030, w - .030):
        for py in (.020, .085, .115, .180):
            bolt(x + px, y + py, .0048 if .05 < py < .15 else .0038)
    x, y, w, h = FITTINGS["unit_plate"]
    for px in (.015, w / 2, w - .015):
        for py in (.015, h - .015):
            bolt(x + px, y + py)
    x, y, w, h = FITTINGS["deck"]                                            # one slice of the deck, from the core out: rivets, pockets, rim bolts
    face.color[face.area(x, y, x + w, y + h)] *= .80
    for px in np.arange(.02, w - .02, .032):
        edge = .5 - .5 * (CORE + px) / DECK_EDGE
        for py in (edge * h + .012, h - edge * h - .012):
            face.disc(x + px, y + py, .0034, color=(.22, .22, .215), metallic=.8, roughness=.48, height=.0012)
    for px, radius in ((.120, .034), (.235, .046), (.440, .040)):
        face.disc(x + px, y + h / 2, radius + .006, color=(.27, .265, .255), metallic=.8, roughness=.44, height=.0020)
        face.disc(x + px, y + h / 2, radius, color=(.105, .105, .103), metallic=.8, roughness=.60, height=-.0060)
    face.paint(face.area(x + .330, y, x + .3315, y + h), (.05, .05, .05), .3, .6, -.0012)
    for py in np.linspace(.018, h - .018, 5):
        bolt(x + w - .016, y + py, .0045)
    x, y, w, h = FITTINGS["saddle"]
    for py in (.017, .073):
        for px in (.017, .053):
            bolt(x + px, y + py, .0042)
    for name in ("band", "tab"):                                             # clamp bands: spring steel, dull in the middle, bright on the worn edges
        x, y, w, h = FITTINGS[name]
        area = face.area(x, y, x + w, y + h)
        face.paint(area, (.42, .415, .40) if name == "band" else (.56, .55, .53), .75, .42)
        v, u = np.mgrid[0:face.height[area].shape[0], 0:face.height[area].shape[1]] / scale
        edge = np.minimum(u, w - u) if name == "band" else np.minimum(np.minimum(u, w - u), np.minimum(v, h - v))
        worn = np.clip(1 - edge / .007, 0, 1) ** 2
        face.height[area] -= .0025 * worn
        face.color[area] *= (1 + .30 * worn)[..., None]
        if name == "tab":
            bolt(x + w / 2, y + h / 2, .0100)
        else:
            face.paint(face.area(x + .008, y, x + .013, y + h), (.020, .020, .022), 0, .55, .0015)          # the latch's flat wire
    for name in ("box_front", "box_side"):
        x, y, w, h = FITTINGS[name]
        outline(x + .007, y + .007, w - .014, h - .014)
        for px in np.linspace(.015, w - .015, 5 if name == "box_front" else 3):
            for py in (.015, h - .015):
                bolt(x + px, y + py, .0034)
        for py in np.arange(.040, h - .035, .022):                           # cooling ribs
            face.paint(face.area(x + .025, y + py, x + w - .025, y + py + .008), (.155, .158, .160), 0, .52, .005)
    face.color *= (.86 + .28 * cloud)[..., None]
    face.roughness += (cloud - .5) * .16
    return face


def side_foil(sheets, scale=1500):
    """Four small copper blankets on one sheet, a quarter each, with their hems, buttons and taped corners.

    The creases are the angular ones of the crumpled foil: long folds that run side by side read as wood grain on panels this small."""
    face = skin.foil_face(sheets, "crumple", "orange_copper", scale=scale, gain=.62)
    half = face.size[0] / 2
    button = dict(color=(.62, .60, .55), metallic=1, roughness=.35)
    for x0 in (0, half):
        for y0 in (0, half):
            d, e = .020, half - .020
            for box in ((d, d, e, d), (d, e, e, e), (d, d, d, e), (e, d, e, e)):                          # stitched hem
                area = face.area(x0 + box[0] - .0007, y0 + box[1] - .0007, x0 + box[2] + .0007, y0 + box[3] + .0007)
                face.color[area] *= .35
                face.height[area] -= .0012
            for x in (.055, half - .055):
                for y in (.050, half - .050):
                    face.paint(face.area(x0 + x - .036, y0 + y - .030, x0 + x + .036, y0 + y + .030), skin.FOIL_TONES["amber"][0], .8, .18)
                    face.disc(x0 + x, y0 + y, .010, **button)
            for x in np.arange(.10, half - .05, .10):
                for y in (.010, half - .010):
                    face.disc(x0 + x, y0 + y, .0045, **button)
    face.normal = skin.slopes(face.height, face.size)
    return face


def radiator_plate(sheets, scale=1200):
    """White mirror tiles in panels of slightly different finish, with open joints, rows of screws and two copper patches."""
    rng = np.random.default_rng(4)
    w, h = RADIATOR
    face = skin.Sheet(RADIATOR, scale, (.68, .69, .68), 0, .16)
    tile = .030
    rows, cols = face.height.shape
    ups, middle = (0, .150, .355, .785, .990, w), .200
    finishes = iter(((.90, .30), (1.0, .14), (1.0, .18), (.88, .32), (.94, .24), (1.0, .16), (1.0, .13), (.90, .28), (.89, .33), (1.01, .17)))
    for a, b in zip(ups, ups[1:]):
        for low, high in ((0, middle), (middle, h)):
            shade, rough = next(finishes)
            face.color[face.area(a, low, b, high)] *= shade
            face.roughness[face.area(a, low, b, high)] = rough
    tilt = np.zeros((rows, cols, 2), np.float32)
    for c in range(math.ceil(w / tile)):
        for r in range(math.ceil(h / tile)):
            area = face.area(c * tile, r * tile, (c + 1) * tile, (r + 1) * tile)
            face.color[area] *= rng.normal(1, .014)
            tilt[area] = rng.normal(0, .0035, 2)
    for x in np.arange(tile, w, tile):
        face.paint(face.area(x, 0, x + .0008, h), (.60, .60, .59), None, .5)
    for y in np.arange(tile, h, tile):
        face.paint(face.area(0, y, w, y + .0008), (.60, .60, .59), None, .5)
    for box in [(x, 0, x, h) for x in ups[1:-1]] + [(0, middle, w, middle)]:
        x0, y0, x1, y1 = box
        face.paint(face.area(x0 - .005, y0 - .005, x1 + .005, y1 + .005), (.42, .42, .41), 0, .5)
        face.paint(face.area(x0 - .0025, y0 - .0025, x1 + .0025, y1 + .0025), (.10, .10, .10), 0, .6, -.002)
    for x in [.018, w - .018] + [x + d for x in ups[1:-1] for d in (-.020, .020)]:
        for y in np.arange(.03, h, .06):
            if abs(y - middle) > .015:
                face.paint(face.area(x - .008, y - .008, x + .008, y + .008), (.40, .37, .30), 0, .5)
                face.disc(x, y, .0036, color=(.03, .03, .03), roughness=.5)
    face.normal = skin.slopes(face.height, RADIATOR)
    face.normal[..., :2] += tilt
    for box in ((0, 0, w, .008), (0, h - .008, w, h), (0, 0, .008, h), (w - .008, 0, w, h)):               # binding tape
        face.paint(face.area(*box), skin.FOIL_TONES["amber"][0], .85, .3)
    face.normal /= np.linalg.norm(face.normal, axis=-1, keepdims=True)
    return face


def turned(points, degrees, middle=(.5, .5)):
    a = math.radians(degrees)
    p = np.asarray(points, float) - middle
    return p @ np.array(((math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a)))) + middle


def spear_patch(face, x, y, size, ink=(.022, .025, .030), field=(.33, .345, .345), rim=(.045, .055, .068), wear=.08, lean=-38):
    """The emblem: one winged spear, point down, on a grey disc."""
    around = np.linspace(0, 2 * math.pi, 48, endpoint=False)
    disc = lambda radius: np.stack([.5 + radius * np.cos(around), .5 + radius * np.sin(around)], -1)
    mask = lambda outline, smooth=False: skin.shape_mask(outline, size, face.scale, smooth)
    if rim is not None:
        skin.stamp(face, x, y, mask(disc(.49), True), rim, wear=wear, seed=1)
        skin.stamp(face, x, y, mask(disc(.445), True), field, wear=wear / 2, seed=2)
    blade = [(.5, .085), (.568, .285), (.518, .395), (.482, .395), (.432, .285)]
    shaft = [(.484, .39), (.516, .39), (.516, .905), (.484, .905)]
    lugs = [(.405, .440), (.595, .440), (.595, .472), (.405, .472)]
    for outline in (blade, shaft, lugs):
        skin.stamp(face, x, y, mask(turned(outline, lean)), ink, wear=wear, seed=4)


def name_plate(scale=1700):
    """White painted access plate that carries the name and the emblem."""
    face = skin.Sheet(PLATE, scale, (.70, .70, .68), 0, .40)
    rng = np.random.default_rng(12)
    rows, cols = face.height.shape
    w, h = PLATE
    face.color *= (.95 + .08 * skin.resized(rng.random((9, 28)).astype(np.float32), rows, cols))[..., None]
    for x in np.linspace(.016, w - .016, 9):
        for y in (.014, h - .014):
            face.disc(x, y, .0064, color=(.20, .20, .20), roughness=.5)
            face.disc(x, y, .0050, color=(.50, .49, .47), metallic=1, roughness=.4, height=.002)
    ink = (.045, .048, .055)
    spear_patch(face, .040, .045, .170)
    skin.stamp(face, .238, .098, skin.text_mask("GUNGNIR", .100, scale, .15), ink, wear=.03, seed=5)
    skin.stamp(face, .254, .058, skin.text_mask("SV-02  KEEP CLEAR OF RODS", .015, scale, .14), ink, wear=.05, seed=6)
    return face


# ---------------------------------------------------------------- parts

def strut(hull, start, end, radius):
    """Carbon tube with tapered metal ends."""
    a, b = np.array(start, float), np.array(end, float)
    way = (b - a) / np.linalg.norm(b - a)
    hull.tube(a + way * .07, b - way * .07, radius, "carbon", 6, caps=False)
    for p, d in ((a, way), (b, -way)):
        hull.tube(p, p + d * .08, radius * .6, "titanium", 5, radius * 1.25, caps=False)


def bar(hull, start, end, radius, sides=6, caps=False):
    """Bare metal bar or tube, starting anywhere on the metal sheet so that no two bars look alike."""
    first = len(hull.uvs)
    hull.tube(start, end, radius, "rack_metal", sides, caps=caps)
    u, v = hull.rng.random(2)
    hull.uvs[first:] = [[(a + u, b + v) for a, b in ring] for ring in hull.uvs[first:]]


def member(hull, start, end, width, caps=False):
    bar(hull, start, end, width * .7071, 4, caps)


def draped_cable(hull, points, radius, count, sides=4):
    """Cable on a smooth curve that starts and ends at the outer points, with its few rings where it bends most."""
    line = np.array(points, float)
    for _ in range(4):                                  # cut every corner, four times over
        a, b = line[:-1], line[1:]
        line = np.vstack([line[:1], np.stack([a * .75 + b * .25, a * .25 + b * .75], 1).reshape(-1, 3)[1:-1], line[-1:]])
    step = np.diff(line, axis=0)
    length = np.linalg.norm(step, axis=1)
    way = step / length[:, None]
    bend = np.r_[0, np.arccos(np.clip((way[1:] * way[:-1]).sum(1), -1, 1))]
    run = np.r_[0, np.cumsum(length / length.sum() * .12 + bend / bend.sum() * .88)]
    at = np.linspace(0, run[-1], count)
    hull.cable(np.stack([np.interp(at, run, line[:, i]) for i in range(3)], -1), radius, "cable_black", 1, sides)


def on_sheet(part, across, up):
    """Place on the fittings sheet, from 0 to 1 across and up one part."""
    x, y, w, h = FITTINGS[part]
    return (x + across * w) / FITTINGS_SIZE[0], (y + up * h) / FITTINGS_SIZE[1]


def fitted_box(hull, centre, size, front, side_part, end, hidden=()):
    """Box dressed from the fittings sheet: front on the X faces, side_part on the Y faces, end on top and bottom.

    hidden lists the faces to leave out, as (axis, sign)."""
    c, h = np.array(centre, float), np.array(size, float) / 2
    for axis, part in enumerate((front, side_part, end)):
        u, v = [(1, 2), (0, 2), (0, 1)][axis]
        for sign in (-1, 1):
            if (axis, sign) in hidden:
                continue
            ring = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
            corners = []
            for a, b in ring:
                p = c.copy()
                p[axis] += sign * h[axis]
                p[u] += a * h[u]
                p[v] += b * h[v]
                corners.append(p)
            places = [on_sheet(part, (a + 1) / 2, (b + 1) / 2) for a, b in ring]
            outward = sign > 0 if axis != 1 else sign < 0
            hull.quad(corners if outward else corners[::-1], "rack_fittings", places if outward else places[::-1])


def slab(hull, centre, size, material, hidden=()):
    """Plain box without the faces that touch something: hidden lists them as (axis, sign)."""
    c, h = np.array(centre, float), np.array(size, float) / 2
    for axis in range(3):
        u, v = (axis + 1) % 3, (axis + 2) % 3
        for sign in (-1, 1):
            if (axis, sign) in hidden:
                continue
            corners = np.tile(c, (4, 1))
            corners[:, axis] += sign * h[axis]
            corners[:, u] += np.array((-1, 1, 1, -1)) * h[u]
            corners[:, v] += np.array((-1, -1, 1, 1)) * h[v]
            hull.quad(corners[::sign], material)


def curved(hull, radius, depth, middle, size, segments, material, edge):
    """A plate bent round the module: size along the arc and up, its middle at an angle in degrees and a height."""
    reach = size[0] / radius / 2
    angles = math.radians(middle[0]) + np.linspace(-reach, reach, segments + 1)
    low, high = middle[1] - size[1] / 2, middle[1] + size[1] / 2
    at = lambda r, t, z: (r * math.cos(t), r * math.sin(t), z)
    for n, (a, b) in enumerate(zip(angles, angles[1:])):
        u, v = n / segments, (n + 1) / segments
        hull.quad((at(radius, a, low), at(radius, b, low), at(radius, b, high), at(radius, a, high)), material, ((u, 0), (v, 0), (v, 1), (u, 1)))
        back = radius - depth
        hull.quad((at(back, a, low), at(back, b, low), at(radius, b, low), at(radius, a, low)), edge)
        hull.quad((at(radius, a, high), at(radius, b, high), at(back, b, high), at(back, a, high)), edge)
    for t, sign in ((angles[0], 1), (angles[-1], -1)):
        ring = [at(radius - depth, t, low), at(radius, t, low), at(radius, t, high), at(radius - depth, t, high)]
        hull.quad(ring[::sign], edge)


def curved_blanket(hull, radius, start, stop, low, high, quarter, cells=(5, 4)):
    """A foil blanket bent round the module, dressed with one quarter of the side foil sheet."""
    column, row = quarter
    relief = hull.sheets["crumple"]
    half = relief.shape[0] // 2
    flat = Hull({"side": relief[row * half:(row + 1) * half, column * half:(column + 1) * half]})
    wide = math.radians(stop - start) * radius
    flat.blanket((0, 0, low), (0, wide, 0), (0, 0, high - low), "blanket_side", "side", cells, .18, .008)
    points = [((radius + x) * math.cos(math.radians(start) + y / radius), (radius + x) * math.sin(math.radians(start) + y / radius), z) for x, y, z in flat.vertices]
    hull.add(points, flat.faces, "blanket_side", [[((column + u) / 2, (row + v) / 2) for u, v in ring] for ring in flat.uvs])


def flat_ring(hull, inner, outer, z, material, sides=24, up=True, tile=1.0):
    """Flat ring, drawn in metres so that metal and foil keep their grain."""
    t = np.linspace(0, 2 * math.pi, sides, endpoint=False)
    points = [(r * math.cos(a), r * math.sin(a), z) for r in (inner, outer) for a in t]
    faces = [(i, sides + i, sides + (i + 1) % sides, (i + 1) % sides) for i in range(sides)]
    faces = faces if up else [f[::-1] for f in faces]
    hull.add(points, faces, material, [[(points[k][0] / tile, points[k][1] / tile) for k in f] for f in faces])


# ---------------------------------------------------------------- rod

STUD = .085                              # length of the stud behind the tail


def nose_radius(s):
    return ROD_RADIUS * (1 - .95 * ((s - NOSE_START) / (ROD_LENGTH - NOSE_START)) ** 1.45)


def rod_profile():
    """(distance from the tail, radius) along the body. The first part is the stud that the release hooks hold."""
    r = ROD_RADIUS
    line = [(0, .045), (.030, .045), (.036, .026), (STUD, .026), (.090, .150), (.105, .168), (.86, .168), (.93, r)]
    line += [(s, r) for s in STRIP_CUTS[:2]] + [(NOSE_START, r)]
    line += [(s, nose_radius(s)) for s in (6.65, STRIP_CUTS[2], 7.18, 7.46, TIP_START)]
    return line + [(7.92, .016), (ROD_LENGTH, 0)]


# The body's map holds half the way round, which repeats on the other side, in four lengths laid one above the other.
# The fin goes in the space left beside the last length.
ROD_MAP, ROD_SCALE = 2048, 850
ROD_COLOR = .120, .121, .126
STRIP_CUTS = 2.30, JOINT, 6.90
STRIP_ROWS, STRIP_EDGE = 512, 8
FIN_CORNER = 1.30, 3 * STRIP_ROWS / ROD_SCALE + .05


def rod_place_on_map(s, around, strip):
    """Place on the rod's map for a distance from the tail and a part of half a turn, 0 to 1."""
    start = (0, *STRIP_CUTS)[strip]
    rows = round(math.pi * ROD_RADIUS * ROD_SCALE)
    return (STRIP_EDGE + (s - start) * ROD_SCALE) / ROD_MAP, (strip * STRIP_ROWS + 2 + around * rows) / ROD_MAP


def rod_body(scale):
    """Half the way round the bare turned tungsten body: along the rod in x from the tail."""
    around = math.pi * ROD_RADIUS
    face = skin.Sheet((ROD_LENGTH, around), scale, ROD_COLOR, .78, .45)
    rng = np.random.default_rng(21)
    rows, cols = face.height.shape
    x, y = (np.arange(cols) + .5) / scale, (np.arange(rows) + .5) / scale
    fine = np.repeat(rng.random((1, cols)).astype(np.float32), rows, 0)                # lathe marks run round the rod
    broad = np.repeat(skin.resized(rng.random((1, 700)).astype(np.float32).repeat(2, 0), 2, cols)[:1], rows, 0)
    cloud = looped_noise(rng, 5, 160, rows, cols) * .5 + looped_noise(rng, 13, 480, rows, cols) * .3 + looped_noise(rng, 40, 1300, rows, cols) * .2
    face.color *= (.94 + .07 * fine + .05 * broad + .12 * (cloud - .5))[..., None]
    face.roughness += (fine - .5) * .05 + (broad - .5) * .03 + (cloud - .5) * .10
    # shallow buttress grooves, with a plain land left where the upper clamp grips
    grooved = (x > GROOVE_START) & (x < GROOVE_START + GROOVES * GROOVE_PITCH)
    number = (x - GROOVE_START) // GROOVE_PITCH
    grooved &= abs((number + .5) * GROOVE_PITCH + GROOVE_START + CLAMPS[0]) > .09
    phase = (x - GROOVE_START) % GROOVE_PITCH / GROOVE_PITCH
    depth = np.where(grooved, np.interp(phase, (0, .10, .22, .80, 1), (0, 1, 1, 0, 0)), 0).astype(np.float32)
    face.color *= (1 - .45 * depth)[None, :, None]
    face.roughness += depth * .12
    face.height = (fine - .5) * .00006 + (broad - .5) * .00012 + (cloud - .5) * .0004 - depth[None] * .0060
    # the shaft was turned and burnished in lengths, each with its own finish; a hairline where one pass stops
    passes = (0, .93, 3.22, 3.46, 3.98, 4.40, JOINT, 4.82, 5.34, 5.86, NOSE_START, 6.98, TIP_START, ROD_LENGTH)
    finish = ((.96, .03), (1, 0), (1.10, -.07), (.97, .02), (1.05, -.03), (.92, .05), (.94, .04), (1.08, -.05), (.97, .03), (1.05, -.02), (.98, .02), (.94, .0), (.88, -.04))
    for start, stop, (shade, rough) in zip(passes, passes[1:], finish):
        part = (x >= start) & (x < stop)
        face.color[:, part] *= shade
        face.roughness[:, part] += rough
    for s in passes[1:-1]:
        line = np.abs(x - s) < .0014
        face.color[:, line] *= .45
        face.height[:, line] -= .0004
    # the joint: a rolled groove, heat tint on both sides of it and a row of locking pins
    off = np.abs(x - JOINT)
    face.color *= (1 - np.clip(1 - off / .055, 0, 1)[:, None] * np.array((.16, .22, .20)))[None].astype(np.float32)
    face.height -= (np.clip(1 - off / .006, 0, 1) * .0040)[None].astype(np.float32)
    face.color[:, off < .0030] *= .35
    for n in range(6):
        for s in (JOINT - .075, JOINT + .075):
            at = (n + .5) * around / 6
            face.disc(s, at, .0125, color=(.040, .040, .042), roughness=.55)
            face.disc(s, at, .0105, color=(.146, .146, .150), roughness=.36)
            face.paint(face.area(s - .0075, at - .0012, s + .0075, at + .0012), (.030, .030, .032), None, .6)
    # flats milled for the handling cradle, each with two plugged lifting holes
    middle, half = around * .861, .046
    for s in (3.72, 6.10):
        area = face.area(s - .070, middle - half, s + .070, middle + half)
        w = y[area[0]] - middle
        cut = (ROD_RADIUS * np.cos(half / ROD_RADIUS) / np.cos(w / ROD_RADIUS) - ROD_RADIUS).astype(np.float32)
        across = skin.resized(rng.random((60, 2)).astype(np.float32), len(w), face.height[area].shape[1])
        face.height[area] = np.minimum(cut[:, None], 0) + (across - .5) * .00006
        face.color[area] = np.array((.137, .138, .143), np.float32) * (.94 + .12 * across)[..., None]
        face.roughness[area] = .40 + .05 * across
        for d in (-.036, .036):
            face.disc(s + d, middle, .0105, color=(.182, .182, .185), roughness=.38)
            face.disc(s + d, middle, .0080, color=(.020, .020, .021), roughness=.65, height=float(cut.min()) - .002)
    # polished where the clamps hold it
    for z in CLAMPS:
        rub = np.clip(1 - np.abs(x + z) / .040, 0, 1) ** .5
        streak = skin.resized(rng.random((26, 3)).astype(np.float32), rows, cols)
        worn = rub[None] * (.55 + .45 * streak)
        face.color *= (1 + .24 * worn)[..., None]
        face.roughness -= .13 * worn
        for d in (-.0245, .0245):
            face.color[:, np.abs(x + z - d) < .0009] *= .6
    # alignment mark across the joint, and the name
    mark = around * .611
    for s0, s1 in ((JOINT - .050, JOINT - .012), (JOINT + .012, JOINT + .050)):
        face.paint(face.area(s0, mark - .0012, s1, mark + .0012), (.30, .30, .295), None, .55)
    name = skin.text_mask("GUNGNIR ROD", .026, scale, .15)[:, ::-1]
    skin.stamp(face, 5.02, mark - name.shape[0] / scale / 2, name, (.30, .30, .295), wear=.05, seed=31)
    face.metallic[:] = .78
    edge = 8                                                                     # slopes that carry on round the rod
    face.normal = skin.slopes(np.pad(face.height, ((edge, edge), (0, 0)), mode="wrap"), (ROD_LENGTH, (rows + 2 * edge) / scale))[edge:-edge]
    return face


def fin_face(scale):
    """Both sides of a fin: the same metal, ground along the airflow, dark in the root weld."""
    size = (.88, .16)
    face = skin.Sheet(size, scale, (.074, .075, .078), .78, .60)
    rng = np.random.default_rng(5)
    rows, cols = face.height.shape
    streaks = skin.resized(rng.random((rows // 2, 8)).astype(np.float32), rows, cols)
    cloud = skin.resized(rng.random((7, 28)).astype(np.float32), rows, cols) * .6 + skin.resized(rng.random((30, 130)).astype(np.float32), rows, cols) * .4
    face.color *= (.97 + .03 * streaks + .06 * (cloud - .5))[..., None]
    face.roughness += (streaks - .5) * .05 + (cloud - .5) * .08
    foot = np.clip(1 - np.arange(rows) / scale / .018, 0, 1)[:, None]
    face.color *= 1 - .50 * foot[..., None] * (.6 + .8 * cloud[..., None])
    face.normal = skin.slopes((streaks - .5) * .00005, size)
    return face


def rod_skin():
    """The one map of the rod: four lengths of the body and a fin."""
    face = skin.Sheet((ROD_MAP / ROD_SCALE,) * 2, ROD_SCALE, ROD_COLOR, .78, .45)
    face.normal = np.zeros((ROD_MAP, ROD_MAP, 3), np.float32) + np.array((0, 0, 1), np.float32)
    body, fin = rod_body(ROD_SCALE), fin_face(ROD_SCALE)
    rows, cols = body.height.shape
    for strip, start in enumerate((0, *STRIP_CUTS)):
        first = round(start * ROD_SCALE) - STRIP_EDGE
        last = cols if strip == 3 else round(STRIP_CUTS[strip] * ROD_SCALE) + STRIP_EDGE
        take = np.ix_((np.arange(STRIP_ROWS) - 2) % rows, np.arange(max(first, 0), last))
        left = max(first, 0) - first
        area = slice(strip * STRIP_ROWS, (strip + 1) * STRIP_ROWS), slice(left, left + len(take[1][0]))
        for layer in ("color", "roughness", "normal"):
            getattr(face, layer)[area] = getattr(body, layer)[take]
    top, left = (round(c * ROD_SCALE) for c in FIN_CORNER[::-1])
    area = slice(top, top + fin.height.shape[0]), slice(left, left + fin.height.shape[1])
    for layer in ("color", "roughness", "normal"):
        getattr(face, layer)[area] = getattr(fin, layer)
    return face


def rod(hull):
    """The whole rod, centred, nose towards -Y: distance s from the tail sits at y = length / 2 - s."""
    line = rod_profile()

    def ring(s, r):
        t = np.linspace(0, 2 * np.pi, sides, endpoint=False) - np.pi / 2
        return np.stack([r * np.cos(t), np.full(sides, ROD_LENGTH / 2 - s), r * np.sin(t)], -1)
    for (s0, r0), (s1, r1) in zip(line, line[1:]):
        sides = 12 if s1 <= STUD else 24
        strip = sum(s0 >= cut for cut in STRIP_CUTS)
        place = lambda s, i, of: rod_place_on_map(s, i * 2 / sides - of * 2 // sides, strip)
        if r1 == 0:
            faces = [((i + 1) % sides, sides, i) for i in range(sides)]
            uvs = [[place(s0, i + 1, i), place(s1, i + .5, i), place(s0, i, i)] for i in range(sides)]
            hull.add(np.vstack([ring(s0, r0), [(0, ROD_LENGTH / 2 - s1, 0)]]), faces, "rod_skin", uvs)
        else:
            faces = [((i + 1) % sides, sides + (i + 1) % sides, sides + i, i) for i in range(sides)]
            uvs = [[place(s0, i + 1, i), place(s1, i + 1, i), place(s1, i, i), place(s0, i, i)] for i in range(sides)]
            hull.add(np.vstack([ring(s0, r0), ring(s1, r1)]), faces, "rod_skin", uvs)
    sides = 12
    hull.add(ring(0, line[0][1]), [tuple(range(sides))[::-1]], "rod_skin", [[rod_place_on_map(.004, (i % 6) / 6, 0) for i in range(sides)]])
    for k in range(6):
        with hull.at(turn("Y", 60 * k + 30)):
            fin(hull)


def fin(hull):
    """One fin in the plane x = 0, standing up from the body: straight leading edge, short tip, thin sharp edges."""
    foot, tip = .160, ROD_SPAN / 2
    back = lambda s, z, x: (x, ROD_LENGTH / 2 - s, z)
    outline = [(FIN_FOOT, foot), (FIN_ROOT, foot), (.240, tip), (.130, tip)]        # s, height
    inner = [(FIN_FOOT + .014, foot), (FIN_ROOT - .080, foot), (.246, tip - .018), (.143, tip - .018)]
    root_half, tip_half = .0080, .0040
    x0, y0 = FIN_CORNER
    uv = lambda ring: [((x0 + s - FIN_FOOT + .02) * ROD_SCALE / ROD_MAP, (y0 + z - foot + .012) * ROD_SCALE / ROD_MAP) for s, z in ring]
    for sign in (-1, 1):
        edge = [back(s, z, 0) for s, z in outline]
        face = [back(s, z, sign * (root_half if z == foot else tip_half)) for s, z in inner]
        order = lambda items: items if sign < 0 else items[::-1]
        hull.add(order(face), [(0, 1, 2, 3)], "rod_skin", [order(uv(inner))])
        for i in (1, 2, 3):
            j = (i + 1) % 4
            hull.add(order([edge[i], edge[j], face[j], face[i]]), [(0, 1, 2, 3)], "rod_skin", [order(uv([outline[i], outline[j], inner[j], inner[i]]))])


def rod_place(k):
    """Frame of rod k on the satellite: tail up at height 0."""
    return spoke(k, -ROD_LENGTH / 2) @ turn("Z", ROLL) @ turn("X", 90)


# ---------------------------------------------------------------- core and clamps

def spoke(k, z=0):
    """Frame of rod k's axis at height z: X straight out from the core."""
    return turn("Z", 360 / RODS * (k + .5)) @ shift(RING, 0, z)


def gap(k):
    """Frame of the gap between rods k - 1 and k: X straight out, on the core's axis."""
    return turn("Z", 360 / RODS * k)


def plugged_tube(hull, start, end, radius, material, sides):
    """Tube whose end is hidden in another part, so it has no face there."""
    hull.tube(start, end, radius, material, sides)
    del hull.faces[-1], hull.uvs[-1], hull.materials[-1]


def core(hull):
    """Bare aluminium tube in riveted bays, with ring frames, stringers and the harness that shows between the rods."""
    sides, levels = 16, [DECK[0]] + FRAMES[1:] + [CORE_FOOT]
    t = [2 * math.pi * (i + .5) / sides for i in range(sides + 1)]
    for n, (high, low) in enumerate(zip(levels, levels[1:])):
        for i in range(sides):
            a, b = [(CORE * math.cos(s), CORE * math.sin(s)) for s in t[i:i + 2]]
            part = "bay_cover" if (i * 5 + n * 3) % 7 == 0 else "bay_plain"
            hull.quad([(*a, low), (*b, low), (*b, high), (*a, high)], "rack_fittings", [on_sheet(part, u, v) for u, v in ((0, 0), (0, 1), (1, 1), (1, 0))])
    for z in FRAMES:
        hull.lathe([(CORE - .004, z - .020), (CORE + .024, z - .020), (CORE + .024, z + .020), (CORE - .004, z + .020)], "core_frame", sides)
    with hull.at(shift(0, 0, CORE_FOOT)):                                    # foot: closing cone and the tracking camera that looks down
        sides = 24
        hull.lathe([(.115, -.24), (.125, -.28), (.155, -.28), (.155, -.20)], ["black_paint", "titanium", "titanium"], sides)
        ring = [(math.cos(2 * math.pi * i / sides), math.sin(2 * math.pi * i / sides)) for i in range(sides)]
        cone = [(r * x, r * y, z) for r, z in ((.155, -.20), (.250, -.12), (.290, -.05)) for x, y in ring]           # in one piece, so that it is shaded round
        faces = [(low + i, low + (i + 1) % sides, low + sides + (i + 1) % sides, low + sides + i) for low in (0, sides) for i in range(sides)]
        hull.add(cone, faces, "clamp_steel", [[(0, 0)] * 4] * len(faces))
        hull.lathe([(.290, -.05), (.290, .02), (.262, .02)], "core_frame", sides)
        hull.add([(.116 * x, .116 * y, -.241) for x, y in ring], [tuple(range(sides))[::-1]], "lens", [[(0, 0)] * sides])
    for k in range(RODS):
        with hull.at(gap(k)):
            for z, high in zip(FRAMES[1:], FRAMES):                              # stringers between the frames
                y = .052 if k % 2 else -.052
                line = [(CORE - .006, y - .005), (CORE + .016, y - .005), (CORE + .016, y + .005), (CORE - .006, y + .005)]
                for (xa, ya), (xb, yb) in zip(line, line[1:]):
                    hull.quad([(xa, ya, z + .02), (xb, yb, z + .02), (xb, yb, high), (xa, ya, high)], "core_frame")
            if k % 2:
                continue
            for e, radius in ((-.018, .0085), (.004, .0110), (.024, .0070)):      # harness, tied down at every frame
                line = [(CORE + .012, e, .16)]
                for n, z in enumerate(FRAMES[:7]):
                    line += [(CORE + .036, e + hull.rng.normal(0, .003), z)]
                line = line if e < .02 else line[:4]
                hull.cable(line + [(CORE + .010, e, line[-1][2] - .12)], radius, "cable_black", 1, 3)
            for z in FRAMES[:7]:
                slab(hull, (CORE + .040, .002, z), (.018, .074, .026), "core_frame", [(0, -1)])


def controls(hull):
    """Control boxes on the core under the deck, one to every pair of rods, and one beside each clamp level."""
    for k in range(0, RODS, 2):
        with hull.at(gap(k)):
            fitted_box(hull, (CORE + .055, 0, .11), (.110, .170, .22), "box_front", "box_side", "saddle", [(0, -1)])
        with hull.at(gap(k + 1)):
            for z in CLAMPS:
                fitted_box(hull, (CORE + .040, 0, z + .26), (.060, .090, .17), "box_front", "box_side", "saddle", [(0, -1)])


def band_path(side):
    """One clamp band seen along the rod, from its reel round to the latch in front: points on the rod side, and their outward normals."""
    back, aside = REELS[side]
    reel = np.array((-back, side * aside))
    inner, winding = ROD_RADIUS + .001, DRUM * .8
    leave = math.atan2(reel[1], reel[0]) - side * math.acos((inner - winding) / np.hypot(*reel))
    angles = np.r_[leave, np.linspace(leave, side * math.radians(8), 7)]
    normals = np.stack([np.cos(angles), np.sin(angles)], -1)
    points = normals * inner
    points[0] = reel + winding * normals[0]
    return points, normals


def band(hull, side):
    """Thin steel band with the end fitting that the latch bolt holds."""
    points, normals = band_path(side)
    n, high = len(points), .0225
    ring = lambda depth, z: [(x, y, z) for x, y in points + normals * depth]
    corners = ring(0, -high) + ring(0, high) + ring(.004, -high) + ring(.004, high)
    run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
    run /= run[-1]
    faces, places = [], []
    for i in range(n - 1):
        a, b = run[i], run[i + 1]
        faces += [(2 * n + i, 2 * n + i + 1, 3 * n + i + 1, 3 * n + i), (n + i, 3 * n + i, 3 * n + i + 1, n + i + 1), (i, i + 1, 2 * n + i + 1, 2 * n + i)]
        places += [((0, a), (0, b), (1, b), (1, a)), ((.4, a), (.6, a), (.6, b), (.4, b)), ((.4, a), (.4, b), (.6, b), (.6, a))]
    faces.append((n, n + 1, 1, 0))                                           # the free length off the reel shows its back too
    places.append(((1, 0), (1, .3), (0, .3), (0, 0)))
    if side > 0:
        faces, places = [f[::-1] for f in faces], [p[::-1] for p in places]
    hull.add(corners, faces, "rack_fittings", [[on_sheet("band", *p) for p in place] for place in places])
    fitted_box(hull, (ROD_RADIUS + .0185, side * .032, 0), (.039, .026, .068), "tab", "tab", "tab", [(0, -1)])


def reel(hull, side):
    """Spring reel that winds a band up when the latch lets go."""
    back, aside = REELS[side]
    x, y = -back, side * aside
    hull.tube((x, y, -.034), (x, y, .034), DRUM, "motor_case", 7)


def clamp(hull):
    """What holds one rod at one level: an arm from the core, a padded saddle, two reels and the two bands with their latch."""
    member(hull, (CORE - RING - .012, 0, 0), (-ROD_RADIUS - .026, 0, 0), .044)
    bar(hull, (CORE - RING - .012, 0, .20), (-ROD_RADIUS - .045, 0, .012), .010, 5)
    with hull.at(turn("Z", SADDLE - 180)):
        fitted_box(hull, (-ROD_RADIUS - .018, 0, 0), (.036, .084, .120), "saddle", "saddle", "saddle", [(0, 1)])
    a, b = [np.array((-REELS[e][0], e * REELS[e][1])) for e in (-1, 1)]     # one plate under the arm carries both reels
    way = (b - a) / np.linalg.norm(b - a)
    across = np.array((-way[1], way[0])) * .018
    ring = [a - way * .014 - across, b + way * .014 - across, b + way * .014 + across, a - way * .014 + across]
    low, high = [[(*p, z) for p in ring] for z in (-.040, -.034)]
    for corners in [high, low[::-1]] + [(low[i], low[(i + 1) % 4], high[(i + 1) % 4], high[i]) for i in range(4)]:
        hull.quad(corners, "clamp_steel")
    for side in (1, -1):
        reel(hull, side)
        band(hull, side)
    # latch: one bolt through both end fittings, and the cutter that lets it go
    x = ROD_RADIUS + .021
    plugged_tube(hull, (x, -.060, 0), (x, .050, 0), .0100, "latch_bolt", 5)
    hull.tube((x, .045, 0), (x, .108, 0), .0185, "latch_cutter", 7)


def hook(hull):
    """One release hook, hung from its pin at the origin, on the +Y side of the rod. Its toe reaches under the head of the rod's stud."""
    slab(hull, (0, 0, -.050), (.026, .014, .124), "clamp_steel", [(2, 1)])
    slab(hull, (0, -.016, -.104), (.026, .028, .016), "clamp_steel", [(1, 1)])


def hook_place(k, side):
    """Frame of a release hook on its pin. Turning by HOOK_OPEN about X opens it."""
    return spoke(k) @ turn("Z", 0 if side > 0 else 180) @ shift(0, *HOOK_PIN)


def release_unit(hull):
    """Over one rod's tail: housing under the deck, gas pusher on the stud, a block for the two hook pins."""
    low = .078
    fitted_box(hull, (0, 0, (low + DECK[0] - .014) / 2), (.13, .13, DECK[0] - .014 - low), "unit_front", "unit_side", "unit_plate", [(2, 1)])
    fitted_box(hull, (0, 0, DECK[0] - .007), (.17, .17, .014), "saddle", "saddle", "unit_plate", [(2, 1)])
    fitted_box(hull, (0, 0, HOOK_PIN[1] + .006), (.044, .150, .034), "saddle", "saddle", "unit_plate")
    plugged_tube(hull, (0, 0, .001), (0, 0, .042), .022, "titanium", 7)
    for y in (-1, 1):
        hull.tube((-.027, y * HOOK_PIN[0], HOOK_PIN[1]), (.027, y * HOOK_PIN[0], HOOK_PIN[1]), .008, "titanium", 4)


def deck(hull):
    """The ring plate between the core and the module, with its ribs and braces. The release units hang from it."""
    low, high = DECK
    t = np.linspace(0, 2 * math.pi, 49)
    for n, (a, b) in enumerate(zip(t, t[1:])):
        halves = (-.5, 0) if n % 2 == 0 else (0, .5)                           # two steps round make one slice of the drawn deck
        for z, inner, up in ((low, CORE - .01, False), (high, DRUM_WALL - .02, True)):
            corners = [(r * math.cos(s), r * math.sin(s), z) for r, s in ((inner, a), (DECK_EDGE, a), (DECK_EDGE, b), (inner, b))]
            places = [on_sheet("deck", max(r - CORE, 0) / (DECK_EDGE - CORE), .5 + side * r / DECK_EDGE) for r, side in ((inner, halves[0]), (DECK_EDGE, halves[0]), (DECK_EDGE, halves[1]), (inner, halves[1]))]
            hull.quad(corners if up else corners[::-1], "rack_fittings", places if up else places[::-1])
        hull.quad([(DECK_EDGE * math.cos(s), DECK_EDGE * math.sin(s), z) for s, z in ((a, low), (b, low), (b, high), (a, high))], "rack_metal",
                  ((a, 0), (b, 0), (b, .04), (a, .04)))
    for k in range(RODS):
        with hull.at(gap(k)):
            slab(hull, (.575, 0, low - .022), (.53, .012, .044), "clamp_steel", [(2, 1)])   # rib under the plate
            bar(hull, (CORE + .015, 0, -.20), (.77, 0, low - .040), .0135, 6)
            slab(hull, (.765, 0, low - .032), (.060, .034, .060), "clamp_steel", [(2, 1)])
        with hull.at(spoke(k)):                                             # bolted pad of a release unit, seen from above
            hull.quad([(.105 + a * .066, b * .085, high + .002) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], "rack_fittings",
                      [on_sheet("unit_plate", *p) for p in ((0, 0), (1, 0), (1, 1), (0, 1))])
            # cable from the unit in to the control box beside it
            side = 1 if k % 2 else -1
            turned = math.radians(side * 22.5)
            inward = lambda r, y, z: (r * math.cos(turned) - y * math.sin(turned) - RING, r * math.sin(turned) + y * math.cos(turned), z)
            draped_cable(hull, [(-.064, side * .02, .20), (-.135, side * .03, .205), (-.180, side * .05, .12), inward(.450, -side * .05, .02),
                                inward(.425, -side * .045, .10), inward(.378, -side * .045, .13)], .0075, 9, 3)


def rack(hull):
    core(hull)
    controls(hull)
    deck(hull)
    for k in range(RODS):
        with hull.at(spoke(k)):
            release_unit(hull)
        for side in (1, -1):
            with hull.at(hook_place(k, side)):
                hook(hull)
        for z in CLAMPS:
            with hull.at(spoke(k, z)):
                clamp(hull)


# ---------------------------------------------------------------- service module

def thruster_pair(hull, matrix):
    with hull.at(matrix):
        for x in (-.095, .095):
            with hull.at(shift(x, 0, 0)):
                hull.lathe([(.042, 0), (.026, .055), (.047, .10), (.070, .17), (0, .075)], ["nozzle", "nozzle", "nozzle", "black_paint"], 11)


def patch_antenna(hull, x, y, z, height=.05):
    hull.tube((x, y, z), (x, y, z + height), .014, "machined", 5, caps=False)
    with hull.at(shift(x, y, z + height)):
        hull.lathe([(0, 0), (.048, 0), (.050, .012), (.040, .030), (0, .036)], "white_paint", 9)


def tank(hull, angle, out=.440, radius=.118):
    """Propellant tank under black film, in a metal cradle ring."""
    with hull.at(turn("Z", angle) @ shift(out, 0, DRUM_TOP + .092)):
        line = [(radius * math.cos(math.radians(a)), radius * math.sin(math.radians(a))) for a in (-46, -16, 14, 40, 64, 80)]
        hull.lathe(line + [(0, radius)], "crumple_black", 18)
        hull.lathe([(radius * .985, -.012), (radius * 1.05, -.012), (radius * 1.05, .010), (radius * .985, .010)], "titanium", 18)
        for a in (40, 160, 280):
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
            hull.tube((radius * 1.02 * c, radius * 1.02 * s, 0), (radius * 1.25 * c, radius * 1.25 * s, -.092), .007, "titanium", 5, caps=False)


def engine(hull):
    with hull.at(shift(0, 0, DRUM_TOP)):
        hull.lathe([(.270, 0), (.270, .055), (.285, .060), (.285, .078), (.252, .078), (.252, 0)], "machined", 28)    # ring the launcher held
        hull.lathe([(.150, 0), (.140, .040), (.080, .055), (.045, .092), (.068, .120)], ["crumple_amber", "crumple_amber", "titanium", "nozzle"], 14)
        hull.lathe([(.067, .118), (.118, .185), (.160, .245), (.178, .280), (.170, .280), (.108, .185), (.036, .092), (0, .092)],
                   ["nozzle", "nozzle", "nozzle", "nozzle", "nozzle", "black_paint", "black_paint"], 26)
        for n in range(3):
            with hull.at(turn("Z", 120 * n + 20)):
                hull.tube((.245, 0, .012), (.060, 0, .080), .009, "titanium", 5, caps=False)


def top(hull):
    """Everything packed on the roof round the engine."""
    z = DRUM_TOP
    flat_ring(hull, .10, DRUM_WALL - .02, z, "crumple_copper", 48, tile=1.2)
    engine(hull)
    tank(hull, 52)
    tank(hull, 232)
    # star trackers: two heads on one block, looking apart
    with hull.at(turn("Z", 138) @ shift(.445, 0, z)):
        hull.wrapped_box((0, 0, .058), (.200, .270, .110), "crumple_copper", 3, .008, .6)
        for y, a in ((-.068, 26), (.068, -30)):
            with hull.at(shift(0, y, .100) @ turn("Y", 24) @ turn("X", a)):
                hull.lathe([(.042, 0), (.042, .075), (.055, .082), (.055, .130), (.046, .130), (.043, .080), (0, .070)],
                           ["crumple_copper", "machined", "black_paint", "machined", "black_paint", "black_paint"], 9)
    # electronics with a white radiator lid
    with hull.at(turn("Z", 318) @ shift(.440, 0, z)):
        hull.wrapped_box((0, 0, .072), (.230, .310, .140), "crumple_copper", 3, .008, .6)
        hull.box((0, 0, .146), (.180, .250, .010), "white_paint")
        for y in (-.09, 0, .09):
            hull.tube((.112, y, .050), (.136, y, .050), .016, "machined", 6)
            hull.cable([(.134, y, .050), (.165, y + .01, .045), (.170, y + .03, .015), (.160, y + .05, .004)], .0065, "cable_black", 2, 3)
    # link antenna on a short wrapped arm over the edge
    with hull.at(turn("Z", 282) @ shift(.530, 0, z)):
        hull.wrapped_box((0, 0, .040), (.110, .100, .080), "crumple_amber", 2, .006, .6)
        hull.tube((0, 0, .075), (.085, 0, .135), .016, "machined", 6, caps=False)
        with hull.at(shift(.085, 0, .135) @ turn("Y", 118)):
            hull.lathe([(0, -.03), (.035, -.03), (.040, .004), (.118, .034), (.121, .042), (.112, .039), (.060, .020), (0, .012)],
                       ["black_paint", "black_paint", "black_paint", "machined", "white_paint", "white_paint", "white_paint"], 20)
            hull.tube((0, 0, .012), (0, 0, .066), .006, "machined", 5, caps=False)
            hull.tube((0, 0, .062), (0, 0, .076), .016, "black_paint", 7)
    with hull.at(turn("Z", 185) @ shift(.480, .05, z)):
        hull.box((0, 0, .045), (.130, .150, .090), "black_paint")
        hull.box((0, 0, .094), (.110, .130, .008), "clamp_steel")
    patch_antenna(hull, .06, .50, z)
    patch_antenna(hull, -.30, -.49, z, .10)
    # wide-angle antenna on a thin mast
    hull.tube((-.10, .52, z), (-.10, .52, z + .13), .010, "carbon", 6)
    hull.tube((-.10, .52, z + .13), (-.10, .52, z + .262), .019, "white_paint", 8, .010)
    for line in ([(.30, -.22, z + .06), (.12, -.30, z + .012), (-.14, -.33, z + .012), (-.40, -.10, z + .03), (-.42, .02, z + .05)],
                 [(-.28, .24, z + .05), (-.10, .34, z + .010), (.14, .33, z + .010), (.22, .30, z + .06)]):
        hull.cable(line, .009, "cable_black", 2, 4)


def module(hull):
    """The small round module: white plates front and back, copper blankets round the wing drives, thrusters between them."""
    low = DECK[1]
    hull.lathe([(DRUM_WALL, low), (DRUM_WALL, DRUM_TOP - .022), (DRUM_WALL - .022, DRUM_TOP)], ["crumple_amber", "titanium"], 48)
    middle = (low + DRUM_TOP - .02) / 2
    for angle in (90, 270):
        curved(hull, SKIN, .030, (angle, middle), RADIATOR, 8, "radiator", "white_paint")
        curved(hull, SKIN + .007, .007, (angle, middle), PLATE, 6, "name_plate", "white_paint")
    for quarter, start, stop in (((0, 0), -38, -1), ((1, 1), 1, 38), ((0, 1), 142, 179), ((1, 0), 181, 218)):
        curved_blanket(hull, DRUM_WALL + .006, start, stop, low + .012, DRUM_TOP - .030, quarter)
    for angle in (39.5, 140.5, 219.5, 320.5):
        with hull.at(turn("Z", angle) @ shift(SKIN, 0, middle + .02)):
            hull.wrapped_box((.020, 0, 0), (.090, .100, .230), "crumple_amber", 2, .006, .6)
            hull.box((.068, 0, 0), (.010, .085, .205), "machined")
            thruster_pair(hull, shift(.072, 0, 0) @ turn("Y", 90) @ np.diag((.60, .60, .60, 1)))
    # sun sensors and small boxes on the open shelf of the deck
    for angle, size in ((8, (.10, .16, .09)), (188, (.10, .16, .09)), (172, (.08, .10, .12)), (352, (.08, .10, .12))):
        with hull.at(turn("Z", angle) @ shift(.755, 0, low)):
            fitted_box(hull, (0, 0, size[2] / 2), size, "box_front", "box_side", "saddle", [(2, -1)])


# ---------------------------------------------------------------- wings

def wing(hull):
    """One solar wing along +X, cells up before it is turned."""
    (width, chord), thick = PANEL, .022
    h, t = chord / 2, thick / 2
    for n in range(PANELS):
        x0 = WING_ROOT + n * (width + PANEL_GAP)
        x1 = x0 + width
        u, v = n % 2 * .5, (0, .4283) if n // 2 == 0 else (1, .5717)          # a different quarter of the cell map for each panel
        cells = ((u, v[0]), (u + .5, v[0]), (u + .5, v[1]), (u, v[1]))
        front = ((x0, -h, t), (x1, -h, t), (x1, h, t), (x0, h, t))
        hull.quad(front, "cells", cells)
        hull.quad(((x1, -h, -t), (x0, -h, -t), (x0, h, -t), (x1, h, -t)), "panel_back", cells)
        for a, b in (((x0, -h), (x1, -h)), ((x1, -h), (x1, h)), ((x1, h), (x0, h)), ((x0, h), (x0, -h))):
            hull.quad(((*a, -t), (*b, -t), (*b, t), (*a, t)), "panel_edge")
        joint = x0 - PANEL_GAP / 2
        for y in (-.29, .29):
            slab(hull, (joint, y, -t - .009), (.080, .034, .018), "machined")
            hull.tube((joint, y - .024, t + .005), (joint, y + .024, t + .005), .008, "titanium", 4)
        if n:
            for y in (-.355, -.14, .12, .355):
                arc = [(joint - .024, 0), (joint - .010, .011), (joint + .010, .011), (joint + .024, 0)]
                for (xa, za), (xb, zb) in zip(arc, arc[1:]):
                    hull.quad(((xa, y - .013, t + .002 + za), (xb, y - .013, t + .002 + zb), (xb, y + .013, t + .002 + zb), (xa, y + .013, t + .002 + za)), "kapton")
    hub, edge = DRUM_WALL + .165, WING_ROOT - .02
    for y in (-.29, .29):
        strut(hull, (hub, y * .10, 0), (edge - .008, y, 0), .012)
    hull.tube((edge - .010, -.31, 0), (edge - .010, .31, 0), .010, "carbon", 6)
    hull.cable([(hub, .015, .015), (hub + .06, .07, .020), (hub + .12, .13, .020), (edge, .20, .015)], .007, "kapton", 2, 3)


def wing_drive(hull):
    with hull.at(shift(DRUM_WALL, 0, 0) @ turn("Y", 90)):
        hull.lathe([(.100, -.02), (.096, .045), (.072, .052), (.072, .100), (.054, .104), (.050, .185), (0, .185)],
                   ["crumple_amber", "crumple_copper", "machined", "titanium", "machined", "machined"], 12)


def wings(hull):
    tilt = math.degrees(math.atan2(-WING_SUN[1], WING_SUN[2]))
    for spin in (0, 180):
        with hull.at(shift(0, 0, WING_Z) @ turn("Z", spin)):
            wing_drive(hull)
        with hull.at(shift(0, 0, WING_Z) @ turn("X", tilt) @ turn("Z", spin)):       # tilt after the half turn, so both face the same way
            wing(hull)


# ---------------------------------------------------------------- building

class SlimHull(Hull):
    """A hull without wasted triangles: where a spun shape runs to a point, each slice is one triangle."""

    def add(self, points, faces, material, uvs):
        place = [tuple(p) for p in np.round(np.asarray(points, float), 6).tolist()]
        kept = [[n for n, i in enumerate(face) if place[i] != place[face[n - 1]]] for face in faces]
        super().add(points, [[face[n] for n in keep] for face, keep in zip(faces, kept)], material, [[uv[n] for n in keep] for uv, keep in zip(uvs, kept)])


def satellite(sheets):
    hull = SlimHull(sheets)
    with hull.at(shift(0, 0, RAISE)):
        for k in range(RODS):
            with hull.at(rod_place(k)):
                rod(hull)
        rack(hull)
        module(hull)
        top(hull)
        wings(hull)
    return hull


def plain_materials():
    looks = {name: {key: value for key, value in look.items() if key != "coat"} for name, look in skin.PLAIN.items()}
    looks["lens"] = dict(color=(.006, .008, .016), roughness=.06)
    looks["clamp_steel"] = dict(color=(.23, .225, .215), metallic=.80, roughness=.52)
    looks["core_frame"] = dict(color=(.50, .50, .49), metallic=.40, roughness=.42)
    looks["latch_bolt"] = dict(color=(.70, .69, .66), metallic=.75, roughness=.34)
    looks["latch_cutter"] = dict(color=(.62, .40, .11), metallic=.65, roughness=.38)
    looks["motor_case"] = dict(color=(.060, .061, .064), metallic=.3, roughness=.58)
    return {name: skin.material(name, **look) for name, look in looks.items()}


def materials(sheets):
    made = plain_materials()
    foil = lambda *a, **k: skin.foil_face(sheets, *a, **k)
    made["blanket_side"] = skin.material("blanket_side", side_foil(sheets))
    made["crumple_amber"] = skin.material("crumple_amber", foil("crumple", "amber", scale=850, gain=.55, tile=True), extension="REPEAT")
    made["crumple_copper"] = skin.material("crumple_copper", foil("crumple", "copper", scale=850, gain=.8, tile=True), extension="REPEAT")
    made["crumple_black"] = skin.material("crumple_black", black_film(sheets), extension="REPEAT")
    made["rack_metal"] = skin.material("rack_metal", rack_metal(), extension="REPEAT")
    made["rack_fittings"] = skin.material("rack_fittings", rack_fittings())
    made["cells"] = skin.material("cells", skin.solar_panel(CELL_MAP, columns=14, rows=33, seed=1))
    made["panel_back"] = skin.material("panel_back", skin.solar_back(CELL_MAP))
    made["radiator"] = skin.material("radiator", radiator_plate(sheets))
    made["name_plate"] = skin.material("name_plate", name_plate())
    return made | rod_materials()


def rod_materials():
    return {"rod_skin": skin.material("rod_skin", rod_skin())}


def smooth_cables(obj):
    """Cables have few sides: shade them round."""
    mesh = obj.data
    soft = {i for i, look in enumerate(mesh.materials) if look.name.startswith("cable")}
    sharp = mesh.attributes["sharp_edge"].data
    for face in mesh.polygons:
        if face.material_index in soft:
            for loop in face.loop_indices:
                sharp[mesh.loops[loop].edge_index].value = False


def build(collection, cache=None):
    """Make the satellite, with its eight rods, as one object in the collection."""
    sheets = skin.foil_sheets(cache or Path(__file__).resolve().parents[2] / "artifacts" / "foil")
    body = satellite(sheets).object("gungnir", materials(sheets), collection)
    smooth_cables(body)
    return [body]


def build_rod(collection):
    """Make one rod in the collection, centred, nose towards -Y. The rods on the satellite are this same shape."""
    hull = Hull({})
    rod(hull)
    return [hull.object("gungnir_rod", rod_materials(), collection)]


# ---------------------------------------------------------------- pictures

studio.SUN = Vector((.66, -.62, .42)).normalized()
studio.NADIR = Vector((-.05, .58, -.78)).normalized()
studio.SUNS = {}
ROD_SUN, ROD_NADIR = (.66, -.42, .62), Vector((-.25, .45, -.86)).normalized()
studio.VIEWS = {  # eye, target, lens, roll
    "hero": ((8.8, -15.5, 7.4), (.35, 0, .50), 41, -28),
    "side": ((1.6, -21.0, 1.6), (0, 0, 0), 47, 0),
    "cap": ((2.3, -3.5, 5.75), (.10, -.10, 3.75), 46, 0),
    "along": ((2.3, -3.6, -9.6), (.12, -.10, -2.2), 40, 0),
    "clamp": ((1.5, -2.2, 1.0), (.15, -.70, 1.55), 50, 0),
    "release": ((1.9, -2.6, 3.0), (.15, -.55, 3.45), 50, 0),
    "above": ((8.5, -12.0, 9.5), (0, 0, .5), 40, 0),
    "rod": ((8.4, -4.4, 2.6), (0, -.35, 0), 38, 12),
    "rod_tail": ((2.4, 4.9, .60), (0, 2.6, 0), 50, 0),
    "rod_middle": ((2.1, -1.2, .75), (0, -.60, 0), 45, 0),
}


def main():
    options = argparse.ArgumentParser()
    options.add_argument("--out", required=True)
    options.add_argument("--cache", required=True)
    options.add_argument("--views", nargs="+", default=["hero"])
    options.add_argument("--samples", type=int, default=128)
    options.add_argument("--size", type=int, nargs=2, default=(2400, 1500))
    options = options.parse_args(sys.argv[sys.argv.index("--") + 1:])
    out = Path(options.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    for rods in (False, True):
        views = [name for name in options.views if name.startswith("rod") == rods]
        if not views:
            continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        model, = build_rod(scene.collection) if rods else build(scene.collection, options.cache)
        corners = np.array([v.co for v in model.data.vertices])
        print("size", (corners.max(0) - corners.min(0)).round(3), "low", corners.min(0).round(3), "triangles",
              sum(len(p.vertices) - 2 for p in model.data.polygons), flush=True)
        for image in bpy.data.images:
            if "_color" in image.name:
                print("map", image.name, tuple(image.size), flush=True)
        if rods:
            studio.NADIR, studio.SUNS = ROD_NADIR, dict.fromkeys(views, ROD_SUN)
        studio.stage(options.samples, *options.size)
        for name in views:
            studio.look(name)
            scene.render.filepath = str(out / f"{name}.png")
            bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
