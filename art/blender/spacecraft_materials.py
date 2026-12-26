"""Materials shared by the spacecraft: foil, solar cells, radiator, radar antenna face and painted metal.

Every map is drawn here in numpy (colour, metallic, roughness, height), so the same arrays that dress the render can
be baked to a game texture set. Foil relief comes from foil_relief.py and is cached, because settling it is slow.
"""
from concurrent.futures import ProcessPoolExecutor
import math
from pathlib import Path

import numpy as np

from foil_relief import settle_foil, slopes, _grow

SIX = [(.03, .04), (.97, .04), (.03, .96), (.97, .96), (.5, .04), (.5, .96)]
BROAD = dict(size=(1.6, 1.1), resolution=512, bend=.6, spans=(2, 4, 8, 16), edges="down", fasteners=SIX, rough=.02,
             steps=(900, 600, 300, 60))
TAPE = dict(size=(2.0, .2), resolution=896, bend=.6, spans=(2, 8, 16), edges="down", rough=.02, skew=1.5, slack=.010,
            ceiling=.02, fasteners=[(.02, .5), (.25, .5), (.5, .5), (.75, .5), (.98, .5)])
SHEETS = {
    "blanket_a": dict(BROAD, slack=.010, ceiling=.06, seed=3, skew=1.2),
    "blanket_b": dict(BROAD, slack=.012, ceiling=.05, seed=4, skew=1.5, bend=.5, spans=(2, 6)),
    "blanket_c": dict(BROAD, slack=.014, ceiling=.05, seed=11, skew=1.3, bend=.5, spans=(2, 4, 10)),
    "crumple": dict(size=(1.2, 1.2), resolution=512, slack=.035, ceiling=.05, bend=.4, spans=(2, 4), seed=5, rough=.03),
    "tape_a": dict(TAPE, seed=6),
    "tape_b": dict(TAPE, seed=9),
}


def _settle_named(name):
    return name, settle_foil(**SHEETS[name])


def foil_sheets(cache):
    """All foil height fields, in metres, settled once and then read from the cache folder."""
    cache = Path(cache)
    cache.mkdir(parents=True, exist_ok=True)
    found = {name: np.load(cache / f"{name}.npy") for name in SHEETS if (cache / f"{name}.npy").exists()}
    missing = [name for name in SHEETS if name not in found]
    for name in missing:
        found[name] = _settle_named(name)[1]
        np.save(cache / f"{name}.npy", found[name])
    return found


def resized(array, rows, columns):
    flat = array.ndim == 2
    grown = _grow(array[..., None] if flat else array, (rows, columns))
    return grown[..., 0] if flat else grown


# ---------------------------------------------------------------- drawing

class Sheet:
    """Colour, metallic, roughness and height of one flat panel, drawn in metres from its lower left corner."""

    def __init__(self, size, pixels_per_metre, color, metallic, roughness):
        self.size, self.scale = size, pixels_per_metre
        shape = (int(round(size[1] * pixels_per_metre)), int(round(size[0] * pixels_per_metre)))
        self.color = np.ones((*shape, 3), np.float32) * np.array(color, np.float32)
        self.metallic = np.full(shape, metallic, np.float32)
        self.roughness = np.full(shape, roughness, np.float32)
        self.height = np.zeros(shape, np.float32)
        self.normal = None

    def area(self, x0, y0, x1, y1):
        at = lambda value: int(round(value * self.scale))
        return slice(max(0, at(y0)), max(at(y1), at(y0) + 1)), slice(max(0, at(x0)), max(at(x1), at(x0) + 1))

    def paint(self, area, color=None, metallic=None, roughness=None, height=None, mask=None):
        for name, value in (("color", color), ("metallic", metallic), ("roughness", roughness), ("height", height)):
            if value is None:
                continue
            target = getattr(self, name)[area]
            if mask is None:
                target[...] = value
            else:
                target[mask] = value

    def disc(self, x, y, radius, **paint):
        area = self.area(x - radius, y - radius, x + radius, y + radius)
        rows, cols = self.height[area].shape
        v, u = np.mgrid[0:rows, 0:cols]
        self.paint(area, mask=((u - (cols - 1) / 2) ** 2 + (v - (rows - 1) / 2) ** 2) <= (max(rows, cols) / 2) ** 2, **paint)

    def normals(self):
        if self.normal is not None:
            return self.normal
        return slopes(self.height, self.size)


