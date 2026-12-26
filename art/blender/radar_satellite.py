"""Eyeball MkIII - Heimdall: a radar reconnaissance satellite.

A foil-wrapped box over a ten metre flat phased-array antenna that faces the ground, with a five-panel solar wing on
each side. Metres, X across the wings, Y along the flight path, Z up (the antenna looks down).

Run: blender -b --factory-startup -P radar_satellite.py -- --out <folder> --cache <folder> [--views hero aft top ...]
"""
import argparse
from contextlib import contextmanager
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import spacecraft_materials as skin

ANTENNA_LENGTH, ANTENNA_WIDTH, ANTENNA_DEPTH = 10.0, 1.52, .17
ANTENNA_Z = -1.93                       # radiating face
SEGMENTS = 5
SEGMENT = ANTENNA_LENGTH / SEGMENTS
FACE_WIDTH = 1.34
BUS = np.array((1.55, 3.5, 2.05))       # box size
BUS_Z = -.18                            # box centre
RADIATOR = (.86, .88)
PANEL = (1.98, 2.35)                    # solar panel along and across the wing
PANEL_GAP, PANELS, WING_ROOT = .02, 5, 2.25
WING_TILT = math.radians(-26)           # cell side up, towards the sun over the map


def turn(axis, degrees):
    return np.array(Matrix.Rotation(math.radians(degrees), 4, axis))


def shift(x, y, z):
    return np.array(Matrix.Translation((x, y, z)))


def aim(start, end):
    """Frame at start whose Z axis points at end."""
    way = Vector(end) - Vector(start)
    return np.array(Matrix.Translation(start) @ way.to_track_quat("Z", "Y").to_matrix().to_4x4()), way.length


