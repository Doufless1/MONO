# MONO v3 Pop-out Wallet (Blender) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Model the MONO v3 pop-out wallet in Blender from one parameter block: three printed shells, the carriage, the wire-released catch and every component envelope. Deliver a pass/fail fit-check suite, print-ready STLs, a .blend, renders and build notes.

**Architecture:** `cad/blender/v3_params.py` is plain Python. It turns the parameter block into a `Layout` that holds every position. `v3_mechanism.py` computes the springs, catch, wire, card retention and rise time from that layout. The Blender modules turn the layout into meshes:
- `v3_mesh`, the geometry kernel;
- `v3_components`, the bought parts and cards;
- `v3_parts`, the printed parts.

`v3_checks` is the digital mock-up. `mono_v3.py` builds, poses, exports and reports. `tests/test_cad_v3.py` runs inside Blender, and plain `python` re-launches it there. It uses the PASS/FAIL style of `tests/test_cad.py`.

**Tech Stack:** Blender 5.1.1 with its bundled Python 3.13, bmesh, the Boolean modifier with the Manifold solver, `mathutils.bvhtree`, and EEVEE for renders. CI runs on GitHub Actions, ubuntu-latest.

**Spec:** `docs/superpowers/specs/2026-12-07-mono-v3-popout-wallet-design.md`

## Global Constraints

- **Cards:** six ISO cards (53.98 × 85.60 × 0.76 mm), flat-printed. One embossed card (raised numbers, ~0.46 mm) fits within the 0.5 mm slack.
- **Outside:** only the fingerprint sensor, a pinhole status light and the USB-C port show. No slider, no visible screws on the front.
- **Printing:** printable on a home FDM printer in PETG, with no supports on cosmetic faces.
- **One parameter block:** every part and every component envelope comes from it. Fit checks run in Blender and are reported as a pass/fail list.
- **Print rules:** FIT 0.20 mm slip fit, 1.2 mm minimum structural wall, 0.6 mm minimum skin.
- **v2 stays as it is:** v3 sits beside it, so `cad/mono_wallet_cad.py`, `cad/dmu.py`, `cad/stl/` and `tests/test_cad.py` are not touched.
- **Pins the later projects inherit:** D1 home sensor, D2 R502 wake, D3 wire driver, D4 buzzer, D5 LED, D6/D7 R502 UART. The wire is powered from BAT+ through its transistor.
- **Blender setup:** units are mm (scene `scale_length` 0.001); booleans use the MANIFOLD solver; Blender 5.1.1.
- **Commits:** none, and no pushes, without the user's go-ahead. Each task ends at a green checkpoint that is ready to commit.

## Decisions this plan makes

These are the builder's calls and corrections to the spec. Each one is pinned by a test.

1. **Size: 65.08 × 105.40 × 13.06 mm** (spec: about 62 × 104 × 12.9).
   - **Thickness:** the bay must be 5.0 mm, not 4.8. Both the 5.5 mm R502 under its 0.6 mm dish and the 4.5 mm XIAO on 0.3 mm foam need 5.0.
   - **Width:** set by the screws beside the pocket. Each countersink needs a 0.8 mm fillet and a 0.6 mm skin to the edge.
   - **Length:** set by the catch, which needs a 3.5 mm carriage base and 0.3 mm overtravel.
2. **Three shells stacked from the front face down:** front shell (electronics), card frame (septum included, open at the back), back plate.
   - With only two halves, the pocket would be closed on every side but the mouth, so the carriage and its ears could not go in.
   - Assembly never needs flipping a loaded part.
   - The seams are 0.8 mm lap joints on the bottom and both sides, and butt joints across the mouth. The laps align the shells, hide warp gaps and print without support. Each visible seam gets a 0.3 mm V-chamfer.
3. **Screws: 4 × M2 × 12 countersunk self-tapping**, from the back through the plate and the frame into bosses in the front shell.
   - The heads sit flush inside the 1.2 mm plate. A counterbore would have clamped nothing.
   - Bite is 5.14 mm; the front skin over each pilot hole is 0.96 mm.
4. **Catch:**
   - A Ø1 steel pin slides in X on a 3:1 bell crank (short arm 9.80 mm, swing 5.26°).
   - The ledge has a 7° undercut and a 35° closing ramp: engagement 0.6, release clearance 0.30, overtravel 0.3.
  - The wire pulls up on the lever's tip. A return spring pulls the long arm back toward lock from a post near the catch (x −10), because the bottom-left screw boss sits right under the tip. Stops limit the swing at lock and at release.
   - The long arm tapers from 2.6 to 1.4 mm deep, so a fully blocked 3 N pull stays ≤ 40 MPa.
5. **Bay layout**, mirrored from the spec's sketch:
   - XIAO bottom-right, so its antenna end faces empty bay.
   - Wire up the left wall, in free air.
   - LiPo above the lever's swept arm.
   - R502 centred at 73.5 % of the length.
   - 8 mm glass reed switch beside the catch, with its magnet in the carriage.
   - Sound slots and USB-C on the bottom edge.
6. **Card retention:**
   - The spec's "nubs" are 7 mm flexible fingers cut into each rail. They press the card edges by 0.15 mm, giving 0.57 N of friction (1.8 × the weight of six cards).
   - A 0.4 mm web at each finger's tip lets it print as a bridge; the builder cuts it once.
   - The carriage's side fences are dropped, because the rails guide the card edges at every position.
7. **Springs:**
   - 0.23 mm music wire, OD 2.0, 112 coils, about 29 mm free length.
   - Together they pull 4.97 N at home and 2.48 N at the top.
   - Three notches 2 mm apart move the pair force by about ±0.18 N.
   - Damping grease goes on the ears only; the predicted rise is 0.40 s.

## Review Focus

1. **Real parts measuring differently from the listings** (R502 5.0–6.0 mm tall, XIAO 4.3 mm): the model re-flows and every fit check still passes. Tested in Task 8 `regen`.
2. **A printer that needs a looser fit (FIT 0.30):** the wallet still assembles, sweeps and latches. Tested in Task 8 `regen`.
3. **Upside down with the cards up, with any number of cards:** the cards stay in, and the rise stays within 0.25–0.6 s for 0–6 cards. Tested in Tasks 1 and 6.
4. **A drop or knock while locked:** the catch does not fire, whichever way the shock comes. Tested in Task 7.
5. **Grease and edges near the cards:** no card comes within 1.0 mm of a greased face or crosses an unchamfered edge, at any position. Tested in Tasks 5 and 6.

## Coordinates and layout

The origin is at the bottom edge, centre, on the back face. Viewed from the front, x points right, y points up toward the mouth, and z points out of the front face.

`layout(Params())` returns exactly these values, and Task 1 pins them:

