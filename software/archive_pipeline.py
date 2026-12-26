#!/usr/bin/env python3
"""End-to-end OpenFilmText archival pipeline.

Reads one or more UTF-8 .txt/.md files (or a directory of them), renders
1920x1080 frames, and splits them across rolls. Frame 01 of every roll is a
cover / roll index. Content frames carry a roll/frame header and a SHA-256
footer. Each roll gets manifest.json for sequencer.py --manifest.

SPDX-License-Identifier: MIT
Copyright (c) 2026 Vladimir Rumanko
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import subprocess
import sys
from pathlib import Path

try:
    from PIL import Image, ImageDraw
except ImportError:  # pragma: no cover
    sys.exit("Pillow is required: pip install -r software/requirements.txt")

HERE = Path(__file__).resolve().parent
RENDERER = HERE / "renderer"
if str(RENDERER) not in sys.path:
    sys.path.insert(0, str(RENDERER))

import render_frame as rf  # noqa: E402

CANVAS = (1920, 1080)
ACTIVE_W = 1620
PILLAR = (CANVAS[0] - ACTIVE_W) // 2
COLORS = rf.COLORS
TEXT_SUFFIXES = {".txt", ".md"}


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
    return files


def archive_sha256(files: list[Path]) -> str:
    h = hashlib.sha256()
    for path in files:
        data = path.read_bytes()
        h.update(path.name.encode("utf-8"))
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
    pages = rf.paginate(text, tiles, "word", 4)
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
            draw.text((tile.x0, tile.y0 + i * line_h), ln, font=font, fill=fg)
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
    draw.text((36, 10), rf.fit_label(header_font, header, ACTIVE_W - 72), font=header_font, fill=fg)
    draw.line([28, header_h - 4, ACTIVE_W - 28, header_h - 4], fill=fg, width=1)
    fw = rf.text_width(footer_font, footer)
    draw.text((ACTIVE_W - 36 - fw, 1080 - footer_h + 6), footer, font=footer_font, fill=fg)
    rf.draw_fiducial(draw, 18, 18, 10, fg)
    rf.draw_fiducial(draw, ACTIVE_W - 18, 18, 10, fg)
    rf.draw_fiducial(draw, 18, 1080 - 18, 10, fg)
    rf.draw_fiducial(draw, ACTIVE_W - 18, 1080 - 18, 10, fg)
    return colorize(img, color)


def render_cover(title: str, roll: int, total_rolls: int, rows: list[dict], archive_hash: str,
                 color: str, font_path: str | None, when_utc: str, when_local: str):
    fg = COLORS[color]
    img = Image.new("RGB", CANVAS, (0, 0, 0))
    draw = ImageDraw.Draw(img)
    left = PILLAR + 48
    right = PILLAR + ACTIVE_W - 48
    title_font, _ = rf.load_font(font_path, 54)
    big, _ = rf.load_font(font_path, 40)
    body, _ = rf.load_font(font_path, 28)
    small, _ = rf.load_font(font_path, 24)

    y = 40
    draw.text((left, y), rf.fit_label(title_font, title or "OpenFilmText archive", right - left),
              font=title_font, fill=fg)
    y += 74
    draw.text((left, y), f"ROLL {roll:02d} / {total_rolls:02d}", font=big, fill=fg)
    y += 58
    draw.text((left, y), f"UTC {when_utc}", font=body, fill=fg)
    y += 38
    draw.text((left, y), f"Local {when_local}", font=body, fill=fg)
    y += 38
    draw.text((left, y), "OpenFilmText 35mm", font=body, fill=fg)
    y += 52
    draw.line([left, y, right, y], fill=fg, width=2)
    y += 18
    draw.text((left, y), "Files on this roll", font=big, fill=fg)
    y += 52
    draw.text((left, y), "File", font=body, fill=fg)
    draw.text((left + 780, y), "Frames", font=body, fill=fg)
    y += 40
    for row in rows:
        name = rf.fit_label(body, row["file"], 740)
        draw.text((left, y), name, font=body, fill=fg)
        draw.text((left + 780, y), row["frames"], font=body, fill=fg)
        y += 38
        if y > 820:
            break
    y += 16
    draw.line([left, y, right, y], fill=fg, width=2)
    y += 18
    draw.text((left, y), "Archive SHA-256", font=body, fill=fg)
    y += 38
    draw.text((left, y), archive_hash[:32], font=small, fill=fg)
    y += 32
    draw.text((left, y), archive_hash[32:], font=small, fill=fg)
    y += 48
    notes = [
        "Reading notes:",
        "Frame 01 is this roll index. Content starts at frame 02.",
        "Each content frame footer shows SHA256 of that frame text.",
        "Read with an 8x-10x loupe. Keep the roll label with the film.",
    ]
    for line in notes:
        draw.text((left, y), line, font=small, fill=fg)
        y += 32
    draw.rectangle([PILLAR, 0, PILLAR + ACTIVE_W - 1, 1079], outline=fg, width=1)
    return img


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


def state_complete(roll_dir: Path, expected: int) -> bool:
    state = roll_dir / "sequencer_state.json"
    if not state.is_file():
        return False
    try:
        data = json.loads(state.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return False
    completed = data.get("completed_frames") or []
    return len(completed) >= expected


def parse_args(argv=None):
    p = argparse.ArgumentParser(description="Render an OpenFilmText archive into per-roll frame sets.")
    p.add_argument("inputs", nargs="+", help="UTF-8 .txt/.md files or directories")
    p.add_argument("--title", default="OpenFilmText archive")
    p.add_argument("--out-dir", default="output/archive")
    p.add_argument("--frames-per-roll", type=int, default=36)
    p.add_argument("--color", choices=["white", "green"], default="white")
    p.add_argument("--exposure-s", type=float, default=1.0)
    p.add_argument("--font")
    p.add_argument("--font-size", type=int, default=12)
    p.add_argument("--mode", choices=["dark-shroud", "shutter-timed"], default="dark-shroud")
    p.add_argument("--run-sequencer", action="store_true", help="run sequencer.py for the selected roll")
    p.add_argument("--backend", choices=["dry-run", "rpi", "gpio"], default="dry-run")
    p.add_argument("--roll", type=int, help="roll number to sequence (1-based)")
    p.add_argument("--resume", action="store_true", help="continue the next unfinished roll")
    p.add_argument("--time-scale", type=float, default=0.0)
    return p.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    if args.frames_per_roll < 2 or args.font_size < 1 or args.exposure_s < 0:
        print("error: --frames-per-roll must be >= 2, --font-size >= 1, --exposure-s >= 0", file=sys.stderr)
        return 2
    try:
        files = collect_inputs(args.inputs)
        texts = []
        for path in files:
            texts.append((path, path.read_text(encoding="utf-8")))
    except (ValueError, UnicodeDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    font, font_name = rf.load_font(args.font, args.font_size)
    content: list[dict] = []
    for path, text in texts:
        try:
            _args, tiles, pages, line_h, header_h, footer_h = paginate_file(text, font, args.font_size)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        for page in pages:
            content.append({
                "source": path.name,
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
    out.mkdir(parents=True, exist_ok=True)
    archive_hash = archive_sha256(files)
    now = dt.datetime.now().astimezone()
    when_utc = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    when_local = now.strftime("%Y-%m-%d %H:%M %Z")
    total_rolls = len(rolls)
    index = {
        "project": "OpenFilmText",
        "title": args.title,
        "archive_sha256": archive_hash,
        "font": font_name,
        "color": args.color,
        "frames_per_roll": args.frames_per_roll,
        "total_rolls": total_rolls,
        "created_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "files": [{"file": p.name, "sha256": sha256_bytes(p.read_bytes())} for p in files],
        "rolls": [],
    }

    for roll_no, roll_content in enumerate(rolls, start=1):
        roll_dir = out / f"roll_{roll_no:02d}"
        roll_dir.mkdir(parents=True, exist_ok=True)
        # Frame ranges on this roll, content frames numbered from 02.
        ranges: dict[str, list[int]] = {}
        for offset, item in enumerate(roll_content):
            frame_no = offset + 2
            ranges.setdefault(item["source"], []).append(frame_no)
        rows = []
        for name, nums in ranges.items():
            if nums[0] == nums[-1]:
                span = f"{nums[0]:02d}"
            else:
                span = f"{nums[0]:02d}-{nums[-1]:02d}"
            rows.append({"file": name, "frames": span})
        if not rows:
            rows.append({"file": "(no content)", "frames": "-"})

        cover = render_cover(args.title, roll_no, total_rolls, rows, archive_hash,
                             args.color, args.font, when_utc, when_local)
        cover_name = "frame_0001.png"
        cover.save(roll_dir / cover_name)
        manifest_frames = [{
            "index": 1,
            "file": cover_name,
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
            manifest_frames.append({
                "index": frame_no,
                "file": name,
                "exposure_s": args.exposure_s,
                "label": header,
                "sha256": text_hash,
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

    if not args.run_sequencer:
        return 0

    selected = args.roll
    if args.resume and selected is None:
        selected = None
        for roll_no, roll_content in enumerate(rolls, start=1):
            roll_dir = out / f"roll_{roll_no:02d}"
            expected = 1 + len(roll_content)
            if not state_complete(roll_dir, expected):
                selected = roll_no
                break
        if selected is None:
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
        "--state-file", str(roll_dir / "sequencer_state.json"),
        "--time-scale", str(args.time_scale),
        "--mode", args.mode,
    ]
    if args.resume:
        state = roll_dir / "sequencer_state.json"
        if state.is_file():
            cmd.append("--resume")
    print("sequencer:", " ".join(cmd))
    proc = subprocess.run(cmd)
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
