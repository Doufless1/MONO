"""MONO v3 - geometry kernel: primitives, booleans, measurement and STL I/O.

Every object lives in the MONO_v3 collection. An object keeps its placement in
matrix_world and every measurement works in world space. Booleans use the
Manifold solver and are applied at once, so no object carries a modifier.
Millimetres throughout (the scene's unit scale is 0.001).
"""
import math
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

EPS = 0.01          # mm3: an overlap this small is touching, not a clash
COLL = "MONO_v3"


# ------------------------------------------------------------------ scene --
def reset():
    """Millimetre units and an empty MONO_v3 collection (the untouched factory cube goes too)."""
    us = bpy.context.scene.unit_settings
    us.system, us.scale_length, us.length_unit = 'METRIC', 0.001, 'MILLIMETERS'
    coll = bpy.data.collections.get(COLL)
    if coll is None:
        coll = bpy.data.collections.new(COLL)
        bpy.context.scene.collection.children.link(coll)
    victims = list(coll.objects)
    cube = bpy.data.objects.get("Cube")
    if cube is not None and cube.type == 'MESH' and len(cube.data.vertices) == 8 and cube.location.length < 1e-9:
        victims.append(cube)
    for ob in victims:
        delete(ob)


def _coll():
    return bpy.data.collections[COLL]


def _obj(name, bm):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    _coll().objects.link(ob)
    return ob


def delete(ob):
    me = ob.data if ob.type == 'MESH' else None
    bpy.data.objects.remove(ob, do_unlink=True)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)