| `Layout` field | Value (mm) |
|---|---|
| `W`, `L`, `T`, `bay` | 65.08, 105.40, 13.06, 5.00 |
| `z` | back_out 0 · pocket0 1.20 · pocket1 6.26 · seam 6.86 · bay_top 11.86 · front_out 13.06 |
| `pocket_w`, `pocket_d`, `slice_t` | 54.68, 5.06, 0.8433. Card k sits in z `pocket1−(k+1)·slice_t … pocket1−k·slice_t`; k = 0 is the front card. |
| `screws` | (+29.14, 8.00), (−29.14, 8.00), (+29.14, 100.30), (−29.14, 100.30), in that order |
| `channel` (right side; left mirrored) | x 28.34–30.94, y 9.80–98.50 |
| `ear_home`, `foam`, `shoulder`, `rail` | y 10.30–14.80 · 42.80–43.80 · 43.80–45.80 · 45.80–98.50 |
| `notches`, `hooks` | y 96.50, 94.50, 92.50 · 96.05, 94.05, 92.05 |
| `carriage_y0`, `travel`, `card_y0` | 1.80 (hanging on the pin), 28.0, 5.30 + 2.50·k |
| `pin` | x_lock 0.45, x_rel −0.45, y 3.70, z 4.06–8.96 |
| `pivot`, `release_deg`, `ledge_tip_x` | (0.45, 13.50), 5.26, 0.35 |
| `x_wire`, `wire_y`, `ret_post` | −28.94 · 13.50–95.90 · (−10.00, 2.50); the return spring hooks the long arm at x −10.00 |
| `window` (septum) | x −1.10..1.10, y 2.75..4.35 |
| `boxes` (x, y, z ranges) | **xiao:** 7.24–25.04, 1.60–22.60, 7.16–11.66<br>**lipo:** −27.44–3.06, 17.10–59.10, 7.16–11.36<br>**buzzer:** −24.00–−15.50, 1.70–10.20, 8.16–11.16<br>**reed:** −5.60–−3.40, 2.00–10.00, 6.96–9.16 |
| `usbc` | x 16.14, z 9.96, receptacle face at y 1.00 |
| `r502`, `led`, `dish` | **r502:** centre (0, 77.47), Ø22, z 6.96–12.46<br>**led:** (0, 61.97)<br>**dish:** Ø28 × 0.6 spherical cap |
| `magnet_rel`, `nub` | **magnet_rel:** (−4.50, 1.90) from the carriage bottom, in its front face<br>**nub:** y 84.0–91.0 in each rail |

## Files

| File | Responsibility |
|---|---|
| `cad/blender/v3_params.py` | `Params`, the one parameter block, and `layout()`. No bpy. |
| `cad/blender/v3_mechanism.py` | Springs, catch, wire, retention, rise time. No bpy. |
| `cad/blender/v3_launch.py` | Finds Blender 5.1 and re-runs a script inside it. No bpy. |
| `cad/blender/v3_mesh.py` | Geometry kernel: primitives, booleans, measurement, STL I/O. |
| `cad/blender/v3_components.py` | Bought parts and cards as envelopes. |
| `cad/blender/v3_parts.py` | The six printed parts. |
| `cad/blender/v3_checks.py` | The digital mock-up: lists of `Check` per group. |
| `cad/blender/v3_scene.py` | Materials, cameras, renders, the .blend. |
| `cad/blender/mono_v3.py` | `build`, `pose`, STL export, command line. |
| `tests/test_cad_v3.py` | The suite. |
| Outputs (Tasks 8–9) | `cad/stl_v3/*.stl`, `cad/blender/mono_v3.blend`, `docs/images/v3_{closed,open,exploded}.png` |
| Modified in Task 10 | `docs/HARDWARE.md`, `tests/README.md`, `tests/run_all.sh`, `.github/workflows/ci.yml` |

Every geometric section of the test builds the model once with `mono_v3.build()`, which is cached for the run. It then asserts that a group of named checks exists and passes, using `expect(checks, names)`: each name must be present with `ok=True`, and each is printed as `"{name} - {measured}"`.

---

### Task 1: The parameter block, the layout and the mechanism numbers

**Files:**
- Create: `cad/blender/v3_params.py`, `cad/blender/v3_mechanism.py`, `cad/blender/v3_launch.py`, `tests/test_cad_v3.py`

**Interfaces:**
- Consumes: nothing.
- Produces:
  - **`Params`:** a frozen dataclass with the defaults below. Variants come from `dataclasses.replace(Params(), n_cards=7)`.
  - **`layout(p: Params = Params()) -> Layout`:** a frozen dataclass with the fields in the layout table. Ranges are tuples, `boxes` is `dict[str, tuple6]` and `z` is `dict[str, float]`. It also carries `card_tops_home`, `screw_bite`, `front_skin_over_pilot` and `csk_edge_gap`.
  - **`v3_mechanism`**, all in N, mm, s and MPa:
    - `Spring` with `.d .od .n_coils .k .free_len .force(length) .shear_mpa(force) .sut_mpa`
    - `spring(L, p) -> Spring`
    - `pair_force(L, p, state: str, notch: int = 1) -> float`, where `state` is `"home"` or `"top"`
    - `stack_weight(p, n_cards) -> float`
    - `catch_force(L, p, n_cards=6) -> float` (upside down, so the weight adds to the springs)
    - `pin_release_force(L, p, n_cards=6) -> float`
    - `wire_force_needed(L, p) -> float`
    - `wire_strain(L, p, full_swing=False) -> float`
    - `nub_friction(L, p) -> float`
    - `rise_time(L, p, n_cards) -> float`
    - `lever_root_stress(L, p, wire_n=3.0) -> float`
  - **`v3_launch`:** `find_blender() -> str | None` and `relaunch(script: str, argv: list[str]) -> NoReturn`.
  - **Test runner:**
    - helpers `check(cond, msg)`, `note(msg)`, `section(title)` and `expect(checks, names)`;
    - sections run in the order `selftest params kernel components front frame carriage catch outputs regen notes`;
    - `selftest` runs only when named with `--only`;
    - command-line flags: `--only a,b`, `--regen`, `--render`.

- [ ] **Step 1: Write the runner and the failing `params` section**

  **The runner.** If `import bpy` fails, call `v3_launch.relaunch(__file__, argv)`. That looks for Blender in this order:
  1. `$BLENDER`
  2. `C:/Program Files/Blender Foundation/Blender 5.1/blender.exe`
  3. `blender` on PATH

  It then runs `[blender, "-b", "--factory-startup", "--python-exit-code", "1", "-P", script, "--", *argv]` and exits with Blender's code. If no Blender is found, it prints "Blender 5.1 not found: set BLENDER" and exits 2.

  Inside Blender, the runner:
  - puts `cad/blender` on `sys.path`;
  - prints the summary block of `tests/test_cad.py`;
  - calls `sys.exit(1 if FAIL else 0)`.

  `selftest` holds a single line, `check(False, "selftest: a failing check fails the suite")`.

  Module globals: `ROOT`, `STL_V3` (`cad/stl_v3`), `IMAGES` (`docs/images`), `BLEND` (`cad/blender/mono_v3.blend`) and `TMP` (a `tempfile.mkdtemp()`). `G` (`v3_mesh`), `v3_checks` and `mono_v3` are imported by the runner just before the first section that needs them, so each task's section runs before later tasks' modules exist.

