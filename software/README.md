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
| `archive_pipeline.py` | End-to-end archive: files → per-roll frames, cover index, `manifest.json`, per-frame text files |
| `sequencer/sequencer.py` | Exposure state machine (dry-run and Raspberry Pi backends), checkpoint/resume, JSON run log |
| `verify_scan.py` | OCR verification of a scanned negative against the frame text and manifest |
| `calibration/generate_test_chart.py` | Focus / resolution calibration chart |
| `calibration/exposure_bracket.py` | First test roll: exposure / colour / font-size bracket with loupe sheet |
| `tests/` | `pytest` suite, including regression tests for every fixed bug |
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
- Font: `--font path.ttf`; if that file is missing or cannot be loaded (empty or damaged), a warning is printed and the first available of JetBrains Mono, IBM Plex Mono, DejaVu Sans Mono, Liberation Mono, Noto Sans Mono, Ubuntu Mono, FreeMono is used (also well-known font files such as Menlo on macOS and Consolas on Windows), then Pillow's built-in font.
- `--invert` renders black text on a white (or green) background inside the active area; pillarboxes stay black.

Output files: `frame_0001.png`, `frame_0002.png`, ...

The renderer prints the preset, colour, font used, tile capacities and the number of frames written.

### Showing frames on the Waveshare 5.5" HDMI AMOLED (Raspberry Pi)

- The panel's EDID reports **portrait 1080 × 1920**. On the legacy firmware stack, rotate the output to landscape 1920 × 1080; on Raspberry Pi OS Bookworm (KMS), the framebuffer stays 1080 × 1920 and the sequencer's fbdev driver rotates each 1920 × 1080 frame by 90° itself (`--fb-rotate auto`, lossless). See [sequencer/rpi_config_waveshare16103.txt](sequencer/rpi_config_waveshare16103.txt).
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

