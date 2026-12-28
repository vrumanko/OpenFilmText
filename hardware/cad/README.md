# CAD files

Mechanical design sources for the OpenFilmText optical bench. This directory contains the parametric OpenSCAD models: the **2020 optical bench camera sled**, the **Waveshare 5.5" HDMI AMOLED (SKU 16103) carrier plate** (with and without its base bracket), the **2020 electronics bracket** for the Raspberry Pi and the trigger PCB, the **3-point kinematic tip/tilt stage**, and the light shroud: the **display-side light-shroud collar**, the **telescoping shroud tube** (display half and lens half) and the two lens-side adapters (**52 mm filter-ring adapter** and **barrel-clamp adapter**), plus dimensioned drawings. All parts are **design proposals**: they have not yet been printed or fitted to hardware.


## Files

| File | Description |
|---|---|
| [`params.scad`](params.scad) | Single source of truth for all dimensions. Every other `.scad` file includes it. Each value is tagged with its source (`[WS-2D]`, `[WS-3D]`, `[WS-WIKI]`, `[CANON]`, `[DESIGN]`) and values that must be measured are marked `// VERIFY ON UNIT`. |
| [`waveshare_16103_carrier.scad`](waveshare_16103_carrier.scad) | Vertical carrier plate for the Waveshare 16103 with a base bracket that bolts to the two 2020 rails with M5 screws and T-nuts. Eight M2.5 holes with rear counterbores leave a controlled 1.6 mm web, so an M2.5 x 4 mm screw enters the panel standoff only 2.4 mm. Relief pockets on the front face clear the HDMI shell and audio jack that stand proud of the standoff plane. Three bottom cable notches and one side cable window let the HDMI, Micro-USB and audio cables exit. A front lip locates the light-shroud collar, four M3 holes fix it, and a 4.0 mm deep blind gauge hole in the base checks screw length. With the base, the plate is carried by a **skirt** (the plate continued down to the rail top over the 112 mm base width; the bottom cable notches continue through it to the base top) and by two rear gussets whose height follows the plate (at least 16 mm up its back). Skirt and gussets scale with `camera_optical_axis_z`, so the carrier with base is one solid body for any camera height (`check_assembly.py` also checks it at 110 mm). The variant without base (`carrier_include_base=false`, for the kinematic stage) has three blind 4 mm relief holes, 3.4 mm deep, in its back for the adjuster screw tips. The panel centre (centre of the 3:2 crop) is placed at `camera_optical_axis_z + sled_thickness` above the rail top. |
| [`light_shroud_collar.scad`](light_shroud_collar.scad) | **Display-side light-shroud collar.** Matte-black tray bolted to the carrier with 4x M3 (M3 x 20 + nut on the carrier with base, M3 x 25 through the tilting plate of the kinematic stage). A shallow rear pocket registers on the carrier front lip (lip outline + 0.4 mm, 2.3 mm deep); a 9.2 mm deep pocket houses the whole panel, whose glass stands 8.7 mm in front of the carrier plate, so a 0.5 mm air gap remains and the collar never presses on the glass. The 2.4 mm front wall (tray 11.6 mm thick) hides the glossy glass outside the 105.0 x 69.9 mm opening, which is just outside the centred 103.0 x 68.7 mm 3:2 crop, so no imaged pixel is covered. Cable notches in the bottom and left walls match the carrier notches; they are only 5.2 mm deep (behind the glass) and should be taped after cabling. **Display-side** end of the light shroud: a 22 mm forward baffle (outer 111.0 x 75.9 mm) and a front lip that is raised 1.5 mm beyond the baffle on every side (outer 114.0 x 78.9 mm). The display half of the telescoping shroud slides over this raised lip until the lip edge seats on its 45 degree internal shoulder. A 45 degree chamfer under the raised lip joins it to the baffle, so nothing outside the panel pocket overhangs. |
| [`camera_sled_2020.scad`](camera_sled_2020.scad) | Sliding carriage for the Canon New F-1 + AE Motor Drive FN. A 1/4"-20 slot along the optical axis takes the tripod screw (head recessed in an underside counterbore slot). A rear reference lip stops rotation: push the back of the motor drive against it. Four M5 slots over the rail top slots lock the sled; counterbore slots on the top (10.5 mm wide, 3.2 mm deep) keep the M5 button heads (ISO 7380) below the sled top, under the motor drive. Two underside ribs ride in the rail slots to guide it. |
| [`drawings/optical_bench_layout.svg`](drawings/optical_bench_layout.svg), [`.png`](drawings/optical_bench_layout.png) | Side and top view of the 700 mm bench with sled, camera, lens, shroud and carrier, with the thin-lens distances and the optical-axis height. |
| [`drawings/waveshare_16103_carrier_drawing.svg`](drawings/waveshare_16103_carrier_drawing.svg), [`.png`](drawings/waveshare_16103_carrier_drawing.png) | Dimensioned front view and side section of the carrier: module outline, active area, 3:2 crop, mounting holes, cable notches, M3 collar holes, base bracket and the M2.5 x 4 mm screw-depth detail. |
| [`drawings/make_drawings.py`](drawings/make_drawings.py) | Regenerates the drawings (Python 3, matplotlib, cairosvg). |
| [`electronics_bracket_2020.scad`](electronics_bracket_2020.scad) | Side-mount bracket for **one** 2020 rail holding a Raspberry Pi 4/5 and the 50 x 35 mm OpenFilmText trigger PCB side by side. A vertical flange bolts to the side slot of the rail with 2x M5 screws and T-nuts; a tongue on the outer face of the flange (5.4 mm wide, 1.6 mm projection, 45 degree underside) enters the slot so the bracket sits square and cannot twist. The Pi sits on 4x M2.5 standoffs (5 mm high, 58.0 x 49.0 mm pattern) and the trigger PCB on 4x M3 standoffs (5 mm high, 42.0 x 27.0 mm pattern, matching `electronics/kicad/openfilmtext_trigger/openfilmtext_trigger.kicad_pcb`). The Pi GPIO edge faces the trigger PCB J1 input for a short 2-wire jumper; the Pi bottom edge (USB-C / micro HDMI on Pi 4), the Pi left edge (microSD) and the trigger PCB outer edge (2.5 mm jack) stay open. Through holes take nuts on the flat back face. |
| [`drawings/electronics_bracket_drawing.svg`](drawings/electronics_bracket_drawing.svg), [`.png`](drawings/electronics_bracket_drawing.png) | Dimensioned top view and end view of the electronics bracket: board outlines, hole patterns, flange, slot tongue, standoff heights and fasteners. Generated by [`drawings/make_electronics_bracket_drawing.py`](drawings/make_electronics_bracket_drawing.py). |
| [`kinematic_tip_tilt_stage.scad`](kinematic_tip_tilt_stage.scad) | 3-point tip/tilt stage in two printed parts, selected with `part = "both"` (default printable layout), `"base"` or `"tilt"`. The **base** is a foot on the two 2020 rails (M5 slots over the top slots, rail centre spacing from `params.scad`) with a fixed vertical plate and two rear gussets. The **tilting plate** (8 mm) is bolted to the back of the Waveshare carrier through the 4 existing M3 light-shroud collar holes (collar + carrier + tilting plate, M3 x 25 screws, nuts in hex recesses on the back of the tilting plate; 11 mm access windows in the fixed plate). The plate heights follow `camera_optical_axis_z`, like the carrier. The carrier must be printed without its base bracket: `openscad -D carrier_include_base=false -o stl/waveshare_16103_carrier_no_base.stl waveshare_16103_carrier.scad`. Three M3 x 25 adjustment screws enter from behind the fixed plate (5 mm holes for the screw angle), pass through compression springs (OD 6-7 mm, OFT-017, in plain 7.8 mm seats) in the 11 mm gap between the plates, and thread into M3 nuts in hex traps that open on the FRONT of the tilting plate: the screw pulls each nut against 4 mm of solid plate, and the carrier back closes the trap. The screw tips end in the carrier relief holes over the whole range. The springs push the plates apart so the screw heads stay seated (no backlash). The points form a right triangle around the optical axis: pivot, TIP screw 44 mm horizontally from the pivot (rotation about the vertical axis) and TILT screw 44 mm vertically above it (rotation about the horizontal axis), giving +/-3 degrees for +/-2.3 mm of screw travel (gap 8.7-13.3 mm, thread engagement at least 2.2 mm). The tilting plate repeats the carrier cable notches and side window. The panel centre stays at `camera_optical_axis_z + sled_thickness`. |
| [`lens_shroud_adapter_52mm.scad`](lens_shroud_adapter_52mm.scad) | **Lens-side** light-shroud adapter for the Canon New FD 100mm f/4 Macro (52 mm filter thread). A rear socket (ID `filter_ring_od + 0.3`, default 55.3 mm, 5 mm deep) is bonded or press-fitted onto a commercial 52 mm metal filter or step-up ring that screws onto the lens, so no fragile printed M52 x 0.75 thread is needed. A 45 degree shoulder steps to a 49.0 mm clear aperture (>= 48 mm, no vignetting at 1:2.86). The forward shroud sleeve (OD 74 mm, reached from the socket wall by a 45 degree cone) carries the lens half of the telescoping shroud toward the display-side collar `light_shroud_collar.scad`; a circumferential groove takes a rubber band or tie and a raised lip (45 degree underside) at the display-side end retains the tube. `filter_ring_od`, `filter_ring_h` and `lens_front_barrel_od` are marked `VERIFY ON UNIT`. |
| [`drawings/kinematic_and_shroud_adapter_drawing.svg`](drawings/kinematic_and_shroud_adapter_drawing.svg), [`.png`](drawings/kinematic_and_shroud_adapter_drawing.png) | Rear view of the kinematic stage with the right-triangle screw layout and tip/tilt axes, vertical section through the pivot and tilt screws, and axial cross-section of the 52 mm adapter. Generated by [`drawings/make_kinematic_and_shroud_adapter_drawing.py`](drawings/make_kinematic_and_shroud_adapter_drawing.py). |
| [`shroud_tube_tapered.scad`](shroud_tube_tapered.scad) | 2-section telescoping rectangular-to-round tapered light-shroud tube, selected with `part = "both"` (default preview), `"display_half"` or `"lens_half"`. The **display half** (180 mm) has a rectangular socket that slides over the raised lip of the display-side collar until the lip edge seats on a 45 degree internal shoulder, then tapers to a round spigot (OD 96 mm). The **lens half** (180 mm) has a round socket that slides over that spigot, with a nominal 40 mm overlap adjustable over about 15-60 mm, and tapers to a round socket over the lip of the 74 mm lens-side shroud sleeve. The shroud itself is about 300-345 mm long; with the collar (front lip 39.6 mm in front of the carrier plate) and a lens-side adapter this puts the lens front about 292-337 mm in front of the panel glass, which covers the real lens-to-display distance and lets the display tilt +/-3 degrees without loading the carrier. Both halves print upright, are at most 180 mm tall and fit a 220 x 220 mm bed without supports. |
| [`lens_shroud_clamp_barrel.scad`](lens_shroud_clamp_barrel.scad) | **Lens-side** barrel-clamp light-shroud adapter, a slip-on alternative to the 52 mm filter-ring adapter that needs no donor ring and no glue. A split ring (bore `lens_front_barrel_od + 0.4`, default 60.4 mm, **VERIFY ON UNIT**) slips over the front barrel of the FD 100mm f/4 Macro and is tightened with 1x M3 x 16 screw and M3 nut across two lugs, one on each side of the slit (nut in a hex trap in the outer face of the -Y lug). In front of the clamp, a 45 degree shoulder steps to the 49.0 mm clear aperture and the same 74 mm shroud sleeve, groove and lip as the 52 mm adapter, so the lens half of the shroud fits either adapter. |
| [`drawings/light_shroud_assembly_drawing.svg`](drawings/light_shroud_assembly_drawing.svg), [`.png`](drawings/light_shroud_assembly_drawing.png) | Dimensioned drawing of the full light-shroud assembly: display-side collar, telescoping display and lens halves, and the lens-side 52 mm filter-ring adapter or barrel-clamp adapter. Generated by [`drawings/make_light_shroud_assembly_drawing.py`](drawings/make_light_shroud_assembly_drawing.py). |
| [`check_stl_sync.py`](check_stl_sync.py) | Recompiles all 11 STL files and compares each with the committed mesh in `stl/` by geometry (triangle count, facet multiset rounded to 0.01 mm and independent of facet order, bounding box within 0.01 mm). It also checks manifoldness, OpenSCAD warnings and that every part is grounded at Z_min = 0, then runs `check_assembly.py` (skip with `--no-assembly`). Run by CI. |
| [`check_assembly.py`](check_assembly.py), [`check_assembly.scad`](check_assembly.scad) | Assembly and interference check in bench coordinates: collar vs panel and carrier lip, carrier vs panel rear parts, carrier / tilting plate / fixed base, collar bolts and nuts, adjuster screws at the smallest, nominal and largest gap, shroud halves seated on the collar lip and on both lens-side adapters (and stopped by their shoulders), sled screw heads, carrier with base vs rails, M5 rail bolts (with hex-key access) and panel rear parts; material behind every nut trap, the carrier face closing the adjuster traps, the web in front of the relief holes, both barrel-clamp lugs; and the screw-length / thread-engagement stack-ups from `params.scad`. Every STL in `stl/` must be one connected body, and the carrier-with-base checks are repeated at a tall camera height (`camera_optical_axis_z` = 110 mm, on a temporary copy of the sources), where the carrier must also export as one body. Run by CI. |
| [`stl/`](stl/) | Pre-exported STL meshes (11 files, see the mapping table below) built from the default `params.scad` (`camera_optical_axis_z = 70.0` mm placeholder). Re-export after measuring your unit. |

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
| `camera_optical_axis_z` | 70.0 | **VERIFY ON UNIT.** Height from the face that rests on the sled top to the lens centre. If a macro focusing rail and/or a quick-release clamp sits between sled and camera (assembly guide section 3), **their full height is part of this value**: measure with them installed. Canon publishes only overall sizes (New F-1 body 147 x 97 x 48 mm; with AE Motor Drive FN + Battery Pack FN 157 x 127 x 82 mm), not this height. The carrier and the kinematic stage follow it automatically. |
| `sled_thickness` | 8.0 | Camera sled plate thickness. Optical axis above rail top = `camera_optical_axis_z + sled_thickness`. |
| `rail_center_spacing` | 60.0 | Centre-to-centre spacing of the two parallel 2020 rails (40 mm inner gap, 80 mm outer-to-outer); rails bolt on top of the 3x 300 mm under-rail cross members with 90-degree corner brackets (`OFT-002`/`OFT-003`). |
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
openscad -o stl/waveshare_16103_carrier.stl         waveshare_16103_carrier.scad
openscad -o stl/waveshare_16103_carrier_no_base.stl -D carrier_include_base=false waveshare_16103_carrier.scad
openscad -o stl/light_shroud_collar.stl             light_shroud_collar.scad
openscad -o stl/camera_sled_2020.stl                camera_sled_2020.scad
openscad -o stl/electronics_bracket_2020.stl        electronics_bracket_2020.scad
openscad -o stl/kinematic_tip_tilt_base.stl         -D 'part="base"' kinematic_tip_tilt_stage.scad
openscad -o stl/kinematic_tip_tilt_plate.stl        -D 'part="tilt"' kinematic_tip_tilt_stage.scad
openscad -o stl/lens_shroud_adapter_52mm.stl        lens_shroud_adapter_52mm.scad
openscad -o stl/lens_shroud_clamp_barrel.stl        lens_shroud_clamp_barrel.scad
openscad -o stl/shroud_tube_display_half.stl        -D 'part="display_half"' shroud_tube_tapered.scad
openscad -o stl/shroud_tube_lens_half.stl           -D 'part="lens_half"'    shroud_tube_tapered.scad
```

Check that the committed meshes still match the sources:

```bash
python3 check_stl_sync.py        # STL sync, manifold, Z_min = 0, then the assembly check
python3 check_assembly.py        # assembly / interference check only
```

## Source `.scad` to exported `.stl`

| Source | Export option | Exported STL | Part |
|---|---|---|---|
| `params.scad` | — | — | Shared dimensions only; exports no geometry |
| [`waveshare_16103_carrier.scad`](waveshare_16103_carrier.scad) | default (`carrier_include_base=true`) | [`stl/waveshare_16103_carrier.stl`](stl/waveshare_16103_carrier.stl) | Carrier with its own base bracket, bolted directly to the rails |
| [`waveshare_16103_carrier.scad`](waveshare_16103_carrier.scad) | `-D carrier_include_base=false` | [`stl/waveshare_16103_carrier_no_base.stl`](stl/waveshare_16103_carrier_no_base.stl) | Carrier plate only, bolted to the kinematic tilting plate |
| [`light_shroud_collar.scad`](light_shroud_collar.scad) | default | [`stl/light_shroud_collar.stl`](stl/light_shroud_collar.stl) | Display-side light-shroud collar |
| [`camera_sled_2020.scad`](camera_sled_2020.scad) | default | [`stl/camera_sled_2020.stl`](stl/camera_sled_2020.stl) | Camera sled |
| [`electronics_bracket_2020.scad`](electronics_bracket_2020.scad) | default | [`stl/electronics_bracket_2020.stl`](stl/electronics_bracket_2020.stl) | Raspberry Pi + trigger PCB bracket |
| [`kinematic_tip_tilt_stage.scad`](kinematic_tip_tilt_stage.scad) | `-D 'part="base"'` | [`stl/kinematic_tip_tilt_base.stl`](stl/kinematic_tip_tilt_base.stl) | Kinematic stage base |
| [`kinematic_tip_tilt_stage.scad`](kinematic_tip_tilt_stage.scad) | `-D 'part="tilt"'` | [`stl/kinematic_tip_tilt_plate.stl`](stl/kinematic_tip_tilt_plate.stl) | Kinematic tilting plate |
| [`shroud_tube_tapered.scad`](shroud_tube_tapered.scad) | `-D 'part="display_half"'` | [`stl/shroud_tube_display_half.stl`](stl/shroud_tube_display_half.stl) | Telescoping shroud, display half |
| [`shroud_tube_tapered.scad`](shroud_tube_tapered.scad) | `-D 'part="lens_half"'` | [`stl/shroud_tube_lens_half.stl`](stl/shroud_tube_lens_half.stl) | Telescoping shroud, lens half |
| [`lens_shroud_adapter_52mm.scad`](lens_shroud_adapter_52mm.scad) | default | [`stl/lens_shroud_adapter_52mm.stl`](stl/lens_shroud_adapter_52mm.stl) | Lens-side 52 mm filter-ring adapter |
| [`lens_shroud_clamp_barrel.scad`](lens_shroud_clamp_barrel.scad) | default | [`stl/lens_shroud_clamp_barrel.stl`](stl/lens_shroud_clamp_barrel.stl) | Lens-side barrel-clamp adapter |

The default `part="both"` of `kinematic_tip_tilt_stage.scad` and `shroud_tube_tapered.scad` is only a side-by-side preview and is not exported.

Preview: `openscad waveshare_16103_carrier.scad`. Each file prints its key derived dimensions to the console.

## Print settings

- Material: **matte black PETG** preferred (stiffer, less creep); matte black PLA is acceptable indoors away from heat.
- 0.2 mm layers, 4 perimeters, 40 % infill. Every STL in [`stl/`](stl/) is exported already in its print orientation, with `Z_min = 0`, so it drops onto the slicer bed without rotating or flipping.
- `waveshare_16103_carrier.scad`, `kinematic_tip_tilt_stage.scad` and `camera_sled_2020.scad` have `print_orientation = true` by default. Set `-D print_orientation=false` to get the bench assembly coordinates instead (X optical axis, Z up, Z = 0 at the rail top).
- Carrier with base (`stl/waveshare_16103_carrier.stl`): exported lying on the **front locating lip**, with the rail base foot pointing **up** and the gussets sloping upward. The back face cannot be the bed face, because the base and gussets are attached to it and would point down through the bed. The 2 mm front lip is the only bed contact, so the plate and skirt front face sits 2 mm above the bed and is an unsupported overhang of about 15800 mm² (2 mm supports). The skirt carries the base, so the base no longer overhangs. No axis-aligned orientation of this part is fully support-free: standing on the base leaves the plate bottom edge outside the skirt overhanging at 26.6 mm, and the side edges are rounded. Use supports under the front face, or print the no-base plate if the carrier is bolted to the kinematic stage.
- Carrier without base (`stl/waveshare_16103_carrier_no_base.stl`): exported flat on its **back** face, front lip upward, `Z_min = 0`. The back face is the flattest face. The rear M2.5 counterbores open upward; their only downward faces above the bed are the small counterbore floors, which bridge. Clean the counterbores before fitting the screws.
- Display-side collar (`stl/light_shroud_collar.stl`): pocket (carrier) face down. **Supports are required inside the panel pocket only**: its 2.4 mm front wall spans 142 x 76 mm over the pocket (about 4,900 mm² of ceiling). Use tree / organic supports "touching build plate" restricted to the pocket, and clean the pocket floor (the face in front of the glass) carefully; nothing else on the collar needs support (the raised front lip has a 45 degree chamfer underneath; the 5.2 mm cable notches are short bridges).
- Electronics bracket: lay the plate on its **back** face. Standoffs, flange and the slot tongue (with its 45 degree underside) rise from the bed, so no supports are needed.
- Sled (`stl/camera_sled_2020.stl`): exported standing on the flat **rear end face** (`X = 0`), where the 6 mm rear reference lip is flush with the plate rear, so the 110 mm plate rises vertically. Lying flat is not support-free: ribs-down leaves the plate underside 1.8 mm above the bed between the guide ribs, and top-down leaves the plate top 6 mm above the bed because the rear lip is taller than the plate. The rear end is preferred to the front end because the rear face is 14 mm thick (plate plus lip) while the front face is 8 mm, and the guide ribs start 7 mm from the rear but end 2 mm from the front. The rib ends are small downward faces (about 20 mm²) 7 mm above the bed; the M5 and tripod slots become horizontal slots and bridge.
- Kinematic base (`stl/kinematic_tip_tilt_base.stl`): exported flat on the **front** face of the fixed plate, with the rail foot pointing straight **up** and the gussets sloping upward. The spring seats on the front face are 1.2 mm recesses opening onto the bed (about 116 mm², small bridges). The nut access windows are vertical holes.
- Kinematic tilting plate (`stl/kinematic_tip_tilt_plate.stl`): exported flat with its **front** (carrier side) face on the bed, centred near `X = 0`, `Y = 0`. The three adjuster nut traps open onto the bed (their hex ceilings bridge); the spring seats and the collar-bolt nut recesses on the back face open upward. `part="both"` stays a side-by-side preview with the base upright.
- Lens-side 52 mm filter-ring adapter and barrel-clamp adapter: rear (lens side) face on the bed, no supports. The steps that would overhang are 45 degree cones: socket wall to the 74 mm sleeve, socket / clamp bore to the 49 mm aperture, the underside of the retention lip and the groove ceiling.
- Telescoping shroud display half: rectangular socket end on the bed; the internal shoulder from the socket to the stop opening is a 45 degree chamfer. Lens half: overlap socket end (the larger end) on the bed. Both stand upright, at most 180 mm tall, no supports.
- Paint or line any glossy printed surfaces facing the display with matte black paint or flocking.

## Fastener checklist

| Qty | Item | Used for |
|---|---|---|
| 8 | **M2.5 x 4 mm** screw (never longer) | Panel standoffs to carrier, from the back |
| 4 | M3 x 20 mm screw + M3 nut | Display-side light-shroud collar to the carrier with base (grip 15 mm) |
| 2 | M5 x 10 mm screw + M5 T-nut for 2020 | Carrier base bracket to rails |
| 4 | M5 x 12 mm button-head screw (ISO 7380) + M5 T-nut for 2020 | Camera sled locking slots (heads in the top counterbore slots) |
| 1 | 1/4"-20 tripod screw, length to suit the sled and counterbore | AE Motor Drive FN tripod socket |
| 4 | M2.5 x 16 mm screw + M2.5 nut | Raspberry Pi 4/5 through the 5 mm standoffs and the 5 mm plate (grip 11.6 mm), nut under the plate |
| 4 | M3 x 16 mm screw + M3 nut | Trigger PCB through the 5 mm standoffs and the 5 mm plate (grip 11.6 mm), nut under the plate |
| 2 | M5 x 10 mm screw + M5 T-nut for 2020 | Electronics bracket flange to the side slot of one 2020 rail |
| 2 | M5 x 10 mm screw + M5 T-nut for 2020 | Kinematic stage base foot to the rails |
| 4 | M3 x 25 mm screw + M3 nut | Display-side collar + carrier (without base) + kinematic tilting plate (grip 20 mm, nuts in the hex recesses) |
| 3 | M3 x 25 mm adjustment screw (fine pitch preferred) + M3 washer | Kinematic tip/tilt adjusters (OFT-017) |
| 3 | M3 hex nut | In the traps on the FRONT face of the kinematic tilting plate (fit before bolting the plate to the carrier) |
| 3 | Compression spring, OD 6-7 mm, free length 15-20 mm, solid height below 7 mm | Between tilting and fixed plates (OFT-017) |
| 1 | 52 mm metal filter ring or step-up ring + epoxy / CA glue | Lens thread to the lens-side 52 mm filter-ring adapter (not needed with the barrel-clamp adapter) |
| 1 | M3 x 16 mm screw + M3 nut | Barrel-clamp adapter lugs (alternative lens-side adapter; nut in the -Y lug trap) |
| 3 | Rubber band or cable tie | Shroud joints: collar to display half, overlap, lens half to lens-side sleeve |


## File formats

- **Source:** OpenSCAD (`.scad`) for all parts in this directory, with shared dimensions in `params.scad`.
- **Exchange:** STEP AP214 or AP242 (`.step`) exported from the source, for users of other CAD tools.
- **Printed parts:** the committed STL meshes in [`stl/`](stl/) are exported in print orientation at `Z = 0`; preferred material is matte black PETG.

## Contribution conventions

1. **Units:** millimetres and degrees.
2. **Parametric design:** keep shared dimensions in `params.scad` (rail spacing, panel size, optical axis height) so variants can be derived.
3. **Coordinate system:** rail axis = X (optical axis), horizontal across the bench = Y, vertical = Z. In the bench assembly coordinates, Z = 0 is the top face of the 2020 rails; the committed STL files are instead exported in print orientation, grounded at Z = 0 (see Print settings).
4. **Naming:** lower case with underscores; each exported STL is named after its part (see the mapping table above). After changing a source, re-export the affected STL files and run `python3 check_stl_sync.py`.
5. **Drawings:** include a dimensioned PDF or SVG drawing for parts that must be machined or drilled.
6. **Hardware callouts:** list screws, T-nuts and inserts in [../BOM.csv](../BOM.csv).
7. **Licence:** CAD files are hardware design sources licensed under CERN-OHL-S-2.0 (see [../../LICENSE-HARDWARE](../../LICENSE-HARDWARE)). Keep the copyright and licence notice with the files.
8. **Verification:** state whether a part has been printed/machined and tested, or is a design proposal.
