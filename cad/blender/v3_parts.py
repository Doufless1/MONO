"""MONO v3 - the printed parts, each one closed solid built from the layout.

front_shell: the electronics tub, face up, with its lap skirt, bay, bosses,
cradles, lever posts, sensor seat, pinhole, port and sound slots.
"""
import math

import v3_mesh as G
from mathutils import Matrix
from v3_components import lever_z, rot_about_pivot, spring_slot

POST_D = 1.6          # lock and release stop posts
ARM_W = 2.6           # the lever's short arm, wide in x
STOP_S = 9.0          # the stops meet the short arm this far below the pivot, where the force is smallest
RIB = 0.8             # cradle ribs and locating posts
GAP = 0.2             # clearance from a part to its locating posts
SLOTS = ((-22.0, -20.8), (-20.1, -18.9), (-18.2, -17.0))   # sound slots in the bottom wall (x)


def stop_posts(L):
    """(x, y) of the lock post (on the short arm's +x side at 0 deg) and the release post (its -x side at -release)."""
    px, py = L.pivot
    off = ARM_W / 2 + POST_D / 2
    return (px + off, py - STOP_S), rot_about_pivot(L, -L.release_deg, px - off, py - STOP_S)


def _corner_post(name, cx, cy, sx, sy, z0, z1, leg=2.0):
    """L-shaped locating post outside a box's corner (cx, cy); (sx, sy) point away from the box."""
    out = cx + sx * GAP, cx + sx * (GAP + RIB)
    a = G.box(name, min(cx - sx * leg, out[1]), max(cx - sx * leg, out[1]),
              min(cy + sy * GAP, cy + sy * (GAP + RIB)), max(cy + sy * GAP, cy + sy * (GAP + RIB)), z0, z1)
    b = G.box(name + "_b", min(out), max(out), min(cy - sy * leg, cy + sy * (GAP + RIB)),
              max(cy - sy * leg, cy + sy * (GAP + RIB)), z0, z1)
    return G.combine(a, [b], "UNION")


def _corner_posts(name, box, z_of):
    x0, x1, y0, y1 = box[:4]
    return [_corner_post(f"{name}{i}", cx, cy, sx, sy, *z_of(sx, sy))
            for i, (cx, cy, sx, sy) in enumerate(((x0, y0, -1, -1), (x1, y0, 1, -1), (x0, y1, -1, 1), (x1, y1, 1, 1)))]


