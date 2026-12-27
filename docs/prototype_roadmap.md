# Prototype roadmap

Phased plan from a bare bench to a validated archival writer. Exit criteria are deliberately measurable.

## Phase 0 – Bench and single-panel HDMI AMOLED test

**Goal:** prove that the Waveshare 5.5" HDMI AMOLED (SKU 16103) can be imaged sharply onto film.

- Build the 2020 extrusion bench: 2× 700 mm parallel rails at 60 mm centre-to-centre bolted on top of 3× 300 mm under-rail cross members with 12× 90° corner brackets ([../hardware/assembly_guide.md](../hardware/assembly_guide.md)), with the printed camera sled ([../hardware/cad/stl/camera_sled_2020.stl](../hardware/cad/stl/camera_sled_2020.stl)) and display carrier.
- Mount the Waveshare 5.5" HDMI AMOLED using its M2.5 holes. **Screws must not exceed M2.5 × 4 mm**, or they will damage the panel.
- Connect the panel to a Raspberry Pi over HDMI and power it with 5 V via Micro-USB. The panel reports portrait 1080 × 1920 in its EDID by default; configure the Pi for landscape 1920 × 1080 and verify 1:1 pixel mapping with a fullscreen test image.
- Mount the Canon New FD 100mm f/4 Macro; set the reduction to about 1:2.86 (m ≈ 0.35) so the centred 1620 × 1080 (3:2) area fills the 36 × 24 mm frame.
- Generate the calibration chart (`software/calibration/generate_test_chart.py`, default 1920 × 1080) and display it fullscreen.
- Find best focus and aperture; bracket exposure.
- Expose a short test roll on one or two films.

**Exit criteria:**
- Calibration chart readable on film with a loupe; line-pair groups resolved at the planned character scale.
- Documented best aperture and exposure for the tested display brightness.

## Phase 1 – Full-frame alignment, glare control and manual trigger

**Goal:** image the whole 3:2 active area uniformly, without reflections from the glossy cover glass.

- Build the printed 3-point kinematic tip/tilt stage (±3°) with the carrier without base for the single AMOLED panel (no module tiling or coplanar alignment between modules is needed).
- Align the film plane and the panel plane (mirror trick, corner focus).
- Fit the printed matte-black light shroud (display-side collar, 2-piece telescoping tube, and the 52 mm filter-ring or barrel-clamp lens adapter; [assembly drawing](../hardware/cad/drawings/light_shroud_assembly_drawing.png)) and a lens/camera anti-reflection mask; check an all-black frame for reflections. Close the Eye-Level Finder FN eyepiece shutter during dark-shroud Bulb exposures.
- Render frames with `software/renderer/render_frame.py` (default `waveshare-5.5` preset) in white and green (`--color green`); trigger the camera manually or with a cable release.
- Optional fallback: a tiled 2×3 SPI PMOLED grid (`--preset spi-2x3`) can be evaluated separately as a low-density / ESP32-only alternative.

**Exit criteria:**
- All four corners and centre equally sharp on test frames.
- ~2,000 characters per frame readable at grade B or better, and a first check at ~5,000 (see [density_testing.md](density_testing.md)).

## Phase 2 – Automated optocoupler sequencer

**Goal:** unattended exposure and advance of a full roll.

- Build and test the galvanically isolated shutter trigger: the KiCad 9 2-layer through-hole PC817 trigger PCB ([../electronics/kicad/openfilmtext_trigger/](../electronics/kicad/openfilmtext_trigger/README.md)), mounted with the Raspberry Pi on the printed 2020 electronics bracket ([../hardware/cad/stl/electronics_bracket_2020.stl](../hardware/cad/stl/electronics_bracket_2020.stl)).
- Verify camera remote connector voltage and polarity with a multimeter.
- Implement GPIO or serial backend for the sequencer (`software/sequencer/sequencer.py`).
- Synchronize display, settle, exposure and motor advance; add end-of-roll protection.
- Log every run to JSON.

**Exit criteria:**
- A full 36-exposure roll written automatically without double exposures, skipped frames or overlaps.
- No electrical connection between controller ground and camera electronics.

## Phase 3 – >10k characters/frame density validation and open CAD release

**Goal:** demonstrate archival density and publish reproducible designs.

- Run the density matrix at 5,000, 10,000 and 15,000 characters per frame (and higher if legible) on CMS 20 II, Pan F Plus 50 and Delta 100, in white and green.
- The Waveshare 1620 × 1080 crop has a theoretical capacity of ~12,500 characters at 10 × 14 px and ~18,200 at 8 × 12 px cells, before margins.
- Evaluate with loupe and scanner; publish results with full settings.
- Improve optics, alignment, glare control or rendering (white vs green) based on results.
- Publish the parametric OpenSCAD sources and the 11 ready-to-slice STL files for the sled, carrier, kinematic stage, light shroud and electronics bracket ([../hardware/cad/](../hardware/cad/README.md)).
- Write the archive format notes: frame headers, checksums, index frames and volume structure.

**Exit criteria:**
- >10,000 loupe-readable characters per frame at grade A or B on at least three consecutive frames.
- CAD sources and assembly guide sufficient for others to reproduce the bench.

## Beyond Phase 3

- Optional reader: digitizing rig and decoding/OCR verification tools.
- Error-detection metadata and human-readable indexes on film.
- Long-term storage recommendations and periodic inspection procedure.
