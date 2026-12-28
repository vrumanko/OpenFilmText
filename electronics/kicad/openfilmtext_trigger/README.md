# OpenFilmText trigger board (KiCad)

Galvanically isolated shutter trigger for the Canon **AE Motor Drive FN** 2.5 mm remote socket, driven from Raspberry Pi GPIO17 (physical pin 11). The PC817 / LTV-817 phototransistor closes the camera release contacts; there is no copper connection between Raspberry Pi ground and the camera circuit.

Design proposal. The board has **not** been fabricated or tested on hardware yet.

![Schematic](docs/schematic.png)

![PCB top](docs/pcb_top.png)

![PCB bottom](docs/pcb_bottom.png)

## Files

| File | Description |
|---|---|
| `openfilmtext_trigger.kicad_pro` | KiCad 9 project |
| `openfilmtext_trigger.kicad_sch` | Schematic |
| `openfilmtext_trigger.kicad_pcb` | 2-layer through-hole PCB, 50.0 x 35.0 mm, routed on F.Cu and B.Cu |
| `openfilmtext_trigger.pretty/` | Project footprint library: 2.5 mm jack SJ1-2503A |
| `fp-lib-table`, `sym-lib-table` | Library tables (project jack library + KiCad standard libraries) |
| `docs/` | Schematic SVG/PDF/PNG, PCB top and bottom SVG/PNG |
| `exports/` | Gerbers, Excellon drill, drill map, position file (`openfilmtext_trigger-pos.csv`: comma-separated, millimetres) |

## Board

- Outline **50.0 x 35.0 mm**, corner radius 3.0 mm.
- **4x M3 mounting holes, 3.2 mm NPTH**, centres at 4.0 mm from each edge, i.e. **42.0 x 27.0 mm** pitch. The same pitch is stored as `trig_hole_pitch_x` / `trig_hole_pitch_y` in [`hardware/cad/params.scad`](../../../hardware/cad/params.scad) and used by the 2020 electronics bracket [`hardware/cad/electronics_bracket_2020.scad`](../../../hardware/cad/electronics_bracket_2020.scad).
- Pi side: bottom edge (J1). Camera side: top edge (J2 2.5 mm jack, J3 screw terminal).
- Galvanic isolation: U1 straddles a dashed silkscreen boundary. Measured minimum copper clearance between Pi-side nets and camera-side nets is **6.0 mm** (requirement >= 4 mm). No copper pours, no shared ground.

## Circuit

- **J1** 1x2 2.54 mm header: pin 1 = Raspberry Pi physical **pin 11 (BCM17)**, pin 2 = physical **pin 9 (GND)**.
- **R1** 330 ohm in series with the U1 LED: about (3.3 - 1.2) / 330 = 6 mA.
- **R2** 1 kohm + **D1** LED: optional trigger indicator on the Pi side, wired **in parallel** with the R1 + U1 LED branch (from GPIO17 to GND), so U1 keeps the full GPIO voltage. Leave R2 and D1 unfitted if not wanted (DNP).
- **U1** PC817 / LTV-817, DIP-4. Pin 1 anode, pin 2 cathode, pin 3 emitter, pin 4 collector.
- **JP1** 2x2 2.54 mm header, polarity select, with two jumper shunts:
  - pin 1 = collector (U1 pin 4), pin 2 = TIP, pin 3 = SLEEVE, pin 4 = emitter (U1 pin 3).
  - **Both jumpers horizontal** (pin 1-2 and pin 3-4): straight, collector to TIP, emitter to SLEEVE.
  - **Both jumpers vertical** (pin 1-3 and pin 2-4): swapped, collector to SLEEVE, emitter to TIP.
  - Never fit one horizontal and one vertical jumper, and never fit jumpers that join collector to emitter.
- **J2** 2.5 mm stereo jack, Same Sky / CUI **SJ1-2503A**, right-angle THT. Pad S = sleeve (terminal 1), pad T = tip (terminal 2). Terminal 3 (tip switch) and pad R = ring (terminal 4) are not connected.
- **J3** 2-pin 5.08 mm screw terminal (Phoenix MKDS 1,5/2-5,08 or compatible), in parallel with J2, for a bare-wire 2.5 mm remote cable. Pin 1 = TIP, pin 2 = SLEEVE.

## BOM

| Ref | Qty | Value | Footprint | Notes |
|---|---|---|---|---|
| J1 | 1 | 1x2 pin header 2.54 mm | `PinHeader_1x02_P2.54mm_Vertical` | to Raspberry Pi pin 11 / pin 9 |
| R1 | 1 | 330 ohm 1/4 W axial | `R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal` | LED current limit |
| R2 | 1 | 1 kohm 1/4 W axial | same as R1 | optional indicator, DNP allowed |
| D1 | 1 | 3 mm LED | `LED_D3.0mm` | optional indicator, DNP allowed; pad 1 = cathode |
| U1 | 1 | PC817 or LTV-817 | `DIP-4_W7.62mm` | DIP-4 socket optional |
| JP1 | 1 | 2x2 pin header 2.54 mm + 2 jumper shunts | `PinHeader_2x02_P2.54mm_Vertical` | polarity select |
| J2 | 1 | 2.5 mm jack SJ1-2503A | `openfilmtext_trigger:Jack_2.5mm_CUI_SJ1-2503A_Horizontal` | **VERIFY FOOTPRINT BEFORE FAB** |
| J3 | 1 | 2-pin screw terminal 5.08 mm | `TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal` | parallel fallback |
| H1-H4 | 4 | M3 mounting hole 3.2 mm | `MountingHole_3.2mm_M3` | 42.0 x 27.0 mm pitch |

## Polarity check (required)

1. Build and test the board **without** the camera first (see [`../../shutter_trigger.md`](../../shutter_trigger.md), section 8).
2. With the AE Motor Drive FN powered, measure the **open-circuit voltage and polarity** of its 2.5 mm remote socket with a multimeter set to DC volts, through the remote cable: the plug contact that reads positive is the positive contact.
3. Fit the JP1 jumpers so that the **collector (C)** reaches the positive contact and the **emitter (E)** reaches the negative contact:
   - positive on TIP: jumpers horizontal (straight);
   - positive on SLEEVE: jumpers vertical (swapped).
4. If the voltage reads 0 V or the polarity is unclear, do not guess. Re-check, and use a reed relay if the input is not polarity-defined.

## Fabrication notes

- 2 layers, 1.6 mm FR4, 1 oz copper. Minimum track width used: 0.6 mm.
- **VERIFY FOOTPRINT BEFORE FAB.** J2 uses the recommended PCB layout from the SJ1-2503A datasheet: four slotted holes 1.5 x 0.6 mm and one 1.5 mm NPTH locating hole. Other 2.5 mm jacks (PJ-320A style or panel types) have different pin positions; compare your part with the footprint before ordering.
- The jack barrel overhangs the top board edge by about 2.4 mm, so the plug enters from outside the board.
- The slotted jack holes are exported as routed slots (G85) in the drill file.

## Checks run

KiCad 9.0.2 `kicad-cli`:

- `sch erc`: 0 errors, 0 warnings.
- `pcb drc --schematic-parity`: 0 violations, 0 unconnected items, 0 parity issues.

Position file:

```bash
kicad-cli pcb export pos --format csv --units mm --side both \
  -o exports/openfilmtext_trigger-pos.csv openfilmtext_trigger.kicad_pcb
```

## Licence

Hardware design source, CERN-OHL-S-2.0 (see [`../../../LICENSE-HARDWARE`](../../../LICENSE-HARDWARE)).
