"""MONO v3 - studio staging: materials, lights, cameras, the three renders and the .blend.

stage(m, state) dresses and places the model as "closed", "open" or "exploded";
render_all() writes docs/images/v3_*.png; save_blend() keeps the closed assembly
with the open and exploded states in hidden collections.
"""
import math
import os

import bpy
from mathutils import Matrix, Vector

import v3_mesh as G

STUDIO = "MONO_v3_studio"
RES = (1600, 1200)
EXPLODE = 16.0                      # mm between neighbouring layers of the exploded view
LAYER = {"screw": -3, "back": -2, "carriage": -1, "frame": 0, "bay": 1, "front": 2}
CARRIAGE_GROUP = ("carriage", "magnet", "spring_l", "spring_r", "anchor_l", "anchor_r", "foam_l", "foam_r")
BAY_GROUP = ("lever", "pin", "wire", "ret_spring", "xiao", "usbc", "lipo", "buzzer", "reed", "r502", "led",
             "foam_xiao", "foam_lipo")
VIEW = {"closed": Vector((0.42, -0.50, 0.76)), "open": Vector((0.42, -0.50, 0.76)),
        "exploded": Vector((0.72, -0.52, 0.45))}
CARD_COLOURS = [(0.04, 0.10, 0.32), (0.72, 0.52, 0.14), (0.83, 0.83, 0.80),
                (0.04, 0.33, 0.29), (0.52, 0.07, 0.07), (0.18, 0.18, 0.20)]


# -------------------------------------------------------------- materials --
def _bsdf(mat):
    try:
        mat.use_nodes = True
    except AttributeError:          # newer Blender: materials always use nodes
        pass
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if bsdf is None:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None) or nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return bsdf


def _mat(name, colour, rough=0.5, metal=0.0, emit=None, strength=0.0, coat=0.0):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    b = _bsdf(mat)
    b.inputs["Base Color"].default_value = (*colour, 1.0)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if coat:
        b.inputs["Coat Weight"].default_value = coat
    if emit is not None:
        b.inputs["Emission Color"].default_value = (*emit, 1.0)
        b.inputs["Emission Strength"].default_value = strength
    return mat