def front_shell(L, p):
    z, T, W, H = L.z, L.T, L.W, L.L
    seam, top = z["seam"], z["bay_top"]
    lip0, c, xm = seam - p.lap, p.seam_chamfer, L.channel[0]
    sh = G.slab("front", W, H, lip0, T, p.r_bottom, p.r_top, lo=("chamfer", c), hi=("fillet", p.fillet))
    # lap skirt on the bottom and sides (and the top beside the mouth), butt joint with its own chamfer across the mouth
    G.combine(sh, [
        G.slab("f_lapin", W, H, lip0 - 1, seam, p.r_bottom, p.r_top, inset=p.lap),
        G.box("f_mouth", -xm, xm, H - 2.0, H + 1.0, lip0 - 1, seam),
        G.prism_yz("f_mouth_ch", [(H - c - 0.5, seam - 0.5), (H + 0.5, seam - 0.5), (H + 0.5, seam + c + 0.5)], -xm, xm),
        G.slab("f_bay", W, H, seam - 1, top, p.r_bottom, p.r_top, inset=p.wall_f),
    ], "DIFFERENCE")

    zp, zin, zlv = seam + p.z_clear, top + 0.05, seam + p.z_clear + p.lever_t
    px, py = L.pivot
    (lx, ly), (rx, ry) = stop_posts(L)
    adds = [G.cyl(f"f_boss{k}", x, y, p.boss_d / 2, seam, zin) for k, (x, y) in enumerate(L.screws)]
    adds += [G.cyl("f_pivot", px, py, 1.8, zlv, zin), G.cyl("f_pivot_pin", px, py, 1.2, zp, zlv + 0.05),
             G.cyl("f_stop_lock", lx, ly, POST_D / 2, zp, zin), G.cyl("f_stop_rel", rx, ry, POST_D / 2, zp, zin),
             G.cyl("f_ret_post", *L.ret_post, p.wire_post_d / 2, zp, zin),
             G.cyl("f_wire_post", L.x_wire, L.wire_y[1], p.wire_post_d / 2, zp, zin)]
    # XIAO: 0.2 standoff ribs on its top, L posts at its corners down to its board
    x0, x1, y0, y1, _, xt = L.boxes["xiao"]
    adds += [G.box("f_xiao_r0", x0 + 1.0, x0 + 1.0 + RIB, y0 + 2.0, y1 - 2.0, xt, zin),
             G.box("f_xiao_r1", x1 - 1.0 - RIB, x1 - 1.0, y0 + 2.0, y1 - 2.0, xt, zin)]
    adds += _corner_posts("f_xiao_c", L.boxes["xiao"], lambda sx, sy: (seam + p.foam + 0.3, zin))
    # LiPo: corner posts; the lower two and the two beside the wire stop above the lever and the wire
    adds += _corner_posts("f_lipo_c", L.boxes["lipo"],
                          lambda sx, sy: (zlv + p.z_clear if (sy < 0 or sx < 0) else seam + p.foam + 0.3, zin))
    # reed: a rib each side, a cross-rib on its top
    r0, r1, ry0, ry1, _, rt = L.boxes["reed"]
    adds += [G.box("f_reed_l", r0 - 0.1 - RIB, r0 - 0.1, p.bottom, ry1 + 0.1, zp, zin),
             G.box("f_reed_r", r1 + 0.1, r1 + 0.1 + RIB, p.bottom, ry1 + 0.1, zp, zin),
             G.box("f_reed_x", r0 - 0.1, r1 + 0.1, (ry0 + ry1) / 2 - 0.5, (ry0 + ry1) / 2 + 0.5, rt, zin)]
    # buzzer duct: side ribs and an end rib on the buzzer's top close the 0.7 gap into a channel to the slots
    b0, b1, by0, by1, _, bt = L.boxes["buzzer"]
    sx0, sx1 = SLOTS[0][0] - RIB, SLOTS[-1][1] + RIB
    adds += [G.box("f_duct_l", sx0 - RIB, sx0, p.bottom, by1, bt, zin),
             G.box("f_duct_r", sx1, sx1 + RIB, p.bottom, by1, bt, zin),
             G.box("f_duct_e", sx0 - RIB, sx1 + RIB, by1 - RIB, by1, bt, zin)]
    G.combine(sh, adds, "UNION")

    s, (lx, ly) = L.r502, L.led
    cuts = [G.cyl(f"f_pilot{k}", x, y, p.pilot_d / 2, seam - 1, p.screw_l + 0.1, segs=32) for k, (x, y) in enumerate(L.screws)]
    cuts += [G.cyl("f_r502", s.cx, s.cy, s.d / 2 + 0.2, top - 1, s.z1, segs=128),
             G.cyl("f_r502_lip", s.cx, s.cy, s.d / 2 - p.r502_lip, s.z1 - 0.01, T + 1, segs=128),
             G.cap_cutter("f_dish", s.cx, s.cy, T, p.dish_d, p.dish_depth),
             G.cyl("f_pinhole", lx, ly, p.pinhole_d / 2, top, T + 1, segs=32),
             G.cyl("f_led_cbore", lx, ly, (p.led_d + 0.2) / 2, top - 0.5, top + p.led_cbore, segs=48),
             G.cap_cutter("f_logo", 0.0, 12.0, T, 2.5, 0.3, segs=48)]
    u = L.usbc
    cuts.append(G.prism_xz("f_usb", G.stadium(u.x, u.z, p.usbc_w + 0.4, p.usbc_h + 0.4), -1.0, p.wall_f + 0.5))
    cuts.append(G._skin("f_usb_ch", [[(x, y, zz) for x, zz in G.stadium(u.x, u.z, p.usbc_w + 0.4, p.usbc_h + 0.4, off)]
                                     for y, off in ((-0.5, c + 0.5), (c, 0.0))]))
    cuts += [G.box(f"f_slot{k}", a, b, -1.0, p.wall_f + 0.5, bt, top) for k, (a, b) in enumerate(SLOTS)]
    G.combine(sh, cuts, "DIFFERENCE")
    return sh