class Hull:
    """Collects the faces of the model, by material, in the current frame."""

    def __init__(self, sheets, seed=7):
        self.sheets, self.rng = sheets, np.random.default_rng(seed)
        self.vertices, self.faces, self.uvs, self.materials = [], [], [], []
        self.frame = np.eye(4)
        self.waves = self.rng.normal(0, 1, (10, 3)) * np.linspace(5, 34, 10)[:, None]
        self.phases = self.rng.uniform(0, 2 * np.pi, 10)

    @contextmanager
    def at(self, matrix):
        kept, self.frame = self.frame, self.frame @ matrix
        yield
        self.frame = kept

    def add(self, points, faces, material, uvs):
        base = len(self.vertices)
        points = np.asarray(points, float)
        self.vertices += (points @ self.frame[:3, :3].T + self.frame[:3, 3]).tolist()
        for face, uv in zip(faces, uvs):
            self.faces.append([base + i for i in face])
            self.uvs.append(uv)
            self.materials.append(material)

    def quad(self, corners, material, uv=((0, 0), (1, 0), (1, 1), (0, 1))):
        self.add(corners, [(0, 1, 2, 3)], material, [uv])

    def box(self, centre, size, material, top=None, bottom=None, tile=1.2):
        """Sharp-edged box; UVs in metres over the tile size, from a random corner."""
        c, h = np.array(centre, float), np.array(size, float) / 2
        for axis in range(3):
            for sign in (-1, 1):
                u, v = [(1, 2), (2, 0), (0, 1)][axis]
                if sign < 0:
                    u, v = v, u
                corners = []
                for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    p = c.copy()
                    p[axis] += sign * h[axis]
                    p[u] += a * h[u]
                    p[v] += b * h[v]
                    corners.append(p)
                named = top if axis == 2 and sign > 0 and top else bottom if axis == 2 and sign < 0 and bottom else None
                start = self.rng.random(2) * .4
                span = 2 * h[u] / tile, 2 * h[v] / tile
                uv = [(start[0] + a * span[0], start[1] + b * span[1]) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
                if named:
                    uv = ((0, 0), (1, 0), (1, 1), (0, 1))
                self.quad(corners, named or material, uv)

    def ripple(self, points, amount):
        """Shove points about by a smooth field, so two faces that meet still meet."""
        world = np.asarray(points) @ self.frame[:3, :3].T + self.frame[:3, 3]
        push = sum(np.sin(world @ np.roll(wave, k) + self.phases[k])[:, None] * np.eye(3)[k % 3] for k, wave in enumerate(self.waves))
        return np.asarray(points) + push * amount / 2 @ self.frame[:3, :3]

    def wrapped_box(self, centre, size, material, cuts=5, ripple=.010, tile=1.2):
        """A box under loose foil: each side is a small grid whose points wander, so no edge is dead straight."""
        c, h = np.array(centre, float), np.array(size, float) / 2
        for axis in range(3):
            for sign in (-1, 1):
                u, v = [(1, 2), (2, 0), (0, 1)][axis]
                if sign < 0:
                    u, v = v, u
                nu = max(1, min(cuts, int(round(2 * h[u] / .12))))
                nv = max(1, min(cuts, int(round(2 * h[v] / .12))))
                a, b = np.meshgrid(np.linspace(-1, 1, nu + 1), np.linspace(-1, 1, nv + 1))
                points = np.tile(c, (a.size, 1))
                points[:, axis] += sign * h[axis]
                points[:, u] += a.ravel() * h[u]
                points[:, v] += b.ravel() * h[v]
                start = self.rng.random(2) * .5
                uv = np.stack([a.ravel() * h[u] / tile + start[0] + .5, b.ravel() * h[v] / tile + start[1] + .5], -1)
                self.grid(self.ripple(points, ripple), nu, nv, material, uv)

    def grid(self, points, nu, nv, material, uv):
        faces, uvs = [], []
        for j in range(nv):
            for i in range(nu):
                ring = [j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i]
                faces.append(ring)
                uvs.append([tuple(uv[k]) for k in ring])
        self.add(points, faces, material, uvs)

    def blanket(self, corner, across, up, material, sheet, cells=(10, 7), gain=1.0, lift=.012, flip=(0, 0)):
        """A foil blanket laid on a flat side: the broad folds are mesh, taken from the same sheet as its normal map.

        flip mirrors the sheet across or up, so neighbours that share a sheet do not show the same creases."""
        corner, across, up = (np.array(v, float) for v in (corner, across, up))
        out = np.cross(across, up)
        out /= np.linalg.norm(out)
        nu, nv = cells
        a, b = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1))
        relief = self.sheets[sheet]
        rows, cols = relief.shape
        u, v = np.abs(flip[0] - a), np.abs(flip[1] - b)
        reach = cols // nu // 2, rows // nv // 2
        around = lambda at, count, half: slice(max(0, int(at * (count - 1)) - half), int(at * (count - 1)) + half + 1)
        height = np.array([[relief[around(v[j, i], rows, reach[1]), around(u[j, i], cols, reach[0])].mean() for i in range(nu + 1)]
                           for j in range(nv + 1)]) * gain + lift
        points = corner + a[..., None] * across + b[..., None] * up + height[..., None] * out
        uv = np.stack([u.ravel(), v.ravel()], -1)
        self.grid(points.reshape(-1, 3), nu, nv, material, uv)
        # hem down to the surface
        edge = [(0, i) for i in range(nu + 1)] + [(j, nu) for j in range(1, nv + 1)] + \
               [(nv, i) for i in range(nu - 1, -1, -1)] + [(j, 0) for j in range(nv - 1, 0, -1)]
        for (j0, i0), (j1, i1) in zip(edge, edge[1:] + edge[:1]):
            high = points[j0, i0], points[j1, i1]
            low = [corner + a[j, i] * across + b[j, i] * up for j, i in ((j0, i0), (j1, i1))]
            self.quad((low[0], low[1], high[1], high[0]), material, [(u[j, i], v[j, i]) for j, i in ((j0, i0), (j1, i1), (j1, i1), (j0, i0))])

    def tube(self, start, end, radius, material, sides=8, end_radius=None, caps=True):
        frame, length = aim(start, end)
        far = radius if end_radius is None else end_radius
        angles = np.linspace(0, 2 * np.pi, sides, endpoint=False)
        circle = np.stack([np.cos(angles), np.sin(angles)], -1)
        points = np.vstack([np.c_[circle * radius, np.zeros(sides)], np.c_[circle * far, np.full(sides, length)]])
        faces = [(i, (i + 1) % sides, sides + (i + 1) % sides, sides + i) for i in range(sides)]
        uvs = [[(i / sides, 0), ((i + 1) / sides, 0), ((i + 1) / sides, length), (i / sides, length)] for i in range(sides)]
        if caps:
            faces += [tuple(range(sides))[::-1], tuple(range(sides, 2 * sides))]
            uvs += [[tuple(circle[i] * .2 + .5) for i in range(sides)][::-1], [tuple(circle[i] * .2 + .5) for i in range(sides)]]
        with self.at(frame):
            self.add(points, faces, material, uvs)

    def lathe(self, profile, material, sides=24):
        """Turn (radius, z) points about Z. Materials may be one name or one per band."""
        angles = np.linspace(0, 2 * np.pi, sides, endpoint=False)
        points = [(r * math.cos(t), r * math.sin(t), z) for r, z in profile for t in angles]
        for band in range(len(profile) - 1):
            faces = [(band * sides + i, band * sides + (i + 1) % sides, (band + 1) * sides + (i + 1) % sides, (band + 1) * sides + i)
                     for i in range(sides)]
            uvs = [[(i / sides, band * .2), ((i + 1) / sides, band * .2), ((i + 1) / sides, band * .2 + .2), (i / sides, band * .2 + .2)]
                   for i in range(sides)]
            used = {k for face in faces for k in face}
            order = {k: n for n, k in enumerate(sorted(used))}
            self.add([points[k] for k in sorted(used)], [[order[k] for k in face] for face in faces],
                     material if isinstance(material, str) else material[band], uvs)

    def cable(self, points, radius, material, steps=2, sides=4):
        """A smooth run of cable through the points."""
        path = [Vector(p) for p in points]
        path = [path[0] * 2 - path[1]] + path + [path[-1] * 2 - path[-2]]
        line = []
        for a, b, c, d in zip(path, path[1:], path[2:], path[3:]):
            for i in range(steps):
                t = i / steps
                line.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
        line.append(path[-2])
        rings, normal = [], None
        for i, p in enumerate(line):
            way = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
            normal = way.orthogonal() if normal is None else normal - way * normal.dot(way)
            normal.normalize()
            side = way.cross(normal)
            rings += [p + (normal * math.cos(t) + side * math.sin(t)) * radius for t in np.linspace(0, 2 * np.pi, sides, endpoint=False)]
        faces = [(i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k)
                 for i in range(len(line) - 1) for k in range(sides)]
        self.add([tuple(p) for p in rings], faces, material, [((0, 0), (1, 0), (1, 1), (0, 1))] * len(faces))

    def strut(self, start, end, radius=.016):
        """Carbon tube with metal end fittings."""
        a, b = np.array(start, float), np.array(end, float)
        way = (b - a) / np.linalg.norm(b - a)
        self.tube(a + way * .11, b - way * .11, radius, "carbon", 6, caps=False)
        for p, d in ((a, way), (b, -way)):
            self.tube(p, p + d * .13, radius * .7, "titanium", 6, radius * 1.3)

    def object(self, name, materials, collection):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.vertices, [], self.faces)
        names = list(dict.fromkeys(self.materials))
        for key in names:
            mesh.materials.append(materials[key])
        mesh.polygons.foreach_set("material_index", [names.index(m) for m in self.materials])
        layer = mesh.uv_layers.new(name="uv")
        layer.data.foreach_set("uv", np.array([p for uv in self.uvs for p in uv], np.float32).ravel())
        mesh.shade_smooth()
        mesh.set_sharp_from_angle(angle=math.radians(38))
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        collection.objects.link(obj)
        return obj


