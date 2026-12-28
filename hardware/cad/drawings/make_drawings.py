#!/usr/bin/env python3
"""Generate dimensional engineering drawings for the OpenFilmText 2020 bench and
Waveshare 16103 carrier. Outputs SVG + PNG next to this script.

Dimensions mirror hardware/cad/params.scad.

SPDX-License-Identifier: CERN-OHL-S-2.0
Copyright (c) 2026 Vladimir Rumanko / BLUEGEM
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch, Polygon, Circle
import cairosvg

OUT = os.path.dirname(os.path.abspath(__file__))

PANEL_W, PANEL_H = 140.40, 74.76
ACTIVE_W, ACTIVE_H = 121.76, 68.70
CROP_W, CROP_H = 103.0, 68.70
HOLES = [(61.75, 31.13), (61.75, -16.60), (39.75, 25.60), (39.75, -23.40),
         (-18.25, 25.60), (-18.25, -23.40), (-60.22, 31.13), (-48.25, -31.37)]
STANDOFF_OD = 5.50
HDMI_BOX = (4.29, 19.29, -28.89, -16.74)
AUDIO_BOX = (-14.41, -6.11, -28.97, -14.97)
USB_BOTTOM = (27.98, 36.03)
HDMI_X = (4.29, 19.29)
AUDIO_X = (-14.41, -6.11)
USB_SIDE_X = (-46.36, -40.78)
USB_SIDE_Z = (15.57, 23.62)
PCB_BOTTOM = -35.12

PLATE_T = 5.0
MARGIN_X = 12.0
TOP_MARGIN = 14.0
BOTTOM_DROP = 14.0
BASE_T = 6.0
BASE_LEN = 50.0
CLAMP_WEB = 1.6
LIP_H = 2.0
CAM_AXIS_Z = 70.0          # placeholder
SLED_T = 8.0
AXIS_Z = CAM_AXIS_Z + SLED_T
PLATE_W = PANEL_W + 2 * MARGIN_X
PLATE_TOP = AXIS_Z + PANEL_H / 2 + TOP_MARGIN
PLATE_BOT = AXIS_Z - PANEL_H / 2 - BOTTOM_DROP
SKIRT_TOP = PLATE_BOT + 4.0                          # carrier_skirt_overlap
GUSSET_TOP = BASE_T + max(40.0, PLATE_BOT - BASE_T + 16.0)  # carrier_gusset_overlap
RAIL_SPACING = 60.0
BASE_W = RAIL_SPACING + 20 + 2 * 16
COLLAR_DX = PANEL_W / 2 + 6.0
COLLAR_DZ = 44.0
COLLAR_H = 100.0

M = 36.0 / CROP_W
F = 100.0
U = F * (1 + 1 / M)
V = F * (1 + M)
D = U + V

LW = 0.8
DIM = "#b00020"
HID = "#1f5fbf"


def dim_h(ax, x0, x1, y, text, off=1.2, fs=9, color=DIM, ext_from=None):
    ax.annotate("", xy=(x0, y), xytext=(x1, y),
                arrowprops=dict(arrowstyle="<->", color=color, lw=0.8, shrinkA=0, shrinkB=0))
    if text:
        ax.text((x0 + x1) / 2, y + off, text, ha="center", va="bottom" if off >= 0 else "top",
                fontsize=fs, color=color)
    if ext_from is not None:
        for x in (x0, x1):
            ax.plot([x, x], [ext_from, y], color=color, lw=0.4, ls=(0, (3, 2)))


def dim_v(ax, y0, y1, x, text, off=1.5, fs=9, color=DIM, ext_from=None):
    ax.annotate("", xy=(x, y0), xytext=(x, y1),
                arrowprops=dict(arrowstyle="<->", color=color, lw=0.8, shrinkA=0, shrinkB=0))
    if text:
        ax.text(x + off, (y0 + y1) / 2, text, ha="left" if off >= 0 else "right", va="center",
                fontsize=fs, color=color, rotation=90)
    if ext_from is not None:
        for y in (y0, y1):
            ax.plot([ext_from, x], [y, y], color=color, lw=0.4, ls=(0, (3, 2)))


def title_block(fig, title, subtitle):
    fig.text(0.02, 0.978, title, fontsize=17, weight="bold", va="top")
    fig.text(0.02, 0.948, subtitle, fontsize=10, va="top", color="#333333")
    fig.text(0.98, 0.010, "OpenFilmText  |  CERN-OHL-S-2.0  |  units: mm  |  design proposal, not yet printed",
             fontsize=8, ha="right", color="#555555")


def save(fig, name):
    svg = os.path.join(OUT, name + ".svg")
    png = os.path.join(OUT, name + ".png")
    fig.savefig(svg)
    plt.close(fig)
    cairosvg.svg2png(url=svg, write_to=png, scale=1.6, background_color="white")
    print("wrote", png)


# =====================================================================
def bench_layout():
    fig = plt.figure(figsize=(18, 13))
    title_block(fig, "OpenFilmText - 2020 optical bench layout",
                "Canon New F-1 + AE Motor Drive FN + Canon New FD 100 mm f/4 Macro   ->   Waveshare 5.5\" HDMI AMOLED (SKU 16103)")

    rail_x0, rail_x1 = -110, 590
    film_x = 0.0
    lens_x = V
    screen_x = V + U
    flange = 42.0              # Canon FD flange focal distance: mount flange 42.0 mm in front of the film plane
    lens_front = flange + 95.0  # FD 100/4 Macro, 95 mm long from the mount flange
    body_x0 = -8.0             # schematic body back (film plane a few mm in front of the back cover)
    sled_x0, sled_x1 = -62, 48

    # ---------------- side view ----------------
    ax = fig.add_axes([0.03, 0.50, 0.95, 0.42])
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("SIDE VIEW", loc="left", fontsize=12, weight="bold")

    ax.add_patch(Rectangle((rail_x0, -20), rail_x1 - rail_x0, 20, fc="#d9d9d9", ec="black", lw=LW))
    ax.text(rail_x1 - 4, -10, "2020 rail, 700 mm", ha="right", va="center", fontsize=9)

    ax.add_patch(Rectangle((sled_x0, 0), sled_x1 - sled_x0, SLED_T, fc="#f2c14e", ec="black", lw=LW))
    ax.add_patch(Rectangle((sled_x0, SLED_T), 5, 6, fc="#f2c14e", ec="black", lw=LW))
    ax.text((sled_x0 + sled_x1) / 2 + 6, SLED_T / 2, "camera sled, 8 thick", ha="center", va="center", fontsize=8)

    md_top = SLED_T + 30
    ax.add_patch(Rectangle((-48, SLED_T), 90, 30, fc="#4d4d4d", ec="black", lw=LW))
    ax.text(-3, SLED_T + 15, "AE Motor Drive FN + Battery Pack FN", ha="center", va="center", fontsize=8, color="white")

    body_top = md_top + 78
    ax.add_patch(Rectangle((body_x0, md_top), flange - body_x0, 78, fc="#2b2b2b", ec="black", lw=LW))
    ax.add_patch(Polygon([(1, body_top), (7, body_top + 19), (27, body_top + 19), (33, body_top)],
                         closed=True, fc="#2b2b2b", ec="black", lw=LW))
    ax.text(25, md_top + 40, "Canon\nNew F-1", ha="center", va="center", fontsize=9, color="white")
    ax.plot([film_x, film_x], [md_top, body_top], color="#00a0a0", lw=1.4, ls=(0, (4, 2)))
    ax.text(body_x0 - 2, body_top - 4, "film plane", fontsize=8, color="#008080", ha="right")

    ax.add_patch(Rectangle((flange, AXIS_Z - 35.15), lens_front - flange, 70.3, fc="#3a3a3a", ec="black", lw=LW))
    ax.text((flange + lens_front) / 2, AXIS_Z - 12, "FD 100 mm f/4 Macro\n(70.3 dia x 95 long)", ha="center", va="center", fontsize=8, color="white")
    dim_h(ax, film_x, flange, body_top + 26, "film plane to FD flange 42.0", fs=7.5, ext_from=body_top)
    ax.plot([lens_x, lens_x], [AXIS_Z - 42, AXIS_Z + 42], color=HID, lw=0.8, ls=(0, (6, 3)))
    ax.text(lens_x + 2, AXIS_Z + 44, "thin-lens plane", fontsize=7.5, color=HID)

    collar_back = screen_x - 2.9 - 22 - 6     # collar front: tray 11.6 (glass 2.9 behind its front), baffle 22, lip 6
    ax.add_patch(Polygon([(lens_front + 3, AXIS_Z - 30), (collar_back, AXIS_Z - 40),
                          (collar_back, AXIS_Z + 40), (lens_front + 3, AXIS_Z + 30)],
                         closed=True, fc="#eeeeee", ec="black", lw=LW, hatch="////"))
    ax.text((lens_front + collar_back) / 2, AXIS_Z + 20, "matte-black light shroud", ha="center", va="center", fontsize=9,
            bbox=dict(fc="white", ec="none", pad=1))

    ax.add_patch(Rectangle((screen_x - 2.9, AXIS_Z - 50), 11.6, 100, fc="#555555", ec="black", lw=LW))
    ax.add_patch(Rectangle((screen_x - 24.9, AXIS_Z - 37.95), 22, 75.9, fc="#777777", ec="black", lw=0.6))
    ax.add_patch(Rectangle((screen_x - 30.9, AXIS_Z - 39.45), 6, 78.9, fc="#777777", ec="black", lw=0.6))
    ax.text(screen_x - 16, AXIS_Z - 46, "collar", ha="center", fontsize=7)

    ax.add_patch(Rectangle((screen_x, AXIS_Z - PANEL_H / 2), 8.7, PANEL_H, fc="#caa52a", ec="black", lw=LW))
    ax.add_patch(Rectangle((screen_x + 8.7, PLATE_BOT), PLATE_T, PLATE_TOP - PLATE_BOT, fc="#f2c14e", ec="black", lw=LW))
    ax.add_patch(Rectangle((screen_x + 8.7, 0), PLATE_T, SKIRT_TOP, fc="#f2c14e", ec="black", lw=LW))
    ax.add_patch(Rectangle((screen_x + 8.7 + PLATE_T, 0), BASE_LEN, BASE_T, fc="#f2c14e", ec="black", lw=LW))
    ax.add_patch(Polygon([(screen_x + 8.7 + PLATE_T, BASE_T), (screen_x + 8.7 + PLATE_T + 44, BASE_T),
                          (screen_x + 8.7 + PLATE_T, GUSSET_TOP)], closed=True, fc="#f2c14e", ec="black", lw=0.6))
    ax.annotate("carrier plate + base bracket\n(Waveshare 16103 on front face)",
                xy=(screen_x + 8.7 + PLATE_T / 2, PLATE_TOP - 4),
                xytext=(screen_x - 10, PLATE_TOP + 22), fontsize=8, ha="center",
                arrowprops=dict(arrowstyle="-", color="black", lw=0.6))

    ax.plot([rail_x0 + 5, rail_x1 - 5], [AXIS_Z, AXIS_Z], color=DIM, lw=0.7, ls=(0, (10, 3, 2, 3)))
    ax.text(rail_x1 - 6, AXIS_Z + 2.5, "optical axis", fontsize=8, color=DIM, ha="right")

    # horizontal dimensions under the rail
    dim_h(ax, film_x, lens_x, -32, "v = f(1+m) = %.1f" % V, ext_from=-20)
    dim_h(ax, lens_x, screen_x, -32, "u = f(1+1/m) = %.1f" % U, ext_from=-20)
    dim_h(ax, film_x, screen_x, -46, "film-to-screen track D = u + v = %.1f (thin-lens estimate)" % D, off=-1.2, ext_from=-20)
    dim_h(ax, rail_x0, rail_x1, -62, "2020 rail length 700 (recommended; 650-750 acceptable)", off=-1.2)

    # axis height at the left, outside the rail
    xd = rail_x0 - 14
    dim_v(ax, 0, AXIS_Z, xd, "axis above rail top = camera_optical_axis_z + 8 = %.0f (placeholder)" % AXIS_Z,
          off=-2, fs=8)
    ax.plot([xd, sled_x0], [0, 0], color=DIM, lw=0.4, ls=(0, (3, 2)))
    ax.plot([xd, rail_x0 + 5], [AXIS_Z, AXIS_Z], color=DIM, lw=0.4, ls=(0, (3, 2)))
    ax.annotate("", xy=(rail_x0 - 5, SLED_T), xytext=(rail_x0 - 5, AXIS_Z),
                arrowprops=dict(arrowstyle="<->", color=DIM, lw=0.8))
    ax.text(rail_x0 - 3.5, (SLED_T + AXIS_Z) / 2, "camera_optical_axis_z\nVERIFY ON UNIT", fontsize=7.5, color=DIM, va="center")

    ax.set_xlim(rail_x0 - 30, rail_x1 + 8)
    ax.set_ylim(-74, PLATE_TOP + 34)

    # ---------------- top view ----------------
    ax = fig.add_axes([0.03, 0.17, 0.95, 0.31])
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("TOP VIEW", loc="left", fontsize=12, weight="bold")

    half = RAIL_SPACING / 2
    for s in (-1, 1):
        ax.add_patch(Rectangle((rail_x0, s * half - 10), rail_x1 - rail_x0, 20, fc="#d9d9d9", ec="black", lw=LW))
    for cx in (-95, 240, 575):
        ax.add_patch(Rectangle((cx - 10, -half - 10), 20, RAIL_SPACING + 20, fc="#c8c8c8", ec="black", lw=0.6))
    ax.text(240, 0, "cross member", ha="center", va="center", fontsize=7.5, rotation=90)

    sw = RAIL_SPACING + 20 + 32
    ax.add_patch(Rectangle((sled_x0, -sw / 2), sled_x1 - sled_x0, sw, fc="#f2c14e", ec="black", lw=LW, alpha=0.9))
    ax.add_patch(Rectangle((sled_x0, -sw / 2), 5, sw, fc="#d9a520", ec="black", lw=0.6))
    ax.text(sled_x0 + 2.5, -sw / 2 - 3, "rear lip", ha="center", va="top", fontsize=7)

    ax.add_patch(Rectangle((body_x0, -157 / 2), flange - body_x0, 157, fc="#2b2b2b", ec="black", lw=LW))
    ax.text(17, 0, "New F-1 +\nAE Motor\nDrive FN", ha="center", va="center", fontsize=8, color="white")
    ax.plot([0, 0], [-82, 82], color="#00a0a0", lw=1.2, ls=(0, (4, 2)))
    ax.add_patch(Rectangle((flange, -35.15), lens_front - flange, 70.3, fc="#3a3a3a", ec="black", lw=LW))
    ax.text((flange + lens_front) / 2, 0, "FD 100/4 Macro", ha="center", va="center", fontsize=8, color="white")

    ax.plot([lens_front + 3, collar_back], [30, 40], color="black", lw=LW)
    ax.plot([lens_front + 3, collar_back], [-30, -40], color="black", lw=LW)
    ax.text((lens_front + collar_back) / 2, 0, "light shroud", ha="center", va="center", fontsize=9)

    ax.add_patch(Rectangle((screen_x - 2.9, -PLATE_W / 2), 11.6, PLATE_W, fc="#555555", ec="black", lw=LW))
    ax.add_patch(Rectangle((screen_x - 24.9, -55.5), 22, 111, fc="#777777", ec="black", lw=0.6))
    ax.add_patch(Rectangle((screen_x - 30.9, -57), 6, 114, fc="#777777", ec="black", lw=0.6))
    ax.add_patch(Rectangle((screen_x, -PANEL_W / 2), 8.7, PANEL_W, fc="#caa52a", ec="black", lw=LW))
    ax.add_patch(Rectangle((screen_x + 8.7, -PLATE_W / 2), PLATE_T, PLATE_W, fc="#f2c14e", ec="black", lw=LW))
    ax.add_patch(Rectangle((screen_x + 8.7 + PLATE_T, -BASE_W / 2), BASE_LEN, BASE_W, fc="#f2c14e", ec="black", lw=LW, alpha=0.8))
    ax.plot([rail_x0 + 5, rail_x1 - 5], [0, 0], color=DIM, lw=0.7, ls=(0, (10, 3, 2, 3)))

    xr = screen_x + 8.7 + PLATE_T + BASE_LEN + 14
    dim_v(ax, -PANEL_W / 2, PANEL_W / 2, xr, "panel 140.4", off=1.5, fs=8, ext_from=screen_x + 8.7)
    dim_v(ax, -CROP_W / 2, CROP_W / 2, xr + 20, "3:2 crop 103.0", off=1.5, fs=8, ext_from=screen_x)
    dim_v(ax, -half, half, rail_x0 + 16, "rail centres 60 (DESIGN)", off=-1.5, fs=8, ext_from=rail_x0)
    ax.set_xlim(rail_x0 - 30, xr + 46)
    # wide enough for the camera body (157) and the carrier plate (164.4)
    ax.set_ylim(-PLATE_W / 2 - 10, PLATE_W / 2 + 6)

    notes = (
        "Notes:\n"
        "1. Magnification m = 36.0 / 103.0 = %.4f (reduction 1:%.2f). Thin lens, f = 100 mm:  object distance u = f(1+1/m) = %.1f mm,  image distance v = f(1+m) = %.1f mm,  film-to-screen D = %.1f mm.\n"
        "2. For the real multi-element lens the distances are measured from the principal planes, whose separation adds a few cm. Set the final positions by focusing;\n"
        "    the 700 mm rail leaves margin for the sled, the carrier base and focusing travel.\n"
        "3. Optical axis height above the rail top = camera_optical_axis_z + sled_thickness. camera_optical_axis_z (bottom of the AE Motor Drive FN to the lens centre)\n"
        "    is not published by Canon: measure it on your unit and set it in params.scad. Drawn with the placeholder camera_optical_axis_z = 70 mm; drive and body heights are schematic.\n"
        "4. The carrier aligns the centre of the 3:2 crop (= module centre) with the optical axis. Camera and lens outlines are schematic, based on Canon overall dimensions;\n"
        "    the film plane is 42.0 mm behind the FD mount flange (Canon FD flange focal distance). If a focusing rail or quick-release clamp sits under the camera, include its height in camera_optical_axis_z.\n"
        "5. The display-side collar is a tray around the panel: glass front 8.7 mm in front of the carrier plate, collar front wall 2.9 mm in front of the glass, collar front lip 39.6 mm in front of the plate."
    ) % (M, 1 / M, U, V, D)
    fig.text(0.04, 0.145, notes, fontsize=9, va="top", ha="left")
    save(fig, "optical_bench_layout")


# =====================================================================
def carrier_drawing():
    fig = plt.figure(figsize=(18, 12.5))
    title_block(fig, "OpenFilmText - Waveshare 5.5\" HDMI AMOLED (SKU 16103) carrier plate",
                "Front view as seen from the camera   |   side section through a mounting hole   |   panel screws M2.5 x 4 mm MAXIMUM")

    # ---------------- front view ----------------
    ax = fig.add_axes([0.02, 0.04, 0.58, 0.86])
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("FRONT VIEW (from camera)", loc="left", fontsize=12, weight="bold")

    top = PLATE_TOP - AXIS_Z
    bot = PLATE_BOT - AXIS_Z

    # skirt: the plate continued down to the rail top over the base width (with base)
    ax.add_patch(Rectangle((-BASE_W / 2, -AXIS_Z), BASE_W, SKIRT_TOP, fc="#fff4cf", ec="black", lw=LW))
    ax.add_patch(FancyBboxPatch((-PLATE_W / 2 + 4, bot + 4), PLATE_W - 8, top - bot - 8,
                                boxstyle="round,pad=4", fc="#fff4cf", ec="black", lw=LW))
    ax.plot([-BASE_W / 2 + 0.4, BASE_W / 2 - 0.4], [bot, bot], color="#fff4cf", lw=1.6)
    # gussets behind the plate (hidden)
    for s in (-1, 1):
        for gy in (RAIL_SPACING / 2 + 14 - 2, RAIL_SPACING / 2 + 14 + 2):
            ax.plot([s * gy, s * gy], [-AXIS_Z + BASE_T, GUSSET_TOP - AXIS_Z], color=HID, lw=0.6, ls=(0, (4, 2)))
    # base bracket behind
    ax.plot([-BASE_W / 2, BASE_W / 2], [-AXIS_Z, -AXIS_Z], color=HID, lw=0.7, ls=(0, (5, 3)))
    ax.plot([-BASE_W / 2, BASE_W / 2], [-AXIS_Z + BASE_T, -AXIS_Z + BASE_T], color=HID, lw=0.7, ls=(0, (5, 3)))
    for s in (-1, 1):
        ax.plot([s * BASE_W / 2, s * BASE_W / 2], [-AXIS_Z, -AXIS_Z + BASE_T], color=HID, lw=0.7, ls=(0, (5, 3)))
    ax.text(0, -AXIS_Z + BASE_T / 2, "base bracket behind plate, %.0f wide, 2x M5 slots over the 2020 rails" % BASE_W,
            ha="center", va="center", fontsize=7.5, color=HID)

    # front lip
    lg, lw_ = 0.6, 3.0
    ox, oy = PANEL_W / 2 + lg + lw_, PANEL_H / 2 + lg + lw_
    ix, iy = PANEL_W / 2 + lg, PANEL_H / 2 + lg
    ax.add_patch(Rectangle((-ox, -oy), 2 * ox, 2 * oy, fc="none", ec="#666666", lw=0.7))
    ax.add_patch(Rectangle((-ix, -iy), 2 * ix, 2 * iy, fc="none", ec="#666666", lw=0.7))

    # panel outline
    ax.add_patch(FancyBboxPatch((-PANEL_W / 2 + 3, -PANEL_H / 2 + 3), PANEL_W - 6, PANEL_H - 6,
                                boxstyle="round,pad=3", fc="#f6e7a8", ec="black", lw=LW))
    ax.add_patch(Rectangle((-ACTIVE_W / 2, -ACTIVE_H / 2), ACTIVE_W, ACTIVE_H, fc="#fffbea", ec="#444444", lw=0.7))
    ax.add_patch(Rectangle((-CROP_W / 2, -CROP_H / 2), CROP_W, CROP_H, fc="none", ec="#0a7d2c", lw=1.2, ls=(0, (6, 3))))
    ax.text(0, 16, "centred 3:2 crop 103.0 x 68.7\n(1620 x 1080 px)", ha="center", va="center", fontsize=9, color="#0a7d2c")
    ax.text(0, -20, "active area 121.76 x 68.70", ha="center", va="center", fontsize=8, color="#444444")

    for (hx, hz) in HOLES:
        ax.add_patch(Circle((hx, hz), STANDOFF_OD / 2, fc="none", ec="#888888", lw=0.6, ls=(0, (2, 2))))
        ax.add_patch(Circle((hx, hz), 2.9 / 2, fc="white", ec="black", lw=0.8))

    # relief pockets (hidden)
    for b in (HDMI_BOX, AUDIO_BOX):
        ax.add_patch(Rectangle((b[0] - 0.6, b[2] - 0.6), b[1] - b[0] + 1.2, b[3] - b[2] + 1.2,
                               fc="none", ec=HID, lw=0.7, ls=(0, (4, 2))))
    ax.annotate("relief pockets behind panel (dashed):\nHDMI 3.0 deep, audio 1.6 deep",
                xy=((AUDIO_BOX[0] + AUDIO_BOX[1]) / 2, AUDIO_BOX[2] - 0.6),
                xytext=(BASE_W / 2 + 6, bot - 3), fontsize=7.5, color=HID, ha="left", va="top",
                arrowprops=dict(arrowstyle="->", color=HID, lw=0.6))

    # bottom cable notches
    notch_top = PCB_BOTTOM + 1.0
    for c, lab in ((USB_BOTTOM, "USB"), (HDMI_X, "HDMI"), (AUDIO_X, "AUDIO")):
        x0, x1 = c[0] - 3, c[1] + 3
        nb = -AXIS_Z + BASE_T  # with base: through the skirt down to the base top
        ax.add_patch(Rectangle((x0, nb), x1 - x0, notch_top - nb, fc="white", ec="black", lw=0.8))
        ax.text((x0 + x1) / 2, bot + 2.5, lab, ha="center", va="bottom", fontsize=6.5, rotation=90)
    ax.annotate("bottom cable notches, through\nthe skirt down to the base top",
                xy=(USB_BOTTOM[1] + 3, -AXIS_Z + 12), xytext=(BASE_W / 2 + 6, -AXIS_Z + 9), fontsize=7.5,
                ha="left", va="center", arrowprops=dict(arrowstyle="->", color="black", lw=0.6))
    ax.text(0, -AXIS_Z - 6, "skirt: the plate continues down to the rail top over the base width (%.0f); "
            "gussets behind it (dashed) reach %.0f above the plate bottom" % (BASE_W, GUSSET_TOP - PLATE_BOT),
            ha="center", va="top", fontsize=7.5)

    # side cable window (front-view left edge)
    wz0, wz1 = USB_SIDE_Z[0] - 3, USB_SIDE_Z[1] + 3
    ax.add_patch(Rectangle((-PLATE_W / 2, wz0), USB_SIDE_X[0] + PLATE_W / 2, wz1 - wz0, fc="white", ec="black", lw=0.8))
    ax.annotate("side cable window\n(2nd Micro-USB)\nVERIFY ON UNIT", xy=(-PLATE_W / 2 + 6, (wz0 + wz1) / 2),
                xytext=(-PLATE_W / 2 - 22, 52), fontsize=7.5, ha="center",
                arrowprops=dict(arrowstyle="->", color="black", lw=0.6))

    # collar bolt holes
    for sy in (-1, 1):
        for sz in (-1, 1):
            ax.add_patch(Circle((sy * COLLAR_DX, sz * COLLAR_DZ), 1.7, fc="white", ec="black", lw=0.8))
    ax.annotate("4x M3 holes for\nlight-shroud collar", xy=(-COLLAR_DX, COLLAR_DZ), xytext=(-COLLAR_DX + 4, top + 24),
                fontsize=8, ha="center", arrowprops=dict(arrowstyle="->", color="black", lw=0.6))

    ax.plot([-6, 6], [0, 0], color=DIM, lw=0.6)
    ax.plot([0, 0], [-6, 6], color=DIM, lw=0.6)

    # dimensions
    dim_h(ax, -PANEL_W / 2, PANEL_W / 2, top + 7, "module outline 140.40", ext_from=PANEL_H / 2)
    dim_h(ax, -PLATE_W / 2, PLATE_W / 2, top + 16, "carrier plate %.1f" % PLATE_W, ext_from=top)
    dim_v(ax, -PANEL_H / 2, PANEL_H / 2, PLATE_W / 2 + 8, "module 74.76", ext_from=PANEL_W / 2)
    dim_v(ax, bot, top, PLATE_W / 2 + 20, "plate %.1f" % (top - bot), ext_from=PLATE_W / 2)
    dim_v(ax, -AXIS_Z, 0, -PLATE_W / 2 - 34, "centre above rail top = %.0f (placeholder)" % AXIS_Z, off=-2, fs=8,
          ext_from=-BASE_W / 2)

    ax.annotate("8x M2.5 panel standoffs, 2.9 clearance holes\npattern from Waveshare STEP model;\ncheck on your unit before printing",
                xy=(39.75, 25.60), xytext=(14, top + 25), fontsize=8,
                arrowprops=dict(arrowstyle="->", color="black", lw=0.6))

    ax.set_xlim(-PLATE_W / 2 - 46, PLATE_W / 2 + 34)
    ax.set_ylim(-AXIS_Z - 16, top + 38)

    # ---------------- side section ----------------
    ax = fig.add_axes([0.60, 0.47, 0.39, 0.43])
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("SIDE SECTION through mounting hole (enlarged)", loc="left", fontsize=11, weight="bold")

    # horizontal axis = depth. Plate front face at 0, back face at PLATE_T. Camera to the left.
    z0, z1 = -6, 46
    ax.add_patch(Rectangle((0, z0), PLATE_T, z1 - z0, fc="#fff4cf", ec="black", lw=LW))
    # panel: glass front at -8.7, PCB back at -4.0
    ax.add_patch(Rectangle((-8.7, z0), 4.7, z1 - z0, fc="#f6e7a8", ec="black", lw=LW))
    ax.add_patch(Rectangle((-4.0, z0), 1.5, z1 - z0, fc="#d8c070", ec="black", lw=0.5))
    ax.text(-6.35, 6, "AMOLED glass", rotation=90, ha="center", va="center", fontsize=8)
    ax.text(2.5, 2, "plate", rotation=90, ha="center", va="center", fontsize=8)

    hz = 31.13
    # standoff from PCB back (-2.5) to 0
    ax.add_patch(Rectangle((-2.5, hz - STANDOFF_OD / 2), 2.5, STANDOFF_OD, fc="#bbbbbb", ec="black", lw=0.7))
    ax.add_patch(Rectangle((-2.5, hz - 1.25), 2.5, 2.5, fc="white", ec="black", lw=0.5))
    # clearance hole through web, counterbore from back
    ax.add_patch(Rectangle((0, hz - 1.45), CLAMP_WEB, 2.9, fc="white", ec="black", lw=0.5))
    ax.add_patch(Rectangle((CLAMP_WEB, hz - 2.6), PLATE_T - CLAMP_WEB, 5.2, fc="white", ec=HID, lw=0.6))
    # screw: head seated on web at x = clamp web, shank length 4.0 -> tip at 1.6 - 4.0 = -2.4
    ax.add_patch(Rectangle((CLAMP_WEB, hz - 2.3), 2.0, 4.6, fc="#8a8a8a", ec="black", lw=0.6))
    ax.add_patch(Rectangle((-2.4, hz - 1.25), CLAMP_WEB + 2.4, 2.5, fc="#9a9a9a", ec="black", lw=0.6))

    ax.annotate("M2.5 x 4 screw (max)\nhead recessed in counterbore", xy=(CLAMP_WEB + 1.0, hz + 2.3),
                xytext=(10, hz + 8), fontsize=8, arrowprops=dict(arrowstyle="->", color="black", lw=0.6))
    # label left of the panel (camera side), clear of the glass/PCB/plate outlines
    ax.annotate("standoff on\npanel PCB", xy=(-1.2, hz - STANDOFF_OD / 2),
                xytext=(-12.5, hz - 9), ha="right", va="center", fontsize=8,
                arrowprops=dict(arrowstyle="->", color="black", lw=0.6))

    dim_h(ax, 0, PLATE_T, z1 + 3, "plate 5.0", fs=8, ext_from=z1)
    dim_h(ax, 0, CLAMP_WEB, z0 - 4, "", ext_from=z0)
    ax.text(CLAMP_WEB / 2, z0 - 6, "web 1.6", ha="center", va="top", fontsize=8, color=DIM)
    dim_h(ax, -8.7, 0, z0 - 11, "8.70 glass front to standoff rear face", off=-1.2, fs=8, ext_from=z0)
    dim_h(ax, -2.4, CLAMP_WEB, hz - 8.5, "", color=DIM)
    ax.annotate("thread engagement 4.0 - 1.6 = 2.4\n(well below the 4 mm limit)", xy=(-0.4, hz - 8.5),
                xytext=(12, 14), fontsize=8, color=DIM, arrowprops=dict(arrowstyle="->", color=DIM, lw=0.6))

    # the camera is at -X (left in this section): arrow head on the left
    ax.annotate("", xy=(-12, 42), xytext=(-4, 42), arrowprops=dict(arrowstyle="->", color="#333333", lw=0.8))
    ax.text(-12.5, 42, "to camera", ha="right", va="center", fontsize=8)
    ax.set_xlim(-24, 40)
    ax.set_ylim(z0 - 18, z1 + 9)

    # ---------------- notes / hole table ----------------
    rows = "\n".join("  %d   %7.2f  %7.2f" % (i + 1, h[0], h[1]) for i, h in enumerate(HOLES))
    txt = (
        "MOUNTING HOLES (front view, origin = module centre)\n"
        "  #        x       z\n" + rows + "\n\n"
        "WARNING: Waveshare states that mounting screws\n"
        "MUST NOT exceed M2.5 x 4 mm, or the AMOLED panel\n"
        "is damaged. Use M2.5 x 4 screws only. The rear\n"
        "counterbore leaves a 1.6 mm web, so a 4 mm screw\n"
        "enters the standoff only 2.4 mm. Check every screw\n"
        "in the 4.0 mm deep gauge hole in the base bracket.\n\n"
        "The hole pattern is not symmetric: mount the panel\n"
        "with its bottom-edge connectors DOWN (front view).\n\n"
        "VERIFY ON UNIT: hole positions, 2nd Micro-USB plug\n"
        "direction, camera_optical_axis_z, 2020 slot mouth,\n"
        "rail centre spacing."
    )
    fig.text(0.605, 0.44, txt, fontsize=8.8, va="top", family="DejaVu Sans Mono")
    save(fig, "waveshare_16103_carrier_drawing")


if __name__ == "__main__":
    bench_layout()
    carrier_drawing()
