# Building one

Everything here is for **Model B**, the works model — the one that holds real
cards and real electronics. Model A is a display model of the concept: print
it, put four `A4_display_card.stl` in it, and close it.

![Model B, exploded](images/model_b_open.jpg)

## Bill of materials

| Part | Notes | Qty |
|---|---|---:|
| Seeed **XIAO nRF52840 Sense** | the non-mbed core; its IMU does the tamper detection | 1 |
| GROW **R502-A** fingerprint module | round, Ø22 mm; UART at 57600 | 1 |
| LiPo pouch, **402030** class (~200 mAh) | with a protection board; 30 × 20 × 4.2 mm envelope | 1 |
| **1.7 g micro servo** | must lie flat: its 6.5 mm side is vertical in a 7 mm bay | 1 |
| 3 mm LED + 330 Ω | the status LED | 1 |
| 9 × 9 mm passive buzzer | a piezo can hang off D4; a magnetic one needs an NPN and a flyback diode | 1 |
| **M2 × 12** self-tapping screws, pan head | Ø3.8 head | 4 |
| Double-sided foam tape, 1 mm | holds the LiPo and XIAO down | — |
| Six ISO/IEC 7810 cards | 53.98 × 85.60 × 0.76 mm | up to 6 |

Measure your parts before printing: every component dimension lives in the
`components` block of `cad/mono_wallet_cad.py`, and `R502_T` (5.5 mm) is
unverified — the R502-A's listings give its diameter but not its height.

## Wiring

| From | To | |
|---|---|---|
| R502 red (3V3), black (GND) | 3V3, GND | |
| R502 yellow (TX) | D7 (XIAO RX) | |
| R502 green (RX) | D6 (XIAO TX) | |
| R502 blue (WAKE) | D2 | the touch line |
| R502 white (Vt) | 3V3 | touch-detect power, ~2 µA |
| Servo signal | D3 | servo power from 3V3 or BAT, as your servo wants |
| Buzzer + | D4 | see the BOM note |
| LED + | D5 through 330 Ω | |
| LiPo | BAT pads | **check polarity** |

`config.h` holds the same table next to the pin numbers.

## Printing

Every STL in `cad/stl/` is already oriented for the bed.

| Part | Material | How | Why |
|---|---|---|---|
| `B1_works_back_cards` | PETG | **upright, on its bottom edge**, brim | the card slot prints as a vertical slot, smooth and with no bridge over the cards |
| `B2_works_front_electronics` | PETG | face down | the face is the bed's finish; the finger well bridges only short spans |
| `B3_component_tray` | PLA or PETG | face down, as exported | |
| `A1`, `A2` (looks model) | PLA | as exported, **2 perimeters forced** | |
| `A3_spring_clip` | **PETG** | as exported | it is a leaf spring |
| `A4_display_card` | PLA | flat; print four | the concept's card size, 52 × 84 mm |

0.2 mm layers, 0.4 mm nozzle, no supports anywhere. The fits assume
`FIT = 0.2 mm`; if your printer runs tight, raise it and re-run the generator.

## Assembly

1. **Flash first** (below), on the bench, with everything wired but loose.
2. Lay **B2 face down**. Push the **R502** into its bore from inside until it
   seats under the lip; its sensing window shows through the finger well.
3. Push the **LED** and the **buzzer** through their holes in the **tray**, so
   they will press against the inside of the front wall.
4. Drop the **tray** into the bay. The servo cut-out, the sensor hole, the LED
   hole and the buzzer hole line up with B2 by construction.
5. **Servo** into its cut-out, output end against the +X wall, facing the latch window.
6. **XIAO** into its pocket, USB-C toward the −X wall: the receptacle sits in the
   case's USB slot. **LiPo** into the pocket beside it. A dab of foam tape on each.
7. Route the wires through the notches in the pocket walls.
8. Load the cards into **B1** through its mouth; the nubs at the top hold them.
9. Close **B1** onto B2 — the tongue on B2 locates in B1's groove — and drive
   the four **M2 × 12** screws from the front. They pass freely through B2 and
   bite 4.3 mm into B1.

`python cad/dmu.py` checks every step of that in software first: 226 pairs of
solids for clashes, a USB-C plug pushed home (6.25 mm engaged), the cards slid
out through the mouth, the light, sound and latch paths, and the screws.

Closed, it is 62 × 96 × 17.6 mm:

![Model B, assembled: the finger well and sensor on the face, the status LED, the buzzer grille, and the USB-C port on the side](images/model_b.jpg)

## Flashing