```python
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
```

- [ ] **Step 2: Run it and watch it fail**

  Run: `python tests/test_cad_v3.py --only selftest,params`, then `echo $?`.

  Expected: the selftest FAIL line, then `ModuleNotFoundError: No module named 'v3_params'`, and exit code 1.

- [ ] **Step 3: Write `Params`, `layout()` and `v3_mechanism`**

  `Params` defaults, which form the parameter block:

```python
# cards, pocket
n_cards=6, card_w=53.98, card_h=85.60, card_t=0.76, emboss=0.46, card_clr=0.35, slack=0.5, recess=2.0
# print rules, stack, outline, seams
fit=0.20, min_wall=1.2, min_skin=0.6, z_clear=0.1, back=1.2, septum=0.6, front=1.2, foam=0.3, swell=0.4,
r_bottom=7.5, r_top=3.0, fillet=0.8, seam_chamfer=0.3, lap=0.8, lap_clr=0.1, rail=1.0, channel=2.6, wall_f=1.6, bottom=1.5
# screws: countersunk self-tapping
screw_l=12.0, csk_d=4.0, clear_d=2.4, pilot_d=1.6, boss_d=4.4, screw_y_bottom=8.0, screw_inset_top=5.1
# carriage, springs, damping
base_h=3.5, step=2.5, travel=28.0, ear_l=4.5, overtravel=0.3, foam_t=1.0, stop_h=2.0, notch_pitch=2.0,
spring_d=0.23, spring_od=2.0, spring_hook=1.5, spring_ti=0.25, pair_home=5.0, pair_top=2.5, grease_pa_s=100.0
# catch, lever, wire
pin_d=1.0, pin_engage=2.0, pin_travel=0.9, engage=0.6, rel_clr=0.15, undercut_deg=7.0, ramp_deg=35.0, ledge_h=1.4,
lever_ratio=3.0, lever_t=2.0, lever_root=2.6, lever_tip=1.4, mu=0.3, wire_pull=1.47, return_n=0.30,
wire_gap=2.0, wire_top_gap=1.2, wire_post_d=2.0
# components (r502_t, xiao_t, lipo are unverified: see the notes section)
xiao_l=21.0, xiao_w=17.8, xiao_t=4.5, pcb_t=1.2, usbc_w=9.0, usbc_h=3.2, usbc_d=7.4, usbc_proud=0.6,
plug_shell=(8.4, 2.6, 6.65), plug_body=(12.2, 6.6, 20.0), usbc_min_engage=5.0,
r502_d=22.0, r502_t=5.5, r502_frac=0.735, r502_lip=0.5, lipo=(30.5, 42.0, 4.2), buzzer=(8.5, 8.5, 3.0), buzzer_x0=-24.0,
duct_h=0.7, led_d=3.0, led_flange=3.8, led_h=5.3, led_cbore=0.5, pinhole_d=1.6, led_dish_gap=1.5,
reed=(2.2, 8.0, 2.2), magnet=(3.0, 1.0), magnet_x=-4.5, dish_d=28.0, dish_depth=0.6
# retention, masses (g)
nub_y0=84.0, nub_len=7.0, nub_interference=0.15, nub_slot=0.6, nub_web=0.4, m_card=5.0, m_carriage=2.0
```

  The rules the test does not pin by itself:
  - **Pocket and bay:**
    - `pocket_w = card_w + 2·card_clr`; `pocket_d = n·card_t + slack`; `slice_t = pocket_d/n`.
    - `bay = max(dish_depth + r502_t + z_clear − front, foam + xiao_t + 0.2, foam + lipo_t + swell, led_h + z_clear − led_cbore)`.
  - **Screws and outline:**
    - `x_screw = pocket_w/2 + min_skin + clear_d/2`.
    - `W = max(2·(x_screw + csk_d/2 + fillet + min_skin), pocket_w + 2·(rail + channel + min_wall))`.
    - `L = bottom + overtravel + base_h + (n−1)·step + card_h + recess`.
  - **Channel and stops:**
    - Channel `y0 = screw_y_bottom + clear_d/2 + min_skin`; `y1 = (L − screw_inset_top) − clear_d/2 − min_skin`.
    - `ear_home.y0 = channel.y0 + overtravel + fit`. Foam, shoulder and rail follow at `+travel`, `+foam_t` and `+stop_h`.
    - `notches[k] = channel.y1 − 2.0 − k·notch_pitch`; `hooks = notches − 0.45`.
  - **Catch:**
    - `pin.y = bottom + overtravel + ledge_h + pin_d/2`; `x_lock = pin_travel/2`; `ledge_tip_x = x_lock + pin_d/2 − engage`.
    - `x_wire = −(W/2 − wall_f − wire_gap)`; short arm `= (x_lock − x_wire)/lever_ratio`.
    - `pivot = (x_lock, pin.y + short arm)`; `release_deg = degrees(pin_travel/short arm)`.
    - `wire_y1 = (L − screw_inset_top) − boss_d/2 − wire_top_gap − wire_post_d/2`.
    - `ret_post = (−10.0, bottom + 1.0)`. The return spring runs from it up to the long arm's lower edge.
  - **Bay parts:**
    - XIAO: `x1 = W/2 − r_bottom`, `y0 = bottom + 0.1`, `z0 = seam + foam`.
    - LiPo: `x0 = x_wire + 1.5`, `y0 = pivot.y + 3.6` (clears the swept lever arm by 0.3).
    - R502: `cy = r502_frac·L`. LED: `y = cy − dish_d/2 − led_dish_gap`.

  **Mechanism** (from the planning calculation):
  - **Spring.** `k = G·d⁴/(8·D³·n)` with G = 79 000 MPa and D = od − d. `n_coils` is rounded so that the home and top targets give k = (pair_home − pair_top)/(2·travel). `free_len = (n+1)·d + 2·hook`; `force = ti + k·(len − free_len)`; `shear = 8·F·D·K_w/(π·d³)` (Wahl factor); `sut = 2211·d^−0.145`.
  - **Spring lengths.** `hooks[notch] − ear_home.y1` at home, minus `travel` at the top.
  - **Catch.** `catch_force = 2·F_home + stack_weight`; `pin_release = F·(sin θ + μ·cos θ)`.
  - **Wire.** `wire_needed = pin_release/ratio + return_n + μ·(pin_release + 1.1)·1.2/(x_lock − x_wire)`. `wire_strain = (engage + rel_clr)·ratio/len`; with `full_swing`, use `pin_travel` in place of `engage + rel_clr`.
  - **Return spring.** `return_n` is its pull referred to the lever tip. Hooked to the long arm at `ret_post.x`, the spring itself pulls `return_n·(x_lock − x_wire)/(x_lock − ret_post.x)` = 0.84 N.
  - **Nub finger.** Cantilever along y: `k = 3·E·(h·t³/12)/len³` with E = 2000 MPa, t = rail, h = pocket_d − 0.1 − nub_slot. `friction = 2·μ·k·interference`.
  - **Rise time.** Integrate `m·a = 2·F_spring(x) − m·g − friction − c·v`, with `c = 2·η·A/fit`, where A is the ear's greased area, `ear_l·(pocket_d − 2·fit) + 2·ear_l·(channel − 2·fit)`. Friction is 0 with no cards.
  - **Lever root stress.** `wire_n·(x_lock − x_wire)/(lever_t·lever_root²/6)`.

