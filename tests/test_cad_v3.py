#!/usr/bin/env python3
"""
MONO v3 - Blender CAD test suite
================================
Builds the v3 pop-out wallet in Blender from its one parameter block and checks
it the way a printer and an assembler would: the numbers add up, every part is a
closed solid, nothing clashes, the carriage sweeps its travel, the catch holds
and lets go, the print files are current, and the parameter block really drives
the geometry.

    python tests/test_cad_v3.py                     # every section
    python tests/test_cad_v3.py --only front,frame  # some sections
    python tests/test_cad_v3.py --regen             # also prove the parameter block is live

Plain python re-launches this file inside Blender 5.1 (set BLENDER if Blender is
not in its default place). Every geometric number is measured off a mesh.
"""
import inspect
import os
import sys
import tempfile
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "cad", "blender"))

try:
    import bpy  # noqa: F401
except ImportError:
    import v3_launch
    v3_launch.relaunch(os.path.abspath(__file__), sys.argv[1:])

import math  # noqa: E402,F401  (used by later sections)
from dataclasses import replace  # noqa: E402,F401

ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
STL_V3 = os.path.join(ROOT, "cad", "stl_v3")
IMAGES = os.path.join(ROOT, "docs", "images")
BLEND = os.path.join(ROOT, "cad", "blender", "mono_v3.blend")
TMP = tempfile.mkdtemp(prefix="mono_v3_")
ORDER = "selftest params kernel components front frame carriage catch outputs regen notes".split()
MODEL_SECTIONS = ORDER[ORDER.index("components"):]

G = v3_checks = mono_v3 = None          # imported just before the first section that needs them
PASS = FAIL = 0
FAILURES, NOTES = [], []
_MODEL = None


def check(cond, msg):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"    PASS  {msg}")
    else:
        FAIL += 1
        FAILURES.append(msg)
        print(f"    FAIL  {msg}")
    return bool(cond)


def note(msg):
    NOTES.append(msg)
    print(f"    NOTE  {msg}")


def section(title):
    print(f"\n  == {title} ==")


def expect(checks, names):
    """Each named check must be present in `checks` and pass."""
    by_name = {c.name: c for c in checks}
    for name in names:
        c = by_name.get(name)
        check(c is not None and c.ok, f"{name} - {c.measured if c else 'MISSING from the mock-up'}")


def model():
    """The default model, built once per run."""
    global _MODEL, G, v3_checks, mono_v3
    if _MODEL is None:
        import v3_mesh as g, v3_checks as c, mono_v3 as mv
        G, v3_checks, mono_v3 = g, c, mv
        _MODEL = mono_v3.build()
    return _MODEL


# ==========================================================================
def sec_selftest():
    section("The suite can fail")
    check(False, "selftest: a failing check fails the suite")