```bash
arduino-cli config add board_manager.additional_urls https://files.seeedstudio.com/arduino/package_seeeduino_boards_index.json
arduino-cli core install Seeeduino:nrf52
arduino-cli lib install "Adafruit Fingerprint Sensor Library" "Seeed Arduino LSM6DS3"
arduino-cli board listall xiao
arduino-cli compile --upload -p <port> --fqbn <the Sense board from the list> mono_firmware
```

Or the Arduino IDE: add the URL under Preferences, install **Seeed nRF52
Boards** (the non-mbed entry), pick **Seeed XIAO nRF52840 Sense**, install the
two libraries.

At the bench, `-DMONO_BENCH=1` (or `#define MONO_BENCH 1` in `config.h`) lets
the USB console run every command. **Never carry a bench build.**

## First boot

1. Open a serial monitor at 115200. You should see `R502 online`, the battery,
   and `setup mode: nothing enrolled, nobody paired`.
2. Open the ONYX app (served over HTTPS or from localhost, in Chrome or Edge),
   tap **Pair a wallet**, pick MONO. A factory-fresh wallet pairs at once.
3. **Add your first finger**: two touches.
4. Tune the latch: `SET servolock <deg>` and `SET servorel <deg>` move the servo
   immediately, so you can find the angles with the case open.
5. A second phone pairs with **Pair a wallet** on that phone, then a touch of
   an enrolled finger on the wallet to say yes.

## Power

Measure before believing anything: a PPK2 or a meter in series with the
battery. The firmware sleeps between passes (`delay()` is FreeRTOS
`vTaskDelay()` on this core), so the real costs are elsewhere — in order:
the R502's main supply (always on as wired; a load switch would let only the
2 µA touch line stay up), the 50 Hz IMU polling (the LSM6DS3TR-C's wake-up
interrupt on INT1, P0.11, would replace it), advertising, and the ~3 µA
battery divider kept enabled because driving P0.14 high is unsafe.

## MONO v3

![MONO v3, closed](images/v3_closed.png)

The pop-out wallet: six cards in a 65 × 105 × 13 mm case. A fingerprint on the
R502 heats a nitinol wire, the wire pulls the lever, the lever's pin slides off
the carriage's ledge, and two springs lift the cards 28 mm, staggered so the
back card shows about 26 mm and the front one about 13.5 mm. Push them back down and the catch clicks shut.
Everything is modelled in Blender from one parameter block
(`cad/blender/mono_v3.py`), and `tests/test_cad_v3.py` measures the result.

![MONO v3, open](images/v3_open.png)
![MONO v3, exploded](images/v3_exploded.png)

### What changes from Model B

Remove the servo and the 0905 buzzer. Add:

| Part | Qty | Note |
|---|---|---|
| 0.1 mm 90 °C nitinol wire, with crimp tubes | about 100 mm, 2 crimps | the latch actuator: 82 mm between its posts, plus a loop at each end |
| 8530 passive SMD buzzer | 1 | sits between its duct ribs; the sound leaves through slots in the bottom edge |
| extension springs: 0.23 mm music wire, 2.0 mm OD, 112 coils | 2 | the lift; specified below |
| small extension spring, about 11 mm hook to hook | 1 | the catch's return spring, from the same assortment |
| Ø3 × 1 mm magnet | 1 | glued into the carriage |
| 8 mm glass reed switch, normally open | 1 | tells the firmware the cards are home |
| damping grease, about 100 Pa·s (100,000 cSt silicone) | a dab | ears and channels only, never the cards; see Tuning |
| 10 Ω ½ W resistor | 1 | in series with the nitinol wire, so a pin stuck high cannot overdrive it |
| 1 mm piano wire | 5 mm | the catch pin, pressed into the lever |
| 0.8 mm steel wire (a paperclip) | 2 × 2.8 mm, 2 × 1.9 mm | the spring pins: the longer two in the carriage's ears, the shorter two in the anchors |
| M2 x 12 countersunk self-tapping screws | 4 | back plate, through the frame, into the front shell |
| 403040 LiPo (optional) | 1 | 30.5 × 42 × 4.2 with its PCM |

Kept from Model B: the XIAO, the R502-A, the LED and its 330 Ω, both 2N2222s
with their 1 kΩ resistors, the 1N4148, and the foam tape.

