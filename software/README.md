# OpenFilmText software

Python 3 tools for preparing and sequencing film exposures. All tools run offline and need only [Pillow](https://python-pillow.org/) (renderer and calibration chart); the sequencer dry-run backend uses only the Python standard library. The Raspberry Pi backend additionally needs the packages in requirements-rpi.txt.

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
| `requirements-rpi.txt` | Raspberry Pi backend dependencies (gpiozero, lgpio) |
| `sequencer/rpi_display.py` | 1:1 HDMI output (fbdev or pygame) |
| `sequencer/rpi_gpio.py` | GPIO optocoupler shutter trigger |
| `sequencer/rpi_config_waveshare16103.txt` | Waveshare panel config for legacy and Bookworm |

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

The Canon New F-1 has no mirror lock-up. In a light-tight matte-black shroud, pure black `(0,0,0)` on the AMOLED emits no light, so the mirror and shutter can move without exposing the film. The camera is set to **B (Bulb)** and the release contact is held closed for the whole Bulb period. On the Canon New F-1, also close the built-in eyepiece shutter of the Eye-Level Finder FN (or cap the eyepiece) before the run, so room light cannot leak backward through the viewfinder onto the film while the shutter is open (see [hardware/assembly_guide.md](../hardware/assembly_guide.md)).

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

## Raspberry Pi backend

--backend rpi drives the Waveshare 5.5" HDMI AMOLED fullscreen at 1:1 and the optocoupler shutter on GPIO. --backend gpio is an alias of --backend rpi.

### Setup

1. Configure the panel for landscape 1920 × 1080. Ready-to-use settings for legacy config.txt and for Raspberry Pi OS Bookworm KMS are in [sequencer/rpi_config_waveshare16103.txt](sequencer/rpi_config_waveshare16103.txt). After reboot check:

```bash
cat /sys/class/graphics/fb0/virtual_size      # expect 1920,1080
cat /sys/class/graphics/fb0/bits_per_pixel    # 32 or 16
```

2. Install dependencies:

```bash
pip install -r software/requirements.txt
pip install -r software/requirements-rpi.txt
# optional, only for --display-driver pygame:
# pip install pygame
```

3. Wire the optocoupler as described in [../electronics/shutter_trigger.md](../electronics/shutter_trigger.md): physical pin 11 (BCM 17) → 330 Ω → PC817/4N35 pin 1, pin 9 (GND) → pin 2. Verify remote-socket polarity with a multimeter before connecting the Canon AE Motor Drive FN.

### Usage

```bash
# Dark-shroud (default): Bulb, display-timed exposure. Direct framebuffer output.
python3 software/sequencer/sequencer.py --backend rpi --frames-dir output/frames \
    --mode dark-shroud --time-scale 1.0 --log output/run_rpi.json

# Same hardware through the documented gpio alias, fullscreen pygame instead of fbdev
python3 software/sequencer/sequencer.py --backend gpio --display-driver pygame \
    --frames-dir output/frames --mode shutter-timed --time-scale 1.0

# Different GPIO, or an optocoupler LED that is asserted by a low level
python3 software/sequencer/sequencer.py --backend rpi --gpio-pin 17 --gpio-active-low \
    --fb-device /dev/fb0 --frames-dir output/frames --time-scale 1.0
```

| Option | Default | Meaning |
|---|---|---|
| --gpio-pin | 17 | BCM pin of the optocoupler LED (physical pin 11) |
| --gpio-active-low | off | assert the LED by driving the pin low |
| --display-driver | fbdev | fbdev writes /dev/fb0 directly; pygame opens a fullscreen SDL2 window |
| --fb-device | /dev/fb0 | framebuffer device used by fbdev |

The fbdev driver reads resolution and bit depth from /sys/class/graphics/fb0, supports 32-bit BGRA/XRGB and 16-bit RGB565, hides the console cursor and blanking, and restores them on exit. Images must be exactly the framebuffer size; they are never scaled. display_black() writes true #000000.

On real hardware use --time-scale 1.0 so mirror-settle, exposure and advance waits are real time. The default 0 skips those waits (useful for dry runs) but the shutter pulse itself is always real time.

If the run is aborted with Ctrl+C (SIGINT) or SIGTERM, the sequencer blanks the OLED and releases the shutter contact so the camera is not left in Bulb. The same cleanup runs on errors and normal exit.

Access to /dev/fb0 and GPIO usually requires the video and gpio groups (sudo usermod -aG video,gpio $USER, then log in again).

## Exposure bracketing

Generate a first test roll with per-frame exposure times, white and green targets, and loupe-readable parameter headers:

```bash
python3 software/calibration/exposure_bracket.py --output output/bracket \
    --film-stock "Adox CMS 20 II" --aperture "f/5.6" --frames 36 \
    --ev-step 1/2 --colors white,green --font-sizes 8,10,12

python3 software/sequencer/sequencer.py --manifest output/bracket/manifest.json \
    --backend dry-run --state-file output/bracket/sequencer_state.json --log output/bracket/run.json
```

`manifest.json` stores each frame's `exposure_s`. `bracket_sheet.md` and `bracket_sheet.csv` are for loupe notes after development.

## Archival pipeline

```bash
python3 software/archive_pipeline.py notes.txt chapter.md --title "Archive" \
    --out-dir output/archive --frames-per-roll 36 --color white --exposure-s 1.0 --font-size 12

# Shoot roll 1 (dry run here; use --backend rpi on the Raspberry Pi)
python3 software/archive_pipeline.py notes.txt --out-dir output/archive --run-sequencer --backend dry-run --roll 1

# After loading a fresh roll of film
python3 software/archive_pipeline.py notes.txt --out-dir output/archive --run-sequencer --backend dry-run --roll 2

# Or continue the next unfinished roll, resuming a partial roll from its checkpoint
python3 software/archive_pipeline.py notes.txt --out-dir output/archive --run-sequencer --backend dry-run --resume
```

Frame 01 of every roll is a cover / roll index. Content frames start at frame 02 and carry `ROLL rr/tt | FR ff/nn | filename` plus a footer `SHA256:` prefix. Each `roll_XX/manifest.json` stores the full SHA-256 of that frame's UTF-8 text. `archive_index.json` lists the rolls.

## Manifest, checkpoints and resume

```bash
python3 software/sequencer/sequencer.py --manifest output/archive/roll_01/manifest.json \
    --backend dry-run --state-file output/archive/roll_01/sequencer_state.json

python3 software/sequencer/sequencer.py --manifest output/archive/roll_01/manifest.json \
    --backend dry-run --state-file output/archive/roll_01/sequencer_state.json --resume
```

`--exposure-s` sets the fallback exposure in seconds when a manifest frame has no `exposure_s`. After every completed frame the checkpoint is replaced atomically. `--resume` skips indices already listed in `completed_frames`.

## Fonts

See [fonts/README.md](fonts/README.md). If `--font` is omitted, a monospaced font is chosen in this order: JetBrains Mono, IBM Plex Mono, DejaVu Sans Mono, Liberation Mono, Noto Sans Mono, Ubuntu Mono, FreeMono. Pillow's default font is used only if none of those is available.

## Scan verification

`software/verify_scan.py` checks a scanned or photographed 35 mm B&W negative, or a rendered PNG, against the expected frame text and/or a roll `manifest.json`.

A rendered frame is bright text on black. A B&W negative of the OLED is dark text on a bright base. `--invert auto` (default) turns both into black text on white for OCR. Use `--invert always` or `--invert never` to force the choice. Optional `--crop x,y,w,h`, `--rotate 0|90|180|270`, `--threshold`, and `--save-preprocessed <path>` are available.

OCR uses Tesseract when it is installed:

```bash
sudo apt install tesseract-ocr
```

If Tesseract is not installed, pass text that was extracted elsewhere with `--ocr-text`.

```bash
# Verify a negative scan against the roll manifest and the exact frame text
python3 software/verify_scan.py scan_negative.png \
    --manifest output/archive/roll_01/manifest.json --frame 2 \
    --expected-text output/frame_0002.txt \
    --invert auto --save-preprocessed output/scan_clean.png \
    --report-json output/verify.json --report-md output/verify.md

# Manifest only: header ROLL/FR and footer SHA256 prefix
python3 software/verify_scan.py scan_negative.png \
    --manifest output/archive/roll_01/manifest.json --frame 2 \
    --ocr-text output/scan_ocr.txt
```

The content-frame header looks like `ROLL 01/02 | FR 02/36 | filename`. The footer looks like `SHA256: <first 16 hex>`. The manifest stores the full 64-hex SHA-256 of the exact UTF-8 frame text in `sha256` / `text_sha256`.

`--expected-text` is the exact UTF-8 text laid out on that frame (the pipeline hashes this text; it does not write it as a separate file). CER and WER are computed when `--expected-text` is given. Header and footer lines are ignored for those text metrics. The command exits 0 when CER is within `--max-cer` (default 0.02) and the checksum matches when a checksum is present. It exits 1 on verification failure, 2 on bad input, and 3 when Tesseract is missing and `--ocr-text` was not given.