def sec_params():
    section("The parameter block adds up")
    from v3_params import Params, layout
    import v3_mechanism as mech
    p, L = Params(), layout()
    near = lambda a, b, t=0.006: abs(a - b) <= t
    check(near(L.T, 13.06) and near(L.bay, 5.00), f"stack 1.2 + 5.06 + 0.6 + {L.bay:.2f} + 1.2 = {L.T:.2f}")
    check(near(L.W, 65.08) and near(L.L, 105.40), f"footprint {L.W:.2f} x {L.L:.2f}")
    check(near(L.pocket_w, 54.68) and near(L.pocket_d, 5.06), "pocket 54.68 x 5.06 (0.35 a side, 0.5 slack)")
    check([round(y, 2) for y in L.card_y0] == [5.30, 7.80, 10.30, 12.80, 15.30, 17.80], "six steps, 2.5 apart")
    check(near(L.L - L.card_tops_home[-1], 2.00), "closed: the back card sits 2.0 below the rim")
    check(near(L.travel - p.recess, 26.0) and near(L.travel - p.recess - 5 * p.step, 13.5), "open: back card shows 26.0, front 13.5")
    one, two = 6 * p.card_t + p.emboss, 6 * p.card_t + 2 * p.emboss
    check(one <= L.pocket_d < two, f"one embossed card fits ({one:.2f}), two do not ({two:.2f})")
    check(all(near(a, b) for a, b in zip((L.screws[0][0], L.screws[0][1], L.screws[2][1]), (29.14, 8.00, 100.30))),
          "screws at (+-29.14, 8.00) and (+-29.14, 100.30)")
    check(near(L.screw_bite, 5.14) and L.front_skin_over_pilot >= 0.9, "M2x12 bites 5.14; >= 0.9 of front skin over the pilot")
    check(L.csk_edge_gap >= p.fillet + p.min_skin - 1e-6, f"countersinks {L.csk_edge_gap:.2f} from the edge")
    s = mech.spring(L, p)
    check(s.od <= 2.0 and s.shear_mpa(s.force(L.hooks[1] - L.ear_home[1])) <= 0.45 * s.sut_mpa, "spring fits and is not overstressed")
    check(4.5 <= mech.pair_force(L, p, "home") <= 5.5 and 2.2 <= mech.pair_force(L, p, "top") <= 2.8, "pair ~5 N home, ~2.5 N top")
    span = mech.pair_force(L, p, "home", 0) - mech.pair_force(L, p, "home", 2)
    check(0.25 <= span <= 0.45, f"the three notches span {span:.2f} N of preload")
    check(mech.wire_force_needed(L, p) <= p.wire_pull / 1.3, "0.1 mm wire releases the catch with margin >= 1.3")
    check(mech.wire_strain(L, p) <= 0.030 and mech.wire_strain(L, p, True) <= 0.035, "wire strain <= 3.0 % to release, <= 3.5 % full swing")
    check(p.return_n >= 0.27, "return spring resets the cold wire (>= 0.27 N)")
    w6, top = mech.stack_weight(p, 6), mech.pair_force(L, p, "top")
    check(1.5 * w6 <= mech.nub_friction(L, p) <= 0.3 * top, "nub friction holds six cards upside down and does not stall the rise")
    check(0.30 <= mech.rise_time(L, p, 6) <= 0.60, "six cards rise in 0.3-0.6 s")
    check(all(0.25 <= mech.rise_time(L, p, n) <= 0.60 for n in range(7)), "0 to 6 cards all rise in 0.25-0.6 s")
    check(mech.lever_root_stress(L, p) <= 40.0, "lever arm survives a blocked 3 N pull")
    xo = (L.boxes["xiao"][0], L.boxes["xiao"][1], L.boxes["xiao"][3], 40.0)
    check(not any(b[0] < xo[1] and b[1] > xo[0] and b[2] < xo[3] and b[3] > xo[2] for k, b in L.boxes.items() if k != "xiao"),
          "nothing sits over the XIAO's antenna end")
    check(p.card_w / 2 - 15.82 - abs(L.magnet_rel[0]) >= 6.0, "magnet >= 6 mm from any magstripe track")


def open_box(name):
    """A 10 mm cube with one face deleted: not a solid."""
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=10.0)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[0]], context="FACES_ONLY")
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.data.collections["MONO_v3"].objects.link(ob)
    return ob


