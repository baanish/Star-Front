"""Painted skins for the air-launched missiles.

A Skin is a flat sheet of paint, in metres, holding colour, metalness, roughness and relief. The body's sheet
wraps the airframe: across is distance from the tail, up is angle, with 0 at the top and 90 on the port side.
Everything drawn here is ordinary texture data, so a render shows exactly what the game's maps carry: no sheet
may pass 2048 pixels on its longest side, or 4096 for a missile's body.
NumPy only until a material is asked for, so a sheet can be previewed without Blender.
"""
import numpy as np

GHOST_GREY = (.640, .662, .676)
MOTOR_GREY = (.728, .738, .736)
CERAMIC = (.858, .842, .796)
YELLOW = (.880, .640, .120)
BROWN = (.500, .325, .205)
STENCIL = (.105, .108, .115)
FAINT = (.360, .375, .390)
RED = (.600, .115, .090)
STEEL = (.560, .545, .520)
GRIME = (.235, .215, .190)
PRIMER = (.580, .575, .420)
BARE = (.740, .735, .720)

PORT = ((-1, 0), (0, -1))
STARBOARD = ((1, 0), (0, 1))
AROUND = ((0, 1), (-1, 0))
MIRRORED = ((-1, 0), (0, 1))
HANGING = ((1, 0), (0, -1))

