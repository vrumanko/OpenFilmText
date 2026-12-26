#!/usr/bin/env python3
"""Dimensioned drawing of hardware/cad/electronics_bracket_2020.scad.

Dimensions mirror hardware/cad/params.scad.

SPDX-License-Identifier: CERN-OHL-S-2.0
Copyright (c) 2026 Vladimir Rumanko / BLUEGEM
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon
import cairosvg

OUT = os.path.dirname(os.path.abspath(__file__))
DIM = "#b00020"
BOARD = "#1f5fbf"
RAIL = "#777777"

# params.scad
rpi_l, rpi_w = 85.0, 56.0
rpi_px, rpi_py, inset = 58.0, 49.0, 3.5
trig_l, trig_w = 50.0, 35.0
trig_px, trig_py = 42.0, 27.0
plate_t, flange_t, flange_h = 5.0, 5.0, 24.0
gap, margin = 10.0, 6.0
rpi_so_h, rpi_so_od = 5.0, 6.0
trig_so_h, trig_so_od = 5.0, 7.0
slot_mouth = 6.0

pi_x0, pi_y0 = margin, margin
trig_x0 = pi_x0 + 4.0
trig_y0 = pi_y0 + rpi_w + gap
plate_x1 = pi_x0 + rpi_l + 8.0
plate_y1 = trig_y0 + trig_w + margin
flange_x1 = plate_x1 + flange_t
tongue_p = 1.6
tongue_w = slot_mouth - 0.6
tongue_zc = plate_t + 10.0

pi_holes = [(pi_x0 + inset, pi_y0 + inset), (pi_x0 + inset + rpi_px, pi_y0 + inset),
            (pi_x0 + inset, pi_y0 + inset + rpi_py), (pi_x0 + inset + rpi_px, pi_y0 + inset + rpi_py)]
txi, tyi = (trig_l - trig_px) / 2, (trig_w - trig_py) / 2
trig_holes = [(trig_x0 + txi, trig_y0 + tyi), (trig_x0 + txi + trig_px, trig_y0 + tyi),
              (trig_x0 + txi, trig_y0 + tyi + trig_py), (trig_x0 + txi + trig_px, trig_y0 + tyi + trig_py)]


def dim_h(ax, x0, x1, y, text, off=1.2, fs=9, ext_from=None):
    ax.annotate("", xy=(x0, y), xytext=(x1, y),
                arrowprops=dict(arrowstyle="<->", color=DIM, lw=0.8, shrinkA=0, shrinkB=0))
    ax.text((x0 + x1) / 2, y + off, text, ha="center", va="bottom" if off >= 0 else "top", fontsize=fs, color=DIM)
    if ext_from is not None:
        for x in (x0, x1):
            ax.plot([x, x], [ext_from, y], color=DIM, lw=0.4, ls=(0, (3, 2)))


def dim_v(ax, y0, y1, x, text, off=1.5, fs=9, ext_from=None):
    ax.annotate("", xy=(x, y0), xytext=(x, y1),
                arrowprops=dict(arrowstyle="<->", color=DIM, lw=0.8, shrinkA=0, shrinkB=0))
    ax.text(x + off, (y0 + y1) / 2, text, ha="left" if off >= 0 else "right", va="center",
            fontsize=fs, color=DIM, rotation=90)
    if ext_from is not None:
        for y in (y0, y1):
            ax.plot([ext_from, x], [y, y], color=DIM, lw=0.4, ls=(0, (3, 2)))


fig = plt.figure(figsize=(18, 12))
fig.text(0.02, 0.978, "OpenFilmText - electronics bracket 2020 (Raspberry Pi 4/5 + trigger PCB)", fontsize=17, weight="bold", va="top")
fig.text(0.02, 0.948, "electronics_bracket_2020.scad  |  side-mounted on one 2020 rail  |  print back face down, no supports  |  matte black PETG/PLA",
         fontsize=10, va="top", color="#333333")
fig.text(0.98, 0.010, "OpenFilmText  |  CERN-OHL-S-2.0  |  units: mm  |  design proposal, not yet printed",
         fontsize=8, ha="right", color="#555555")

# ---------------- top view ----------------
ax = fig.add_axes([0.05, 0.07, 0.55, 0.84])
ax.set_aspect("equal")
ax.axis("off")
ax.set_title("Top view (boards dashed)", fontsize=12, loc="left")
ax.add_patch(Rectangle((0, 0), plate_x1, plate_y1, fill=False, lw=1.4, ec="black"))
ax.add_patch(Rectangle((plate_x1, 0), flange_t, plate_y1, fill=True, fc="#dddddd", ec="black", lw=1.2))
ax.add_patch(Rectangle((flange_x1, plate_y1 / 2 - 15), tongue_p, 30, fill=True, fc="#bbbbbb", ec="black", lw=0.8))
# M5 slots in flange (seen from top as slots along Y? they are horizontal through flange along X, elongated along Y)
for y in (plate_y1 * 0.22, plate_y1 * 0.78):
    ax.add_patch(Rectangle((plate_x1, y - 6), flange_t, 12, fill=False, ec="black", lw=0.6, ls=(0, (2, 2))))

# boards
ax.add_patch(Rectangle((pi_x0, pi_y0), rpi_l, rpi_w, fill=False, ec=BOARD, lw=1.2, ls=(0, (5, 3))))
ax.add_patch(Rectangle((trig_x0, trig_y0), trig_l, trig_w, fill=False, ec=BOARD, lw=1.2, ls=(0, (5, 3))))
ax.text(pi_x0 + rpi_l / 2, pi_y0 + rpi_w / 2 - 4, "Raspberry Pi 4/5\n85 x 56", ha="center", va="center", fontsize=10, color=BOARD)
ax.text(trig_x0 + trig_l / 2, trig_y0 + trig_w / 2 + 1.0, "Trigger PCB  50 x 35", ha="center", va="center", fontsize=10, color=BOARD)
# GPIO header strip on Pi top edge, J1 on trigger bottom edge
ax.add_patch(Rectangle((pi_x0 + 7, pi_y0 + rpi_w - 5.5), 51, 5.0, fill=False, ec=BOARD, lw=0.7))
ax.text(pi_x0 + 32, pi_y0 + rpi_w - 3.0, "GPIO header (pin 1 near left)", ha="center", va="center", fontsize=7.5, color=BOARD)
ax.add_patch(Rectangle((trig_x0 + 19.5, trig_y0 + 1.0), 6.5, 3.5, fill=False, ec=BOARD, lw=0.7))
ax.text(trig_x0 + trig_l + 1.5, trig_y0 + 3.0, "J1", ha="left", va="center", fontsize=8, color=BOARD)
ax.annotate("", xy=(trig_x0 + 22.5, trig_y0 + 1.0), xytext=(pi_x0 + 20, pi_y0 + rpi_w - 0.5),
            arrowprops=dict(arrowstyle="<->", color="#0a7d2c", lw=1.0))
ax.text(trig_x0 + 30, (trig_y0 + pi_y0 + rpi_w) / 2, "2-wire jumper\n< 5 cm", fontsize=8, color="#0a7d2c", va="center")
# jack on trigger outer edge
ax.add_patch(Rectangle((trig_x0 + 35.5, trig_y0 + trig_w - 3.0), 5.0, 3.0, fill=False, ec=BOARD, lw=0.7))
ax.text(trig_x0 + 38, plate_y1 + 1.5, "J2 2.5 mm jack, plug exits outward", ha="center", va="bottom", fontsize=8, color=BOARD)
ax.text(pi_x0 + rpi_l / 2, pi_y0 - 1.5, "USB-C / micro HDMI edge (Pi 4) - open", ha="center", va="top", fontsize=8, color=BOARD)
ax.text(pi_x0 - 1.5, pi_y0 + rpi_w / 2, "microSD edge - open", ha="right", va="center", fontsize=8, color=BOARD, rotation=90)

for (x, y) in pi_holes:
    ax.add_patch(Circle((x, y), rpi_so_od / 2, fill=False, ec="black", lw=0.8))
    ax.add_patch(Circle((x, y), 2.9 / 2, fill=False, ec="black", lw=0.6))
for (x, y) in trig_holes:
    ax.add_patch(Circle((x, y), trig_so_od / 2, fill=False, ec="black", lw=0.8))
    ax.add_patch(Circle((x, y), 3.4 / 2, fill=False, ec="black", lw=0.6))

# dimensions
dim_h(ax, 0, plate_x1, -12, f"{plate_x1:.1f}", off=-1.0, ext_from=0)
dim_h(ax, 0, flange_x1 + tongue_p, -20, f"{flange_x1 + tongue_p:.1f} overall", off=-1.0, ext_from=0)
dim_h(ax, pi_holes[0][0], pi_holes[1][0], pi_y0 + 20, "58.0", ext_from=pi_holes[0][1])
dim_v(ax, pi_holes[0][1], pi_holes[2][1], pi_x0 + 30, "49.0", ext_from=pi_holes[0][0])
dim_h(ax, trig_holes[0][0], trig_holes[1][0], trig_y0 + trig_w / 2 - 6, "42.0", off=-1.0, ext_from=trig_holes[0][1])
dim_v(ax, trig_holes[0][1], trig_holes[2][1], trig_x0 + trig_l - 8, "27.0", ext_from=trig_holes[1][0])
dim_v(ax, 0, plate_y1, -10, f"{plate_y1:.1f}", off=-1.5, ext_from=0)
dim_v(ax, pi_y0 + rpi_w, trig_y0, pi_x0 + rpi_l + 3, "10.0", off=1.0)
dim_h(ax, pi_x0, pi_x0 + rpi_l, pi_y0 + 8, "85.0", ext_from=pi_y0)
dim_h(ax, trig_x0, trig_x0 + trig_l, trig_y0 + 8.5, "50.0", off=0.6, ext_from=trig_y0)
ax.text(plate_x1 + flange_t / 2, plate_y1 + 3, "flange", ha="center", fontsize=8)
ax.text(flange_x1 + tongue_p + 1.5, plate_y1 / 2, "slot tongue", va="center", ha="left", fontsize=8, rotation=90)
ax.set_xlim(-24, flange_x1 + 16)
ax.set_ylim(-28, plate_y1 + 12)

# ---------------- side view along rail (looking along X) ----------------
ax2 = fig.add_axes([0.62, 0.50, 0.36, 0.40])
ax2.set_aspect("equal")
ax2.axis("off")
ax2.set_title("End view (looking along the rail)", fontsize=12, loc="left")
# rail on the right of flange
ax2.add_patch(Rectangle((flange_x1 + tongue_p, 0), 20, 20, fill=True, fc="#eeeeee", ec=RAIL, lw=1.2))
ax2.text(flange_x1 + tongue_p + 10, 10, "2020\nrail", ha="center", va="center", fontsize=9, color=RAIL)
ax2.add_patch(Rectangle((0, 0), plate_x1, plate_t, fill=True, fc="#f4f4f4", ec="black", lw=1.2))
ax2.add_patch(Rectangle((plate_x1, 0), flange_t, flange_h, fill=True, fc="#dddddd", ec="black", lw=1.2))
# tongue with 45 degree underside
zb = tongue_zc - tongue_w / 2
zt = tongue_zc + tongue_w / 2
ax2.add_patch(Polygon([(flange_x1, zb - tongue_p), (flange_x1, zt), (flange_x1 + tongue_p, zt),
                       (flange_x1 + tongue_p, zb), (flange_x1, zb - tongue_p)], closed=True, fc="#bbbbbb", ec="black", lw=0.8))
# standoffs and boards (section through Pi holes y and trigger)
for (x, y) in pi_holes[:2]:
    ax2.add_patch(Rectangle((x - rpi_so_od / 2, plate_t), rpi_so_od, rpi_so_h, fill=True, fc="#f4f4f4", ec="black", lw=0.8))
ax2.add_patch(Rectangle((pi_x0, plate_t + rpi_so_h), rpi_l, 1.5, fill=False, ec=BOARD, lw=1.0, ls=(0, (5, 3))))
ax2.text(pi_x0 + 62, plate_t + rpi_so_h + 3.0, "Raspberry Pi", ha="center", fontsize=8, color=BOARD)
# trigger board is behind; show its standoffs dashed
for (x, y) in trig_holes[:2]:
    ax2.add_patch(Rectangle((x - trig_so_od / 2, plate_t), trig_so_od, trig_so_h, fill=False, ec="black", lw=0.7, ls=(0, (3, 2))))
ax2.add_patch(Rectangle((trig_x0, plate_t + trig_so_h), trig_l, 1.6, fill=False, ec=BOARD, lw=0.8, ls=(0, (2, 2))))
ax2.text(trig_x0 + 2, plate_t + trig_so_h + 8.5, "trigger PCB (behind, dashed)", ha="left", fontsize=8, color=BOARD)

dim_v(ax2, plate_t, plate_t + rpi_so_h, pi_x0 - 4, "5.0", off=-1.2, ext_from=pi_x0)
dim_v(ax2, 0, plate_t, -10, "5.0", off=-1.2, ext_from=0)
dim_v(ax2, 0, flange_h, flange_x1 + tongue_p + 24, "24.0", ext_from=flange_x1)
dim_v(ax2, 0, tongue_zc, flange_x1 + tongue_p + 30, "15.0 slot centre", ext_from=flange_x1 + tongue_p + 20)
dim_h(ax2, plate_x1, flange_x1, flange_h + 4, "5.0", ext_from=flange_h)
ax2.set_xlim(-18, flange_x1 + tongue_p + 40)
ax2.set_ylim(-6, flange_h + 12)

# notes
fig.text(0.63, 0.44,
         "Fasteners\n"
         "  4x M2.5 screw + nut - Raspberry Pi to standoffs (through holes dia 2.9)\n"
         "  4x M3 screw + nut - trigger PCB to standoffs (through holes dia 3.4)\n"
         "  2x M5 screw + M5 T-nut - flange to the side slot of one 2020 rail\n\n"
         "Notes\n"
         "  - Pi mounting pattern 58.0 x 49.0 from official Pi 4B / Pi 5 drawings;\n"
         "    holes 3.5 from the left, top and bottom edges.\n"
         "  - Trigger PCB 50.0 x 35.0, M3 holes 42.0 x 27.0 pitch, identical to\n"
         "    electronics/kicad/openfilmtext_trigger/openfilmtext_trigger.kicad_pcb.\n"
         "  - Tongue 5.4 wide enters the 6 mm slot mouth (VERIFY ON UNIT).\n"
         "  - Pi GPIO edge faces trigger PCB J1; keep the 2-wire jumper under 5 cm.\n"
         "  - Nuts sit on the flat back face, which is accessible beside the rail.",
         fontsize=9.5, va="top", family="monospace")

svg = os.path.join(OUT, "electronics_bracket_drawing.svg")
png = os.path.join(OUT, "electronics_bracket_drawing.png")
fig.savefig(svg)
plt.close(fig)
cairosvg.svg2png(url=svg, write_to=png, scale=1.6, background_color="white")
print("wrote", png)
