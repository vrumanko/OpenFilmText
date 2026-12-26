# OpenFilmText software

Python 3 tools for preparing and sequencing film exposures. All tools run offline and need only [Pillow](https://python-pillow.org/) (renderer and calibration chart); the sequencer uses only the Python standard library.

SPDX-License-Identifier: MIT (see [../LICENSE-SOFTWARE](../LICENSE-SOFTWARE)).

## Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r software/requirements.txt
```

Python 3.9 or newer is recommended.

## Layout

| Path | Purpose |
|---|---|
| `renderer/render_frame.py` | Paginates a UTF-8 text file into film-frame PNGs for the display |
| `sequencer/sequencer.py` | Exposure state machine with dry-run backend and JSON run log |
| `calibration/generate_test_chart.py` | Focus / resolution calibration chart |
| `requirements.txt` | Python dependencies |

## Display presets

| Preset | Output | Use |
|---|---|---|
| `waveshare-5.5` (**default**) | 1920 × 1080 RGB PNG; text in a centred **1620 × 1080** (3:2) active region; 150 px black pillarboxes left and right | Waveshare 5.5" HDMI AMOLED (SKU 16103), shown 1:1 fullscreen over HDMI without stretching |
| `spi-2x3` | 512 × 768 PNG, 2 × 3 tiles of 256 × 256 px | Fallback tiled monochrome SPI PMOLED grid (e.g. SSD1322 / SH1122) |
| `custom` | `cols * tile-w` by `rows * tile-h` | Any tiled grid via `--cols/--rows/--tile-w/--tile-h` (giving any of these selects `custom` automatically) |

## Renderer

```bash
# Waveshare 5.5" HDMI AMOLED (default preset), white text on black
python3 software/renderer/render_frame.py text.txt --output output/frames --font-size 12 --checksum

# Pure green (0,255,0) text for green-channel exposure tests on panchromatic B&W film
python3 software/renderer/render_frame.py text.txt --output output/frames_green --color green --checksum

# Draw a thin border around the 3:2 active region (alignment aid)
python3 software/renderer/render_frame.py text.txt --output output/frames_border --active-border --max-frames 1

# Fallback: tiled 2x3 SPI PMOLED grid, with per-tile PNGs
python3 software/renderer/render_frame.py text.txt --preset spi-2x3 \
    --output output/frames_spi --font-size 12 --margin 6 --checksum --tiles

# Custom tiled grid
python3 software/renderer/render_frame.py text.txt --cols 2 --rows 2 --tile-w 256 --tile-h 256 --output output/frames_custom
```

Features:

- Default output is a 1920 × 1080 RGB image for the Waveshare HDMI AMOLED. The 3:2 active region is 1620 × 1080 px, centred, with black pillarboxes of 150 px on each side.
- `--color white` (default) draws pure white `(255,255,255)`; `--color green` draws pure green `(0,255,0)`, both on true black `(0,0,0)`.
- Default margin is 24 px for `waveshare-5.5` and 6 px for tiled presets; override with `--margin`.
- For tiled presets, text is laid out **per tile** with an inner margin, so characters never cross the physical gaps between OLED modules. Tiles are filled left to right, top to bottom.
- Header band on the top row: `FRAME 0001/0012` plus optional `--title`.
- Footer band on the bottom row: character count, and with `--checksum` a short SHA-256 of the frame content and of the whole document.
- Corner alignment fiducials (disable with `--no-fiducials`).
- Optional per-tile PNGs (`--tiles`) written to `<output>/tiles/`, one image per OLED module, named `frame_NNNN_tile_rRcC.png`. For `waveshare-5.5` this writes the 1620 × 1080 active region without pillarboxes.
- Wrapping: `--wrap word` (default), `--wrap char`, or `--wrap none`.
- Font: `--font path.ttf`; if missing, falls back to DejaVu Sans Mono / Liberation Mono / Menlo / Consolas, then to Pillow's built-in font.
- `--invert` renders black text on a white (or green) background inside the active area; pillarboxes stay black.

Output files: `frame_0001.png`, `frame_0002.png`, ...

The renderer prints the preset, colour, font used, tile capacities and the number of frames written.

### Showing frames on the Waveshare 5.5" HDMI AMOLED (Raspberry Pi)

- The panel's EDID reports **portrait 1080 × 1920** by default. Configure Raspberry Pi OS to output **landscape 1920 × 1080** (rotate the output by 90°/270° in the screen configuration, or with the rotation option appropriate for your OS release) and check the result.
- Display the PNG **fullscreen at 1:1** with scaling disabled, so one image pixel equals one panel pixel. Any scaling or "fit to screen" option will blur the text.
- Disable screen blanking / power saving during a run.
- HDMI is driver-free on the Raspberry Pi; power the panel with 5 V via Micro-USB.

## Sequencer

```bash
# Dark-shroud mode (default): Bulb, display-timed exposure for Canon New F-1 + AE Motor Drive FN
python3 software/sequencer/sequencer.py --frames-dir output/frames --dry-run \
    --mode dark-shroud --mirror-settle-ms 750 --exposure-ms 1000 --post-blank-ms 100 \
    --advance-dwell-ms 1000 --max-frames 36 --log output/run.json

# Shutter-timed mode: the camera's own shutter speed controls the exposure
python3 software/sequencer/sequencer.py --frames-dir output/frames --dry-run \
    --mode shutter-timed --settle-ms 300 --shutter-pulse-ms 100 --exposure-ms 1000 \
    --advance-dwell-ms 1000 --max-frames 36 --log output/run_shutter.json
```

### `--mode dark-shroud` (default)

The Canon New F-1 has no mirror lock-up. In a light-tight matte-black shroud, pure black `(0,0,0)` on the AMOLED emits no light, so the mirror and shutter can move without exposing the film. The camera is set to **B (Bulb)** and the release contact is held closed for the whole Bulb period.

```
IDLE -> LOAD_FRAME -> DISPLAY_BLACK -> SHUTTER_OPEN -> MIRROR_SETTLE -> DISPLAY_FRAME
     -> DISPLAY_BLACK -> SHUTTER_CLOSE -> ADVANCE -> (next frame or COMPLETE)
```

1. `DISPLAY_BLACK`: show pure black on the AMOLED.
2. `SHUTTER_OPEN`: assert the release; the mirror flips up and the shutter opens in darkness.
3. `MIRROR_SETTLE`: wait `--mirror-settle-ms` (default 750) for mirror-slap vibration to decay.
4. `DISPLAY_FRAME`: show the rendered frame for `--exposure-ms` (default 1000), the software-timed exposure.
5. `DISPLAY_BLACK`: return to pure black and wait `--post-blank-ms` (default 100).
6. `SHUTTER_CLOSE`: release the contact; the shutter closes in darkness and the AE Motor Drive FN advances the film.
7. `ADVANCE`: wait `--advance-dwell-ms` (default 1000).

### `--mode shutter-timed`

The frame is displayed first and the camera's shutter speed controls the exposure.

```
IDLE -> LOAD_FRAME -> DISPLAY -> SETTLE -> EXPOSE -> ADVANCE -> (next frame or COMPLETE)
```

### Common options

- Default backend is `dry-run` (`DryRunBackend`), which performs no hardware access. `--backend gpio` and `--backend serial` select documented stubs (`GpioBackend`, `SerialBackend`) that currently exit with an error explaining the planned implementation.
- Backend interface: `display(index, image)`, `display_black()`, `shutter(pulse_ms, hold)`, `shutter_open()`, `shutter_close()`, `advance()`. `DryRunBackend` logs every phase.
- Without `--frames-dir`, use `--count N` to simulate N frames.
- End-of-roll protection: if frames + `--leader-frames` exceed `--max-frames` (default 36), the sequencer refuses to start (exit code 3).
- `--bulb` (shutter-timed only) holds the shutter contact closed for `--exposure-ms` instead of pulsing it. Combining it with dark-shroud is rejected (exit code 2).
- `--advance-last` advances after the final frame as well.
- By default dry runs do not sleep; set `--time-scale 1.0` for real-time waits.
- `--log` writes a JSON run log with timestamps (UTC), mode, states, settings and counters. If a run is aborted while the shutter is held open, the sequencer blanks the display and closes the shutter.

Exit codes: 0 success, 1 runtime error, 2 invalid arguments/input, 3 roll capacity exceeded, 4 backend not implemented.

## Calibration chart

```bash
# Default: Waveshare 5.5" HDMI AMOLED, 1920x1080 with centred 1620x1080 3:2 active area
python3 software/calibration/generate_test_chart.py --output output/calibration_chart.png
python3 software/calibration/generate_test_chart.py --output output/calibration_chart_green.png --color green

# Fallback tiled SPI grid (512x768), or any custom size
python3 software/calibration/generate_test_chart.py --preset spi-2x3 --output output/calibration_chart_spi.png
python3 software/calibration/generate_test_chart.py --width 512 --height 768 --output output/calibration_chart_custom.png
```

By default the chart is drawn inside the centred 1620 × 1080 (3:2) active area of a 1920 × 1080 canvas, with a border around the 3:2 area and black pillarboxes on the left and right. `--color green` draws the chart in pure green `(0,255,0)`. Giving `--width`/`--height` selects a custom size.

The chart contains an alignment border, corner and centre crosshairs, vertical and horizontal line-pair bar groups (bar widths configurable with `--pitches`), a micro-text size ladder (`--text-sizes`) with easily confused characters, and a radial star for astigmatism checks. For custom sizes, match `--width` and `--height` to the pixel size of your display composite.

## Generated files

Write outputs to `output/` (ignored by git).