NUB_Y = 90.25          # nub centre, in the middle of y 89.5-91.0
WEB = 0.4              # breakaway print web at a finger's tip


def notch_z(L, p):
    """z range of the anchor notches: clear of both laps and a lap's width beyond each."""
    return L.z["pocket0"] + p.lap + 0.9, L.z["seam"] - p.lap - 0.9


def finger(L, p, s):
    """(x0, x1, y0, y1, z0, z1) of the nub finger in the right (+1) or left (-1) rail."""
    x0, x1 = sorted((s * L.pocket_w / 2, s * L.channel[0]))
    z0 = L.z["pocket0"] + 0.1
    return x0, x1, p.nub_y0, p.nub_y0 + p.nub_len, z0, z0 + L.pocket_d - 0.1 - p.nub_slot


def web(L, p, s):
    x0, x1, _, y1, _, z1 = finger(L, p, s)
    xc = (x0 + x1) / 2
    return xc - WEB / 2, xc + WEB / 2, y1 - WEB, y1, z1, L.z["pocket1"]


def _pocket_outline(L, p):
    """The pocket in xy: x within +-pocket_w/2 from y `bottom` out past the mouth, its lower corners on the
    outline inset by `bottom`, so the wall there is never thinner than at the bottom edge."""
    cx, cy, R, xp = L.W / 2 - p.r_bottom, p.r_bottom, p.r_bottom - p.bottom, L.pocket_w / 2
    t1 = -math.degrees(math.acos((xp - cx) / R))
    right = [(cx + R * math.cos(math.radians(-90 + (t1 + 90) * i / 12)),
              cy + R * math.sin(math.radians(-90 + (t1 + 90) * i / 12))) for i in range(13)]
    right[-1] = (xp, right[-1][1])
    right.append((xp, L.L + 1.0))
    return right + [(-x, y) for x, y in reversed(right)]


