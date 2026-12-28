# Assembly guide

Mechanical assembly of the OpenFilmText optical bench. This guide describes the current design; adapt dimensions to your camera, lens and display. The primary display is the **Waveshare 5.5" HDMI AMOLED (SKU 16103)**; notes for the optional tiled SPI PMOLED fallback are marked as such. See [BOM.csv](BOM.csv) for parts and [cad/README.md](cad/README.md) for the CAD models and drawings.

All 11 printed parts are committed in [cad/stl/](cad/stl/) already exported in their print orientation, grounded at `Z = 0` (`print_orientation = true` by default in the sources), so they can be sliced without rotating. Print settings and the orientation of each part are listed under [Print settings](cad/README.md#print-settings) in the CAD README. For the 3-point kinematic stage, print the carrier without its base ([cad/stl/waveshare_16103_carrier_no_base.stl](cad/stl/waveshare_16103_carrier_no_base.stl)), which prints flat and support-free; the monolithic carrier with base ([cad/stl/waveshare_16103_carrier.stl](cad/stl/waveshare_16103_carrier.stl)) needs supports under its 2 mm recessed front face, and the display-side collar needs supports inside its panel pocket. Measure `camera_optical_axis_z` (section 4.4) **before** printing the carrier and the kinematic stage.

## 1. Tools and preparation

- Hex keys for M5 and M3 screws, machinist square, steel ruler, spirit level.
- Clean, stable, heavy table; avoid locations near foot traffic, fans or vibrating equipment.
- Cotton gloves or clean hands for optics; lens cloth and blower.
- Work in a room that can be darkened.

## 2. Build and square the 2020 bench

1. Cut or obtain two straight 2020 rails of equal length. For the Canon New FD 100 mm f/4 Macro at the 1:2.86 reduction, use **700 mm** rails (650-750 mm is acceptable): the thin-lens film-to-screen track is about 521 mm, and the real lens needs a few centimetres more, so 700 mm leaves room for the sled, the carrier base and focusing. Use longer rails only for longer focal lengths or stronger reduction. Check straightness against a steel ruler; reject bowed profiles.
2. **Mount the rails on top of the three under-rail cross members:** lay the three 300 mm cross members (`OFT-002`) flat on the table (near both ends and in the middle) as transverse feet, and rest the two 700 mm parallel rails (`OFT-001`) **on top of them**, centred along the cross members at **60 mm centre-to-centre** (**40 mm** inner gap between rails, **80 mm** outer-to-outer width). This matches `rail_center_spacing = 60.0` in the printed CAD parts, widens the footprint against tipping, and keeps the top T-slots completely clear for sliding the sled and carrier.
3. **Fasten every crossing:** at each of the 6 rail-to-cross-member intersections, bolt the rail down to the cross member using **two 2020 90-degree cast corner brackets** (`OFT-003`, 12 total — one on each side of the rail/cross-member crossing, sitting on the cross member top face against the rail side face) with **M5 T-nuts** (`OFT-004`) and **M5 x 8 / M5 x 10 screws** (`OFT-005`). Leave the screws snug enough to hold alignment while still allowing fine adjustment.
4. **Square the frame and verify spacing:** check that the inner gap between the two rails is **40.0 mm** (60.0 mm centre-to-centre) at both ends and the middle, and measure both diagonals between opposite corners of the rail ends until they are equal (within ~0.5 mm).
5. Tighten all 12 corner brackets gradually in a cross pattern, re-checking the 40 mm inner gap and diagonals after tightening.
6. Fit the four vibration-damping feet (`OFT-006`) under the outer ends of the front and rear cross members (or place the bench on a heavy base). Check with a level that the bench does not rock.
7. Mark a reference scale or tape measure along one rail to record sled and carrier positions.

## 3. Camera sled

1. Mount the sliding sled plate on the rails (printed part: [cad/camera_sled_2020.scad](cad/camera_sled_2020.scad); its underside ribs ride in the rail slots and the rear lip is the rotation reference) with 4x M5 x 12 button-head screws (ISO 7380, `OFT-051`) and T-nuts; the heads sit in the counterbore slots on the sled top. It should move smoothly but without play; use shims or adjustable guides if needed.
2. Optional: attach the macro focusing rail (`OFT-007`) to the sled, aligned with the bench axis. **Its height raises the optical axis:** if you use it (or a quick-release clamp, `OFT-009`), measure `camera_optical_axis_z` with it installed (section 4.4), so the carrier puts the display at the right height.
3. Mount the camera on the focusing rail, or directly on the sled with the 1/4"-20 screw from below (`OFT-056`), using the tripod socket of the AE Motor Drive FN (or a quick-release plate).
4. **Align the camera axis with the bench axis:** the lens optical axis should be parallel to the rails and centred on the future display centre. Sight along the bench or use a laser pointer mounted temporarily in place of the lens.
5. Make sure the film plane is perpendicular to the rails. A small square placed against the camera back opening (back open, no film) can help check this.
6. Provide strain relief for the remote-release cable so that pulling the cable cannot move the camera.

## 4. Display carrier plate (3-point kinematic mount)

### 4.1 Waveshare 5.5" HDMI AMOLED (SKU 16103) — primary display

> **CRITICAL — screw length:** the panel has M2.5 mounting holes. According to the Waveshare wiki, mounting screws **MUST NOT exceed M2.5 × 4 mm**. Longer screws will damage the AMOLED panel. Measure every screw before use, and include the thickness of any washer, standoff or plate that the screw passes through when judging how far it enters the panel.

1. Check the panel outline: 140.4 × 74.76 mm, 4.8 mm thick (AMOLED + PCB), 11 mm with the HDMI holder. Active area 121.8 × 68.7 mm.
2. Prepare a flat carrier plate with clearance holes or standoffs matching the panel's M2.5 hole positions (printed part: [cad/waveshare_16103_carrier.scad](cad/waveshare_16103_carrier.scad), drawing [cad/drawings/waveshare_16103_carrier_drawing.png](cad/drawings/waveshare_16103_carrier_drawing.png)). Prefer a mounting method where the screw length inside the panel is known and ≤ 4 mm (for example, thin plate + short screws, or standoffs that limit penetration).
3. Handle the panel by its edges; do not press on the glass or PCB.
4. Fit the M2.5 screws loosely first, check that the panel sits flat without bending, then tighten gently and evenly. Do not force or overtighten.
5. Mount the panel in **landscape** orientation (1920 × 1080).
6. Connect a short right-angle HDMI/Micro-HDMI cable to the Raspberry Pi and a 5 V Micro-USB power cable (250 mA all-black to 650 mA all-white). Add strain relief so cables cannot pull or twist the panel.
7. The capacitive touch layer is not used; do not connect it, and avoid touching the glass.

### 4.2 Tiled SPI PMOLED grid — optional fallback

1. Mount the OLED modules on the flat carrier plate. Modules must be **coplanar**: use a straightedge across the module faces and feeler gauge or light gap to check.
2. Keep gaps between modules as small and uniform as possible. Record gap widths.

### 4.3 Kinematic adjustment (both variants)
1. Support the carrier on three adjustment screws arranged in a triangle, with springs holding the plate against the screw tips. Two screws control tip and tilt; all three together control distance if desired (otherwise use the sled).
2. Mount the carrier assembly on the rails at the calculated object distance (see [../docs/optical_setup.md](../docs/optical_setup.md)).
3. Route display cables behind the plate and secure them with clips.

#### 4.3.1 Printed 3-point kinematic stage (Waveshare 16103)

Printed parts: [cad/kinematic_tip_tilt_stage.scad](cad/kinematic_tip_tilt_stage.scad) (base and tilting plate), drawing [cad/drawings/kinematic_and_shroud_adapter_drawing.png](cad/drawings/kinematic_and_shroud_adapter_drawing.png).

1. Print the carrier **without** its base bracket and gussets: `openscad -D carrier_include_base=false -o stl/waveshare_16103_carrier_no_base.stl waveshare_16103_carrier.scad`. Fit the panel with the 8x M2.5 x 4 mm screws **before** the tilting plate covers the back of the carrier (the screw heads sit recessed in the counterbores).
2. Press the 3x M3 nuts into the hex traps on the **front** (carrier side) face of the tilting plate; the carrier back closes the traps. Then bolt the display-side light-shroud collar, the carrier and the tilting plate together through the 4 M3 collar holes with **M3 x 25 mm** screws (`OFT-053`); their nuts sit in the hex recesses on the back of the tilting plate.
3. Put one compression spring (OD 6-7 mm) on each of the 3 adjustment points between the tilting plate and the fixed plate, locating it in the spring seats. Insert the 3x M3 x 25 mm adjustment screws with M3 washers from behind the fixed plate, through the plate and into the trapped nuts, until the nominal gap is about 11 mm at all three points. The screw tips then end in the relief holes in the carrier back; the usable range is 8.7-13.3 mm (+/-3 degrees).
4. Bolt the base foot to the two 2020 rails with 2x M5 screws and T-nuts. The carrier cable notches and side window are repeated in the tilting plate; lead the cables down and back, and secure them so they cannot pull on the tilting plate.
5. The 4 carrier nuts can be reached from behind through the access windows in the fixed plate.

### 4.4 Optical-axis height alignment

The display centre must sit on the camera optical axis. In the CAD parts the height of the optical axis above the top of the 2020 rails is `camera_optical_axis_z + sled_thickness`, where `camera_optical_axis_z` is the height from the face that rests on the sled top to the lens centre, **including the macro focusing rail and quick-release clamp if they are used** (section 3). Canon does not publish this height, so measure it on your unit and set it in [cad/params.scad](cad/params.scad) before printing the carrier. The carrier (and the kinematic stage) then places the centre of the panel (and of the 3:2 crop) at that height automatically. The carrier with base stays one solid part at any height: its skirt (the plate continued down to the rail top) and its gussets grow with `camera_optical_axis_z`.

1. Measure `camera_optical_axis_z`: stand the camera with the AE Motor Drive FN on a flat surface, or on the focusing rail / quick-release clamp exactly as it will sit on the sled, and measure vertically from that surface (the underside of the rail or clamp when used) to the centre of the lens front. Record the value.
2. Print the carrier with that value, mount it, and fit the panel with M2.5 x 4 mm screws only.
3. Fit the FN-AD or FN-PD focusing screen (laser matte with grid) if available. Display the calibration chart with its centre cross.
4. Look through the viewfinder and check that the chart centre cross lies on the centre of the screen grid, and that the chart edges are parallel to the grid lines. Shift the carrier sideways on its M5 base slots for left/right centring.
5. If the chart centre is consistently above or below the grid centre, re-measure `camera_optical_axis_z` (forgotten focusing-rail height is the usual cause); small vertical errors can be corrected with thin shims under the carrier base or under the sled, and the correction recorded.
6. Check that the imaged 3:2 crop is centred in the viewfinder frame, then lock the M5 screws.

See [cad/drawings/optical_bench_layout.png](cad/drawings/optical_bench_layout.png) for the side and top layout, distances and axis height.

## 5. Coplanar alignment (mirror trick)

Goal: film plane and display plane parallel.

1. Open the camera back (no film loaded) and lock the shutter open on **B** (bulb) if possible, with the mirror up.
2. Place a flat **front-surface mirror** against the film rails / pressure plate reference, or as close to the film plane as practical. If using a rear-surface mirror, be aware of the glass thickness offset; front-surface mirrors avoid double reflections.
3. Illuminate the display (display a bright alignment border or crosshair pattern from the calibration chart).
4. Look from behind the grid or use a camera/phone: compare the position and symmetry of reflections, or project a small laser along the optical axis and observe the reflected spot. If the reflected beam returns along the same path and the reflected pattern is centred and symmetric, the planes are close to parallel.
5. Alternatively, and more reliably, **photograph the calibration chart** and inspect the four corners. If one side is consistently softer, adjust the corresponding tip/tilt screw on the display carrier in small increments and repeat.
6. Record final screw positions.

**Adjusting the printed kinematic stage (mirror trick):**
1. With the front-surface mirror at the film plane and the shutter open on B, shine a small laser or a collimated spot along the optical axis from the display side, or observe the reflection of an illuminated crosshair on the display.
2. Turn the **TIP screw** (horizontal from the pivot, viewed from behind) in small steps, e.g. 1/8 turn. It rotates the display about the **vertical** axis, so the reflected spot moves left/right. Standard M3 pitch is 0.5 mm per turn; over the 44 mm tip lever, 1/8 turn is about 0.08 degrees.
3. Turn the **TILT screw** (vertical above the pivot). It rotates the display about the **horizontal** axis, so the reflected spot moves up/down. Over the 44 mm tilt lever, 1/8 turn is about 0.08 degrees.
4. Leave the **pivot** screw as the reference. Turning all three screws by the same amount shifts the display slightly along the optical axis; refocus afterwards.
5. Stop when the reflected spot returns along the incident path (or the reflected crosshair is centred and symmetric), then confirm with calibration-chart exposures of all four corners. The stage allows at least +/-3 degrees. Record the final screw positions.

## 6. Focus

1. Set the calculated distance between lens and grid, and lens extension for the magnification.
2. Display the calibration chart.
3. Adjust focus with the lens focusing ring or focusing rail while inspecting through the viewfinder with the diopter magnifier, or better, by exposing test frames.
4. Check centre and corners. If corners cannot be made sharp together with the centre, suspect field curvature, tilt, or a lens unsuitable for flat-field work.

## 7. Stray-light baffling and glare control

1. Fit the printed **display-side light-shroud collar** ([cad/light_shroud_collar.scad](cad/light_shroud_collar.scad)) over the panel onto the carrier front lip, with 4x M3 x 20 mm screws and nuts (`OFT-052`; M3 x 25, `OFT-053`, through the tilting plate when the kinematic stage is used). The collar is a tray: the panel sits in its pocket with 0.5 mm of air in front of the glass, so it never presses on the panel. Lead the cables out through the notches in its bottom and left walls, then close the notches with black tape.
2. Fit one **lens-side adapter** to the FD 100mm f/4 Macro (drawing [cad/drawings/light_shroud_assembly_drawing.png](cad/drawings/light_shroud_assembly_drawing.png)):
   - **52 mm filter-ring adapter** ([cad/lens_shroud_adapter_52mm.scad](cad/lens_shroud_adapter_52mm.scad)): measure the outer diameter of your commercial 52 mm metal filter or step-up ring and set `filter_ring_od` in [cad/params.scad](cad/params.scad) before printing. Bond the ring into the rear socket with epoxy or CA glue (matte black inside), let it cure, then screw the ring onto the 52 mm filter thread.
   - **Barrel-clamp adapter** ([cad/lens_shroud_clamp_barrel.scad](cad/lens_shroud_clamp_barrel.scad)), the alternative without a donor ring: measure the lens front barrel outer diameter and set `lens_front_barrel_od` in [cad/params.scad](cad/params.scad) before printing. Slip the split ring over the front barrel, put the M3 nut into the hex trap of the -Y lug and tighten the 1x M3 x 16 screw (`OFT-049`) across the two lugs until the clamp holds without marking the barrel. The filter thread stays free.
   Both lens-side adapters have the same 74 mm shroud sleeve with a groove and a raised lip.
3. Fit the **telescoping shroud tube** ([cad/shroud_tube_tapered.scad](cad/shroud_tube_tapered.scad)). Slide the rectangular socket of the display half ([cad/stl/shroud_tube_display_half.stl](cad/stl/shroud_tube_display_half.stl)) over the raised lip of the display-side collar until the lip edge seats on its 45 degree internal shoulder, and secure it with a rubber band or tape. Slide the overlap socket of the lens half ([cad/stl/shroud_tube_lens_half.stl](cad/stl/shroud_tube_lens_half.stl)) over the round spigot of the display half. Slide the lens end of the lens half over the lip of the lens-side shroud sleeve until its internal shoulder seats on the lip, and secure it in the sleeve groove with a rubber band or tie.
4. Slide the overlap (nominal 40 mm, about 15-60 mm) so the shroud bridges the real focusing distance without touching the focusing ring, and leave enough overlap and play for the +/-3 degree tip/tilt adjustment of the display. Check that the tube does not shift focus.
5. **Close the built-in eyepiece shutter of the Canon New F-1 Eye-Level Finder FN** (or cap the viewfinder eyepiece) before dark-shroud Bulb exposures. In this mode the shutter stays open while the display is black, so room light entering the eyepiece from outside the shroud can leak backward through the viewfinder onto the film.
6. Line the inside with matte black flocking; avoid shiny black plastic.
7. Cover reflective metal parts near the optical path with matte black tape or paint.
8. Darken the room during exposure. Check for light leaks by exposing a frame with the display showing all black; the negative should remain clear (base density only).

**Glossy cover glass (Waveshare 16103):** the panel is covered with glossy 6H toughened glass that reflects the lens, the camera body and any light in the room.

- Line the shroud with matte black flocking so that the glass reflects only black.
- Add a matte-black **anti-reflection mask** around the lens barrel / front of the camera so that bright or reflective parts are not mirrored in the glass.
- Block off-axis stray light entering from the sides of the shroud; cover LEDs on the Raspberry Pi and display board.
- Clean the glass with a lens cloth before closing the shroud.
- Verify with an all-black test exposure and by inspecting dark areas of a calibration-chart exposure for faint reflected shapes.

## 8. Vibration damping

1. The Canon New F-1 has no mirror lock-up. Use the dark-shroud exposure mode (`--mode dark-shroud`): the shutter opens in B (Bulb) with the display black, and `--mirror-settle-ms` lets mirror-slap vibration decay before the frame is shown. The shroud must be light-tight for this to work. On cameras with mirror lock-up, use it.
2. Use the electrically isolated remote trigger; never touch the camera during exposure.
3. Add a settle delay after displaying a frame and after any mechanical movement (sequencer `--settle-ms`).
4. Keep motor drive operation from transmitting vibration into the next exposure: wait for advance to finish plus a dwell (`--advance-dwell-ms`).
5. Place the bench on damping feet or a heavy slab.

## 9. Cable strain relief

1. Secure all cables (HDMI and 5 V USB cables for the AMOLED, or OLED ribbons for the fallback grid, trigger cable, power) to the bench or table with clips, leaving a small service loop.
2. Ensure cables cannot pull on the camera, lens or display carrier.
3. Keep power and motor cables away from signal cables where practical.
4. Label cables: HDMI, display 5 V power, shutter trigger, advance sense (and OLED tiles row/column for the fallback grid).

## 10. Electronics bracket

1. Mount the printed 2020 electronics bracket ([cad/electronics_bracket_2020.scad](cad/electronics_bracket_2020.scad), [cad/stl/electronics_bracket_2020.stl](cad/stl/electronics_bracket_2020.stl), drawing [cad/drawings/electronics_bracket_drawing.png](cad/drawings/electronics_bracket_drawing.png)) on the **side slot** of one 2020 rail with 2x M5 screws and T-nuts, so the top slots stay clear for the sled and carrier. The slot tongue keeps the bracket square.
2. Fit the Raspberry Pi 4/5 on the 4x M2.5 standoffs with M2.5 x 16 mm screws and nuts (`OFT-054`), and the KiCad trigger PCB ([../electronics/kicad/openfilmtext_trigger/](../electronics/kicad/openfilmtext_trigger/README.md)) on the 4x M3 standoffs with M3 x 16 mm screws and nuts (`OFT-055`); the nuts go under the bracket plate.
3. Connect the short 2-wire jumper from the Pi GPIO header (physical pin 11 / BCM 17 and pin 9 / GND) to J1 of the trigger PCB, and the 2.5 mm remote cable from J2 (or J3) to the AE Motor Drive FN. Keep these cables clear of the moving sled; see [../electronics/shutter_trigger.md](../electronics/shutter_trigger.md).

## 11. Final checks before loading film

- [ ] Bench square, diagonals equal, no rocking.
- [ ] Camera and lens axis aligned with bench.
- [ ] Display mounted flat (fallback grid: modules coplanar); carrier tip/tilt adjusted.
- [ ] Waveshare panel screws are M2.5 and no longer than 4 mm.
- [ ] Display shows 1920 × 1080 fullscreen 1:1 in landscape.
- [ ] Corner and centre focus acceptable on test exposures.
- [ ] Shroud and anti-reflection mask fitted; all-black frame shows no light leaks or glass reflections.
- [ ] Eye-Level Finder FN eyepiece shutter closed (or eyepiece capped) for dark-shroud Bulb exposures.
- [ ] Trigger tested with a multimeter and then with the camera **without film**.
- [ ] Cables strain-relieved and labelled.
