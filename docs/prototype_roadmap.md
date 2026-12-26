# Prototype roadmap

Phased plan from a bare bench to a validated archival writer. Exit criteria are deliberately measurable.

## Phase 0 – Bench and single-OLED test

**Goal:** prove that a single OLED module can be imaged sharply onto film.

- Build the 2020 extrusion bench with camera sled and a simple OLED holder.
- Mount one monochrome OLED module and a 90–150 mm macro/process lens.
- Generate the calibration chart (`software/calibration/generate_test_chart.py`) and display it on the OLED.
- Find best focus and aperture; bracket exposure.
- Expose a short test roll on one or two films.

**Exit criteria:**
- Calibration chart readable on film with a loupe; line-pair groups resolved at the planned character scale.
- Documented best aperture and exposure for the tested OLED brightness.

## Phase 1 – Tiled grid and manual trigger

**Goal:** image a flat multi-module OLED grid.

- Build the 3-point kinematic OLED carrier plate for a 2×2 or 2×3 grid.
- Align modules coplanar; minimize gaps.
- Align film plane and grid plane (mirror trick, corner focus).
- Add light baffle/shroud.
- Render multi-tile frames with `software/renderer/render_frame.py`; trigger the camera manually or with a cable release.

**Exit criteria:**
- All four corners and centre equally sharp on test frames.
- ~2,000 characters per frame readable at grade B or better (see [density_testing.md](density_testing.md)).

## Phase 2 – Automated optocoupler sequencer

**Goal:** unattended exposure and advance of a full roll.

- Build and test the galvanically isolated shutter trigger.
- Verify camera remote connector voltage and polarity with a multimeter.
- Implement GPIO or serial backend for the sequencer (`software/sequencer/sequencer.py`).
- Synchronize display, settle, exposure and motor advance; add end-of-roll protection.
- Log every run to JSON.

**Exit criteria:**
- A full 36-exposure roll written automatically without double exposures, skipped frames or overlaps.
- No electrical connection between controller ground and camera electronics.

## Phase 3 – >10k characters/frame density validation and open CAD release

**Goal:** demonstrate archival density and publish reproducible designs.

- Run the density matrix at 5,000, 10,000 and 15,000 characters per frame on CMS 20 II, Pan F Plus 50 and Delta 100.
- Evaluate with loupe and scanner; publish results with full settings.
- Improve optics, alignment or OLED choice based on results.
- Publish FreeCAD and STEP files for sled, carrier, baffle and rail mounts.
- Write the archive format notes: frame headers, checksums, index frames and volume structure.

**Exit criteria:**
- >10,000 loupe-readable characters per frame at grade A or B on at least three consecutive frames.
- CAD sources and assembly guide sufficient for others to reproduce the bench.

## Beyond Phase 3

- Optional reader: digitizing rig and decoding/OCR verification tools.
- Error-detection metadata and human-readable indexes on film.
- Long-term storage recommendations and periodic inspection procedure.
