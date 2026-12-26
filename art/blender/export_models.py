"""Write one FBX and its texture maps per prefab for Unity, plus models.json describing them all.

Run: blender -b --factory-startup -P export_models.py -- --out <folder> [--only SF_Name ...]

Each model module draws its materials as Principled shaders fed by image maps or plain values. Every material with maps
keeps its own sheet, because the real things repeat: ten solar panels share one drawing at full sharpness. All
plain-value materials of a model collapse into one small palette, so they cost one draw call together.

Unity wants flying things nose +Z and standing things +Y up, with the origin docs/ART.md gives them.
"""
import argparse
import importlib
import json
from pathlib import Path
import re
import struct
import sys
import zlib

import bmesh
import bpy
from mathutils import Matrix
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

# Unity +Z comes from Blender -Y, so a nose along +Z in the script lies down toward -Y.
NOSE_FORWARD = Matrix.Rotation(np.pi / 2, 4, "X")
SWATCH, PER_ROW = 8, 8


# The game's sunlight is far stronger than the studio's, and its own art is painted dark to suit: its white missiles
# reflect about a fifth of the light. These gains on linear colour make a model look in the game as it does in its renders.
SUNLIT = .42
# Mjolnir rides on a jet's back in full sun, where its lettering fades unless the white is a little deeper.
SUNLIT_ON_TOP = .34
# The game lights a jet's skin less than other paint of the same colour, so paint that should match a jet is drawn darker.
BESIDE_A_JET = .55
# Foil mirrors the game's bright sky, which bleaches it towards tan, so copper has to start deeper than it should look.
FOIL, FOIL_GAIN = re.compile(r"blanket|crumple_(amber|copper)|tape"), (.60, .38, .17)
# Dark bare metal shows what it mirrors more than its own colour, so it stays as drawn.
DARK_METAL = re.compile(r"rod_skin|rack_(fittings|metal)|clamp_steel")

# prefab: module, build function, matrix to the exported pose, longest map side, exhaust point in script space, colour gain.
# The carriers' paint is matched to the jets' own skin, so it needs none.
MODELS = {
    "SF_EyeballMk3": ("radar_satellite", "build", Matrix(), 2048, None, SUNLIT),
    "SF_StrikeSatellite": ("gungnir_satellite", "build", Matrix(), 2048, (0, 0, 4.5), SUNLIT),
    "SF_Impactor": ("gungnir_satellite", "build_rod", Matrix(), 2048, None, SUNLIT),
    "SF_AsatMissile": ("asat_missile", "build", NOSE_FORWARD, 4096, (0, 0, -3.25), SUNLIT_ON_TOP),
    "SF_AsatCarrier_Multirole1": ("asat_carrier", "build", NOSE_FORWARD, 2048, None, BESIDE_A_JET),
    "SF_AsatCarrier_Fighter1": ("asat_belly_carrier", "build", NOSE_FORWARD, 2048, None, BESIDE_A_JET),
    "SF_AsatCarrier_Aryx_KingRaptor": ("asat_carrier", "build_raptor", NOSE_FORWARD, 2048, None, BESIDE_A_JET),
    "SF_LoftMissile": ("lofting_missile", "build", NOSE_FORWARD, 4096, (0, 0, -2.2), SUNLIT),
}


# ---------------------------------------------------------------- maps

def write_png(path, pixels):
    """8 bits a channel. Blender's own writer multiplies colour by alpha, which would spoil the packed maps."""
    rows, columns, channels = pixels.shape
    data = np.round(np.clip(pixels, 0, 1) * 255).astype(np.uint8)[::-1]
    raw = np.concatenate([np.zeros((rows, 1), np.uint8), data.reshape(rows, -1)], 1).tobytes()
    chunk = lambda tag, body: struct.pack(">I", len(body)) + tag + body + struct.pack(">I", zlib.crc32(tag + body))
    header = struct.pack(">IIBBBBB", columns, rows, 8, {3: 2, 4: 6}[channels], 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(raw, 6))
                     + chunk(b"IEND", b""))


def resize(array, size, axis):
    """Average over each new pixel's footprint."""
    old = array.shape[axis]
    if old == size:
        return array
    array = np.moveaxis(array, axis, 0)
    total = np.concatenate([np.zeros((1, *array.shape[1:])), np.cumsum(array, 0, dtype=np.float64)])
    edges = np.linspace(0, old, size + 1)
    low = np.minimum(edges.astype(int), old - 1)
    part = (edges - low).reshape(-1, *[1] * (array.ndim - 1))
    at = total[low] * (1 - part) + total[low + 1] * part
    return np.moveaxis(np.diff(at, axis=0) * (size / old), 0, axis).astype(np.float32)


def srgb(linear):
    linear = np.clip(linear, 0, 1)
    return np.where(linear > .0031308, 1.055 * linear ** (1 / 2.4) - .055, linear * 12.92)