- Default backend is `dry-run` (`DryRunBackend`), which performs no hardware access. `--backend rpi` (alias `--backend gpio`) drives the real panel and optocoupler (see [Raspberry Pi backend](#raspberry-pi-backend)). `--backend serial` is a documented stub (`SerialBackend`) that exits with code 4.
- Backend interface: `display(index, image)`, `display_black()`, `shutter(pulse_ms, hold)`, `shutter_open()`, `shutter_close()`, `advance()`. `DryRunBackend` logs every phase.
- Without `--frames-dir`, use `--count N` to simulate N frames.
- `--leader-frames N` fires the shutter N times with the display black before frame 1, so the motor drive winds past the fogged leader.
- End-of-roll protection counts **shutter releases**: leader frames, exposed frames, and frames that were released but not completed before an abort (they are re-shot on resume). If a new run would exceed `--max-frames` (default 36), the sequencer refuses to start (exit code 3) and lists the options: split the frames over more rolls (`archive_pipeline.py --frames-per-roll`), use fewer `--leader-frames`, or raise `--max-frames` only if the film really holds more exposures.
- **A roll filled to `--max-frames` has no spare release.** The frame that was being exposed when a run was interrupted has used up one release, so on `--resume` the last frame(s) no longer fit. The sequencer then shoots every frame that still fits, saves the checkpoint, names the frames that remain unshot (in the state file and run log as `unshot_frames`) and exits with code 3. Shoot those frames on a new roll. `unshot_frames` lists only the frames postponed when a run starts; a frame interrupted later is not in it. The complete list of frames not on film is `remaining_frames` (written by every checkpoint), or equivalently every manifest frame that is not in `completed_frames`. To keep a reserve, render with `archive_pipeline.py --frames-per-roll 35` (or fewer); the pipeline passes the film capacity (`--film-capacity`, default 36) as `--max-frames`, so that leaves one spare release.
- All frame files are opened and their size checked against the display **before** the shutter is touched (exit code 2 on a bad or missing frame).
- `--bulb` (shutter-timed only) holds the shutter contact closed for `--exposure-ms` instead of pulsing it. Combining it with dark-shroud is rejected (exit code 2).
- `--advance-last` advances after the final frame as well.
- `--time-scale` defaults to **1.0 (real time) on `--backend rpi/gpio`** and to 0 (no waiting) on `dry-run`. `--time-scale 0` is refused on hardware because every frame would be exposed for 0 ms.
- `--log` writes a JSON run log with timestamps (UTC), mode, states, settings and counters. If a run is aborted (Ctrl+C, SIGTERM, or SIGHUP from a dropped SSH session) or fails, the sequencer first releases the shutter contact, then blanks the display; further signals during this cleanup are ignored. A run started with `nohup` keeps ignoring SIGHUP, so it carries on when the SSH session drops (`tmux` or `screen` work as well). If the terminal goes away, output stops quietly; the checkpoint and the run log are still written and the exit status is not affected.
- On `--backend rpi/gpio` every exposure must be longer than 0 ms (`--exposure-ms`, `--exposure-s` or the manifest's `exposure_s`); 0 is refused with exit code 2.
- `--quiet` suppresses all state and backend output.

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

1. Configure the panel. Ready-to-use settings for legacy config.txt and for Raspberry Pi OS Bookworm KMS are in [sequencer/rpi_config_waveshare16103.txt](sequencer/rpi_config_waveshare16103.txt). After reboot check:

```bash
cat /sys/class/graphics/fb0/virtual_size      # 1920,1080 (legacy) or 1080,1920 (Bookworm KMS: rotated in software)
cat /sys/class/graphics/fb0/bits_per_pixel    # 32 or 16
```

2. Install dependencies:

```bash
pip install -r software/requirements.txt
pip install -r software/requirements-rpi.txt
# optional, only for --display-driver pygame:
# pip install pygame
```

3. Wire the optocoupler as described in [../electronics/shutter_trigger.md](../electronics/shutter_trigger.md): physical pin 11 (BCM 17) → 330 Ω → PC817 pin 1 (anode), pin 9 (GND) → PC817 pin 2 (cathode). Verify remote-socket polarity with a multimeter before connecting the Canon AE Motor Drive FN.

### Usage

```bash
# Dark-shroud (default): Bulb, display-timed exposure. Direct framebuffer output.
python3 software/sequencer/sequencer.py --backend rpi --frames-dir output/frames \
    --mode dark-shroud --leader-frames 2 --log output/run_rpi.json

# Same hardware through the documented gpio alias, fullscreen pygame instead of fbdev
python3 software/sequencer/sequencer.py --backend gpio --display-driver pygame \
    --frames-dir output/frames --mode shutter-timed

# Different GPIO, or an optocoupler LED that is asserted by a low level
python3 software/sequencer/sequencer.py --backend rpi --gpio-pin 17 --gpio-active-low \
    --fb-device /dev/fb0 --frames-dir output/frames
```

| Option | Default | Meaning |
|---|---|---|
| --gpio-pin | 17 | BCM pin of the optocoupler LED (physical pin 11) |
| --gpio-active-low | off | assert the LED by driving the pin low |
| --display-driver | fbdev | fbdev writes /dev/fb0 directly; pygame opens a fullscreen SDL2 window |
| --fb-device | /dev/fb0 | framebuffer device used by fbdev |
| --fb-rotate | auto | fbdev: rotate frames clockwise by 0/90/180/270; auto = 90 on a portrait (1080 × 1920) framebuffer |
| --time-scale | 1.0 on rpi/gpio | factor for every wait; 0 is refused on hardware |

The fbdev driver reads resolution and bit depth from /sys/class/graphics/fb0, supports 32-bit BGRA/XRGB and 16-bit RGB565, hides the console cursor and blanking, and restores them on exit. Images must match the framebuffer exactly (after the optional quarter-turn rotation); they are never scaled. display_black() writes true #000000. If text appears upside down on the panel with `--fb-rotate auto`, use `--fb-rotate 270`.

Waits are real time on hardware by default. Before the first real roll, do one full run without film and check the contact closure time (e.g. with the run log or a multimeter on the remote socket).

If the run is aborted with Ctrl+C (SIGINT), SIGTERM or SIGHUP (dropped SSH session), the sequencer releases the shutter contact and then blanks the OLED, so the camera is not left in Bulb. The same cleanup runs on errors and normal exit. Running the sequencer inside `tmux` or `screen` keeps a roll going when SSH drops.

Access to /dev/fb0 and GPIO usually requires the video and gpio groups (sudo usermod -aG video,gpio $USER, then log in again).

## Exposure bracketing

Generate a first test roll with per-frame exposure times, white and green targets, and loupe-readable parameter headers:

```bash
python3 software/calibration/exposure_bracket.py --output output/bracket \
    --film-stock "Adox CMS 20 II" --aperture "f/5.6" --frames 36 \
    --ev-step 1/2 --exposure-min 0.25 --exposure-max 4 --colors white,green --font-sizes 10,12

python3 software/sequencer/sequencer.py --manifest output/bracket/manifest.json \
    --backend dry-run --state-file output/bracket/sequencer_state.json --log output/bracket/run.json
```

The defaults fill exactly 36 frames: 2 colours × 2 font sizes × 9 exposures (0.25–4 s in 1/2 EV steps), with the same exposure ladder for every colour and font size. If the requested combinations do not fit `--frames`, the ladder is thinned evenly, a warning states the real EV steps, and the sheet and `manifest.json` (`ev_steps_actual`) record them. `manifest.json` stores each frame's `exposure_s`. `bracket_sheet.md` and `bracket_sheet.csv` are for loupe notes after development.

## Archival pipeline

```bash
python3 software/archive_pipeline.py notes.txt chapter.md --title "Archive" \
    --out-dir output/archive --frames-per-roll 36 --color white --exposure-s 1.0 --font-size 12

# Shoot roll 1 (dry run here; on the Raspberry Pi use --backend rpi, which waits in real time)
python3 software/archive_pipeline.py notes.txt --out-dir output/archive --run-sequencer --backend dry-run --roll 1

# After loading a fresh roll of film
python3 software/archive_pipeline.py notes.txt --out-dir output/archive --run-sequencer --backend dry-run --roll 2

# Or continue the next unfinished roll, resuming a partial roll from its checkpoint
python3 software/archive_pipeline.py notes.txt --out-dir output/archive --run-sequencer --backend dry-run --resume
```

Frame 01 of every roll is a cover / roll index (files with the same name are shown with their folder; very long lists switch to columns and end with "+N more"). Content frames start at frame 02 and carry `ROLL rr/tt | FR ff/nn | filename` plus a footer `SHA256:` prefix. Each `roll_XX/manifest.json` stores the SHA-256 of every PNG (`sha256`, checked by the sequencer before shooting) and of the frame's exact UTF-8 text (`text_sha256`); the text itself is written as `frame_NNNN.txt` for `verify_scan.py`. `archive_index.json` lists the rolls. `--frames-per-roll` is passed to the sequencer as `--max-frames`.

Leading indentation, runs of spaces and whitespace-only lines are kept exactly. Characters the font cannot draw (for example CJK or emoji with DejaVu Sans Mono) and control characters stop the render with exit code 2 and a list of the code points, instead of becoming identical "missing glyph" boxes on film. The same applies to U+2028 LINE SEPARATOR and U+2029 PARAGRAPH SEPARATOR, and to any character whose glyph draws no pixels at all (for example U+FFFC OBJECT REPLACEMENT CHARACTER); use a normal newline instead.

Text is drawn **without ligatures or contextual alternates** (OpenType features `-liga` and `-calt`, applied whenever Pillow has Raqm layout), so a font such as JetBrains Mono puts `!=`, `->` or `&&` on film as the separate characters that are in the frame text file and checksum, never as `≠` or `→`. Combining accents (`e` + U+0301) are still placed on their letter. The renderer, the pipeline and the calibration scripts all draw text this way.

Lines are wrapped by **measured pixel width** as well as by character count, so characters wider than one cell (CJK with a CJK font, some Noto Sans Mono or FreeMono glyphs) wrap earlier instead of running off the frame. After pagination every line is measured again; if one would still be cut off, or a single character is wider than the text area, the render stops with exit code 2. For ordinary monospaced text the wrapping is unchanged.

Re-rendering the same files with the same settings into the same `--out-dir` is allowed (that is how `--resume` works). A different archive or different settings in a used `--out-dir` is refused unless `--overwrite` is given, which deletes the old roll folders (including their sequencer state) first. `--overwrite` deletes only folders the pipeline created: those listed in `archive_index.json`, and `roll_<number>` folders that hold a `manifest.json` or only rendered frames. Other folders such as `roll_scans` are never touched. If an earlier render was interrupted (roll folders but no `archive_index.json`), the pipeline says so and asks for `--overwrite`.

Before deleting anything, `--overwrite` checks every roll folder and **refuses (exit code 2, nothing deleted)** if one holds a file or folder the pipeline did not write (for example `roll_01/scans/neg.tif` or `roll_01/notes.md`; the pipeline writes only `manifest.json`, `sequencer_state.json`, `run_log.jsonl`, `frame_NNNN.png`, `frame_NNNN.txt` and the files listed in the manifest), or if its `sequencer_state.json` records real shooting progress on `--backend rpi/gpio` (completed frames or shutter releases). The message names what was found: move or back up those files (keep scans and notes outside `roll_<n>` folders), or remove the state file yourself if that roll really should be replaced. A dry-run state does not block `--overwrite`.

The roll index (frame 01) text file lists the table row by row across the columns, the way OCR reads the page.

## Manifest, checkpoints and resume

```bash
python3 software/sequencer/sequencer.py --manifest output/archive/roll_01/manifest.json \
    --backend dry-run --state-file output/archive/roll_01/sequencer_state.json

python3 software/sequencer/sequencer.py --manifest output/archive/roll_01/manifest.json \
    --backend dry-run --state-file output/archive/roll_01/sequencer_state.json --resume
```

`--exposure-s` sets the fallback exposure in seconds when a manifest frame has no `exposure_s`. The checkpoint is written atomically at the start of the run, before every shutter release and right after every frame closes (before the advance wait). It stores a **content fingerprint** of the frames (order, content hashes, exposures, mode; the cover's render timestamp is ignored). `--resume` refuses a checkpoint whose fingerprint differs, so a different text can never be reported as "already shot". Starting without `--resume` while the checkpoint exists is refused; use `--new-state` to discard it deliberately (`archive_pipeline.py --new-state` passes it on).

The checkpoint also records the backend (`backend`, `is_dry_run`). **A dry run never counts as film progress:** on `--backend rpi/gpio` a checkpoint written by `dry-run` is ignored and replaced (a note says so), both on a normal start and with `--resume`, so trying the dry run first never blocks the real run or makes `--resume` report "all rolls already completed". The other way round, a dry run refuses to change a checkpoint with real hardware progress; use another `--state-file` for it (or `--new-state` to discard the real progress on purpose). A failed start (for example GPIO unavailable or roll too long) leaves no empty checkpoint behind.

### Leftover frames on a full roll

A roll whose film capacity is used up (every `--max-frames` release) while frames of its manifest are still missing is **full**: nothing more can be shot on it. This happens after interrupted exposures, each of which uses a release. `archive_pipeline.py --resume` then **skips that roll with a warning** naming the roll and the frames that are not on film, and goes on with the next unfinished roll. When all other rolls are done it prints a summary of those frames, with the exact command to shoot them, and exits with code 3 instead of "all rolls already completed".

The frames that are not on film are **every frame of the roll's `manifest.json` that is not in `completed_frames`** of its `sequencer_state.json` (the checkpoint also lists them as `remaining_frames`). Do not read them from `unshot_frames` alone: that field holds only the frames postponed when a run started, not a frame interrupted afterwards.

Shoot the leftover frames on a fresh roll of film with a new, separate state file, using `sequencer.py --start-frame N` (frames from N to the end of the manifest) or `--frames LIST` (exactly these frames, e.g. `3,5-7`). The pipeline prints the right one, with paths quoted for the shell:

```bash
# Roll 01 left frames 35-36 unshot: load a fresh roll, then
python3 software/sequencer/sequencer.py --manifest output/archive/roll_01/manifest.json \
    --start-frame 35 --state-file output/archive/leftover_roll_01_state.json --new-state --backend dry-run
```

Use `--backend rpi` on the Raspberry Pi; add `--leader-frames` as for any fresh roll. Keep that state file outside the `roll_<n>` folders.

To avoid the situation, keep spare releases: `--frames-per-roll` sets how many frames are rendered per roll, `--film-capacity` (default 36) how many exposures the film holds; only the film capacity is passed to the sequencer as `--max-frames`. `--frames-per-roll 35` with the default `--film-capacity 36` leaves one spare release per roll, enough for one interrupted exposure. `--film-capacity` must be at least `--frames-per-roll` (exit code 2 otherwise); without it, the capacity recorded in `archive_index.json` when the archive was rendered is used, else 36 (or `--frames-per-roll` if that is larger). Archives rendered before `--film-capacity` existed resume with 36 and a note.

## Fonts

See [fonts/README.md](fonts/README.md). If `--font` is omitted, a monospaced font is chosen in this order: JetBrains Mono, IBM Plex Mono, DejaVu Sans Mono, Liberation Mono, Noto Sans Mono, Ubuntu Mono, FreeMono. Pillow's default font is used only if none of those is available.

## Scan verification

`software/verify_scan.py` checks a scanned or photographed 35 mm B&W negative, or a rendered PNG, against the exact frame text: `--expected-text`, or by default the `frame_NNNN.txt` that the pipeline lists in `manifest.json` (`text_file`).

A rendered frame is bright text on black. A B&W negative of the OLED is dark text on a bright base. `--invert auto` (default) turns both into black text on white for OCR; it decides from the central 60 % of the image. If a dark film holder or rebate still dominates, cut it away with `--crop x,y,w,h` or force the choice with `--invert never` (negative) / `--invert always` (rendered PNG or positive). Optional `--rotate 0|90|180|270`, `--threshold`, and `--save-preprocessed <path>` are available. 16-bit grayscale scans (TIFF/PNG) are scaled to 8 bit, not clipped.

OCR uses Tesseract when it is installed:

```bash
sudo apt install tesseract-ocr
```

If Tesseract is not installed, pass text that was extracted elsewhere with `--ocr-text`.

```bash
# Verify a negative scan of roll 1, frame 2 (expected text comes from the manifest)
python3 software/verify_scan.py scan_negative.png \
    --manifest output/archive/roll_01/manifest.json --frame 2 \
    --invert auto --save-preprocessed output/scan_clean.png \
    --report-json output/verify.json --report-md output/verify.md

# Same check with text that was OCR'd elsewhere
python3 software/verify_scan.py scan_negative.png \
    --manifest output/archive/roll_01/manifest.json --frame 2 \
    --ocr-text output/scan_ocr.txt
```

The content-frame header looks like `ROLL 01/02 | FR 02/36 | filename`. The footer looks like `SHA256: <first 16 hex>`; the manifest stores the full 64-hex SHA-256 of the exact UTF-8 frame text in `text_sha256`. Only the last `SHA256:` line is taken as the footer, so body text containing a similar line is not mistaken for it. Common OCR confusions in the footer (`O`/`0`, `l`/`1`, `S`/`5`) are corrected, and one remaining wrong digit is tolerated; an unreadable footer is reported as such, not as a mismatch.

CER, WER and line accuracy compare the OCR body (header and footer removed from the OCR text only) with the unmodified expected text, so a body that itself contains a `SHA256: ...` or `ROLL .. | FR ..` line still compares exactly. Blank lines are ignored on both sides, since OCR adds and drops them freely. The edit distance is exact and bit-parallel, so a dense 12,000-character frame compares in well under a second. Result and exit code:

| Result | Exit | Meaning |
|---|---|---|
| `PASS` | 0 | body compared, CER within `--max-cer` (default 0.02), no checksum or header mismatch |
| `FAIL` | 1 | CER too high, checksum/header mismatch, or no text read at all |
| `NOT VERIFIED` | 1 | header/footer checked, but there was no expected text to compare the body with |
| — | 2 | bad input |
| — | 3 | Tesseract missing and `--ocr-text` not given |
