"""MONO v3 - the one parameter block, and every position derived from it.

Plain Python, no bpy: the mechanism numbers and the Blender model both read
layout(Params()). Coordinates: origin at the bottom edge, centre, on the back
face. Viewed from the front, x points right, y up toward the card mouth and z
out of the front face. Millimetres, newtons and grams throughout.

Variants: dataclasses.replace(Params(), n_cards=7).
"""
import math
from dataclasses import dataclass
from types import SimpleNamespace as NS


@dataclass(frozen=True)
class Params:
    # cards and pocket
    n_cards: int = 6
    card_w: float = 53.98
    card_h: float = 85.60
    card_t: float = 0.76
    emboss: float = 0.46          # raised numbers on one embossed card
    card_clr: float = 0.35        # per side
    slack: float = 0.5
    recess: float = 2.0           # closed: the back card sits this far below the rim
    # print rules, stack, outline, seams
    fit: float = 0.20
    min_wall: float = 1.2
    min_skin: float = 0.6
    z_clear: float = 0.1
    back: float = 1.2
    septum: float = 0.6
    front: float = 1.2
    foam: float = 0.3             # tape under the XIAO and the LiPo
    swell: float = 0.4            # LiPo swelling allowance
    r_bottom: float = 7.5
    r_top: float = 3.0
    fillet: float = 0.8
    seam_chamfer: float = 0.3
    lap: float = 0.8
    lap_clr: float = 0.1
    rail: float = 1.0
    channel: float = 2.6
    wall_f: float = 1.6
    bottom: float = 1.5
    # screws: M2 x 12 countersunk self-tapping, from the back
    screw_l: float = 12.0
    csk_d: float = 4.0
    clear_d: float = 2.4
    pilot_d: float = 1.6
    boss_d: float = 4.4
    screw_y_bottom: float = 8.0
    screw_inset_top: float = 5.1
    # carriage, springs, damping
    base_h: float = 3.5
    step: float = 2.5
    travel: float = 28.0
    ear_l: float = 4.5
    overtravel: float = 0.3
    foam_t: float = 1.0
    stop_h: float = 2.0
    notch_pitch: float = 2.0
    spring_d: float = 0.23
    spring_od: float = 2.0
    spring_hook: float = 1.5
    spring_ti: float = 0.25
    pair_home: float = 5.0
    pair_top: float = 2.5
    grease_pa_s: float = 100.0
    # catch, lever, wire
    pin_d: float = 1.0
    pin_engage: float = 2.0
    pin_travel: float = 0.9
    engage: float = 0.6
    rel_clr: float = 0.15
    undercut_deg: float = 7.0
    ramp_deg: float = 35.0
    ledge_h: float = 1.4
    lever_ratio: float = 3.0
    lever_t: float = 2.0
    lever_root: float = 2.6
    lever_tip: float = 1.4
    mu: float = 0.3
    wire_pull: float = 1.47       # N, 0.1 mm 90 C nitinol
    return_n: float = 0.30        # N, the return spring referred to the lever tip
    wire_gap: float = 2.0
    wire_top_gap: float = 1.2
    wire_post_d: float = 2.0
    # components (r502_t, xiao_t and lipo are unverified: measure on arrival)
    xiao_l: float = 21.0
    xiao_w: float = 17.8
    xiao_t: float = 4.5
    pcb_t: float = 1.2
    usbc_w: float = 9.0
    usbc_h: float = 3.2
    usbc_d: float = 7.4
    usbc_proud: float = 0.6
    plug_shell: tuple = (8.4, 2.6, 6.65)
    plug_body: tuple = (12.2, 6.6, 20.0)
    usbc_min_engage: float = 5.0
    r502_d: float = 22.0
    r502_t: float = 5.5
    r502_frac: float = 0.735
    r502_lip: float = 0.5
    lipo: tuple = (30.5, 42.0, 4.2)          # w, l, t
    buzzer: tuple = (8.5, 8.5, 3.0)          # w, l, t
    buzzer_x0: float = -24.0
    duct_h: float = 0.7
    led_d: float = 3.0
    led_flange: float = 3.8
    led_h: float = 5.3
    led_cbore: float = 0.5
    pinhole_d: float = 1.6
    led_dish_gap: float = 1.5
    reed: tuple = (2.2, 8.0, 2.2)            # w, l, t
    magnet: tuple = (3.0, 1.0)               # d, t
    magnet_x: float = -4.5
    dish_d: float = 28.0
    dish_depth: float = 0.6
    # card retention, masses (g)
    nub_y0: float = 84.0
    nub_len: float = 7.0
    nub_interference: float = 0.15
    nub_slot: float = 0.6
    nub_web: float = 0.4
    m_card: float = 5.0
    m_carriage: float = 2.0


