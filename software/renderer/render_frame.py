#!/usr/bin/env python3
"""OpenFilmText frame renderer.

Reads a UTF-8 text file and paginates it into film-frame images for the
display. Each output PNG is one 35 mm frame.

Presets (``--preset``):

* ``waveshare-5.5`` (default): Waveshare 5.5" HDMI AMOLED (SKU 16103),
  1920x1080. The text is laid out in a centred 1620x1080 (3:2) active
  region; the left and right 150 px are black pillarboxes, so the PNG can be
  shown 1:1 fullscreen over HDMI without stretching.
* ``spi-2x3``: fallback tiled grid of 2x3 monochrome SPI PMOLED modules
  (e.g. SSD1322 / SH1122), 256x256 px per tile by default.
* ``custom``: any tiled grid given with ``--cols/--rows/--tile-w/--tile-h``
  (selecting any of these options switches to ``custom`` automatically).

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
Copyright (c) 2026 Vladimir Rumanko / BLUEGEM
"""

from __future__ import annotations

import argparse
import hashlib
import math
import os
import sys
import unicodedata
from dataclasses import dataclass
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:  # pragma: no cover
    sys.exit("Pillow is required: pip install -r software/requirements.txt")

# Open-source monospaced fonts, in priority order. Prefer faces with a
# slashed/dotted zero and distinct 1 / l / I, which stay readable under a loupe.
FONT_PRIORITY = [
    "JetBrains Mono",
    "IBM Plex Mono",
    "DejaVu Sans Mono",
    "Liberation Mono",
    "Noto Sans Mono",
    "Ubuntu Mono",
    "FreeMono",
]

# Static regular files first, then well-known locations (Linux, macOS, Windows).
FALLBACK_FONTS = [
    "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Regular.ttf",
    "/usr/share/fonts/truetype/sand-box/google/JetBrains Mono/JetBrainsMono-VariableFont_wght.ttf",
    "/usr/share/fonts/truetype/ibm-plex/IBMPlexMono-Regular.ttf",
    "/usr/share/fonts/truetype/sand-box/google/IBM Plex Mono/IBMPlexMono-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
    "/usr/share/fonts/truetype/liberation2/LiberationMono-Regular.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansMono-Regular.ttf",
    "/usr/share/fonts/truetype/ubuntu/UbuntuMono-R.ttf",
    "/usr/share/fonts/truetype/freefont/FreeMono.ttf",
    "/usr/share/fonts/TTF/DejaVuSansMono.ttf",
    "/Library/Fonts/DejaVuSansMono.ttf",
    "/System/Library/Fonts/Menlo.ttc",
    "/System/Library/Fonts/Monaco.ttf",
    "C:\\Windows\\Fonts\\consola.ttf",
    "DejaVuSansMono.ttf",
]