# ------------------------------------------------------------- primitives --
def _skin(name, rings, pole0=None, pole1=None):
    """Skin closed rings of equal point count in order; cap each end with a pole fan or a triangulated face."""
    bm = bmesh.new()
    vr = [[bm.verts.new(p) for p in ring] for ring in rings]
    n = len(rings[0])
    for r0, r1 in zip(vr, vr[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    caps = []
    for ring, pole in ((vr[0], pole0), (vr[-1], pole1)):
        if pole is None:
            caps.append(bm.faces.new(ring))
        else:
            pv = bm.verts.new(pole)
            for i in range(n):
                bm.faces.new((ring[i], ring[(i + 1) % n], pv))
    if caps:
        bmesh.ops.triangulate(bm, faces=caps, quad_method='BEAUTY', ngon_method='BEAUTY')
    return _obj(name, bm)


def box(name, x0, x1, y0, y1, z0, z1):
    sq = ((x0, y0), (x1, y0), (x1, y1), (x0, y1))
    return _skin(name, [[(x, y, z) for x, y in sq] for z in (z0, z1)])


def _axis_pt(axis, a, b, t):
    return (a, b, t) if axis == "Z" else (t, a, b) if axis == "X" else (a, t, b)


def cyl(name, a, b, r, lo, hi, axis="Z", segs=48):
    """Cylinder along axis from lo to hi; (a, b) is its centre in the plane normal to the axis (X: y,z; Y: x,z)."""
    circ = [(a + r * math.cos(2 * math.pi * i / segs), b + r * math.sin(2 * math.pi * i / segs)) for i in range(segs)]
    return _skin(name, [[_axis_pt(axis, u, v, t) for u, v in circ] for t in (lo, hi)])


def prism(name, pts_xy, z0, z1):
    return _skin(name, [[(x, y, z) for x, y in pts_xy] for z in (z0, z1)])


def prism_yz(name, pts_yz, x0, x1):
    return _skin(name, [[(x, y, z) for y, z in pts_yz] for x in (x0, x1)])


def prism_xz(name, pts_xz, y0, y1):
    return _skin(name, [[(x, y, z) for x, z in pts_xz] for y in (y0, y1)])


def outline(w, h, r_bot, r_top, d=0.0, segs=16):
    """Rounded-rectangle outline, x centred, y from 0 to h, inset by d. Corner centres stay put while r > d."""
    pts, hw = [], w / 2 - d
    for sx, top, r, a0 in ((1, 0, r_bot, -90), (1, 1, r_top, 0), (-1, 1, r_top, 90), (-1, 0, r_bot, 180)):
        rr = max(r - d, 0.05)
        cx, cy = sx * (hw - rr), (h - d - rr) if top else (d + rr)
        for i in range(segs + 1):
            a = math.radians(a0 + 90 * i / segs)
            pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts


def stadium(cx, cz, length, height, off=0.0, segs=12):
    """Stadium outline in the xz plane, long along x, grown by off."""
    r, e, pts = height / 2 + off, (length - height) / 2, []
    for sx, a0 in ((1, -90), (-1, 90)):
        for i in range(segs + 1):
            t = math.radians(a0 + 180 * i / segs)
            pts.append((cx + sx * e + r * math.cos(t), cz + r * math.sin(t)))
    return pts


def _edge_steps(spec):
    """(offset, dz) pairs from the face toward the wall for an edge: None, ("fillet", r) or ("chamfer", c)."""
    if spec is None:
        return [(0.0, 0.0)]
    kind, s = spec
    if kind == "chamfer":
        return [(s, 0.0), (0.0, s)]
    n = 6
    return [(s * (1 - math.sin(math.pi / 2 * i / n)), s * (1 - math.cos(math.pi / 2 * i / n))) for i in range(n + 1)]


def slab(name, w, h, z0, z1, r_bot, r_top, lo=None, hi=None, inset=0.0, segs=16):
    """The wallet's rounded-rectangle outline extruded from z0 to z1, with a fillet or chamfer on either face edge."""
    rings = [(z0 + dz, off) for off, dz in _edge_steps(lo)]
    rings += [(z1 - dz, off) for off, dz in reversed(_edge_steps(hi))]
    return _skin(name, [[(x, y, z) for x, y in outline(w, h, r_bot, r_top, inset + off, segs)] for z, off in rings])


def revolve(name, cx, cy, profile, segs=64):
    """Solid of revolution about the z axis through (cx, cy); profile is [(rho, z)], rho = 0 marks a pole."""
    pole0 = profile[0] if profile[0][0] == 0 else None
    pole1 = profile[-1] if profile[-1][0] == 0 else None
    body = profile[(1 if pole0 else 0):len(profile) - (1 if pole1 else 0)]
    rings = [[(cx + r * math.cos(2 * math.pi * i / segs), cy + r * math.sin(2 * math.pi * i / segs), z)
              for i in range(segs)] for r, z in body]
    return _skin(name, rings, (cx, cy, pole0[1]) if pole0 else None, (cx, cy, pole1[1]) if pole1 else None)


def cap_cutter(name, cx, cy, z_face, d, depth, segs=96):
    """Cutter for a spherical dish of diameter d and centre depth `depth` below the face z_face."""
    R = ((d / 2) ** 2 + depth ** 2) / (2 * depth)
    rmax = d / 2 + 0.3
    prof = [(0.0, z_face - depth)]
    prof += [(rmax * i / 24, z_face - depth + R - math.sqrt(R * R - (rmax * i / 24) ** 2)) for i in range(1, 25)]
    prof += [(rmax, z_face + 1.0), (0.0, z_face + 1.0)]
    return revolve(name, cx, cy, prof, segs)


# ---------------------------------------------------------------- editing --
def _apply(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    old = ob.data
    ob.modifiers.clear()
    ob.data = me
    me.name = ob.name
    if old.users == 0:
        bpy.data.meshes.remove(old)


def combine(target, tools, op):
    """Apply a Manifold boolean of each tool to target (DIFFERENCE, UNION or INTERSECT); the tools are deleted."""
    tools = list(tools) if isinstance(tools, (list, tuple)) else [tools]
    for tool in tools:
        mod = target.modifiers.new("bool", 'BOOLEAN')
        mod.operation, mod.solver, mod.object = op, 'MANIFOLD', tool
        _apply(target)
    for tool in tools:
        delete(tool)
    return target


def copy(obj, name):
    me = obj.data.copy()
    me.name = name
    ob = bpy.data.objects.new(name, me)
    ob.matrix_world = obj.matrix_world.copy()
    _coll().objects.link(ob)
    return ob


def place(obj, dx=0.0, dy=0.0, dz=0.0, rot_z=0.0, pivot=(0.0, 0.0)):
    """Turn rot_z degrees about the z axis through pivot, then move; composes with the current placement."""
    px, py = pivot
    m = (Matrix.Translation((dx + px, dy + py, dz)) @ Matrix.Rotation(math.radians(rot_z), 4, 'Z')
         @ Matrix.Translation((-px, -py, 0.0)))
    obj.matrix_world = m @ obj.matrix_world
    return obj


def transform(obj, matrix):
    obj.matrix_world = matrix @ obj.matrix_world
    return obj


def bake(obj):
    """Move the placement into the mesh, leaving an identity matrix."""
    obj.data.transform(obj.matrix_world)
    obj.matrix_world = Matrix.Identity(4)
    return obj


# ------------------------------------------------------------ measurement --
def _bmesh(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.transform(obj.matrix_world)
    return bm


def verts(obj):
    """World-space vertex coordinates as an (n, 3) array."""
    n = len(obj.data.vertices)
    co = np.empty(n * 3, dtype=np.float64)
    obj.data.vertices.foreach_get("co", co)
    mw = np.array(obj.matrix_world)
    return co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]


def volume(obj):
    bm = _bmesh(obj)
    v = bm.calc_volume(signed=True)
    bm.free()
    return v


def bounds(obj):
    v = verts(obj)
    if not len(v):
        return (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)
    return tuple(float(x) for x in v.min(axis=0)), tuple(float(x) for x in v.max(axis=0))


def _aabb_meet(a, b, pad=1e-6):
    (a0, a1), (b0, b1) = bounds(a), bounds(b)
    return all(a0[i] < b1[i] - pad and b0[i] < a1[i] - pad for i in range(3))


def overlap(a, b):
    """Volume shared by a and b (0 when their boxes miss)."""
    if not _aabb_meet(a, b):
        return 0.0
    ca = copy(a, "_ovl_a")
    combine(ca, [copy(b, "_ovl_b")], "INTERSECT")
    v = volume(ca)
    delete(ca)
    return max(v, 0.0)


def is_solid(obj):
    bm = _bmesh(obj)
    try:
        if not bm.faces:
            return False, "no faces"
        if any(not v.link_faces for v in bm.verts):
            return False, "loose vertices"
        if any(not e.link_faces for e in bm.edges):
            return False, "loose edges"
        bad = sum(1 for e in bm.edges if not e.is_manifold)
        if bad:
            return False, f"{bad} non-manifold edges"
        flipped = sum(1 for e in bm.edges if not e.is_contiguous)
        if flipped:
            return False, f"{flipped} edges between flipped faces"
        v = bm.calc_volume(signed=True)
        return v > 0, f"closed, volume {v:.2f} mm3"
    finally:
        bm.free()


def bvh(obj):
    bm = _bmesh(obj)
    tree = BVHTree.FromBMesh(bm)
    bm.free()
    return tree


def ray(obj, origin, direction, tree=None):
    """Distance to the first hit, or None."""
    hit = (tree or bvh(obj)).ray_cast(Vector(origin), Vector(direction).normalized())
    return hit[3]


def min_gap(a, b):
    """Smallest distance between the surfaces of a and b, sampled at vertices, edge midpoints and face centres."""
    best = math.inf
    for src, dst in ((a, b), (b, a)):
        bm = _bmesh(src)
        tree = bvh(dst)
        pts = [v.co for v in bm.verts] + [f.calc_center_median() for f in bm.faces]
        pts += [(e.verts[0].co + e.verts[1].co) / 2 for e in bm.edges]
        for p in pts:
            hit = tree.find_nearest(p)
            if hit[0] is not None and hit[3] < best:
                best = hit[3]
        bm.free()
    return best


def min_wall(obj, samples=4000, seed=1, skip=None, facing=None):
    """Thinnest wall: rays cast inward from random surface points; the smallest first hit beyond 1e-4.

    skip(point) drops a sample. facing, a cosine such as -0.8, counts a hit only on a face that opposes
    the start face at least that squarely: a chamfer or fillet meeting a wall at its edge is not a wall.
    """
    bm = _bmesh(obj)
    tree = BVHTree.FromBMesh(bm)
    tris = [(lt[0].vert.co.copy(), lt[1].vert.co.copy(), lt[2].vert.co.copy(), lt[0].face.normal.copy())
            for lt in bm.calc_loop_triangles()]
    bm.free()
    weights = [(b - a).cross(c - a).length for a, b, c, _ in tris]
    rng, best = random.Random(seed), math.inf
    for a, b, c, n in rng.choices(tris, weights=weights, k=samples):
        u, v = rng.random(), rng.random()
        if u + v > 1:
            u, v = 1 - u, 1 - v
        start = a + (b - a) * u + (c - a) * v - n * 1e-4
        if skip is not None and skip(start):
            continue
        hit = tree.ray_cast(start, -n)
        if hit[0] is not None and facing is not None and hit[1].dot(n) > facing:
            continue
        if hit[0] is not None and hit[3] + 1e-4 < best:
            best = hit[3] + 1e-4
    return best


# --------------------------------------------------------------- STL I/O --
def _select_only(obj):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def export_stl(obj, path):
    _select_only(obj)
    bpy.ops.wm.stl_export(filepath=path, export_selected_objects=True, ascii_format=False, apply_modifiers=True)


def import_stl(path, name):
    before = set(bpy.data.objects)
    bpy.ops.wm.stl_import(filepath=path)
    ob = next(o for o in bpy.data.objects if o not in before)
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    _coll().objects.link(ob)
    ob.name = ob.data.name = name
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    bm.to_mesh(ob.data)
    bm.free()
    return ob