- [ ] **Step 4: Run it and watch it pass**

  Run: `python tests/test_cad_v3.py --only params`. Expected: `22 passed, 0 failed`.

  Then run `python tests/test_cad_v3.py --only selftest`. Expected: exit code 1, which proves CI will see a failure.

- [ ] **Step 5: Checkpoint.** All green. With the user's go-ahead: `git add cad/blender/v3_params.py cad/blender/v3_mechanism.py cad/blender/v3_launch.py tests/test_cad_v3.py && git commit -m "cad v3: parameter block, layout and mechanism numbers"`.

---

### Task 2: The geometry kernel

**Files:**
- Create: `cad/blender/v3_mesh.py`
- Modify: `tests/test_cad_v3.py` (add `sec_kernel`)

**Interfaces:**
- Consumes: nothing from Task 1.
- Produces, in `v3_mesh`. Every function works in world space on evaluated meshes, and every object lives in the `MONO_v3` collection.
  - **Constant:** `EPS = 0.01` (mm³).
  - **Primitives:**
    - `box(name, x0, x1, y0, y1, z0, z1) -> Object`
    - `cyl(name, a, b, r, lo, hi, axis="Z", segs=48) -> Object`. `(a, b)` is the centre in the plane normal to `axis`, and `lo..hi` runs along it.
    - `prism(name, pts_xy, z0, z1) -> Object`
    - `prism_yz(name, pts_yz, x0, x1) -> Object`
    - `slab(name, w, h, z0, z1, r_bot, r_top, lo=None, hi=None, inset=0.0, segs=16) -> Object`. `lo` and `hi` are `("fillet", r)`, `("chamfer", c)` or `None`; `inset` shrinks the outline.
    - `cap_cutter(name, cx, cy, z_face, d, depth) -> Object`
  - **Editing:**
    - `combine(target, tools, op) -> Object`. `op` is `"DIFFERENCE"`, `"UNION"` or `"INTERSECT"`. It applies the modifier and deletes the tools.
    - `copy(obj, name) -> Object`
    - `place(obj, dx=0, dy=0, dz=0, rot_z=0.0, pivot=(0, 0))`
  - **Measurement:**
    - `volume(obj) -> float`
    - `overlap(a, b) -> float` (0 when the bounding boxes miss)
    - `is_solid(obj) -> tuple[bool, str]`
    - `bounds(obj) -> tuple[tuple3, tuple3]`
    - `ray(obj, origin, direction) -> float | None`
    - `min_gap(a, b) -> float`
    - `min_wall(obj, samples=4000) -> float`
  - **STL I/O:** `export_stl(obj, path)`, `import_stl(path, name) -> Object`, and `reset()`, which empties `MONO_v3`.

- [ ] **Step 1: Write the failing `kernel` section**

```python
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
```

  `open_box` is a test helper: a bmesh box with one face removed. `TMP` is a `tempfile.mkdtemp()`.

- [ ] **Step 2: Run it.** `python tests/test_cad_v3.py --only kernel`. Expected: `ModuleNotFoundError: No module named 'v3_mesh'`.

- [ ] **Step 3: Write `v3_mesh.py`**
  - **Scene setup.** `reset()` sets `scale_length = 0.001`, `length_unit = 'MILLIMETERS'` and an empty `MONO_v3` collection.
  - **Building meshes.** Use bmesh and link each object to the collection. `combine` uses a Boolean modifier with `solver='MANIFOLD'` and applies it through `bpy.ops.object.modifier_apply` on the active object.
  - **Rounded edges.** `slab` builds rings of the offset outline. A fillet uses 6 rings on a quarter circle; a chamfer uses 2 rings. Skin consecutive rings and cap the ends with triangulated n-gons.
  - **Volume.** `volume` uses `bmesh.calc_volume(signed=True)` on a copy transformed by `matrix_world`.
  - **Overlap.** `overlap` returns `volume(INTERSECT(copy(a), copy(b)))`, skipping pairs whose bounding boxes do not meet.
  - **Distances.** `min_gap` takes the BVH `find_nearest` both ways over the vertices and over the face centres. `min_wall` casts inward rays (along −normal) from sampled face points and returns the smallest first hit beyond 1e-4.
  - **Solidity.** `is_solid` needs every edge manifold, no loose vertices or edges, and a volume above 0.
  - **STL I/O.** Use `bpy.ops.wm.stl_export` with `export_selected_objects=True` and `ascii_format=False`, and `bpy.ops.wm.stl_import`.

- [ ] **Step 4: Run it.** `python tests/test_cad_v3.py --only kernel`. Expected: `10 passed, 0 failed`.

- [ ] **Step 5: Checkpoint.** With the go-ahead: `git commit -m "cad v3: Blender geometry kernel"` on `cad/blender/v3_mesh.py` and `tests/test_cad_v3.py`.

---

### Task 3: Components, the model and the mock-up's first group

**Files:**
- Create: `cad/blender/v3_components.py`, `cad/blender/v3_checks.py`, `cad/blender/mono_v3.py`
- Modify: `tests/test_cad_v3.py` (add `sec_components`)

**Interfaces:**
- Consumes: `Params` and `layout()` from Task 1; `v3_mesh` from Task 2.
- Produces:
  - **`v3_components.build(L, p) -> dict[str, Object]`**, with these keys:
    - electronics: `xiao`, `usbc`, `r502`, `lipo`, `buzzer`, `led`, `reed`, `magnet`
    - catch and springs: `pin`, `wire`, `ret_spring`, `spring_l`, `spring_r`
    - foam pads: `foam_l`, `foam_r`, `foam_xiao`, `foam_lipo`
    - screws: `screw_1`..`screw_4` (M2 × 12 countersunk: a Ø3.8 × 90° head flush at z 0, a Ø2.0 shank to z 12.0)
    - cards: `card_0`..`card_5`
  - **`mono_v3`:**
    - `Model = namedtuple("Model", "p L parts comps")`
    - `build(p: Params = Params()) -> Model`. It calls `v3_mesh.reset()`, then builds the parts and the components. `parts` stays an empty dict until Task 4.
    - `pose(m, carriage_dy=0.0, lever_deg=0.0) -> None`. It moves the carriage, the cards and the magnet by `carriage_dy`, rebuilds both springs between the ear's top face and their hook, and rotates the lever, the pin and the lower end of the wire about `L.pivot`.
    - Named poses come from each model's own layout: open is `pose(m, m.L.travel)`, resting on the bottom is `pose(m, -m.p.overtravel)`, released is `pose(m, dy, -m.L.release_deg)`.
  - **`v3_checks`:**
    - `Check = namedtuple("Check", "group name ok measured")`
    - `DESIGNED_CONTACTS: set[frozenset[str]]`, the pairs allowed to touch or press: xiao–usbc, the screws and their bosses, the springs and their hooks, the pin and the lever, the wire and the ret_spring with their posts, and the foam with whatever it carries.
    - `components(m) -> list[Check]`
    - `clashes(objs: dict) -> list[tuple[str, str, float]]`, which reports every pair not in `DESIGNED_CONTACTS` that overlaps by more than `EPS`.