def _fc_match(family: str) -> str | None:
    """Return a regular font file for a family via fontconfig, if available."""
    import shutil
    import subprocess
    if not shutil.which("fc-match"):
        return None
    try:
        out = subprocess.run(
            ["fc-match", "-f", "%{file}\\n%{family}\\n%{style}", f"{family}:style=Regular"],
            check=False, capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return None
    lines = [ln.strip() for ln in out.stdout.splitlines() if ln.strip()]
    if len(lines) < 2:
        return None
    path, families = lines[0], lines[1]
    style = lines[2] if len(lines) > 2 else ""
    if family.lower() not in families.lower():
        return None
    if style and "italic" in style.lower():
        return None
    if Path(path).suffix.lower() not in (".ttf", ".otf", ".ttc"):
        return None
    return path if Path(path).is_file() else None


_FONT_CACHE: list[str] | None = None


def discover_mono_fonts() -> list[str]:
    """Installed open-source monospace fonts in FONT_PRIORITY order."""
    global _FONT_CACHE
    if _FONT_CACHE is not None:
        return list(_FONT_CACHE)
    found: list[str] = []
    for family in FONT_PRIORITY:
        hit = _fc_match(family)
        if hit and hit not in found:
            found.append(hit)
    for cand in FALLBACK_FONTS:
        if Path(cand).is_file() and cand not in found:
            found.append(cand)
    _FONT_CACHE = list(found)
    return found


_FONT_WARNED: set[str] = set()


def load_font(path: str | None, size: int):
    """Load a TTF font; fall back to a discovered monospace font or Pillow's default.

    Shared by the renderer, the archive pipeline, the exposure bracket and the
    calibration chart, so every tool uses the same font search order.
    Returns (font, description).
    """
    size = max(1, int(size))
    candidates: list[str] = []
    if path:
        if Path(path).is_file():
            candidates.append(path)
        elif path not in _FONT_WARNED:
            _FONT_WARNED.add(path)
            print(f"warning: font '{path}' not found; falling back to a system monospace font",
                  file=sys.stderr)
    candidates.extend(discover_mono_fonts())
    for cand in candidates:
        try:
            return ImageFont.truetype(cand, size), cand
        except (OSError, ValueError) as exc:
            if path and cand == path and path not in _FONT_WARNED:
                # The file exists but is not a usable font (empty, damaged,
                # not TrueType/OpenType): say so instead of silently using another.
                _FONT_WARNED.add(path)
                print(f"warning: font '{path}' cannot be loaded ({exc}); falling back to a system "
                      "monospace font", file=sys.stderr)
            continue
    try:
        font = ImageFont.load_default(size=size)  # Pillow >= 10.1
    except TypeError:  # older Pillow
        font = ImageFont.load_default()
    if "<default>" not in _FONT_WARNED:
        _FONT_WARNED.add("<default>")
        print("warning: no TrueType monospace font found; using Pillow default font", file=sys.stderr)
    return font, "Pillow default"


# Characters allowed in input text although they have no glyph of their own.
_LAYOUT_CONTROLS = {"\n", "\r", "\t"}
# A code point no text font maps; it renders as the font's .notdef glyph.
_NOTDEF_PROBE = "\U0010FFFD"


def _glyph_key(font, ch: str):
    try:
        mask = font.getmask(ch)
    except Exception:  # pragma: no cover - font without this API
        return None
    return mask.size, bytes(mask)


_CMAP_CACHE: dict = {}


def _parse_cmap(data: bytes, font_index: int = 0) -> frozenset | None:
    """Code points mapped to a real glyph in a TrueType/OpenType font.

    Reads the 'cmap' table (format 4 and format 12 Unicode subtables) with
    plain struct, so a code point the font does not map is caught even when
    FreeType draws it as an empty (zero-width) glyph rather than the
    missing-glyph box. Returns None if the data is not a parsable sfnt font.
    """
    import struct

    def u16(off):
        return struct.unpack_from(">H", data, off)[0]

    def u32(off):
        return struct.unpack_from(">I", data, off)[0]

    try:
        base = 0
        if data[:4] == b"ttcf":
            count = u32(8)
            if font_index >= count:
                return None
            base = u32(12 + 4 * font_index)
        if data[base:base + 4] not in (b"\x00\x01\x00\x00", b"OTTO", b"true"):
            return None
        cmap_off = None
        for i in range(u16(base + 4)):
            rec = base + 12 + 16 * i
            if data[rec:rec + 4] == b"cmap":
                cmap_off = u32(rec + 8)
                break
        if cmap_off is None:
            return None
        codepoints: set[int] = set()
        found = False
        for i in range(u16(cmap_off + 2)):
            rec = cmap_off + 4 + 8 * i
            platform, encoding, sub = u16(rec), u16(rec + 2), cmap_off + u32(rec + 4)
            if not (platform == 0 or (platform == 3 and encoding in (1, 10))):
                continue
            fmt = u16(sub)
            if fmt == 4:
                found = True
                seg_x2 = u16(sub + 6)
                ends = sub + 14
                starts = ends + seg_x2 + 2
                deltas = starts + seg_x2
                ranges = deltas + seg_x2
                for s in range(seg_x2 // 2):
                    end, start = u16(ends + 2 * s), u16(starts + 2 * s)
                    delta, ro = u16(deltas + 2 * s), u16(ranges + 2 * s)
                    for cp in range(start, end + 1):
                        if cp == 0xFFFF:
                            continue
                        if ro == 0:
                            glyph = (cp + delta) & 0xFFFF
                        else:
                            glyph = u16(ranges + 2 * s + ro + 2 * (cp - start))
                            if glyph:
                                glyph = (glyph + delta) & 0xFFFF
                        if glyph:
                            codepoints.add(cp)
            elif fmt == 12:
                found = True
                for g in range(u32(sub + 12)):
                    grp = sub + 16 + 12 * g
                    start, end, glyph = u32(grp), u32(grp + 4), u32(grp + 8)
                    if end < start or end > 0x10FFFF:
                        continue
                    first = start + 1 if glyph == 0 else start
                    codepoints.update(range(first, end + 1))
        return frozenset(codepoints) if found else None
    except (struct.error, IndexError, ValueError):
        return None


def font_codepoints(font) -> frozenset | None:
    """Character map of a loaded FreeType font, or None if it cannot be read
    (Pillow's built-in bitmap font, unknown formats)."""
    path = getattr(font, "path", None)
    if not path or not isinstance(path, (str, os.PathLike)):
        return None
    key = (str(path), int(getattr(font, "index", 0) or 0))
    if key not in _CMAP_CACHE:
        try:
            data = Path(path).read_bytes()
        except OSError:
            _CMAP_CACHE[key] = None
        else:
            _CMAP_CACHE[key] = _parse_cmap(data, key[1])
    return _CMAP_CACHE[key]


def find_unsupported_chars(text: str, font) -> list[str]:
    """Return the characters of the text that cannot be rendered faithfully.

    These are control/format/private/unassigned code points (other than
    newline, carriage return and tab) and characters the font has no glyph
    for, which would all render as the same "missing glyph" box. Archiving
    such text would silently and permanently lose information.
    """
    cmap = font_codepoints(font)
    notdef = _glyph_key(font, _NOTDEF_PROBE) if cmap is None else None
    bad: set[str] = set()
    for ch in set(text):
        if ch in _LAYOUT_CONTROLS:
            continue
        cat = unicodedata.category(ch)
        # Zl/Zp (U+2028 LINE SEPARATOR, U+2029 PARAGRAPH SEPARATOR) are not
        # line breaks for this renderer: they draw nothing or crash the layout.
        if cat in ("Cc", "Cf", "Cs", "Co", "Cn", "Zl", "Zp"):
            bad.add(ch)
            continue
        if ch == " " or cat == "Zs":
            continue
        if cmap is not None:
            if ord(ch) not in cmap:
                bad.add(ch)
                continue
        elif notdef is not None and _glyph_key(font, ch) == notdef:
            bad.add(ch)
            continue
        if not _has_ink(font, ch, cat):
            bad.add(ch)
    return sorted(bad)


def _ink_mask(font, s: str):
    try:
        return font.getmask(s, **text_kwargs(font))
    except TypeError:  # pragma: no cover - font API without features
        return font.getmask(s)


def _has_ink(font, ch: str, cat: str) -> bool:
    """False for a visible-looking character that draws no pixels at all
    (U+FFFC OBJECT REPLACEMENT CHARACTER, blank glyphs): it would vanish on film.

    A combining mark is tested on a base letter, so a mark that adds ink to
    'e' (U+0301 in e + U+0301) is accepted and one that changes nothing is not.
    Characters the layout engine cannot handle at all are refused too.
    """
    try:
        if cat in ("Mn", "Mc", "Me"):
            base, marked = _ink_mask(font, "e"), _ink_mask(font, "e" + ch)
            return (marked.size, bytes(marked)) != (base.size, bytes(base))
        return _ink_mask(font, ch).getbbox() is not None
    except Exception:  # noqa: BLE001 - e.g. "raqm_layout() failed"
        return False


def describe_chars(chars: list[str], limit: int = 20) -> str:
    """Human-readable list such as: U+4E2D CJK UNIFIED IDEOGRAPH-4E2D ('X')."""
    parts = []
    for ch in chars[:limit]:
        name = unicodedata.name(ch, "control or unnamed character")
        shown = repr(ch) if unicodedata.category(ch).startswith("C") else f"'{ch}'"
        parts.append(f"U+{ord(ch):04X} {name} ({shown})")
    if len(chars) > limit:
        parts.append(f"... and {len(chars) - limit} more")
    return "; ".join(parts)


try:
    from PIL import features as _pil_features
    RAQM = bool(_pil_features.check("raqm"))
except Exception:  # pragma: no cover - Pillow without the features module
    RAQM = False

# OpenType features switched off for archived text: ligatures ("!=" drawn as
# one "≠" glyph, "->" as an arrow, ...) and contextual alternates would put
# different characters on film than the frame text file and checksum hold.
NO_LIGATURES = ("-liga", "-calt")


def text_features(font) -> list[str] | None:
    """Feature list to pass to Pillow for this font, or None.

    Only Raqm layout applies OpenType features (and only it accepts the
    argument); without Raqm Pillow's basic layout draws no ligatures anyway.
    """
    if not RAQM:
        return None
    try:
        from PIL import ImageFont as _ImageFont
    except ImportError:  # pragma: no cover
        return None
    if not isinstance(font, _ImageFont.FreeTypeFont):
        return None
    layout = getattr(font, "layout_engine", None)
    if layout is not None and layout != getattr(_ImageFont, "Layout", _ImageFont).RAQM:
        return None
    return list(NO_LIGATURES)


def text_kwargs(font) -> dict:
    """Keyword arguments for draw.text / textlength / getlength / textbbox."""
    feats = text_features(font)
    return {"features": feats} if feats else {}


def draw_text(draw, xy, text: str, font, **kwargs) -> None:
    """draw.text() with ligatures and contextual alternates disabled."""
    draw.text(xy, text, font=font, **text_kwargs(font), **kwargs)


def text_width(font, s: str) -> float:
    """Advance width of s in pixels, measured the way draw_text() lays it out."""
    if hasattr(font, "getlength"):
        try:
            return float(font.getlength(s, **text_kwargs(font)))
        except TypeError:  # pragma: no cover - font API without features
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
    width_px: int = 0  # usable text width in pixels (0 = unknown: wrap by cols only)


def is_combining_mark(ch: str) -> bool:
    """True for a combining mark (Unicode category Mn, Mc or Me) that belongs
    to the character before it."""
    return bool(unicodedata.combining(ch)) or unicodedata.category(ch) in ("Mn", "Mc", "Me")


class LineFitter:
    """Decides whether a line fits a tile: at most `cols` characters AND, when
    a font is known, a measured width of at most `width_px` pixels.

    The character limit keeps wrapping of ordinary monospace text exactly as
    before; the pixel limit catches characters wider than one cell (CJK,
    some Noto Sans Mono / FreeMono glyphs) that would otherwise run off the tile.
    """

    def __init__(self, cols: int, font=None, width_px: int = 0):
        self.cols = max(1, int(cols))
        self.font = font if width_px and width_px > 0 else None
        self.width_px = width_px
        self.cell = (width_px / self.cols) if self.font is not None else 0.0
        self._char_w: dict[str, float] = {}

    def char_width(self, ch: str) -> float:
        w = self._char_w.get(ch)
        if w is None:
            w = self._char_w[ch] = text_width(self.font, ch)
        return w

    def width(self, s: str) -> float:
        return text_width(self.font, s) if self.font is not None else float(len(s))

    def fits(self, s: str) -> bool:
        if len(s) > self.cols:
            return False
        if self.font is None or not s:
            return True
        # Fast path: every character no wider than one cell, so cols of them fit.
        if all(self.char_width(c) <= self.cell for c in set(s)):
            return True
        return text_width(self.font, s) <= self.width_px

    def longest_prefix(self, s: str) -> int:
        """Length of the longest prefix of s that fits (binary search)."""
        lo, hi = 0, min(len(s), self.cols)
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if self.fits(s[:mid]):
                lo = mid
            else:
                hi = mid - 1
        if 0 < lo < len(s) and is_combining_mark(s[lo]):
            # Never split a base character from its combining accents: move the
            # break back to the start of that cluster. If the cluster alone is
            # longer than a line (pathological input), keep the original break
            # so wrapping still makes progress.
            cut = lo
            while cut > 0 and is_combining_mark(s[cut]):
                cut -= 1
            if cut > 0:
                lo = cut
        if lo == 0 and s:
            ch = s[0]
            raise ValueError(
                f"character {describe_chars([ch])} is {self.char_width(ch):.0f} px wide, wider than "
                f"the {self.width_px} px text width of a tile; use a smaller --font-size, a smaller "
                "--margin or another font")
        return lo


def wrap_paragraph(para: str, width: int, mode: str, font=None, width_px: int = 0) -> list[str]:
    """Wrap a single paragraph (no newlines, tabs already expanded).

    A line holds at most `width` characters and, when `font` and `width_px`
    are given, at most `width_px` measured pixels (wide characters).
    Word wrap keeps leading indentation, runs of spaces and whitespace-only
    lines exactly; only the single space at a line break is dropped.
    Raises ValueError if a single character is wider than `width_px`.
    """
    if para == "":
        return [""]
    if mode == "none":
        return [para]
    fit = LineFitter(width, font, width_px)
    if mode == "char":
        lines = []
        rest = para
        while rest:
            k = fit.longest_prefix(rest)
            lines.append(rest[:k])
            rest = rest[k:]
        return lines
    lines: list[str] = []
    current: str | None = None  # None = nothing placed on this line yet
    for word in para.split(" "):
        candidate = word if current is None else current + " " + word
        if fit.fits(candidate):
            current = candidate
            continue
        if current is not None and current.strip():
            lines.append(current)
        else:
            # Only indentation so far: keep it attached to the word.
            word = candidate
        while not fit.fits(word):  # hard-break very long (or very wide) words
            k = fit.longest_prefix(word)
            lines.append(word[:k])
            word = word[k:]
        current = word
    lines.append(current if current is not None else "")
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
            tiles.append(TileArea(r, c, tx + args.margin, ty + top, cols, rows, int(avail_w)))
    return tiles


def paginate(text: str, tiles: list[TileArea], wrap: str, tab_size: int,
             font=None) -> list[list[list[str]]]:
    """Distribute text into pages. Each page is a list (one per tile) of lines.

    With a font, lines are wrapped by measured pixel width as well as by
    character count, so wide characters never run off a tile.
    """
    text = text.replace("\r\n", "\n").replace("\r", "\n").expandtabs(tab_size)
    paragraphs = text.split("\n")
    if paragraphs and paragraphs[-1] == "" and len(paragraphs) > 1:
        paragraphs.pop()  # trailing newline does not start a new empty line

    pages: list[list[list[str]]] = []
    p_idx = 0
    pending: list[str] = []  # wrapped lines of current paragraph not yet placed
    pending_para: str | None = None
    pending_cols: tuple | None = None  # tile width the pending lines were wrapped for

    while True:
        page: list[list[str]] = []
        done = False
        for tile in tiles:
            tile_lines: list[str] = []
            # Re-wrap the remainder of a paragraph if this tile has a different width.
            tile_key = (tile.cols, tile.width_px)
            if pending and pending_para is not None and pending_cols != tile_key:
                if wrap == "word":
                    rest = " ".join(pending)
                elif wrap == "char":
                    rest = "".join(pending)
                else:
                    rest = pending[0]
                pending = wrap_paragraph(rest, tile.cols, wrap, font, tile.width_px)
                pending_cols = tile_key
            while len(tile_lines) < tile.rows:
                if not pending:
                    if p_idx >= len(paragraphs):
                        done = True
                        break
                    pending_para = paragraphs[p_idx]
                    pending = wrap_paragraph(pending_para, tile.cols, wrap, font, tile.width_px)
                    pending_cols = tile_key
                    p_idx += 1
                    continue
                tile_lines.append(pending.pop(0))
            page.append(tile_lines)
            if done:
                break
        while len(page) < len(tiles):
            page.append([])
        if done and pages and not any(page):
            # The text ended exactly at the end of the previous page:
            # do not emit an extra blank frame.
            break
        pages.append(page)
        if done:
            break
    return pages


def overflowing_lines(pages, tiles: list[TileArea], font) -> list[str]:
    """Safety check after pagination: every line must fit its tile's text
    width when measured with the font. Returns descriptions of lines that do not."""
    problems = []
    for p_no, page in enumerate(pages, start=1):
        for tile, lines in zip(tiles, page):
            if not tile.width_px:
                continue
            for l_no, ln in enumerate(lines, start=1):
                w = text_width(font, ln)
                if w > tile.width_px:
                    problems.append(f"page {p_no}, tile r{tile.row}c{tile.col}, line {l_no}: "
                                    f"{w:.0f} px > {tile.width_px} px ({ln[:40]!r})")
    return problems


def check_pages_fit(pages, tiles: list[TileArea], font) -> None:
    """Raise ValueError if any line would run off its tile (text lost on film)."""
    problems = overflowing_lines(pages, tiles, font)
    if problems:
        more = f" ... and {len(problems) - 5} more" if len(problems) > 5 else ""
        raise ValueError(f"{len(problems)} line(s) are wider than the tile and would be cut off on "
                         "film: " + "; ".join(problems[:5]) + more)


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
            draw_text(draw, (tile.x0, tile.y0 + i * line_h), ln, font, fill=fg)
            chars += len(ln)
        content_parts.append("\n".join(lines))

    fid = max(4, min(12, header_h - 4))
    hx0 = args.margin + fid + 6
    hx1 = W - args.margin - fid - 6

    header = f"FRAME {frame_no:04d}/{total:04d}"
    if args.title:
        header += f" | {args.title}"
    hy = max(0, (header_h - line_h) // 2)
    draw_text(draw, (hx0, hy), fit_label(font, header, hx1 - hx0), font, fill=fg)

    footer = f"OFT | chars:{chars:05d}"
    if args.checksum:
        frame_hash = hashlib.sha256("\n".join(content_parts).encode("utf-8")).hexdigest()[:8]
        footer += f" | sha256:{frame_hash} | doc:{doc_hash[:8]}"
    footer = fit_label(font, footer, hx1 - hx0)
    fy = H - footer_h + max(0, (footer_h - line_h) // 2)
    draw_text(draw, (hx1 - text_width(font, footer), fy), footer, font, fill=fg)

    if not args.no_fiducials:
        ox = args.margin + fid // 2 + 1
        top_cy = header_h // 2
        bot_cy = H - footer_h // 2
        for cx, cy in ((ox, top_cy), (W - ox, top_cy), (ox, bot_cy), (W - ox, bot_cy)):
            draw_fiducial(draw, int(cx), int(cy), int(fid), fg)
    return img, chars


PRESETS = {
    # Single HDMI panel: 1920x1080 canvas, centred 1620x1080 3:2 active region.
    "waveshare-5.5": {"cols": 1, "rows": 1, "tile_w": 1620, "tile_h": 1080,
                      "canvas": (1920, 1080)},
    # Tiled SPI PMOLED fallback.
    "spi-2x3": {"cols": 2, "rows": 3, "tile_w": 256, "tile_h": 256, "canvas": None},
    "custom": {"cols": 2, "rows": 3, "tile_w": 256, "tile_h": 256, "canvas": None},
}
GRID_OPTS = ("cols", "rows", "tile_w", "tile_h")
COLORS = {"white": (255, 255, 255), "green": (0, 255, 0)}


def parse_args(argv=None):
    p = argparse.ArgumentParser(
        description="Render a UTF-8 text file into OpenFilmText film-frame PNGs. "
                    "Default preset: waveshare-5.5 (1920x1080 HDMI AMOLED, centred 1620x1080 3:2 region).")
    p.add_argument("--preset", choices=sorted(PRESETS),
                   help="display preset (default: waveshare-5.5; 'custom' if any grid option is given)")
    p.add_argument("--color", choices=sorted(COLORS), default="white",
                   help="text colour on black: white (255,255,255) or green (0,255,0) for "
                        "green-channel exposure tests on B&W film (default: white)")
    p.add_argument("input", help="input text file (UTF-8)")
    p.add_argument("-o", "--output", default="output/frames", help="output directory (default: output/frames)")
    p.add_argument("--cols", type=int, default=None, help="OLED tiles horizontally (custom grid; default: 2)")
    p.add_argument("--rows", type=int, default=None, help="OLED tiles vertically (custom grid; default: 3)")
    p.add_argument("--tile-w", type=int, default=None, help="tile width in pixels (custom grid; default: 256)")
    p.add_argument("--tile-h", type=int, default=None, help="tile height in pixels (custom grid; default: 256)")
    p.add_argument("--font-size", type=int, default=12, help="text font size in pixels (default: 12)")
    p.add_argument("--font", help="path to a monospace TTF/OTF font")
    p.add_argument("--margin", type=int, default=None,
                   help="margin inside each tile in pixels (default: 24 for waveshare-5.5, 6 otherwise)")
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
                   help="render black text on a white/green background instead of colour on black")
    p.add_argument("--active-border", action="store_true",
                   help="draw a thin border around the 3:2 active region (waveshare-5.5 alignment aid)")
    p.add_argument("--max-frames", type=int, default=0, help="stop after this many frames (0 = no limit)")
    return p.parse_args(argv)


def resolve_preset(args) -> str | None:
    """Apply the display preset. Returns an error message or None."""
    grid_given = any(getattr(args, n) is not None for n in GRID_OPTS)
    if args.preset is None:
        args.preset = "custom" if grid_given else "waveshare-5.5"
    if args.preset == "waveshare-5.5" and grid_given:
        return "--cols/--rows/--tile-w/--tile-h cannot be combined with --preset waveshare-5.5; " \
               "use --preset spi-2x3 or --preset custom for tiled grids"
    preset = PRESETS[args.preset]
    for n in GRID_OPTS:
        if getattr(args, n) is None:
            setattr(args, n, preset[n])
    if args.margin is None:
        args.margin = 24 if args.preset == "waveshare-5.5" else 6
    args.canvas = preset["canvas"]
    return None


def to_canvas(img, args):
    """Colourise an 'L' image and, for the HDMI preset, centre it on the 1920x1080 canvas."""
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
    if args.active_border:
        d = ImageDraw.Draw(canvas)
        d.rectangle([ox, oy, ox + img.size[0] - 1, oy + img.size[1] - 1], outline=fg)
    return canvas


def main(argv=None) -> int:
    args = parse_args(argv)
    err = resolve_preset(args)
    if err:
        print(f"error: {err}", file=sys.stderr)
        return 2
    for name in ("cols", "rows", "tile_w", "tile_h", "font_size"):
        if getattr(args, name) < 1:
            print(f"error: --{name.replace('_', '-')} must be >= 1", file=sys.stderr)
            return 2
    if args.margin < 0 or not math.isfinite(args.line_spacing) or args.line_spacing <= 0:
        print("error: --margin must be >= 0 and --line-spacing a finite number > 0", file=sys.stderr)
        return 2
    if args.tab_size < 1 or args.max_frames < 0:
        print("error: --tab-size must be >= 1 and --max-frames >= 0", file=sys.stderr)
        return 2

    src = Path(args.input)
    try:
        text = src.read_text(encoding="utf-8-sig")
    except (FileNotFoundError, IsADirectoryError):
        print(f"error: input file not found: {src}", file=sys.stderr)
        return 2
    except UnicodeDecodeError as exc:
        print(f"error: input is not valid UTF-8: {exc}", file=sys.stderr)
        return 2

    doc_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()
    font, font_name = load_font(args.font, args.font_size)
    bad = find_unsupported_chars(text + args.title, font)
    if bad:
        print(f"error: {len(bad)} character(s) cannot be rendered faithfully with font {font_name} "
              f"and would be lost on film: {describe_chars(bad)}. Choose a font that covers them "
              "with --font, or remove/transliterate them.", file=sys.stderr)
        return 2
    _, line_h = cell_metrics(font, args.line_spacing)
    char_w, _ = cell_metrics(font, args.line_spacing)

    header_h = line_h + 4
    footer_h = line_h + 4

    try:
        tiles = build_tiles(args, char_w, line_h, header_h, footer_h)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    try:
        pages = paginate(text, tiles, args.wrap, args.tab_size, font)
        if args.wrap == "none":
            clipped = overflowing_lines(pages, tiles, font)
            if clipped:
                print(f"warning: --wrap none: {len(clipped)} line(s) are wider than the tile and are "
                      f"clipped (text lost), first: {clipped[0]}", file=sys.stderr)
        else:
            check_pages_fit(pages, tiles, font)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.max_frames and len(pages) > args.max_frames:
        print(f"warning: text needs {len(pages)} frames; limiting to {args.max_frames}", file=sys.stderr)
        pages = pages[:args.max_frames]

    out = Path(args.output)
    try:
        out.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        print(f"error: cannot create output directory {out}: {exc}", file=sys.stderr)
        return 2
    total = len(pages)
    capacity = sum(t.cols * t.rows for t in tiles)
    chars_total = 0

    for n, page in enumerate(pages, start=1):
        img, chars = render_page(args, page, tiles, font, n, total, doc_hash, line_h, header_h, footer_h)
        chars_total += chars
        # Inversion (black text on coloured background) is handled in to_canvas().
        rgb = to_canvas(img, args)
        rgb.save(out / f"frame_{n:04d}.png")
        if args.tiles:
            tile_dir = out / "tiles"
            tile_dir.mkdir(exist_ok=True)
            ox = (args.canvas[0] - img.size[0]) // 2 if args.canvas else 0
            oy = (args.canvas[1] - img.size[1]) // 2 if args.canvas else 0
            for t in tiles:
                box = (ox + t.col * args.tile_w, oy + t.row * args.tile_h,
                       ox + (t.col + 1) * args.tile_w, oy + (t.row + 1) * args.tile_h)
                rgb.crop(box).save(tile_dir / f"frame_{n:04d}_tile_r{t.row}c{t.col}.png")

    print(f"font: {font_name}")
    print(f"preset: {args.preset}, colour: {args.color} {COLORS[args.color]}")
    print(f"composite: {args.cols * args.tile_w}x{args.rows * args.tile_h} px, "
          f"grid {args.cols}x{args.rows} tiles of {args.tile_w}x{args.tile_h} px")
    if args.canvas:
        ox = (args.canvas[0] - args.cols * args.tile_w) // 2
        print(f"canvas: {args.canvas[0]}x{args.canvas[1]} px, active region centred with "
              f"{ox} px black pillarbox on left and right")
    print("tile capacities (chars/line x lines): "
          + ", ".join(f"r{t.row}c{t.col}={t.cols}x{t.rows}" for t in tiles))
    print(f"capacity: {capacity} characters per frame (before line-break losses)")
    print(f"frames written: {total} ({chars_total} characters placed) -> {out}")
    print(f"document sha256: {doc_hash}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