@dataclass(frozen=True)
class Layout:
    W: float
    L: float
    T: float
    bay: float
    z: dict                 # back_out pocket0 pocket1 seam bay_top front_out
    pocket_w: float
    pocket_d: float
    slice_t: float          # card k sits in z pocket1-(k+1)*slice_t .. pocket1-k*slice_t (k=0 front)
    screws: tuple           # (+,bottom) (-,bottom) (+,top) (-,top)
    screw_bite: float
    front_skin_over_pilot: float
    csk_edge_gap: float
    channel: tuple          # right side x0 x1 y0 y1; left is mirrored
    ear_home: tuple         # y0 y1
    foam: tuple
    shoulder: tuple
    rail: tuple
    notches: tuple
    hooks: tuple
    carriage_y0: float      # hanging on the pin
    travel: float
    card_y0: tuple
    card_tops_home: tuple
    pin: NS                 # x_lock x_rel y z(z0, z1)
    pivot: tuple
    short_arm: float
    release_deg: float
    ledge_tip_x: float
    x_wire: float
    wire_y: tuple
    wire_len: float
    ret_post: tuple
    window: tuple           # septum window x0 x1 y0 y1
    boxes: dict             # name -> (x0, x1, y0, y1, z0, z1)
    usbc: NS                # x z face_y
    r502: NS                # cx cy d z0 z1
    led: tuple
    dish: NS                # d depth R
    magnet_rel: tuple       # from the carriage bottom, in its front face
    nub: tuple              # y0 y1


