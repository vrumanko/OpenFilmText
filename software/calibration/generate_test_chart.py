#!/usr/bin/env python3
"""OpenFilmText focus and resolution calibration chart generator.

By default the chart is generated for the Waveshare 5.5" HDMI AMOLED
(SKU 16103): a 1920x1080 canvas with the chart drawn inside a centred
1620x1080 (3:2) active area, framed by a 3:2 border, and black pillarboxes
(150 px) on the left and right so it can be shown 1:1 fullscreen over HDMI.
Use ``--preset spi-2x3`` or explicit ``--width/--height`` for other sizes.

Generates a high-contrast PNG containing:

* an alignment border and centre cross,
* corner crosshairs (for checking corner focus and tilt),
* line-pair bar groups (vertical and horizontal) with decreasing pitch,
* a micro-text size ladder with easily confused characters,
* a checkerboard / Siemens-style radial star for astigmatism checks,
* labels identifying each element.

The chart is displayed on the OLED grid and photographed onto film; the
smallest resolved line-pair group and the smallest legible text size are
read from the developed negative with a loupe or scanner.

SPDX-License-Identifier: MIT
Copyright (c) 2026 Vladimir Rumanko
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:  # pragma: no cover
    sys.exit("Pillow is required: pip install -r software/requirements.txt")

FALLBACK_FONTS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
    "/Library/Fonts/DejaVuSansMono.ttf",
    "/System/Library/Fonts/Menlo.ttc",
    "C:\\Windows\\Fonts\\consola.ttf",
    "DejaVuSansMono.ttf",
]


_FONT_WARNED = False


def load_font(path: str | None, size: int):
    global _FONT_WARNED
    candidates = ([path] if path and Path(path).is_file() else []) + FALLBACK_FONTS
    if path and not Path(path).is_file() and not _FONT_WARNED:
        print(f"warning: font '{path}' not found; using fallback", file=sys.stderr)
        _FONT_WARNED = True
    for cand in candidates:
        try:
            return ImageFont.truetype(cand, max(1, size))
        except (OSError, ValueError):
            continue
    try:
        return ImageFont.load_default(size=max(1, size))
    except TypeError:
        return ImageFont.load_default()


def draw_crosshair(d, cx, cy, size, color, width=1):
    d.line([cx - size, cy, cx + size, cy], fill=color, width=width)
    d.line([cx, cy - size, cx, cy + size], fill=color, width=width)
    r = max(2, size // 2)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color, width=width)


def draw_line_pairs(d, x, y, w, h, pitches, color, horizontal_bars=False, font=None, label_color=255):
    """Draw groups of bars. ``pitches`` are bar widths in pixels (1 px bar + 1 px gap = 1 lp).

    Returns the x position after the last group.
    """
    gap_between = max(4, w // 40)
    for p in pitches:
        group_w = p * 9  # 5 bars + 4 gaps
        if horizontal_bars:
            group_h = p * 9
            yy = y
            for i in range(5):
                d.rectangle([x, yy, x + w - 1, yy + p - 1], fill=color)
                yy += 2 * p
            if font:
                d.text((x, y + group_h + 2), f"{p}px", font=font, fill=label_color)
            y += group_h + (font.size + 4 if hasattr(font, "size") else 12)
        else:
            xx = x
            for i in range(5):
                d.rectangle([xx, y, xx + p - 1, y + h - 1], fill=color)
                xx += 2 * p
            if font:
                d.text((x, y + h + 2), f"{p}px", font=font, fill=label_color)
            x += group_w + gap_between
    return y if horizontal_bars else x


def draw_star(d, cx, cy, radius, spokes, color):
    for i in range(spokes):
        a0 = 2 * math.pi * i / spokes
        a1 = 2 * math.pi * (i + 0.5) / spokes
        d.polygon([(cx, cy),
                   (cx + radius * math.cos(a0), cy + radius * math.sin(a0)),
                   (cx + radius * math.cos(a1), cy + radius * math.sin(a1))], fill=color)


def generate(args) -> Image.Image:
    W, H = args.width, args.height
    img = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(img)
    fg = 255
    base = max(8, min(W, H) // 48)
    label_font = load_font(args.font, base)

    # Alignment border (double line) and centre cross
    b = max(2, min(W, H) // 200)
    d.rectangle([0, 0, W - 1, H - 1], outline=fg, width=b)
    inset = b + max(3, min(W, H) // 100)
    d.rectangle([inset, inset, W - 1 - inset, H - 1 - inset], outline=fg, width=1)
    cx, cy = W // 2, H // 2
    tick = max(6, min(W, H) // 30)
    d.line([cx, inset, cx, inset + tick], fill=fg)
    d.line([cx, H - inset - tick, cx, H - inset], fill=fg)
    d.line([inset, cy, inset + tick, cy], fill=fg)
    d.line([W - inset - tick, cy, W - inset, cy], fill=fg)

    # Corner crosshairs
    m = inset + tick + max(4, min(W, H) // 60)
    ch = max(6, min(W, H) // 25)
    for x, y in ((m, m), (W - m, m), (m, H - m), (W - m, H - m)):
        draw_crosshair(d, x, y, ch, fg)

    # Title
    title = "OpenFilmText CALIBRATION"
    d.text((cx, m), title, font=label_font, fill=fg, anchor="mm")
    d.text((cx, m + base + 4), f"{W}x{H}px", font=load_font(args.font, max(6, base * 2 // 3)),
           fill=fg, anchor="mm")

    pitches = [int(p) for p in args.pitches.split(",") if p.strip()]
    small = load_font(args.font, max(6, base * 2 // 3))

    # Vertical line-pair groups (measure horizontal resolution)
    y = m + ch + base * 2
    d.text((m, y), "V line pairs (bar width px)", font=small, fill=fg)
    y += base + 2
    bar_h = max(12, H // 14)
    draw_line_pairs(d, m, y, W, bar_h, pitches, fg, horizontal_bars=False, font=small)
    y += bar_h + base + 6

    # Horizontal line-pair groups (measure vertical resolution), left side
    d.text((m, y), "H line pairs", font=small, fill=fg)
    y_h = y + base + 2
    group_w = max(20, W // 8)
    yy = y_h
    for p in pitches:
        gh = p * 9
        if yy + gh > H - m - ch:
            break
        for i in range(5):
            d.rectangle([m, yy + i * 2 * p, m + group_w, yy + i * 2 * p + p - 1], fill=fg)
        d.text((m + group_w + 4, yy), f"{p}px", font=small, fill=fg)
        yy += gh + max(4, base // 2)

    # Micro-text ladder, right of the horizontal groups
    tx = m + group_w + max(30, W // 10)
    ty = y
    d.text((tx, ty), "Micro-text ladder", font=small, fill=fg)
    ty += base + 2
    sizes = [int(s) for s in args.text_sizes.split(",") if s.strip()]
    sample = "0O1lI5S8B rn m ;: e a g OpenFilmText 0123456789"
    max_x = W - inset - 2
    for s in sizes:
        f = load_font(args.font, s)
        if ty + s + 2 > H - m:
            break
        line = f"{s:>2} {sample}"
        # Clip the sample so the ladder never runs past the alignment border.
        while line and d.textlength(line, font=f) > max_x - tx:
            line = line[:-1]
        d.text((tx, ty), line, font=f, fill=fg)
        ty += int(s * 1.35) + 2

    # Radial star near bottom centre/right
    radius = max(12, min(W, H) // 10)
    sx = W - m - radius
    sy = H - m - radius
    if sy - radius > ty - radius:  # only if there is room below text
        draw_star(d, sx, sy, radius, args.spokes, fg)

    # Centre crosshair, placed in the empty lower part of the chart so it does
    # not overlap the micro-text ladder.
    draw_crosshair(d, cx, cy + (H // 2 - m - radius) // 2, ch, fg)

    if args.invert:
        img = Image.eval(img, lambda v: 255 - v)
    return img


COLORS = {"white": (255, 255, 255), "green": (0, 255, 0)}


def parse_args(argv=None):
    p = argparse.ArgumentParser(description="Generate an OpenFilmText focus/resolution calibration chart PNG. "
                                            "Default: Waveshare 5.5 inch HDMI AMOLED, 1920x1080 with centred 1620x1080 3:2 area.")
    p.add_argument("-o", "--output", default="output/calibration_chart.png", help="output PNG path")
    p.add_argument("--preset", choices=["waveshare-5.5", "spi-2x3", "custom"],
                   help="display preset (default: waveshare-5.5; 'custom' if --width/--height is given)")
    p.add_argument("--width", type=int, default=None,
                   help="chart width in pixels (custom size; spi-2x3 default: 512)")
    p.add_argument("--height", type=int, default=None,
                   help="chart height in pixels (custom size; spi-2x3 default: 768)")
    p.add_argument("--color", choices=sorted(COLORS), default="white",
                   help="chart colour on black: white (255,255,255) or green (0,255,0) (default: white)")
    p.add_argument("--pitches", default="1,2,3,4,6,8", help="bar widths in pixels for line-pair groups")
    p.add_argument("--text-sizes", default="6,7,8,9,10,12,14,16,20,24",
                   help="font sizes in pixels for the micro-text ladder")
    p.add_argument("--spokes", type=int, default=36, help="number of spokes in the radial star")
    p.add_argument("--font", help="path to a monospace TTF/OTF font")
    p.add_argument("--invert", action="store_true", help="black on white instead of white on black")
    return p.parse_args(argv)


def resolve_preset(args) -> str | None:
    size_given = args.width is not None or args.height is not None
    if args.preset is None:
        args.preset = "custom" if size_given else "waveshare-5.5"
    if args.preset == "waveshare-5.5":
        if size_given:
            return "--width/--height cannot be combined with --preset waveshare-5.5"
        args.width, args.height = 1620, 1080
        args.canvas = (1920, 1080)
    else:
        if args.width is None:
            args.width = 512
        if args.height is None:
            args.height = 768
        args.canvas = None
    return None


def colorize(img, args):
    colour = COLORS[args.color]
    if args.invert:
        bg, fg = colour, (0, 0, 0)
    else:
        bg, fg = (0, 0, 0), colour
    rgb = Image.new("RGB", img.size, bg)
    rgb.paste(Image.new("RGB", img.size, fg), mask=img)
    if not args.canvas:
        return rgb
    canvas = Image.new("RGB", args.canvas, (0, 0, 0))
    ox = (args.canvas[0] - img.size[0]) // 2
    oy = (args.canvas[1] - img.size[1]) // 2
    canvas.paste(rgb, (ox, oy))
    # Emphasise the 3:2 active-area border on the canvas edge of the crop.
    d = ImageDraw.Draw(canvas)
    d.rectangle([ox, oy, ox + img.size[0] - 1, oy + img.size[1] - 1], outline=fg, width=2)
    return canvas


def main(argv=None) -> int:
    args = parse_args(argv)
    err = resolve_preset(args)
    if err:
        print(f"error: {err}", file=sys.stderr)
        return 2
    if args.width < 64 or args.height < 64:
        print("error: --width and --height must be >= 64", file=sys.stderr)
        return 2
    try:
        img = generate(args)
        # generate() applies invert itself on the 'L' image; undo that here so that
        # colorize() is the single place that handles inversion.
        if args.invert:
            img = Image.eval(img, lambda v: 255 - v)
        img = colorize(img, args)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    extra = ""
    if args.canvas:
        extra = f", centred {(args.canvas[0] - args.width) // 2} px black pillarboxes, 3:2 active area {args.width}x{args.height}"
    print(f"calibration chart written: {out} ({img.size[0]}x{img.size[1]} px, mode {img.mode}, "
          f"preset {args.preset}, colour {args.color}{extra})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
