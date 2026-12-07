"""MONO v3 - the digital mock-up: named pass/fail checks, each measured off the meshes.

Every group returns a list of Check(group, name, ok, measured). Names carry the
numbers the default parameter block gives, so a variant's report reads true too.
"""
import itertools
import math
from collections import namedtuple

from mathutils import Vector

import v3_mesh as G
import v3_parts

Check = namedtuple("Check", "group name ok measured")


def _p(a, b):
    return frozenset((a, b))


# pairs that are meant to touch or press: everything else must clear
DESIGNED_CONTACTS = {
    _p("xiao", "usbc"), _p("xiao", "foam_xiao"), _p("lipo", "foam_lipo"),
    _p("pin", "lever"), _p("wire", "lever"), _p("wire", "front"),
    _p("ret_spring", "lever"), _p("ret_spring", "front"),
    _p("spring_l", "anchor_l"), _p("spring_r", "anchor_r"),
    _p("spring_l", "carriage"), _p("spring_r", "carriage"), _p("magnet", "carriage"),
    _p("foam_l", "frame"), _p("foam_r", "frame"), _p("foam_xiao", "frame"), _p("foam_lipo", "frame"),
    *(_p(f"screw_{k}", "front") for k in range(1, 5)),
}


def clashes(objs, allowed=DESIGNED_CONTACTS):
    """Every pair not in `allowed` that shares more than EPS of volume, as (a, b, mm3)."""
    out = []
    for a, b in itertools.combinations(sorted(objs), 2):
        if _p(a, b) in allowed:
            continue
        v = G.overlap(objs[a], objs[b])
        if v > G.EPS:
            out.append((a, b, v))
    return out


def _size(ob):
    lo, hi = G.bounds(ob)
    return tuple(h - l for l, h in zip(lo, hi))


def components(m):
    import mono_v3
    L, p, c, out = m.L, m.p, m.comps, []

    def add(name, ok, measured):
        out.append(Check("components", name, bool(ok), measured))

    bad = clashes(c)
    add("no two components overlap", not bad,
        f"{len(c)} envelopes, none overlap" if not bad else "; ".join(f"{a}/{b} {v:.3f} mm3" for a, b, v in bad))
    sx, _, sz = _size(c["r502"])
    add(f"R502 is {p.r502_d:.1f} x {p.r502_t:.1f}", abs(sx - p.r502_d) < 0.01 and abs(sz - p.r502_t) < 0.01,
        f"{sx:.2f} x {sz:.2f}")
    sizes = [_size(c[f"card_{k}"]) for k in range(p.n_cards)]
    want = (p.card_w, p.card_h, p.card_t)
    add(f"cards are {p.card_w:.2f} x {p.card_h:.2f} x {p.card_t:.2f}",
        all(abs(a - b) < 1e-3 for s in sizes for a, b in zip(s, want)),
        f"{len(sizes)} cards, largest error {max(abs(a - b) for s in sizes for a, b in zip(s, want)):.4f}")
    tops = [G.bounds(c[f"card_{k}"])[1][1] for k in range(p.n_cards)]
    gap = L.L - max(tops)
    add(f"cards sit {p.recess:.1f} below the rim when closed", abs(gap - p.recess) < 1e-3, f"{gap:.2f} below the rim")
    mono_v3.pose(m, L.travel)
    back = G.bounds(c[f"card_{p.n_cards - 1}"])[1][1] - L.L
    front = G.bounds(c["card_0"])[1][1] - L.L
    mono_v3.pose(m, 0.0)
    wb, wf = L.travel - p.recess, L.travel - p.recess - (p.n_cards - 1) * p.step
    add(f"cards show {wb:.1f} and {wf:.1f} when open", abs(back - wb) < 1e-3 and abs(front - wf) < 1e-3,
        f"back card {back:.2f}, front card {front:.2f} above the rim")
    errs = []
    for k, (x, y) in enumerate(L.screws):
        (x0, y0, z0), (x1, y1, z1) = G.bounds(c[f"screw_{k + 1}"])
        errs.append(max(abs(x1 - x0 - 3.8), abs((x0 + x1) / 2 - x), abs((y0 + y1) / 2 - y), abs(z0), abs(z1 - p.screw_l)))
    add("screws are M2 x 12 countersunk", max(errs) < 1e-3, f"Ø3.8 heads flush at z 0, {p.screw_l:.1f} long, at the layout's four points")
    return out


# ------------------------------------------------------------------ front --
def _hits(tree, origin, direction, n=12):
    """Distances along a ray to each surface it crosses, nearest first."""
    o, d, out, run = Vector(origin), Vector(direction).normalized(), [], 0.0
    for _ in range(n):
        loc, _, _, dist = tree.ray_cast(o, d)
        if loc is None:
            break
        run += dist
        out.append(run)
        o, run = loc + d * 1e-4, run + 1e-4
    return out


def _inside_outline(L, p, x, y, d):
    """True when (x, y) lies inside the wallet's outline shrunk by d."""
    if abs(x) > L.W / 2 - d or not d <= y <= L.L - d:
        return False
    cb, ct = L.W / 2 - p.r_bottom, L.W / 2 - p.r_top
    if abs(x) > cb and y < p.r_bottom and math.hypot(abs(x) - cb, y - p.r_bottom) > p.r_bottom - d:
        return False
    if abs(x) > ct and y > L.L - p.r_top and math.hypot(abs(x) - ct, y - (L.L - p.r_top)) > p.r_top - d:
        return False
    return True