def frame(L, p):
    z, W, H = L.z, L.W, L.L
    z0, z1, seam = z["pocket0"], z["pocket1"], z["seam"]
    c, d, xm, xp = p.seam_chamfer, p.lap + p.lap_clr, L.channel[0], L.pocket_w / 2
    lo_s, hi_s = z0 + p.lap, seam - p.lap
    fr = G.slab("frame", W, H, lo_s, hi_s, p.r_bottom, p.r_top, lo=("chamfer", c), hi=("chamfer", c))
    G.combine(fr, [G.slab("fr_lo", W, H, z0, lo_s + 0.05, p.r_bottom, p.r_top, inset=d, segs=32),
                   G.slab("fr_hi", W, H, hi_s - 0.05, seam, p.r_bottom, p.r_top, inset=d, segs=32),
                   G.box("fr_mouth", -xm, xm, H - 2.0, H, z0, seam)], "UNION")
    cuts = [G.prism("fr_pocket", _pocket_outline(L, p), z0 - 1.0, z1),
            G.box("fr_window", *L.window, z1 - 0.5, seam + 0.5),
            G.prism_yz("fr_mouth_ch", [(H - 0.8, z1 - 0.3), (H + 0.3, z1 - 0.3), (H + 0.3, z1 + 0.8)], -xp, xp)]
    cuts += [G.cyl(f"fr_screw{k}", x, y, p.clear_d / 2, z0 - 1.0, seam + 1.0, segs=32) for k, (x, y) in enumerate(L.screws)]
    nz0, nz1 = notch_z(L, p)
    cx0, cx1, cy0, cy1 = L.channel
    for s in (1, -1):
        def X(*xs):
            return [s * v for v in xs]
        a, b = sorted(X(cx0, cx1))
        cuts.append(G.box(f"fr_chan{s}", a, b, cy0, cy1, z0 - 1.0, z1))
        a, b = sorted(X(xp - 0.01, cx0 + 0.01))
        cuts.append(G.box(f"fr_rail_cut{s}", a, b, cy0, L.rail[0], z0 - 1.0, z1))
        cuts.append(G.prism(f"fr_lead{s}", [(s * (xp - 0.3), L.rail[0] - 0.3), (s * (xp + 0.8), L.rail[0] - 0.3),
                                             (s * (xp - 0.3), L.rail[0] + 0.8)], z0 - 1.0, z1))
        cuts.append(G.prism(f"fr_mouth_side{s}", [(s * (xp - 0.3), H - 0.8), (s * (xp - 0.3), H + 0.3),
                                                   (s * (xp + 0.8), H + 0.3)], z0 - 1.0, z1))
        for k, yn in enumerate(L.notches):
            a, b = sorted(X(cx1 - 0.01, cx1 + 0.5))
            cuts.append(G.box(f"fr_notch{s}{k}", a, b, yn - 0.45, yn + 0.45, nz0, nz1))
        f0, f1, fy0, fy1, fz0, fz1 = finger(L, p, s)
        cuts += [G.box(f"fr_slot_sep{s}", f0 - 0.01, f1 + 0.01, fy0, fy1 + WEB, fz1, z1),
                 G.box(f"fr_slot_tip{s}", f0 - 0.01, f1 + 0.01, fy1, fy1 + WEB, z0 - 1.0, z1),
                 G.box(f"fr_slot_bot{s}", f0 - 0.01, f1 + 0.01, fy0, fy1 + WEB, z0 - 1.0, fz0)]
    G.combine(fr, cuts, "DIFFERENCE")
    zs = spring_slot(p) / 2
    zc = (z0 + z1) / 2
    adds = []
    for s in (1, -1):
        # 0.05 into the rail's start, so shoulder and rail fuse instead of kissing along one edge (an STL
        # welds that edge into a non-manifold one)
        a, b = sorted((s * (cx0 - 0.05), s * (cx1 + 0.05)))
        sy0, sy1 = L.shoulder[0], L.shoulder[1] + 0.05
        adds += [G.box(f"fr_sh_lo{s}", a, b, sy0, sy1, z0, zc - zs),
                 G.box(f"fr_sh_hi{s}", a, b, sy0, sy1, zc + zs, z1 + 0.05)]
        f0, f1, _, _, fz0, fz1 = finger(L, p, s)
        adds.append(G.cyl(f"fr_nub{s}", s * xp, NUB_Y, 0.5, fz0, fz1, segs=24))
        w = web(L, p, s)
        adds.append(G.box(f"fr_web{s}", w[0], w[1], w[2], w[3], w[4] - 0.01, w[5] + 0.01))
    G.combine(fr, adds, "UNION")
    return fr


def back_plate(L, p):
    W, H, z0 = L.W, L.L, L.z["pocket0"]
    c, xm, rh = p.seam_chamfer, L.channel[0], p.clear_d / 2
    bp = G.slab("back", W, H, 0.0, z0, p.r_bottom, p.r_top, lo=("fillet", p.fillet))
    lip = G.slab("bk_lip", W, H, z0 - 0.05, z0 + p.lap, p.r_bottom, p.r_top, hi=("chamfer", c))
    G.combine(lip, [G.slab("bk_lip_in", W, H, z0 - 1.0, z0 + p.lap + 1.0, p.r_bottom, p.r_top, inset=p.lap),
                    G.box("bk_lip_m", -xm, xm, H - 3.0, H + 1.0, z0 - 1.0, z0 + p.lap + 1.0)], "DIFFERENCE")
    G.combine(bp, [lip], "UNION")
    cuts = [G.revolve(f"bk_csk{k}", x, y, [(0.0, -0.5), (p.csk_d / 2 + 0.5, -0.5), (rh, p.csk_d / 2 - rh),
                                           (rh, z0 + 1.0), (0.0, z0 + 1.0)], 48) for k, (x, y) in enumerate(L.screws)]
    cuts.append(G.prism_yz("bk_mouth", [(H - 0.6, z0 + 0.3), (H + 0.3, z0 + 0.3), (H + 0.3, z0 - 0.6)],
                           -L.pocket_w / 2, L.pocket_w / 2))
    G.combine(bp, cuts, "DIFFERENCE")
    return bp


