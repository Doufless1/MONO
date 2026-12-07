"""MONO v3 - the bought parts and the cards, as envelopes placed by the layout.

build() makes them in the closed, locked pose. moving_parts() rebuilds the
pieces that stretch rather than move (the springs, the wire, the return
spring) for any pose; mono_v3.pose() moves the rest.
"""
import math

import v3_mesh as G

CARD_R = 3.18                       # ISO/IEC 7810 corner radius


def arm_half(L, p, x):
    """Half the lever's long-arm depth (y) at x: it tapers from lever_root at the pivot to lever_tip at the wire."""
    f = (L.pin.x_lock - x) / (L.pin.x_lock - L.x_wire)
    return (p.lever_root + (p.lever_tip - p.lever_root) * f) / 2


def rot_about_pivot(L, deg, x, y):
    th, (px, py) = math.radians(deg), L.pivot
    return (px + (x - px) * math.cos(th) - (y - py) * math.sin(th),
            py + (x - px) * math.sin(th) + (y - py) * math.cos(th))


def lever_z(L, p):
    z0 = L.z["seam"] + p.z_clear
    return z0, z0 + p.lever_t


def spring_axis(L, side):
    """(x, z) of the spring in the right (+1) or left (-1) channel."""
    return side * (L.channel[0] + L.channel[1]) / 2, (L.z["pocket0"] + L.z["pocket1"]) / 2


def spring_slot(p):
    return p.spring_od + 0.6


def moving_parts(comps, L, p, dy=0.0, deg=0.0):
    """(Re)build the springs, the wire and the return spring for carriage offset dy and lever angle deg."""
    for key in ("spring_l", "spring_r", "wire", "ret_spring"):
        if key in comps:
            G.delete(comps.pop(key))
    for key, side in (("spring_l", -1), ("spring_r", 1)):
        x, z = spring_axis(L, side)
        comps[key] = G.cyl(key, x, z, p.spring_od / 2, L.ear_home[1] + dy, L.hooks[1], axis="Y", segs=24)
    zm = sum(lever_z(L, p)) / 2
    tip_y = rot_about_pivot(L, deg, L.x_wire, L.pivot[1])[1]
    comps["wire"] = G.cyl("wire", L.x_wire, zm, 0.05, tip_y + 1.0, L.wire_y[1] - 1.0, axis="Y", segs=12)
    rx, r = L.ret_post[0], p.spring_od / 2
    top = min(rot_about_pivot(L, deg, x, L.pivot[1] - arm_half(L, p, x))[1] for x in (rx - r, rx + r)) - 0.02
    comps["ret_spring"] = G.cyl("ret_spring", rx, zm, r, L.ret_post[1] + 1.0, top, axis="Y", segs=24)


def card(L, p, k):
    """Card k (0 = front) centred in its slice, its bottom on its ledge."""
    zc = L.z["pocket1"] - (k + 0.5) * L.slice_t
    pts = [(x, y + L.card_y0[k]) for x, y in G.outline(p.card_w, p.card_h, CARD_R, CARD_R, segs=8)]
    return G.prism(f"card_{k}", pts, zc - p.card_t / 2, zc + p.card_t / 2)


def screw(name, x, y, p):
    """M2 x 12 countersunk: a Ø3.8 x 90° head flush at z 0 and a Ø2.0 shank to screw_l."""
    rh, rs = 1.9, 1.0
    return G.revolve(name, x, y, [(0.0, 0.0), (rh, 0.0), (rs, rh - rs), (rs, p.screw_l), (0.0, p.screw_l)], 48)


def build(L, p):
    c, B = {}, L.boxes
    for name in ("xiao", "lipo", "buzzer", "reed"):
        c[name] = G.box(name, *B[name])
    u = L.usbc
    c["usbc"] = G.prism_xz("usbc", G.stadium(u.x, u.z, p.usbc_w, p.usbc_h), u.face_y, u.face_y + p.usbc_d)
    c["r502"] = G.cyl("r502", L.r502.cx, L.r502.cy, L.r502.d / 2, L.r502.z0, L.r502.z1, segs=64)
    top = L.z["bay_top"] + p.led_cbore
    c["led"] = G.combine(G.cyl("led", *L.led, p.led_d / 2, top - p.led_h, top, segs=32),
                         [G.cyl("led_flange", *L.led, p.led_flange / 2, top - p.led_h, top - p.led_h + 1.0, segs=32)],
                         "UNION")
    mx, my = L.magnet_rel
    zf = L.z["pocket1"] - p.fit
    c["magnet"] = G.cyl("magnet", mx, L.carriage_y0 + my, p.magnet[0] / 2, zf - p.magnet[1], zf, segs=32)
    c["pin"] = G.cyl("pin", L.pin.x_lock, L.pin.y, p.pin_d / 2, *L.pin.z, segs=24)

    zs = spring_slot(p)
    for key, side in (("foam_l", -1), ("foam_r", 1)):
        x, z = spring_axis(L, side)
        lo = G.box(key, x - 1.1, x + 1.1, *L.foam, L.z["pocket0"], z - zs / 2)
        c[key] = G.combine(lo, [G.box(key + "_hi", x - 1.1, x + 1.1, *L.foam, z + zs / 2, L.z["pocket1"])], "UNION")
    for key, part in (("foam_xiao", "xiao"), ("foam_lipo", "lipo")):
        x0, x1, y0, y1, _, _ = B[part]
        c[key] = G.box(key, x0, x1, y0, y1, L.z["seam"], L.z["seam"] + p.foam)
    for k, (x, y) in enumerate(L.screws):
        c[f"screw_{k + 1}"] = screw(f"screw_{k + 1}", x, y, p)
    for k in range(p.n_cards):
        c[f"card_{k}"] = card(L, p, k)
    moving_parts(c, L, p)
    return c