def _perimeter(L, p, step=1.0):
    """(point, outward normal) around the outline: straight edges every `step`, corners every 90/16 deg.
    Samples sit between the mesh's seams: a ray laid exactly along an edge can slip between two faces."""
    w2, H, out = L.W / 2, L.L, []
    for x0, y, ny in ((w2 - p.r_bottom, 0.0, -1.0), (w2 - p.r_top, H, 1.0)):
        n = int(2 * x0 / step)
        out += [((-x0 + 2 * x0 * (i + 0.5) / n, y), (0.0, ny)) for i in range(n)]
    span = H - p.r_top - p.r_bottom
    n = int(span / step)
    for s in (-1.0, 1.0):
        out += [((s * w2, p.r_bottom + span * (i + 0.5) / n), (s, 0.0)) for i in range(n)]
    for sx, cy, r, a0 in ((1, p.r_bottom, p.r_bottom, -90), (-1, p.r_bottom, p.r_bottom, 180),
                          (1, H - p.r_top, p.r_top, 0), (-1, H - p.r_top, p.r_top, 90)):
        for i in range(16):
            a = math.radians(a0 + 90 * (i + 0.5) / 16)
            out.append(((sx * (w2 - r) + r * math.cos(a), cy + r * math.sin(a)), (math.cos(a), math.sin(a))))
    return out


def usb_engagement(m):
    """Slide a USB-C plug (shell on a body) in +y until the body meets the front shell; how far the shell
    has then entered past the receptacle's face."""
    L, p, f = m.L, m.p, m.parts["front"]
    tree, u, y0 = G.bvh(f), L.usbc, -40.0
    (sw, sh, sl), (bw, bh, _) = p.plug_shell, p.plug_body

    def travel(pts):
        ds = [G.ray(f, (x, y0, z), (0, 1, 0), tree) for x, z in pts]
        return min((d for d in ds if d is not None), default=math.inf)

    body = [(u.x + bw * (i / 12 - 0.5), u.z + bh * (j / 8 - 0.5)) for i in range(13) for j in range(9)]
    shell = G.stadium(u.x, u.z, sw, sh) + [(u.x + (sw - sh) * (i / 8 - 0.5), u.z) for i in range(9)]
    face = y0 + min(travel(body), travel(shell) - sl)
    return face + sl - u.face_y


def front(m):
    L, p, f, c, out = m.L, m.p, m.parts["front"], m.comps, []
    T, top, s, (lx, ly) = L.T, L.z["bay_top"], L.r502, L.led
    tree = G.bvh(f)

    def add(name, ok, measured):
        out.append(Check("front", name, bool(ok), measured))

    def down(x, y, n=2):
        return _hits(tree, (x, y, T + 1.0), (0, 0, -1), n)

    ok, msg = G.is_solid(f)
    add("front shell is a closed solid", ok, msg)
    bad = [(n, v) for n, ob in c.items() if _p(n, "front") not in DESIGNED_CONTACTS and (v := G.overlap(f, ob)) > G.EPS]
    add("bay parts clear the front shell", not bad,
        "every bay part clears it; screws, wire and return spring meet it by design" if not bad
        else "; ".join(f"{n} {v:.3f} mm3" for n, v in bad))

    rs, rl = s.d / 2, s.d / 2 - p.r502_lip
    edges = []
    for k in range(8):
        a, lo, hi = 2 * math.pi * k / 8 + 0.1, rl - 0.3, rs
        for _ in range(20):
            mid = (lo + hi) / 2
            lo, hi = (lo, mid) if down(s.cx + mid * math.cos(a), s.cy + mid * math.sin(a), 1) else (mid, hi)
        edges.append(hi)
    h = down(s.cx + rl + 0.05, s.cy)
    lip_t = h[1] - h[0] if len(h) == 2 else 0.0
    cover = (rs - max(edges), rs - min(edges))
    add(f"R502 lip covers {p.r502_lip:.2f} of the ring",
        all(abs(v - p.r502_lip) < 0.02 for v in cover) and lip_t >= 0.3,
        f"covers {cover[0]:.3f}-{cover[1]:.3f} of the Ø{s.d:.1f} sensor's edge, {lip_t:.2f} thick under the dish")
    zf = G.bounds(c["r502"])[1][2]
    add(f"sensor face sits {p.dish_depth:.2f} below the face", abs(T - zf - p.dish_depth) < 1e-3,
        f"{T - zf:.2f} below the front face, level with the dish's centre")
    R, errs = L.dish.R, []
    for r in (11.6, 12.4, 13.2, 13.9):
        for k in range(8):
            a = 2 * math.pi * k / 8 + 0.2
            hz = down(s.cx + r * math.cos(a), s.cy + r * math.sin(a), 1)
            want = T - p.dish_depth + R - math.sqrt(R * R - r * r)
            errs.append(abs(T + 1.0 - hz[0] - want) if hz else 9.9)
    add("dish follows its cap", max(errs) < 0.01,
        f"Ø{p.dish_d:.0f} x {p.dish_depth:.1f} spherical cap, largest error {max(errs):.4f} mm")

    led_top = top + p.led_cbore
    pts = [(lx, ly)] + [(lx + 0.6 * math.cos(a), ly + 0.6 * math.sin(a)) for a in (0, 1.571, 3.142, 4.712)]
    clear = all(G.ray(f, (x, y, led_top + 1e-3), (0, 0, 1), tree) is None for x, y in pts)
    add("pinhole light path is clear", clear, f"Ø{p.pinhole_d:.1f} hole over the LED under {T - led_top:.2f} of skin")
    eng = usb_engagement(m)
    add(f"USB-C plug engages >= {p.usbc_min_engage:.1f}", eng >= p.usbc_min_engage, f"{eng:.2f} mm of the plug's shell")

    b0, b1, by0, by1, _, bt = L.boxes["buzzer"]
    py_, zd = (by0 + by1) / 2, (bt + top) / 2
    through = [G.ray(f, ((a + b) / 2, py_, zd), (0, -1, 0), tree) is None for a, b in v3_parts.SLOTS]
    duct = G.ray(f, ((b0 + b1) / 2, py_, bt + 1e-3), (0, 0, 1), tree)
    add("buzzer duct opens through the bottom slots", all(through) and duct is not None and abs(duct - p.duct_h) < 0.01,
        f"{sum(through)} of {len(through)} slots open from the port, duct {duct or 0:.2f} high")

    opened, wrong = 0, []
    for xi in range(-33, 34):
        for yi in range(0, 107):
            x, y = xi + 0.013, yi + 0.017            # off the mesh's seams
            if not _inside_outline(L, p, x, y, 0.3) or G.ray(f, (x, y, top - 0.15), (0, 0, 1), tree) is not None:
                continue
            if math.hypot(x - s.cx, y - s.cy) < rl + 0.05 or math.hypot(x - lx, y - ly) < p.pinhole_d / 2 + 0.05:
                opened += 1
            else:
                wrong.append((x, y))
    seen = all(G.ray(f, (x, y, top - 0.15), (0, 0, 1), tree) is None for x, y in ((s.cx, s.cy), (lx, ly)))
    add("front face opens only for the sensor and the light", not wrong and seen,
        f"{opened} of the 1 mm grid's rays escape, all through the sensor or the pinhole" if not wrong
        else f"open at {wrong[:4]}")

    skins = [(lambda hh: hh[1] - hh[0] if len(hh) == 2 else 0.0)(down(x + 0.05, y + 0.03)) for x, y in L.screws]
    add("pilot holes keep >= 0.9 of front skin", min(skins) >= 0.9, f"{min(skins):.2f} of skin over each pilot")

    def lip(pt):
        return pt.z > s.z1 - 0.05 and rl - 0.05 < math.hypot(pt.x - s.cx, pt.y - s.cy) < rs + 0.25
    skin = G.min_wall(f, samples=20000, skip=lip, facing=-0.8)
    add(f"skin >= {p.min_skin:.1f} everywhere but the sensor lip", skin >= p.min_skin - 5e-3,
        f"{skin:.2f} thinnest over 20000 samples; the lip is checked on its own")
    walls = []
    for (x, y), (nx, ny) in _perimeter(L, p):
        for z in (7.4, 9.4, 11.0):
            if ny < -0.99 and z > 8.0 and abs(x - L.usbc.x) < 5.2:
                continue                                   # the port's own opening
            hh = _hits(tree, (x + nx, y + ny, z), (-nx, -ny, 0.0), 2)
            if len(hh) == 2:
                walls.append(hh[1] - hh[0])
    add(f"perimeter wall >= {p.min_wall:.1f}", min(walls) >= p.min_wall - 1e-3,
        f"{min(walls):.2f} thinnest over {len(walls)} rays at z 7.4, 9.4 and 11.0")
    return out