def layout(p: Params = Params()) -> Layout:
    pocket_w = p.card_w + 2 * p.card_clr
    pocket_d = p.n_cards * p.card_t + p.slack
    lipo_w, lipo_l, lipo_t = p.lipo
    bay = max(p.dish_depth + p.r502_t + p.z_clear - p.front,
              p.foam + p.xiao_t + 0.2,
              p.foam + lipo_t + p.swell,
              p.led_h + p.z_clear - p.led_cbore)
    z1 = p.back + pocket_d
    seam = z1 + p.septum
    bay_top = seam + bay
    T = bay_top + p.front
    z = dict(back_out=0.0, pocket0=p.back, pocket1=z1, seam=seam, bay_top=bay_top, front_out=T)

    x_screw = pocket_w / 2 + p.min_skin + p.clear_d / 2
    W = max(2 * (x_screw + p.csk_d / 2 + p.fillet + p.min_skin),
            pocket_w + 2 * (p.rail + p.channel + p.min_wall))
    Lh = p.bottom + p.overtravel + p.base_h + (p.n_cards - 1) * p.step + p.card_h + p.recess
    yt = Lh - p.screw_inset_top
    screws = ((x_screw, p.screw_y_bottom), (-x_screw, p.screw_y_bottom), (x_screw, yt), (-x_screw, yt))

    channel = (pocket_w / 2 + p.rail, pocket_w / 2 + p.rail + p.channel,
               p.screw_y_bottom + p.clear_d / 2 + p.min_skin, yt - p.clear_d / 2 - p.min_skin)
    yc = p.bottom + p.overtravel
    ear0 = channel[2] + p.overtravel + p.fit
    ear_home = (ear0, ear0 + p.ear_l)
    foam = (ear_home[1] + p.travel, ear_home[1] + p.travel + p.foam_t)
    shoulder = (foam[1], foam[1] + p.stop_h)
    rail = (shoulder[1], channel[3])
    notches = tuple(channel[3] - 2.0 - k * p.notch_pitch for k in range(3))
    hooks = tuple(g - 0.45 for g in notches)
    card_y0 = tuple(yc + p.base_h + k * p.step for k in range(p.n_cards))

    pin_y = yc + p.ledge_h + p.pin_d / 2
    x_lock, x_rel = p.pin_travel / 2, -p.pin_travel / 2
    x_wire = -(W / 2 - p.wall_f - p.wire_gap)
    short = (x_lock - x_wire) / p.lever_ratio
    pivot = (x_lock, pin_y + short)
    wire_y = (pivot[1], yt - p.boss_d / 2 - p.wire_top_gap - p.wire_post_d / 2)
    win_clr = 0.15
    window = (x_rel - p.pin_d / 2 - p.rel_clr, x_lock + p.pin_d / 2 + p.rel_clr,
              pin_y - p.pin_d / 2 - p.overtravel - win_clr, pin_y + p.pin_d / 2 + win_clr)

    xiao_x1 = W / 2 - p.r_bottom
    bw, bl, bt = p.buzzer
    rw, rl, rt = p.reed
    boxes = dict(
        xiao=(xiao_x1 - p.xiao_w, xiao_x1, p.bottom + 0.1, p.bottom + 0.1 + p.xiao_l,
              seam + p.foam, seam + p.foam + p.xiao_t),
        lipo=(x_wire + 1.5, x_wire + 1.5 + lipo_w, pivot[1] + 3.6, pivot[1] + 3.6 + lipo_l,
              seam + p.foam, seam + p.foam + lipo_t),
        buzzer=(p.buzzer_x0, p.buzzer_x0 + bw, p.bottom + 0.2, p.bottom + 0.2 + bl,
                bay_top - p.duct_h - bt, bay_top - p.duct_h),
        reed=(p.magnet_x - rw / 2, p.magnet_x + rw / 2, p.bottom + 0.5, p.bottom + 0.5 + rl,
              seam + p.z_clear, seam + p.z_clear + rt),
    )
    xb = boxes["xiao"]
    r502_cy = p.r502_frac * Lh
    r502_z1 = T - p.dish_depth                      # the sensor face sits at the bottom of the dish
    return Layout(
        W=W, L=Lh, T=T, bay=bay, z=z,
        pocket_w=pocket_w, pocket_d=pocket_d, slice_t=pocket_d / p.n_cards,
        screws=screws, screw_bite=p.screw_l - seam, front_skin_over_pilot=T - (p.screw_l + 0.1),
        csk_edge_gap=W / 2 - (x_screw + p.csk_d / 2),
        channel=channel, ear_home=ear_home, foam=foam, shoulder=shoulder, rail=rail,
        notches=notches, hooks=hooks,
        carriage_y0=yc, travel=p.travel, card_y0=card_y0,
        card_tops_home=tuple(y + p.card_h for y in card_y0),
        pin=NS(x_lock=x_lock, x_rel=x_rel, y=pin_y, z=(z1 - p.fit - p.pin_engage, seam + p.z_clear + p.lever_t)),
        pivot=pivot, short_arm=short, release_deg=math.degrees(p.pin_travel / short),
        ledge_tip_x=x_lock + p.pin_d / 2 - p.engage,
        x_wire=x_wire, wire_y=wire_y, wire_len=wire_y[1] - wire_y[0],
        ret_post=(-10.0, p.bottom + 1.0), window=window, boxes=boxes,
        usbc=NS(x=(xb[0] + xb[1]) / 2, z=xb[4] + p.pcb_t + p.usbc_h / 2, face_y=xb[2] - p.usbc_proud),
        r502=NS(cx=0.0, cy=r502_cy, d=p.r502_d, z0=r502_z1 - p.r502_t, z1=r502_z1),
        led=(0.0, r502_cy - p.dish_d / 2 - p.led_dish_gap),
        dish=NS(d=p.dish_d, depth=p.dish_depth, R=((p.dish_d / 2) ** 2 + p.dish_depth ** 2) / (2 * p.dish_depth)),
        magnet_rel=(p.magnet_x, p.ledge_h + p.pin_d / 2),
        nub=(p.nub_y0, p.nub_y0 + p.nub_len),
    )
