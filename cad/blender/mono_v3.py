"""MONO v3 - build the pop-out wallet from its parameter block, pose it and export it.

    python cad/blender/mono_v3.py --checks          # build and print the mock-up report
    python cad/blender/mono_v3.py --stl cad/stl_v3  # write the six print files
    python cad/blender/mono_v3.py --render docs/images --blend cad/blender/mono_v3.blend

Plain python re-launches this file inside Blender 5.1 (see v3_launch).
"""
import math
import os
import sys
from collections import namedtuple

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from v3_params import Params, layout  # noqa: E402

try:
    import bpy  # noqa: F401
    from mathutils import Matrix
    import v3_components
    import v3_parts
    import v3_mesh as G
except ImportError:          # plain Python: only the command line works, by re-launching under Blender
    bpy = None

Model = namedtuple("Model", "p L parts comps")
MOVES_WITH_CARRIAGE = ("carriage", "magnet")
STL_NAMES = ["V3_1_front_shell.stl", "V3_2_card_frame.stl", "V3_3_back_plate.stl", "V3_4_carriage.stl",
             "V3_5_lever.stl", "V3_6_anchor_x2.stl"]
PRINT_PARTS = ("front", "frame", "back", "carriage", "lever", "anchor_r")   # print the right anchor twice
FACE_DOWN = ("front", "frame")       # turned 180 deg about y: the front face, and the septum, on the bed
TURNS_WITH_LEVER = ("lever", "pin")


def build(p=Params()):
    """Every printed part and component envelope, closed and locked."""
    G.reset()
    L = layout(p)
    parts = {}
    comps = v3_components.build(L, p)
    parts["front"] = v3_parts.front_shell(L, p)
    parts["frame"] = v3_parts.frame(L, p)
    parts["back"] = v3_parts.back_plate(L, p)
    parts["carriage"] = v3_parts.carriage(L, p)
    parts["anchor_r"] = v3_parts.anchor(L, p, 1)
    parts["anchor_l"] = v3_parts.anchor(L, p, -1)
    parts["lever"] = v3_parts.lever(L, p)
    return Model(p, L, parts, comps)


def _get(m, name):
    return m.parts.get(name) or m.comps.get(name)


def pose(m, carriage_dy=0.0, lever_deg=0.0):
    """Carriage, cards and magnet raised by carriage_dy; lever and pin turned lever_deg about the pivot."""
    move = Matrix.Translation((0.0, carriage_dy, 0.0))
    for name in MOVES_WITH_CARRIAGE + tuple(f"card_{k}" for k in range(m.p.n_cards)):
        ob = _get(m, name)
        if ob is not None:
            ob.matrix_world = move
    px, py = m.L.pivot
    turn = (Matrix.Translation((px, py, 0.0)) @ Matrix.Rotation(math.radians(lever_deg), 4, 'Z')
            @ Matrix.Translation((-px, -py, 0.0)))
    for name in TURNS_WITH_LEVER:
        ob = _get(m, name)
        if ob is not None:
            ob.matrix_world = turn
    v3_components.moving_parts(m.comps, m.L, m.p, carriage_dy, lever_deg)


def export_stls(m, out_dir):
    """The six print files, each in print orientation with its lowest point at z 0. Returns their paths."""
    os.makedirs(out_dir, exist_ok=True)
    pose(m, 0.0, 0.0)
    paths = []
    for name, fname in zip(PRINT_PARTS, STL_NAMES):
        ob = G.copy(m.parts[name], "_print")
        if name in FACE_DOWN:
            G.transform(ob, Matrix.Rotation(math.pi, 4, 'Y'))
        G.transform(ob, Matrix.Translation((0.0, 0.0, -G.bounds(ob)[0][2])))
        G.bake(ob)
        path = os.path.join(out_dir, fname)
        G.export_stl(ob, path)
        G.delete(ob)
        paths.append(path)
    return paths


def main(argv):
    """--stl DIR writes the print files, --checks prints the mock-up report (exit 1 on any failure), --render DIR
    writes the three renders and --blend PATH saves the scene."""
    def arg(flag):
        return argv[argv.index(flag) + 1] if flag in argv else None
    m, rc = build(), 0
    if arg("--stl"):
        for path in export_stls(m, os.path.abspath(arg("--stl"))):
            print("wrote", path)
    if "--checks" in argv:
        import v3_checks
        checks = v3_checks.run(m)
        for c in checks:
            print(f"  {'PASS' if c.ok else 'FAIL'}  [{c.group}] {c.name} - {c.measured}")
        bad = sum(not c.ok for c in checks)
        print()
        print(f"  {len(checks) - bad} passed, {bad} failed")
        rc = 1 if bad else 0
    if arg("--render") or arg("--blend"):
        import v3_scene
        if arg("--render"):
            for path in v3_scene.render_all(m, os.path.abspath(arg("--render"))):
                print("rendered", path)
        if arg("--blend"):
            v3_scene.save_blend(m, os.path.abspath(arg("--blend")))
            print("saved", os.path.abspath(arg("--blend")))
    return rc


if __name__ == "__main__":
    if bpy is None:
        import v3_launch
        v3_launch.relaunch(os.path.abspath(__file__), sys.argv[1:])
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    code = main(args)
    if "--render" in args or "--blend" in args:
        # Some OpenGL drivers (Intel's ig11icd64.dll here) crash in Blender's GPU teardown at exit, after every
        # file is written and closed: leave without that teardown.
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(code)
    sys.exit(code)