def linear(encoded):
    return np.where(encoded > .04045, ((encoded + .055) / 1.055) ** 2.4, encoded / 12.92)


class Look:
    """What a Principled material says: an image or a value for each input the game can show."""

    def __init__(self, material, gain):
        self.name = material.name
        gain = 1 if DARK_METAL.match(self.name) else gain
        self.gain = np.array(FOIL_GAIN if FOIL.match(self.name) else (gain,) * 3, np.float32)
        self.nodes = set()
        self.shader = next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        for unused in ("Coat Weight", "Transmission Weight", "Emission Strength"):
            if self.shader.inputs[unused].default_value > 0:
                print(f"NOTE {self.name}: the game drops {unused}")
        self.color = self.read("Base Color")
        self.metallic, self.roughness = self.read("Metallic"), self.read("Roughness")
        self.normal, self.strength = None, 1
        if self.shader.inputs["Normal"].is_linked:
            bump = self.shader.inputs["Normal"].links[0].from_node
            if bump.type != "NORMAL_MAP":
                raise ValueError(f"{self.name}: normals come from {bump.type}, not an image")
            self.strength = bump.inputs["Strength"].default_value
            self.normal = self.follow(bump.inputs["Color"])

    def read(self, label):
        socket = self.shader.inputs[label]
        return self.follow(socket) if socket.is_linked else socket.default_value

    def follow(self, socket):
        link, channel = socket.links[0], None
        if link.from_node.type == "SEPARATE_COLOR":
            channel = "Red Green Blue".split().index(link.from_socket.name)
            link = link.from_node.inputs[0].links[0]
        if link.from_node.type != "TEX_IMAGE":
            raise ValueError(f"{self.name}: {socket.name} is fed by {link.from_node.type}, which the game cannot show")
        self.nodes.add(link.from_node)
        return link.from_node, channel

    @property
    def plain(self):
        return not self.nodes

    def values(self):
        return (*(float(c * g) for c, g in zip(self.color, self.gain)), self.metallic, self.roughness)

    def write(self, stem, limit):
        images = [node.image for node in self.nodes]
        shape = [2 ** round(np.log2(min(limit, max(image.size[axis] for image in images)))) for axis in (1, 0)]

        def pixels(source, channels):
            if not isinstance(source, tuple):
                return np.ones((*shape, channels), np.float32) * np.array(source[:3] if channels == 3 else source)
            node, channel = source
            image = node.image
            flat = np.empty(image.size[0] * image.size[1] * 4, np.float32)
            image.pixels.foreach_get(flat)
            found = flat.reshape(image.size[1], image.size[0], 4)
            found = found[..., :3] if channels == 3 else found[..., channel or 0, None]
            if image.colorspace_settings.name == "sRGB":
                found = linear(found)
            return resize(resize(found, shape[0], 0), shape[1], 1)

        write_png(Path(f"{stem}_color.png"), srgb(pixels(self.color, 3) * self.gain))
        metallic, roughness = pixels(self.metallic, 1), pixels(self.roughness, 1)
        write_png(Path(f"{stem}_mask.png"), np.concatenate([metallic, metallic, metallic, 1 - roughness], -1))
        if self.normal:
            normal = (pixels(self.normal, 3) * 2 - 1) * (self.strength, self.strength, 1)
            write_png(Path(f"{stem}_normal.png"), normal / np.linalg.norm(normal, axis=-1, keepdims=True) * .5 + .5)
        wraps = {node.extension for node in self.nodes}
        if len(wraps) > 1:
            raise ValueError(f"{self.name}: its maps mix {wraps}")
        return {"wrap": {"REPEAT": "Repeat", "EXTEND": "Clamp", "MIRROR": "Mirror"}[wraps.pop()],
                "normal": self.normal is not None}


def write_palette(stem, swatches):
    side = SWATCH * PER_ROW
    pixels = np.zeros((side, side, 5), np.float32)
    for n, values in enumerate(swatches):
        row, column = divmod(n, PER_ROW)
        pixels[row * SWATCH:(row + 1) * SWATCH, column * SWATCH:(column + 1) * SWATCH] = values
    write_png(Path(f"{stem}_color.png"), srgb(pixels[..., :3]))
    write_png(Path(f"{stem}_mask.png"), np.concatenate([pixels[..., 3:4]] * 3 + [1 - pixels[..., 4:]], -1))
    return {"wrap": "Clamp", "normal": False}


# ---------------------------------------------------------------- meshes

def joined(name, objects, matrix):
    """One mesh in the exported pose, with its faces grouped by material."""
    graph = bpy.context.evaluated_depsgraph_get()
    for obj in objects:
        mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(graph), depsgraph=graph)
        while len(mesh.uv_layers) > 1:
            mesh.uv_layers.remove(mesh.uv_layers[-1])
        (mesh.uv_layers[0] if mesh.uv_layers else mesh.uv_layers.new()).name = "uv"
        mesh.transform(matrix @ obj.matrix_world)
        copy = bpy.data.objects.new("part", mesh)
        bpy.context.scene.collection.objects.link(copy)
        copy.select_set(True)
        bpy.context.view_layer.objects.active = copy
    bpy.ops.object.join()
    whole = bpy.context.view_layer.objects.active
    whole.name = whole.data.name = "hull"
    flat_faces_removed(whole.data)
    return whole