# ------------------------------------------------------------------ frame --
def _probe(obj, x0, x1, y0, y1, z0, z1):
    """Volume of obj inside a box."""
    b = G.box("_probe", x0, x1, y0, y1, z0, z1)
    v = G.overlap(obj, b)
    G.delete(b)
    return v


def pocket_depth(m, x, y):
    """From the septum's back face down to the back plate, along z at (x, y)."""
    zc = (m.L.z["pocket0"] + m.L.z["pocket1"]) / 2
    return G.ray(m.parts["frame"], (x, y, zc), (0, 0, 1)) + G.ray(m.parts["back"], (x, y, zc), (0, 0, -1))


def frame(m):
    L, p, c, out = m.L, m.p, m.comps, []
    fr, bk, f = m.parts["frame"], m.parts["back"], m.parts["front"]
    tf, tb, tfront = G.bvh(fr), G.bvh(bk), G.bvh(f)
    z0, z1, seam, H = L.z["pocket0"], L.z["pocket1"], L.z["seam"], L.L
    zc, xp, sx = (z0 + z1) / 2, L.pocket_w / 2, (L.channel[0] + L.channel[1]) / 2

    def add(name, ok, measured):
        out.append(Check("frame", name, bool(ok), measured))

    def ray(tree, o, d):
        h = _hits(tree, o, d, 1)
        return h[0] if h else math.inf

    s1, s2 = G.is_solid(fr), G.is_solid(bk)
    add("frame and back plate are closed solids", s1[0] and s2[0], f"frame {s1[1]}; back {s2[1]}")
    width = ray(tf, (0, 60.013, zc), (1, 0, 0)) + ray(tf, (0, 60.013, zc), (-1, 0, 0))
    depth = pocket_depth(m, 0.013, 60.013)
    add(f"pocket is {L.pocket_w:.2f} wide and {L.pocket_d:.2f} deep",
        abs(width - L.pocket_w) < 0.01 and abs(depth - L.pocket_d) < 0.01, f"{width:.2f} wide, {depth:.2f} deep at y 60")
    ys = [30.0 + ray(tf, (s * 28.1, 30.0, zc), (0, 1, 0)) for s in (1, -1)]
    add(f"rails start at {L.rail[0]:.2f}", all(abs(y - L.rail[0]) < 0.01 for y in ys), f"rails rise from y {ys[0]:.2f} and {ys[1]:.2f}")
    stops = [30.0 + ray(tf, (s * sx, 30.0, zz), (0, 1, 0)) for s in (1, -1) for zz in (z0 + 0.6, z1 - 0.6)]
    axis = [30.0 + ray(tf, (s * sx, 30.0, zc), (0, 1, 0)) for s in (1, -1)]
    sp = max(G.overlap(fr, c[k]) for k in ("spring_l", "spring_r"))
    add("shoulders stop the ears and pass the spring",
        all(abs(y - L.shoulder[0]) < 0.01 for y in stops) and min(axis) > L.channel[3] - 0.5 and sp <= G.EPS,
        f"ears stop at y {min(stops):.2f}; the spring's axis runs to y {min(axis):.2f}; springs overlap {sp:.3f} mm3")
    nz = sum(v3_parts.notch_z(L, p)) / 2
    deep = [ray(tf, (s * sx, y, nz), (s, 0, 0)) - (L.channel[1] - sx) for s in (1, -1) for y in L.notches]
    flat = [ray(tf, (s * sx, y + 1.0, nz), (s, 0, 0)) - (L.channel[1] - sx) for s in (1, -1) for y in L.notches]
    add("three anchor notches 0.5 deep", all(abs(v - 0.5) < 0.01 for v in deep) and max(abs(v) for v in flat) < 0.01,
        f"{len(deep)} notches {min(deep):.2f}-{max(deep):.2f} deep at y {', '.join(f'{y:.1f}' for y in L.notches)}")

    def open_up(x, y):
        return not _hits(tf, (x, y, z1 - 0.3), (0, 0, 1), 1)
    wx0, wx1, wy0, wy1 = L.window
    cx_, cy_ = (wx0 + wx1) / 2 + 0.013, (wy0 + wy1) / 2 + 0.017
    ext = []
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        lo, hi = 0.0, 3.0
        for _ in range(20):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if open_up(cx_ + dx * mid, cy_ + dy * mid) else (lo, mid)
        ext.append(lo)
    ww, wh = ext[0] + ext[1], ext[2] + ext[3]
    add("septum window is 2.2 x 1.6", abs(ww - (wx1 - wx0)) < 0.01 and abs(wh - (wy1 - wy0)) < 0.01, f"{ww:.2f} x {wh:.2f}")

    fing = []
    for s in (1, -1):
        f0, f1, fy0, fy1, fz0, fz1 = v3_parts.finger(L, p, s)
        free = (_probe(fr, f0 + 0.05, f1 - 0.05, fy0 + 0.1, fy1 - v3_parts.WEB - 0.05, fz1 + 0.05, z1 - 0.05)
                + _probe(fr, f0 + 0.05, f1 - 0.05, fy1 + 0.05, fy1 + v3_parts.WEB - 0.05, fz0 + 0.05, z1 - 0.05)
                + _probe(fr, f0 + 0.05, f1 - 0.05, fy0 + 0.1, fy1 + v3_parts.WEB - 0.05, z0 - 0.5, fz0 - 0.02))
        w = v3_parts.web(L, p, s)
        webv = _probe(fr, *w)
        tip = ray(tf, (0.0, v3_parts.NUB_Y + 0.003, zc), (s, 0, 0))
        fing.append((free, webv, p.card_w / 2 - tip))
    add(f"nub fingers are free, webbed for printing, and press {p.nub_interference:.2f}",
        all(fv <= G.EPS and abs(wv - v3_parts.WEB ** 2 * (z1 - fz1)) < 0.01 and abs(pr - p.nub_interference) < 0.01
            for fv, wv, pr in fing),
        "; ".join(f"slots hold {fv:.3f} mm3, web {wv:.3f} mm3, nub presses {pr:.3f}" for fv, wv, pr in fing))

    below, heads, bites = [], [], []
    for k, (x, y) in enumerate(L.screws):
        sc = c[f"screw_{k + 1}"]
        back_z = -1.0 + ray(tb, (x - 2.6 * (1 if x > 0 else -1), y, -1.0), (0, 0, 1))
        below.append(G.bounds(sc)[0][2] - back_z)
        heads.append(G.overlap(bk, sc))
        bites.append(G.bounds(sc)[1][2] - ray(tfront, (x + 1.5 * (-1 if x > 0 else 1), y + 0.013, 0.0), (0, 0, 1)))
    add("screw heads sit flush (0-0.15 below)", all(-1e-3 <= b <= 0.15 for b in below) and max(heads) <= G.EPS,
        f"heads {min(below):.2f}-{max(below):.2f} below the back face, clear of their countersinks")
    clr = max(G.overlap(fr, c[f"screw_{k}"]) for k in range(1, 5))
    add("screws clear the frame", clr <= G.EPS, f"largest overlap {clr:.3f} mm3")
    add("screws bite >= 3.0 into the bosses", min(bites) >= 3.0, f"{min(bites):.2f} of thread in each boss")

    gaps = []
    for (x, y), (nx, ny) in _perimeter(L, p, 2.0):
        if ny > 0.99 and abs(x) < L.channel[0] + 0.5:
            continue                                             # butt joint across the mouth
        for zz, outer in ((seam - p.lap / 2, tfront), (z0 + p.lap / 2, tb)):
            ho = _hits(outer, (x + nx, y + ny, zz), (-nx, -ny, 0.0), 2)
            hf = _hits(tf, (x + nx, y + ny, zz), (-nx, -ny, 0.0), 1)
            if len(ho) == 2 and hf:
                gaps.append(hf[0] - ho[1])
    add("laps hold the shells within 0.15", gaps and min(gaps) >= 0 and max(gaps) <= 0.15,
        f"{min(gaps):.2f}-{max(gaps):.2f} of lap clearance at {len(gaps)} points")
    ch = [(z1 - 0.5 + ray(tf, (0.013, H - 0.25, z1 - 0.5), (0, 0, 1)) - z1, 0.25),
          (20.0 + ray(tf, (20.0, H - 0.25, zc), (1, 0, 0)) - xp, 0.25),
          (20.0 + ray(tf, (20.0, L.rail[0] + 0.1, zc), (1, 0, 0)) - xp, 0.4),
          (z0 - (z0 + 0.5 - ray(tb, (0.013, H - 0.15, z0 + 0.5), (0, 0, -1))), 0.15)]
    add("mouth and rail ends are chamfered", all(abs(a - b) < 0.02 for a, b in ch),
        "septum edge, pocket sides, rail lead-ins and back-plate edge cut back " + ", ".join(f"{a:.2f}" for a, _ in ch))
    ov = [G.overlap(a, b) for a, b in ((f, fr), (fr, bk), (f, bk))]
    add("the three shells stack without overlap", max(ov) <= G.EPS, f"largest overlap {max(ov):.3f} mm3")

    def is_web(pt):
        return any(w[0] - 0.05 <= pt.x <= w[1] + 0.05 and w[2] - 0.05 <= pt.y <= w[3] + 0.05 and pt.z >= w[4] - 0.05
                   for w in (v3_parts.web(L, p, 1), v3_parts.web(L, p, -1)))
    skins = (G.min_wall(fr, samples=20000, skip=is_web, facing=-0.8), G.min_wall(bk, samples=8000, facing=-0.8))
    add(f"skin >= {p.min_skin:.1f} everywhere", min(skins) >= p.min_skin - 5e-3,
        f"frame {skins[0]:.2f}, back {skins[1]:.2f} (the breakaway webs aside)")
    nz0, nz1 = v3_parts.notch_z(L, p)
    wall, behind = [], []
    for s in (1, -1):
        for i in range(88):
            y = 10.313 + i
            if L.shoulder[0] - 0.2 < y < L.shoulder[1] + 0.2:
                continue
            for zz in (2.5, zc, 5.5):
                h = _hits(tf, (s * sx, y, zz), (s, 0, 0), 2)
                if len(h) == 2:
                    notch = nz0 < zz < nz1 and any(abs(y - n) < 0.45 for n in L.notches)
                    (behind if notch else wall).append(h[1] - h[0])
    add("channel outer wall >= 1.2 between the laps (>= 1.0 behind the notches)",
        wall and behind and min(wall) >= p.min_wall - 1e-3 and min(behind) >= 1.0 - 1e-3,
        f"{min(wall):.2f} between the laps, {min(behind):.2f} behind the notches")
    return out