# Letters drawn as chamfered strokes on a .6 by 1 cell, with the bridges a cut stencil needs.
_C = .15
_BOWL = [(0, _C), (0, 1 - _C), (_C, 1), (.6 - _C, 1), (.6, 1 - _C), (.6, _C), (.6 - _C, 0), (_C, 0), (0, _C)]
_MID, _STEM, _TOP = (.24, -.2, .36, 1.2), (.13, -.2, .22, 1.2), (-.2, .78, .8, .865)
GLYPHS = {
    "A": ([[(0, 0), (0, 1 - _C), (_C, 1), (.6 - _C, 1), (.6, 1 - _C), (.6, 0)], [(0, .4), (.6, .4)]], _MID),
    "B": ([[(0, 0), (0, 1), (.45, 1), (.6, .87), (.6, .64), (.47, .52), (.6, .4), (.6, .13), (.45, 0), (0, 0)], [(0, .52), (.47, .52)]], _MID),
    "C": ([[(.6, .72), (.6, 1 - _C), (.6 - _C, 1), (_C, 1), (0, 1 - _C), (0, _C), (_C, 0), (.6 - _C, 0), (.6, _C), (.6, .28)]], _MID),
    "D": ([[(0, 0), (0, 1), (.6 - _C, 1), (.6, 1 - _C), (.6, _C), (.6 - _C, 0), (0, 0)]], _MID),
    "E": ([[(.6, 1), (0, 1), (0, 0), (.6, 0)], [(0, .52), (.48, .52)]], _STEM),
    "F": ([[(.6, 1), (0, 1), (0, 0)], [(0, .52), (.48, .52)]], _STEM),
    "G": ([[(.6, .75), (.6, 1 - _C), (.6 - _C, 1), (_C, 1), (0, 1 - _C), (0, _C), (_C, 0), (.6 - _C, 0), (.6, _C), (.6, .45), (.34, .45)]], _MID),
    "H": ([[(0, 0), (0, 1)], [(.6, 0), (.6, 1)], [(0, .52), (.6, .52)]], _MID),
    "I": ([[(.3, 0), (.3, 1)]], None),
    "J": ([[(.6, 1), (.6, _C), (.6 - _C, 0), (_C, 0), (0, _C), (0, .3)]], _MID),
    "K": ([[(0, 0), (0, 1)], [(.6, 1), (.05, .47)], [(.22, .62), (.6, 0)]], _STEM),
    "L": ([[(0, 1), (0, 0), (.58, 0)]], _STEM),
    "M": ([[(0, 0), (0, 1), (.3, .5), (.6, 1), (.6, 0)]], None),
    "N": ([[(0, 0), (0, 1), (.6, 0), (.6, 1)]], None),
    "O": ([_BOWL], _MID),
    "P": ([[(0, 0), (0, 1), (.6 - _C, 1), (.6, 1 - _C), (.6, .45 + _C), (.6 - _C, .45), (0, .45)]], _MID),
    "Q": ([_BOWL, [(.36, .24), (.62, -.04)]], _MID),
    "R": ([[(0, 0), (0, 1), (.6 - _C, 1), (.6, 1 - _C), (.6, .47 + _C), (.6 - _C, .47), (0, .47)], [(.34, .47), (.6, 0)]], _MID),
    "S": ([[(.6, .8), (.6, 1 - _C), (.6 - _C, 1), (_C, 1), (0, 1 - _C), (0, .64), (.6, .37), (.6, _C), (.6 - _C, 0), (_C, 0), (0, _C), (0, .2)]], _MID),
    "T": ([[(0, 1), (.6, 1)], [(.3, 1), (.3, 0)]], _TOP),
    "U": ([[(0, 1), (0, _C), (_C, 0), (.6 - _C, 0), (.6, _C), (.6, 1)]], _MID),
    "V": ([[(0, 1), (.3, 0), (.6, 1)]], None),
    "W": ([[(0, 1), (.12, 0), (.3, .6), (.48, 0), (.6, 1)]], None),
    "X": ([[(0, 0), (.6, 1)], [(0, 1), (.6, 0)]], None),
    "Y": ([[(0, 1), (.3, .48), (.6, 1)], [(.3, .48), (.3, 0)]], None),
    "Z": ([[(0, 1), (.6, 1), (0, 0), (.6, 0)]], None),
    "0": ([_BOWL], _MID),
    "1": ([[(.12, .82), (.32, 1), (.32, 0)]], None),
    "2": ([[(0, .74), (0, 1 - _C), (_C, 1), (.6 - _C, 1), (.6, 1 - _C), (.6, .62), (0, .14), (0, 0), (.6, 0)]], _MID),
    "3": ([[(0, .8), (0, 1 - _C), (_C, 1), (.6 - _C, 1), (.6, 1 - _C), (.6, .64), (.47, .52), (.6, .4), (.6, _C), (.6 - _C, 0), (_C, 0), (0, _C), (0, .2)], [(.22, .52), (.47, .52)]], _MID),
    "4": ([[(.46, 0), (.46, 1), (0, .33), (.6, .33)]], None),
    "5": ([[(.56, 1), (0, 1), (0, .56), (.6 - _C, .6), (.6, .6 - _C), (.6, _C), (.6 - _C, 0), (_C, 0), (0, _C)]], _MID),
    "6": ([[(.6, .8), (.6, 1 - _C), (.6 - _C, 1), (_C, 1), (0, 1 - _C), (0, _C), (_C, 0), (.6 - _C, 0), (.6, _C), (.6, .42), (.6 - _C, .57), (0, .57)]], _MID),
    "7": ([[(0, 1), (.6, 1), (.2, 0)]], None),
    "8": ([_BOWL, [(0, .52), (.6, .52)]], _MID),
    "9": ([[(0, .2), (0, _C), (_C, 0), (.6 - _C, 0), (.6, _C), (.6, 1 - _C), (.6 - _C, 1), (_C, 1), (0, 1 - _C), (0, .58), (_C, .43), (.6, .43)]], _MID),
    "-": ([[(.08, .48), (.52, .48)]], None), "/": ([[(.02, -.05), (.58, 1.05)]], None),
    ".": ([[(.2, .06), (.34, .06)]], None), ",": ([[(.3, .1), (.18, -.14)]], None),
    ":": ([[(.24, .2), (.38, .2)], [(.24, .72), (.38, .72)]], None),
    ">": ([[(0, .5), (.95, .5)], [(.6, .82), (1, .5), (.6, .18)]], None),
}



class Patch:
    """A window onto a sheet: pixel rows and columns, and metres from the window's centre."""

    def __init__(self, rows, cols, x, y, pixel):
        self.rows, self.cols, self.x, self.y, self.pixel = rows, cols, x[None, :], y[:, None], pixel
        self.at = np.ix_(rows, cols)

    def fill(self, distance):
        """Coverage of a shape from its signed distance in metres."""
        return np.clip(.5 - distance / self.pixel, 0, 1)

    def box(self, cx, cy, half_x, half_y, corner=0.0):
        qx, qy = np.abs(self.x - cx) - half_x + corner, np.abs(self.y - cy) - half_y + corner
        return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - corner

    def disc(self, radius):
        return np.hypot(self.x, self.y) - radius


