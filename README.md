# OpenFilmText

[![CI](https://github.com/vrumanko/OpenFilmText/actions/workflows/ci.yml/badge.svg)](https://github.com/vrumanko/OpenFilmText/actions/workflows/ci.yml)

**Open-source analog 35 mm film text archival system using macro optics, a high-PPI AMOLED display, and a motorized, electrically triggered 35 mm camera.**

![OpenFilmText optical bench concept illustration](docs/images/openfilmtext_concept.jpg)
*Concept illustration of the OpenFilmText optical bench: Canon New F-1 with AE Motor Drive FN and macro lens, isolated optocoupler shutter trigger, Raspberry Pi controller, and shrouded AMOLED display.*

OpenFilmText is an air-gapped, human-readable archival *writer*. It photographs high-contrast monospaced text, rendered on a high-resolution display, onto standard 35 mm black-and-white kinofilm. The primary display is the **Waveshare 5.5" HDMI AMOLED (SKU 16103)**: a single 1920 × 1080 panel whose centred 1620 × 1080 (3:2) area is imaged onto the film **without tile seams**. Each 24 × 36 mm frame is meant to hold several thousand characters, with a long-term target of **more than 10,000 loupe-readable characters per frame**.

Unlike magnetic, optical or flash media, a developed silver-gelatin negative can be read with nothing more than light and magnification. OpenFilmText explores a low-cost, fully documented, open-hardware way to *write* such archives.

### Expected archival lifespan and standards

Processed black-and-white silver-gelatin film is rated by **Life Expectancy (LE)** under **ISO 18901:2010** (minimum years of retrievable information when properly fixed, washed to low residual thiosulfate, and stored at 21 °C / 50 % RH):

- **Up to 500 years (`LE-500`) — polyester (PET) base** (e.g. **Adox CMS 20 II**, 100 µm PET base): maximum ISO 18901 rating applies only to polyester-base film, stored at ≤ 21 °C and ≤ 50 % RH.
- **Up to 100 years (`LE-100`) — cellulose-ester (acetate) base** (e.g. **Ilford Pan F Plus 50**, **Ilford Delta 100**): maximum ISO 18901 rating for cellulose-ester film; cooler/cold storage (≤ 2–7 °C at 30–50 % RH) is recommended for extended life to slow vinegar syndrome.

Applicable archival standards:

- **ISO 18901:2010** — *Imaging materials — Processed silver-gelatin-type black-and-white films — Specifications for stability* (LE-10 / LE-100 / LE-500 ratings, residual thiosulfate limits).
- **ISO 18911:2010** — *Imaging materials — Processed safety photographic films — Storage practices* (temperature, relative humidity, handling, and inspection).
- **ISO 18902** — *Imaging materials — Processed imaging materials — Albums, framing and storage materials* (photo-safe enclosure requirements: polyester, polypropylene, or polyethylene; no PVC or glassine).
- **ISO 18916:2025** — *Imaging materials — Processed imaging materials — Photographic activity test (PAT) for enclosure materials*.

Processing recipes, archival washing sequences, and storage details are documented in [docs/film_processing.md](docs/film_processing.md).

> **Project status: early design / pre-prototype.** No density target has been validated on film yet. All density figures in this repository are calculated estimates and test targets, not measured results. See [docs/prototype_roadmap.md](docs/prototype_roadmap.md).

## Goals

- Build a rigid, repeatable optical bench that images a flat, high-resolution display onto a 24 × 36 mm film frame.
- Reach several thousand, and ultimately >10,000, characters per frame that remain readable with a loupe (e.g. 8–10×).
- Keep the system air-gapped: text is rendered locally and shown on a directly connected HDMI display; no network is required at any stage.
- Keep the archive human-readable and self-describing: every frame carries a frame number, and optionally a short checksum of its content.
- Publish everything openly: software under MIT, hardware and electronics documentation under CERN-OHL-S v2.

## Architecture

```mermaid
flowchart LR
    subgraph Controller["Controller (Raspberry Pi / ESP32)"]
        R["Renderer<br/>text → frame PNGs"]
        S["Sequencer<br/>exposure state machine"]
        R --> S
    end

    subgraph Bench["Optical bench (2020 aluminium extrusion)"]
        G["Waveshare 5.5 inch HDMI AMOLED<br/>1920×1080, centred 1620×1080 3:2 area<br/>(fallback: tiled SPI PMOLED grid)"]
        L["Canon New FD 100mm f/4 Macro"]
        C["Canon New F-1<br/>+ AE Motor Drive FN"]
        G -- "light" --> L -- "reduced image" --> C
    end

    subgraph Trigger["Isolated camera interface"]
        O["Optocoupler trigger<br/>(shutter release)"]
        M["Motor advance<br/>(via motor drive)"]
    end

    S -- "frame image (HDMI, 1920×1080)" --> G
    S -- "GPIO" --> O
    S -- "GPIO / sense" --> M
    O -- "isolated contact closure" --> C
    M -- "film advance" --> C
```

ASCII view of the optical path:

```
   AMOLED DISPLAY (object plane)     LENS                 CAMERA (film plane)
  ┌──┬─────────────────────┬──┐                       ┌──────────────────────┐
  │  │                     │  │                       │   35 mm SLR body     │
  │  │   1620×1080 px      │  │   )))   ┌───────┐ (((  │   ┌──────────────┐   │
  │  │   3:2 active area   │  │ ──────► │ macro │ ───► │   │ 24×36 mm     │   │
  │  │   ~103.0×68.7 mm    │  │         │FD 100│      │   │ film frame   │   │
  │  │                     │  │         │  mm  │      │   └──────────────┘   │
  └──┴─────────────────────┴──┘         └───────┘      │  + motor drive     │
   ▐ = black pillarbox (150 px each side)              └──────────────────────┘
   Waveshare 5.5" HDMI AMOLED, 1920×1080, parallel to film plane
  ═══════════════════ 2020 extrusion optical rail ═══════════════════════════
         ▲ controller: Raspberry Pi (HDMI out)
         ▲ optocoupler shutter trigger + motor-advance sequencing
```

## Design drawings and PCB preview

| Optical bench (700 mm 2020 rail) | Waveshare 5.5" AMOLED carrier plate |
|---|---|
| ![Optical bench layout](hardware/cad/drawings/optical_bench_layout.png) | ![Waveshare 16103 carrier drawing](hardware/cad/drawings/waveshare_16103_carrier_drawing.png) |

| 3-point kinematic tip/tilt stage & 52 mm adapter | Isolated PC817 shutter trigger PCB (KiCad) |
|---|---|
| ![Kinematic stage and 52 mm adapter](hardware/cad/drawings/kinematic_and_shroud_adapter_drawing.png) | ![PC817 optocoupler trigger PCB](electronics/kicad/openfilmtext_trigger/docs/pcb_top.png) |

## Recommended hardware

| Subsystem | Recommendation | Notes |
|---|---|---|
| Camera | **Canon New F-1 + AE Motor Drive FN** (locked choice) | Robust professional body, motorized advance, remote release through the drive's **2.5 mm sub-miniature remote socket** (not Canon T3). **No mirror lock-up**; mirror slap is avoided with the dark-shroud Bulb/display-timed exposure mode. Alternatives: Nikon F3 + MD-4, Nikon FM2/FE2 + MD-12, Olympus OM-2/OM-4 + Motor Drive 2. See [docs/camera_compatibility.md](docs/camera_compatibility.md). |
| Lens | **Canon New FD 100mm f/4 Macro** (locked choice) | 5 elements in 3 groups, native 1:2 without extension tubes, 0.45 m minimum focus, 52 mm filter thread, flat-field sharpness at f/5.6–f/8, comfortable working distance at ~1:2.86 (m ≈ 0.35×). Alternative: Canon New FD 50mm f/3.5 Macro. |
| Display (primary) | **Waveshare 5.5" HDMI AMOLED (SKU 16103)** | 1920 × 1080 RGB AMOLED, ~400 PPI (~0.0635 mm pixel pitch), active area 121.8 × 68.7 mm (16:9). Centred 3:2 crop **1620 × 1080 px** (~103.0 × 68.7 mm). HDMI, driver-free on Raspberry Pi; 5 V via Micro-USB. Self-emissive, true black, no tile seams. **Mounting screws must not exceed M2.5 × 4 mm.** Glossy glass cover needs a matte-black shroud. |
| Display (fallback) | Tiled monochrome SPI PMOLED grid (e.g. SSD1322 / SH1122, 2×3) | Low-density or ESP32-only alternative; supported by the software preset `spi-2x3`. Modules must be mounted coplanar with minimal gaps. |
| Controller | **Raspberry Pi** (rendering, HDMI output + sequencing); **ESP32** optional | The Pi renders frames and drives the AMOLED over HDMI; an ESP32 may act as an optional shutter-trigger co-controller or drive the SPI fallback. |
| Bench | **2020 aluminium extrusion optical bench** | Two parallel 2020 rails with cross members, sliding camera sled and adjustable OLED carrier. |
| Interface | **Optocoupler (PC817 / LTV-817) or reed relay** shutter trigger to a **2.5 mm remote plug** | Galvanic isolation between controller and vintage camera electronics. Measure open-circuit voltage and polarity with a multimeter before wiring. See [electronics/shutter_trigger.md](electronics/shutter_trigger.md). |

A sample parts list with rough cost estimates is in [hardware/BOM.csv](hardware/BOM.csv).

## Optical and density summary

- **Frame size:** 24 × 36 mm (864 mm²).
- **Reproduction ratio (primary display):** the centred 3:2 crop of the Waveshare AMOLED is ~103.0 × 68.7 mm, so the magnification is *m* = 36.0 / 103.0 ≈ **0.35×**, i.e. a reduction of about **1:2.86**. One display pixel (~0.0635 mm) is imaged to about 22 µm on film.
- **No tile seams:** a single panel means no gaps or coplanarity problems between modules.
- **Character size on film:** for 10,000 characters on 864 mm² each character cell has about 0.086 mm², i.e. roughly 0.25 × 0.35 mm for a typical monospace cell aspect ratio.
- **Resolution needed:** a character needs roughly 7–10 resolved line pairs across its height to be reliably legible. At ~0.35 mm cell height that is on the order of 20–30 lp/mm on film, well within the capability of fine-grain films and a good macro lens, but focus, alignment, vibration and film flatness become critical.
- **Film:** high-resolution B&W stocks such as Adox CMS 20 II (datasheet: 800 lp/mm at 1000:1 contrast), Ilford Pan F Plus 50 and Ilford Delta 100.
- **Aperture:** typically f/5.6–f/8, balancing diffraction against residual aberrations and field curvature.
- **Alignment:** film plane and display plane must be parallel; otherwise one side of the frame goes out of focus.
- **Vibration:** the Canon New F-1 has no mirror lock-up. In the default **dark-shroud** mode the shutter is opened in B (Bulb) while the AMOLED is pure black, mirror vibration is allowed to decay, and the exposure is timed by how long the frame is displayed.
- **Glossy cover glass:** the AMOLED has a glossy toughened-glass cover. Use a matte-black shroud/baffle and eliminate off-axis stray light so that reflections of the lens, camera or surroundings do not reduce contrast.
- **Text colour:** render pure white `(255,255,255)` or pure green `(0,255,0)` on true black. Pure green is worth testing on panchromatic B&W film because a single colour reduces the effect of lens chromatic aberration.
- **Theoretical capacity** of the 1620 × 1080 crop, before margins, header and footer: ~18,200 characters at 8 × 12 px cells, ~36,400 at 6 × 8 px, ~12,500 at 10 × 14 px. Whether these are loupe-readable on film must be tested.

Details: [docs/optical_setup.md](docs/optical_setup.md) and [docs/density_testing.md](docs/density_testing.md).

## End-to-end archival workflow

1. **Prepare text.** Normalize the source to UTF-8 plain text. Optionally compress or split large documents into volumes; keep an index.
2. **Render frames.** `render_frame.py` paginates the text into one image per film frame, laid out for the display (by default a 1920 × 1080 HDMI frame with the centred 1620 × 1080 active area), with a frame-number header, optional short SHA-256 checksum footer and corner alignment fiducials.
3. **Calibrate.** Photograph the calibration chart (`generate_test_chart.py`) and test frames; check focus across the whole frame, exposure and legibility with a loupe or scanner.
4. **Load film.** Load a fresh roll in darkness as usual; note film stock, developer and date in the archive log.
5. **Expose.** In the default dark-shroud mode the sequencer blanks the AMOLED, opens the shutter in B (Bulb) through the optocoupler, waits for mirror vibration to settle, shows the frame for the chosen exposure time, blanks the display again, closes the shutter, and the AE Motor Drive FN advances the film. `--mode shutter-timed` keeps the older sequence where the camera's shutter speed controls the exposure.
6. **Process.** Develop, fix, wash and dry the film according to the stock's datasheet; see [docs/film_processing.md](docs/film_processing.md) (CMS 20 II requires its dedicated Adotech IV developer for its characteristic results).
7. **Verify.** Inspect frames with a loupe or high-resolution scan; check frame numbers and checksums; record results.
8. **Store.** Cut, sleeve and store negatives in archival conditions (cool, dry, dark), with a written index; see [docs/film_processing.md](docs/film_processing.md#5-drying-cutting-inspection-and-archival-storage).

## Quickstart (Python tools)

```bash
git clone https://github.com/vrumanko/OpenFilmText.git
cd OpenFilmText
python3 -m venv .venv
source .venv/bin/activate
pip install -r software/requirements.txt

# 1. Render a text file into 1920x1080 film-frame PNGs for the Waveshare 5.5" HDMI AMOLED
#    (default preset: centred 1620x1080 3:2 active area, black pillarboxes left/right)
python3 software/renderer/render_frame.py my_text.txt \
    --output output/frames --font-size 12 --checksum

#    Same, but pure green text for green-channel exposure tests on B&W film
python3 software/renderer/render_frame.py my_text.txt \
    --output output/frames_green --color green --checksum

#    Fallback: tiled 2x3 SPI PMOLED grid
python3 software/renderer/render_frame.py my_text.txt \
    --preset spi-2x3 --output output/frames_spi --font-size 12 --margin 6 --checksum --tiles

# 2. Generate a focus / resolution calibration chart (default: 1920x1080, 3:2 active area)
python3 software/calibration/generate_test_chart.py --output output/calibration_chart.png
python3 software/calibration/generate_test_chart.py --output output/calibration_chart_green.png --color green

# 3. Run the exposure sequencer without hardware (dry run, default)
#    Default mode is dark-shroud (Bulb, display-timed exposure)
python3 software/sequencer/sequencer.py --frames-dir output/frames --dry-run \
    --mode dark-shroud --mirror-settle-ms 750 --exposure-ms 1000 --post-blank-ms 100 \
    --advance-dwell-ms 1000 --max-frames 36 --log output/run.json

#    Alternative: camera shutter speed controls the exposure
python3 software/sequencer/sequencer.py --frames-dir output/frames --dry-run --mode shutter-timed
```

All tools support `--help`.

## Repository layout

```
OpenFilmText/
├── README.md
├── LICENSE-SOFTWARE          MIT License (software)
├── LICENSE-HARDWARE          CERN-OHL-S v2 (hardware & hardware documentation)
├── hardware/
│   ├── BOM.csv               Sample bill of materials (rough cost estimates)
│   ├── assembly_guide.md     Mechanical assembly and alignment
│   └── cad/README.md         Planned FreeCAD/STEP assemblies and conventions
├── electronics/
│   ├── shutter_trigger.md    Galvanically isolated shutter trigger
│   ├── motor_advance.md      Motor drive sequencing and end-of-roll protection
│   └── camera_pinouts.md     Remote-release connector conventions (verify before wiring!)
├── software/
│   ├── README.md
│   ├── requirements.txt
│   ├── renderer/render_frame.py
│   ├── sequencer/sequencer.py
│   └── calibration/generate_test_chart.py
└── docs/
    ├── optical_setup.md
    ├── density_testing.md
    ├── camera_compatibility.md
    ├── film_processing.md
    └── prototype_roadmap.md
```

## Licensing

This project is dual-licensed:

- **Software** (everything under `software/`): [MIT License](LICENSE-SOFTWARE), Copyright (c) 2026 Vladimir Rumanko.
- **Hardware** (designs and documentation under `hardware/` and `electronics/`): [CERN Open Hardware Licence Version 2 – Strongly Reciprocal (CERN-OHL-S-2.0)](LICENSE-HARDWARE), Copyright (c) 2026 Vladimir Rumanko. Official text: <https://ohwr.org/cern_ohl_s_v2.txt>.

Documentation outside those directories (e.g. `docs/` and this README) is available under CERN-OHL-S-2.0; code snippets in documentation may be reused under MIT.

## Contributing

Contributions are welcome: optical test results, camera compatibility reports, CAD models, electronics schematics and software improvements.

1. Open an issue describing the change before large work.
2. Fork the repository and create a feature branch.
3. Keep documentation in English; include units (mm, ms) and state whether values are measured or estimated.
4. For test results, record film stock, developer, lens, aperture, magnification, display type and evaluation method (loupe magnification or scanner resolution).
5. Run the Python tools before submitting (`--help` and a dry run of the sequencer).
6. By contributing, you agree that software contributions are licensed under MIT and hardware/documentation contributions under CERN-OHL-S-2.0.

**Safety note:** never connect controller GPIO directly to a camera's remote terminal. Always verify open-circuit voltage and polarity with a multimeter first; see [electronics/camera_pinouts.md](electronics/camera_pinouts.md).

## Next prototype steps

1. Build the 2020 extrusion bench and camera sled; verify squareness and rigidity.
2. Mount the Waveshare 5.5" HDMI AMOLED (M2.5 screws, **max 4 mm long**) and the Canon New FD 100mm f/4 Macro; display the calibration chart fullscreen and find best focus and aperture.
3. Test coplanar alignment with the mirror method; measure corner-to-corner sharpness.
4. Build and test the optocoupler trigger on the bench with a multimeter before connecting the camera.
5. Align the panel parallel to the film plane, fit the matte-black shroud, render test frames (white and green); expose a first test roll.
6. Develop, inspect with a loupe/scanner, and record legible character density per frame.
7. Add automated sequencing with motor advance and publish CAD files.

See [docs/prototype_roadmap.md](docs/prototype_roadmap.md) for the phased plan.