def sec_kernel():
    section("Geometry kernel")
    import v3_mesh as G
    G.reset()
    a = G.box("k_a", 0, 10, 0, 10, 0, 10)
    check(abs(G.volume(a) - 1000) < 1e-6 and G.bounds(a) == ((0, 0, 0), (10, 10, 10)), "box volume and bounds")
    s = G.slab("k_slab", 65.08, 105.4, 0, 13.06, 7.5, 3.0, lo=("fillet", 0.8), hi=("fillet", 0.8))
    (x0, y0, z0), (x1, y1, z1) = G.bounds(s)
    check(G.is_solid(s)[0] and abs(x1 - 32.54) < 1e-3 and abs(y1 - 105.4) < 1e-3 and abs(z1 - 13.06) < 1e-3, "rounded slab: closed, exact outline")
    check(abs(G.volume(G.cyl("k_c", 0, 0, 5, 0, 10)) / (math.pi * 250) - 1) < 0.003, "cylinder volume within 0.3 %")
    check(abs(G.overlap(a, G.box("k_d", 5, 15, 0, 10, 0, 10)) - 500) < 1e-3, "half-shifted cubes overlap by 500")
    check(G.overlap(a, G.box("k_t", 10, 20, 0, 10, 0, 10)) <= G.EPS, "touching cubes do not overlap")
    h = G.combine(G.box("k_h", 0, 10, 0, 10, 0, 10), [G.box("k_v", 1, 9, 1, 9, 1, 9)], "DIFFERENCE")
    check(abs(G.volume(h) - 488) < 1e-3 and abs(G.min_wall(h) - 1.0) < 0.02, "hollow cube: volume 488, wall 1.0")
    check(abs(G.ray(a, (5, 5, 20), (0, 0, -1)) - 10) < 1e-6, "ray meets the top face at 10")
    check(abs(G.min_gap(a, G.box("k_g", 12, 14, 0, 10, 0, 10)) - 2.0) < 1e-3, "gap between boxes is 2.0")
    path = os.path.join(TMP, "k_rt.stl"); G.export_stl(h, path)
    check(abs(G.volume(G.import_stl(path, "k_rt")) - 488) < 1e-3, "STL round trip keeps the volume")
    check(not G.is_solid(open_box("k_open"))[0], "a box with one face deleted is not a solid")


COMPONENTS = ["xiao", "usbc", "r502", "lipo", "buzzer", "led", "reed", "magnet", "pin", "wire", "ret_spring",
              "spring_l", "spring_r", "foam_l", "foam_r", "foam_xiao", "foam_lipo",
              "screw_1", "screw_2", "screw_3", "screw_4"] + [f"card_{k}" for k in range(6)]


def sec_components(m):
    section("Bought parts and cards")
    check(sorted(m.comps) == sorted(COMPONENTS), "every component envelope is built")
    for name in ("xiao", "lipo", "buzzer", "reed"):
        b = m.L.boxes[name]; (x0, y0, z0), (x1, y1, z1) = G.bounds(m.comps[name])
        check(max(abs(x0 - b[0]), abs(x1 - b[1]), abs(y0 - b[2]), abs(y1 - b[3]), abs(z0 - b[4]), abs(z1 - b[5])) < 1e-3, f"{name} sits at its layout box")
    expect(v3_checks.components(m), ["no two components overlap", "R502 is 22.0 x 5.5", "cards are 53.98 x 85.60 x 0.76",
           "cards sit 2.0 below the rim when closed", "cards show 26.0 and 13.5 when open", "screws are M2 x 12 countersunk"])


FRONT = ["front shell is a closed solid", "bay parts clear the front shell", "R502 lip covers 0.50 of the ring",
         "sensor face sits 0.60 below the face", "dish follows its cap", "pinhole light path is clear",
         "USB-C plug engages >= 5.0", "buzzer duct opens through the bottom slots",
         "front face opens only for the sensor and the light", "pilot holes keep >= 0.9 of front skin",
         "skin >= 0.6 everywhere but the sensor lip", "perimeter wall >= 1.2"]


def sec_front(m):
    section("Front shell")
    expect(v3_checks.front(m), FRONT)
    check(abs(v3_checks.usb_engagement(m) - 5.65) <= 0.05, "the plug enters the receptacle 5.65 mm")
    (_, _, z0), (_, _, z1) = G.bounds(m.parts["front"])
    check(abs(z0 - 6.06) < 1e-3 and abs(z1 - 13.06) < 1e-3, "front shell spans z 6.06-13.06, lap lip included")



FRAME = ["frame and back plate are closed solids", "pocket is 54.68 wide and 5.06 deep", "rails start at 45.80",
         "shoulders stop the ears and pass the spring", "three anchor notches 0.5 deep", "septum window is 2.2 x 1.6",
         "nub fingers are free, webbed for printing, and press 0.15", "screw heads sit flush (0-0.15 below)",
         "screws clear the frame", "screws bite >= 3.0 into the bosses", "laps hold the shells within 0.15",
         "mouth and rail ends are chamfered", "the three shells stack without overlap", "skin >= 0.6 everywhere",
         "channel outer wall >= 1.2 between the laps (>= 1.0 behind the notches)"]