def flat_faces_removed(mesh):
    """Triangles only, without the zero-area ones at the poles of turned shapes: Unity drops those, and the counts must agree."""
    edit = bmesh.new()
    edit.from_mesh(mesh)
    bmesh.ops.triangulate(edit, faces=edit.faces)
    flat = [face for face in edit.faces if face.calc_area() < 1e-10]
    bmesh.ops.delete(edit, geom=flat, context="FACES")
    edit.to_mesh(mesh)
    edit.free()


def paint(mesh, looks, labels, swatches):
    """Point each face at its exported material, and the plain ones at their swatch in the palette."""
    uv = np.empty(len(mesh.loops) * 2, np.float32)
    mesh.uv_layers[0].data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)
    index = np.empty(len(mesh.polygons), np.int32)
    mesh.polygons.foreach_get("material_index", index)
    for polygon, slot in zip(mesh.polygons, index):
        if looks[slot].plain:
            row, column = divmod(swatches.index(looks[slot].values()), PER_ROW)
            uv[list(polygon.loop_indices)] = (column + .5) / PER_ROW, (row + .5) / PER_ROW
    mesh.uv_layers[0].data.foreach_set("uv", uv.ravel())
    slots = list(dict.fromkeys(labels))
    mesh.materials.clear()
    for label in slots:
        mesh.materials.append(bpy.data.materials.get(label) or bpy.data.materials.new(label))
    mesh.polygons.foreach_set("material_index", np.array([slots.index(labels[slot]) for slot in index], np.int32))
    mesh.update()


def export(name, out):
    module, function, matrix, limit, exhaust, gain = MODELS[name]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    collection = bpy.context.scene.collection
    getattr(importlib.import_module(module), function)(collection)
    bpy.context.view_layer.update()
    sources = [o for o in collection.all_objects if o.type in {"MESH", "FONT", "CURVE"}]
    whole = joined(name, sources, matrix)
    for obj in set(collection.all_objects) - {whole}:
        bpy.data.objects.remove(obj)

    looks = [Look(material, gain) for material in whole.data.materials]
    swatches = list(dict.fromkeys(look.values() for look in looks if look.plain))
    if len(swatches) > PER_ROW ** 2:
        raise ValueError(f"{name} has {len(swatches)} plain looks, the palette holds {PER_ROW ** 2}")
    records = {}
    finish = "SF_AsatCarrier_Multirole1" if name == "SF_AsatCarrier_Aryx_KingRaptor" else name
    labels = [f"{finish}_plain" if look.plain else f"{finish}_{look.name}" for look in looks]
    for label, look in zip(labels, looks):
        if label not in records:
            records[label] = {"name": label, **(write_palette(out / label, swatches) if look.plain
                                                else look.write(out / label, limit))}
    paint(whole.data, looks, labels, swatches)

    root = bpy.data.objects.new(name, None)
    collection.objects.link(root)
    whole.parent = root
    children = []
    if exhaust:
        empty = bpy.data.objects.new("Exhaust", None)
        empty.location = matrix @ Matrix.Translation(exhaust).translation
        collection.objects.link(empty)
        empty.parent = root
        children.append(empty)
    bpy.context.view_layer.update()
    bpy.ops.export_scene.fbx(
        filepath=str(out / f"{name}_model.fbx"), object_types={"EMPTY", "MESH"}, axis_forward="-Z", axis_up="Y",
        bake_space_transform=True, apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="OFF",
        use_triangles=True, use_tspace=False, add_leaf_bones=False, bake_anim=False)
    points = np.array([whole.matrix_world @ v.co for v in whole.data.vertices])
    low, high = points.min(0), points.max(0)
    # Blender (x, y, z) lands in Unity as (-x, z, -y).
    unity = lambda p: [round(float(v), 3) for v in (-p[0], p[2], -p[1])]
    return {"name": name, "triangles": len(whole.data.polygons),
            "min": unity((high[0], high[1], low[2])), "max": unity((low[0], low[1], high[2])),
            "materials": list(records.values()),
            "children": [{"name": c.name, "position": unity(c.location)} for c in children]}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--only", nargs="+", default=list(MODELS), choices=list(MODELS))
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    args.out.mkdir(parents=True, exist_ok=True)
    records = []
    for name in args.only:
        records.append(export(name, args.out))
        print("EXPORTED", name, records[-1]["triangles"], records[-1]["min"], records[-1]["max"], flush=True)
    (args.out / "models.json").write_text(json.dumps({"models": records}, indent=1) + "\n", newline="\n")


if __name__ == "__main__":
    main()
