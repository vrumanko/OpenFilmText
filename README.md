# OpenFilmText

**Open-source analog 35 mm film text archival system using macro optics, an OLED grid, and a motorized, electrically triggered 35 mm camera.**

OpenFilmText is an air-gapped, human-readable archival *writer*. It photographs high-contrast monospaced text, rendered on a flat grid of OLED modules, onto standard 35 mm black-and-white kinofilm. Each 24 × 36 mm frame is meant to hold several thousand characters, with a long-term target of **more than 10,000 loupe-readable characters per frame**.

Unlike magnetic, optical or flash media, a developed silver-gelatin negative can be read with nothing more than light and magnification, and properly processed and stored B&W film is commonly rated for centuries. OpenFilmText explores a low-cost, fully documented, open-hardware way to *write* such archives.

> **Project status: early design / pre-prototype.** No density target has been validated on film yet. All density figures in this repository are calculated estimates and test targets, not measured results. See [docs/prototype_roadmap.md](docs/prototype_roadmap.md).

## Goals

- Build a rigid, repeatable optical bench that images a flat OLED text grid onto a 24 × 36 mm film frame.
- Reach several thousand, and ultimately >10,000, characters per frame that remain readable with a loupe (e.g. 8–10×).
- Keep the system air-gapped: text is rendered locally and displayed on directly driven OLED modules; no network is required at any stage.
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
        G["OLED grid<br/>2×2 or 2×3 high-PPI modules"]
        L["Macro / process lens<br/>90–150 mm"]
        C["Motorized 35 mm camera<br/>e.g. Canon New F-1 + Motor Drive FN"]
        G -- "light" --> L -- "reduced image" --> C
    end

    subgraph Trigger["Isolated camera interface"]
        O["Optocoupler trigger<br/>(shutter release)"]
        M["Motor advance<br/>(via motor drive)"]
    end

    S -- "frame image (SPI / HDMI / per-tile bus)" --> G
    S -- "GPIO" --> O
    S -- "GPIO / sense" --> M
    O -- "isolated contact closure" --> C
    M -- "film advance" --> C