# ------------------------------------------------------------- carriage --
def _sweep_card(L, p, k, lo, hi):
    """Card k's path from carriage offset lo to hi: its outline stretched along y (exact, the outline is convex)."""
    from v3_components import CARD_R
    zc = L.z["pocket1"] - (k + 0.5) * L.slice_t
    pts = [(x, y + L.card_y0[k] + lo) for x, y in G.outline(p.card_w, p.card_h + hi - lo, CARD_R, CARD_R, segs=8)]
    return G.prism(f"_sweep_{k}", pts, zc - p.card_t / 2, zc + p.card_t / 2)


def _without_nubs(L, fr):
    """A copy of the frame with the two nub bumps shaved back to the pocket wall, as cad/dmu.py discounts them."""
    xw = L.pocket_w / 2
    cut = [G.box(f"_nub{s}", *sorted((s * (xw - 0.7), s * (xw - 0.001))), v3_parts.NUB_Y - 0.7, v3_parts.NUB_Y + 0.7,
                 L.z["pocket0"] + 0.05, L.z["pocket1"] - 0.05) for s in (-1, 1)]
    return G.combine(G.copy(fr, "_frame_nonub"), cut, "DIFFERENCE")


def carriage(m):
    import mono_v3
    L, p, c, out = m.L, m.p, m.comps, []
    car, fr, f, bk = m.parts["carriage"], m.parts["frame"], m.parts["front"], m.parts["back"]
    al, ar = m.parts["anchor_l"], m.parts["anchor_r"]
    y0, z0, z1, T = L.carriage_y0, L.z["pocket0"], L.z["pocket1"], p.travel
    sx, rest = (L.channel[0] + L.channel[1]) / 2, p.bottom - L.carriage_y0
    cards = [f"card_{k}" for k in range(p.n_cards)]
    screws = {f"screw_{k}": c[f"screw_{k}"] for k in range(1, 5)}
    temp = []

    def add(name, ok, measured):
        out.append(Check("carriage", name, bool(ok), measured))

    mono_v3.pose(m, 0.0)
    sol = [G.is_solid(o) for o in (car, ar, al)]
    add("carriage and anchors are closed solids", all(s[0] for s in sol),
        "; ".join(f"{n} {s[1]}" for n, s in zip(("carriage", "right anchor", "left anchor"), sol)))

    tc, ledges = G.bvh(car), []
    for k in range(p.n_cards):
        start = L.card_y0[k] + 1.0
        h = _hits(tc, (-15.013, start, z1 - (k + 0.5) * L.slice_t), (0, -1, 0), 1)
        ledges.append(start - h[0] - y0 if h else math.nan)
    want = [p.base_h + k * p.step for k in range(p.n_cards)]
    seat = max(abs(G.bounds(c[n])[0][1] - (y0 + w)) for n, w in zip(cards, want))
    add("six ledges at 3.5 + 2.5 k", all(abs(a - b) < 0.01 for a, b in zip(ledges, want)) and seat < 0.01,
        "ledges " + " ".join(f"{v:.2f}" for v in ledges) + f"; cards sit within {seat:.3f}")

    sweep = [rest] + [0.5 * i for i in range(int(round(T / 0.5)) + 1)]
    shells = {"front": f, "frame": fr, "back": bk, "anchor_l": al, "anchor_r": ar, **screws}
    worst, where = 0.0, ""
    for dy in sweep:
        mono_v3.pose(m, dy)
        for n, o in shells.items():
            v = G.overlap(car, o)
            if v > worst:
                worst, where = v, f" ({n} at dy {dy:+.1f})"
    add("carriage sweeps 28 mm clear of the shells", worst <= G.EPS,
        f"worst {worst:.3f} mm3{where} over {len(sweep)} poses, dy {rest:+.1f}..{T:g}")

    mono_v3.pose(m, T)
    o = (sx, L.ear_home[1] + T - 1.0, z0 + 0.6)
    d_ear, d_foam = _hits(G.bvh(car), o, (0, 1, 0), 1), _hits(G.bvh(c["foam_r"]), o, (0, 1, 0), 1)
    gap = d_foam[0] - d_ear[0] if d_ear and d_foam else math.inf
    vf = G.overlap(car, c["foam_r"]) + G.overlap(car, c["foam_l"])
    add("ears land on the foam at the top", abs(gap) < 0.01 and vf <= G.EPS,
        f"gap {gap:+.3f} at dy {T:g}; overlap {vf:.3f} mm3")

    mono_v3.pose(m, 0.0)
    nonub = _without_nubs(L, fr)
    sweeps = [_sweep_card(L, p, k, rest, T) for k in range(p.n_cards)]
    temp += [nonub] + sweeps
    statics = {"frame": nonub, "front": f, "back": bk, "anchor_l": al, "anchor_r": ar,
               "foam_l": c["foam_l"], "foam_r": c["foam_r"], **screws}
    worst, where, nub = 0.0, "", []
    for k, sw in enumerate(sweeps):
        for n, ob in statics.items():
            v = G.overlap(sw, ob)
            if v > worst:
                worst, where = v, f" (card {k} on the {n})"
        nub.append(G.overlap(sw, fr) - G.overlap(sw, nonub))
    riders = {"carriage": car, "magnet": c["magnet"], **{n: c[n] for n in cards}}
    for a, b in itertools.combinations(sorted(riders), 2):
        if a.startswith("card") or b.startswith("card"):
            v = G.overlap(riders[a], riders[b])
            if v > worst:
                worst, where = v, f" ({a} on {b})"
    add("cards ride clear except the nub fingers", worst <= G.EPS and min(nub) > 0,
        f"worst {worst:.3f} mm3{where} along the whole path; the nubs press every card ({min(nub):.2f}..{max(nub):.2f} mm3)")

    mono_v3.pose(m, T)
    show = [G.bounds(c[n])[1][1] - L.L for n in cards]
    add("open cards show 26.0 and 13.5", abs(show[-1] - 26.0) < 0.01 and abs(show[0] - 13.5) < 0.01,
        "shown above the mouth, front to back: " + " ".join(f"{s:.2f}" for s in show))

    mono_v3.pose(m, 0.0)
    ears, walls = [], []
    for s in (-1, 1):
        def xs(a, b):
            return sorted((s * a, s * b))
        ears.append(G.box(f"_gear{s}", *xs(L.channel[0], L.channel[1] - p.fit), *L.ear_home, z0 + p.fit, z1 - p.fit))
        yw = (L.channel[2], L.rail[0])
        walls += [G.box(f"_gout{s}", *xs(L.channel[1], L.channel[1] + 0.05), *yw, z0, z1),
                  G.box(f"_gfr{s}", *xs(L.channel[0], L.channel[1]), *yw, z1, z1 + 0.05),
                  G.box(f"_gbk{s}", *xs(L.channel[0], L.channel[1]), *yw, z0 - 0.05, z0)]
    temp += ears + walls
    ge = min(G.min_gap(c[n], e) for n in cards for e in ears)
    gw = min(G.min_gap(sw, w) for sw in sweeps for w in walls)
    add("cards stay >= 1.0 from greased faces", min(ge, gw) >= 1.0,
        f"{min(ge, gw):.2f} (ears {ge:.2f}, channel walls below y {L.rail[0]:.2f} {gw:.2f})")

    others = {"frame": fr, "front": f, "back": bk, "foam_l": c["foam_l"], "foam_r": c["foam_r"], "anchor_l": al,
              "anchor_r": ar, "carriage": car, "magnet": c["magnet"], **{n: c[n] for n in cards}, **screws}
    worst, where = 0.0, ""
    for dy in (rest, 0.0, T / 2, T):
        mono_v3.pose(m, dy)
        for sn in ("spring_l", "spring_r"):
            for n, ob in list(others.items()) + ([("spring_r", c["spring_r"])] if sn == "spring_l" else []):
                if _p(sn, n) in DESIGNED_CONTACTS:
                    continue
                v = G.overlap(c[sn], ob)
                if v > worst:
                    worst, where = v, f" ({sn} on {n} at dy {dy:+.1f})"
    add("springs stay clear at every position", worst <= G.EPS,
        f"worst {worst:.3f} mm3{where}; checked at dy {rest:+.1f}, 0, {T / 2:g}, {T:g} - every other spring lies "
        f"inside the dy {rest:+.1f} one")

    lens = {}
    for dy in (0.0, T):
        mono_v3.pose(m, dy)
        lens[dy] = [G.bounds(c[s])[1][1] - G.bounds(c[s])[0][1] for s in ("spring_l", "spring_r")]
    import v3_mechanism as M        # the force model's lengths: 79.25 and 51.25 with the default parameters
    w0, w1 = M.spring_length(L, "home"), M.spring_length(L, "top")
    add("spring lengths 79.25 at home and 51.25 at the top",
        all(abs(v - w0) < 0.01 for v in lens[0.0]) and all(abs(v - w1) < 0.01 for v in lens[T]),
        f"home {lens[0.0][0]:.2f}/{lens[0.0][1]:.2f}, top {lens[T][0]:.2f}/{lens[T][1]:.2f}"
        f" (force model {w0:.2f}, {w1:.2f})")

    mono_v3.pose(m, 0.0)
    (lr, hr), (ll, hl) = G.bounds(ar), G.bounds(al)
    eng_r = hr[0] - (lr[0] - L.channel[0]) - L.channel[1]
    eng_l = -ll[0] - (-L.channel[0] - hl[0]) - L.channel[1]
    va = G.overlap(ar, fr) + G.overlap(al, fr)
    add("anchor teeth keep >= 0.3 engagement", min(eng_r, eng_l) >= 0.3 - 1e-6 and va <= G.EPS,
        f"right {eng_r:.2f}, left {eng_l:.2f} with the anchor pushed in against the rail; frame overlap {va:.3f} mm3")

    from mathutils import kdtree
    vl, vr = G.verts(al), G.verts(ar)
    kd = kdtree.KDTree(len(vl))
    for i, v in enumerate(vl):
        kd.insert(Vector(v), i)
    kd.balance()
    turn = v3_parts.anchor_turn(L)
    dev = max(kd.find(turn @ Vector(v))[2] for v in vr)
    dv = abs(G.volume(al) - G.volume(ar))
    add("the left anchor is the right one turned over", dev < 1e-4 and dv < 1e-4 and len(vl) == len(vr),
        f"{len(vr)} vertices, max miss {dev:.1e}; volumes differ by {dv:.1e}")

    (ml, mh), (rl, rh) = G.bounds(c["magnet"]), G.bounds(c["reed"])
    mx, my, dz = (ml[0] + mh[0]) / 2, (ml[1] + mh[1]) / 2, rl[2] - mh[2]
    add("magnet sits over the reed at home", rl[0] <= mx <= rh[0] and rl[1] <= my <= rh[1] and 0 < dz <= 1.0 + 1e-6,
        f"magnet centre ({mx:.2f}, {my:.2f}) inside the reed's x {rl[0]:.1f}..{rh[0]:.1f}, y {rl[1]:.1f}..{rh[1]:.1f};"
        f" {dz:.2f} below it")
    mono_v3.pose(m, T)
    g = G.min_gap(c["magnet"], c["reed"])
    add("magnet is >= 20 from the reed when open", g >= 20.0, f"{g:.2f} at dy {T:g}")
    mono_v3.pose(m, 0.0)
    for ob in temp:
        G.delete(ob)
    return out