# ---------------------------------------------------------------- antenna

def antenna(hull):
    back = ANTENNA_Z + ANTENNA_DEPTH + .015
    half = ANTENNA_WIDTH / 2
    for i in range(SEGMENTS):
        y0 = -ANTENNA_LENGTH / 2 + i * SEGMENT + .008
        y1 = y0 + SEGMENT - .016
        middle, low = (y0 + y1) / 2, ANTENNA_Z + .015
        tape, ends = "tape_a", ((0, 0), (1, 0), (1, 1), (0, 1)) if i % 2 else ((1, 1), (0, 1), (0, 0), (1, 0))
        # foil frame: long sides, ends, and the border seen around the face
        hull.quad(((half, y0, low), (half, y1, low), (half, y1, back), (half, y0, back)), tape, ends)
        hull.quad(((-half, y1, low), (-half, y0, low), (-half, y0, back), (-half, y1, back)), tape, ends)
        for y, sign in ((y0, 1), (y1, -1)):
            corners = [(-half * sign, y, low), (half * sign, y, low), (half * sign, y, back), (-half * sign, y, back)]
            hull.quad(corners, "crumple_amber", ((.1, .1), (1.3, .1), (1.3, .24), (.1, .24)))
        hull.quad(((-half, y1, low), (half, y1, low), (half, y0, low), (-half, y0, low)), "crumple_amber",
                  ((0, 0), (1.27, 0), (1.27, 1.65), (0, 1.65)))
        # white radiating face, standing just proud of the foil
        w, z = FACE_WIDTH / 2, ANTENNA_Z
        hull.quad(((w, y0 + .004, z), (-w, y0 + .004, z), (-w, y1 - .004, z), (w, y1 - .004, z)), "antenna_face")
        for a, b in (((w, y0 + .004), (w, y1 - .004)), ((-w, y1 - .004), (-w, y0 + .004)), ((-w, y0 + .004), (w, y0 + .004)), ((w, y1 - .004), (-w, y1 - .004))):
            hull.quad(((*a, z), (*b, z), (*b, low + .001), (*a, low + .001)), "white_paint")
        # back blanket
        hull.blanket((-half, y0, back), (ANTENNA_WIDTH, 0, 0), (0, y1 - y0, 0), ("blanket_a", "blanket_b", "blanket_c")[i % 3],
                     ("blanket_a", "blanket_b", "blanket_c")[i % 3], (6, 6), .25, .004, (i % 2, i // 2 % 2))
        for side in (-1, 1):
            # latch plates let into the border at the hinge lines, and foil-wrapped hold-down posts
            for y, inner in ((y0 + .17, y0), (y1 - .17, y1)):
                x = side * (half - .043)
                hull.box((x, y, low - .004), (.062, .29, .014), "titanium")
                for dy, du, dv, look in ((-.085, .015, .024, "black_paint"), (.085, .015, .024, "black_paint"), (0, .010, .010, "black_paint")):
                    hull.quad([(x + a * du, y + dy + b * dv, low - .0125) for a, b in ((-1, 1), (1, 1), (1, -1), (-1, -1))], look)
            for y in (y0 + .52, y1 - .52):
                hull.wrapped_box((side * (half + .07), y, back - .05), (.16, .055, .045), "crumple_amber", 3, .009, .5)
            # hinges between segments
            if i:
                hull.box((side * (half + .012), y0 - .008, back - .05), (.03, .13, .05), "titanium")
                hull.tube((side * (half + .012), y0 - .008, back - .085), (side * (half + .012), y0 - .008, back + .0), .016, "machined", 8)
        # electronics spine on the back, with its harness
        hull.wrapped_box((.0, middle, back + .075), (.34, 1.5 if i != 2 else .4, .12), "crumple_copper", 6, .008)
        run0, run1 = max(y0 - .05, -ANTENNA_LENGTH / 2 + .12), min(y1 + .05, ANTENNA_LENGTH / 2 - .12)
        hull.cable([(.28, run0, back + .03), (.30, y0 + .3, back + .035), (.28, middle, back + .04), (.31, y1 - .3, back + .035), (.28, run1, back + .03)], .017, "cable_white")
        hull.cable([(.34, run0, back + .03), (.35, middle - .2, back + .045), (.33, run1, back + .03)], .012, "cable_black")
    for sign in (-1, 1):  # flex loops over the hinge lines at the side of the box
        for k in range(3):
            y = sign * SEGMENT / 2
            x = -.45 - .05 * k
            hull.cable([(x, y - .16, back + .02), (x, y - .06, back + .09), (x, y + .06, back + .09), (x, y + .16, back + .02)], .011,
                       ("cable_white", "cable_black", "cable_white")[k])


def antenna_struts(hull):
    back = ANTENNA_Z + ANTENNA_DEPTH + .015
    floor = BUS_Z - BUS[2] / 2
    x, reach = BUS[0] / 2 - .1, BUS[1] / 2
    for sx in (-1, 1):
        for y in (-.62, .62):
            hull.strut((sx * .62, y, back), (sx * x, y - .28, floor), .017)
            hull.strut((sx * .62, y, back), (sx * x, y + .28, floor), .017)
        for sy in (-1, 1):
            side_truss(hull, sx * .64, sy, back, floor)


def side_truss(hull, x, sy, back, floor):
    """Thin open truss that holds an antenna wing straight: deep at the box, shallow at the outer end."""
    radius, stations = .012, np.linspace(BUS[1] / 2 + .02, ANTENNA_LENGTH / 2 - .35, 6)
    depth = lambda y: np.interp(y, (stations[0], stations[-1]), (floor + .34 - back, .14))
    top = [np.array((x, sy * y, back + depth(y))) for y in stations]
    foot = [np.array((x, sy * (a + b) / 2, back)) for a, b in zip(stations, stations[1:])]
    for a, b in zip(top, top[1:]):
        hull.tube(a, b, radius, "strut", 6, caps=False)
    for a, b, c in zip(top, foot, top[1:]):
        hull.tube(a, b, radius * .75, "strut", 5, caps=False)
        hull.tube(b, c, radius * .75, "strut", 5, caps=False)
        hull.box(b + (0, 0, .015), (.05, .09, .03), "titanium")
    for a in top[1:-1]:
        hull.box(a, (.036, .06, .042), "titanium")
    hull.tube(top[-1], (x, sy * (stations[-1] + .16), back), radius, "strut", 6, caps=False)
    hull.box(top[0], (.10, .06, .12), "machined")


# ---------------------------------------------------------------- body

def radiator(hull, corner, across, up, look="radiator"):
    """White reflector plate framed by foil tape whose cut edge steps in and out."""
    corner, across, up = (np.array(v, float) for v in (corner, across, up))
    out = np.cross(across, up)
    out /= np.linalg.norm(out)
    a, b, c, d = corner, corner + across, corner + across + up, corner + up
    face = [p + out * .012 for p in (a, b, c, d)]
    hull.quad(face, look)
    for p, q in ((0, 1), (1, 2), (2, 3), (3, 0)):
        low = (a, b, c, d)
        hull.quad((low[p], low[q], face[q], face[p]), "white_paint")
    for origin, along, inward in ((a, up, across), (b, up, -across), (a, across, up), (d, across, -up)):
        length = np.linalg.norm(along)
        along, inward = along / length, inward / np.linalg.norm(inward)
        count = max(3, int(length / .13))
        for k in range(count):
            depth = .055 if k % 2 else .024
            if k in (0, count - 1):
                depth = .055
            p, q = origin + along * length * k / count, origin + along * length * (k + 1) / count
            hem = -.05
            corners = [v + out * .0145 for v in (p + inward * hem, q + inward * hem, q + inward * depth, p + inward * depth)]
            if np.dot(np.cross(corners[1] - corners[0], corners[3] - corners[0]), out) < 0:
                corners.reverse()
            u = hull.rng.random(2) * .8
            hull.quad(corners, "crumple_amber", [(u[0] + s, u[1] + t) for s, t in ((0, 0), (length / count, 0), (length / count, .1), (0, .1))])


def star_tracker(hull, matrix, length=.34):
    with hull.at(matrix):
        hull.lathe([(.085, 0), (.085, length * .55), (.105, length * .60), (.105, length), (.090, length), (.086, length * .6), (0, length * .5)],
                   ["crumple_copper", "machined", "machined", "machined", "black_paint", "black_paint"], 12)


def thruster(hull, matrix, scale=1.0):
    """Twin small nozzles on one plate."""
    with hull.at(matrix):
        for x in (-.075 * scale, .075 * scale):
            with hull.at(shift(x, 0, 0)):
                hull.lathe([(.032 * scale, 0), (.020 * scale, .045), (.034 * scale, .075), (.052 * scale, .125), (.050 * scale, .125),
                            (.018 * scale, .05)], "nozzle", 8)


def downlink(hull, base, direction, reach):
    """Shaped-beam downlink antenna: a white disc on a black body at the end of a wrapped arm."""
    frame, _ = aim(base, np.array(base) + direction)
    tip = np.array(base) + np.array(direction, float) / np.linalg.norm(direction) * reach
    with hull.at(frame):
        hull.wrapped_box((0, 0, reach / 2 - .05), (.13, .11, reach - .1), "crumple_amber", 4, .008)
    with hull.at(shift(*tip) @ turn("X", 180)):
        hull.lathe([(.0, -.02), (.07, -.02), (.07, .05), (.095, .07), (.10, .13), (.175, .145), (.175, .160), (.17, .163), (0, .163)],
                   ["black_paint", "black_paint", "black_paint", "black_paint", "machined", "machined", "white_paint", "radome"], 20)


def body(hull):
    x, y, z = BUS / 2
    top, floor = BUS_Z + z, BUS_Z - z
    hull.wrapped_box((0, 0, BUS_Z), BUS, "crumple_amber", 7, .012, 1.2)
    for side in (-1, 1):
        spin = np.eye(4) if side > 0 else turn("Z", 180)
        with hull.at(spin):
            # two radiators at one end, blankets on the rest, all in the plane of the side
            radiator(hull, (x + .012, .78, BUS_Z + .06), (0, .86, 0), (0, 0, .84), "radiator_marked")
            radiator(hull, (x + .012, .78, floor + .08), (0, .86, 0), (0, 0, .90))
            hull.blanket((x + .008, -1.66, BUS_Z - .02), (0, 1.13, 0), (0, 0, .98), "blanket_c", "blanket_c", (10, 8), .35)
            hull.blanket((x + .008, -1.66, floor + .05), (0, 1.13, 0), (0, 0, .92), "blanket_b", "blanket_b", (10, 8), .35)
            hull.blanket((x + .008, -.50, BUS_Z + .28), (0, 1.14, 0), (0, 0, .69), "blanket_a", "blanket_a", (8, 6), .3)
            hull.blanket((x + .008, -.50, floor + .05), (0, 1.14, 0), (0, 0, .62), "blanket_c", "blanket_c", (8, 6), .3, flip=(1, 1))
            # boxes and harness by the wing root
            hull.wrapped_box((x + .07, .52, floor + .86), (.14, .26, .22), "crumple_copper", 4, .008)
            hull.box((x + .05, -.38, floor + .92), (.10, .20, .30), "black_paint")
            for k in range(4):
                sway = hull.rng.normal(0, .02, 4)
                hull.tube((x + .10, -.44 + (k % 2) * .11, floor + .84 + (k // 2) * .15), (x + .13, -.44 + (k % 2) * .11, floor + .84 + (k // 2) * .15), .022, "machined", 8)
                hull.cable([(x + .13, -.44 + (k % 2) * .11, floor + .84 + (k // 2) * .15), (x + .16 + sway[0], -.40 + k * .02, floor + .74), (x + .07, -.31 + k * .022 + sway[1], floor + .58), (x + .045, -.28 + k * .02 + sway[2], floor + .34), (x + .045, -.27 + k * .022, floor + .16), (x + .02, -.24 + k * .03, floor - .01)],
                           .0065, "cable_black" if k % 2 else "cable_white")
    # aft end: launch adapter ring, thrusters, small boxes
    with hull.at(shift(0, -y, BUS_Z + .08) @ turn("X", 90)):
        hull.lathe([(.60, .0), (.60, .05), (.565, .055), (.565, .125), (.60, .13), (.60, .152), (.535, .152), (.535, .03), (0, .03)],
                   ["machined"] * 7 + ["crumple_amber"], 40)
        for k in range(16):
            t = k * 2 * math.pi / 16 + .05
            hull.tube((.584 * math.cos(t), .584 * math.sin(t), .152), (.584 * math.cos(t), .584 * math.sin(t), .158), .009, "titanium", 5)
        hull.lathe([(.16, .02), (.15, .16), (.10, .17), (.10, .10), (0, .10)], ["crumple_copper", "machined", "black_paint", "black_paint"], 20)
        hull.wrapped_box((.30, -.18, .10), (.20, .16, .14), "crumple_copper", 3, .006)
        hull.wrapped_box((-.28, .20, .08), (.16, .22, .12), "crumple_amber", 3, .006)
    for sx in (-1, 1):
        for sz in (-1, 1):
            hull.wrapped_box((sx * .60, -y - .06, BUS_Z + .02 + sz * .86), (.27, .15, .20), "crumple_copper", 4, .012)
            thruster(hull, shift(sx * .60, -y - .12, BUS_Z + .02 + sz * .86) @ turn("X", 90 + sz * -12), 1.0)
    hull.cable([(-.70, -y - .01, BUS_Z - .6), (-.72, -y - .05, BUS_Z - .2), (-.69, -y - .05, BUS_Z + .3), (-.71, -y - .02, BUS_Z + .7)], .016, "cable_black")
    # forward end
    radiator(hull, (-.62, y + .012, BUS_Z + .95), (1.24, 0, 0), (0, 0, -.80))
    hull.blanket((.70, y + .008, floor + .06), (-1.4, 0, 0), (0, 0, .95), "blanket_a", "blanket_a", (9, 7), .35, flip=(0, 1))
    hull.wrapped_box((.30, y + .10, floor + .30), (.42, .20, .30), "crumple_amber", 4, .012)
    # floor: blanket and downlink antennas on short arms at opposite corners
    hull.blanket((-.70, 1.6, floor - .006), (1.4, 0, 0), (0, -1.5, 0), "blanket_b", "blanket_b", (6, 6), .25, flip=(1, 0))
    hull.blanket((-.70, -.1, floor - .006), (1.4, 0, 0), (0, -1.5, 0), "blanket_a", "blanket_a", (6, 6), .25, flip=(1, 1))
    downlink(hull, (x - .06, -y + .10, floor + .22), (.55, -.42, -.18), .62)
    downlink(hull, (-x + .06, y - .10, floor + .22), (-.55, .42, -.18), .62)
    # roof: blankets, star trackers on a wrapped bracket, navigation and command antennas
    for k in range(3):
        hull.blanket((-.72, -1.66 + k * 1.12, top + .008), (1.44, 0, 0), (0, 1.09, 0), ("blanket_b", "blanket_c", "blanket_a")[k],
                     ("blanket_b", "blanket_c", "blanket_a")[k], (9, 7), .35, flip=(k % 2, 1))
    hull.wrapped_box((.0, 1.05, top + .17), (.52, .46, .32), "crumple_copper", 6, .026)
    for a, b in ((-38, 20), (38, 20), (0, -48)):
        star_tracker(hull, shift(0, 1.05, top + .24) @ turn("Y", a) @ turn("X", b) @ shift(0, 0, .12), .36)
    for px, py in ((-.45, -1.25), (.45, -1.25), (.45, .2)):
        hull.tube((px, py, top), (px, py, top + .16), .022, "white_paint", 8)
        with hull.at(shift(px, py, top + .16)):
            hull.lathe([(0, 0), (.075, 0), (.085, .012), (.085, .03), (0, .058)], "white_paint", 14)
    hull.tube((-.35, -.55, top), (-.35, -.55, top + .72), .020, "carbon", 8)
    hull.tube((-.35, -.55, top + .72), (-.35, -.55, top + 1.02), .030, "black_paint", 10, .016)


# ---------------------------------------------------------------- wings

def wing(hull):
    """One solar wing along +X, cells on the +Z side before it is tilted."""
    width, chord = PANEL
    thick = .024
    for k in range(PANELS):
        x0 = WING_ROOT + k * (width + PANEL_GAP)
        x1, h, t = x0 + width, chord / 2, thick / 2
        cells = "solar_white" if k == PANELS - 1 else "solar_a"
        hull.quad(((x0, -h, t), (x1, -h, t), (x1, h, t), (x0, h, t)), cells)
        hull.quad(((x1, -h, -t), (x0, -h, -t), (x0, h, -t), (x1, h, -t)), "solar_back")
        for a, b in (((x0, -h), (x1, -h)), ((x1, -h), (x1, h)), ((x1, h), (x0, h)), ((x0, h), (x0, -h))):
            hull.quad(((*a, -t), (*b, -t), (*b, t), (*a, t)), "panel_edge")
        joint = x0 - PANEL_GAP / 2
        for y in (-.78, .78):
            hull.box((joint - .045, y, t + .008), (.06, .055, .022), "machined")
            hull.box((joint + .045, y, t + .008), (.06, .055, .022), "machined")
            hull.box((joint, y, -t - .018), (.13, .06, .035), "machined")
        if k:
            for y in (-1.02, -.55, -.40, .30, .55, 1.04):
                arc = [(joint - .055, 0), (joint - .022, .022), (joint + .022, .022), (joint + .055, 0)]
                for (xa, za), (xb, zb) in zip(arc, arc[1:]):
                    hull.quad(((xa, y - .035, t + .002 + za), (xb, y - .035, t + .002 + zb), (xb, y + .035, t + .002 + zb), (xa, y + .035, t + .002 + za)), "kapton")
        if k == PANELS - 1:
            px, py = (width - .044) / 19, (chord - .10 - .044) / 41
            for c in (3, 15):
                for r in (6, 34):
                    with hull.at(shift(x0 + .022 + (c + .5) * px, -h + .122 + (r + .5) * py, t)):
                        hull.lathe([(.036, 0), (.031, .022), (0, .034)], "white_paint", 12)
    # yoke: a thin A-frame from the drive to the first panel
    hub, edge = BUS[0] / 2 + .30, WING_ROOT - .02
    for y in (-.78, .78):
        hull.strut((hub, y * .09, 0), (edge - .02, y, 0), .022)
    hull.tube((edge - .03, -.80, 0), (edge - .03, .80, 0), .018, "carbon", 8)
    hull.tube((hub + .62, -.455, 0), (hub + .62, .455, 0), .014, "carbon", 8)
    hull.cable([(hub, .02, .03), (hub + .3, .22, .035), (hub + .62, .40, .035), (hub + .9, .56, .035), (edge, .70, .03)], .012, "kapton")


def wing_drive(hull):
    """Rotary drive on the side of the box; it does not tilt with the wing."""
    x = BUS[0] / 2
    with hull.at(shift(x - .01, 0, 0) @ turn("Y", 90)):
        hull.lathe([(.17, 0), (.165, .07), (.125, .08), (.125, .17), (.09, .175), (.09, .27), (.065, .275), (.065, .33), (0, .33)],
                   ["crumple_amber", "crumple_amber", "crumple_copper", "machined", "titanium", "machined", "machined", "machined"], 20)


def shape(sheets):
    hull = Hull(sheets)
    antenna(hull)
    antenna_struts(hull)
    body(hull)
    for spin in (0, 180):
        with hull.at(turn("Z", spin)):
            wing_drive(hull)
        # tilt after the half turn, so both wings end up facing the same way
        with hull.at(turn("X", math.degrees(WING_TILT)) @ turn("Z", spin)):
            wing(hull)
    return hull


SIZE = (24.46, 9.98, 3.80)              # metres: across the wings, along the flight path, up
TRIANGLES = 15222
EXHAUST = None                          # it only carries small attitude thrusters


def build(collection, cache=None):
    """Make the satellite in the collection and return its objects."""
    sheets = skin.foil_sheets(cache or Path(__file__).resolve().parents[2] / "artifacts" / "foil")
    return [shape(sheets).object("heimdall", materials(sheets), collection)]



def materials(sheets):
    made = {name: skin.material(name, **look) for name, look in skin.PLAIN.items()}
    foil = lambda *a, **k: skin.foil_face(sheets, *a, **k)
    for key in "abc":
        made[f"blanket_{key}"] = skin.material(f"blanket_{key}", foil(f"blanket_{key}", "orange_copper", "blanket", fine=.05, gain=.7))
    made["tape_a"] = skin.material("tape_a", foil("tape_a", "amber", "tape", scale=900, gain=.45))
    made["crumple_amber"] = skin.material("crumple_amber", foil("crumple", "amber", scale=900, gain=.55, tile=True), extension="REPEAT")
    made["crumple_copper"] = skin.material("crumple_copper", foil("crumple", "copper", scale=900, gain=.8, tile=True), extension="REPEAT")
    made["solar_a"] = skin.material("solar_a", skin.solar_panel(PANEL, seed=1))
    made["solar_white"] = skin.material("solar_white", skin.solar_panel(PANEL, patches="white", seed=3))
    made["solar_back"] = skin.material("solar_back", skin.solar_back(PANEL))
    made["antenna_face"] = skin.material("antenna_face", skin.antenna_face((FACE_WIDTH, SEGMENT - .024)))
    made["radiator"] = skin.material("radiator", skin.radiator_face(RADIATOR))
    made["radiator_marked"] = skin.material("radiator_marked", marked_radiator())
    return made


def horn(start=0.0, stop=1.0, swell=1.0):
    """Outline of a blowing horn in 0..1 of the patch: thin mouthpiece end low on the left, flared bell high on the right."""
    t = np.linspace(start, stop, max(3, int(26 * (stop - start))))[:, None]
    ends = [np.array(p) for p in ((.175, .345), (.52, .27), (.745, .665))]
    line = ends[0] * (1 - t) ** 2 + ends[1] * 2 * t * (1 - t) + ends[2] * t ** 2
    way = (ends[1] - ends[0]) * (1 - t) + (ends[2] - ends[1]) * t
    side = np.stack([-way[:, 1], way[:, 0]], -1) / np.linalg.norm(way, axis=1, keepdims=True)
    half = (.017 + .060 * t + .085 * np.clip((t - .62) / .38, 0, 1) ** 2) * swell
    return np.vstack([line + side * half, (line - side * half)[::-1]])


def horn_patch(face, x, y, size):
    """The satellite's emblem: a blowing horn with two bands and a hanging strap, in worn black on a grey disc."""
    turn = np.linspace(0, 2 * math.pi, 48, endpoint=False)
    ring = lambda centre, wide, tall, lean=0.0: np.array(centre) + np.stack(
        [wide * np.cos(turn) * math.cos(lean) - tall * np.sin(turn) * math.sin(lean),
         wide * np.cos(turn) * math.sin(lean) + tall * np.sin(turn) * math.cos(lean)], -1)
    mask = lambda outline, smooth=False: skin.shape_mask(outline, size, face.scale, smooth)
    ink, field = (.022, .025, .030), (.33, .345, .345)
    skin.stamp(face, x, y, mask(ring((.5, .5), .49, .49), True), (.045, .055, .068), wear=.10, seed=1)
    skin.stamp(face, x, y, mask(ring((.5, .5), .445, .445), True), field, wear=.04, seed=2)
    # strap: a slack loop between the bands
    t = np.linspace(0, 1, 24)[:, None]
    loop = lambda sag: np.array((.27, .335)) * (1 - t) ** 3 + np.array((.30, .335 - sag)) * 3 * t * (1 - t) ** 2 + \
        np.array((.60, .335 - sag)) * 3 * t * t * (1 - t) + np.array((.655, .47)) * t ** 3
    skin.stamp(face, x, y, mask(np.vstack([loop(.285), loop(.235)[::-1]])), ink, wear=0, seed=4)
    skin.stamp(face, x, y, mask(horn()), ink, wear=0, seed=4)
    skin.stamp(face, x, y, mask(ring((.170, .347), .020, .040, -.21), True), ink, wear=0, seed=4)
    for start in (.17, .60):
        skin.stamp(face, x, y, mask(horn(start, start + .045, 1.12)), field, wear=.05, seed=5)
    # the open mouth of the bell
    lean = math.atan2(.395, .225) - math.pi / 2
    skin.stamp(face, x, y, mask(ring((.745, .665), .168, .060, lean), True), ink, wear=0, seed=4)
    skin.stamp(face, x, y, mask(ring((.747, .669), .130, .034, lean), True), field, wear=.05, seed=5)


def marked_radiator():
    face = skin.radiator_face(RADIATOR)
    ink = (.045, .048, .055)
    horn_patch(face, .130, .295, .155)
    skin.stamp(face, .312, .398, skin.text_mask("EYEBALL MKIII", .050, face.scale), ink, wear=.10, seed=5)
    skin.stamp(face, .312, .322, skin.text_mask("HEIMDALL", .050, face.scale), ink, wear=.10, seed=7)
    skin.stamp(face, .314, .283, skin.text_mask("RSAT-3  FM 02", .018, face.scale, .15), ink, wear=.05, seed=6)
    return face


# ---------------------------------------------------------------- pictures

SUN = Vector((.66, -.33, -.67)).normalized()        # towards the sun
NADIR = Vector((-.22, .71, -.67)).normalized()       # towards the Earth, with the satellite pitched to look ahead

VIEWS = {  # eye, target, lens, roll
    "hero": ((16.0, -18.5, -15.0), (2.40, .65, -.1), 42, 7),
    "side": ((14.0, -2.6, -4.6), (0, -.15, -.65), 86, 0),
    "along": ((1.25, -7.6, -2.75), (.12, -3.4, -1.95), 32, 0),
    "low": ((-8.0, -22.0, -13.5), (-.3, .3, -.4), 40, 0),
    "top": ((11.5, 17.0, 11.5), (.6, 0, -.2), 40, -4),
    "body": ((4.6, -6.8, -4.4), (.0, -.3, -.7), 46, 0),
    "face": ((2.6, -8.6, -4.6), (0, -3.2, -1.8), 50, 0),
    "wing": ((8.2, -7.0, -3.4), (7.2, 0, 0), 40, 0),
}


def stage(samples, width, height):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("ONEAPI", "OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
            if any(d.type == kind for d in prefs.devices):
                for d in prefs.devices:
                    d.use = d.type == kind
                scene.cycles.device = "GPU"
                break
        except TypeError:
            continue
    print("device", scene.cycles.device, flush=True)
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.cycles.sample_clamp_indirect = 4
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - High Contrast"
    scene.view_settings.exposure = 1.0

    lamp = bpy.data.lights.new("sun", "SUN")
    lamp.energy, lamp.angle, lamp.color = 3.6, math.radians(.53), (1, .975, .94)
    sun = bpy.data.objects.new("sun", lamp)
    sun.rotation_euler = SUN.to_track_quat("Z", "Y").to_euler()
    scene.collection.objects.link(sun)
    lamp = bpy.data.lights.new("earthshine", "SUN")
    lamp.energy, lamp.angle, lamp.color = .50, math.radians(70), (.72, .86, 1)
    fill = bpy.data.objects.new("earthshine", lamp)
    fill.rotation_euler = Vector((-.10, -.75, -.60)).to_track_quat("Z", "Y").to_euler()
    scene.collection.objects.link(fill)

    world = bpy.data.worlds.new("orbit")
    scene.world = world
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    place = nodes.new("ShaderNodeTexCoord")
    dot = nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = NADIR
    ramp = nodes.new("ShaderNodeValToRGB")
    links.new(place.outputs["Generated"], dot.inputs[0])
    links.new(dot.outputs["Value"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], nodes["Background"].inputs["Color"])
    stops = [(.0, (0, 0, 0)), (.37, (.0002, .0004, .0012)), (.405, (.0012, .005, .028)), (.428, (.008, .040, .18)), (.446, (.05, .17, .42)),
             (.49, (.14, .27, .46)), (1.0, (.23, .34, .50))]
    ramp.color_ramp.interpolation = "EASE"
    while len(ramp.color_ramp.elements) < len(stops):
        ramp.color_ramp.elements.new(.5)
    for element, (at, color) in zip(ramp.color_ramp.elements, stops):
        element.position, element.color = at, (*color, 1)


SUNS = {"top": (.45, .30, .75)}                       # the back is only lit when the satellite turns over


def look(name):
    bpy.data.objects["sun"].rotation_euler = Vector(SUNS.get(name, SUN)).to_track_quat("Z", "Y").to_euler()
    eye, target, lens, roll = VIEWS[name]
    camera = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    camera.data.lens = lens
    camera.data.clip_end = 500
    way = Vector(target) - Vector(eye)
    camera.matrix_world = Matrix.Translation(eye) @ (way.to_track_quat("-Z", "Y").to_matrix() @ Matrix.Rotation(math.radians(roll), 3, "Z")).to_4x4()
    bpy.context.scene.collection.objects.link(camera)
    bpy.context.scene.camera = camera


def main():
    options = argparse.ArgumentParser()
    options.add_argument("--out", required=True)
    options.add_argument("--cache", required=True)
    options.add_argument("--views", nargs="+", default=["hero"])
    options.add_argument("--samples", type=int, default=128)
    options.add_argument("--size", type=int, nargs=2, default=(2400, 1500))
    options.add_argument("--save", action="store_true")
    options = options.parse_args(sys.argv[sys.argv.index("--") + 1:])
    out = Path(options.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    model, = build(bpy.context.scene.collection, options.cache)
    corners = np.array([v.co for v in model.data.vertices])
    print("size", (corners.max(0) - corners.min(0)).round(2), "low", corners.min(0).round(2), "triangles",
          sum(len(p.vertices) - 2 for p in model.data.polygons), flush=True)
    stage(options.samples, *options.size)
    if options.save:
        bpy.ops.wm.save_as_mainfile(filepath=str(out / "heimdall.blend"))
    for name in options.views:
        look(name)
        bpy.context.scene.render.filepath = str(out / f"{name}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