def sec_frame(m):
    section("Card frame and back plate")
    expect(v3_checks.frame(m), FRAME)
    check(abs(v3_checks.pocket_depth(m, 0.0, 60.0) - 5.06) <= 0.02, "measured pocket depth 5.06")


CARRIAGE = ["carriage and anchors are closed solids", "six ledges at 3.5 + 2.5 k", "carriage sweeps 28 mm clear of the shells",
            "ears land on the foam at the top", "cards ride clear except the nub fingers", "open cards show 26.0 and 13.5",
            "cards stay >= 1.0 from greased faces", "springs stay clear at every position",
            "spring lengths 79.25 at home and 51.25 at the top", "anchor teeth keep >= 0.3 engagement",
            "the left anchor is the right one turned over", "magnet sits over the reed at home",
            "magnet is >= 20 from the reed when open"]


def sec_carriage(m):
    section("Carriage, springs and the pop")
    expect(v3_checks.carriage(m), CARRIAGE)

CATCH = ["lever is a closed solid", "locked: pin overlaps the ledge by 0.60", "undercut measures 7.0 deg",
         "resting: pin clears the ledge top by 0.30", "released: carriage rises clear of the pin",
         "closing ramp measures 35 deg and pushes the pin 0.60", "lever swing clears every part",
         "stops meet the arm at lock and at release", "wire runs straight, >= 1.0 from everything",
         "septum window clears the pin by >= 0.1", "side knock: catch holds >= 3000 g",
         "top-first drop: the cards press the catch harder than the lever can swing",
         "bottom-first drop swings the lever toward lock", "return spring path is clear"]


def sec_catch(m):
    section("The catch")
    expect(v3_checks.catch(m), CATCH)

def _area(ob):
    return sum(pg.area for pg in ob.data.polygons)


def same_part(a_path, b_path):
    """True if two STLs are the same part. Bytes first; failing that, volume, area and bounds within 1e-4, because
    the boolean engine may differ in the last float bit between machines while the part is identical."""
    import hashlib

    def sha(path):
        with open(path, "rb") as fh:
            return hashlib.sha256(fh.read()).hexdigest()
    if sha(a_path) == sha(b_path):
        return True, "byte-identical"
    a, b = G.import_stl(a_path, "_same_a"), G.import_stl(b_path, "_same_b")
    va, vb, aa, ab = G.volume(a), G.volume(b), _area(a), _area(b)
    (la, ha), (lb, hb) = G.bounds(a), G.bounds(b)
    G.delete(a)
    G.delete(b)
    same = (abs(va - vb) <= 1e-4 * abs(va) and abs(aa - ab) <= 1e-4 * aa
            and all(abs(x - y) <= 1e-3 for x, y in zip(la + ha, lb + hb)))
    return same, ("same geometry (last-bit float differences only)" if same else
                  f"volume {va:.3f} vs {vb:.3f} mm3, area {aa:.2f} vs {ab:.2f} mm2")


def bed_area(path):
    """Area of the faces lying flat on z 0 (within 1e-4: boolean-made vertices carry float32 noise of a few 1e-6)."""
    ob = G.import_stl(path, "_bed")
    me = ob.data
    a = sum(pg.area for pg in me.polygons if all(abs(me.vertices[i].co.z) < 1e-4 for i in pg.vertices))
    G.delete(ob)
    return a


def pixel_spread(img):
    """How far apart the darkest and brightest 1 % of an image's pixels are, in luminance (0 is blank)."""
    import numpy as np
    px = np.array(img.pixels[:], dtype=np.float32).reshape(-1, 4)
    lum = 0.2126 * px[:, 0] + 0.7152 * px[:, 1] + 0.0722 * px[:, 2]
    return float(np.percentile(lum, 99) - np.percentile(lum, 1))


def stack_thickness(m):
    """The z extent of the three shells assembled."""
    shells = [G.bounds(m.parts[n]) for n in ("front", "frame", "back")]
    return max(b[1][2] for b in shells) - min(b[0][2] for b in shells)


