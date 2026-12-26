"""Photograph a missile on a ground trolley outside a hangar: one hard sun, weak sky.

    blender -b --factory-startup -P missile_studio.py -- <missile module> <output folder> <samples> <paint scale> [view ...]

A missile module gives LENGTH, SADDLES (two stations from the tail), body_radius(station) and
build(collection, paint scale), which returns the root object, nose along +Z with its top along +Y, and the triangle
count. The tail stands at zero, or at the module's TAIL. It may add its own views in CLOSE_UPS.
"""
import importlib
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

AXIS = .745
SUN_FROM = Vector((-.74, -.40, .80))
# Camera and target in metres with the missile's middle over the origin and its nose towards -X, then lens, f-stop, size,
# and where the sun stands if the usual side would be in shadow.
VIEWS = {
    "hero": ((-3.66, -2.86, 1.60), (-.56, 0, .62), 41, 9, (2560, 1600)),
    "side": ((0, -14, 1.25), (0, 0, .68), 96, 16, (2560, 900)),
    "tail": ((3.95, -2.05, 1.32), (1.15, .05, .66), 45, 11, (1600, 1000), (.70, -.66, .62)),
}


def use_gpu(scene):
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("OPTIX", "ONEAPI"):
        try:
            prefs.compute_device_type = backend
        except TypeError:
            continue
        prefs.get_devices()
        if any(d.type == backend for d in prefs.devices):
            for device in prefs.devices:
                device.use = device.type == backend
            scene.cycles.device = "GPU"
            return


