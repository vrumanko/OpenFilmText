# CAD files

Mechanical design sources for the OpenFilmText optical bench. This directory contains the first parametric OpenSCAD models: the **2020 optical bench camera sled**, the **Waveshare 5.5" HDMI AMOLED (SKU 16103) carrier plate** and the **light-shroud collar**, plus dimensioned drawings. All parts are **design proposals**: they have not yet been printed or fitted to hardware.

Later assemblies (3-point kinematic tip/tilt stage, full shroud tube, rail feet, electronics bracket) are still planned; see [Planned assemblies](#planned-assemblies-not-yet-modelled).

## Files

| File | Description |
|---|---|
| [`params.scad`](params.scad) | Single source of truth for all dimensions. Every other `.scad` file includes it. Each value is tagged with its source (`[WS-2D]`, `[WS-3D]`, `[WS-WIKI]`, `[CANON]`, `[DESIGN]`) and values that must be measured are marked `// VERIFY ON UNIT`. |
| [`waveshare_16103_carrier.scad`](waveshare_16103_carrier.scad) | Vertical carrier plate for the Waveshare 16103 with a base bracket that bolts to the two 2020 rails with M5 screws and T-nuts. Eight M2.5 holes with rear counterbores leave a controlled 1.6 mm web, so an M2.5 x 4 mm screw enters the panel standoff only 2.4 mm. Relief pockets on the front face clear the HDMI shell and audio jack that stand proud of the standoff plane. Three bottom cable notches and one side cable window let the HDMI, Micro-USB and audio cables exit. A front lip locates the light-shroud collar, four M3 holes fix it, and a 4.0 mm deep blind gauge hole in the base checks screw length. The panel centre (centre of the 3:2 crop) is placed at `camera_optical_axis_z + sled_thickness` above the rail top. |
| [`light_shroud_collar.scad`](light_shroud_collar.scad) | Matte-black baffle collar bolted to the carrier with 4x M3. A pocket on its back registers on the carrier front lip. The opening is 105.0 x 69.9 mm, just outside the centred 103.0 x 68.7 mm 3:2 crop, so no imaged pixel is covered while the flange and baffle hide the glossy glass outside the crop. A 22 mm forward baffle and a raised lip hold a light-tight shroud tube toward the lens. |
| [`camera_sled_2020.scad`](camera_sled_2020.scad) | Sliding carriage for the Canon New F-1 + AE Motor Drive FN. A 1/4"-20 slot along the optical axis takes the tripod screw (head recessed in an underside counterbore slot). A rear reference lip stops rotation: push the back of the motor drive against it. Four M5 slots over the rail top slots lock the sled, and two underside ribs ride in the rail slots to guide it. |
| [`drawings/optical_bench_layout.svg`](drawings/optical_bench_layout.svg), [`.png`](drawings/optical_bench_layout.png) | Side and top view of the 700 mm bench with sled, camera, lens, shroud and carrier, with the thin-lens distances and the optical-axis height. |
| [`drawings/waveshare_16103_carrier_drawing.svg`](drawings/waveshare_16103_carrier_drawing.svg), [`.png`](drawings/waveshare_16103_carrier_drawing.png) | Dimensioned front view and side section of the carrier: module outline, active area, 3:2 crop, mounting holes, cable notches, M3 collar holes, base bracket and the M2.5 x 4 mm screw-depth detail. |
| [`drawings/make_drawings.py`](drawings/make_drawings.py) | Regenerates the drawings (Python 3, matplotlib, cairosvg). |
| [`stl/`](stl/) | Pre-exported STL meshes (`waveshare_16103_carrier.stl`, `light_shroud_collar.stl`, `camera_sled_2020.stl`) built from the default `params.scad` (`camera_optical_axis_z = 70.0` mm placeholder). Re-export after measuring your unit. |

## Optical geometry used for the layout

Canon New FD 100 mm f/4 Macro, thin-lens approximation, imaged width 36.0 mm on the centred 103.0 mm 3:2 crop:

- magnification m = 36.0 / 103.0 = 0.3495 (reduction 1:2.86)
- object distance (lens to display) u = f (1 + 1/m) = 386.1 mm
- image distance (lens to film) v = f (1 + m) = 135.0 mm
- film-to-screen track D = u + v = 521.1 mm

The real multi-element lens measures these distances from its principal planes, whose separation adds a few centimetres, and the lens extends for close focus. Use **700 mm** 2020 rails (650-750 mm is acceptable) so the sled and carrier have room to focus.

## Customising `params.scad`

Change values only in `params.scad`, then re-export the parts. The most important ones:

| Parameter | Default | Meaning |
|---|---|---|
| `camera_optical_axis_z` | 70.0 | **VERIFY ON UNIT.** Height from the bottom of the AE Motor Drive FN (the face resting on the sled) to the lens centre. Canon publishes only overall sizes (New F-1 body 147 x 97 x 48 mm; with AE Motor Drive FN + Battery Pack FN 157 x 127 x 82 mm), not this height. The carrier follows it automatically. |
| `sled_thickness` | 8.0 | Camera sled plate thickness. Optical axis above rail top = `camera_optical_axis_z + sled_thickness`. |
| `rail_center_spacing` | 60.0 | Centre spacing of the two rails. **VERIFY ON UNIT** against your cross members. |
| `rail_slot_mouth` | 6.0 | Slot mouth of the 2020 profile (sled guide ribs are this minus 0.4 mm). **VERIFY ON UNIT**; V-slot profiles are wider at the face. |
| `rail_length` | 700.0 | Recommended rail length. |
| `clamp_web_t` | 1.6 | Material left under the M2.5 screw head. Do not increase it so far that the screw no longer engages, and never reduce the screw limit. |
| `panel_holes` | see file | Eight M2.5 standoff positions from the Waveshare STEP model. **VERIFY ON UNIT.** |

## Waveshare 16103 dimensions: verified and to check

Verified from the official Waveshare 2D drawing (wiki "5.5inch HDMI AMOLED", 2D Drawing PDF) and the official 3D STEP model `5_5INCH-HDMI-AMOLED_ASM`:

- Module outline 140.40 x 74.76 mm (2D drawing, +/- 0.05).
- Active area 121.76 x 68.70 mm (2D drawing, +/- 0.10), centred in the outline.
- Glass front to PCB back 4.70 mm; glass front to rear face of the M2.5 standoffs 8.70 mm (2D drawing). Glass front to rearmost point (HDMI shell) 11.03 mm (STEP); wiki: 11 mm with HDMI holder.
- Eight M2.5 standoffs, 5.50 mm outer diameter (STEP). Positions in the front view (origin = module centre, +x right, +z up): (61.75, 31.13), (61.75, -16.60), (39.75, 25.60), (39.75, -23.40), (-18.25, 25.60), (-18.25, -23.40), (-60.22, 31.13), (-48.25, -31.37). The 2D drawing confirms the outer spans 122.0 mm horizontally and 62.50 mm vertically. The pattern is not symmetric.
- Connector positions on the bottom edge and the rear HDMI / audio bodies (STEP), used for the notches and relief pockets.
- Screw limit: mounting screws must not exceed M2.5 x 4 mm (Waveshare wiki).

Check on the actual unit with calipers before printing:

- The eight hole positions (taken from the STEP model; confirm against your panel).
- Direction in which the second Micro-USB plug (on the back, left half in the front view) exits; the side window assumes it can be led to the left edge.
- Standoff internal thread depth (the design engages 2.4 mm).
- `camera_optical_axis_z`, 2020 slot mouth and rail centre spacing.

## Exporting STL

From this directory (OpenSCAD 2021.01 or later):

```bash
openscad -o carrier.stl waveshare_16103_carrier.scad
openscad -o collar.stl  light_shroud_collar.scad
openscad -o sled.stl    camera_sled_2020.scad
```

Preview: `openscad waveshare_16103_carrier.scad`. Each file prints its key derived dimensions to the console.

## Print settings

- Material: **matte black PETG** preferred (stiffer, less creep); matte black PLA is acceptable indoors away from heat.
- 0.2 mm layers, 4 perimeters, 40 % infill, no supports needed for the orientations below.
- Carrier: lay the plate on its **back** face. The base bracket and gussets then rise vertically from the bed, so no supports are needed. Clean the counterbores before fitting the screws.
- Collar: flange back face down.
- Sled: print it **upside down** (guide ribs pointing up) so no supports are needed; the underside counterbore for the tripod screw head then faces up.
- Paint or line any glossy printed surfaces facing the display with matte black paint or flocking.

## Fastener checklist

| Qty | Item | Used for |
|---|---|---|
| 8 | **M2.5 x 4 mm** screw (never longer) | Panel standoffs to carrier, from the back |
| 4 | M3 x 10 mm screw + M3 nut | Light-shroud collar to carrier |
| 2 | M5 x 10 mm screw + M5 T-nut for 2020 | Carrier base bracket to rails |
| 4 | M5 x 12 mm screw + M5 T-nut for 2020 | Camera sled locking slots |
| 1 | 1/4"-20 tripod screw, length to suit the sled and counterbore | AE Motor Drive FN tripod socket |


## Planned assemblies (not yet modelled)

| Assembly | Planned files | Description |
|---|---|---|
| **Camera sled** | `camera_sled.FCStd`, `camera_sled.step` | Sliding carriage on the 2020 rails holding the camera body (via 1/4"-20 tripod screw) and optionally the lens on a macro focusing rail. The OpenSCAD sled above is the first version. |
| **3-point kinematic OLED carrier plate** | `oled_carrier.FCStd`, `oled_carrier.step` | Tip/tilt adjustment on three adjustment screws with springs so the display plane can be made parallel to the film plane. |
| **Light baffle / shroud** | `light_shroud.FCStd`, `light_shroud.step` | Matte-black enclosure or bellows between the display and the lens. The collar above is the display-side end of it. |
| **2020 extrusion rail mounts** | `rail_mounts.FCStd`, `rail_mounts.step` | Feet, cross-member brackets, end stops and mounting plates for two parallel 2020 rails, including vibration-damping feet. |
| **Controller and electronics bracket** | `electronics_bracket.FCStd`, `electronics_bracket.step` | Mount for Raspberry Pi, optocoupler board and cable strain relief. |

## File formats

- **Source:** OpenSCAD (`.scad`) for the parts in this directory; FreeCAD (`.FCStd`), preferably FreeCAD 1.0 or later, for future assemblies.
- **Exchange:** STEP AP214 or AP242 (`.step`) exported from the source, for users of other CAD tools.
- **Optional:** STL or 3MF for printed parts, clearly marked with print orientation and material (e.g. PETG, matte black).
- Do not commit FreeCAD backup files (`.FCStd1`, `.FCBak`); they are ignored by `.gitignore`.

## Contribution conventions

1. **Units:** millimetres and degrees.
2. **Parametric design:** keep shared dimensions in `params.scad` (rail spacing, panel size, optical axis height) so variants can be derived.
3. **Coordinate system:** rail axis = X (optical axis), horizontal across the bench = Y, vertical = Z. In the OpenSCAD parts, Z = 0 is the top face of the 2020 rails.
4. **Naming:** `<assembly>_<part>_v<major>.<minor>.FCStd`, lower case, underscores.
5. **Drawings:** include a dimensioned PDF or SVG drawing for parts that must be machined or drilled.
6. **Hardware callouts:** list screws, T-nuts and inserts in [../BOM.csv](../BOM.csv).
7. **Licence:** CAD files are hardware design sources licensed under CERN-OHL-S-2.0 (see [../../LICENSE-HARDWARE](../../LICENSE-HARDWARE)). Keep the copyright and licence notice with the files.
8. **Verification:** state whether a part has been printed/machined and tested, or is a design proposal.