def sec_outputs(m):
    section("Print files")
    files = sorted(f for f in os.listdir(STL_V3) if f.endswith(".stl")) if os.path.isdir(STL_V3) else []
    check(files == sorted(mono_v3.STL_NAMES), f"cad/stl_v3 holds the six print files (found {files})")
    fresh = dict(zip(mono_v3.STL_NAMES, mono_v3.export_stls(m, TMP)))
    for f in mono_v3.STL_NAMES:
        ok, how = same_part(fresh[f], os.path.join(STL_V3, f))
        check(ok, f"{f} matches a fresh build ({how})")
        mesh = G.import_stl(os.path.join(STL_V3, f), "o_" + f)
        check(G.is_solid(mesh)[0] and abs(G.bounds(mesh)[0][2]) < 1e-6, f"{f}: closed solid, flat on the bed")
        G.delete(mesh)
    area = bed_area(os.path.join(STL_V3, "V3_1_front_shell.stl"))
    check(area >= 5000, f"front shell prints front face down ({area:.0f} mm2 on the bed)")
    for f in ("v3_closed.png", "v3_open.png", "v3_exploded.png"):
        path = os.path.join(IMAGES, f)
        img = bpy.data.images.load(path) if os.path.exists(path) else None
        size, spread = (tuple(img.size), pixel_spread(img)) if img is not None else ((0, 0), 0.0)
        check(img is not None and size == (1600, 1200) and spread > 0.05,
              f"{f}: 1600 x 1200 and not blank (size {size}, spread {spread:.2f})")
    names = set()
    if os.path.exists(BLEND):
        with bpy.data.libraries.load(BLEND) as (src, _):
            names = set(src.objects)
    check({"front", "frame", "back", "carriage", "lever", "r502"} <= names, "mono_v3.blend holds the assembly")
    states = {}
    if os.path.exists(BLEND):                # link the saved scene to read its Outliner state, then drop it
        with bpy.data.libraries.load(BLEND, link=True) as (src, dst):
            dst.scenes = src.scenes[:1]
        sc = dst.scenes[0]
        states = {c.name: (c.exclude, c.collection.hide_viewport) for c in sc.view_layers[0].layer_collection.children}
        bpy.data.libraries.remove(sc.library)
    check(set(states) == {"MONO_v3", "MONO_v3_studio", "Open", "Exploded"}
          and states["MONO_v3"] == (False, False) and states["Open"] == (True, False)
          and states.get("Exploded") == (True, False),
          f"mono_v3.blend opens closed, with Open and Exploded one Outliner checkbox away ({states})")
    hw = open(os.path.join(ROOT, "docs", "HARDWARE.md"), encoding="utf-8").read()
    check(all(f in hw for f in mono_v3.STL_NAMES), "HARDWARE.md names every v3 print file")
    check("D1" in hw and "D3" in hw and "M2 x 12 countersunk" in hw.replace("×", "x"),
          "HARDWARE.md gives the v3 pins and screws")
    # Final review: the builder needs the numbers the model assumes, read from the model so the notes stay live.
    import v3_mechanism as mech
    p, L = m.p, m.L
    s = mech.spring(L, p)
    at_200g = s.free_len + (0.2 * mech.GRAVITY - s.ti) / s.k
    check(all(t in hw for t in (f"{s.n_coils} coils", f"{s.k:.4f} N/mm", f"{s.free_len:.1f} mm", f"{s.ti:g} N",
                                f"{mech.spring_length(L, 'home'):.2f} mm", f"{mech.spring_length(L, 'top'):.2f} mm",
                                f"{at_200g:.0f} mm", "wear part")),
          f"HARDWARE.md specifies the lift springs the model assumes ({s.n_coils} coils, {s.k:.4f} N/mm)")
    lo, hi = 80, 135                       # the grease band HARDWARE.md quotes
    rises = [mech.rise_time(L, replace(p, grease_pa_s=g), n) for g in (lo, hi) for n in (0, 6)]
    check(f"{p.grease_pa_s:g} Pa·s" in hw and f"{lo} to {hi} Pa·s" in hw and min(rises) >= 0.25 and max(rises) <= 0.6,
          f"HARDWARE.md gives the grease the rise time assumes (rise {min(rises):.2f}-{max(rises):.2f} s over its band)")
    slack = 0.035 * L.wire_len - (p.engage + p.rel_clr) * p.lever_ratio
    check(f"{slack:.1f} mm of slack" in hw, f"HARDWARE.md says the wire may lose at most {slack:.1f} mm to slack")
    check(hw.count("10 Ω") >= 2, "HARDWARE.md limits the wire's current with a series resistor")
    check("shake it upside down" in hw and f"nub_interference` ({p.nub_interference:g} mm)" in hw,
          "HARDWARE.md has the builder shake-test the card retention")