def mottled_material(name, color, rough, metal=0.0, mottle=.12, grain=40.0):
    """Noise-broken paint for the trolley and the doors. The studio never ships, so it may use procedural nodes."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes["Principled BSDF"]
    shader.inputs["Metallic"].default_value = metal
    where, noise = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = grain, 6
    links.new(where.outputs["Object"], noise.inputs["Vector"])
    ramp, gloss = nodes.new("ShaderNodeMix"), nodes.new("ShaderNodeMapRange")
    ramp.data_type = "RGBA"
    linear = [((c + .055) / 1.055) ** 2.4 if c > .04045 else c / 12.92 for c in color]
    ramp.inputs[6].default_value = (*[c * (1 - 2 * mottle) for c in linear], 1)
    ramp.inputs[7].default_value = (*[c * (1 + 2 * mottle) for c in linear], 1)
    gloss.inputs[3].default_value, gloss.inputs[4].default_value = rough - .10, rough + .10
    links.new(noise.outputs["Fac"], ramp.inputs[0])
    links.new(noise.outputs["Fac"], gloss.inputs[0])
    links.new(ramp.outputs[2], shader.inputs["Base Color"])
    links.new(gloss.outputs[0], shader.inputs["Roughness"])
    return mat


def box(name, size, at, mat, bevel=.004, turn=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=at, rotation=(0, 0, turn))
    obj = bpy.context.object
    obj.name, obj.scale = name, size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    cut = obj.modifiers.new("edge", "BEVEL")
    cut.width, cut.segments = bevel, 3
    obj.data.shade_smooth()
    obj.data.set_sharp_from_angle(angle=math.radians(40))
    obj.data.materials.append(mat)
    return obj


def rod(name, radius, depth, at, axis, mat, bevel=.002, segments=40):
    bpy.ops.mesh.primitive_cylinder_add(vertices=segments, radius=radius, depth=depth, location=at)
    obj = bpy.context.object
    obj.name = name
    obj.rotation_euler = Vector(axis).to_track_quat("Z", "Y").to_euler()
    cut = obj.modifiers.new("edge", "BEVEL")
    cut.width, cut.segments, cut.limit_method = bevel, 3, "ANGLE"
    obj.data.shade_smooth()
    obj.data.set_sharp_from_angle(angle=math.radians(40))
    obj.data.materials.append(mat)
    return obj


def saddle(name, x, radius, frame, pad):
    """A cut plate cradle with a rubber strip where it takes the weight."""
    top, wide = AXIS, radius + .035
    arc = [math.radians(a) for a in np.linspace(208, 332, 25)]
    inner = [(math.cos(a) * (radius + .008), math.sin(a) * (radius + .008)) for a in arc]
    base = [(wide * .78, .415 - top), (-wide * .78, .415 - top)]
    for side in (-.045, .045):
        mesh = bpy.data.meshes.new(name)
        ring = [(inner[0][0] - .035, inner[0][1] + .004), *inner, (inner[-1][0] + .035, inner[-1][1] + .004), *base]
        n = len(ring)
        verts = [(side + d, y, top + z) for d in (-.004, .004) for y, z in ring]
        faces = [list(range(n))[::-1], [n + i for i in range(n)]] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
        mesh.from_pydata([(x + a, b, c) for a, b, c in verts], [], faces)
        mesh.materials.append(frame)
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
    strip = bpy.data.meshes.new(name + "_pad")
    net = [(x + d, math.cos(a) * r, top + math.sin(a) * r) for a in arc for d, r in
           ((-.058, radius + .009), (-.058, radius + .0015), (.058, radius + .0015), (.058, radius + .009))]
    faces = [[i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j] for i in range(len(arc) - 1) for j in range(4)]
    strip.from_pydata(net, [], faces + [[0, 1, 2, 3], [len(net) - 4 + j for j in (3, 2, 1, 0)]])
    strip.materials.append(pad)
    bpy.context.scene.collection.objects.link(bpy.data.objects.new(name + "_pad", strip))


def trolley(length, saddles, radius):
    frame = mottled_material("trolley_paint", (.135, .137, .142), .50, 0, .16, 14)
    rubber = mottled_material("trolley_rubber", (.075, .073, .070), .75, 0, .2, 40)
    wheel = mottled_material("trolley_wheel", (.30, .30, .295), .5, 0, .12, 30)
    zinc = mottled_material("trolley_zinc", (.60, .59, .56), .36, .9, .12, 60)
    place = lambda s: length / 2 - s
    x0, x1 = place(saddles[1]) - .22, place(saddles[0]) + .22
    middle, run = (x0 + x1) / 2, x1 - x0
    for y in (-.20, .20):
        box("rail", (run, .060, .080), (middle, y, .375), frame, .006)
    for x in (x0 + .03, middle, x1 - .03):
        box("cross", (.060, .340, .060), (x, 0, .370), frame, .006)
    for s in saddles:
        saddle("saddle", place(s), radius(s), frame, rubber)
    for x in (x0 + .10, x1 - .10):
        box("axle", (.070, .780, .060), (x, 0, .305), frame, .006)
        for y in (-.33, .33):
            box("plate", (.105, .090, .007), (x, y, .271), zinc, .001)
            rod("swivel", .034, .020, (x, y, .258), (0, 0, 1), zinc)
            for side in (-.030, .030):
                box("fork", (.050, .005, .160), (x + .020, y + side, .168), zinc, .002)
            box("yoke", (.062, .066, .006), (x + .010, y, .247), zinc, .001)
            rod("tyre", .100, .044, (x + .026, y, .100), (0, 1, 0), rubber, .010, 64)
            rod("rim", .066, .047, (x + .026, y, .100), (0, 1, 0), wheel, .003, 48)
            rod("hub", .022, .058, (x + .026, y, .100), (0, 1, 0), zinc, .002, 32)
            rod("bolt", .009, .074, (x + .026, y, .100), (0, 1, 0), zinc, .002, 6)
    box("tow", (.42, .045, .045), (x1 + .20, 0, .365), frame, .005)
    return frame


def concrete():
    """Broom-finished slab with saw-cut joints, old stains and tyre marks."""
    mat = bpy.data.materials.new("concrete")
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes["Principled BSDF"]
    where = nodes.new("ShaderNodeTexCoord")

    def noise(scale, detail, stretch=(1, 1, 1), rough=.6):
        shift, n = nodes.new("ShaderNodeMapping"), nodes.new("ShaderNodeTexNoise")
        shift.inputs["Scale"].default_value = stretch
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Roughness"].default_value = scale, detail, rough
        links.new(where.outputs["Object"], shift.inputs[0])
        links.new(shift.outputs[0], n.inputs["Vector"])
        return n.outputs["Fac"]

    def math_(op, a, b=0.0, c=0.0):
        m = nodes.new("ShaderNodeMath")
        m.operation = op
        for slot, v in zip(m.inputs, (a, b, c)):
            if isinstance(v, (int, float)):
                slot.default_value = v
            else:
                links.new(v, slot)
        return m.outputs[0]

    def ramp(value, lo, hi, out_lo, out_hi):
        r = nodes.new("ShaderNodeMapRange")
        links.new(value, r.inputs[0])
        for slot, v in zip(list(r.inputs)[1:5], (lo, hi, out_lo, out_hi)):
            slot.default_value = v
        return r.outputs[0]

    cloud, patch, sand = noise(.55, 8), noise(3.2, 9, rough=.68), noise(260, 4)
    pits, broom = noise(46, 5, rough=.7), noise(22, 4, (.25, 9, 1))
    split = nodes.new("ShaderNodeSeparateXYZ")
    links.new(where.outputs["Object"], split.inputs[0])
    gaps = []
    for axis, offset in ((0, 1.35), (1, 1.15)):
        wrapped = math_("PINGPONG", math_("ADD", split.outputs[axis], offset + 400), 2.1)
        gaps.append(math_("LESS_THAN", wrapped, .0035))
        gaps.append(math_("MULTIPLY", ramp(wrapped, .0, .05, .35, 0), patch))
    joint = math_("MAXIMUM", gaps[0], gaps[2])
    halo = math_("MAXIMUM", gaps[1], gaps[3])
    # Oil drips: a scatter of small dark spots, thickest where the slab is already stained.
    drip = nodes.new("ShaderNodeTexVoronoi")
    drip.inputs["Scale"].default_value = 1.7
    links.new(where.outputs["Object"], drip.inputs["Vector"])
    spots = math_("MULTIPLY", ramp(math_("ADD", drip.outputs["Distance"], math_("MULTIPLY", patch, .10)), .075, .115, .45, 0), ramp(cloud, .46, .56, 0, 1))
    stain = math_("MAXIMUM", ramp(cloud, .56, .70, 0, .22), spots)
    tone = math_("MULTIPLY", ramp(cloud, .3, .7, .88, 1.10), ramp(patch, .3, .7, .92, 1.08))
    tone = math_("MULTIPLY", tone, ramp(sand, .3, .7, .74, 1.26))
    tone = math_("MULTIPLY", tone, ramp(broom, .3, .7, .985, 1.015))
    tone = math_("MULTIPLY", tone, ramp(pits, .64, .72, 1, .62))
    for dark in (stain, halo, math_("MULTIPLY", joint, .85)):
        tone = math_("MULTIPLY", tone, math_("SUBTRACT", 1, dark))
    tint = nodes.new("ShaderNodeMix")
    tint.data_type, tint.blend_type = "RGBA", "MULTIPLY"
    tint.inputs[0].default_value = 1
    tint.inputs[6].default_value = (.178, .172, .160, 1)
    links.new(tone, tint.inputs[7])
    links.new(tint.outputs[2], shader.inputs["Base Color"])
    links.new(ramp(patch, .3, .7, .62, .90), shader.inputs["Roughness"])
    height = math_("ADD", math_("MULTIPLY", sand, .0006), math_("MULTIPLY", broom, .0008))
    height = math_("SUBTRACT", height, math_("MULTIPLY", joint, .006))
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = .8, 1
    links.new(height, bump.inputs["Height"])
    links.new(bump.outputs[0], shader.inputs["Normal"])
    return mat


def surroundings():
    bpy.ops.mesh.primitive_plane_add(size=160)
    bpy.context.object.data.materials.append(concrete())
    # Ribbed hangar doors well behind the subject.
    door = mottled_material("door_paint", (.400, .410, .400), .60, 0, .16, 1.1)
    track = mottled_material("door_track", (.20, .20, .20), .5, 0, .2, 3)
    depth = 10.5
    for first, last in ((-14.0, 40.0),):
        x, verts, faces = first, [], []
        while x < last:
            for dx, dy in ((0, 0), (.10, 0), (.125, -.045), (.225, -.045), (.25, 0)):
                verts += [(x + dx, depth + dy, .12), (x + dx, depth + dy, 9)]
            x += .25
        faces = [[i, i + 2, i + 3, i + 1] for i in range(0, len(verts) - 2, 2)]
        mesh = bpy.data.meshes.new("door")
        mesh.from_pydata(verts, [], faces)
        mesh.materials.append(door)
        bpy.context.scene.collection.objects.link(bpy.data.objects.new("door", mesh))
        for k in np.arange(first, last, 3.4):
            box("stile", (.12, .10, 9), (k, depth - .06, 4.5), door, .01)
        box("sill", (last - first, .16, .14), ((first + last) / 2, depth - .02, .07), track, .01)


def light():
    scene = bpy.context.scene
    world = scene.world = bpy.data.worlds.new("sky")
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    sky = nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_disc = False
    # Haze takes about half the blue out of a clear sky.
    haze = nodes.new("ShaderNodeHueSaturation")
    haze.inputs["Saturation"].default_value = .55
    links.new(sky.outputs[0], haze.inputs["Color"])
    links.new(haze.outputs[0], nodes["Background"].inputs[0])
    nodes["Background"].inputs[1].default_value = .075
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy, sun.angle, sun.color = 4.6, math.radians(.55), (1, .945, .87)
    obj = bpy.data.objects.new("sun", sun)
    scene.collection.objects.link(obj)

    def move_sun(towards):
        obj.rotation_euler = towards.to_track_quat("Z", "Y").to_euler()
        sky.sun_elevation = math.asin(towards.normalized().z)
        sky.sun_rotation = math.atan2(towards.x, towards.y)
    return move_sun


def shoot(name, folder, view, move_sun):
    scene = bpy.context.scene
    eye, target, lens, stop, (w, h), *sun = view
    move_sun(Vector(sun[0]) if sun else SUN_FROM)
    data = bpy.data.cameras.new(name)
    data.lens, data.clip_end = lens, 300
    data.dof.use_dof, data.dof.aperture_fstop = True, stop
    obj = bpy.data.objects.new(name, data)
    obj.location = eye
    aim = Vector(target) - Vector(eye)
    obj.rotation_euler = aim.to_track_quat("-Z", "Y").to_euler()
    data.dof.focus_distance = aim.length
    scene.collection.objects.link(obj)
    scene.camera = obj
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = os.path.join(folder, name + ".png")
    begin = time.time()
    bpy.ops.render.render(write_still=True)
    print("SHOT", name, round(time.time() - begin, 1), flush=True)


def main():
    model, folder, samples, scale, *views = sys.argv[sys.argv.index("--") + 1:]
    module = importlib.import_module(model)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.use_denoising = int(samples), True
    scene.cycles.use_adaptive_sampling, scene.cycles.adaptive_threshold = True, .012
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - High Contrast"
    scene.view_settings.exposure = -.32
    use_gpu(scene)
    root, count = module.build(scene.collection, int(scale))
    root.matrix_world = Matrix(((0, 0, -1, module.LENGTH / 2 + getattr(module, "TAIL", 0)), (-1, 0, 0, 0), (0, 1, 0, AXIS), (0, 0, 0, 1)))
    print("TRIANGLES", count, flush=True)
    trolley(module.LENGTH, module.SADDLES, module.body_radius)
    surroundings()
    move_sun = light()
    shots = VIEWS | getattr(module, "CLOSE_UPS", {})
    for name in views or shots:
        shoot(name, folder, shots[name], move_sun)


if __name__ == "__main__":
    main()