def solar_panel(size, columns=19, rows=41, patches="black", seed=0, scale=870):
    """Cell side of one solar panel, x along the wing: strings of dark cells, silver interconnects, yellow bus bars."""
    rng = np.random.default_rng(seed)
    face = Sheet(size, scale, (.015, .013, .012), 0, .5)
    width, height = size
    margin, blank = .022, .10
    pitch_x, pitch_y = (width - 2 * margin) / columns, (height - blank - 2 * margin) / rows
    tilt = np.zeros((*face.height.shape, 2), np.float32)
    # Hold-down points: 3 columns by 5 rows are left free of cells around each.
    holds = [(c, r) for c in (3, columns - 4) for r in (6, rows - 7)]
    free = {(c + i, r + j) for c, r in holds for i in (-1, 0, 1) for j in (-2, -1, 0, 1, 2)}
    string_tone = rng.normal(1, .10, (columns, 3))
    for c in range(columns):
        for r in range(rows):
            x0, y0 = margin + c * pitch_x, blank + margin + r * pitch_y
            if (c, r) in free:
                continue
            tone = string_tone[c, r * 3 // rows] * rng.normal(1, .10)
            blue = rng.random()
            color = np.array((.0045, .0056, .0165)) * tone
            if blue > .93:
                color = np.array((.0045, .0075, .028)) * tone
            area = face.area(x0 + .0022, y0 + .0022, x0 + pitch_x - .0022, y0 + pitch_y - .0022)
            shape = face.height[area].shape
            v, u = np.mgrid[0:shape[0], 0:shape[1]] / scale
            crop = .012
            w, h = shape[1] / scale, shape[0] / scale
            corner = np.minimum(u, w - u) + (h - v)
            mask = corner > crop
            face.paint(area, color, 0, .10, .0006, mask)
            for axis in (0, 1):
                tilt[..., axis][area] = rng.normal(0, .004)
            # interconnect line under each cell, broken in the middle
            for a, b in ((.08, .30), (.36, .64), (.70, .92)):
                face.paint(face.area(x0 + a * pitch_x, y0 - .0012, x0 + b * pitch_x, y0 + .0016), (.55, .55, .54), 1, .38, .0008)
    gold = dict(color=(.78, .50, .12), metallic=1, roughness=.32, height=.0012)
    for c in range(columns):
        x0 = margin + c * pitch_x
        for y in (height - margin - .010, blank + margin - .014):
            face.paint(face.area(x0 + .012, y, x0 + pitch_x - .012, y + .009), **gold)
    for c, r in holds:
        x0, x1 = margin + (c - 1) * pitch_x, margin + (c + 2) * pitch_x
        y0, y1 = blank + margin + (r - 2) * pitch_y, blank + margin + (r + 3) * pitch_y
        if patches == "white":
            for i in range(3):
                for j in range(5):
                    face.paint(face.area(x0 + i * pitch_x + .002, y0 + j * pitch_y + .002, x0 + (i + 1) * pitch_x - .002,
                                         y0 + (j + 1) * pitch_y - .002), (.80, .80, .77), 0, .22, .0006)
        else:
            face.paint(face.area(x0 + .5 * pitch_x, y0 + pitch_y, x1 - .5 * pitch_x, y1 - pitch_y), (.030, .014, .008), 0, .45, .0004)
        for i in range(3):
            for y in (y0 - .012, y1 + .002):
                face.paint(face.area(x0 + (i + .15) * pitch_x, y, x0 + (i + .85) * pitch_x, y + .008), **gold)
        middle = (x0 + x1) / 2, (y0 + y1) / 2
        face.paint(face.area(middle[0] - .045, middle[1] - .035, middle[0] + .045, middle[1] + .035), (.015, .015, .016), 0, .6, 0)
        face.disc(*middle, .030, color=(.62, .62, .60), metallic=1, roughness=.35, height=.004)
    # wiring along the blank strip
    for i in range(5):
        y = .018 + i * .012
        face.paint(face.area(.05 + .12 * i, y, width - .05, y + .004), (.12, .030, .015), 0, .5, .003)
    normal = slopes(face.height, size)
    normal[..., :2] += tilt
    face.normal = normal / np.linalg.norm(normal, axis=-1, keepdims=True)
    return face


def solar_back(size, seed=0, scale=500):
    """Pale painted back of a solar panel with its harness and bonded inserts."""
    rng = np.random.default_rng(seed)
    face = Sheet(size, scale, (.55, .55, .52), 0, .5)
    face.color *= 1 + resized(rng.normal(0, .035, (9, 8)).astype(np.float32), *face.height.shape)[..., None]
    for x in np.arange(.2, size[0], .4):
        for y in np.arange(.2, size[1], .4):
            face.disc(x, y, .014, color=(.35, .35, .34), roughness=.4, height=.001)
    for y in (.32, .36, .40, size[1] - .3):
        face.paint(face.area(0, y, size[0], y + .014), (.70, .70, .68), 0, .4, .006)
    for x in np.arange(.15, size[0], .3):
        face.paint(face.area(x, .30, x + .05, .43), (.62, .24, .04), .7, .3, .008)
    return face


def antenna_face(size, bars=20, slots=30, tiles=3, seed=0, scale=900):
    """Radiating face: white ribs along the panel, crossed by copper slots, in tiles with hairline gaps.

    x is across the antenna and y along it."""
    rng = np.random.default_rng(seed)
    face = Sheet(size, scale, (.55, .545, .52), 0, .5)
    width, length = size
    pitch, step = width / bars, length / slots
    rows, cols = face.height.shape
    y, x = (np.arange(rows) + .5) / scale, (np.arange(cols) + .5) / scale
    in_bar, in_step = x % pitch, y % step
    rib = (np.abs(in_bar - pitch / 2) < pitch * .33)
    face.height[:] = np.where(rib, .004, 0)[None, :]
    face.color[:, ~rib] *= .80
    slot = (np.abs(in_step - step / 2) < .0052)[:, None] & (np.abs(in_bar - pitch / 2) < pitch * .33)[None, :]
    face.paint((slice(None), slice(None)), (.20, .045, .018), 0, .55, -.004, slot)
    shade = (np.abs(in_step - step / 2 - .0055) < .0015)[:, None] & rib[None, :]
    face.color[shade] *= .8
    # tooth pattern where the ribs stop at both ends
    end = (y < .012) | (y > length - .012)
    face.paint((slice(None), slice(None)), (.06, .035, .03), 0, .7, -.006, end[:, None] & ~rib[None, :])
    tile = length / tiles
    for i in range(tiles):
        for half in (0, 1):
            area = face.area(half * width / 2, i * tile, (half + 1) * width / 2, (i + 1) * tile)
            face.color[area] *= rng.normal(1, .055) * np.array((1, 1 + rng.normal(0, .004), 1 + rng.normal(0, .015)))
        if i:
            face.paint(face.area(0, i * tile - .0018, width, i * tile + .0018), (.10, .08, .07), 0, .7, -.003)
        for x0 in (.012, width - .012):
            for y0 in (i * tile + .03, i * tile + .055, (i + 1) * tile - .03):
                face.disc(x0, y0, .006, color=(.02, .02, .02), roughness=.6)
    face.paint(face.area(width / 2 - .001, 0, width / 2 + .001, length), (.22, .20, .19), 0, .7, -.002)
    return face


def radiator_face(size, tile=.042, seed=0, scale=900):
    """White optical solar reflector tiles with hairline joints, and a few that sit slightly off."""
    rng = np.random.default_rng(seed)
    face = Sheet(size, scale, (.70, .71, .70), 0, .16)
    columns, rows = int(np.ceil(size[0] / tile)), int(np.ceil(size[1] / tile))
    tilt = np.zeros((*face.height.shape, 2), np.float32)
    for c in range(columns):
        for r in range(rows):
            area = face.area(c * tile, r * tile, (c + 1) * tile, (r + 1) * tile)
            face.color[area] *= rng.normal(1, .012)
            tilt[area] = rng.normal(0, .003, 2)
    for c in range(1, columns):
        face.paint(face.area(c * tile - .0006, 0, c * tile + .0006, size[1]), (.42, .42, .41), 0, .5)
    for r in range(1, rows):
        face.paint(face.area(0, r * tile - .0006, size[0], r * tile + .0006), (.42, .42, .41), 0, .5)
    normal = slopes(face.height, size)
    normal[..., :2] += tilt
    face.normal = normal / np.linalg.norm(normal, axis=-1, keepdims=True)
    return face


FOIL_TONES = {  # colour, roughness, metallic: the film scatters some light, so foil is not a pure mirror
    "amber": ((.92, .45, .07), .24, .85), "copper": ((.92, .47, .19), .33, .82), "silver": ((.78, .77, .74), .22, .9),
    "orange_copper": ((.93, .36, .13), .31, .84),
    "black": ((.035, .034, .036), .30, .6),
}


def foil_face(sheets, name, tone, seams="", fine=0.0, scale=640, gain=1.0, tile=False):
    """A foil sheet with its border seam, buttons and taped corners. seams: "blanket", "tape" or nothing.

    tile makes the sheet repeat without a seam, for a material with extension="REPEAT"."""
    size = SHEETS[name]["size"]
    color, roughness, metallic = FOIL_TONES[tone]
    face = Sheet(size, scale, color, metallic, roughness)
    shape = face.height.shape
    relief = resized(sheets[name], *shape) * gain
    if fine:  # handling marks: a faint crumple, stronger in some places than others
        rng = np.random.default_rng(len(name) + shape[0])
        where = resized(rng.random((5, 7)).astype(np.float32) ** 3, *shape)
        relief = relief + resized(sheets["crumple"][::-1, ::-1], *shape) * where * fine
    if tile:  # fade the borders into the middle of the same sheet
        rows, cols = shape
        across, up = np.sin(np.pi * np.arange(cols) / cols), np.sin(np.pi * np.arange(rows) / rows)[:, None]
        inner = np.clip(np.minimum(across, up) * 2.6 - .3, 0, 1)
        inner = inner * inner * (3 - 2 * inner)
        relief = relief * inner + np.roll(relief, (rows // 2, cols // 2), (0, 1)) * (1 - inner)
    face.height = relief
    # creases scuff the surface a little
    normal = slopes(face.height, size)
    face.roughness += np.clip((1 - normal[..., 2]) * .25, 0, .15)
    width, height = size
    button = dict(color=(.62, .60, .55), metallic=1, roughness=.35)
    if seams == "blanket":
        rows, cols = shape
        v, u = np.mgrid[0:rows, 0:cols] / scale
        border = np.minimum(np.minimum(u, width - u), np.minimum(v, height - v))
        face.color[np.abs(border - .018) < .0012] *= .35
        face.height -= np.where(np.abs(border - .018) < .003, .0012, 0)
        for x, y in SIX:
            x, y = np.clip(x * width, .07, width - .07), np.clip(y * height, .07, height - .07)
            face.paint(face.area(x - .055, y - .045, x + .055, y + .045), FOIL_TONES["amber"][0], .8, .18)
            face.disc(x, y, .013, **button)
        for x in np.arange(.2, width, .2):
            for y in (.010, height - .010):
                face.disc(x, y, .005, **button)
    if seams == "tape":
        y = height * .36
        face.height[int(y * scale):] += .003
        face.color[int(y * scale) - 1:int(y * scale) + 1] *= .3
        for x in np.arange(.1, width, .2):
            face.disc(x, y - .018, .006, **button)
    face.normal = slopes(face.height, size)
    return face


# ---------------------------------------------------------------- markings

def _arc(x, y, rx, ry, start, stop, count=9):
    turn = np.radians(np.linspace(start, stop, count))
    return [(x + rx * math.cos(t), y + ry * math.sin(t)) for t in turn]


# Plain engineering capitals, drawn as pen strokes in a box one unit high.
LETTERS = {
    "A": (.62, [[(0, 0), (.31, 1), (.62, 0)], [(.11, .34), (.51, .34)]]),
    "B": (.56, [[(0, 0), (0, 1), (.32, 1)] + _arc(.32, .76, .22, .24, 90, -90) + [(0, .52)], [(.32, .52)] + _arc(.32, .26, .24, .26, 90, -90) + [(0, 0)]]),
    "C": (.56, [_arc(.28, .70, .28, .30, 20, 180) + _arc(.28, .30, .28, .30, 180, 340)]),
    "D": (.58, [[(0, 0), (0, 1), (.26, 1)] + _arc(.26, .68, .32, .32, 90, 0) + _arc(.26, .32, .32, .32, 0, -90) + [(0, 0)]]),
    "E": (.50, [[(.50, 1), (0, 1), (0, 0), (.50, 0)], [(0, .52), (.42, .52)]]),
    "F": (.48, [[(.48, 1), (0, 1), (0, 0)], [(0, .52), (.40, .52)]]),
    "G": (.58, [_arc(.29, .70, .29, .30, 25, 180) + _arc(.29, .30, .29, .30, 180, 360) + [(.58, .46), (.33, .46)]]),
    "H": (.56, [[(0, 0), (0, 1)], [(.56, 0), (.56, 1)], [(0, .52), (.56, .52)]]),
    "I": (.0, [[(0, 0), (0, 1)]]),
    "J": (.44, [[(.44, 1), (.44, .24)] + _arc(.22, .24, .22, .24, 0, -160)]),
    "K": (.56, [[(0, 0), (0, 1)], [(.54, 1), (0, .40)], [(.20, .62), (.56, 0)]]),
    "L": (.46, [[(0, 1), (0, 0), (.46, 0)]]),
    "M": (.70, [[(0, 0), (0, 1), (.35, .35), (.70, 1), (.70, 0)]]),
    "N": (.58, [[(0, 0), (0, 1), (.58, 0), (.58, 1)]]),
    "O": (.58, [_arc(.29, .70, .29, .30, 0, 180) + _arc(.29, .30, .29, .30, 180, 360) + [(.58, .70)]]),
    "P": (.54, [[(0, 0), (0, 1), (.28, 1)] + _arc(.28, .73, .26, .27, 90, -90) + [(0, .46)]]),
    "Q": (.58, [_arc(.29, .70, .29, .30, 0, 180) + _arc(.29, .30, .29, .30, 180, 360) + [(.58, .70)], [(.36, .22), (.60, -.04)]]),
    "R": (.56, [[(0, 0), (0, 1), (.28, 1)] + _arc(.28, .73, .26, .27, 90, -90) + [(0, .46)], [(.28, .46), (.56, 0)]]),
    "S": (.54, [_arc(.27, .74, .26, .26, 25, 230) + _arc(.27, .26, .27, .27, 70, -160)]),
    "T": (.56, [[(0, 1), (.56, 1)], [(.28, 1), (.28, 0)]]),
    "U": (.56, [[(0, 1), (0, .28)] + _arc(.28, .28, .28, .28, 180, 360) + [(.56, 1)]]),
    "V": (.60, [[(0, 1), (.30, 0), (.60, 1)]]),
    "W": (.84, [[(0, 1), (.20, 0), (.42, .80), (.64, 0), (.84, 1)]]),
    "X": (.58, [[(0, 0), (.58, 1)], [(0, 1), (.58, 0)]]),
    "Y": (.58, [[(0, 1), (.29, .48), (.58, 1)], [(.29, .48), (.29, 0)]]),
    "Z": (.54, [[(0, 1), (.54, 1), (0, 0), (.54, 0)]]),
    "0": (.54, [_arc(.27, .70, .27, .30, 0, 180) + _arc(.27, .30, .27, .30, 180, 360) + [(.54, .70)]]),
    "1": (.24, [[(0, .78), (.24, 1), (.24, 0)]]),
    "2": (.54, [_arc(.27, .73, .27, .27, 160, -30) + [(0, 0), (.54, 0)]]),
    "3": (.54, [_arc(.26, .75, .25, .25, 150, -90) + _arc(.26, .26, .28, .26, 85, -150)]),
    "4": (.56, [[(.42, 0), (.42, 1), (0, .30), (.56, .30)]]),
    "5": (.54, [[(.48, 1), (.06, 1), (.03, .55)] + _arc(.26, .32, .28, .32, 120, -140)]),
    "6": (.54, [[(.42, 1), (.06, .50)] + _arc(.27, .29, .27, .29, 160, -200, 16)]),
    "7": (.52, [[(0, 1), (.52, 1), (.18, 0)]]),
    "8": (.54, [_arc(.27, .76, .22, .24, -90, 270, 16), _arc(.27, .26, .27, .26, 90, 450, 16)]),
    "9": (.54, [[(.12, 0), (.48, .50)] + _arc(.27, .71, .27, .29, -20, 340, 16)]),
    "-": (.34, [[(0, .48), (.34, .48)]]), ".": (.0, [[(0, .03), (0, .04)]]), " ": (.24, []),
}


def text_mask(text, height, scale, weight=.16):
    """Coverage, 0 to 1, of a line of capitals height metres tall at scale pixels per metre."""
    pad = weight
    width = sum(LETTERS[c][0] + .26 for c in text) - .26 + 2 * pad
    unit = height * scale
    rows, cols = int(math.ceil((1 + 2 * pad) * unit)), int(math.ceil(width * unit))
    y, x = (np.mgrid[0:rows, 0:cols] + .5) / unit - pad
    nearest = np.full((rows, cols), 9.0)
    pen = 0
    for c in text:
        advance, strokes = LETTERS[c]
        for stroke in strokes:
            for (ax, ay), (bx, by) in zip(stroke, stroke[1:]):
                ax, bx = ax + pen, bx + pen
                along = np.clip(((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / max((bx - ax) ** 2 + (by - ay) ** 2, 1e-9), 0, 1)
                nearest = np.minimum(nearest, np.hypot(x - ax - along * (bx - ax), y - ay - along * (by - ay)))
        pen += advance + .26
    return np.clip((weight / 2 - nearest) * unit + .5, 0, 1).astype(np.float32)


def shape_mask(outline, size, scale, smooth=True, fine=4):
    """Coverage of a closed outline given in 0..1 of a square of size metres. smooth rounds it through its points."""
    points = np.asarray(outline, float)
    if smooth:
        t = np.linspace(0, 1, 6, endpoint=False)[:, None]
        rounded = []
        for i in range(len(points)):
            a, b, c, d = points[i - 1], points[i], points[(i + 1) % len(points)], points[(i + 2) % len(points)]
            rounded.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
        points = np.vstack(rounded)
    count = int(round(size * scale)) * fine
    y, x = (np.mgrid[0:count, 0:count] + .5) / count
    inside = np.zeros((count, count), bool)
    for (ax, ay), (bx, by) in zip(points, np.roll(points, -1, 0)):
        if ay != by:
            inside ^= ((ay > y) != (by > y)) & (x < (bx - ax) * (y - ay) / (by - ay) + ax)
    return inside.reshape(count // fine, fine, count // fine, fine).mean((1, 3)).astype(np.float32)


def stamp(face, x, y, mask, color, roughness=.55, wear=.25, seed=0):
    """Paint a mask onto a drawn Sheet with its lower left corner at x, y in metres. wear is how much paint has gone."""
    rng = np.random.default_rng(seed)
    top, left = int(round(y * face.scale)), int(round(x * face.scale))
    rows, cols = mask.shape
    area = slice(top, top + rows), slice(left, left + cols)
    grain = sum(resized(rng.random((max(3, rows // step), max(3, cols // step))).astype(np.float32), rows, cols) for step in (24, 9, 3)) / 3
    paint = mask * np.clip((grain - (.22 + .30 * wear)) * 9, .25, 1)
    face.color[area] += (np.array(color, np.float32) - face.color[area]) * paint[..., None]
    face.metallic[area] *= 1 - paint
    face.roughness[area] += (roughness - face.roughness[area]) * paint


# ---------------------------------------------------------------- Blender

def _image(name, array, data=True):
    import bpy
    rows, columns = array.shape[:2]
    pixels = np.ones((rows, columns, 4), np.float32)
    pixels[..., :3] = array if array.ndim == 3 else array[..., None]
    image = bpy.data.images.new(name, columns, rows, float_buffer=True, is_data=data)
    image.colorspace_settings.name = "Non-Color" if data else "Linear Rec.709"
    image.pixels.foreach_set(pixels.ravel())
    image.pack()
    return image


def material(name, face=None, color=(.5, .5, .5), metallic=0, roughness=.5, coat=0, extension="EXTEND", strength=1):
    """A Principled material, plain or dressed with the maps of a drawn Sheet."""
    import bpy
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Coat Weight"].default_value = coat
    shader.inputs["Coat Roughness"].default_value = .06
    if face is None:
        return mat

    def texture(label, array, data=True):
        node = nodes.new("ShaderNodeTexImage")
        node.image = _image(f"{name}_{label}", array, data)
        node.extension = extension
        node.interpolation = "Cubic"
        return node.outputs["Color"]
    links.new(texture("color", np.clip(face.color, 0, 1), False), shader.inputs["Base Color"])
    if np.ptp(face.metallic) > 0:
        links.new(texture("metallic", face.metallic), shader.inputs["Metallic"])
    else:
        shader.inputs["Metallic"].default_value = float(face.metallic.flat[0])
    links.new(texture("roughness", face.roughness), shader.inputs["Roughness"])
    bump = nodes.new("ShaderNodeNormalMap")
    bump.inputs["Strength"].default_value = strength
    links.new(texture("normal", face.normals() * .5 + .5), bump.inputs["Color"])
    links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    return mat


PLAIN = {
    "machined": dict(color=(.60, .59, .57), metallic=.9, roughness=.36),
    "titanium": dict(color=(.42, .40, .37), metallic=1, roughness=.38),
    "white_paint": dict(color=(.76, .76, .74), roughness=.45),
    "grey_paint": dict(color=(.30, .30, .30), roughness=.5),
    "black_paint": dict(color=(.012, .012, .013), roughness=.65),
    "carbon": dict(color=(.022, .022, .024), roughness=.33),
    "strut": dict(color=(.60, .58, .54), metallic=.65, roughness=.38),
    "radome": dict(color=(.50, .50, .47), roughness=.5),
    "panel_edge": dict(color=(.075, .022, .014), roughness=.45),
    "kapton": dict(color=(.70, .27, .03), metallic=.85, roughness=.25),
    "cable_white": dict(color=(.66, .65, .62), roughness=.55),
    "cable_black": dict(color=(.02, .02, .022), roughness=.5),
    "nozzle": dict(color=(.20, .185, .17), metallic=1, roughness=.42),
}


if __name__ == "__main__":
    import sys
    target = Path(sys.argv[1])
    target.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(6) as pool:
        for name, relief in pool.map(_settle_named, SHEETS):
            np.save(target / f"{name}.npy", relief)