def polygon_distance(x, y, corners):
    """Signed distance to a closed outline, negative inside."""
    near, inside = np.full(np.broadcast_shapes(x.shape, y.shape), 1e9, np.float32), False
    for (ax, ay), (bx, by) in zip(corners, corners[1:] + corners[:1]):
        ex, ey = bx - ax, by - ay
        along = np.clip(((x - ax) * ex + (y - ay) * ey) / (ex * ex + ey * ey), 0, 1)
        near = np.minimum(near, np.hypot(x - ax - along * ex, y - ay - along * ey))
        crosses = (ay > y) != (by > y)
        inside = inside ^ (crosses & (x < ax + (y - ay) * ex / (ey or 1e-9)))
    return np.where(inside, -near, near)


class Skin:
    def __init__(self, length, girth, scale, radius=None, base=GHOST_GREY, rough=.44, seed=1):
        """A sheet length by girth metres at scale pixels a metre. radius(s) wraps it round a body."""
        self.length, self.girth, self.scale, self.radius = length, girth, scale, radius
        self.width, self.height_px = round(length * scale), round(girth * scale)
        shape = (self.height_px, self.width)
        self.rng = np.random.default_rng(seed)
        self.color = np.empty((*shape, 3), np.float32)
        self.color[:] = base
        self.rough = np.full(shape, rough, np.float32)
        self.metal = np.zeros(shape, np.float32)
        self.relief = np.zeros(shape, np.float32)

    # Windows and painting

    def window(self, s, t, half_s, half_t):
        """Centre s in metres and t in degrees on a body, or in metres on a flat sheet."""
        c0, c1 = (round((s + k * half_s) * self.scale) for k in (-1, 1))
        cols = np.arange(max(c0, 0), min(c1, self.width))
        pitch = 2 * np.pi * self.radius(s) / self.height_px if self.radius else 1 / self.scale
        middle = (t / 360 % 1) * self.height_px if self.radius else t * self.scale
        rows = np.arange(round(middle - half_t / pitch), round(middle + half_t / pitch) + 1)
        if self.radius:
            rows = rows[:self.height_px]
        else:
            rows = rows[(rows >= 0) & (rows < self.height_px)]
        y = (rows + .5 - middle) * pitch
        return Patch(rows % self.height_px, cols, (cols + .5) / self.scale - s, y, 1 / self.scale)

    def hoop(self, s0, s1):
        """The full girth between two stations."""
        cols = np.arange(max(round(s0 * self.scale), 0), min(round(s1 * self.scale), self.width))
        rows = np.arange(self.height_px)
        return Patch(rows, cols, (cols + .5) / self.scale, (rows + .5) / self.height_px * self.girth, 1 / self.scale)

    def lay(self, patch, mask, color=None, rough=None, metal=None, lift=None):
        """Blend values over a window. lift adds relief in millimetres."""
        mask = np.broadcast_to(mask, (len(patch.rows), len(patch.cols))).astype(np.float32)
        if color is not None:
            old = self.color[patch.at]
            self.color[patch.at] = old + (np.asarray(color, np.float32) - old) * mask[..., None]
        for sheet, value in ((self.rough, rough), (self.metal, metal)):
            if value is not None:
                old = sheet[patch.at]
                sheet[patch.at] = old + (value - old) * mask
        if lift is not None:
            self.relief[patch.at] += lift * mask

    def noise(self, cell_s, cell_t, shape=None):
        """Smooth noise of about unit spread, periodic up the sheet. Cells in metres."""
        rows, cols = shape or (self.height_px, self.width)
        ns, nt = max(int(cols / self.scale / cell_s), 1) + 4, max(round(rows / self.scale / cell_t), 3)
        grid = self.rng.standard_normal((nt, ns)).astype(np.float32)

        def taps(count, cells, wrap):
            at = np.arange(count, dtype=np.float32) / count * cells
            i = at.astype(int)
            f = at - i
            weights = ((1 - f) ** 3 / 6, (3 * f ** 3 - 6 * f ** 2 + 4) / 6, (-3 * f ** 3 + 3 * f ** 2 + 3 * f + 1) / 6, f ** 3 / 6)
            return [((i + k) % wrap, w.astype(np.float32)) for k, w in enumerate(weights)]
        across = sum(grid[:, i] * w for i, w in taps(cols, ns - 4, ns))
        out = np.zeros((rows, cols), np.float32)
        for i, w in taps(rows, nt, nt):
            out += across[i] * w[:, None]
        return out * 2.1

    # Paint

    def section(self, s0, s1, color, rough):
        p = self.hoop(s0, s1)
        self.lay(p, 1, color, rough)

    def band(self, s0, s1, color, rough=.40):
        """A masked and sprayed band: a paint thickness proud, with a faintly soft edge."""
        p = self.hoop(s0 - .004, s1 + .004)
        wander = self.noise(.05, .03, (len(p.rows), len(p.cols))) * .00012
        self.lay(p, p.fill(np.abs(p.x - (s0 + s1) / 2) - (s1 - s0) / 2 + wander), color, rough, lift=.05)

    def pinline(self, s, width=.0035, color=STENCIL):
        self.band(s - width / 2, s + width / 2, color, .46)

    def text(self, words, s, t, size, basis=PORT, color=STENCIL, cut=True, weight=.155, start=False):
        """One line centred on (s, t), or starting there. cut leaves stencil bridges."""
        # Every letter takes the same room except I, which has no sides.
        starts = np.concatenate([[0], np.cumsum([.52 if letter == "I" else .84 for letter in words])]) * size
        half = (starts[-1] - .24 * size) / 2
        (ax, ay), (bx, by) = basis
        if start:
            shift = half
            s, t = s + ax * shift, t + (np.degrees(ay * shift / self.radius(s)) if self.radius else ay * shift)
        reach_s, reach_t = (half + size * .3, size * .8) if ax else (size * .8, half + size * .3)
        p = self.window(s, t, reach_s, reach_t)
        tx, ty = ax * p.x + ay * p.y, bx * p.x + by * p.y + size / 2
        mask = np.zeros(np.broadcast_shapes(tx.shape, ty.shape), np.float32)
        for i, letter in enumerate(words):
            if letter not in GLYPHS:
                continue
            strokes, gap = GLYPHS[letter]
            u, v = (tx + half - starts[i]) / size - (-.16 if letter == "I" else 0), ty / size
            ink = np.full(mask.shape, 9.0, np.float32)
            for line in strokes:
                for k, ((x0, y0), (x1, y1)) in enumerate(zip(line, line[1:])):
                    run = np.hypot(x1 - x0, y1 - y0)
                    dx, dy = (x1 - x0) / run, (y1 - y0) / run
                    along, off = (u - x0) * dx + (v - y0) * dy, np.abs((u - x0) * -dy + (v - y0) * dx)
                    closed = line[0] == line[-1]
                    first, last = k == 0 and not closed, k == len(line) - 2 and not closed
                    ends = np.maximum(-along - weight / 2 * first, along - run - weight / 2 * last)
                    ink = np.minimum(ink, np.maximum(off - weight / 2, ends))
                    if not first:
                        ink = np.minimum(ink, np.hypot(u - x0, v - y0) - weight / 2)
            if cut and gap:
                x0, y0, x1, y1 = gap
                hole = np.maximum(np.abs(u - (x0 + x1) / 2) - (x1 - x0) / 2, np.abs(v - (y0 + y1) / 2) - (y1 - y0) / 2)
                ink = np.maximum(ink, -hole)
            mask = np.maximum(mask, p.fill(ink * size))
        worn = 1 - .30 * np.clip(self.noise(.004, .004, mask.shape) - 1.1, 0, 1)
        self.lay(p, mask * .94 * worn, color, .5, lift=.02)

    def note(self, lines, s, t, size, basis=PORT, color=STENCIL, cut=False, pitch=1.75):
        """A block of small text, every line starting at the same station."""
        for i, words in enumerate(lines):
            drop = (i - (len(lines) - 1) / 2) * size * pitch
            (ax, _), (bx, by) = basis
            if ax:
                step = np.degrees(-by * drop / self.radius(s)) if self.radius else -by * drop
                self.text(words, s, t + step, size, basis, color, cut, .14, True)
            else:
                self.text(words, s - bx * drop, t, size, basis, color, cut, .14, True)

    def outline(self, s, t, half_s, half_t, width=.0016, corner=.004, color=STENCIL):
        p = self.window(s, t, half_s + .01, half_t + .01)
        self.lay(p, p.fill(np.abs(p.box(0, 0, half_s, half_t, corner)) - width / 2), color, .48)

    # Hardware shown in relief

    def joint(self, s, gap=.0011, depth=.7, wear=1.0):
        """Two sections butted together: an open gap with broken edges, grime in it and a little paint lost."""
        p = self.hoop(s - .03, s + .03)
        d = np.abs(p.x - s)
        shape = (len(p.rows), len(p.cols))
        self.lay(p, .30 * np.exp(-d / .0045) * np.clip(.65 + .6 * self.noise(.02, .06, shape), 0, 1.4), GRIME)
        chips = np.clip((self.noise(.0022, .0045, shape) - 1.75 + 1.6 * np.exp(-d / .0012) * wear - d * 260) * 4, 0, 1)
        self.lay(p, chips * .8 * (wear > 0), PRIMER, .5)
        self.lay(p, p.fill(d - gap * 1.6), lift=-.10)
        self.lay(p, p.fill(d - gap / 2), (.085, .083, .080), .85, 0, -depth)

    def seam(self, s0, s1, t, width=.0008, depth=.35):
        """A gap running along the body."""
        p = self.window((s0 + s1) / 2, t, (s1 - s0) / 2, .012)
        soft = np.exp(-np.abs(p.y) / .003) * .22
        self.lay(p, soft, GRIME)
        self.lay(p, p.fill(np.abs(p.y) - width / 2), (.17, .165, .155), .8, lift=-depth)

    def screw(self, s, t, size=.011, painted=.5, tail=True):
        """A countersunk head in its hole, painted over or bare, with grime trailing aft."""
        p = self.window(s, t, size * 2.6, size * 1.5)
        d = np.hypot(p.x, p.y)
        r, edge = size / 2, self.rng.random()
        if tail:
            trail = np.exp(-(p.y / (r * .75)) ** 2) * np.clip(1 + (p.x + r) / (size * 2.2), 0, 1) * (p.x < 0)
            self.lay(p, trail * .16 * edge + .22 * np.exp(-np.abs(d - r) / .0016), GRIME)
        else:
            self.lay(p, .2 * np.exp(-np.abs(d - r) / .0016), GRIME)
        if self.rng.random() > painted:
            tone = np.array(STEEL) * self.rng.uniform(1.08, 1.18)
            self.lay(p, p.fill(d - r + .0004), tone, .46, .25)
        self.lay(p, p.fill(np.abs(d - r) - .00022) * .75, (.15, .145, .135), .8, 0, -.30)
        turn = self.rng.uniform(0, np.pi)
        u, v = p.x * np.cos(turn) + p.y * np.sin(turn), p.y * np.cos(turn) - p.x * np.sin(turn)
        arm, wide = r * .46, max(r * .10, .0004)
        cross = np.minimum(np.maximum(np.abs(u) - arm, np.abs(v) - wide), np.maximum(np.abs(v) - arm, np.abs(u) - wide))
        self.lay(p, p.fill(cross) * .72, (.14, .135, .125), .7, .2, -.30)

    def rivet(self, s, t, size=.0062, dome=.45):
        p = self.window(s, t, size * 1.6, size * 1.2)
        d = np.hypot(p.x, p.y) / (size / 2)
        self.lay(p, np.clip(1 - np.abs(d - 1.05) * 3.2, 0, 1) * .30, GRIME)
        self.lay(p, np.clip(1 - d * d, 0, 1), lift=dome)

    def ring_of(self, draw, s, count, phase=0.0, skip=(), **how):
        for i in range(count):
            t = (phase + i * 360 / count) % 360
            if not any(abs((t - a + 180) % 360 - 180) < b for a, b in skip):
                draw(s, t, **how)

    def panel(self, s, t, half_s, half_t, corner=.012, pitch=.045, size=.008, painted=.5, shade=0.0):
        """A flush cover: fitted gap, screws just inside it, and its own very slightly different paint."""
        p = self.window(s, t, half_s + .02, half_t + .02)
        d = p.box(0, 0, half_s, half_t, corner)
        self.lay(p, p.fill(d) * abs(shade), (1, 1, 1) if shade > 0 else (0, 0, 0))
        self.lay(p, .26 * np.exp(-np.abs(d) / .0028), GRIME)
        self.lay(p, p.fill(np.abs(d) - .0003) * .82, (.13, .13, .125), .85, 0, -.40)
        inset = size * .5 + .005
        spin = np.degrees(1 / self.radius(s)) if self.radius else 1
        ns, nt = max(round(2 * half_s / pitch), 1), max(round(2 * half_t / pitch), 1)
        spots = {(round(-half_s + inset + i * (2 * half_s - 2 * inset) / ns, 5), k * (half_t - inset)) for i in range(ns + 1) for k in (-1, 1)}
        spots |= {(k * (half_s - inset), round(-half_t + inset + i * (2 * half_t - 2 * inset) / nt, 5)) for i in range(nt + 1) for k in (-1, 1)}
        for x, y in sorted(spots):
            self.screw(s + x, t + y * spin, size, painted, False)

    def placard(self, s, t, half_s, half_t, face=(.66, .655, .64), rough=.34, metal=.6, lines=0, basis=PORT):
        """A bonded foil data plate."""
        p = self.window(s, t, half_s + .006, half_t + .006)
        d = p.box(0, 0, half_s, half_t, .002)
        self.lay(p, .25 * np.exp(-np.abs(d) / .0015), GRIME)
        self.lay(p, p.fill(d), face, rough, metal, .12)
        self.lay(p, p.fill(np.abs(d + .0022) - .0003), STENCIL, .5)
        for i in range(lines):
            y = (i + 1) / (lines + 1) * 2 * half_t - half_t
            run = half_s * self.rng.uniform(.35, .78)
            dash = np.maximum(np.abs(p.y - y) - .0009, np.abs(p.x + basis[0][0] * (half_s * .82 - run)) - run)
            broken = self.noise(.0028, .01, dash.shape) > -.45
            self.lay(p, p.fill(dash) * broken * .85, STENCIL, .5)

    def winding(self, s0, s1, pitch=.0046, amount=.030, angle=0.0):
        """Fibre tows showing through the paint of a filament-wound motor case."""
        p = self.hoop(s0, s1)
        shape = (len(p.rows), len(p.cols))
        turns = round(np.tan(np.radians(angle)) * self.girth / pitch)
        at = p.x / pitch + p.y / self.girth * turns + .10 * self.noise(.05, .25, shape)
        tow = at.astype(int)
        lot = self.rng.normal(1, .55, tow.max() + 2).astype(np.float32)[tow]
        f = at - tow
        self.relief[p.at] += amount * lot * (np.sin(np.pi * f) ** .6)
        self.rough[p.at] += .035 * (lot - 1)
        self.color[p.at] *= (1 + .007 * (lot - 1))[..., None]

    def fade(self, s0, s1, t=None, color=GRIME, amount=.2):
        """Grime or scorch that builds towards s1."""
        a, b = min(s0, s1), max(s0, s1)
        p = self.hoop(a, b)
        ramp = np.clip((p.x - s0) / (s1 - s0), 0, 1) ** 2
        self.lay(p, amount * ramp * np.clip(.7 + .4 * self.noise(.10, .012, (len(p.rows), len(p.cols))), 0, 1.5), color)

    def finish(self, wear=1.0):
        """The tone, gloss and surface that months of handling leave on satin paint. Call it last."""
        self.color *= (1 + .013 * self.noise(.35, .30) + .010 * self.noise(.05, .045))[..., None]
        smudge = np.clip(self.noise(.12, .07) - .9, 0, 2)
        self.color += (np.array(GRIME, np.float32) - self.color) * (.055 * wear * smudge)[..., None]
        self.rough += .030 * self.noise(.16, .12) + .022 * self.noise(.012, .012) + .05 * smudge * wear
        self.relief += .0060 * self.noise(.0035, .0035) + .05 * self.noise(.16, .14)
        for _ in range(int(14 * wear * self.length * self.girth)):
            s, t = self.rng.uniform(0, self.length), self.rng.uniform(0, 360 if self.radius else self.girth)
            run, lean = self.rng.uniform(.006, .035), self.rng.normal(0, .5)
            p = self.window(s, t, run / 2, .012)
            line = np.maximum(np.abs(p.y - p.x * lean) - self.rng.uniform(.0001, .00025), np.abs(p.x) - run / 2)
            self.lay(p, p.fill(line) * self.rng.uniform(.10, .35), np.array(BARE) if self.rng.random() < .5 else GRIME, .5)
        np.clip(self.color, 0, 1, out=self.color)
        np.clip(self.rough, .08, .95, out=self.rough)

    def normals(self):
        """Tangent-space normals from the relief, across along the sheet and up around it."""
        along = np.gradient(self.relief, axis=1) * self.scale / 1000
        up = np.roll(self.relief, -1, 0) - np.roll(self.relief, 1, 0)
        if self.radius:
            stations = (np.arange(self.width) + .5) / self.scale
            pitch = 2 * np.pi * np.maximum(self.radius(stations), .02) / self.height_px
        else:
            pitch = 1 / self.scale
        around = up / (2 * pitch) / 1000
        n = np.stack([-np.clip(along, -1.5, 1.5), -np.clip(around, -1.5, 1.5), np.ones_like(along)], -1)
        return n / np.linalg.norm(n, axis=-1, keepdims=True)

    def sheets(self):
        """The three maps: colour, metal and roughness, and normal."""
        return {"color": self.color, "surface": np.stack([self.metal, self.rough, np.zeros_like(self.rough)], -1),
                "normal": self.normals() * .5 + .5}