```

ASCII view of the optical path:

```
   OLED GRID (object plane)          LENS                 CAMERA (film plane)
  ┌───────┬───────┬───────┐                           ┌──────────────────────┐
  │ OLED  │ OLED  │ OLED  │                           │   35 mm SLR body     │
  ├───────┼───────┼───────┤   )))   ┌───────┐   (((    │   ┌──────────────┐   │
  │ OLED  │ OLED  │ OLED  │ ──────► │ macro │ ───────► │   │ 24×36 mm     │   │
  └───────┴───────┴───────┘         │90-150│          │   │ film frame   │   │
   flat, coplanar with film plane   │  mm  │          │   └──────────────┘   │
                                    └───────┘          │  + motor drive     │
  ═══════════════════ 2020 extrusion optical rail ═══════════════════════════
         ▲ controller: Raspberry Pi / ESP32
         ▲ optocoupler shutter trigger + motor-advance sequencing
```

## Recommended hardware

| Subsystem | Recommendation | Notes |
|---|---|---|
| Camera | **Canon New F-1 + Motor Drive FN** (or similar 35 mm SLR with electronic release) | Robust mechanical body, motorized advance, remote release through the motor drive. Alternatives: Nikon F3 + MD-4, Nikon FM2/FE2 + MD-12, Olympus OM-2/OM-4 + Motor Drive 2. See [docs/camera_compatibility.md](docs/camera_compatibility.md). |
| Lens | **90–150 mm macro or process/enlarger lens** | Flat-field designs intended for close reproduction give better corner sharpness than general-purpose lenses. Use a bellows or extension if the lens is not a true macro. |
| Display | **2×2 or 2×3 high-PPI monochrome OLED grid** | Self-emissive, very high contrast, no backlight bleed. Modules must be mounted coplanar with minimal gaps. |
| Controller | **Raspberry Pi** (rendering + sequencing) or **ESP32** (sequencing / display driving) | The Pi can render and sequence; an ESP32 can act as a real-time trigger/display controller. |
| Bench | **2020 aluminium extrusion optical bench** | Two parallel 2020 rails with cross members, sliding camera sled and adjustable OLED carrier. |
| Interface | **Optocoupler (PC817 / LTV-817) or reed relay** shutter trigger | Galvanic isolation between controller and vintage camera electronics. See [electronics/shutter_trigger.md](electronics/shutter_trigger.md). |

A sample parts list with rough cost estimates is in [hardware/BOM.csv](hardware/BOM.csv).

## Optical and density summary

- **Frame size:** 24 × 36 mm (864 mm²).
- **Reproduction ratio:** the OLED grid is larger than the frame, so the lens works in reduction. For a grid active area of width *W* (mm), the magnification is *m* = 36 / *W* (long side). Example: a ~144 mm wide grid gives *m* ≈ 0.25 (1:4 reduction).
- **Character size on film:** for 10,000 characters on 864 mm² each character cell has about 0.086 mm², i.e. roughly 0.25 × 0.35 mm for a typical monospace cell aspect ratio.
- **Resolution needed:** a character needs roughly 7–10 resolved line pairs across its height to be reliably legible. At ~0.35 mm cell height that is on the order of 20–30 lp/mm on film, well within the capability of fine-grain films and a good macro lens, but focus, alignment, vibration and film flatness become critical.
- **Film:** high-resolution B&W stocks such as Adox CMS 20 II (datasheet: 800 lp/mm at 1000:1 contrast), Ilford Pan F Plus 50 and Ilford Delta 100.
- **Aperture:** typically f/5.6–f/8, balancing diffraction against residual aberrations and field curvature.
- **Alignment:** film plane and OLED plane must be parallel; otherwise one side of the frame goes out of focus.

Details: [docs/optical_setup.md](docs/optical_setup.md) and [docs/density_testing.md](docs/density_testing.md).

## End-to-end archival workflow

1. **Prepare text.** Normalize the source to UTF-8 plain text. Optionally compress or split large documents into volumes; keep an index.
2. **Render frames.** `render_frame.py` paginates the text into one image per film frame, laid out for the OLED grid, with a frame-number header, optional short SHA-256 checksum footer and corner alignment fiducials.
3. **Calibrate.** Photograph the calibration chart (`generate_test_chart.py`) and test frames; check focus across the whole frame, exposure and legibility with a loupe or scanner.
4. **Load film.** Load a fresh roll in darkness as usual; note film stock, developer and date in the archive log.
5. **Expose.** The sequencer displays each frame on the OLED grid, waits for the display and mechanics to settle, triggers the shutter through the optocoupler, waits for the exposure to finish, and advances the film with the motor drive.
6. **Process.** Develop the film according to the stock's instructions (CMS 20 II requires its dedicated developer for full resolution).
7. **Verify.** Inspect frames with a loupe or high-resolution scan; check frame numbers and checksums; record results.
8. **Store.** Cut, sleeve and store negatives in archival conditions (cool, dry, dark), with a written index.

## Quickstart (Python tools)

```bash
git clone https://github.com/vrumanko/OpenFilmText.git
cd OpenFilmText
python3 -m venv .venv
source .venv/bin/activate
pip install -r software/requirements.txt

# 1. Render a text file into film-frame PNGs for a 2x3 OLED grid
python3 software/renderer/render_frame.py my_text.txt \
    --output output/frames --cols 2 --rows 3 --tile-w 256 --tile-h 256 \
    --font-size 12 --margin 6 --checksum --tiles

# 2. Generate a focus / resolution calibration chart
python3 software/calibration/generate_test_chart.py \
    --output output/calibration_chart.png --width 512 --height 768

# 3. Run the exposure sequencer without hardware (dry run, default)
python3 software/sequencer/sequencer.py --frames-dir output/frames --dry-run \
    --settle-ms 300 --shutter-pulse-ms 100 --exposure-ms 1000 \
    --advance-dwell-ms 500 --max-frames 36 --log output/run.json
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
4. For test results, record film stock, developer, lens, aperture, magnification, OLED module type and evaluation method (loupe magnification or scanner resolution).
5. Run the Python tools before submitting (`--help` and a dry run of the sequencer).
6. By contributing, you agree that software contributions are licensed under MIT and hardware/documentation contributions under CERN-OHL-S-2.0.

**Safety note:** never connect controller GPIO directly to a camera's remote terminal. Always verify open-circuit voltage and polarity with a multimeter first; see [electronics/camera_pinouts.md](electronics/camera_pinouts.md).

## Next prototype steps

1. Build the 2020 extrusion bench and camera sled; verify squareness and rigidity.
2. Mount a single OLED module and a macro lens; photograph the calibration chart and find best focus and aperture.
3. Test coplanar alignment with the mirror method; measure corner-to-corner sharpness.
4. Build and test the optocoupler trigger on the bench with a multimeter before connecting the camera.
5. Tile a 2×2 or 2×3 OLED grid; render test frames; expose a first test roll.
6. Develop, inspect with a loupe/scanner, and record legible character density per frame.
7. Add automated sequencing with motor advance and publish CAD files.

See [docs/prototype_roadmap.md](docs/prototype_roadmap.md) for the phased plan.
