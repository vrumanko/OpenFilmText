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
| `renderer/render_frame.py` | Paginates a UTF-8 text file into film-frame PNGs for the OLED grid |
| `sequencer/sequencer.py` | Exposure state machine with dry-run backend and JSON run log |
| `calibration/generate_test_chart.py` | Focus / resolution calibration chart |
| `requirements.txt` | Python dependencies |

## Renderer

```bash
python3 software/renderer/render_frame.py text.txt \
    --output output/frames \
    --cols 2 --rows 3 --tile-w 256 --tile-h 256 \
    --font-size 12 --margin 6 \
    --checksum --tiles
```

Features:

- Composite image size is `cols * tile-w` by `rows * tile-h` pixels.
- Text is laid out **per tile** with an inner margin, so characters never cross the physical gaps between OLED modules. Tiles are filled left to right, top to bottom.
- Header band on the top row: `FRAME 0001/0012` plus optional `--title`.
- Footer band on the bottom row: character count, and with `--checksum` a short SHA-256 of the frame content and of the whole document.
- Corner alignment fiducials (disable with `--no-fiducials`).
- Optional per-tile PNGs (`--tiles`) written to `<output>/tiles/`, one image per OLED module, named `frame_NNNN_tile_rRcC.png`.
- Wrapping: `--wrap word` (default), `--wrap char`, or `--wrap none`.
- Font: `--font path.ttf`; if missing, falls back to DejaVu Sans Mono / Liberation Mono / Menlo / Consolas, then to Pillow's built-in font.
- White text on black by default; `--invert` for black on white.

Output files: `frame_0001.png`, `frame_0002.png`, ...

The renderer prints the font used, tile capacities and the number of frames written.

## Sequencer

```bash
python3 software/sequencer/sequencer.py --frames-dir output/frames --dry-run \
    --settle-ms 300 --shutter-pulse-ms 100 --exposure-ms 1000 \
    --advance-dwell-ms 500 --max-frames 36 --log output/run.json
```

State machine:

```
IDLE -> LOAD_FRAME -> DISPLAY -> SETTLE -> EXPOSE -> ADVANCE -> (next frame or COMPLETE)
```

- Default backend is `dry-run` (`DryRunBackend`), which performs no hardware access. `--backend gpio` and `--backend serial` select documented stubs (`GpioBackend`, `SerialBackend`) that currently exit with an error explaining the planned implementation.
- Without `--frames-dir`, use `--count N` to simulate N frames.
- End-of-roll protection: if frames + `--leader-frames` exceed `--max-frames` (default 36), the sequencer refuses to start (exit code 3).
- `--bulb` holds the shutter contact closed for `--exposure-ms` instead of pulsing it.
- `--advance-last` advances after the final frame as well.
- By default dry runs do not sleep; set `--time-scale 1.0` for real-time waits.
- `--log` writes a JSON run log with timestamps (UTC), states, settings and counters.

Exit codes: 0 success, 1 runtime error, 2 invalid arguments/input, 3 roll capacity exceeded, 4 backend not implemented.

## Calibration chart

```bash
python3 software/calibration/generate_test_chart.py \
    --output output/calibration_chart.png --width 512 --height 768
```

The chart contains an alignment border, corner and centre crosshairs, vertical and horizontal line-pair bar groups (bar widths configurable with `--pitches`), a micro-text size ladder (`--text-sizes`) with easily confused characters, and a radial star for astigmatism checks. Match `--width` and `--height` to the pixel size of your OLED grid composite.

## Generated files

Write outputs to `output/` (ignored by git).