# ---------------------------------------------------------------- catch --
PETG, STEEL, CRIMP_G = 1.27e-3, 7.85e-3, 0.02     # g/mm3, g/mm3, g


def _mass_centre(obj):
    """Volume and centroid of a closed mesh, by signed tetrahedra from the origin."""
    import bmesh
    bm = G._bmesh(obj)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    vol, acc = 0.0, Vector((0.0, 0.0, 0.0))
    for fc in bm.faces:
        a, b, d = (v.co for v in fc.verts)
        t = a.dot(b.cross(d)) / 6.0
        vol += t
        acc += t * (a + b + d) / 4.0
    bm.free()
    return vol, acc / vol


def lever_mass_props(m):
    """Mass (g) of the PETG lever with its steel pin and the wire's crimp, and their centroid (x, y), locked."""
    import mono_v3
    mono_v3.pose(m, 0.0, 0.0)
    (vl, cl), (vp, cp) = _mass_centre(m.parts["lever"]), _mass_centre(m.comps["pin"])
    bits = [(vl * PETG, cl), (vp * STEEL, cp), (CRIMP_G, Vector((m.L.x_wire, m.L.pivot[1], 0.0)))]
    mass = sum(w for w, _ in bits)
    return mass, (sum(w * c.x for w, c in bits) / mass, sum(w * c.y for w, c in bits) / mass)