def _r502_mat(cx, cy):
    """A brushed-metal ring around a dark glossy window, split by the distance from the sensor's axis."""
    mat = bpy.data.materials.get("R502")
    if mat is not None:
        return mat
    mat = bpy.data.materials.new("R502")
    ring = _bsdf(mat)
    ring.inputs["Base Color"].default_value = (0.72, 0.72, 0.74, 1.0)
    ring.inputs["Metallic"].default_value = 1.0
    ring.inputs["Roughness"].default_value = 0.32
    if "Anisotropic" in ring.inputs:
        ring.inputs["Anisotropic"].default_value = 0.6
    nt = mat.node_tree
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    glass = nt.nodes.new("ShaderNodeBsdfPrincipled")
    glass.inputs["Base Color"].default_value = (0.004, 0.004, 0.005, 1.0)
    glass.inputs["Roughness"].default_value = 0.06
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    comb, length = nt.nodes.new("ShaderNodeCombineXYZ"), nt.nodes.new("ShaderNodeVectorMath")
    sub, step = nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeMath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    sub.operation, length.operation, step.operation = 'SUBTRACT', 'LENGTH', 'GREATER_THAN'
    sub.inputs[1].default_value = (cx, cy, 0.0)
    step.inputs[1].default_value = 7.5            # a Ø15 window inside the ring
    nt.links.new(tc.outputs["Object"], sub.inputs[0])
    nt.links.new(sub.outputs["Vector"], sep.inputs[0])
    nt.links.new(sep.outputs["X"], comb.inputs["X"])
    nt.links.new(sep.outputs["Y"], comb.inputs["Y"])
    nt.links.new(comb.outputs["Vector"], length.inputs[0])
    nt.links.new(length.outputs["Value"], step.inputs[0])
    nt.links.new(step.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(glass.outputs["BSDF"], mix.inputs[1])
    nt.links.new(ring.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def _material_for(name, m):
    if name in ("front", "frame", "back"):
        return _mat("PETG black", (0.02, 0.02, 0.02), rough=0.55)
    if name in ("carriage", "lever", "anchor_l", "anchor_r"):
        return _mat("PETG charcoal", (0.05, 0.05, 0.055), rough=0.5)
    if name.startswith("card_"):
        k = int(name.split("_")[1])
        return _mat(f"card {k}", CARD_COLOURS[k % len(CARD_COLOURS)], rough=0.35, coat=0.3)
    if name == "r502":
        return _r502_mat(m.L.r502.cx, m.L.r502.cy)
    if name == "led":
        return _mat("status green", (0.1, 1.0, 0.25), rough=0.3, emit=(0.1, 1.0, 0.25), strength=12.0)
    if name.startswith("foam"):
        return _mat("foam", (0.09, 0.09, 0.09), rough=0.95)
    table = {"xiao": ("PCB", (0.02, 0.05, 0.14), 0.4, 0.0), "lipo": ("pouch", (0.55, 0.56, 0.58), 0.35, 0.6),
             "buzzer": ("buzzer", (0.01, 0.01, 0.01), 0.25, 0.0), "reed": ("glass", (0.75, 0.78, 0.80), 0.1, 0.0),
             "magnet": ("nickel", (0.70, 0.70, 0.68), 0.25, 1.0), "wire": ("nitinol", (0.45, 0.45, 0.47), 0.3, 1.0)}
    if name in table:
        label, colour, rough, metal = table[name]
        return _mat(label, colour, rough=rough, metal=metal)
    return _mat("steel", (0.62, 0.62, 0.64), rough=0.3, metal=1.0)      # pin, springs, screws, usbc


def _dress(m):
    for name, ob in {**m.parts, **m.comps}.items():
        me = ob.data
        mat = _material_for(name, m)
        if len(me.materials) == 0:
            me.materials.append(mat)
        else:
            me.materials[0] = mat
        if not me.get("mono_smoothed"):
            me.shade_smooth()
            me.set_sharp_from_angle(angle=math.radians(35))
            me["mono_smoothed"] = True
        if not any(md.type == 'WEIGHTED_NORMAL' for md in ob.modifiers):
            wn = ob.modifiers.new("flat faces stay flat", 'WEIGHTED_NORMAL')   # big flat faces win the normals
            wn.mode, wn.weight, wn.keep_sharp = 'FACE_AREA', 100, True


# ----------------------------------------------------------------- studio --
def _studio():
    coll = bpy.data.collections.get(STUDIO)
    if coll is None:
        coll = bpy.data.collections.new(STUDIO)
        bpy.context.scene.collection.children.link(coll)
    return coll


def _engine():
    items = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    return next(e for e in items if "EEVEE" in e)


def _sun(name, travel, strength, angle_deg):
    ob = bpy.data.objects.get(name)
    if ob is None:
        ob = bpy.data.objects.new(name, bpy.data.lights.new(name, 'SUN'))
        _studio().objects.link(ob)
    ob.data.energy, ob.data.angle = strength, math.radians(angle_deg)
    ob.rotation_euler = Vector(travel).normalized().to_track_quat('-Z', 'Y').to_euler()
    return ob


def _world():
    w = bpy.data.worlds.get(STUDIO) or bpy.data.worlds.new(STUDIO)
    try:
        w.use_nodes = True
    except AttributeError:
        pass
    nt = w.node_tree
    nt.nodes.clear()
    out, mix = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeMixShader")
    back, amb = nt.nodes.new("ShaderNodeBackground"), nt.nodes.new("ShaderNodeBackground")
    tc, sep, ramp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeValToRGB")
    path = nt.nodes.new("ShaderNodeLightPath")
    ramp.color_ramp.elements[0].color = (0.006, 0.0065, 0.008, 1.0)
    ramp.color_ramp.elements[1].color = (0.060, 0.064, 0.072, 1.0)
    amb.inputs["Color"].default_value = (0.035, 0.036, 0.040, 1.0)
    nt.links.new(tc.outputs["Window"], sep.inputs[0])
    nt.links.new(sep.outputs["Y"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], back.inputs["Color"])
    nt.links.new(path.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(amb.outputs["Background"], mix.inputs[1])
    nt.links.new(back.outputs["Background"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return w


def _setup():
    sc = bpy.context.scene
    sc.render.engine = _engine()
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    sc.render.film_transparent = False
    if hasattr(sc, "eevee") and hasattr(sc.eevee, "taa_render_samples"):
        sc.eevee.taa_render_samples = 128
    if hasattr(sc, "eevee") and hasattr(sc.eevee, "shadow_ray_count"):
        sc.eevee.shadow_ray_count = 3
    sc.world = _world()
    _sun("key", (0.45, 0.55, -0.70), 3.2, 12)       # from the upper left, in front
    _sun("fill", (-0.80, 0.25, -0.55), 0.9, 35)     # from the right, soft
    _sun("rim", (0.10, -0.75, -0.65), 2.4, 8)       # from behind, edges the silhouette
    cam = bpy.data.objects.get("camera")
    if cam is None:
        cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
        _studio().objects.link(cam)
    cam.data.lens, cam.data.clip_start, cam.data.clip_end = 70.0, 1.0, 5000.0
    sc.camera = cam
    return cam


def _frame(cam, objs, direction):
    """Aim the camera from `direction` at the objects' box and back it off until they fill 88 % of the frame."""
    lo = Vector((min(G.bounds(o)[0][i] for o in objs) for i in range(3)))
    hi = Vector((max(G.bounds(o)[1][i] for o in objs) for i in range(3)))
    target, d = (lo + hi) / 2, (hi - lo).length * 2.0
    corners = [Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
    rot = direction.normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()
    th = (cam.data.sensor_width / 2) / cam.data.lens
    tv = th * RES[1] / RES[0]
    for _ in range(6):
        cam.matrix_world = Matrix.Translation(target + direction.normalized() * d) @ rot
        inv = cam.matrix_world.inverted()
        worst = max(max(abs(q.x) / (-q.z * th), abs(q.y) / (-q.z * tv)) for q in (inv @ c for c in corners))
        d *= worst / 0.88


# ------------------------------------------------------------------ stage --
def _layer(name):
    if name.startswith("screw_"):
        return LAYER["screw"]
    if name.startswith("card_") or name in CARRIAGE_GROUP:
        return LAYER["carriage"]
    if name in BAY_GROUP:
        return LAYER["bay"]
    return LAYER.get(name, 0)


def stage(m, state):
    """Place and dress the model: "closed" (locked), "open" (cards up, lever back at lock) or "exploded"."""
    import mono_v3
    if state not in VIEW:
        raise ValueError(f"unknown state {state!r}")
    for ob in {**m.parts, **m.comps}.values():
        ob.matrix_world = Matrix.Identity(4)
    mono_v3.pose(m, m.p.travel if state == "open" else 0.0, 0.0)
    _dress(m)
    if state == "exploded":
        for name, ob in {**m.parts, **m.comps}.items():
            ob.matrix_world = Matrix.Translation((0.0, 0.0, _layer(name) * EXPLODE)) @ ob.matrix_world


def render_all(m, out_dir):
    """The closed, open and exploded renders, 1600 x 1200. Returns their paths."""
    os.makedirs(out_dir, exist_ok=True)
    cam, paths = _setup(), []
    for state in ("closed", "open", "exploded"):
        stage(m, state)
        _frame(cam, list({**m.parts, **m.comps}.values()), VIEW[state])
        path = os.path.join(out_dir, f"v3_{state}.png")
        bpy.context.scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        paths.append(path)
    stage(m, "closed")
    return paths


def save_blend(m, path):
    """Save compressed: the closed assembly in view; the open and exploded states in collections left unticked
    in the Outliner, so one checkbox shows each."""
    cam = _setup()
    factory = bpy.data.collections.get("Collection")
    if factory is not None:                  # the factory scene's light and camera, never used here
        for ob in list(factory.objects):
            if (ob.name, ob.type) in (("Light", 'LIGHT'), ("Camera", 'CAMERA')):
                bpy.data.objects.remove(ob, do_unlink=True)
        if not factory.objects and not factory.children:
            bpy.data.collections.remove(factory)
    bpy.context.scene.camera = cam
    for state, cname in (("open", "Open"), ("exploded", "Exploded")):
        stage(m, state)
        coll = bpy.data.collections.get(cname)
        if coll is None:
            coll = bpy.data.collections.new(cname)
            bpy.context.scene.collection.children.link(coll)
        for ob in list(coll.objects):
            G.delete(ob)
        for name, ob in {**m.parts, **m.comps}.items():
            cp = ob.copy()
            cp.data = ob.data.copy()
            cp.name = cp.data.name = f"{cname.lower()}_{name}"
            cp.matrix_world = ob.matrix_world.copy()
            coll.objects.link(cp)
        coll.hide_viewport = coll.hide_render = False
    for cname in ("Open", "Exploded"):
        bpy.context.view_layer.layer_collection.children[cname].exclude = True
    stage(m, "closed")
    _frame(cam, list({**m.parts, **m.comps}.values()), VIEW["closed"])
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(path), compress=True)
