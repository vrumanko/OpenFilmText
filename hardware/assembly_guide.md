# Assembly guide

Mechanical assembly of the OpenFilmText optical bench. This guide describes the planned design; adapt dimensions to your camera, lens and OLED modules. See [BOM.csv](BOM.csv) for parts and [cad/README.md](cad/README.md) for planned CAD models.

## 1. Tools and preparation

- Hex keys for M5 and M3 screws, machinist square, steel ruler, spirit level.
- Clean, stable, heavy table; avoid locations near foot traffic, fans or vibrating equipment.
- Cotton gloves or clean hands for optics; lens cloth and blower.
- Work in a room that can be darkened.

## 2. Build and square the 2020 bench

1. Cut or obtain two straight 2020 rails of equal length (about 1000 mm; longer for long focal lengths and strong reduction). Check straightness against a steel ruler; reject bowed profiles.
2. Lay the rails parallel on the table. Join them with three cross members (near both ends and in the middle) using corner brackets and M5 T-nuts.
3. **Square the frame:** measure both diagonals between opposite corners of the rail ends. Adjust until the diagonals are equal (within ~0.5 mm) and the rails are parallel along their length.
4. Tighten brackets gradually in a cross pattern, re-checking diagonals after tightening.
5. Fit damping feet or place the bench on a heavy base. Check with a level that the bench does not rock.
6. Mark a reference scale or tape measure along one rail to record sled and carrier positions.

## 3. Camera sled

1. Mount the sliding sled plate on the rails. It should move smoothly but without play; use shims or adjustable guides if needed.
2. Attach the macro focusing rail to the sled, aligned with the bench axis.
3. Mount the camera on the focusing rail using the 1/4"-20 tripod socket (or quick-release plate).
4. **Align the camera axis with the bench axis:** the lens optical axis should be parallel to the rails and centred on the future OLED grid centre. Sight along the bench or use a laser pointer mounted temporarily in place of the lens.
5. Make sure the film plane is perpendicular to the rails. A small square placed against the camera back opening (back open, no film) can help check this.
6. Provide strain relief for the remote-release cable so that pulling the cable cannot move the camera.

## 4. OLED carrier plate (3-point kinematic mount)

1. Mount the OLED modules on the flat carrier plate. Modules must be **coplanar**: use a straightedge across the module faces and feeler gauge or light gap to check.
2. Keep gaps between modules as small and uniform as possible. Record gap widths.
3. Support the carrier on three adjustment screws arranged in a triangle, with springs holding the plate against the screw tips. Two screws control tip and tilt; all three together control distance if desired (otherwise use the sled).
4. Mount the carrier assembly on the rails at the calculated object distance (see [../docs/optical_setup.md](../docs/optical_setup.md)).
5. Route OLED cables behind the plate and secure them with clips.

## 5. Coplanar alignment (mirror trick)

Goal: film plane and OLED grid plane parallel.

1. Open the camera back (no film loaded) and lock the shutter open on **B** (bulb) if possible, with the mirror up.
2. Place a flat **front-surface mirror** against the film rails / pressure plate reference, or as close to the film plane as practical. If using a rear-surface mirror, be aware of the glass thickness offset; front-surface mirrors avoid double reflections.
3. Illuminate the OLED grid (display a bright alignment border or crosshair pattern from the calibration chart).
4. Look from behind the grid or use a camera/phone: compare the position and symmetry of reflections, or project a small laser along the optical axis and observe the reflected spot. If the reflected beam returns along the same path and the reflected pattern is centred and symmetric, the planes are close to parallel.
5. Alternatively, and more reliably, **photograph the calibration chart** and inspect the four corners. If one side is consistently softer, adjust the corresponding tip/tilt screw on the OLED carrier in small increments and repeat.
6. Record final screw positions.

## 6. Focus

1. Set the calculated distance between lens and grid, and lens extension for the magnification.
2. Display the calibration chart.
3. Adjust focus with the lens focusing ring or focusing rail while inspecting through the viewfinder with the diopter magnifier, or better, by exposing test frames.
4. Check centre and corners. If corners cannot be made sharp together with the centre, suspect field curvature, tilt, or a lens unsuitable for flat-field work.

## 7. Stray-light baffling

1. Build a shroud between the OLED grid and the lens, and between the lens and camera if there are gaps (bellows).
2. Line the inside with matte black flocking; avoid shiny black plastic.
3. Cover reflective metal parts near the optical path with matte black tape or paint.
4. Darken the room during exposure. Check for light leaks by exposing a frame with the OLED off; the negative should remain clear (base density only).

## 8. Vibration damping

1. Use mirror lock-up if the camera supports it.
2. Use the electrically isolated remote trigger; never touch the camera during exposure.
3. Add a settle delay after displaying a frame and after any mechanical movement (sequencer `--settle-ms`).
4. Keep motor drive operation from transmitting vibration into the next exposure: wait for advance to finish plus a dwell (`--advance-dwell-ms`).
5. Place the bench on damping feet or a heavy slab.

## 9. Cable strain relief

1. Secure all cables (OLED ribbons, trigger cable, power) to the bench or table with clips, leaving a small service loop.
2. Ensure cables cannot pull on the camera, lens or OLED carrier.
3. Keep power and motor cables away from signal cables where practical.
4. Label cables: OLED tiles (row/column), shutter trigger, advance sense.

## 10. Final checks before loading film

- [ ] Bench square, diagonals equal, no rocking.
- [ ] Camera and lens axis aligned with bench.
- [ ] OLED modules coplanar; carrier tip/tilt adjusted.
- [ ] Corner and centre focus acceptable on test exposures.
- [ ] Shroud fitted; dark frame shows no light leaks.
- [ ] Trigger tested with a multimeter and then with the camera **without film**.
- [ ] Cables strain-relieved and labelled.
