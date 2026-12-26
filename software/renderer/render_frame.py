#!/usr/bin/env python3
"""OpenFilmText frame renderer.

Reads a UTF-8 text file and paginates it into film-frame images for a flat
grid of OLED modules. Each output PNG is one 35 mm frame composed of
``--cols`` x ``--rows`` tiles.

Layout of one frame (composite image)::

    +--------------------------------------------------+
    | +      FRAME 0001/0012 | my title              + |  <- header band (top row)
    |                                                  |
    |   text laid out per tile, never crossing the     |
    |   gaps between OLED modules                      |
    |                                                  |
    | +   OFT | chars:01234 | sha256:81c0e2af        + |  <- footer band (bottom row)
    +--------------------------------------------------+

    "+" = corner alignment fiducials (crosshair in a box)

Text is laid out independently inside each tile (with a margin), so no
character is split across the physical gap between two OLED modules.
Tiles are filled in reading order: left to right, top to bottom.

SPDX-License-Identifier: MIT
Copyright (c) 2026 Vladimir Rumanko
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from dataclasses import dataclass
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:  # pragma: no cover
    sys.exit("Pillow is required: pip install -r software/requirements.txt")

# Common monospace fonts on Linux, macOS and Windows, tried in order.
FALLBACK_FONTS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
    "/usr/share/fonts/truetype/liberation2/LiberationMono-Regular.ttf",
    "/usr/share/fonts/TTF/DejaVuSansMono.ttf",
    "/Library/Fonts/DejaVuSansMono.ttf",
    "/System/Library/Fonts/Menlo.ttc",
    "/System/Library/Fonts/Monaco.ttf",
    "C:\\Windows\\Fonts\\consola.ttf",
    "DejaVuSansMono.ttf",
]


def load_font(path: str | None, size: int):
    """Load a TTF font; fall back to a system monospace font or Pillow's default.

    Returns (font, description).
    """
    candidates: list[str] = []
    if path:
        if Path(path).is_file():
            candidates.append(path)
        else:
            print(f"warning: font '{path}' not found; falling back to a system monospace font",
                  file=sys.stderr)
    candidates.extend(FALLBACK_FONTS)
    for cand in candidates:
        try:
            return ImageFont.truetype(cand, size), cand
        except (OSError, ValueError):
            continue
    try:
        font = ImageFont.load_default(size=size)  # Pillow >= 10.1
    except TypeError:  # older Pillow
        font = ImageFont.load_default()
    print("warning: no TrueType monospace font found; using Pillow default font", file=sys.stderr)
    return font, "Pillow default"


def text_width(font, s: str) -> float:
    if hasattr(font, "getlength"):
        return float(font.getlength(s))
    box = font.getbbox(s)
    return float(box[2] - box[0])


def cell_metrics(font, line_spacing: float) -> tuple[float, int]:
    """Return (character advance width, line height in pixels)."""
    char_w = max(text_width(font, c) for c in "M0Wi")
    if char_w <= 0:
        char_w = 6.0
    try:
        ascent, descent = font.getmetrics()
        line_h = ascent + descent
    except AttributeError:
        box = font.getbbox("Mg")
        line_h = box[3] - box[1]
    return char_w, max(1, int(round(line_h * line_spacing)))


@dataclass
class TileArea:
    """Text area of one tile, in composite-image coordinates."""
    row: int
    col: int
    x0: int
    y0: int
    cols: int  # characters per line
    rows: int  # text lines


def wrap_paragraph(para: str, width: int, mode: str) -> list[str]:
    """Wrap a single paragraph (no newlines, tabs already expanded)."""
    if para == "":
        return [""]
    if mode == "none":
        return [para]
    if mode == "char":
        return [para[i:i + width] for i in range(0, len(para), width)]
    lines: list[str] = []
    current = ""
    for word in para.split(" "):
        candidate = word if current == "" else current + " " + word
        if len(candidate) <= width:
            current = candidate
            continue
        if current:
            lines.append(current)
        while len(word) > width:  # hard-break very long words
            lines.append(word[:width])
            word = word[width:]
        current = word
    lines.append(current)
    return lines


def build_tiles(args, char_w: float, line_h: int, header_h: int, footer_h: int) -> list[TileArea]:
    tiles: list[TileArea] = []
    for r in range(args.rows):
        for c in range(args.cols):
            tx = c * args.tile_w
            ty = r * args.tile_h
            top = args.margin + (header_h if r == 0 else 0)
            bottom = args.tile_h - args.margin - (footer_h if r == args.rows - 1 else 0)
            avail_w = args.tile_w - 2 * args.margin
            cols = int(avail_w // char_w)
            rows = int((bottom - top) // line_h)
            if cols < 1 or rows < 1:
                raise ValueError(
                    f"tile row {r}, col {c} has no room for text (chars/line={cols}, lines={rows}); "
                    "reduce --font-size/--margin or increase --tile-w/--tile-h")
            tiles.append(TileArea(r, c, tx + args.margin, ty + top, cols, rows))
    return tiles


def paginate(text: str, tiles: list[TileArea], wrap: str, tab_size: int) -> list[list[list[str]]]:
    """Distribute text into pages. Each page is a list (one per tile) of lines."""
    text = text.replace("\r\n", "\n").replace("\r", "\n").expandtabs(tab_size)
    paragraphs = text.split("\n")
    if paragraphs and paragraphs[-1] == "" and len(paragraphs) > 1:
        paragraphs.pop()  # trailing newline does not start a new empty line

    pages: list[list[list[str]]] = []
    p_idx = 0
    pending: list[str] = []  # wrapped lines of current paragraph not yet placed
    pending_para: str | None = None

    while True:
        page: list[list[str]] = []
        done = False
        for tile in tiles:
            tile_lines: list[str] = []
            # Re-wrap the remainder of a paragraph if this tile has a different width.
            if pending and pending_para is not None:
                if wrap == "word":
                    rest = " ".join(pending)
                elif wrap == "char":
                    rest = "".join(pending)
                else:
                    rest = pending[0]
                pending = wrap_paragraph(rest, tile.cols, wrap)
            while len(tile_lines) < tile.rows:
                if not pending:
                    if p_idx >= len(paragraphs):
                        done = True
                        break
                    pending_para = paragraphs[p_idx]
                    pending = wrap_paragraph(pending_para, tile.cols, wrap)
                    p_idx += 1
                    continue
                tile_lines.append(pending.pop(0))
            page.append(tile_lines)
            if done:
                break
        while len(page) < len(tiles):
            page.append([])
        pages.append(page)
        if done:
            break
    return pages


def draw_fiducial(draw, cx: int, cy: int, size: int, color: int) -> None:
    half = max(2, size // 2)
    draw.rectangle([cx - half, cy - half, cx + half, cy + half], outline=color)
    draw.line([cx - half - 2, cy, cx + half + 2, cy], fill=color)
    draw.line([cx, cy - half - 2, cx, cy + half + 2], fill=color)


def fit_label(font, text: str, max_w: float) -> str:
    if text_width(font, text) <= max_w:
        return text
    while text and text_width(font, text + "...") > max_w:
        text = text[:-1]
    return (text + "...") if text else ""


def render_page(args, page, tiles, font, frame_no: int, total: int, doc_hash: str,
                line_h: int, header_h: int, footer_h: int):
    W = args.cols * args.tile_w
    H = args.rows * args.tile_h
    img = Image.new("L", (W, H), 0)
    draw = ImageDraw.Draw(img)
    fg = 255

    if args.tile_borders:
        for c in range(1, args.cols):
            draw.line([c * args.tile_w, 0, c * args.tile_w, H - 1], fill=80)
        for r in range(1, args.rows):
            draw.line([0, r * args.tile_h, W - 1, r * args.tile_h], fill=80)

    chars = 0
    content_parts: list[str] = []
    for tile, lines in zip(tiles, page):
        for i, ln in enumerate(lines):
            draw.text((tile.x0, tile.y0 + i * line_h), ln, font=font, fill=fg)
            chars += len(ln)
        content_parts.append("\n".join(lines))

    fid = max(4, min(12, header_h - 4))
    hx0 = args.margin + fid + 6
    hx1 = W - args.margin - fid - 6

    header = f"FRAME {frame_no:04d}/{total:04d}"
    if args.title:
        header += f" | {args.title}"
    hy = max(0, (header_h - line_h) // 2)
    draw.text((hx0, hy), fit_label(font, header, hx1 - hx0), font=font, fill=fg)

    footer = f"OFT | chars:{chars:05d}"
    if args.checksum:
        frame_hash = hashlib.sha256("\n".join(content_parts).encode("utf-8")).hexdigest()[:8]
        footer += f" | sha256:{frame_hash} | doc:{doc_hash[:8]}"
    footer = fit_label(font, footer, hx1 - hx0)
    fy = H - footer_h + max(0, (footer_h - line_h) // 2)
    draw.text((hx1 - text_width(font, footer), fy), footer, font=font, fill=fg)

    if not args.no_fiducials:
        ox = args.margin + fid // 2 + 1
        top_cy = header_h // 2
        bot_cy = H - footer_h // 2
        for cx, cy in ((ox, top_cy), (W - ox, top_cy), (ox, bot_cy), (W - ox, bot_cy)):
            draw_fiducial(draw, int(cx), int(cy), int(fid), fg)
    return img, chars


def parse_args(argv=None):
    p = argparse.ArgumentParser(
        description="Render a UTF-8 text file into OpenFilmText film-frame PNGs for an OLED grid.")
    p.add_argument("input", help="input text file (UTF-8)")
    p.add_argument("-o", "--output", default="output/frames", help="output directory (default: output/frames)")
    p.add_argument("--cols", type=int, default=2, help="OLED tiles horizontally (default: 2)")
    p.add_argument("--rows", type=int, default=3, help="OLED tiles vertically (default: 3)")
    p.add_argument("--tile-w", type=int, default=256, help="tile width in pixels (default: 256)")
    p.add_argument("--tile-h", type=int, default=256, help="tile height in pixels (default: 256)")
    p.add_argument("--font-size", type=int, default=12, help="text font size in pixels (default: 12)")
    p.add_argument("--font", help="path to a monospace TTF/OTF font")
    p.add_argument("--margin", type=int, default=6, help="margin inside each tile in pixels (default: 6)")
    p.add_argument("--line-spacing", type=float, default=1.0, help="line spacing factor (default: 1.0)")
    p.add_argument("--wrap", choices=["word", "char", "none"], default="word",
                   help="line wrapping mode (default: word; 'none' keeps lines and clips overflow)")
    p.add_argument("--tab-size", type=int, default=4, help="spaces per tab (default: 4)")
    p.add_argument("--title", default="", help="optional title shown in the frame header")
    p.add_argument("--checksum", action="store_true",
                   help="add short SHA-256 checksums (frame content and document) to the footer")
    p.add_argument("--no-fiducials", action="store_true", help="do not draw corner alignment fiducials")
    p.add_argument("--tile-borders", action="store_true",
                   help="draw faint lines at tile boundaries (alignment aid)")
    p.add_argument("--tiles", action="store_true", help="also write per-tile PNGs (one per OLED module)")
    p.add_argument("--invert", action="store_true",
                   help="render black text on white instead of white on black")
    p.add_argument("--max-frames", type=int, default=0, help="stop after this many frames (0 = no limit)")
    return p.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    for name in ("cols", "rows", "tile_w", "tile_h", "font_size"):
        if getattr(args, name) < 1:
            print(f"error: --{name.replace('_', '-')} must be >= 1", file=sys.stderr)
            return 2
    if args.margin < 0 or args.line_spacing <= 0:
        print("error: --margin must be >= 0 and --line-spacing > 0", file=sys.stderr)
        return 2

    src = Path(args.input)
    try:
        text = src.read_text(encoding="utf-8")
    except FileNotFoundError:
        print(f"error: input file not found: {src}", file=sys.stderr)
        return 2
    except UnicodeDecodeError as exc:
        print(f"error: input is not valid UTF-8: {exc}", file=sys.stderr)
        return 2

    doc_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()
    font, font_name = load_font(args.font, args.font_size)
    _, line_h = cell_metrics(font, args.line_spacing)
    char_w, _ = cell_metrics(font, args.line_spacing)

    header_h = line_h + 4
    footer_h = line_h + 4

    try:
        tiles = build_tiles(args, char_w, line_h, header_h, footer_h)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    pages = paginate(text, tiles, args.wrap, args.tab_size)
    if args.max_frames and len(pages) > args.max_frames:
        print(f"warning: text needs {len(pages)} frames; limiting to {args.max_frames}", file=sys.stderr)
        pages = pages[:args.max_frames]

    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    total = len(pages)
    capacity = sum(t.cols * t.rows for t in tiles)
    chars_total = 0

    for n, page in enumerate(pages, start=1):
        img, chars = render_page(args, page, tiles, font, n, total, doc_hash, line_h, header_h, footer_h)
        chars_total += chars
        if args.invert:
            img = Image.eval(img, lambda v: 255 - v)
        img.save(out / f"frame_{n:04d}.png")
        if args.tiles:
            tile_dir = out / "tiles"
            tile_dir.mkdir(exist_ok=True)
            for t in tiles:
                box = (t.col * args.tile_w, t.row * args.tile_h,
                       (t.col + 1) * args.tile_w, (t.row + 1) * args.tile_h)
                img.crop(box).save(tile_dir / f"frame_{n:04d}_tile_r{t.row}c{t.col}.png")

    print(f"font: {font_name}")
    print(f"composite: {args.cols * args.tile_w}x{args.rows * args.tile_h} px, "
          f"grid {args.cols}x{args.rows} tiles of {args.tile_w}x{args.tile_h} px")
    print("tile capacities (chars/line x lines): "
          + ", ".join(f"r{t.row}c{t.col}={t.cols}x{t.rows}" for t in tiles))
    print(f"capacity: {capacity} characters per frame (before line-break losses)")
    print(f"frames written: {total} ({chars_total} characters placed) -> {out}")
    print(f"document sha256: {doc_hash}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
