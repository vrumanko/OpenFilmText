# Assembly guide

Mechanical assembly of the OpenFilmText optical bench. This guide describes the planned design; adapt dimensions to your camera, lens and display. The primary display is the **Waveshare 5.5" HDMI AMOLED (SKU 16103)**; notes for the optional tiled SPI PMOLED fallback are marked as such. See [BOM.csv](BOM.csv) for parts and [cad/README.md](cad/README.md) for the CAD models and drawings.

## 1. Tools and preparation

- Hex keys for M5 and M3 screws, machinist square, steel ruler, spirit level.
- Clean, stable, heavy table; avoid locations near foot traffic, fans or vibrating equipment.
- Cotton gloves or clean hands for optics; lens cloth and blower.
- Work in a room that can be darkened.

## 2. Build and square the 2020 bench

1. Cut or obtain two straight 2020 rails of equal length. For the Canon New FD 100 mm f/4 Macro at the 1:2.86 reduction, use **700 mm** rails (650-750 mm is acceptable): the thin-lens film-to-screen track is about 521 mm, and the real lens needs a few centimetres more, so 700 mm leaves room for the sled, the carrier base and focusing. Use longer rails only for longer focal lengths or stronger reduction. Check straightness against a steel ruler; reject bowed profiles.
2. Lay the rails parallel on the table. Join them with three cross members (near both ends and in the middle) using corner brackets and M5 T-nuts.
3. **Square the frame:** measure both diagonals between opposite corners of the rail ends. Adjust until the diagonals are equal (within ~0.5 mm) and the rails are parallel along their length.
4. Tighten brackets gradually in a cross pattern, re-checking diagonals after tightening.
5. Fit damping feet or place the bench on a heavy base. Check with a level that the bench does not rock.
6. Mark a reference scale or tape measure along one rail to record sled and carrier positions.

## 3. Camera sled

1. Mount the sliding sled plate on the rails (printed part: [cad/camera_sled_2020.scad](cad/camera_sled_2020.scad); its underside ribs ride in the rail slots and the rear lip is the rotation reference). It should move smoothly but without play; use shims or adjustable guides if needed.
2. Attach the macro focusing rail to the sled, aligned with the bench axis.
3. Mount the camera on the focusing rail using the 1/4"-20 tripod socket (or quick-release plate).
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

### 4.4 Optical-axis height alignment

The display centre must sit on the camera optical axis. In the CAD parts the height of the optical axis above the top of the 2020 rails is `camera_optical_axis_z + sled_thickness`, where `camera_optical_axis_z` is the height from the bottom of the AE Motor Drive FN to the lens centre. Canon does not publish this height, so measure it on your unit and set it in [cad/params.scad](cad/params.scad) before printing the carrier. The carrier then places the centre of the panel (and of the 3:2 crop) at that height automatically.

1. Measure `camera_optical_axis_z`: stand the camera with the AE Motor Drive FN on a flat surface, and measure vertically from that surface to the centre of the lens front. Record the value.
2. Print the carrier with that value, mount it, and fit the panel with M2.5 x 4 mm screws only.
3. Fit the FN-AD or FN-PD focusing screen (laser matte with grid) if available. Display the calibration chart with its centre cross.
4. Look through the viewfinder and check that the chart centre cross lies on the centre of the screen grid, and that the chart edges are parallel to the grid lines. Shift the carrier sideways on its M5 base slots for left/right centring.
5. If the chart centre is consistently above or below the grid centre, re-measure `camera_optical_axis_z`; small vertical errors can be corrected with thin shims under the carrier base or under the sled, and the correction recorded.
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

## 6. Focus

1. Set the calculated distance between lens and grid, and lens extension for the magnification.
2. Display the calibration chart.
3. Adjust focus with the lens focusing ring or focusing rail while inspecting through the viewfinder with the diopter magnifier, or better, by exposing test frames.
4. Check centre and corners. If corners cannot be made sharp together with the centre, suspect field curvature, tilt, or a lens unsuitable for flat-field work.

## 7. Stray-light baffling and glare control

1. Fit the printed light-shroud collar ([cad/light_shroud_collar.scad](cad/light_shroud_collar.scad)) to the carrier with 4x M3 screws, then build a shroud between the collar and the lens, and between the lens and camera if there are gaps (bellows).
2. Line the inside with matte black flocking; avoid shiny black plastic.
3. Cover reflective metal parts near the optical path with matte black tape or paint.
4. Darken the room during exposure. Check for light leaks by exposing a frame with the display showing all black; the negative should remain clear (base density only).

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

## 10. Final checks before loading film

- [ ] Bench square, diagonals equal, no rocking.
- [ ] Camera and lens axis aligned with bench.
- [ ] Display mounted flat (fallback grid: modules coplanar); carrier tip/tilt adjusted.
- [ ] Waveshare panel screws are M2.5 and no longer than 4 mm.
- [ ] Display shows 1920 × 1080 fullscreen 1:1 in landscape.
- [ ] Corner and centre focus acceptable on test exposures.
- [ ] Shroud and anti-reflection mask fitted; all-black frame shows no light leaks or glass reflections.
- [ ] Trigger tested with a multimeter and then with the camera **without film**.
- [ ] Cables strain-relieved and labelled.