def sec_notes(m):
    section("What the parameter block still assumes")
    note(f"R502_T = {m.p.r502_t} mm is unverified (5.0 in most listings, 6.0 in one). Measure yours; the regen proves"
         " 5.0-6.0 fit.")
    note(f"XIAO height {m.p.xiao_t} mm (PCB {m.p.pcb_t}) is from a typical XIAO, not a drawing. Measure before printing"
         " the front shell.")
    note("The 403040 LiPo envelope is 30.5 x 42 x 4.2 (PCM included); pouches vary by +-1 mm.")
    note("Spring rate, grease grade and nub friction are predictions: tune them on the first print (HARDWARE.md).")


def sec_regen():
    section("Is the parameter block live?")
    from v3_params import Params
    base = mono_v3.build()
    d6, t6 = v3_checks.pocket_depth(base, 0, 60), stack_thickness(base)
    m7 = mono_v3.build(replace(Params(), n_cards=7))
    d7, t7 = v3_checks.pocket_depth(m7, 0, 60), stack_thickness(m7)
    check(abs(d7 - d6 - 0.76) <= 0.02 and abs(t7 - t6 - 0.76) <= 0.02,
          f"a seventh card deepens the pocket and the wallet by 0.76 (pocket {d7 - d6:+.3f}, wallet {t7 - t6:+.3f})")
    t = stack_thickness(mono_v3.build(replace(Params(), r502_t=6.0)))
    check(abs(t - 13.56) <= 0.02, f"a 6.0 mm R502 grows the wallet to 13.56 ({t:.3f})")
    for label, var in (("R502 6.0 tall", dict(r502_t=6.0)), ("R502 5.0 tall", dict(r502_t=5.0)),
                       ("XIAO 4.3 tall", dict(xiao_t=4.3)), ("FIT 0.30", dict(fit=0.30))):
        bad = [c.name for c in v3_checks.run(mono_v3.build(replace(Params(), **var))) if not c.ok]
        check(not bad, f"{label}: every fit check passes" + (f" - failed: {bad}" if bad else ""))

# ==========================================================================
def main():
    only = ARGV[ARGV.index("--only") + 1].split(",") if "--only" in ARGV else None
    print("\n================ MONO v3 CAD - Blender geometry checks ================")
    for name in only or []:
        if name not in ORDER:
            check(False, f"--only names an unknown section: {name}")
    for name in ORDER:
        if only is not None and name not in only:
            continue
        if name == "selftest" and only is None:
            continue
        if name == "regen" and "--regen" not in ARGV:
            continue
        fn = globals().get("sec_" + name)
        if fn is None:
            if only is not None:
                check(False, f"section {name} is not written yet")
            continue
        try:
            if name in MODEL_SECTIONS:
                m = model()
                fn(m) if inspect.signature(fn).parameters else fn()
            else:
                fn()
        except Exception as exc:  # one broken section must not hide the others
            traceback.print_exc()
            check(False, f"section {name} crashed: {type(exc).__name__}: {exc}")

    print("\n" + "-" * 70)
    print(f"  {PASS} passed, {FAIL} failed, {len(NOTES)} notes")
    if FAILURES:
        print("\n  Failures:")
        for f in FAILURES:
            print(f"    - {f}")
    print()
    sys.stdout.flush()
    return 1 if FAIL else 0


sys.exit(main())
