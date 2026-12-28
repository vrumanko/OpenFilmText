#!/usr/bin/env python3
"""Dimensioned drawing of the OpenFilmText light-shroud assembly.

Display-side light-shroud collar -> telescoping shroud (display half + lens half)
-> lens-side 52 mm filter-ring adapter OR lens-side barrel-clamp adapter.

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
PART = "#222222"
REF = "#1f5fbf"
ALT = "#1a7f37"
GREY = "#777777"
FC = "#d0d0d0"
FC2 = "#e6e6e6"

# ---- params.scad defaults ----
collar_open_w, collar_open_h, collar_wall = 105.0, 69.9, 3.0
collar_depth, collar_tube_lip_h, collar_lip_raise = 22.0, 6.0, 1.5
collar_flange_w, collar_flange_h = 164.4, 100.0
panel_w, panel_h = 140.40, 74.76
panel_front, panel_pcb_back = 8.70, 4.00          # glass front / PCB back in front of the carrier plate
collar_pocket_depth = panel_front + 0.5            # 9.2: 0.5 mm air gap in front of the glass
collar_flange_t = collar_pocket_depth + 2.4        # 11.6 tray thickness
pocket_w = panel_w + 2 * 0.6                       # 141.6 panel pocket
lip_pocket_w = panel_w + 2 * (0.6 + 3.0 + 1.0 + 0.4)   # 150.4 register pocket over the carrier lip
carrier_lip_in, carrier_lip_out = panel_w + 2 * 0.6, panel_w + 2 * (0.6 + 3.0 + 1.0)
plate_t = 5.0
baffle_w = collar_open_w + 2 * collar_wall          # 111.0
baffle_h = collar_open_h + 2 * collar_wall          # 75.9
lip_w_out = baffle_w + 2 * collar_lip_raise         # 114.0
lip_h_out = baffle_h + 2 * collar_lip_raise         # 78.9
wall, fit = 2.4, 0.6
Ld, Ll = 180.0, 180.0
spig_od = 96.0
overlap_nom = 40.0
sock_in_w, sock_in_h = lip_w_out + 2 * fit, lip_h_out + 2 * fit
dsock = collar_tube_lip_h + 1.0                    # 7
shoulder = (sock_in_w - (collar_open_w + 2.0)) / 2  # 4.1: 45 degree internal shoulder
sleeve_od, sleeve_lip_od, sleeve_h = 74.0, 79.0, 16.0
ls_in = sleeve_lip_od + 2 * fit                     # 80.2
lsock = 3.0 + 4.0                                  # 7
adapter_h = 24.0
clamp_h = 33.0
clear_d = 49.0
barrel_od = 60.0
ov_zone = overlap_nom + 20                         # 60

asm_nom = Ld + Ll - overlap_nom                    # 320
asm_min = Ld + Ll - ov_zone                        # 300
asm_max = Ld + Ll - 15                             # 345


def dim_h(ax, x0, x1, y, text, off=1.5, fs=8.5, ext_from=None):
    ax.annotate("", xy=(x0, y), xytext=(x1, y),
                arrowprops=dict(arrowstyle="<->", color=DIM, lw=0.8, shrinkA=0, shrinkB=0))
    if text:
        ax.text((x0 + x1) / 2, y + off, text, ha="center", va="bottom" if off >= 0 else "top", fontsize=fs, color=DIM)
    if ext_from is not None:
        for x in (x0, x1):
            ax.plot([x, x], [ext_from, y], color=DIM, lw=0.4, ls=(0, (3, 2)))


def dim_v(ax, y0, y1, x, text, off=1.5, fs=8.5, ext_from=None):
    ax.annotate("", xy=(x, y0), xytext=(x, y1),
                arrowprops=dict(arrowstyle="<->", color=DIM, lw=0.8, shrinkA=0, shrinkB=0))
    ax.text(x + off, (y0 + y1) / 2, text, ha="left" if off >= 0 else "right", va="center",
            fontsize=fs, color=DIM, rotation=90)
    if ext_from is not None:
        for y in (y0, y1):
            ax.plot([ext_from, x], [y, y], color=DIM, lw=0.4, ls=(0, (3, 2)))


fig = plt.figure(figsize=(20, 13.5))
fig.text(0.02, 0.985, "OpenFilmText - light-shroud assembly, display side to lens side",
         fontsize=17, weight="bold", va="top")
fig.text(0.02, 0.955, "light_shroud_collar.scad  |  shroud_tube_tapered.scad (display half + lens half)  |  "
         "lens_shroud_adapter_52mm.scad  OR  lens_shroud_clamp_barrel.scad  |  matte black PETG/PLA  |  design proposal, not yet printed",
         fontsize=10, va="top", color="#333333")
fig.text(0.98, 0.012, "OpenFilmText  |  CERN-OHL-S-2.0  |  units: mm  |  VERIFY ON UNIT values marked *",
         fontsize=8, ha="right", color="#555555")

# ======================= A: assembled section =======================
ax = fig.add_axes([0.03, 0.55, 0.94, 0.37])
ax.set_aspect("equal")
ax.axis("off")
ax.set_title("A  Assembled light shroud, longitudinal section (horizontal plane through the optical axis), nominal 40 mm overlap",
             fontsize=12, loc="left")

# horizontal axis = distance from the carrier plate front face (= rear face of the collar tray),
# toward the lens; vertical axis = horizontal width across the bench. Every part is drawn
# with its WIDTH (Y) in this plane: collar opening 105.0, baffle 111.0, lip 114.0,
# display-half socket 115.2, tube diameters.
s_fl1 = collar_flange_t                          # 11.6
s_baf1 = s_fl1 + collar_depth                    # 33.6
s_lip1 = s_baf1 + collar_tube_lip_h              # 39.6
sd0 = s_lip1 - (dsock + fit)                     # 32.0: lip edge seats on the 45 degree shoulder
sd1 = sd0 + Ld                                   # 205
sl0 = sd1 - overlap_nom                          # 165
sl1 = sl0 + Ll                                   # 345
s_sleeve_front = sl1 - lsock                     # 338
s_sleeve_back = s_sleeve_front - sleeve_h
s_adapt_rear = s_sleeve_front - adapter_h

def band(x0, x1, outer0, outer1, inner0, inner1, fc):
    """Wall between x0 and x1; outer/inner are full widths (or diameters) at each end."""
    for sg in (-1, 1):
        pts = [(x0, sg * outer0 / 2), (x1, sg * outer1 / 2), (x1, sg * inner1 / 2), (x0, sg * inner0 / 2)]
        ax.add_patch(Polygon(pts, closed=True, fc=fc, ec=PART, lw=0.9))

def block(x0, x1, inner, outer, fc):
    for sg in (-1, 1):
        ax.add_patch(Rectangle((x0, min(sg * inner / 2, sg * outer / 2)), x1 - x0, abs(outer - inner) / 2,
                               fc=fc, ec=PART, lw=0.9))

# carrier plate with its front lip, and the panel (glass + PCB) in the collar pocket
ax.add_patch(Rectangle((-plate_t, -collar_flange_w / 2), plate_t, collar_flange_w, fill=False, ec=REF, lw=0.8, ls=(0, (4, 2))))
block(0, 2.0, carrier_lip_in, carrier_lip_out, "none")
ax.add_patch(Rectangle((panel_pcb_back, -panel_w / 2), panel_front - panel_pcb_back, panel_w, fc="#f6e7a8", ec=REF, lw=0.8))
ax.text(-8, 0, "carrier plate + Waveshare 16103 (glass front at 8.7)", rotation=90, ha="center", va="center", fontsize=7.5, color=REF)

# display-side collar (tray): register pocket 0-2.3, panel pocket 0-9.2, front wall 9.2-11.6
for sg in (-1, 1):
    prof = [(0, lip_pocket_w / 2), (2.3, lip_pocket_w / 2), (2.3, pocket_w / 2), (collar_pocket_depth, pocket_w / 2),
            (collar_pocket_depth, collar_open_w / 2), (s_baf1, collar_open_w / 2), (s_baf1, baffle_w / 2 - 1.6),
            (s_lip1, baffle_w / 2 - 1.6), (s_lip1, lip_w_out / 2), (s_baf1, lip_w_out / 2),
            (s_baf1 - (lip_w_out - baffle_w) / 2, baffle_w / 2),  # 45 degree chamfer under the lip
            (s_fl1, baffle_w / 2), (s_fl1, collar_flange_w / 2), (0, collar_flange_w / 2)]
    ax.add_patch(Polygon([(x, sg * h) for x, h in prof], closed=True, fc=FC, ec=PART, lw=0.9))

# display half
sock_ow = sock_in_w + 2 * wall
stop_w = collar_open_w + 2.0
spig_len = ov_zone
s_spig = sd1 - spig_len
block(sd0, sd0 + dsock, sock_in_w, sock_ow, FC2)
band(sd0 + dsock, sd0 + dsock + shoulder, sock_ow, sock_ow, sock_in_w, stop_w, FC2)
band(sd0 + dsock + shoulder, s_spig, sock_ow, spig_od, stop_w, spig_od - 2 * wall, FC2)
block(s_spig, sd1, spig_od - 2 * wall, spig_od, FC2)

# lens half
ov_in = spig_od + 2 * fit
ov_out = ov_in + 2 * wall
ls_out = ls_in + 2 * wall
ls_stop = sleeve_lip_od - 4.0
s_lsock = sl1 - lsock
block(sl0, sl0 + ov_zone, ov_in, ov_out, "#bdbdbd")
band(sl0 + ov_zone, s_lsock, ov_out, ls_out, ov_in, ls_stop, "#bdbdbd")
block(s_lsock, sl1, ls_in, ls_out, "#bdbdbd")

# lens-side 52 mm filter-ring adapter
ri, rc, rl = clear_d / 2, sleeve_od / 2, sleeve_lip_od / 2
for sg in (-1, 1):
    prof = [(s_sleeve_front, ri), (s_sleeve_front, rl), (s_sleeve_front - 3, rl), (s_sleeve_front - 5.5, rc),
            (s_sleeve_back, rc), (s_adapt_rear + 1.65, 30.65), (s_adapt_rear, 30.65), (s_adapt_rear, 27.65),
            (s_adapt_rear + 5, 27.65), (s_adapt_rear + 8.15, ri)]
    ax.add_patch(Polygon([(x, sg * h) for x, h in prof], closed=True, fc=FC, ec=PART, lw=0.9))
ax.add_patch(Rectangle((s_adapt_rear - 1, -27.5), 6, 55, fill=False, ec=REF, lw=0.8, ls=(0, (4, 2))))

ax.add_patch(Rectangle((s_adapt_rear - 46, -barrel_od / 2), 45, barrel_od, fill=False, ec=GREY, lw=0.9, ls=(0, (4, 2))))
ax.text(s_adapt_rear - 23.5, -12, "FD 100/4\nMacro\nbarrel *", ha="center", va="center", fontsize=7.5, color=GREY)
ax.plot([-8, s_adapt_rear - 48], [0, 0], color=REF, lw=0.6, ls=(0, (6, 2, 1, 2)))
dim_h(ax, 0, s_fl1, collar_flange_w / 2 + 4, "11.6 tray", off=1.0, fs=7.5)

ax.text(sd0 + 70, 0, "display half\n(rectangular socket -> round spigot)", fontsize=8.5, ha="center", va="center")
ax.text(sl0 + 42, 12, "lens half\n(round overlap socket -> round lens socket)", fontsize=8.5, ha="center", va="center")
ax.text(20, -collar_flange_w / 2 - 5, "display-side collar", ha="center", va="top", fontsize=8)
ax.text(s_sleeve_front - 12, rl + 10, "lens-side adapter\n(52 mm ring shown;\nbarrel clamp alternative)", fontsize=8, ha="center", va="bottom")

ax.annotate("", xy=(sl0, -ov_out / 2 - 6), xytext=(sd1, -ov_out / 2 - 6),
            arrowprops=dict(arrowstyle="<->", color=ALT, lw=1.0))
ax.text((sl0 + sd1) / 2, -ov_out / 2 - 8, "overlap 40 nominal (15-60)", ha="center", va="top", fontsize=8, color=ALT)
dim_h(ax, sd0, sl1, collar_flange_w / 2 + 12, f"{asm_nom:.0f} assembled, nominal overlap   (range {asm_min:.0f}-{asm_max:.0f})")
dim_h(ax, sd0, sd1, -collar_flange_w / 2 - 14, "180.0 display half", off=-4.5)
dim_h(ax, sl0, sl1, -collar_flange_w / 2 - 26, "180.0 lens half", off=-4.5)
ax.set_xlim(-22, sl1 + 30)
ax.set_ylim(-collar_flange_w / 2 - 38, collar_flange_w / 2 + 22)

# ======================= B: display-side collar front view =======================
ax = fig.add_axes([0.03, 0.06, 0.27, 0.44])
ax.set_aspect("equal")
ax.axis("off")
ax.set_title("B  Display-side collar, front view", fontsize=12, loc="left")
ax.add_patch(Rectangle((-collar_flange_w / 2, -collar_flange_h / 2), collar_flange_w, collar_flange_h, fill=False, ec=PART, lw=1.2))
ax.add_patch(Rectangle((-lip_w_out / 2, -lip_h_out / 2), lip_w_out, lip_h_out, fc=FC, ec=PART, lw=1.0))
ax.add_patch(Rectangle((-baffle_w / 2, -baffle_h / 2), baffle_w, baffle_h, fill=False, ec=PART, lw=0.8, ls=(0, (4, 2))))
ax.add_patch(Rectangle((-collar_open_w / 2, -collar_open_h / 2), collar_open_w, collar_open_h, fc="white", ec=PART, lw=1.0))
ax.add_patch(Rectangle((-pocket_w / 2, -(panel_h + 1.2) / 2), pocket_w, panel_h + 1.2, fill=False, ec=REF, lw=0.7, ls=(0, (3, 2))))
ax.text(0, 0, "opening\n105.0 x 69.9", ha="center", va="center", fontsize=8)
ax.text(0, -(panel_h + 1.2) / 2 + 2.5, "panel pocket behind, 141.6 x 76.0, 9.2 deep (hidden)", ha="center", va="bottom", fontsize=6.5, color=REF)
for sx in (-1, 1):
    for sy in (-1, 1):
        ax.add_patch(Circle((sx * (140.4 / 2 + 6), sy * 44.0), 1.7, fill=False, ec=PART, lw=0.8))
dim_h(ax, -collar_flange_w / 2, collar_flange_w / 2, collar_flange_h / 2 + 6, "164.4", ext_from=collar_flange_h / 2)
dim_h(ax, -lip_w_out / 2, lip_w_out / 2, -collar_flange_h / 2 - 7, "114.0 raised lip", off=-4.5, ext_from=-lip_h_out / 2)
dim_h(ax, -baffle_w / 2, baffle_w / 2, -collar_flange_h / 2 - 16, "111.0 baffle", off=-4.5, ext_from=-baffle_h / 2)
dim_v(ax, -lip_h_out / 2, lip_h_out / 2, collar_flange_w / 2 + 6, "78.9 lip", ext_from=lip_w_out / 2)
dim_v(ax, -collar_flange_h / 2, collar_flange_h / 2, -collar_flange_w / 2 - 7, "100.0", off=-2.0, ext_from=-collar_flange_w / 2)
ax.text(0, -collar_flange_h / 2 - 31, "lip is 1.5 proud of the baffle on every side,\nwith a 45 deg chamfer underneath (no support)",
        ha="center", va="top", fontsize=8, color=PART)
ax.set_xlim(-collar_flange_w / 2 - 16, collar_flange_w / 2 + 18)
ax.set_ylim(-collar_flange_h / 2 - 46, collar_flange_h / 2 + 14)

# ======================= C: lens-side adapters =======================
ax = fig.add_axes([0.33, 0.06, 0.36, 0.44])
ax.set_aspect("equal")
ax.axis("off")
ax.set_title("C  Lens-side adapters, same 74 mm shroud sleeve", fontsize=12, loc="left")

def sleeve_profile(cx, z0_sleeve, top):
    r_i = clear_d / 2
    rc = sleeve_od / 2
    rl = sleeve_lip_od / 2
    return r_i, rc, rl

# left: 52 mm adapter cross-section
cx = 0
z_top = adapter_h
ri, rc, rl = clear_d / 2, sleeve_od / 2, sleeve_lip_od / 2
prof = [(ri, z_top), (rl, z_top), (rl, z_top - 3), (rc, z_top - 5.5),
        (rc, z_top - 6), (rc - 1.2, z_top - 7.2), (rc - 1.2, z_top - 10.2), (rc, z_top - 10.2),
        (rc, 8), (30.65, 1.65), (30.65, 0), (27.65, 0), (27.65, 5), (ri, 8.15)]
poly = [(cx + x, z) for x, z in prof] + [(cx - x, z) for x, z in reversed(prof)]
ax.add_patch(Polygon(poly, closed=True, fc=FC, ec=PART, lw=1.1))
ax.add_patch(Rectangle((cx - 27.5, -1), 55, 6, fill=False, ec=REF, lw=0.8, ls=(0, (4, 2))))
ax.text(cx, 2.2, "52 mm ring *", ha="center", va="center", fontsize=7, color=REF)
ax.text(cx, -8, "C1  52 mm filter-ring adapter\n(glued donor ring)", ha="center", va="top", fontsize=8.5)
dim_h(ax, cx - rl, cx + rl, z_top + 4, "79.0 over lip", ext_from=z_top)
dim_v(ax, 0, z_top, cx - rl - 6, "24.0", off=-2.0, ext_from=cx - 30.65)

# right: barrel clamp
cx2 = 105
z_top2 = clamp_h
bore = barrel_od + 0.4
clamp_od = bore + 8
prof2 = [(ri, z_top2), (rl, z_top2), (rl, z_top2 - 3), (rc, z_top2 - 5.5),
         (rc, z_top2 - 6), (rc - 1.2, z_top2 - 7.2), (rc - 1.2, z_top2 - 10.2), (rc, z_top2 - 10.2),
         (rc, 17), (clamp_od / 2, 17 - (rc - clamp_od / 2)), (clamp_od / 2, 0), (bore / 2, 0), (bore / 2, 14),
         (ri, 14 + (bore / 2 - ri))]
poly2 = [(cx2 + x, z) for x, z in prof2] + [(cx2 - x, z) for x, z in reversed(prof2)]
ax.add_patch(Polygon(poly2, closed=True, fc=FC, ec=PART, lw=1.1))
# lugs schematic on +x
lug_x0 = cx2 + clamp_od / 2 - 1
lug_x1 = cx2 + clamp_od / 2 + 5.5 + 4
ax.add_patch(Rectangle((lug_x0, 0), lug_x1 - lug_x0, 12, fc=FC, ec=PART, lw=0.9))
ax.plot([cx2 + clamp_od / 2 + 5.5], [6], marker="o", ms=4, mfc="white", mec=PART)
ax.text(lug_x1 + 1.5, 6, "M3 x 16\n+ nut", fontsize=7.5, va="center")
ax.text(cx2 + clamp_od / 2 + 5.5, 13.5, "lugs at +Y and -Y\nbeside the slit", fontsize=6.5, ha="center", va="bottom")
ax.add_patch(Rectangle((cx2 - barrel_od / 2, -12), barrel_od, 12, fill=False, ec=GREY, lw=0.8, ls=(0, (4, 2))))
ax.text(cx2, -6, "barrel OD 60 *", ha="center", va="center", fontsize=7, color=GREY)
ax.text(cx2, -17, "C2  barrel-clamp adapter\n(slip-on, no donor ring)", ha="center", va="top", fontsize=8.5)
dim_v(ax, 0, z_top2, cx2 - clamp_od / 2 - 7, "33.0", off=-2.0, ext_from=cx2 - clamp_od / 2)
dim_h(ax, cx2 - rc, cx2 + rc, z_top2 + 4, "74.0 sleeve", ext_from=z_top2)
ax.annotate("", xy=(cx + rl + 3, z_top + 12), xytext=(cx + rl + 3, z_top + 4), arrowprops=dict(arrowstyle="->", color=REF, lw=0.9))
ax.text(cx + rl + 5, z_top + 9, "to display", fontsize=7.5, color=REF, va="center")
ax.set_xlim(-52, 165)
ax.set_ylim(-30, 46)

# ======================= D: notes =======================
ax = fig.add_axes([0.71, 0.05, 0.28, 0.46])
ax.axis("off")
ax.set_title("D  Notes", fontsize=12, loc="left")
notes = (
    "Assembly order (display -> lens)\n"
    "1. Display-side collar (tray, 11.6 thick) over the\n"
    "   panel onto the carrier lip, 4x M3 x 20 + nut\n"
    "   (M3 x 25 with the kinematic stage). The glass\n"
    "   sits 0.5 mm behind the collar front wall.\n"
    "2. Display half: rectangular socket over the\n"
    "   raised collar lip until the lip edge seats on\n"
    "   the 45 deg internal shoulder. Secure with a\n"
    "   rubber band or tape.\n"
    "3. Lens half: overlap socket slides over the\n"
    "   96.0 spigot of the display half. Slide to set\n"
    "   the length; nominal overlap 40 (15-60).\n"
    "4. Lens end of the lens half over the lip of the\n"
    "   74 mm lens-side shroud sleeve; band in the\n"
    "   sleeve groove.\n"
    "\n"
    "Lens-side adapter: choose one\n"
    "- C1 lens_shroud_adapter_52mm: bond a\n"
    "  commercial 52 mm metal filter / step-up ring\n"
    "  into the rear socket, screw it onto the lens.\n"
    "- C2 lens_shroud_clamp_barrel: slip the split\n"
    "  ring over the lens front barrel and tighten\n"
    "  1x M3 x 16 + M3 nut. No glue, filter thread free.\n"
    "  * measure lens_front_barrel_od first.\n"
    "\n"
    "Shroud halves: print upright, no supports,\n"
    "<= 190 mm tall: display half socket end down,\n"
    "lens half overlap socket end down; 220 x 220 bed.\n"
    "Adapters: rear face down, no supports (45 deg\n"
    "cones). Collar: pocket face down, supports only\n"
    "inside the panel pocket.\n"
    "Line glossy inner surfaces with matte flocking.\n"
    "Close the New F-1 eyepiece shutter during\n"
    "dark-shroud Bulb exposures."
)
ax.text(0.0, 0.98, notes, va="top", ha="left", fontsize=8.6, family="DejaVu Sans")

png = os.path.join(OUT, "light_shroud_assembly_drawing.png")
svg = os.path.join(OUT, "light_shroud_assembly_drawing.svg")
fig.savefig(svg)
cairosvg.svg2png(url=svg, write_to=png, output_width=2400)
print(png)
print(svg)