- [ ] **Step 1: Write the failing `components` section**

```python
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
```

- [ ] **Step 2: Run it.** `python tests/test_cad_v3.py --only components`. Expected: `ModuleNotFoundError: No module named 'mono_v3'`.

- [ ] **Step 3: Write `v3_components.build`, `mono_v3.build`/`pose` and `v3_checks.components`**
  - **Cards.** Each card sits centred in its slice in z, its bottom on its ledge at `card_y0[k]`, with x ±26.99. Corners are R3.18.
  - **Springs.** Cylinders of OD `spring_od` along y at (±29.64, z 3.73), from `ear_home.y1` to `hooks[1]`.
  - **Wire.** A Ø0.1 cylinder at `x_wire`, from `wire_y.0 + 1.0` to `wire_y.1 − 1.0`; the crimp lengths are left out.
  - **Return spring.** OD 2.0 along y at (x `ret_post.x`, z 7.96), from `ret_post.y + 1.0` up to the long arm's lower edge (y 12.4).
  - **Pin.** Ø1.0 over `pin.z`.
  - **Foam.** The stop pads are 2.2 × 1.0 × 1.23 blocks on the shoulders' lower faces. `foam_xiao` and `foam_lipo` are 0.3 mm pads under each part.
  - **The "open" check.** `components` poses the model at `m.L.travel`, then poses it back to 0.

- [ ] **Step 4: Run it.** `python tests/test_cad_v3.py --only components`. Expected: `11 passed, 0 failed`.

- [ ] **Step 5: Checkpoint.** With the go-ahead: `git commit -m "cad v3: component envelopes, model and pose"`.

---

### Task 4: The front shell

**Files:**
- Create: `cad/blender/v3_parts.py`
- Modify: `cad/blender/mono_v3.py` (`build` adds `parts["front"]`), `cad/blender/v3_checks.py` (adds `front(m)`, `usb_engagement(m)`), `tests/test_cad_v3.py` (adds `sec_front`)

**Interfaces:**
- Consumes: `Layout`, `Params`, `v3_mesh`, and `Model` with its components.
- Produces:
  - `v3_parts.front_shell(L, p) -> Object`
  - `v3_checks.front(m) -> list[Check]`
  - `v3_checks.usb_engagement(m) -> float`, which slides the plug model (shell 8.4 × 2.6 × 6.65 on a body 12.2 × 6.6) in +y until the body meets the front shell, and returns how far the shell has entered past the receptacle face.

- [ ] **Step 1: Write the failing `front` section**

```python
FRONT = ["front shell is a closed solid", "bay parts clear the front shell", "R502 lip covers 0.50 of the ring",
         "sensor face sits 0.60 below the face", "dish follows its cap", "pinhole light path is clear",
         "USB-C plug engages >= 5.0", "buzzer duct opens through the bottom slots",
         "front face opens only for the sensor and the light", "pilot holes keep >= 0.9 of front skin",
         "skin >= 0.6 everywhere", "perimeter wall >= 1.2"]
def sec_front(m):
    section("Front shell")
    expect(v3_checks.front(m), FRONT)
    check(abs(v3_checks.usb_engagement(m) - 5.65) <= 0.05, "the plug enters the receptacle 5.65 mm")
    (_, _, z0), (_, _, z1) = G.bounds(m.parts["front"])
    check(abs(z0 - 6.06) < 1e-3 and abs(z1 - 13.06) < 1e-3, "front shell spans z 6.06-13.06, lap lip included")
```

- [ ] **Step 2: Run it.** `python tests/test_cad_v3.py --only front`. Expected: `AttributeError: module 'v3_checks' has no attribute 'front'`.

- [ ] **Step 3: Write `front_shell(L, p)`**
  - **Outside shape.**
    - The outside is a `slab` from z 6.86 to 13.06, with a 0.8 fillet on the front edge and a 0.3 chamfer at the seam.
    - The lap skirt runs from z 6.06 to 6.86, between the outline and the outline inset by `lap`. It follows the bottom and both sides, and the top edge only where |x| > 28.34, never across the mouth.
  - **Bay.** The outline inset by `wall_f`, over z 6.86–11.86.
  - **Screws.** Ø4.4 bosses at `L.screws`, merged into the walls. Ø1.6 pilots from z 6.86 to 12.10.
  - **Sensor.**
    - The R502 bore is Ø22.4 from z 6.86 to 12.46. The lip bore is Ø21.0, from z 12.46 out through the face.
    - The dish is a `cap_cutter` of Ø28 × 0.6 centred on the sensor.
  - **Status light.** A Ø1.6 pinhole at `L.led` with a Ø3.2 × 0.5 counterbore inside.
  - **Port and sound.**
    - The USB-C opening is a stadium 9.4 × 3.6 along y at (16.14, z 9.96), with a 0.3 chamfer outside.
    - The buzzer gets a 0.7 duct between its top and the front wall, running from the sound port to three 1.2 × 0.7 slots through the bottom wall at x −22..−17.
  - **Cradles.**
    - XIAO: 0.2 mm standoff ribs, plus corner posts with 0.2 clearance.
    - LiPo: corner posts. The two on its lower edge stop at z 9.06, because the lever (z 6.96–8.96) swings through that corner.
    - Reed: two 0.8 mm ribs from the front wall down to z 6.96, with a cross-rib at z 9.16.
  - **Lever posts.**
    - The pivot boss is Ø3.6 from z 11.86 to 8.96, then Ø2.4 down to 6.96.
    - Lock and release stop posts, Ø1.6, sit where the short arm's sides lie at 0° and at −`release_deg`.
    - The return-spring post is Ø2.0 at `ret_post`. The top wire post is Ø2.0 at (`x_wire`, 95.90).
  - **Logo.** A Ø2.5 × 0.3 dimple at (0, 12.0).

- [ ] **Step 4: Run it.** `python tests/test_cad_v3.py --only front`. Expected: `14 passed, 0 failed`.

- [ ] **Step 5: Checkpoint.** With the go-ahead: `git commit -m "cad v3: front shell"`.

---

### Task 5: The card frame and the back plate

**Files:**
- Modify: `cad/blender/v3_parts.py` (adds `frame`, `back_plate`), `cad/blender/mono_v3.py`, `cad/blender/v3_checks.py` (adds `frame(m)`, `pocket_depth(m, x, y)`), `tests/test_cad_v3.py` (adds `sec_frame`)

