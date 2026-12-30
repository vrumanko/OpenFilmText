# OpenFilmText

[![CI](https://github.com/vrumanko/OpenFilmText/actions/workflows/ci.yml/badge.svg)](https://github.com/vrumanko/OpenFilmText/actions/workflows/ci.yml)
[![Software License: MIT](https://img.shields.io/badge/software-MIT-blue.svg)](LICENSE-SOFTWARE)
[![Hardware License: CERN-OHL-S-2.0](https://img.shields.io/badge/hardware-CERN--OHL--S--2.0-green.svg)](LICENSE-HARDWARE)

**Open-source analog 35 mm film text archival system using macro optics, a high-PPI AMOLED display, and a motorized, electrically triggered 35 mm camera. Expected archive lifespan can reach 500 years.**

![OpenFilmText optical bench concept illustration](docs/images/openfilmtext_concept.jpg)

## Overview

OpenFilmText photographs high-contrast monospaced text rendered on a single high-PPI AMOLED panel onto standard 35 mm black-and-white silver-gelatin film. Every 24 × 36 mm frame is self-describing — carrying a frame header, alignment fiducials, and an optional SHA-256 checksum — and targets **>10,000 loupe-readable characters per frame**.

Unlike magnetic, optical, or flash media, a developed silver-gelatin negative requires no proprietary reader, firmware, or power to recover: light and an 8–10× loupe (or any camera/scanner) are enough. Everything runs locally and offline.

### Archival longevity & standards

Under **ISO 18901:2010**, properly fixed and archivally washed black-and-white silver-gelatin film is rated by **Life Expectancy (LE)** when stored at 21 °C / 50 % RH:

| Film base | ISO 18901 rating | Example stocks | Storage guidance |
|---|---|---|---|
| **Polyester (PET)** | **Up to 500 years (`LE-500`)** | Adox CMS 20 II (100 µm PET) | ≤ 21 °C, ≤ 50 % RH |
| **Cellulose-ester (acetate)** | **Up to 100 years (`LE-100`)** | Ilford Pan F Plus 50, Ilford Delta 100 | ≤ 2–7 °C, 30–50 % RH recommended to slow vinegar syndrome |

Relevant standards: **ISO 18901:2010** (silver-gelatin stability & residual thiosulfate limits), **ISO 18911:2010** (storage conditions & handling), **ISO 18902** (photo-safe polyester/polypropylene/polyethylene enclosures — no PVC or glassine), and **ISO 18916:2025** (Photographic Activity Test for enclosures). Full developing, archival washing, and storage recipes are in [docs/film_processing.md](docs/film_processing.md).

---

## How it works

```mermaid
flowchart LR
    subgraph Controller["Raspberry Pi (air-gapped)"]
        R["Renderer & Pipeline<br/>UTF-8 text → 1920×1080 PNGs"]
        S["Sequencer<br/>dark-shroud state machine"]
        R --> S
    end

    subgraph Trigger["Isolated Trigger PCB"]
        O["PC817 optocoupler<br/>→ 2.5 mm remote plug"]
    end

    subgraph Bench["2020 Aluminium Optical Bench"]
        G["Waveshare 5.5″ HDMI AMOLED<br/>centred 1620×1080 (3:2) crop"]
        L["Canon New FD<br/>100 mm f/4 Macro"]
        C["Canon New F-1 +<br/>AE Motor Drive FN"]
        G -- "light" --> L -- "1:2.86 image" --> C
    end

    S -- "HDMI" --> G
    S -- "GPIO (BCM 17)" --> O
    O -- "galvanically isolated closure" --> C
```

1. **Paginate & render** — Convert UTF-8 text into 36-frame roll packs with a Roll Index cover frame, per-frame headers, corner fiducials, and SHA-256 checksums (`archive_pipeline.py` or `render_frame.py`).
2. **Align & calibrate** — Square the display plane to the film plane with the 3-point kinematic stage (mirror method), then dial in focus and exposure with `generate_test_chart.py` and `exposure_bracket.py`.
3. **Expose (dark-shroud mode)** — Because the Canon New F-1 has no mirror lock-up, the sequencer blanks the AMOLED to true black, opens the shutter in **B (Bulb)** through the optocoupler, waits for mirror vibration to decay, illuminates the frame for the exact exposure duration, blanks the display, and closes the shutter so the AE Motor Drive FN advances to the next frame. (Standard `--mode shutter-timed` is also supported.)
4. **Develop** — Process and archivally wash the roll per stock datasheet ([docs/film_processing.md](docs/film_processing.md)).
5. **Verify** — Inspect with an 8–10× loupe or run `verify_scan.py` on digitized negatives to check headers, SHA-256 digests, and character/word error rates against `manifest.json`.
6. **Store** — Cut, sleeve in PAT-certified enclosures, and store cool, dry, and dark alongside a paper index.

---

## Reference hardware

| Subsystem | Reference part | Key details | Docs |
|---|---|---|---|
| **Camera** | **Canon New F-1 + AE Motor Drive FN** | Motorized advance, **2.5 mm sub-miniature** remote socket (not Canon T3), 12× AA alkaline Battery Pack FN (no AA Ni-Cd), 6 V 4LR44 body battery. Compatible alternatives: Nikon F3 + MD-4, FM2/FE2 + MD-12, Olympus OM-2/OM-4 + MD-2. | [Camera compatibility](docs/camera_compatibility.md) |
| **Lens** | **Canon New FD 100 mm f/4 Macro** | Native 1:2 without extension tubes, 0.45 m min focus, 52 mm filter thread, flat-field sharpness at f/5.6–f/8. Compact alternative: New FD 50 mm f/3.5 Macro. | [Optical setup](docs/optical_setup.md) |
| **Display** | **Waveshare 5.5″ HDMI AMOLED (SKU 16103)** | 1920 × 1080 (~400 PPI, 0.0635 mm pitch), centred 3:2 crop **1620 × 1080 px** (~103.0 × 68.7 mm) with zero tile seams, 5 V Micro-USB. **Mounting screws must not exceed M2.5 × 4 mm.** Glossy glass requires a matte-black shroud. *(Optional fallback: tiled 2×3 SPI PMOLED via `--preset spi-2x3`.)* | [CAD & carrier](hardware/cad/README.md) |
| **Optical bench** | **2020 aluminium extrusion frame** | 2× 700 mm parallel rails at 60 mm centre spacing (40 mm inner gap) bolted on top of 3× 300 mm under-rail cross members with 12× 90° cast L-brackets; 3D-printed camera sled, 3-point kinematic tip/tilt stage (±3°), display-side shroud collar, telescoping shroud tube, and lens-side shroud adapter (52 mm filter ring or barrel clamp). | [BOM](hardware/BOM.csv) · [Assembly guide](hardware/assembly_guide.md) |
| **Controller** | **Raspberry Pi 4 / 5** | Fullscreen HDMI output (`fbdev` or `pygame`), GPIO trigger (BCM 17), offline storage. *(Optional ESP32 for SPI fallback.)* | [RPi display config](software/sequencer/rpi_config_waveshare16103.txt) |
| **Shutter trigger** | **Custom 2-layer KiCad PC817 PCB** | Galvanically isolated optocoupler (6 mm creepage gap), 330 Ω input resistor, polarity jumper, 2.5 mm jack + parallel screw terminal. | [Trigger circuit](electronics/shutter_trigger.md) · [KiCad project](electronics/kicad/openfilmtext_trigger/README.md) |

### Optical & density parameters

| Parameter | Value |
|---|---|
| Film frame | 24 × 36 mm (864 mm²) |
| Reproduction ratio | **1:2.86** (*m* ≈ 0.35×; 103.0 × 68.7 mm active crop → 36 × 24 mm film) |
| Display pixel on film | ~22 µm |
| Thin-lens geometry (100 mm) | Object distance *u* ≈ 386 mm, image distance *v* ≈ 135 mm, film-to-screen track ≈ 521 mm |
| Working aperture | f/5.6–f/8 (balancing diffraction against field curvature) |
| Required film resolution | ~20–30 lp/mm for ~0.25 × 0.35 mm character cells (well within Adox CMS 20 II / Pan F Plus 50 / Delta 100) |
| Text rendering | Pure white `(255,255,255)` or pure green `(0,255,0)` on true black (green minimizes chromatic aberration on panchromatic B&W film) |
| Raw grid capacity (1620 × 1080) | ~12,500 chars (10×14 px) · ~18,200 chars (8×12 px) · ~36,400 chars (6×8 px) before margins/header/footer |

Full calculations and test methodology: [docs/optical_setup.md](docs/optical_setup.md) and [docs/density_testing.md](docs/density_testing.md).

---

## Design drawings & PCB

All 11 printable parts ([`hardware/cad/stl/`](hardware/cad/stl/)) are parametric OpenSCAD models exported ready to slice, grounded at `Z = 0` (`print_orientation = true` by default), and checked in CI geometrically against their sources and for assembly interference and fastener fit. They include the 2-piece telescoping light shroud from the display to the lens, which ends in either the 52 mm filter-ring adapter or the barrel-clamp adapter. The KiCad 9 trigger PCB ([`electronics/kicad/openfilmtext_trigger/`](electronics/kicad/openfilmtext_trigger/README.md)) ships with ERC/DRC-clean Gerbers and drill files.

| Optical bench (700 mm 2020 rails) | Waveshare 5.5″ AMOLED carrier plate |
|---|---|
| ![Optical bench layout](hardware/cad/drawings/optical_bench_layout.png) | ![Waveshare 16103 carrier drawing](hardware/cad/drawings/waveshare_16103_carrier_drawing.png) |

| 3-point kinematic tip/tilt stage & 52 mm adapter | Isolated PC817 shutter trigger PCB (KiCad 9) |
|---|---|
| ![Kinematic stage and 52 mm adapter](hardware/cad/drawings/kinematic_and_shroud_adapter_drawing.png) | ![PC817 optocoupler trigger PCB](electronics/kicad/openfilmtext_trigger/docs/pcb_top.png) |

![Light-shroud assembly: display-side collar, telescoping display and lens halves, and lens-side adapters](hardware/cad/drawings/light_shroud_assembly_drawing.png)

---

## Software quickstart

Install the Python tools (use `software/requirements-rpi.txt` on a Raspberry Pi for GPIO/display support):

```bash
git clone https://github.com/vrumanko/OpenFilmText.git
cd OpenFilmText
python3 -m venv .venv
source .venv/bin/activate
pip install -r software/requirements.txt
```

```bash
# 0. A short sample document (any UTF-8 .txt/.md file or directory of them works)
printf 'OpenFilmText quickstart\n\nThe quick brown fox jumps over the lazy dog. 0123456789\n' > my_document.txt

# 1. Build an archival roll: index cover frame + content frames (frame_NNNN.png + .txt) and a SHA-256 manifest
python3 software/archive_pipeline.py my_document.txt --out-dir output/archive --font-size 12
#    -> output/archive/roll_01/manifest.json

#    Or render frames directly (add --color green for green-channel B&W tests)
python3 software/renderer/render_frame.py my_document.txt \
    --output output/frames --font-size 12 --checksum

# 2. Focus/resolution calibration chart and an exposure-bracketing test roll
python3 software/calibration/generate_test_chart.py --output output/calibration_chart.png
python3 software/calibration/exposure_bracket.py --output output/bracket_roll

# 3. Run the exposure sequencer on the roll (dry-run backend; checkpoint in --state-file, continue with --resume)
python3 software/sequencer/sequencer.py \
    --manifest output/archive/roll_01/manifest.json --state-file output/archive/roll_01/state.json --dry-run

# 4. Verify one frame against the manifest (auto-inverts scanned negatives). OCR needs Tesseract; here the
#    rendered PNG and its text file stand in for a scan and its OCR result
python3 software/verify_scan.py output/archive/roll_01/frame_0002.png \
    --manifest output/archive/roll_01/manifest.json --frame 2 --ocr-text output/archive/roll_01/frame_0002.txt
```

A dry run's checkpoint never counts as film progress: the real run (`--backend rpi`) ignores and replaces it, also with `--resume`. A roll filled to `--max-frames` (36 by default) has no spare release; after an interrupted exposure, `--resume` shoots the frames that still fit and names the ones left unshot (exit code 3). The next `archive_pipeline.py --resume` skips that full roll with a warning and continues with roll 2, 3, ...; the frames not on film are every manifest frame missing from `completed_frames` (also listed as `remaining_frames`; `unshot_frames` alone is incomplete). The pipeline prints the exact command to shoot them on a fresh roll, e.g. `sequencer.py --manifest output/archive/roll_01/manifest.json --start-frame <first missing frame> --state-file output/archive/leftover_roll_01_state.json --new-state` (or `--frames 3,5` when they are not one run to the end; details: [Leftover frames on a full roll](software/README.md#leftover-frames-on-a-full-roll)). Render with `--frames-per-roll 35`: the pipeline passes the film capacity (`--film-capacity`, default 36), not the frames per roll, to the sequencer as `--max-frames`, so this keeps one spare release per roll.

Text is drawn without ligatures (JetBrains Mono `!=` stays `!=` on film) and wrapped by measured width, so wide characters never run off the frame. `--overwrite` refuses to delete roll folders that hold your own files (scans, notes) or record real shooting progress.

All CLI scripts support `--help`. See [software/README.md](software/README.md) for Raspberry Pi HDMI/GPIO flags, font selection ([software/fonts/README.md](software/fonts/README.md)), and test suite instructions (`pytest software/tests`).

---

## Repository map

| Path | Contents |
|---|---|
| [`hardware/BOM.csv`](hardware/BOM.csv) | Complete bill of materials with rough unit cost estimates |
| [`hardware/assembly_guide.md`](hardware/assembly_guide.md) | 2020 bench build, optical-axis centring, and mirror-trick coplanar alignment |
| [`hardware/cad/`](hardware/cad/README.md) | Parametric OpenSCAD sources (`params.scad`), 11 ready-to-slice `.stl` meshes exported at `Z = 0`, and dimensioned drawings |
| [`electronics/shutter_trigger.md`](electronics/shutter_trigger.md) | Optocoupler & reed-relay trigger circuits and Raspberry Pi 40-pin wiring |
| [`electronics/motor_advance.md`](electronics/motor_advance.md) | Motor-drive timing and end-of-roll protection |
| [`electronics/camera_pinouts.md`](electronics/camera_pinouts.md) | Remote-release connector pinouts and multimeter verification procedure |
| [`electronics/kicad/openfilmtext_trigger/`](electronics/kicad/openfilmtext_trigger/README.md) | KiCad 9 schematic, 2-layer THT PCB, BOM, and manufacturing Gerbers |
| [`software/`](software/README.md) | Renderer, 36-frame archival pipeline, calibration/bracketing tools, RPi HDMI/GPIO sequencer, and scan verifier |
| [`docs/optical_setup.md`](docs/optical_setup.md) | Thin-lens geometry, magnification, working distances, and diffraction limits |
| [`docs/density_testing.md`](docs/density_testing.md) | Character density calculations and legibility evaluation protocol |
| [`docs/camera_compatibility.md`](docs/camera_compatibility.md) | Supported 35 mm SLR bodies, motor drives, and macro lenses |
| [`docs/film_processing.md`](docs/film_processing.md) | Datasheet-verified developing, fixing, archival washing, and ISO storage guide |

---

## Safety, licensing & contributing

> **Electrical safety:** Never connect controller GPIO directly to a camera's remote terminal. Always measure open-circuit voltage and polarity with a multimeter first and wire through galvanic isolation — see [electronics/camera_pinouts.md](electronics/camera_pinouts.md).

**Dual license:**
- **Software** (`software/`): [MIT License](LICENSE-SOFTWARE), Copyright (c) 2026 Vladimir Rumanko / BLUEGEM.
- **Hardware & documentation** (`hardware/`, `electronics/`, `docs/`, and this README): [CERN-OHL-S-2.0](LICENSE-HARDWARE) ([official text](https://ohwr.org/cern_ohl_s_v2.txt)), Copyright (c) 2026 Vladimir Rumanko / BLUEGEM. Code snippets in documentation may be reused under MIT.

**Contributing:** Optical test reports, camera compatibility notes, CAD refinements, and software improvements are welcome. Open an issue before large changes, keep documentation in English with explicit units (`mm`, `ms`) and measured-vs-estimated labels, record film stock / developer / lens / aperture for test results, and run `pytest software/tests` before opening a PR.
