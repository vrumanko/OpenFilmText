# Fonts for micro-legibility

OpenFilmText writes text onto 35 mm film from a 1920x1080 HDMI AMOLED. After development the frame is read with an 8x-10x loupe, so small differences between glyphs matter more than on a screen.

## Why monospaced fonts with distinct glyphs

At archival sizes (about 8-12 px on the panel, reduced onto film), these pairs are easy to confuse:

- `0` and `O`
- `1`, `l`, `I` and `|`
- `5` and `S`
- `8` and `B`
- `rn` and `m`

A monospaced font keeps columns aligned, which helps when checking checksums and tables. Prefer a face with a slashed or dotted zero and clearly different `1`, `l` and `I`. JetBrains Mono and IBM Plex Mono are good choices. DejaVu Sans Mono and Liberation Mono are widely available fallbacks.

Programming ligatures (JetBrains Mono, Fira Code, Cascadia Code) are switched off when text is drawn (OpenType `-liga`, `-calt`), so every character appears on film as itself. Fonts with characters wider than one cell (CJK fonts, Noto Sans Mono, FreeMono) are fine: lines are wrapped by measured width.

If `--font` is omitted, the renderer, the exposure-bracket generator and the archival pipeline search for installed fonts in this order:

1. JetBrains Mono
2. IBM Plex Mono
3. DejaVu Sans Mono
4. Liberation Mono
5. Noto Sans Mono
6. Ubuntu Mono
7. FreeMono

Only if none of those TrueType/OpenType files can be loaded does the software fall back to Pillow's built-in bitmap font, which is too small and too coarse for loupe reading.

## Install

Debian / Raspberry Pi OS:

```bash
sudo apt install fonts-jetbrains-mono fonts-dejavu-core fonts-liberation fonts-noto-core fonts-ubuntu
```

IBM Plex Mono can be installed from the IBM Plex release, or placed as `IBMPlexMono-Regular.ttf` somewhere fontconfig can see.

Check what is installed:

```bash
fc-list : family file | grep -i mono
```

## Pass a font explicitly

```bash
python3 software/renderer/render_frame.py text.txt --font /usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf --font-size 12 --output output/frames
python3 software/calibration/exposure_bracket.py --font /path/to/JetBrainsMono-Regular.ttf --output output/bracket
python3 software/archive_pipeline.py notes.txt --font /path/to/IBMPlexMono-Regular.ttf --out-dir output/archive
```