**Interfaces:**
- Consumes: Tasks 1–4.
- Produces:
  - `v3_parts.frame(L, p) -> Object`
  - `v3_parts.back_plate(L, p) -> Object`
  - `parts["frame"]`, `parts["back"]`
  - `v3_checks.frame(m) -> list[Check]`
  - `v3_checks.pocket_depth(m, x, y) -> float`, a ray from the septum's back face to the back plate.

- [ ] **Step 1: Write the failing `frame` section**

```python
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
```

- [ ] **Step 2: Run it.** `python tests/test_cad_v3.py --only frame`. Expected: `AttributeError: module 'v3_checks' has no attribute 'frame'`.

- [ ] **Step 3: Write `frame` and `back_plate`**
  - **Frame shell.**
    - Outline over z 1.2–6.86. On the lapped edges it is inset by `lap + lap_clr` (0.9) over z 1.2–2.0 and z 6.06–6.86.
    - A 45° transition joins each inset to the full outline, so the frame prints septum-down without overhangs.
    - Each visible seam line at z 2.0 and z 6.06 gets a 0.3 V-chamfer.
  - **Pocket and channels.**
    - Pocket: x ±27.34, from y 1.5 out through the mouth, over z 1.2–6.26.
    - Channels at `L.channel`, over the same z.
    - Below y 45.80 the rail is removed, so the pocket and the channel join between y 9.80 and 45.80.
    - The rails have a 0.5 lead-in chamfer at y 45.80.
  - **Stops and anchors.**
    - Shoulder blocks at y 43.80–45.80, over z 1.2–2.43 and z 5.03–6.26. That leaves a 2.6 slot around the spring axis at z 3.73.
    - Three notches, 0.9 wide (y) × 0.5 deep (x), in the channel's outer wall, centred at `L.notches`. Keep them clear in z of both laps and their 45° transitions: inside a lap the frame's outer wall is only 0.7 thick, and a 0.5 notch there would leave 0.2.
  - **Nub fingers.**
    - In each rail from y 84.0 to 91.0: a 0.4 slot at the tip and a 0.6 slot along the septum side.
    - A half-round nub, R0.5, along z at y 89.5–91.0. Its tip lies 0.15 inside the card-edge line x = ±26.99.
    - A 0.4 × 0.4 web at the septum-side edge of the tip. The builder cuts it after printing.
  - **Septum and screws.**
    - The septum window at `L.window`.
    - Ø2.4 screw holes from z 1.2 to 6.86.
  - **Mouth.** 0.5 × 45° chamfers on the pocket's edges at y = L.
  - **Back plate.**
    - A `slab` over z 0–1.2 with a 0.8 fillet on the back edge.
    - A 0.8 × 0.8 lip over z 1.2–2.0 on the bottom, on both sides, and on the top edge only where |x| > 28.34.
    - Countersinks: a 90° cone from Ø4.0 at z 0 down to Ø2.4 at z 0.8, then a Ø2.4 hole.
    - A 0.3 chamfer on the inner edge at the mouth.

- [ ] **Step 4: Run it.** `python tests/test_cad_v3.py --only frame`. Expected: `16 passed, 0 failed`.

- [ ] **Step 5: Checkpoint.** With the go-ahead: `git commit -m "cad v3: card frame and back plate"`.

---

### Task 6: The carriage, the springs and the pop

**Files:**
- Modify: `cad/blender/v3_parts.py` (adds `carriage`, `anchor`), `cad/blender/mono_v3.py`, `cad/blender/v3_checks.py` (adds `carriage(m)`), `tests/test_cad_v3.py` (adds `sec_carriage`)

**Interfaces:**
- Consumes: Tasks 1–5. `pose` from Task 3 now moves `parts["carriage"]`.
- Produces:
  - `v3_parts.carriage(L, p) -> Object`
  - `v3_parts.anchor(L, p, side: int) -> Object`, where `side` is +1 or −1; the left anchor is the right one turned 180° about y.
  - `parts["carriage"]`, `parts["anchor_l"]`, `parts["anchor_r"]`
  - `v3_checks.carriage(m) -> list[Check]`

- [ ] **Step 1: Write the failing `carriage` section**

```python
CARRIAGE = ["carriage and anchors are closed solids", "six ledges at 3.5 + 2.5 k", "carriage sweeps 28 mm clear of the shells",
            "ears land on the foam at the top", "cards ride clear except the nub fingers", "open cards show 26.0 and 13.5",
            "cards stay >= 1.0 from greased faces", "springs stay clear at every position",
            "spring lengths 79.25 at home and 51.25 at the top", "anchor teeth keep >= 0.3 engagement",
            "the left anchor is the right one turned over", "magnet sits over the reed at home",
            "magnet is >= 20 from the reed when open"]
def sec_carriage(m):
    section("Carriage, springs and the pop")
    expect(v3_checks.carriage(m), CARRIAGE)
```

- [ ] **Step 2: Run it.** `python tests/test_cad_v3.py --only carriage`. Expected: `AttributeError: module 'v3_checks' has no attribute 'carriage'`.

- [ ] **Step 3: Write `carriage`, `anchor` and the sweep checks**
  - **Body.**
    - `prism_yz` staircase extruded over x ±27.14. Its back face is at z 1.40 and its front face at z 6.06.
    - Step k fills card k's slice from y_rel 0 to `base_h + k·step`.
    - The carriage sits at y `L.carriage_y0` when hanging.
  - **Ears.**
    - On both sides: x ±27.14 to ±30.74, y_rel 8.50–13.00, z 1.40–6.06.
    - They join the body through the slices that rise above y_rel 13.0.
    - A Ø0.8 hook hole along x sits at (y_rel 12.2, z 3.73).
  - **Catch features** (front face, 2.2 deep, z 3.86–6.06):
    - **Ledge:** left face at x 0.35. Its top falls 7° toward +x from y_rel 1.40 at the tip. A 35° ramp runs from (0.35, 0.525) to (1.10, 0).
    - **Release groove:** x −1.10..0.35, from the bottom up to the pocket.
    - **Pin pocket:** x −1.10..1.10, up to y_rel 2.85.
  - **Magnet pocket.** Ø3.1 × 1.0 at `magnet_rel`.
  - **Anchor.**
    - A 2.4 × 3.0 × 4.66 block with a 0.5 tooth on its outer face, spanning the notches' z range less 0.1 at each end.
    - A Ø0.8 hook hole along x at `hooks[k] − notches[k]` (−0.45 from the notch centre).
    - It sits in notch 1.
  - **Sweep checks.**
    - Sample `pose(m, dy)` for dy from 0 to 28 in 0.5 steps, plus dy = −0.3 (resting on the bottom).
    - Cards are checked against a copy of the frame with the nub bumps removed, the same way `cad/dmu.py` treats nubs.
    - The grease check measures `min_gap` from each card to the ears' four channel-facing faces and to the channel walls below y 45.80.

- [ ] **Step 4: Run it.** `python tests/test_cad_v3.py --only carriage`. Expected: `13 passed, 0 failed`.

- [ ] **Step 5: Checkpoint.** With the go-ahead: `git commit -m "cad v3: carriage, springs and the sweep"`.