def _carriage_footprint(L, p, y0, top):
    """x within the pocket less `fit`, lower corners on arcs that clear the pocket's corners even resting on the bottom."""
    xh, cx, r = L.pocket_w / 2 - p.fit, L.W / 2 - p.r_bottom, p.r_bottom - p.bottom - p.fit
    cy = y0 + r
    t1 = -math.degrees(math.acos((xh - cx) / r))
    right = [(cx + r * math.cos(math.radians(-90 + (t1 + 90) * i / 12)),
              cy + r * math.sin(math.radians(-90 + (t1 + 90) * i / 12))) for i in range(13)]
    right[-1] = (xh, right[-1][1])
    right.append((xh, top))
    return right + [(-x, y) for x, y in reversed(right)]


def catch_outline(L, p):
    """The catch cut in the carriage's front face, in (x, y) with the carriage hanging: release groove, ledge with
    its 7 deg undercut and 35 deg closing ramp, and the pin pocket above."""
    xa, xb, xt, h, y0 = L.window[0], L.window[1], L.ledge_tip_x, p.ledge_h, L.carriage_y0
    ramp = (xb - xt) * math.tan(math.radians(p.ramp_deg))
    under = h - (xb - xt) * math.tan(math.radians(p.undercut_deg))
    top = L.pin.y - y0 + p.pin_d / 2 + p.overtravel + 0.15
    return [(x, y0 + y) for x, y in ((xa, -1.0), (xb, -1.0), (xb, 0.0), (xt, ramp), (xt, h), (xb, under),
                                     (xb, top), (xa, top))]


def carriage(L, p):
    """Card staircase, ears into the channels, the catch, the magnet pocket and the spring-end slots."""
    z0, z1, y0 = L.z["pocket0"] + p.fit, L.z["pocket1"] - p.fit, L.carriage_y0
    xh, zs = L.pocket_w / 2 - p.fit, [L.z["pocket1"] - k * L.slice_t for k in range(p.n_cards + 1)]
    tops = [p.base_h + k * p.step for k in range(p.n_cards)]
    prof = [(y0, z0), (y0 + tops[-1], z0)]
    for k in range(p.n_cards - 1, 0, -1):
        prof += [(y0 + tops[k], zs[k]), (y0 + tops[k - 1], zs[k])]
    prof += [(y0 + tops[0], z1), (y0, z1)]
    car = G.prism_yz("carriage", prof, -xh, xh)
    G.combine(car, [G.prism("car_fp", _carriage_footprint(L, p, y0, y0 + tops[-1] + 5.0), z0 - 1.0, z1 + 1.0)], "INTERSECT")
    e0, e1, eo = L.ear_home[0], L.ear_home[1], L.channel[1] - p.fit
    zc = (L.z["pocket0"] + L.z["pocket1"]) / 2
    G.combine(car, [G.box("car_ear_r", xh, eo, e0, e1, z0, z1), G.box("car_ear_l", -eo, -xh, e0, e1, z0, z1)], "UNION")
    mx, my = L.magnet_rel
    sx, rm = (L.channel[0] + L.channel[1]) / 2, (p.magnet[0] + 0.1) / 2
    cuts = [G.prism("car_catch", catch_outline(L, p), z1 - 2.2, z1 + 0.5),
            G.cyl("car_magnet", mx, y0 + my, rm, z1 - p.magnet[1], z1 + 0.5, segs=32),
            # the step-0 ledge would leave a 0.05 sliver over the magnet: open it instead (card 0 rides 0.1 above)
            G.box("car_mag_slot", mx - rm, mx + rm, y0 + my, y0 + tops[0] + 0.5, zs[1], z1 + 0.5)]
    for s in (-1, 1):   # spring end: a slot for its loop (in the y-z plane) and a blind cross-hole for a 0.8 pin
        cuts += [G.cyl(f"car_hook{s}", e1 - 0.8, zc, 0.4, *sorted((s * (xh + 0.6), s * (eo + 0.5))), axis="X", segs=24),
                 G.box(f"car_slot{s}", *sorted((s * (sx - 0.3), s * (sx + 0.3))), e1 - 1.6, e1 + 0.5, zc - 0.95, zc + 0.95)]
    G.combine(car, cuts, "DIFFERENCE")
    return car