class Folded:
    """A long body skin cut across at one station and stacked in a square map, so its pixels go further.

    The cut belongs on a joint, where the mesh needs a ring of vertices. uv(station, turn, ahead) finds a point,
    with turn from 0 to 1 round the body and ahead true for the piece in front of the cut.
    """
    SIDE, MARGIN = 4096, 6

    def __init__(self, skin, cut):
        self.skin, self.column = skin, round(cut * skin.scale)
        room = max(self.column, skin.width - self.column) + 2 * self.MARGIN, 2 * (skin.height_px + 2 * self.MARGIN)
        if max(room) > self.SIDE:
            raise ValueError(f"the folded skin needs {room[0]} by {room[1]} pixels")

    def uv(self, station, turn, ahead):
        across = station * self.skin.scale - (self.column if ahead else 0) + self.MARGIN
        up = turn * self.skin.height_px + self.MARGIN + (self.SIDE // 2 if ahead else 0)
        return across / self.SIDE, up / self.SIDE

    def sheets(self):
        m, half, out = self.MARGIN, self.SIDE // 2, {}
        rows = np.arange(-m, half - m) % self.skin.height_px
        for name, sheet in self.skin.sheets().items():
            whole = np.empty((self.SIDE, self.SIDE, 3), np.float32)
            for floor, first in ((0, 0), (half, self.column)):
                cols = np.clip(np.arange(first - m, first - m + self.SIDE), 0, self.skin.width - 1)
                whole[floor:floor + half] = sheet[rows][:, cols]
            out[name] = whole
        return out


def _image(name, rgb, data):
    import bpy
    h, w = rgb.shape[:2]
    image = bpy.data.images.new(name, w, h, alpha=False, float_buffer=False, is_data=data)
    dither = np.random.default_rng(0).random((h, w, 1), np.float32) / 255 - .5 / 255
    flat = np.ones((h, w, 4), np.float32)
    flat[..., :3] = np.clip(rgb + dither, 0, 1)
    image.pixels.foreach_set(flat.ravel())
    image.update()
    image.pack()
    return image


def skin_material(name, skin):
    """One Principled shader fed by the maps of a Skin or a Folded skin."""
    import bpy
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes["Principled BSDF"]
    tex = {}
    for key, rgb in skin.sheets().items():
        tex[key] = nodes.new("ShaderNodeTexImage")
        tex[key].image = _image(f"{name}_{key}", rgb, key != "color")
    split, bump = nodes.new("ShaderNodeSeparateColor"), nodes.new("ShaderNodeNormalMap")
    links.new(tex["color"].outputs[0], shader.inputs["Base Color"])
    links.new(tex["surface"].outputs[0], split.inputs[0])
    links.new(split.outputs[0], shader.inputs["Metallic"])
    links.new(split.outputs[1], shader.inputs["Roughness"])
    links.new(tex["normal"].outputs[0], bump.inputs["Color"])
    links.new(bump.outputs[0], shader.inputs["Normal"])
    return mat


def plain_material(name, color, rough, metal=0.0, mottle=.12, grain=40.0):
    """A small unpainted part in one tone. mottle and grain are accepted and ignored: only constants reach the game."""
    import bpy
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes["Principled BSDF"]
    linear = [((c + .055) / 1.055) ** 2.4 if c > .04045 else c / 12.92 for c in color]
    shader.inputs["Base Color"].default_value = (*linear, 1)
    shader.inputs["Metallic"].default_value, shader.inputs["Roughness"].default_value = metal, rough
    return mat
