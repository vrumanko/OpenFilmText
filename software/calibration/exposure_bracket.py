#!/usr/bin/env python3
"""First test roll: exposure bracketing generator for OpenFilmText.

Renders a ready-to-shoot calibration roll of 1920x1080 PNG frames for the
Waveshare 5.5inch HDMI AMOLED (SKU 16103). Each frame carries a large
loupe-readable header with its exposure parameters, a confusable-glyph
matrix, a dense archival text sample, 1 px / 2 px line-pair bars and four
corner focus crosshairs.

Outputs:
  frame_XX.png
  manifest.json      runnable with sequencer.py --manifest
  bracket_sheet.md   loupe note sheet
  bracket_sheet.csv

SPDX-License-Identifier: MIT
Copyright (c) 2026 Vladimir Rumanko / BLUEGEM
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
from pathlib import Path

try:
    from PIL import Image, ImageDraw
except ImportError:  # pragma: no cover
    sys.exit("Pillow is required: pip install -r software/requirements.txt")

HERE = Path(__file__).resolve().parent
RENDERER = HERE.parent / "renderer"
if str(RENDERER) not in sys.path:
    sys.path.insert(0, str(RENDERER))

from render_frame import draw_text, load_font, text_width  # noqa: E402

CANVAS = (1920, 1080)
ACTIVE_W = 1620
ACTIVE_H = 1080
PILLAR = (CANVAS[0] - ACTIVE_W) // 2  # 150
COLORS = {"white": (255, 255, 255), "green": (0, 255, 0)}

CONFUSABLES = "0O0O  1lI|  5S5S  8B8B  rn/m  cl/d"
ARCHIVE_SAMPLE = (
    "OpenFilmText archival sample. The quick brown fox jumps over the lazy dog. "
    "0123456789 ABCDEFGHIJKLMNOPQRSTUVWXYZ abcdefghijklmnopqrstuvwxyz. "
    "Prilis zlutoucky kun upel dabelske ody. Film frame checksum and page index "
    "must remain legible after development and under an 8x-10x loupe."
)


def parse_list(value: str) -> list[str]:
    return [part.strip() for part in value.split(",") if part.strip()]


def ev_ladder(start_s: float, end_s: float, step: str) -> list[float]:
    """Geometric exposure ladder from start_s to end_s in 1/2 or 1/3 EV steps."""
    if not (math.isfinite(start_s) and math.isfinite(end_s)):
        raise ValueError("exposure range must be finite numbers")
    if start_s <= 0 or end_s <= 0 or end_s < start_s:
        raise ValueError("exposure range must be positive and end >= start")
    if end_s > 3600:
        raise ValueError("--exposure-max must be <= 3600 s")
    if start_s < 0.001:
        raise ValueError("--exposure-min must be >= 0.001 s (the sequencer times exposures in whole "
                         "milliseconds)")
    if step == "1/2":
        ratio = math.sqrt(2.0)
    elif step == "1/3":
        ratio = 2.0 ** (1.0 / 3.0)
    else:
        raise ValueError("EV step must be 1/2 or 1/3")
    values = [start_s]
    current = start_s
    # Guard against floating point drift just below the end value.
    while current * ratio < end_s * 1.0001:
        current *= ratio
        if current > end_s * 1.0001:
            break
        values.append(current)
    if abs(values[-1] - end_s) / end_s > 0.02:
        values.append(end_s)
    else:
        values[-1] = end_s
    return values


def format_exposure(seconds: float) -> str:
    if seconds >= 1:
        text = f"{seconds:.2f}".rstrip("0").rstrip(".")
        return f"{text}s" if "." in f"{seconds:.2f}" else f"{seconds:.2f}s"
    return f"{seconds:.3f}s"


def ev_steps(exposures: list[float]) -> list[float]:
    """EV difference between consecutive exposures, rounded to 0.01 EV."""
    return [round(math.log2(b / a), 2) for a, b in zip(exposures, exposures[1:]) if a > 0 and b > 0]


def select_exposures(exposures: list[float], frames: int, groups: int) -> list[float]:
    """Exposures used for every colour/font-size group so the plan fits the roll.

    Every group gets the same exposures, so white and green (and every font
    size) can be compared frame for frame. When the full ladder does not fit,
    it is thinned evenly (always keeping both ends).
    """
    if groups * len(exposures) <= frames:
        return list(exposures)
    per = frames // groups
    if per < 1:
        raise ValueError(f"{frames} frame(s) cannot hold {groups} colour/font-size combinations; "
                         "use fewer --colors/--font-sizes or more --frames")
    if per == 1:
        return [exposures[len(exposures) // 2]]
    idx = sorted({round(i * (len(exposures) - 1) / (per - 1)) for i in range(per)})
    return [exposures[i] for i in idx]


def build_plan(frames: int, colors: list[str], font_sizes: list[int],
               exposures: list[float]) -> list[dict]:
    if not colors or not font_sizes or not exposures:
        raise ValueError("no colour, font size or exposure combinations")
    chosen = select_exposures(exposures, frames, len(colors) * len(font_sizes))
    plan = []
    i = 0
    for color in colors:
        for size in font_sizes:
            for exp in chosen:
                i += 1
                plan.append({"index": i, "color": color, "font_size": size, "exposure_s": round(exp, 4)})
    return plan


def draw_crosshair(draw, cx: int, cy: int, arm: int, color, width: int = 2) -> None:
    draw.line([cx - arm, cy, cx + arm, cy], fill=color, width=width)
    draw.line([cx, cy - arm, cx, cy + arm], fill=color, width=width)
    draw.rectangle([cx - arm, cy - arm, cx + arm, cy + arm], outline=color, width=1)


def draw_line_pairs(draw, x: int, y: int, color, vertical: bool, pitch: int, count: int, length: int) -> int:
    """Draw count bars of the given pitch (bar width == gap). Returns extent."""
    for i in range(count):
        offset = i * pitch * 2
        if vertical:
            draw.rectangle([x + offset, y, x + offset + pitch - 1, y + length], fill=color)
        else:
            draw.rectangle([x, y + offset, x + length, y + offset + pitch - 1], fill=color)
    return count * pitch * 2


def fit_text(draw, text: str, font, max_w: float) -> str:
    if text_width(font, text) <= max_w:
        return text
    while text and text_width(font, text + "...") > max_w:
        text = text[:-1]
    return text + "..." if text else ""


def render_bracket_frame(item: dict, total: int, aperture: str, film_stock: str, font_path: str | None):
    color_name = item["color"]
    fg = COLORS[color_name]
    img = Image.new("RGB", CANVAS, (0, 0, 0))
    draw = ImageDraw.Draw(img)
    left = PILLAR + 70
    right = PILLAR + ACTIVE_W - 70
    max_w = right - left

    header_font, font_name = load_font(font_path, 32)
    body_font, _ = load_font(font_path, item["font_size"])
    label_font, _ = load_font(font_path, 22)
    small_font, _ = load_font(font_path, 18)

    header = (
        f"FRAME {item['index']:02d}/{total:02d} | EXP {format_exposure(item['exposure_s'])} | "
        f"{color_name.upper()} | FONT {item['font_size']}px | {aperture} | {film_stock}"
    )
    header_size = 32
    while header_size > 18 and text_width(header_font, header) > max_w:
        header_size -= 1
        header_font, font_name = load_font(font_path, header_size)
    if text_width(header_font, header) > max_w:
        raise ValueError("frame header does not fit the active area; shorten --film-stock/--aperture")
    draw_text(draw, (left, 30), header, header_font, fill=fg)
    draw.line([left, 86, right, 86], fill=fg, width=2)

    # Confusable glyph matrix, repeated at the frame font size and at +2 / +4 px.
    y = 104
    draw_text(draw, (left, y), "CONFUSABLE GLYPHS", label_font, fill=fg)
    y += 32
    for size in (item["font_size"], item["font_size"] + 2, item["font_size"] + 4):
        glyph_font, _ = load_font(font_path, size)
        line = f"{size:>2}px  " + "   ".join([CONFUSABLES] * 3)
        draw_text(draw, (left, y), fit_text(draw, line, glyph_font, max_w), glyph_font, fill=fg)
        y += size + 14

    y += 8
    draw.line([left, y, right, y], fill=fg, width=1)
    y += 12
    draw_text(draw, (left, y), "ARCHIVAL TEXT SAMPLE", label_font, fill=fg)
    y += 32

    # Dense sample wrapped to the active width at the frame font size.
    sample_font, _ = load_font(font_path, item["font_size"])
    words = (ARCHIVE_SAMPLE + " ") * 6
    lines: list[str] = []
    current = ""
    for word in words.split():
        candidate = word if not current else current + " " + word
        if text_width(sample_font, candidate) <= max_w:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
        if len(lines) >= 8:
            break
    if current and len(lines) < 8:
        lines.append(current)
    line_h = item["font_size"] + 6
    for line in lines[:8]:
        draw_text(draw, (left, y), line, sample_font, fill=fg)
        y += line_h

    y += 10
    draw.line([left, y, right, y], fill=fg, width=1)
    y += 14
    draw_text(draw, (left, y), "LINE PAIRS  1 px / 2 px", label_font, fill=fg)
    y += 34

    # Horizontal and vertical 1 px and 2 px line pairs.
    draw_text(draw, (left, y), "H 1px", small_font, fill=fg)
    draw_line_pairs(draw, left + 80, y, fg, vertical=False, pitch=1, count=18, length=280)
    draw_text(draw, (left + 400, y), "H 2px", small_font, fill=fg)
    draw_line_pairs(draw, left + 480, y, fg, vertical=False, pitch=2, count=14, length=280)

    vy = y + 70
    draw_text(draw, (left, vy), "V 1px", small_font, fill=fg)
    draw_line_pairs(draw, left + 80, vy, fg, vertical=True, pitch=1, count=22, length=90)
    draw_text(draw, (left + 400, vy), "V 2px", small_font, fill=fg)
    draw_line_pairs(draw, left + 480, vy, fg, vertical=True, pitch=2, count=16, length=90)

    # Corner focus crosshairs inside the active 3:2 area.
    inset = 28
    arm = 22
    corners = [
        (PILLAR + inset, inset),
        (PILLAR + ACTIVE_W - inset, inset),
        (PILLAR + inset, ACTIVE_H - inset),
        (PILLAR + ACTIVE_W - inset, ACTIVE_H - inset),
    ]
    for cx, cy in corners:
        draw_crosshair(draw, cx, cy, arm, fg, width=2)

    # Thin active-area border, useful for alignment, kept away from the header.
    draw.rectangle([PILLAR, 0, PILLAR + ACTIVE_W - 1, ACTIVE_H - 1], outline=fg, width=1)
    return img, font_name


def write_sheet(out: Path, plan: list[dict], aperture: str, film_stock: str, ev_step: str,
                step_note: str | None = None) -> None:
    md = [
        "# OpenFilmText exposure bracket sheet",
        "",
        f"- Film stock: {film_stock}",
        f"- Aperture: {aperture}",
        f"- EV step: {step_note or ev_step}",
        f"- Frames: {len(plan)}",
        "",
        "After development, inspect each frame with an 8x-10x loupe and note legibility.",
        "",
        "| Frame | Exposure | Colour | Font | Aperture | Film | Loupe notes |",
        "|---|---|---|---|---|---|---|",
    ]
    rows = []
    for item in plan:
        exp = format_exposure(item["exposure_s"])
        md.append(
            f"| {item['index']:02d} | {exp} | {item['color']} | {item['font_size']} px | "
            f"{aperture} | {film_stock} | |"
        )
        rows.append({
            "frame": item["index"],
            "exposure_s": item["exposure_s"],
            "color": item["color"],
            "font_size": item["font_size"],
            "aperture": aperture,
            "film_stock": film_stock,
            "loupe_notes": "",
        })
    (out / "bracket_sheet.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    with (out / "bracket_sheet.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def parse_args(argv=None):
    p = argparse.ArgumentParser(description="Generate an OpenFilmText exposure-bracketing test roll.")
    p.add_argument("--output", "-o", default="output/bracket", help="output directory")
    p.add_argument("--frames", type=int, default=36,
                   help="roll capacity (default: 36). The defaults use exactly 36 frames: "
                        "2 colours x 2 font sizes x 9 exposures 0.25-4 s in 1/2 EV steps")
    p.add_argument("--film-stock", default="Adox CMS 20 II", help="film stock label stamped on each frame")
    p.add_argument("--aperture", default="f/5.6", help="aperture label stamped on each frame")
    p.add_argument("--ev-step", choices=["1/2", "1/3"], default="1/2", help="exposure ladder step (default: 1/2)")
    p.add_argument("--exposure-min", type=float, default=0.25, help="shortest exposure in seconds")
    p.add_argument("--exposure-max", type=float, default=4.0, help="longest exposure in seconds")
    p.add_argument("--colors", default="white,green", help="comma-separated colours: white,green")
    p.add_argument("--font-sizes", default="10,12", help="comma-separated font sizes in pixels")
    p.add_argument("--font", help="path to a monospace TTF/OTF font")
    p.add_argument("--mode", choices=["dark-shroud", "shutter-timed"], default="dark-shroud",
                   help="exposure mode written into manifest.json")
    return p.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    if args.frames < 1:
        print("error: --frames must be >= 1", file=sys.stderr)
        return 2
    colors = parse_list(args.colors)
    if not colors or any(c not in COLORS for c in colors):
        print("error: --colors must be a comma-separated list of white and/or green", file=sys.stderr)
        return 2
    try:
        font_sizes = [int(v) for v in parse_list(args.font_sizes)]
    except ValueError:
        print("error: --font-sizes must be comma-separated integers", file=sys.stderr)
        return 2
    if not font_sizes or any(v < 6 for v in font_sizes):
        print("error: --font-sizes must be >= 6", file=sys.stderr)
        return 2
    if len(args.film_stock) > 60 or len(args.aperture) > 20:
        print("error: --film-stock must be <= 60 and --aperture <= 20 characters", file=sys.stderr)
        return 2
    try:
        ladder = ev_ladder(args.exposure_min, args.exposure_max, args.ev_step)
        plan = build_plan(args.frames, colors, font_sizes, ladder)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    used = sorted({item["exposure_s"] for item in plan})
    groups = len(colors) * len(font_sizes)
    step_note = None
    if len(used) < len(ladder):
        steps = ev_steps(used)
        if steps:
            thinned = (f"{len(used)} exposures with actual steps "
                       f"{', '.join(f'{s:g}' for s in steps)} EV")
        else:
            thinned = f"a single exposure of {used[0]:g} s per combination (no EV steps)"
        step_note = (f"{args.ev_step} EV requested, but the {len(ladder)}-step ladder x {groups} "
                     f"colour/font-size combination(s) needs {len(ladder) * groups} frames; thinned to "
                     + thinned)
        print(f"warning: {step_note}", file=sys.stderr)
    if len(plan) < args.frames:
        print(f"note: {len(plan)} of {args.frames} frames used (every combination once)", file=sys.stderr)

    out = Path(args.output)
    if out.exists() and not out.is_dir():
        print(f"error: --output {out} exists and is not a directory", file=sys.stderr)
        return 2
    try:
        out.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        print(f"error: cannot create --output {out}: {exc}", file=sys.stderr)
        return 2
    manifest_frames = []
    font_name = ""
    for item in plan:
        try:
            img, font_name = render_bracket_frame(item, len(plan), args.aperture, args.film_stock, args.font)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        name = f"frame_{item['index']:04d}.png"
        path = out / name
        img.save(path)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        label = (
            f"FRAME {item['index']:02d}/{len(plan):02d} | EXP {format_exposure(item['exposure_s'])} | "
            f"{item['color'].upper()} | FONT {item['font_size']}px | {args.aperture} | {args.film_stock}"
        )
        manifest_frames.append({
            "index": item["index"],
            "file": name,
            "exposure_s": item["exposure_s"],
            "label": label,
            "sha256": digest,
            "sha256_of": "file",
            "color": item["color"],
            "font_size": item["font_size"],
        })

    manifest = {
        "project": "OpenFilmText",
        "kind": "exposure-bracket",
        "roll_number": 1,
        "total_rolls": 1,
        "title": f"Exposure bracket {args.film_stock} {args.aperture}",
        "mode": args.mode,
        "film_stock": args.film_stock,
        "aperture": args.aperture,
        "ev_step": args.ev_step,
        "ev_steps_actual": ev_steps(used),
        "font": font_name,
        "frames": manifest_frames,
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    write_sheet(out, plan, args.aperture, args.film_stock, args.ev_step, step_note)
    print(f"bracket frames: {len(plan)} -> {out}")
    print(f"font: {font_name}")
    print(f"manifest: {out / 'manifest.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