---

### Task 7: The catch

**Files:**
- Modify: `cad/blender/v3_parts.py` (adds `lever`), `cad/blender/mono_v3.py`, `cad/blender/v3_checks.py` (adds `catch(m)`, `lever_mass_props(m)`), `tests/test_cad_v3.py` (adds `sec_catch`)

**Interfaces:**
- Consumes: Tasks 1–6. `pose(m, carriage_dy, lever_deg)` from Task 3, and the front shell's stops and posts from Task 4.
- Produces:
  - `v3_parts.lever(L, p) -> Object` and `parts["lever"]`
  - `v3_checks.catch(m) -> list[Check]`
  - `v3_checks.lever_mass_props(m) -> tuple[float, tuple2]`, giving the mass in grams of the PETG lever plus the steel pin and the crimp (0.02 g), and the centroid in xy.

- [ ] **Step 1: Write the failing `catch` section**

```python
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
```

- [ ] **Step 2: Run it.** `python tests/test_cad_v3.py --only catch`. Expected: `AttributeError: module 'v3_checks' has no attribute 'catch'`.

- [ ] **Step 3: Write `lever` and the catch checks**
  - **Lever shape.** Everything spans z 6.96–8.96.
    - Hub: Ø4.0 with a Ø2.7 bore.
    - Short arm: 2.6 wide, running to a Ø0.95 press hole for the pin at (0.45, 3.70).
    - Long arm: tapers from 2.6 deep at the hub to 1.4 at x −28.94, and ends in a Ø1.2 × 1.5 crimp post. A Ø0.8 hole on its centreline at x −10.0 takes the return spring's hook.
  - **Angle checks.**
    - **Undercut:** taken from the normal of the ledge's top-face polygon after `pose(m, 0, 0)`.
    - **Ramp:** taken from the normal of the ramp face.
    - **Release:** `pose(m, dy, -m.L.release_deg)` for dy from 0 to 28 must give no overlap between the pin and the carriage.
  - **Drop checks**, with g = 9.81 m/s² and the masses from `lever_mass_props`:
    - **Side knock:** hold = `pin_release_force(n=6)·short_arm + return_n·(x_lock − x_wire)`. The x-unbalance is the pin plus the short arm about the pivot. The knock that would fire the catch is hold/unbalance, and it must be ≥ 3000 g.
    - **Top-first drop:** the hold per g is `m_carriage·(sin 7° + μ·cos 7°)·short_arm`, taken with no cards (the worst case). It must exceed the lever's y-unbalance per g.
    - **Bottom-first drop:** the sign of the y-unbalance moment must rotate the lever toward lock.

- [ ] **Step 4: Run it.** `python tests/test_cad_v3.py --only catch`. Expected: `14 passed, 0 failed`.

- [ ] **Step 5: Checkpoint.** With the go-ahead: `git commit -m "cad v3: the catch"`.

---

### Task 8: Print files, the command line and the liveness proof

**Files:**
- Modify: `cad/blender/mono_v3.py` (adds `export_stls`, `main`), `cad/blender/v3_checks.py` (adds `run(m)`), `tests/test_cad_v3.py` (adds `sec_outputs` with the STL part, and `sec_regen`)
- Create: `cad/stl_v3/` and its six STLs

**Interfaces:**
- Consumes: Tasks 1–7.
- Produces:
  - **`mono_v3.STL_NAMES`:**
    1. `V3_1_front_shell.stl`
    2. `V3_2_card_frame.stl`
    3. `V3_3_back_plate.stl`
    4. `V3_4_carriage.stl`
    5. `V3_5_lever.stl`
    6. `V3_6_anchor_x2.stl`
  - **`mono_v3.export_stls(m, out_dir) -> list[str]`**, in print orientation with each z minimum at 0:
    - front shell: turned 180° about y, front face down;
    - frame: turned 180° about y, septum down;
    - back plate, carriage, lever and anchor: as modelled.
  - **`mono_v3.main(argv)`:** `--stl DIR`, `--blend PATH`, `--render DIR`, `--checks` (prints the mock-up report). Plain `python cad/blender/mono_v3.py …` re-launches under Blender through `v3_launch`.
  - **`v3_checks.run(m) -> list[Check]`:** every group.

- [ ] **Step 1: Write the failing `outputs` and `regen` sections**

```python
def sec_outputs(m):
    section("Print files")
    files = sorted(f for f in os.listdir(STL_V3) if f.endswith(".stl")) if os.path.isdir(STL_V3) else []
    check(files == sorted(mono_v3.STL_NAMES), f"cad/stl_v3 holds the six print files (found {files})")
    fresh = dict(zip(mono_v3.STL_NAMES, mono_v3.export_stls(m, TMP)))
    for f in mono_v3.STL_NAMES:
        ok, how = same_part(fresh[f], os.path.join(STL_V3, f))      # bytes, else volume/area/bounds within 1e-4
        check(ok, f"{f} matches a fresh build ({how})")
        mesh = G.import_stl(os.path.join(STL_V3, f), "o_" + f)
        check(G.is_solid(mesh)[0] and abs(G.bounds(mesh)[0][2]) < 1e-6, f"{f}: closed solid, flat on the bed")
    check(bed_area(os.path.join(STL_V3, "V3_1_front_shell.stl")) >= 5000, "front shell prints front face down")

def sec_regen():
    section("Is the parameter block live?")
    base = mono_v3.build(); d6, t6 = v3_checks.pocket_depth(base, 0, 60), stack_thickness(base)
    m7 = mono_v3.build(replace(Params(), n_cards=7))
    check(abs(v3_checks.pocket_depth(m7, 0, 60) - d6 - 0.76) <= 0.02 and abs(stack_thickness(m7) - t6 - 0.76) <= 0.02,
          "a seventh card deepens the pocket and the wallet by 0.76")
    check(abs(stack_thickness(mono_v3.build(replace(Params(), r502_t=6.0))) - 13.56) <= 0.02, "a 6.0 mm R502 grows the wallet to 13.56")
    for label, var in (("R502 6.0 tall", dict(r502_t=6.0)), ("R502 5.0 tall", dict(r502_t=5.0)),
                       ("XIAO 4.3 tall", dict(xiao_t=4.3)), ("FIT 0.30", dict(fit=0.30))):
        bad = [c.name for c in v3_checks.run(mono_v3.build(replace(Params(), **var))) if not c.ok]
        check(not bad, f"{label}: every fit check passes" + (f" - failed: {bad}" if bad else ""))
```

  The helpers are `same_part` (as in `tests/test_cad.py`), `bed_area` (the area of the faces lying at z 0), and `stack_thickness` (the z extent of the three shells assembled).

- [ ] **Step 2: Run it.** `python tests/test_cad_v3.py --only outputs`. Expected: `FAIL cad/stl_v3 holds the six print files (found [])`, then `AttributeError: module 'mono_v3' has no attribute 'export_stls'`.

