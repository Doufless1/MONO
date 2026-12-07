# MONO v3: the pop-out wallet (design)

Status: approved · 2026-12-07 · project 1 of 3 · build plan: `docs/superpowers/plans/2026-12-07-mono-v3-blender-wallet.md`

## Why

The owner wants MONO to feel like a finished, premium object: slim, quiet and
minimal, holding six real cards, opening with one touch of a finger. Model B
(v2) proved the electronics but is a 62 × 96 × 17.6 mm box with a servo. v3 is
the redesign: thinner, an automatic pop-out, no slider or visible screws on
the outside, and every part placed to real dimensions in Blender.

This is the first of three linked projects:

1. **The wallet itself, in Blender** (this document).
2. **Firmware and app for the new latch**: a muscle-wire driver in place of the
   servo, a "cards are home" sensor, and the app saying "push the cards down to
   lock" in place of "locks in 5 s".
3. **Tracking on both networks**: Apple Find My and Google Find Hub beacons
   from the XIAO, with no extra tracker.

Project 1 fixes the parts and pins that 2 and 3 build on. The order 1 → 2 → 3
is the builder's call: the new wallet cannot open without project 2, and
tracking is an add-on that does not change the hardware.

## Goals

- Six ISO cards (53.98 × 85.60 × 0.76 mm), flat-printed. One embossed card
  (raised numbers, ~0.46 mm) fits within the 0.5 mm slack; more than one needs
  the pocket parameter raised. *(Builder's call.)*
- About **12.9 mm thick**, about **62 × 104 mm**.
- One touch: a matched finger releases a catch and the cards rise on their own
  in a staircase fan, **smoothly and quietly**, then stay up.
- Closing: press the cards down; the catch clicks in by itself.
- Only the fingerprint sensor, a pinhole status light and the USB-C port show
  from outside. No slider, no visible screws on the front.
- Printable on a home FDM printer in PETG, with no supports on cosmetic faces.
- Built as a **parametric Blender script**: every part and every component
  envelope comes from one parameter block, and fit checks run in Blender.

## Non-goals

- GPS or cellular tracking (decided: AirTag-style crowd tracking only).
- Firmware, app and tracking code (projects 2 and 3).
- A metal (CNC) enclosure. The geometry should not rule one out, but v3 is
  designed and checked for printing.
- Replacing Model A/B or the v2 trimesh pipeline and its tests; v3 sits beside
  them.

## Anti-goals (failure even if it "works")

- The cards come out with a snap or a clack, or slam into the stop.
- The cards can come out in a pocket: a drop or knock fires the catch.
- It looks like a gadget: visible screws, seams in odd places, a cluttered face.
- Grease, rubbing or sharp edges that mark the cards.

## Constraints

| Part | Envelope used in CAD (mm) | Source / note |
|---|---|---|
| XIAO nRF52840 Sense | 21.0 × 17.8 × 4.3 (with USB-C) | Seeed: 21 × 17.8; height measured from typical XIAO, verify on arrival |
| GROW R502-A | Ø22 outer, Ø19.5 window, Ø15 sensing, 5.5 tall | retailer tables (5.0 tall in one); 5.5 used as the safe envelope |
| LiPo | pocket for 403040 (4.0 × 30 × 40 + PCM); 402030 fits with a spacer | 403040 ≈ 350–400 mAh doubles tracking time at no size cost |
| Buzzer | 8.5 × 8.5 × 3.0, passive magnetic SMD (8530) | replaces the 0905 (5.5 tall) |
| Latch actuator | 0.1 mm nitinol wire, 90 °C type, ~80 mm, crimped | ~1.5 N pull, ~3.5 % stroke (~2.8 mm) |
| Status LED | 3 mm, 5.3 tall | kept from the concept |
| Home sensor | ≤ 3 × 10 × 2 pocket: reed switch, or micropower hall + 3 × 1 mm magnet | new: firmware must know when the cards are home |
| Springs | 2 × extension, Ø ≤ 2.0 | tuned on the first print |
| Fasteners | M2 self-tapping (already bought) | |

Print rules carried over from v2: FIT 0.20 mm slip fit, 1.2 mm minimum
structural wall, 0.6 mm minimum skin, PETG.

## Approaches considered

**Thickness.** About 13 mm, by replacing the servo (6.2 mm) and the 0905 buzzer
(5.5 mm), against about 15 mm keeping them. **Picked: 13 mm.**

**How the cards come out.**
- *A: thumb slider with a staircase fan.* Safest first build and quiet by
  nature, but it needs a slider on the edge and a second action.
- *B: automatic pop-out.* One touch and a clean exterior. Needs damped springs
  and a drop-proof catch. **Picked**, because it matches "easy, fast, minimal".
- *C: pull-out, no fan.* Shortest, but fiddly with six cards.

## Design

### Stack-up, back to front (thickness)

| Layer | mm |
|---|---:|
| Back wall | 1.2 |
| Card pocket: 6 × 0.76 + 0.5 slack | 5.06 |
| Septum (separates cards from electronics) | 0.6 |
| Electronics bay | 4.8 |
| Front wall | 1.2 |
| **Total** | **12.86** |

The R502-A sits in a bore through the front wall, its face 0.3 mm below the
dish, so it uses the front wall plus 4.6 mm of the bay. The XIAO (4.3) and the
LiPo (4.0–4.2) fit the 4.8 mm bay.

### Footprint

- Width ≈ 62: card pocket 54.68 (0.35 per side), a guide channel each side
  (~2.5, for the carriage ears and the springs), 1.2 walls.
- Length ≈ 104: bottom wall 1.5, carriage base 2.0, the staircase
  (5 steps × 2.5 = 12.5), the card (85.6) and a 2.0 recess below the mouth.

### The pop-out mechanism

- **Carriage.** A staircase block at the bottom of the card pocket, one 2.5 mm
  step per card, the back card highest, so the cards fan as they rise. Small
  side fences keep the card bottoms aligned. Ears at each end ride in the side
  guide channels.
- **Springs.** Two extension springs, one per side channel, pull the ears
  toward the mouth: about 2.5 N together at the top, about 5 N at home. Three
  anchor notches per spring set the preload, for tuning without reprinting.
- **Travel.** 28 mm: the back card shows ~26 mm, the front ~13.5 mm.
- **Smooth, not snappy.** Damping grease on the ear rails only (never where
  cards touch) makes the rise speed-limited, about 0.3–0.5 s, easing out as the
  springs relax. A soft pad (the 1 mm foam tape already bought) stops the
  carriage silently at the top.
- **Cards stay put once up.** Light retention nubs at the mouth hold the stack
  against gravity, so an upside-down wallet does not drop its cards.
- **Catch.** At the bottom centre the carriage has a notch; a catch tooth comes
  through a small window in the septum (below the cards) from the bay. The
  notch face is undercut ~7°, so the spring load pulls the tooth *in*: a knock
  cannot fire it, only the wire.
- **Release.** A bell crank (≈ 3 : 1) turns the wire's ~2.8 mm pull into ~0.9 mm
  of tooth travel with ~4 N available against the ~2 N needed. A 1 mm steel pin
  is the tooth, for wear. A small return spring keeps the tooth in and
  stretches the wire back when it cools.
- **Lock on close.** Pressing the cards down drives the carriage home; the
  tooth's lead-in rides over and drops into the notch with one soft click.
- **Home sensor.** A magnet in the carriage and a sensor in the bay tell the
  firmware "home = locked". It also tells it a pop failed (still home after the
  pulse), so it can retry.
- **The wire lives in air.** Crimped at both ends on posts, running in an open
  channel up the right of the bay, touching no plastic along its length (PETG
  softens near 80 °C; the wire runs at ~90 °C for under a second).

### Exterior

- Matte black, one calm form: rounded rectangle (bottom corners R7.5, top R3
  for a full-width mouth), soft edge fillets, the shell seam placed as a
  deliberate thin line around the edge, like the concept's.
- Front: the round sensor in a shallow concave dish (about Ø28, 0.6 deep), the
  R502-A's own metal ring showing, and a Ø1.6 pinhole for the green LED below
  it. A small logo dot near the bottom, as in the concept. Nothing else.
- Card mouth at the top, cards 2 mm below the rim when closed.
- Bottom edge: the USB-C port and a few small sound holes for the buzzer.
- Back: plain, with four small M2 screws near the long edges, outside the card
  pocket. None on the front.

### Inside the bay

Placement is solved in CAD, starting from: XIAO bottom-left with USB-C through
the bottom edge; catch and bell crank bottom-centre; buzzer at the bottom with
its sound holes; LiPo in the middle-left; LED centred below the sensor; R502-A
at about 70 % of the height (the concept's thumb position); the wire up the
right side; the home sensor beside the catch; wiring channels between them.
The XIAO's antenna end faces away from the LiPo and has no metal over it.

### Parts change (for the cart, once approved)

- Remove: 1.7 g servo, 0905 9 mm buzzer.
- Add: 0.1 mm 90 °C nitinol wire and crimp tubes; 8530 passive SMD buzzer; a
  small extension-spring assortment (Ø ≤ 2 mm); a 3 × 1 mm magnet and a reed
  switch or micropower hall sensor; damping grease; 1 mm steel pin (piano wire);
  optionally a 403040 LiPo in place of the 402030.
- Keep: XIAO, R502-A, LED and 330 Ω, 2N2222 × 2 and 1 kΩ × 2 (buzzer and wire
  drivers), 1N4148 (buzzer), M2 screws, foam tape.

### Wiring the later projects inherit

D2 R502 wake · D3 wire driver (was the servo) · D4 buzzer · D5 LED ·
D6/D7 R502 UART · **D1 home sensor** (new). The wire is powered from the
battery side (BAT+) through its transistor, not the 3V3 regulator.

## Changes made while planning

Working the numbers through changed some figures above. The plan's
"Decisions this plan makes" gives each reason and the test that pins it.

- **65.08 × 105.40 × 13.06 mm.** The bay is 5.0, not 4.8: the 5.5 mm R502
  under its dish and the XIAO on its foam both need it. The back screws beside
  the pocket set the width; the catch sets the length.
- **Three shells, not two:** front shell, card frame (septum included) and a
  back plate. With two halves the carriage could not go in. Lap joints align
  the shells and hide the seams.
- **Screws:** 4 × M2 × 12 countersunk self-tapping, flush in the back plate.
- **Catch:** a Ø1 steel pin sliding sideways on a 3 : 1 bell crank, with
  0.3 mm of overtravel so it always latches. The return spring hooks the
  lever's long arm near the catch, clear of a screw boss.
- **Bay mirrored:** XIAO bottom-right, the wire up the left, R502 at 73.5 % of
  the length, an 8 mm reed switch as the home sensor.
- **Card retention:** flexible fingers cut into the rails take the place of
  the nubs, and the rails take the place of the carriage's side fences.
- **Springs:** 0.23 mm wire, OD 2.0, 112 coils: about 5 N at home, 2.5 N at
  the top.
- **Envelopes:** XIAO 4.5 tall and LiPo 30.5 × 42 × 4.2 in CAD; an R502 of
  5.0–6.0 mm and a 4.3 mm XIAO also pass.

## Deliverables of project 1

- `cad/blender/mono_v3.py`: builds every printed part and component envelope
  from one parameter block, in assembled coordinates, plus the opened state.
- Fit checks in Blender, reported as a pass/fail list: no part overlaps
  another, every component sits in its pocket with clearance, minimum walls,
  the carriage sweeps its 28 mm without touching anything, the tooth engages
  and clears, the USB-C plug reaches home, the cards pass the mouth.
- `cad/blender/mono_v3.blend`, STLs in `cad/stl_v3/` (print-oriented), renders
  (closed, popped open, exploded) in `docs/images/`.
- HARDWARE.md: a v3 section (BOM delta, print and assembly notes, tuning the
  springs and grease).

## Left to the builder

Exact spring rates and anchor positions; the bell-crank geometry; reed versus
hall (whichever has the better pocket and supply); snap and tongue details of
the shell joint; screw positions on the back; fillet sizes; wire routing
channels; render lighting and materials.

## Risks

| Risk | Mitigation |
|---|---|
| Rise too fast or too slow | preload notches; grease grade; pad thickness |
| Catch force too high for the wire | 3 : 1 crank; undercut angle is a parameter; 0.15 mm wire as a fallback |
| Cards snag at the guide slots | fences on the carriage, lead-in chamfers, cards never cross a slot edge |
| Real parts differ from listings | all envelopes are parameters; measure on arrival and re-run |
