#!/usr/bin/env python3
"""End-to-end OpenFilmText archival pipeline.

Reads one or more UTF-8 .txt/.md files (or a directory of them), renders
1920x1080 frames, and splits them across rolls. Frame 01 of every roll is a
cover / roll index. Content frames carry a roll/frame header and a SHA-256
footer. Each roll gets manifest.json for sequencer.py --manifest, plus a
frame_NNNN.txt with the exact text of every frame for verify_scan.py.

SPDX-License-Identifier: MIT
Copyright (c) 2026 Vladimir Rumanko / BLUEGEM
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path, PurePath

try:
    from PIL import Image, ImageDraw
except ImportError:  # pragma: no cover
    sys.exit("Pillow is required: pip install -r software/requirements.txt")

HERE = Path(__file__).resolve().parent
for _sub in ("renderer", "sequencer"):
    _p = str(HERE / _sub)
    if _p not in sys.path:
        sys.path.insert(0, _p)

import render_frame as rf  # noqa: E402
import sequencer as seqmod  # noqa: E402

CANVAS = (1920, 1080)
ACTIVE_W = 1620
PILLAR = (CANVAS[0] - ACTIVE_W) // 2
COLORS = rf.COLORS
TEXT_SUFFIXES = {".txt", ".md"}
STATE_NAME = "sequencer_state.json"
DEFAULT_FILM_CAPACITY = 36  # exposures on a standard 35 mm cassette


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def collect_inputs(paths: list[str]) -> list[Path]:
    files: list[Path] = []
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            found = sorted(
                p for p in path.iterdir()
                if p.is_file() and p.suffix.lower() in TEXT_SUFFIXES
            )
            if not found:
                raise ValueError(f"no .txt or .md files in directory: {path}")
            files.extend(found)
        elif path.is_file():
            if path.suffix.lower() not in TEXT_SUFFIXES:
                raise ValueError(f"unsupported input (expected .txt or .md): {path}")
            files.append(path)
        else:
            raise ValueError(f"input not found: {path}")
    if not files:
        raise ValueError("no input files")
    seen: set[str] = set()
    unique: list[Path] = []
    for path in files:
        key = str(path.resolve())
        if key not in seen:  # the same file given twice is archived once
            seen.add(key)
            unique.append(path)
    return unique


def display_names(files: list[Path]) -> list[str]:
    """Distinguishable names: the file name, or a longer path suffix when names repeat."""
    resolved = [PurePath(os.path.abspath(p)) for p in files]
    depth = {i: 1 for i in range(len(files))}
    while True:
        names = ["/".join(r.parts[-depth[i]:]) for i, r in enumerate(resolved)]
        clashes = {n for n in names if names.count(n) > 1}
        if not clashes:
            return names
        grew = False
        for i, n in enumerate(names):
            if n in clashes and depth[i] < len(resolved[i].parts):
                depth[i] += 1
                grew = True
        if not grew:
            return [str(r) for r in resolved]


def archive_sha256(files: list[Path], names: list[str] | None = None) -> str:
    names = names or [p.name for p in files]
    h = hashlib.sha256()
    for path, name in zip(files, names):
        data = path.read_bytes()
        h.update(name.encode("utf-8"))
        h.update(b"\0")
        h.update(len(data).to_bytes(8, "big"))
        h.update(data)
    return h.hexdigest()


def page_text(page: list[list[str]]) -> str:
    parts = ["\n".join(lines) for lines in page]
    return "\n".join(parts)


def paginate_file(text: str, font, font_size: int, margin: int = 24):
    args = argparse.Namespace(
        cols=1, rows=1, tile_w=ACTIVE_W, tile_h=1080, margin=margin,
        preset="waveshare-5.5", canvas=CANVAS, color="white", invert=False,
        title="", checksum=False, no_fiducials=False, tile_borders=False,
        active_border=False,
    )
    char_w, line_h = rf.cell_metrics(font, 1.0)
    header_h = max(line_h + 8, 48)
    footer_h = max(line_h + 8, 40)
    tiles = rf.build_tiles(args, char_w, line_h, header_h, footer_h)
    pages = rf.paginate(text, tiles, "word", 4, font)
    rf.check_pages_fit(pages, tiles, font)  # nothing may run off the frame
    return args, tiles, pages, line_h, header_h, footer_h


def colorize(img_l, color_name: str) -> Image.Image:
    colour = COLORS[color_name]
    rgb = Image.new("RGB", img_l.size, (0, 0, 0))
    rgb.paste(Image.new("RGB", img_l.size, colour), mask=img_l)
    canvas = Image.new("RGB", CANVAS, (0, 0, 0))
    ox = (CANVAS[0] - img_l.size[0]) // 2
    canvas.paste(rgb, (ox, 0))
    return canvas


def render_content(page, tiles, font, line_h, header_h, footer_h, header: str, footer: str, color: str):
    img = Image.new("L", (ACTIVE_W, 1080), 0)
    draw = ImageDraw.Draw(img)
    fg = 255
    for tile, lines in zip(tiles, page):
        for i, ln in enumerate(lines):
            rf.draw_text(draw, (tile.x0, tile.y0 + i * line_h), ln, font, fill=fg)
    header_font, _ = rf.load_font(getattr(font, "path", None), 28)
    # Use the same face as body text when possible.
    try:
        header_font = font.font_variant(size=28)
    except Exception:
        pass
    footer_font = header_font
    try:
        footer_font = font.font_variant(size=22)
    except Exception:
        pass
    rf.draw_text(draw, (36, 10), rf.fit_label(header_font, header, ACTIVE_W - 72), header_font, fill=fg)
    draw.line([28, header_h - 4, ACTIVE_W - 28, header_h - 4], fill=fg, width=1)
    fw = rf.text_width(footer_font, footer)
    rf.draw_text(draw, (ACTIVE_W - 36 - fw, 1080 - footer_h + 6), footer, footer_font, fill=fg)
    rf.draw_fiducial(draw, 18, 18, 10, fg)
    rf.draw_fiducial(draw, ACTIVE_W - 18, 18, 10, fg)
    rf.draw_fiducial(draw, 18, 1080 - 18, 10, fg)
    rf.draw_fiducial(draw, ACTIVE_W - 18, 1080 - 18, 10, fg)
    return colorize(img, color)


# Cover layout (pixels). The bottom block (archive hash + reading notes) is
# reserved first, so the file table can never push it off the frame.
COVER_TABLE_TOP = 410
COVER_BOTTOM_BLOCK = 280
COVER_BOTTOM_MARGIN = 14
# (font size, row height, columns), tried in order until every row fits.
COVER_TABLE_LAYOUTS = ((28, 38, 1), (24, 32, 2), (20, 27, 3), (18, 24, 3))


def cover_table_layout(n_rows: int) -> tuple[int, int, int, int]:
    """Return (font size, row height, columns, rows shown) for the roll index table."""
    avail = 1080 - COVER_BOTTOM_MARGIN - COVER_BOTTOM_BLOCK - COVER_TABLE_TOP
    for size, row_h, cols in COVER_TABLE_LAYOUTS:
        capacity = (avail // row_h) * cols
        if n_rows <= capacity:
            return size, row_h, cols, n_rows
    size, row_h, cols = COVER_TABLE_LAYOUTS[-1]
    capacity = (avail // row_h) * cols
    return size, row_h, cols, capacity - 1  # last cell says "+N more"


def cover_table_columns(font, cols: int, width: int) -> tuple[int, int, int]:
    """Column geometry of the roll index: (column width, file-name width,
    x offset of the Frames column). The Frames column is as wide as the wider
    of "Frames" and "00-00" in the row font, so nothing runs into the next column."""
    col_w = width // cols
    frames_w = max(rf.text_width(font, "00-00"), rf.text_width(font, "Frames")) + 8
    name_w = int(col_w - frames_w - 24)
    return col_w, name_w, name_w + 12


def render_cover(title: str, roll: int, total_rolls: int, rows: list[dict], archive_hash: str,
                 color: str, font_path: str | None, when_utc: str, when_local: str):
    """Render the roll index. Returns (image, list of text lines drawn)."""
    fg = COLORS[color]
    img = Image.new("RGB", CANVAS, (0, 0, 0))
    draw = ImageDraw.Draw(img)
    text_lines: list[str] = []
    left = PILLAR + 48
    right = PILLAR + ACTIVE_W - 48
    title_font, _ = rf.load_font(font_path, 54)
    big, _ = rf.load_font(font_path, 40)
    body, _ = rf.load_font(font_path, 28)
    small, _ = rf.load_font(font_path, 24)

    def put(xy, text, font):
        rf.draw_text(draw, xy, text, font, fill=fg)
        text_lines.append(text)

    y = 40
    put((left, y), rf.fit_label(title_font, title or "OpenFilmText archive", right - left), title_font)
    y += 74
    put((left, y), f"ROLL {roll:02d} / {total_rolls:02d}", big)
    y += 58
    put((left, y), f"UTC {when_utc}", body)
    y += 38
    put((left, y), f"Local {when_local}", body)
    y += 38
    put((left, y), "OpenFilmText 35mm", body)
    y += 52
    draw.line([left, y, right, y], fill=fg, width=2)
    y += 18
    put((left, y), f"Files on this roll ({len(rows)})", big)
    y += 52
    assert y + 40 == COVER_TABLE_TOP

    size, row_h, cols, shown = cover_table_layout(len(rows))
    font, _ = rf.load_font(font_path, size)
    col_w, name_w, frames_dx = cover_table_columns(font, cols, right - left)
    per_col = -(-max(1, shown + (1 if shown < len(rows) else 0)) // cols)
    # The header uses the row font, so "Frames" fits its column at every size.
    for c in range(cols):
        x = left + c * col_w
        rf.draw_text(draw, (x, y), "File", font, fill=fg)
        rf.draw_text(draw, (x + frames_dx, y), "Frames", font, fill=fg)
    text_lines.append(" ".join(["File Frames"] * cols))
    y += 40
    cells = [(rf.fit_label(font, r["file"], name_w), r["frames"]) for r in rows[:shown]]
    if shown < len(rows):
        cells.append((f"+{len(rows) - shown} more: see archive_index.json", ""))
    grid: dict[tuple[int, int], str] = {}
    for i, (name, frames) in enumerate(cells):
        c, r = divmod(i, per_col)
        x = left + c * col_w
        yy = y + r * row_h
        rf.draw_text(draw, (x, yy), name, font, fill=fg)
        if frames:
            rf.draw_text(draw, (x + frames_dx, yy), frames, font, fill=fg)
        grid[(r, c)] = f"{name} {frames}".rstrip()
    # Text file in visual reading order (row by row across the columns), the
    # way OCR reads the rendered page.
    for r in range(per_col):
        row = [grid[(r, c)] for c in range(cols) if (r, c) in grid]
        if row:
            text_lines.append(" ".join(row))

    y = 1080 - COVER_BOTTOM_MARGIN - COVER_BOTTOM_BLOCK
    y += 16
    draw.line([left, y, right, y], fill=fg, width=2)
    y += 18
    put((left, y), "Archive SHA-256", body)
    y += 38
    put((left, y), archive_hash[:32], small)
    y += 32
    put((left, y), archive_hash[32:], small)
    y += 48
    notes = [
        "Reading notes:",
        "Frame 01 is this roll index. Content starts at frame 02.",
        "Each content frame footer shows SHA256 of that frame text.",
        "Read with an 8x-10x loupe. Keep the roll label with the film.",
    ]
    for line in notes:
        put((left, y), line, small)
        y += 32
    img.info["oft_bottom_y"] = y
    draw.rectangle([PILLAR, 0, PILLAR + ACTIVE_W - 1, 1079], outline=fg, width=1)
    return img, text_lines


def split_rolls(content: list[dict], frames_per_roll: int) -> list[list[dict]]:
    capacity = frames_per_roll - 1
    if capacity < 1:
        raise ValueError("--frames-per-roll must be at least 2 (cover + content)")
    if not content:
        return [[]]
    rolls = []
    for i in range(0, len(content), capacity):
        rolls.append(content[i:i + capacity])
    return rolls


def roll_rows(roll_content: list[dict]) -> list[dict]:
    """Index rows: one per contiguous run of frames from the same source file."""
    rows: list[dict] = []
    for offset, item in enumerate(roll_content):
        frame_no = offset + 2
        if rows and rows[-1]["_key"] == item["source_key"] and rows[-1]["_last"] == frame_no - 1:
            rows[-1]["_last"] = frame_no
        else:
            rows.append({"_key": item["source_key"], "file": item["source"],
                         "_first": frame_no, "_last": frame_no})
    out = []
    for row in rows:
        span = (f"{row['_first']:02d}" if row["_first"] == row["_last"]
                else f"{row['_first']:02d}-{row['_last']:02d}")
        out.append({"file": row["file"], "frames": span})
    return out


def roll_state(roll_dir: Path, mode: str, backend: str = "dry-run",
               max_frames: int | None = None) -> tuple[str, int]:
    """Return (status, completed count): 'none', 'partial', 'complete',
    'exhausted' or 'foreign'.

    'exhausted': the film is full (every release of the film capacity used)
    but frames of the manifest are still missing, e.g. after an interrupted
    exposure. Nothing more can be shot on that roll; roll_missing_frames()
    lists the frames that are not on film. max_frames is the film capacity
    the pipeline passes to the sequencer; without it, the max_frames recorded
    in the state is used. On a hardware backend, progress recorded by a dry
    run counts as 'none': nothing of it is on film.
    """
    state = roll_dir / STATE_NAME
    if not state.is_file() or state.stat().st_size == 0:
        return "none", 0
    try:
        data = seqmod.read_state(state)
    except ValueError:
        return "foreign", 0
    if backend in seqmod.HARDWARE_BACKENDS and seqmod.is_dry_run_state(data):
        return "none", 0
    manifest = roll_dir / "manifest.json"
    if data.get("content_fingerprint") != seqmod.manifest_fingerprint(manifest, mode):
        return "foreign", 0
    completed = data.get("completed_frames") or []
    frames = len(json.loads(manifest.read_text(encoding="utf-8"))["frames"])
    if len(completed) >= frames:
        return "complete", len(completed)
    limit = max_frames
    if limit is None and isinstance(data.get("max_frames"), int):
        limit = data["max_frames"]
    try:
        used = int(data.get("shutter_releases") or 0)
    except (TypeError, ValueError):
        used = 0
    if limit is not None and used >= limit:
        # No release left but frames missing: whether or not the sequencer
        # got as far as writing unshot_frames, nothing more fits on this film.
        return "exhausted", len(completed)
    return "partial", len(completed)


def roll_missing_frames(roll_dir: Path, data: dict | None = None) -> list[int]:
    """Every manifest frame of roll_dir that is not in completed_frames.

    This is the authoritative list of frames that are not on film. Do not use
    unshot_frames for this: it lists only the frames postponed when a run
    started, not a frame interrupted later in that run."""
    if data is None:
        data = seqmod.read_state(roll_dir / STATE_NAME)
    done = {f for f in (data.get("completed_frames") or []) if isinstance(f, int)}
    manifest = json.loads((roll_dir / "manifest.json").read_text(encoding="utf-8"))
    return sorted(f["index"] for f in manifest["frames"] if f["index"] not in done)


def roll_unshot_frames(data: dict) -> list[int]:
    """Frame numbers a sequencer state records as postponed (roll full).

    Incomplete on its own; use roll_missing_frames() for what is not on film."""
    unshot = data.get("unshot_frames") if isinstance(data, dict) else None
    if not isinstance(unshot, list):
        return []
    return sorted(f for f in unshot if isinstance(f, int) and not isinstance(f, bool))


def render_key(**fields) -> str:
    return sha256_bytes(json.dumps(fields, sort_keys=True).encode("utf-8"))


ROLL_DIR_RE = re.compile(r"^roll_\d+$")
FRAME_FILE_RE = re.compile(r"^frame_\d{4}\.(png|txt)$")
ROLL_FILE_RE = re.compile(
    r"^(frame_\d{4}\.(png|txt)|manifest\.json|sequencer_state\.json(\.tmp)?|run_log\.jsonl?)$")


def _read_index(index_path: Path) -> dict | None:
    try:
        data = json.loads(index_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def owned_roll_dirs(out: Path, index: dict | None) -> list[Path]:
    """Roll folders this tool created: listed in archive_index.json, or named
    roll_<number> and holding a manifest or only files the renderer writes.
    Other folders (roll_scans, notes, ...) are never touched."""
    listed = set()
    for roll in (index or {}).get("rolls") or []:
        if isinstance(roll, dict) and isinstance(roll.get("directory"), str):
            listed.add(roll["directory"])
    owned = []
    for d in sorted(out.iterdir()):
        if not d.is_dir() or d.is_symlink():
            continue
        if d.name in listed and ROLL_DIR_RE.match(d.name):
            owned.append(d)
        elif ROLL_DIR_RE.match(d.name):
            files = list(d.iterdir())
            if (d / "manifest.json").is_file() or (files and all(
                    f.is_file() and ROLL_FILE_RE.match(f.name) for f in files)):
                owned.append(d)
    return owned


def roll_dir_blocker(d: Path) -> str | None:
    """Why --overwrite must not delete roll folder d, or None if it is safe:
    it holds files the pipeline did not write (scans, notes, frame files the
    manifest does not list, ...), or its sequencer state records real
    shooting progress, cannot be read, or lists progress without saying which
    backend shot it (state written by a version before backends were recorded)."""
    listed: set[str] = set()
    have_manifest = False
    manifest = d / "manifest.json"
    if manifest.is_file():
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
            frames = data.get("frames") or []
            for fr in frames:
                if isinstance(fr, dict):
                    for k in ("file", "text_file"):
                        if isinstance(fr.get(k), str):
                            listed.add(fr[k])
            have_manifest = isinstance(frames, list) and bool(listed)
        except (OSError, ValueError, AttributeError):
            pass

    def pipeline_file(name: str) -> bool:
        if name in listed:
            return True
        if not ROLL_FILE_RE.match(name):
            return False
        # With a readable manifest, a frame_NNNN file must be one it lists.
        return not (have_manifest and FRAME_FILE_RE.match(name))

    foreign = sorted(f.name + ("/" if f.is_dir() else "") for f in d.iterdir()
                     if f.is_symlink() or not f.is_file() or not pipeline_file(f.name))
    if foreign:
        shown = ", ".join(foreign[:5]) + (" ..." if len(foreign) > 5 else "")
        return (f"{d} holds files the pipeline did not write ({shown}). Move or back up these files "
                "(keep scans and notes outside roll_<n> folders), then re-run with --overwrite")
    state = d / STATE_NAME
    if state.is_file() and state.stat().st_size:
        try:
            data = seqmod.read_state(state)
        except ValueError as exc:
            return (f"{state} cannot be read ({exc}); it may record shooting progress of film that is "
                    "already exposed. Check that roll, then back up or remove the state file manually "
                    "and re-run with --overwrite")
        if not seqmod.is_dry_run_state(data):
            done = data.get("completed_frames") or []
            try:
                releases = int(data.get("shutter_releases") or 0)
            except (TypeError, ValueError):
                releases = 0
            if (done or releases > 0) and data.get("backend") is None:
                return (f"{state} records shooting progress ({len(done) if isinstance(done, list) else '?'} "
                        f"completed frame(s), {releases} shutter release(s)) but not which backend shot it "
                        "(written by an older version), so it may be real film. Check that roll, then back "
                        "up or remove the state file manually and re-run with --overwrite")
            if done or releases > 0:
                return (f"{state} records real shooting progress on --backend {data.get('backend')} "
                        f"({len(done)} completed frame(s), {releases} shutter release(s)); that roll is "
                        "already (partly) on film. Back it up or remove the state file manually if you "
                        "really want to replace this render, then re-run with --overwrite")
    return None


def prepare_out_dir(out: Path, key: str, overwrite: bool) -> str | None:
    """Make sure no stale frames from another render can be shot. Returns an error or None."""
    if out.exists() and not out.is_dir():
        return f"--out-dir {out} exists and is not a directory"
    if not out.is_dir():
        return None
    index_path = out / "archive_index.json"
    index = _read_index(index_path) if index_path.is_file() else None
    roll_dirs = owned_roll_dirs(out, index)
    if not index_path.is_file() and not roll_dirs:
        return None
    old_key = index.get("render_key") if index else None
    if old_key == key:
        return None  # same archive and settings: re-rendering is identical (resume)
    if not overwrite:
        if not index_path.is_file():
            names = ", ".join(d.name for d in roll_dirs[:5]) + (" ..." if len(roll_dirs) > 5 else "")
            return (f"{out} holds an incomplete earlier render ({names} but no archive_index.json: the "
                    "render was interrupted). Re-run with --overwrite to delete those roll folders and "
                    "render again, or use a new --out-dir")
        return (f"{out} already holds a different archive render (other files or settings). "
                "Use a new --out-dir, or --overwrite to delete its roll_<n> folders "
                "(including sequencer state) first")
    for d in roll_dirs:  # check every folder before deleting any
        blocker = roll_dir_blocker(d)
        if blocker:
            return f"--overwrite refused: {blocker}"
    for d in roll_dirs:
        shutil.rmtree(d)
    if index_path.is_file():
        index_path.unlink()
    return None


def parse_args(argv=None):
    p = argparse.ArgumentParser(description="Render an OpenFilmText archive into per-roll frame sets.")
    p.add_argument("inputs", nargs="+", help="UTF-8 .txt/.md files or directories")
    p.add_argument("--title", default="OpenFilmText archive")
    p.add_argument("--out-dir", default="output/archive")
    p.add_argument("--overwrite", action="store_true",
                   help="delete roll folders of a different earlier render in --out-dir")
    p.add_argument("--frames-per-roll", type=int, default=36,
                   help="frames rendered per roll, including the cover (use fewer than --film-capacity "
                        "to keep spare releases for interrupted exposures)")
    p.add_argument("--film-capacity", type=int, default=None,
                   help="exposures the film holds (shutter releases incl. leader frames), passed to "
                        "sequencer.py as --max-frames; must be >= --frames-per-roll. Default: the value "
                        "recorded when this archive was rendered, else 36 (or --frames-per-roll if larger)")
    p.add_argument("--color", choices=["white", "green"], default="white")
    p.add_argument("--exposure-s", type=float, default=1.0)
    p.add_argument("--font")
    p.add_argument("--font-size", type=int, default=12)
    p.add_argument("--mode", choices=["dark-shroud", "shutter-timed"], default="dark-shroud")
    p.add_argument("--run-sequencer", action="store_true", help="run sequencer.py for the selected roll")
    p.add_argument("--backend", choices=["dry-run", "rpi", "gpio"], default="dry-run")
    p.add_argument("--roll", type=int, help="roll number to sequence (1-based)")
    p.add_argument("--resume", action="store_true", help="continue the next unfinished roll")
    p.add_argument("--new-state", action="store_true",
                   help="passed to sequencer.py: discard the roll's existing sequencer state and start "
                        "that roll again (a dry-run state is replaced automatically on rpi/gpio)")
    p.add_argument("--time-scale", type=float, default=None,
                   help="passed to sequencer.py; default there: 1.0 on rpi/gpio, 0 on dry-run")
    return p.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    if (args.frames_per_roll < 2 or args.font_size < 1 or not math.isfinite(args.exposure_s)
            or args.exposure_s < 0):
        print("error: --frames-per-roll must be >= 2, --font-size >= 1, --exposure-s a finite number >= 0",
              file=sys.stderr)
        return 2
    if args.resume and args.new_state:
        print("error: --resume and --new-state cannot be combined", file=sys.stderr)
        return 2
    if args.film_capacity is not None and (args.film_capacity < 1
                                           or args.film_capacity < args.frames_per_roll):
        print(f"error: --film-capacity must be a positive number of exposures >= --frames-per-roll "
              f"({args.frames_per_roll}); got {args.film_capacity}", file=sys.stderr)
        return 2
    if args.time_scale is not None and (not math.isfinite(args.time_scale) or args.time_scale < 0):
        print("error: --time-scale must be a finite number >= 0", file=sys.stderr)
        return 2
    try:
        files = collect_inputs(args.inputs)
        texts = []
        for path in files:
            texts.append((path, path.read_text(encoding="utf-8-sig")))
    except (ValueError, UnicodeDecodeError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    names = display_names(files)

    font, font_name = rf.load_font(args.font, args.font_size)
    problems = []
    for (path, text), name in zip(texts, names):
        bad = rf.find_unsupported_chars(text + name, font)
        if bad:
            problems.append(f"{path}: {rf.describe_chars(bad)}")
    bad_title = rf.find_unsupported_chars(args.title, font)
    if bad_title:
        problems.append(f"--title: {rf.describe_chars(bad_title)}")
    if problems:
        print(f"error: characters that font {font_name} cannot render faithfully would be lost on film:",
              file=sys.stderr)
        for line in problems:
            print(f"  {line}", file=sys.stderr)
        print("Choose a font that covers them with --font, or remove/transliterate them.", file=sys.stderr)
        return 2

    content: list[dict] = []
    for (path, text), name in zip(texts, names):
        try:
            _args, tiles, pages, line_h, header_h, footer_h = paginate_file(text, font, args.font_size)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        for page in pages:
            content.append({
                "source": name,
                "source_key": str(path.resolve()),
                "page": page,
                "tiles": tiles,
                "line_h": line_h,
                "header_h": header_h,
                "footer_h": footer_h,
                "text": page_text(page),
            })

    try:
        rolls = split_rolls(content, args.frames_per_roll)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    out = Path(args.out_dir)
    archive_hash = archive_sha256(files, names)
    key = render_key(archive_sha256=archive_hash, frames_per_roll=args.frames_per_roll, font=font_name,
                     font_size=args.font_size, color=args.color, exposure_s=args.exposure_s,
                     mode=args.mode, title=args.title)
    capacity_note = None
    film_capacity = args.film_capacity
    if film_capacity is None:
        old_index = _read_index(out / "archive_index.json") if (out / "archive_index.json").is_file() else None
        recorded = (old_index or {}).get("film_capacity")
        same_render = bool(old_index) and old_index.get("render_key") == key
        if same_render and isinstance(recorded, int) and not isinstance(recorded, bool) \
                and recorded >= args.frames_per_roll:
            film_capacity = recorded
        else:
            film_capacity = max(DEFAULT_FILM_CAPACITY, args.frames_per_roll)
            if same_render:
                capacity_note = (f"note: this archive was rendered by an older version that recorded no film "
                                 f"capacity; assuming {film_capacity} exposures per film (set --film-capacity "
                                 "if your film holds a different number)")
            elif args.frames_per_roll > DEFAULT_FILM_CAPACITY:
                capacity_note = (f"note: --frames-per-roll {args.frames_per_roll} is more than "
                                 f"{DEFAULT_FILM_CAPACITY}; assuming film for {film_capacity} exposures with "
                                 "no spare release (set --film-capacity)")
    try:
        problem = prepare_out_dir(out, key, args.overwrite)
        if problem is None:
            out.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        problem = f"cannot prepare --out-dir {out}: {exc}"
    if problem:
        print(f"error: {problem}", file=sys.stderr)
        return 2
    now = dt.datetime.now().astimezone()
    when_utc = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    when_local = now.strftime("%Y-%m-%d %H:%M %Z")
    total_rolls = len(rolls)
    index = {
        "project": "OpenFilmText",
        "title": args.title,
        "archive_sha256": archive_hash,
        "render_key": key,
        "font": font_name,
        "font_size": args.font_size,
        "color": args.color,
        "frames_per_roll": args.frames_per_roll,
        "film_capacity": film_capacity,
        "total_rolls": total_rolls,
        "created_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "files": [{"file": n, "sha256": sha256_bytes(p.read_bytes())} for p, n in zip(files, names)],
        "rolls": [],
    }

    for roll_no, roll_content in enumerate(rolls, start=1):
        roll_dir = out / f"roll_{roll_no:02d}"
        roll_dir.mkdir(parents=True, exist_ok=True)
        rows = roll_rows(roll_content)
        if not rows:
            rows.append({"file": "(no content)", "frames": "-"})

        cover, cover_lines = render_cover(args.title, roll_no, total_rolls, rows, archive_hash,
                                          args.color, args.font, when_utc, when_local)
        cover_name = "frame_0001.png"
        cover.save(roll_dir / cover_name)
        (roll_dir / "frame_0001.txt").write_text("\n".join(cover_lines) + "\n", encoding="utf-8")
        manifest_frames = [{
            "index": 1,
            "file": cover_name,
            "text_file": "frame_0001.txt",
            "exposure_s": args.exposure_s,
            "label": f"ROLL {roll_no:02d} / {total_rolls:02d} index",
            "sha256": sha256_bytes((roll_dir / cover_name).read_bytes()),
            "sha256_of": "file",
            "kind": "cover",
        }]

        for offset, item in enumerate(roll_content):
            frame_no = offset + 2
            text_hash = sha256_bytes(item["text"].encode("utf-8"))
            header = f"ROLL {roll_no:02d}/{total_rolls:02d} | FR {frame_no:02d}/{args.frames_per_roll:02d} | {item['source']}"
            footer = f"SHA256: {text_hash[:16]}"
            img = render_content(
                item["page"], item["tiles"], font, item["line_h"], item["header_h"], item["footer_h"],
                header, footer, args.color,
            )
            name = f"frame_{frame_no:04d}.png"
            img.save(roll_dir / name)
            text_name = f"frame_{frame_no:04d}.txt"
            (roll_dir / text_name).write_bytes(item["text"].encode("utf-8"))
            manifest_frames.append({
                "index": frame_no,
                "file": name,
                "text_file": text_name,
                "exposure_s": args.exposure_s,
                "label": header,
                "sha256": sha256_bytes((roll_dir / name).read_bytes()),
                "sha256_of": "file",
                "text_sha256": text_hash,
                "source": item["source"],
                "kind": "content",
            })

        manifest = {
            "project": "OpenFilmText",
            "kind": "archive-roll",
            "roll_number": roll_no,
            "total_rolls": total_rolls,
            "title": args.title,
            "mode": args.mode,
            "archive_sha256": archive_hash,
            "frames_per_roll": args.frames_per_roll,
            "film_capacity": film_capacity,
            "frames": manifest_frames,
        }
        (roll_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        index["rolls"].append({
            "roll_number": roll_no,
            "directory": roll_dir.name,
            "manifest": f"{roll_dir.name}/manifest.json",
            "frames": len(manifest_frames),
            "files": rows,
        })

    (out / "archive_index.json").write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")
    print(f"archive: {len(files)} file(s), {len(content)} content frame(s), {total_rolls} roll(s) -> {out}")
    print(f"font: {font_name}")
    print(f"archive sha256: {archive_hash}")
    print(f"film capacity: {film_capacity} exposures per roll ({film_capacity - args.frames_per_roll} spare)")
    if capacity_note:
        print(capacity_note, file=sys.stderr)

    if not args.run_sequencer:
        return 0

    selected = args.roll
    exhausted: list[tuple[int, list[int]]] = []  # (roll, unshot frames) skipped by --resume
    if args.resume and selected is None:
        for roll_no in range(1, total_rolls + 1):
            roll_dir = out / f"roll_{roll_no:02d}"
            status, _done = roll_state(roll_dir, args.mode, args.backend, film_capacity)
            if status == "foreign":
                print(f"error: roll {roll_no:02d} has a sequencer state from different content or "
                      "settings; refusing to resume", file=sys.stderr)
                return 2
            if status == "exhausted":
                missing = roll_missing_frames(roll_dir)
                exhausted.append((roll_no, missing))
                print(f"warning: roll {roll_no:02d} is full (all {film_capacity} releases used); "
                      f"frame(s) {seqmod.format_frames(missing)} were never shot. Skipping it; see "
                      "'Leftover frames' in software/README.md to shoot them on a fresh roll",
                      file=sys.stderr)
                continue
            if status != "complete":
                selected = roll_no
                break
        if selected is None:
            if exhausted:
                print("all rolls finished, but some frames were never shot:", file=sys.stderr)
                print_unshot_summary(out, exhausted, film_capacity)
                return 3
            print("all rolls already completed")
            return 0
    if selected is None:
        selected = 1
    if selected < 1 or selected > total_rolls:
        print(f"error: --roll must be between 1 and {total_rolls}", file=sys.stderr)
        return 2

    roll_dir = out / f"roll_{selected:02d}"
    cmd = [
        sys.executable, str(HERE / "sequencer" / "sequencer.py"),
        "--manifest", str(roll_dir / "manifest.json"),
        "--backend", args.backend,
        "--state-file", str(roll_dir / STATE_NAME),
        "--mode", args.mode,
        "--max-frames", str(film_capacity),
    ]
    if args.time_scale is not None:
        cmd += ["--time-scale", str(args.time_scale)]
    if args.resume and (roll_dir / STATE_NAME).is_file():
        cmd.append("--resume")
    if args.new_state:
        cmd.append("--new-state")
    print("sequencer:", shlex.join(cmd))
    sys.stdout.flush()
    proc = subprocess.run(cmd)
    if exhausted:
        print_unshot_summary(out, exhausted, film_capacity)
    return proc.returncode


def recovery_command(out: Path, roll_no: int, missing: list[int], film_capacity: int | None = None,
                     backend: str = "rpi") -> list[str]:
    """sequencer.py command that shoots exactly the missing frames of a roll on a
    fresh film, with its own new state file. --start-frame when the missing
    frames run to the end of the manifest, otherwise an explicit --frames list."""
    roll_dir = out / f"roll_{roll_no:02d}"
    manifest = roll_dir / "manifest.json"
    cmd = ["python", "software/sequencer/sequencer.py", "--manifest", str(manifest)]
    try:
        indices = sorted(f["index"] for f in json.loads(manifest.read_text(encoding="utf-8"))["frames"])
    except (OSError, ValueError, KeyError, TypeError):
        indices = []
    first = missing[0] if missing else 1
    if indices and missing == [i for i in indices if i >= first]:
        cmd += ["--start-frame", str(first)]
    else:
        cmd += ["--frames", seqmod.format_frames(missing).replace(" ", "")]
    cmd += ["--state-file", str(out / f"leftover_roll_{roll_no:02d}_state.json"), "--new-state",
            "--backend", backend]
    if film_capacity is not None:
        cmd += ["--max-frames", str(film_capacity)]
    return cmd


def print_unshot_summary(out: Path, exhausted: list[tuple[int, list[int]]],
                         film_capacity: int | None = None) -> None:
    print("unshot frames on full rolls (shoot them on a fresh roll of film):", file=sys.stderr)
    for roll_no, missing in exhausted:
        cmd = recovery_command(out, roll_no, missing, film_capacity)
        print(f"  roll {roll_no:02d}: frame(s) {seqmod.format_frames(missing)} -> {shlex.join(cmd)}",
              file=sys.stderr)

if __name__ == "__main__":
    sys.exit(main())