- [ ] **Step 3: Write `export_stls`, `main` and `run`, then generate the files.** Run `python cad/blender/mono_v3.py --stl cad/stl_v3 --checks`. Expected: six files are written, and the report ends with `0 failed`.

- [ ] **Step 4: Run it.** `python tests/test_cad_v3.py --only outputs,regen --regen`. Expected: `20 passed, 0 failed` (14 in outputs, 6 in regen). The regen rebuilds take a few minutes.

- [ ] **Step 5: Checkpoint.** With the go-ahead: `git commit -m "cad v3: print files, command line, liveness proof"`.

---

### Task 9: Renders and the .blend

**Files:**
- Create: `cad/blender/v3_scene.py`, `docs/images/v3_closed.png`, `docs/images/v3_open.png`, `docs/images/v3_exploded.png`, `cad/blender/mono_v3.blend`
- Modify: `cad/blender/mono_v3.py` (`--render`, `--blend`), `tests/test_cad_v3.py` (`sec_outputs` gains the render and .blend checks)

**Interfaces:**
- Consumes: Task 8.
- Produces:
  - `v3_scene.stage(m, state: str) -> None`, where `state` is `"closed"`, `"open"` or `"exploded"`. For `exploded`, the shells move apart along z by 12 mm each, and the carriage, lever and bay parts float between them.
  - `v3_scene.render_all(m, out_dir) -> list[str]`
  - `v3_scene.save_blend(m, path) -> None`. It saves compressed, with the closed assembly in the scene and the `Open` and `Exploded` collections hidden.

- [ ] **Step 1: Write the failing checks** (appended to `sec_outputs`)

```python
    for f in ("v3_closed.png", "v3_open.png", "v3_exploded.png"):
        path = os.path.join(IMAGES, f); img = bpy.data.images.load(path) if os.path.exists(path) else None
        check(img is not None and tuple(img.size) == (1600, 1200) and pixel_spread(img) > 0.05, f"{f}: 1600 x 1200 and not blank")
    names = set()
    if os.path.exists(BLEND):
        with bpy.data.libraries.load(BLEND) as (src, _): names = set(src.objects)
    check({"front", "frame", "back", "carriage", "lever", "r502"} <= names, "mono_v3.blend holds the assembly")
```

- [ ] **Step 2: Run it.** `python tests/test_cad_v3.py --only outputs`. Expected: three render FAILs and the .blend FAIL.

- [ ] **Step 3: Write `v3_scene`**
  - **Materials.**
    - Shells: matte black PETG (Principled BSDF, base colour 0.02, roughness 0.55).
    - R502: a brushed-metal ring, with a dark glossy window inside it.
    - Status light: a green emission behind the pinhole.
    - Cards: six plain colours with no logos or text.
  - **Lighting.** A soft three-light studio and a dark gradient world.
  - **Cameras.** Three-quarter views from the front, at 1600 × 1200.
  - **Engine.** EEVEE, using the engine name Blender 5.1 reports.
  - **Commands.** Render with `python cad/blender/mono_v3.py --render docs/images --blend cad/blender/mono_v3.blend`. Look at each PNG before going on.

- [ ] **Step 4: Run it.** `python tests/test_cad_v3.py --only outputs`. Expected: all green.

- [ ] **Step 5: Checkpoint.** With the go-ahead: `git commit -m "cad v3: renders and the .blend"`.

---

### Task 10: Build notes, the suite and CI

**Files:**
- Modify:
  - `docs/HARDWARE.md`: adds a `## MONO v3` section.
  - `tests/README.md`: adds a row and a command.
  - `tests/run_all.sh`: adds a step that is skipped when there is no Blender.
  - `.github/workflows/ci.yml`: adds a `cad-v3` job.
  - `tests/test_cad_v3.py`: `sec_outputs` gains the docs checks; `sec_notes` is added.

**Interfaces:**
- Consumes: everything.
- Produces: the docs, plus the CI job `cad-v3`, which downloads and caches Blender 5.1.1 for Linux and then runs `python3 tests/test_cad_v3.py --regen` with `BLENDER` set.

- [ ] **Step 1: Write the failing checks**

```python
    hw = open(os.path.join(ROOT, "docs", "HARDWARE.md"), encoding="utf-8").read()
    check(all(f in hw for f in mono_v3.STL_NAMES), "HARDWARE.md names every v3 print file")
    check("D1" in hw and "D3" in hw and "M2 x 12 countersunk" in hw.replace("×", "x"), "HARDWARE.md gives the v3 pins and screws")

def sec_notes(m):
    section("What the parameter block still assumes")
    note(f"R502_T = {m.p.r502_t} mm is unverified (5.0 in most listings, 6.0 in one). Measure yours; the regen proves 5.0-6.0 fit.")
    note(f"XIAO height {m.p.xiao_t} mm (PCB {m.p.pcb_t}) is from a typical XIAO, not a drawing. Measure before printing the front shell.")
    note("The 403040 LiPo envelope is 30.5 x 42 x 4.2 (PCM included); pouches vary by +-1 mm.")
    note("Spring rate, grease grade and nub friction are predictions: tune them on the first print (HARDWARE.md).")
```

- [ ] **Step 2: Run it.** `python tests/test_cad_v3.py --only outputs,notes`. Expected: the two docs FAILs.

- [ ] **Step 3: Write the docs and the wiring**
  - **`HARDWARE.md`, `## MONO v3`:**
    - the closed render;
    - the parts change: remove the servo and the 0905 buzzer; add 0.1 mm 90 °C nitinol and crimps, the 8530 buzzer, 0.23/2.0 extension springs, a Ø3 × 1 magnet, an 8 mm reed switch, medium damping grease, 1 mm piano wire, 4 × M2 x 12 countersunk self-tapping screws, and optionally a 403040 LiPo;
    - a print table per STL;
    - the assembly order, stacked from the front face down, with the cards going in last;
    - tuning: notches, grease and `nub_interference`;
    - wiring: D1 reed to GND with the pull-up; D3 → 1 kΩ → 2N2222, which switches the wire's low end, with the wire fed from BAT+. The wire's current, about 180 mA, is set by the PWM in project 2 and never by DC.
  - **`run_all.sh`:** step "2b" runs `"$PY" tests/test_cad_v3.py --regen` when `"$PY" cad/blender/v3_launch.py --probe` exits 0. Otherwise it prints "Blender 5.1 not found - skipping the v3 CAD suite".
  - **CI:**
    - Before writing the job, check that the Blender download URL answers 200: `curl -sI https://download.blender.org/release/Blender5.1/blender-5.1.1-linux-x64.tar.xz | head -1`.
    - Install the X and GL runtime libraries that background Blender needs on ubuntu-latest.

- [ ] **Step 4: Run everything.** `bash tests/run_all.sh`. Expected: `ALL GREEN`, with the v3 step passing. If WSL or Docker is available, run the CI job's commands in an `ubuntu:24.04` container; if not, say plainly that the CI job is unverified until it is pushed.

- [ ] **Step 5: Checkpoint.** With the go-ahead: `git commit -m "cad v3: build notes, suite wiring and CI"`.