**The lift springs.** The model assumes 112 coils, a rate of 0.0445 N/mm and
0.25 N of initial tension, 29.0 mm long over the end loops. Each is stretched to
79.25 mm with the cards home (2.49 N) and 51.25 mm with them up (1.24 N). To
check one before fitting it, hang 200 g from it: it should stretch to about
67 mm. A stiffer spring pops faster and makes the latch harder to release, so
match these numbers as closely as you can; a spring maker can wind them to this
spec. The springs are a wear part: at home their end loops carry about
three-quarters of the wire's strength, so replace the pair if the pop slows or
a loop cracks.

### Printing

Every STL in `cad/stl_v3/` is already oriented for the bed. PETG, 0.2 mm
layers, 0.4 mm nozzle, no supports on the cosmetic faces. The fits assume
`fit = 0.20 mm`; if your printer needs more, change it in the parameter block
and re-export (the suite proves 0.30 still assembles and latches; looser gaps
make the pop faster, see Tuning).

| File | How | Why |
|---|---|---|
| `V3_1_front_shell.stl` | front face down, as exported | the face is the bed's finish; the dish and the sensor lip print first |
| `V3_2_card_frame.stl` | septum down, as exported | the septum is the flat face; the pocket and the channels print open-topped |
| `V3_3_back_plate.stl` | outside face down | the countersinks print as cones off the bed |
| `V3_4_carriage.stl` | back face down | the six card steps print as plain ledges |
| `V3_5_lever.stl` | flat, as exported | the bore and the pin's press hole print round |
| `V3_6_anchor_x2.stl` | as exported; print two | the left anchor is the right one turned over |

### Assembly, from the front face down

1. **Front shell**, face down on a cloth. Press in the LED, the R502 (its face
   against the lip), the buzzer between its duct ribs, the reed between its
   ribs, the XIAO on 0.3 mm tape between its ribs with its USB-C in the port,
   and the LiPo on 0.3 mm tape.
2. **Lever.** Press the 1 mm pin into its hole, put the hub on the printed
   pivot pin, and hook the return spring between its post (low on the left)
   and the hole in the lever's long arm.
3. **Wire.** Crimp a loop over the top post, run the wire down the left wall,
   loop it round the lever's crimp post with the lever against its lock stop,
   pull it straight and snug, and crimp. The wire contracts about 2.9 mm and
   the release takes 2.25 mm, so it can lose at most 0.6 mm of slack to the
   loops and crimps. Do not stretch it.
4. **Wiring**, below.
5. **Frame**, septum down onto the front shell; the pin drops through the
   septum window.
6. **Carriage.** Glue the magnet into its pocket. Pin each lift spring's end
   loops into an ear (2.8 mm pin, from outside) and into an anchor (1.9 mm pin,
   from the rail side). Stick a 1 mm foam pad under each channel's shoulder,
   where the ears stop at the top. Put the anchors' teeth in notch 1, grease
   the ears and the channels below the shoulders, and lay the carriage in the
   pocket.
7. **Back plate**, with the four M2 x 12 countersunk screws. Snug, not tight:
   they cut their own thread.
8. **Cards last.** Slide the six in at the mouth and push them down until the
   catch clicks.

### Tuning

- **Rise speed.** The pop should take about 0.3 s empty and 0.45 s with six
  cards. The model assumes 100 Pa·s grease; anything from 80 to 135 Pa·s keeps
  it between 0.25 and 0.6 s. The grease works in the gap round the ears, so
  loose prints (or a larger `fit`) pop faster. Too fast: use thicker grease, or
  move both anchors down a notch (notch 2, less preload). Too slow: thinner
  grease, or up a notch (notch 0, more preload).
- **Card retention.** Before trusting it with your cards, load six, close it
  and shake it upside down, then open it and shake it again. At the default
  `nub_interference` (0.15 mm) the nubs hold six cards with about twice their
  weight, and about 0.07 mm less lets them slide, which is within a printer's
  error. If a card slides, raise `nub_interference` by 0.05 mm and reprint the
  frame; if the cards are hard to pull out, lower it.

### Wiring

- **D1:** reed switch to GND, using the internal pull-up. LOW means the cards
  are home.
- **D3:** through 1 kΩ to the base of a 2N2222, emitter to GND. The collector
  switches the nitinol wire's low end; its top end comes from BAT+ through the
  10 Ω ½ W resistor.
- **Wire current:** the 82 mm wire is about 10 to 12 Ω. With the resistor in
  series it carries about 140 mA on a nearly flat battery and up to 200 mA on a
  full one, around its 180 mA rating, so even a pin stuck high cannot overdrive
  it; without the resistor it would draw about 0.35 to 0.4 A. On a nearly flat
  battery the wire pulls more slowly. Project 2's firmware only has to switch D3
  on for about a second.