def _face_normal(bm, x0, x1, y0, y1, z0, z1, keep):
    """Area-weighted normal of the faces whose centres lie in the box and whose normals pass keep(n)."""
    acc = Vector((0.0, 0.0, 0.0))
    for fc in bm.faces:
        c = fc.calc_center_median()
        if x0 < c.x < x1 and y0 < c.y < y1 and z0 < c.z < z1 and keep(fc.normal):
            acc += fc.normal * fc.calc_area()
    return acc.normalized() if acc.length else acc


def catch(m):
    import mono_v3
    import v3_mechanism as M
    L, p, c, out = m.L, m.p, m.comps, []
    lev, car, fr = m.parts["lever"], m.parts["carriage"], m.parts["frame"]
    px, py = L.pivot
    y0, xp, yp, r = L.carriage_y0, L.pin.x_lock, L.pin.y, p.pin_d / 2
    rel, T, rest = L.release_deg, p.travel, p.bottom - L.carriage_y0
    zf = L.z["pocket1"] - p.fit
    zcut = zf - 1.1                                   # mid-depth of the 2.2-deep catch cut
    swing = [-rel * i / 6 for i in range(7)]

    def add(name, ok, measured):
        out.append(Check("catch", name, bool(ok), measured))

    def everything():
        return {**m.parts, **m.comps}

    mono_v3.pose(m, 0.0, 0.0)
    s = G.is_solid(lev)
    add("lever is a closed solid", s[0], s[1])

    tc = G.bvh(car)
    h = _hits(tc, (-0.6, y0 + 1.0, zcut), (1, 0, 0), 1)
    tip = -0.6 + h[0] if h else math.nan
    pin_x1 = G.bounds(c["pin"])[1][0]
    add("locked: pin overlaps the ledge by 0.60", abs(pin_x1 - tip - p.engage) < 0.01,
        f"pin edge x {pin_x1:.3f} over the ledge tip x {tip:.3f}: {pin_x1 - tip:.3f}")

    bm = G._bmesh(car)
    bm.normal_update()
    top = _face_normal(bm, tip + 0.01, L.window[1] - 0.01, y0 + 1.2, y0 + p.ledge_h + 0.05, zf - 2.15, zf - 0.05,
                       lambda n: n.y > 0.9)
    ramp = _face_normal(bm, tip + 0.01, L.window[1] - 0.01, y0 + 0.05, y0 + 0.5, zf - 2.15, zf - 0.05,
                        lambda n: n.y < -0.5)
    ramp_x1 = max((v.co.x for fc in bm.faces for v in fc.verts
                   if abs(fc.normal.x - ramp.x) < 1e-3 and abs(fc.normal.y - ramp.y) < 1e-3), default=math.nan)
    bm.free()
    under = math.degrees(math.atan2(top.x, top.y))
    add("undercut measures 7.0 deg", abs(under - p.undercut_deg) < 0.05,
        f"{under:.2f} deg from the ledge top's normal, falling toward +x")

    mono_v3.pose(m, rest, 0.0)
    tc, gaps = G.bvh(car), []
    for i in range(13):
        x = tip + 0.001 + i * (pin_x1 - tip - 0.002) / 12
        hh = _hits(tc, (x, yp, zcut), (0, -1, 0), 1)
        if hh:
            gaps.append((yp - math.sqrt(max(r * r - (x - xp) ** 2, 0.0))) - (yp - hh[0]))
    g = min(gaps) if gaps else math.nan
    add("resting: pin clears the ledge top by 0.30", p.overtravel - 0.005 <= g <= p.overtravel + 0.02,
        f"{g:.3f} under the pin with the carriage on the floor (dy {rest:+.1f})")

    worst, where = 0.0, ""
    for i in range(int(round(T / 0.5)) + 1):
        mono_v3.pose(m, 0.5 * i, -rel)
        v = G.overlap(c["pin"], car)
        if v > worst:
            worst, where = v, f" at dy {0.5 * i:g}"
    add("released: carriage rises clear of the pin", worst <= G.EPS,
        f"worst {worst:.3f} mm3{where} over dy 0..{T:g} with the lever at {-rel:.2f} deg")

    ang = math.degrees(math.atan2(abs(ramp.x), abs(ramp.y)))
    push = min(ramp_x1, pin_x1) - tip
    add("closing ramp measures 35 deg and pushes the pin 0.60",
        abs(ang - p.ramp_deg) < 0.05 and ramp_x1 >= pin_x1 and abs(push - p.engage) < 0.01,
        f"{ang:.2f} deg; it runs x {ramp_x1:.2f}..{tip:.2f}, so it meets the pin's edge at {pin_x1:.2f} and pushes it"
        f" {push:.2f}")

    worst, where = 0.0, ""
    for deg in swing:
        mono_v3.pose(m, 0.0, deg)
        for mover in ("lever", "pin"):
            for n, ob in everything().items():
                if n in ("lever", "pin") or _p(mover, n) in DESIGNED_CONTACTS:
                    continue
                v = G.overlap(m.parts.get(mover) or c[mover], ob)
                if v > worst:
                    worst, where = v, f" ({mover} on {n} at {deg:.2f} deg)"
    add("lever swing clears every part", worst <= G.EPS,
        f"worst {worst:.3f} mm3{where}, lever and pin at {len(swing)} angles from 0 to {-rel:.2f} deg")

    (lx, ly), (rx, ry) = v3_parts.stop_posts(L)
    from v3_components import lever_z
    z0l, z1l = lever_z(L, p)
    posts = [G.cyl("_stop_lock", lx, ly, v3_parts.POST_D / 2, z0l, z1l), G.cyl("_stop_rel", rx, ry, v3_parts.POST_D / 2, z0l, z1l)]
    mono_v3.pose(m, 0.0, 0.0)
    g_lock, g_rel0 = G.min_gap(lev, posts[0]), G.min_gap(lev, posts[1])
    mono_v3.pose(m, 0.0, -rel)
    g_rel, g_lock1 = G.min_gap(lev, posts[1]), G.min_gap(lev, posts[0])
    for ob in posts:
        G.delete(ob)
    add("stops meet the arm at lock and at release", g_lock < 0.01 and g_rel < 0.01 and min(g_rel0, g_lock1) > 0.5,
        f"lock post {g_lock:.3f} at 0 deg ({g_rel0:.2f} from the release post); release post {g_rel:.3f} at"
        f" {-rel:.2f} deg ({g_lock1:.2f} from the lock post)")

    gw, near, drift = math.inf, "", []
    for deg in (0.0, -rel):
        mono_v3.pose(m, 0.0, deg)
        drift.append(_crimp_post(L, deg)[0] - L.x_wire)
        for n, ob in everything().items():
            if n == "wire" or _p("wire", n) in DESIGNED_CONTACTS:
                continue
            gg = G.min_gap(c["wire"], ob)
            if gg < gw:
                gw, near = gg, n
    add("wire runs straight, >= 1.0 from everything", gw >= 1.0,
        f"{gw:.2f} to the {near}; the crimp post moves {max(abs(d) for d in drift):.2f} sideways at release")

    gp = math.inf
    for deg in swing:
        mono_v3.pose(m, 0.0, deg)
        gp = min(gp, G.min_gap(c["pin"], fr))
    add("septum window clears the pin by >= 0.1", gp >= 0.1, f"{gp:.3f} at the closest of {len(swing)} angles")

    mass, (cx, cy) = lever_mass_props(m)
    hold = M.pin_release_force(L, p, 6) * L.short_arm + p.return_n * (L.pin.x_lock - L.x_wire)
    unb_x = mass * abs(py - cy)
    knock = hold / (unb_x / 1000.0 * M.GRAVITY) if unb_x > 0 else math.inf
    add("side knock: catch holds >= 3000 g", knock >= 3000,
        f"{knock:.0f} g: hold {hold:.1f} N.mm against {unb_x:.3f} g.mm of unbalance (lever, pin and crimp {mass:.3f} g)")

    th = math.radians(p.undercut_deg)
    hold_g = p.m_carriage * (math.sin(th) + p.mu * math.cos(th)) * L.short_arm
    unb_y = mass * abs(px - cx)
    add("top-first drop: the cards press the catch harder than the lever can swing", hold_g > unb_y,
        f"{hold_g:.2f} g.mm per g from the empty carriage against the lever's {unb_y:.2f}")

    tq = (cx - px) * -mass
    add("bottom-first drop swings the lever toward lock", tq > 0,
        f"{tq:+.2f} g.mm per g about the pivot (+ turns toward lock); centroid x {cx:.2f}")

    worst, gr, near = 0.0, math.inf, ""
    for deg in (0.0, -rel):
        mono_v3.pose(m, 0.0, deg)
        for n, ob in everything().items():
            if n == "ret_spring" or _p("ret_spring", n) in DESIGNED_CONTACTS:
                continue
            worst = max(worst, G.overlap(c["ret_spring"], ob))
            gg = G.min_gap(c["ret_spring"], ob)
            if gg < gr:
                gr, near = gg, n
    add("return spring path is clear", worst <= G.EPS and gr >= 0.1 - 1e-6,
        f"overlap {worst:.3f} mm3; nearest {gr:.2f} ({near}) at lock and at release")
    mono_v3.pose(m, 0.0, 0.0)
    return out


def _crimp_post(L, deg):
    """Where the wire's crimp post sits with the lever at deg."""
    from v3_components import rot_about_pivot
    return rot_about_pivot(L, deg, L.x_wire, L.pivot[1])


def run(m):
    """Every group of the mock-up report, in order."""
    return components(m) + front(m) + frame(m) + carriage(m) + catch(m)