def anchor_turn(L):
    """Turning 180 deg about the y axis through the channels' mid-height: right anchor to left."""
    zc = (L.z["pocket0"] + L.z["pocket1"]) / 2
    return Matrix.Translation((0, 0, zc)) @ Matrix.Rotation(math.pi, 4, 'Y') @ Matrix.Translation((0, 0, -zc))


def anchor(L, p, side):
    """The spring's top anchor in notch 1: a block in the channel, a tooth into the notch, a hook hole along x.
    The tooth is centred on the channel's mid-height, so the left anchor is the right one turned over."""
    z0, z1, zc = L.z["pocket0"] + p.fit, L.z["pocket1"] - p.fit, (L.z["pocket0"] + L.z["pocket1"]) / 2
    x0, x1, yn = L.channel[0] + 0.1, L.channel[1] - 0.1, L.notches[1]
    nz0, nz1 = notch_z(L, p)
    h = min(zc - nz0, nz1 - zc) - 0.1
    a = G.box("anchor_r", x0, x1, yn - 1.5, yn + 1.5, z0, z1)
    G.combine(a, [G.box("anc_tooth", x1 - 0.01, x1 + 0.5, yn - 0.4, yn + 0.4, zc - h, zc + h)], "UNION")
    sx = (L.channel[0] + L.channel[1]) / 2   # loop slot from below; the pin goes in from the rail side, blind
    G.combine(a, [G.cyl("anc_hook", L.hooks[1], zc, 0.4, x0 - 0.5, x1 - 0.3, axis="X", segs=24),
                  G.box("anc_slot", sx - 0.3, sx + 0.3, yn - 2.0, L.hooks[1] + 0.6, zc - 0.95, zc + 0.95)], "DIFFERENCE")
    if side < 0:
        G.bake(G.transform(a, anchor_turn(L)))
        a.name = a.data.name = "anchor_l"
    return a


def lever(L, p):
    """The latch lever, locked. A hub turns on the shell's pivot pin; the short arm runs down to the press-fit pin; the
    long arm tapers to the wire's crimp post, which stands 1.5 tall on a 0.5 pad so the wire's loop sits around it at
    the wire's height; the return spring hooks a hole on the long arm's centreline."""
    px, py = L.pivot
    z0, z1 = lever_z(L, p)
    xp, yp, xw = L.pin.x_lock, L.pin.y, L.x_wire
    hr, ht = p.lever_root / 2, p.lever_tip / 2
    lev = G.cyl("lever", px, py, 2.0, z0, z1, segs=48)
    G.combine(lev, [G.box("lv_short", xp - ARM_W / 2, xp + ARM_W / 2, yp, py, z0, z1),
                    G.cyl("lv_short_end", xp, yp, ARM_W / 2, z0, z1, segs=32),
                    G.prism("lv_long", [(xp, py - hr), (xw, py - ht), (xw, py + ht), (xp, py + hr)], z0, z1),
                    G.cyl("lv_pad", xw, py, ht, z0, z0 + 0.5, segs=24)], "UNION")
    G.combine(lev, [G.box("lv_thin", xw - 1.0, xw + 1.2, py - 1.0, py + 1.0, z0 + 0.5, z1 + 0.5)], "DIFFERENCE")
    G.combine(lev, [G.cyl("lv_post", xw, py, 0.6, z0 + 0.49, z1, segs=24)], "UNION")
    G.combine(lev, [G.cyl("lv_bore", px, py, 1.35, z0 - 0.5, z1 + 0.5, segs=48),
                    G.cyl("lv_press", xp, yp, 0.475, z0 - 0.5, z1 + 0.5, segs=24),
                    G.cyl("lv_ret", L.ret_post[0], py, 0.4, z0 - 0.5, z1 + 0.5, segs=24)], "DIFFERENCE")
    return lev
