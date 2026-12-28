#!/usr/bin/env python3
"""Dimensioned drawing of kinematic_tip_tilt_stage.scad and lens_shroud_adapter_52mm.scad.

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
RAIL = "#777777"
SPR = "#1a7f37"

# ---- params.scad (defaults) ----
rail_size, rail_spacing = 20.0, 60.0
carrier_plate_t = 5.0
panel_w, panel_h = 140.40, 74.76
axis_z = 70.0 + 8.0
plate_w = panel_w + 24.0
plate_bot = axis_z - panel_h / 2 - 14.0
plate_top = axis_z + panel_h / 2 + 14.0
collar_dx, collar_dz = panel_w / 2 + 6.0, 44.0
kin_base_t, kin_base_len, kin_base_extra = 6.0, 56.0, 16.0
kin_fixed_t, kin_tilt_t, kin_gap = 5.0, 8.0, 11.0
half_y, kin_bot, kin_top = 86.0, plate_bot, plate_top     # plates follow the carrier / optical axis
# adjustment points (Y, Z) seen from behind: offsets from the optical axis (kin_*_rel in params.scad)
pivot, tip, tilt = (-22.0, axis_z - 8.0), (22.0, axis_z - 8.0), (-22.0, axis_z + 36.0)
nut_trap_depth, nut_t, relief_d, relief_depth = 4.0, 2.4, 4.0, 3.4
adj_len, washer_t = 25.0, 0.5
lever = tip[0] - pivot[0]                                  # 44
travel = lever * 0.0524078                                 # tan(3 deg)
spring_od = 7.0
filter_ring_od, ring_fit, socket_wall = 55.0, 0.3, 3.0
socket_depth, shoulder_t = 5.0, 3.0
clear_d, collar_od, collar_h = 49.0, 74.0, 16.0
lip_h, lip_w, groove_d, groove_w = 2.5, 3.0, 1.2, 3.0
lens_barrel_od = 60.0
base_w = rail_spacing + rail_size + 2 * kin_base_extra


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


fig = plt.figure(figsize=(20, 13))
fig.text(0.02, 0.98, "OpenFilmText - 3-point kinematic tip/tilt stage + 52 mm lens light-shroud adapter",
         fontsize=17, weight="bold", va="top")
fig.text(0.02, 0.95, "kinematic_tip_tilt_stage.scad  |  lens_shroud_adapter_52mm.scad  |  matte black PETG/PLA, no supports  |  design proposal, not yet printed",
         fontsize=10, va="top", color="#333333")
fig.text(0.98, 0.012, "OpenFilmText  |  CERN-OHL-S-2.0  |  units: mm  |  VERIFY ON UNIT values marked *",
         fontsize=8, ha="right", color="#555555")

# ======================= A: stage seen from behind =======================
ax = fig.add_axes([0.035, 0.40, 0.40, 0.50])
ax.set_aspect("equal")
ax.axis("off")
ax.set_title("A  Kinematic stage, view from behind (+X), carrier dashed", fontsize=12, loc="left")
ax.add_patch(Rectangle((-base_w / 2, 0), base_w, kin_base_t, fill=False, lw=0.8, ec=RAIL, ls=(0, (4, 2))))
for s in (-1, 1):
    ax.add_patch(Rectangle((s * rail_spacing / 2 - rail_size / 2, -rail_size), rail_size, rail_size,
                           fill=False, lw=0.8, ec=RAIL))
ax.text(0, -rail_size / 2, "2x 2020", ha="center", va="center", fontsize=7.5, color=RAIL)
ax.add_patch(Rectangle((-half_y, 0), 2 * half_y, kin_top, fill=False, lw=1.5, ec=PART))
ax.add_patch(Rectangle((-plate_w / 2, plate_bot), plate_w, plate_top - plate_bot, fill=False, lw=0.9,
                       ec=REF, ls=(0, (5, 3))))
ax.add_patch(Rectangle((-panel_w / 2, axis_z - panel_h / 2), panel_w, panel_h, fill=False, lw=0.7,
                       ec=REF, ls=(0, (2, 2))))
for sy in (-1, 1):
    for sz in (-1, 1):
        ax.add_patch(Circle((sy * collar_dx, axis_z + sz * collar_dz), 5.5, fill=False, lw=0.9, ec=PART))
        ax.add_patch(Circle((sy * collar_dx, axis_z + sz * collar_dz), 1.7, fill=False, lw=0.6, ec=REF))
for p in (pivot, tip, tilt):
    ax.add_patch(Circle(p, spring_od / 2 + 0.4, fill=False, lw=1.0, ec=SPR))
    ax.add_patch(Circle(p, 1.7, fill=False, lw=0.9, ec=PART))
    ax.plot([p[0]], [p[1]], marker="+", color=PART, ms=6)
ax.plot([pivot[0], tip[0]], [pivot[1], tip[1]], color=DIM, lw=0.7, ls=(0, (6, 3)))
ax.plot([pivot[0], tilt[0]], [pivot[1], tilt[1]], color=DIM, lw=0.7, ls=(0, (6, 3)))
# axes of rotation
ax.plot([pivot[0], pivot[0]], [pivot[1] - 14, tilt[1] + 12], color=SPR, lw=1.0, ls=(0, (2, 2)))
ax.text(pivot[0] + 2.5, tilt[1] + 9.5, "tip axis (vertical)", ha="left", va="center", fontsize=8, color=SPR)
ax.plot([pivot[0] - 12, tip[0] + 14], [pivot[1], pivot[1]], color=SPR, lw=1.0, ls=(0, (2, 2)))
ax.text(pivot[0] - 13, pivot[1], "tilt axis\n(horizontal)", ha="right", va="center", fontsize=8, color=SPR)
ax.text(pivot[0] + 5, pivot[1] + 3, "PIVOT", fontsize=8.5, color=PART, ha="left")
ax.text(tip[0] + 6, tip[1] - 1, "TIP screw\n(rotates about\nvertical axis)", fontsize=8.5, color=PART, ha="left", va="top")
ax.text(tilt[0] + 7, tilt[1], "TILT screw\n(rotates about horizontal axis)", fontsize=8.5, color=PART, ha="left", va="center")
ax.plot([0], [axis_z], marker="+", color=REF, ms=10, mew=1.2)
ax.text(3, axis_z + 3, "optical axis", fontsize=8, color=REF)
dim_h(ax, pivot[0], tip[0], pivot[1] - 13, "%.1f tip lever" % lever, off=-5.0, ext_from=pivot[1])
dim_v(ax, pivot[1], tilt[1], pivot[0] - 10, "%.1f tilt lever" % (tilt[1] - pivot[1]), off=-2.0, ext_from=pivot[0])
dim_h(ax, -half_y, half_y, kin_top + 8, "172.0", ext_from=kin_top)
dim_h(ax, -rail_spacing / 2, rail_spacing / 2, -rail_size - 8, "60.0 rail centres *", off=-4.5, ext_from=-rail_size)
dim_v(ax, 0, axis_z, half_y + 10, "78.0 axis height *", ext_from=0)
dim_v(ax, 0, kin_top, half_y + 24, "%.1f" % kin_top, ext_from=kin_top)
ax.set_xlim(-half_y - 22, half_y + 50)
ax.set_ylim(-rail_size - 18, kin_top + 16)

# ======================= B: vertical section =======================
ax = fig.add_axes([0.47, 0.47, 0.51, 0.43])
ax.set_aspect("equal")
ax.axis("off")
ax.set_title("B  Vertical section through the PIVOT / TILT screws (Y = -22), camera at left", fontsize=12, loc="left")
xt_f = carrier_plate_t
xt_b = xt_f + kin_tilt_t
xf_f = xt_b + kin_gap
xf_b = xf_f + kin_fixed_t
foot_x1 = xf_b + kin_base_len
ax.add_patch(Rectangle((xf_b - 30, -rail_size), foot_x1 - xf_b + 40, rail_size, fill=False, ec=RAIL, lw=0.8))
ax.text(foot_x1 + 2, -rail_size / 2, "2020 rail", fontsize=8, color=RAIL, va="center")
ax.add_patch(Rectangle((xf_b, 0), kin_base_len, kin_base_t, fill=True, fc="#cfcfcf", ec=PART, lw=1.0))
ax.add_patch(Polygon([(xf_b, kin_base_t), (xf_b + kin_base_len - 8, kin_base_t), (xf_b, kin_base_t + 46)],
                     closed=True, fill=False, ec=PART, lw=0.7, ls=(0, (4, 2))))
ax.add_patch(Rectangle((xf_f, 0), kin_fixed_t, kin_top, fill=True, fc="#cfcfcf", ec=PART, lw=1.0))
ax.add_patch(Rectangle((xt_f, kin_bot), kin_tilt_t, kin_top - kin_bot, fill=True, fc="#cfcfcf", ec=PART, lw=1.0))
ax.add_patch(Rectangle((0, plate_bot), carrier_plate_t, plate_top - plate_bot, fill=True, fc="#e2e2e2", ec=PART, lw=1.0))
ax.add_patch(Rectangle((-8.7, axis_z - panel_h / 2), 8.7 - 4.0, panel_h, fill=False, ec=REF, lw=0.8, ls=(0, (4, 2))))
ax.add_patch(Rectangle((-11.6, axis_z - 50.0), 11.6, 100.0, fill=False, ec=PART, lw=0.6, ls=(0, (2, 2))))
ax.text(-14.5, axis_z, "collar tray + Waveshare 16103", ha="center", va="center", fontsize=8, color=REF, rotation=90)
ax.plot([-16, foot_x1], [axis_z, axis_z], color=REF, lw=0.6, ls=(0, (6, 2, 1, 2)))


def spring_h(x0, x1, zc):
    n = 6
    pts = []
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        pts.append((x, zc + (spring_od / 2 if i % 2 else -spring_od / 2)))
    ax.plot([p[0] for p in pts], [p[1] for p in pts], color=SPR, lw=1.0)


tip_x = xf_b + washer_t - adj_len           # 4.5: screw tip inside the carrier relief hole
for zz, name in [(pivot[1], "PIVOT"), (tilt[1], "TILT screw")]:
    nut_x0 = xt_f + nut_trap_depth - nut_t      # nut pulled against the trap bottom
    ax.add_patch(Rectangle((carrier_plate_t - relief_depth, zz - relief_d / 2), relief_depth, relief_d,
                           fill=True, fc="white", ec=PART, lw=0.5, ls=(0, (2, 1))))
    ax.add_patch(Rectangle((xt_f, zz - 3.35), nut_trap_depth, 6.7, fill=True, fc="white", ec=PART, lw=0.5))
    ax.add_patch(Rectangle((tip_x, zz - 1.5), (xf_b + washer_t) - tip_x, 3.0,
                           fill=True, fc="#aaaaaa", ec=PART, lw=0.5))
    ax.add_patch(Rectangle((nut_x0, zz - 3.2), nut_t, 6.4, fill=True, fc="#555555", ec=PART, lw=0.6))
    ax.add_patch(Rectangle((xf_b, zz - 3.5), washer_t, 7.0, fill=True, fc="#777777", ec=PART, lw=0.5))
    ax.add_patch(Rectangle((xf_b + washer_t, zz - 2.75), 3.0, 5.5, fill=True, fc="#888888", ec=PART, lw=0.5))
    spring_h(xt_b + 0.4, xf_f - 0.4, zz)
    ax.text(xf_b + 6.0, zz, name, fontsize=8.5, color=PART, va="center", ha="left")
ax.text((xt_b + xf_f) / 2, tilt[1] + spring_od / 2 + 1.5, "spring", ha="center", va="bottom", fontsize=8, color=SPR)
ax.text(xt_f + 1.0, pivot[1] - 9.0, "M3 nut in front trap,\ntip in carrier relief", ha="center", va="top", fontsize=8, color=PART)
ax.text(-1.0, plate_bot - 3.0, "carrier", ha="right", va="top", fontsize=8, color=PART)
ax.text(xt_f - 2.0, kin_top - 2.0, "tilting\nplate", ha="right", va="top", fontsize=8, color=PART)
ax.text(xf_b + 2.0, kin_top - 2.0, "fixed\nplate", ha="left", va="top", fontsize=8, color=PART)
ax.text(xf_b + kin_base_len / 2 + 6, kin_base_t + 14, "gusset\n(behind)", ha="center", fontsize=7.5, color=PART)

dim_h(ax, xt_b, xf_f, -rail_size - 7, "%.1f gap" % kin_gap, off=-4.5, ext_from=kin_bot)
dim_h(ax, xf_b, foot_x1, kin_base_t + 3.0, "56.0", off=1.0)
dim_v(ax, 0, axis_z, foot_x1 + 22, "78.0 axis *", ext_from=axis_z)
dim_v(ax, pivot[1], tilt[1], -21, "%.1f" % (tilt[1] - pivot[1]), off=-2.0, ext_from=xt_b)
# the camera is at the left (-X): arrow head on the left
ax.annotate("", xy=(-24, plate_top + 8), xytext=(-8, plate_top + 8),
            arrowprops=dict(arrowstyle="->", color=REF, lw=1.0))
ax.text(-24, plate_top + 10, "to camera", fontsize=8, color=REF, ha="left", va="bottom")
ax.set_xlim(-27, foot_x1 + 36)
ax.set_ylim(-rail_size - 16, plate_top + 24)

# ======================= C: adapter cross-section =======================
ax = fig.add_axes([0.45, 0.05, 0.32, 0.38])
ax.set_aspect("equal")
ax.axis("off")
ax.set_title("C  Lens-side 52 mm adapter, axial cross-section", fontsize=12, loc="left")
socket_id = filter_ring_od + ring_fit
socket_od = socket_id + 2 * socket_wall
z_sh = socket_depth
z_col = socket_depth + shoulder_t
z_top = z_col + collar_h
ri = clear_d / 2
rs = socket_id / 2
ro = socket_od / 2
rc = collar_od / 2
rl = rc + lip_h
# 45 degree cones: under the lip, groove ceiling, socket -> sleeve step, socket -> aperture shoulder
gz1 = z_top - lip_w - lip_h - 0.5 - groove_d
gz0 = gz1 - groove_w
prof = [
    (ri, z_top), (rl, z_top), (rl, z_top - lip_w), (rc, z_top - lip_w - lip_h),
    (rc, gz1 + groove_d), (rc - groove_d, gz1),
    (rc - groove_d, gz0), (rc, gz0),
    (rc, z_col), (ro, z_col - (rc - ro)), (ro, 0), (rs, 0), (rs, z_sh), (ri, z_sh + (rs - ri)),
]
poly = prof + [(-x, z) for (x, z) in reversed(prof)]
ax.add_patch(Polygon(poly, closed=True, fill=True, fc="#d0d0d0", ec=PART, lw=1.2))
ring_id = 24.0
ax.add_patch(Rectangle((-filter_ring_od / 2, -1.0), filter_ring_od, socket_depth + 1.0, fill=False, ec=REF, lw=0.9, ls=(0, (4, 2))))
ax.add_patch(Rectangle((-ring_id, -1.0), 2 * ring_id, socket_depth + 1.0, fill=False, ec=REF, lw=0.6, ls=(0, (2, 2))))
ax.text(0, socket_depth / 2, "52 mm metal\nfilter ring *", ha="center", va="center", fontsize=7.5, color=REF)
ax.add_patch(Rectangle((-lens_barrel_od / 2, -9), lens_barrel_od, 7.0, fill=False, ec=RAIL, lw=0.8, ls=(0, (4, 2))))
ax.text(0, -5.5, "lens front barrel OD 60 *", ha="center", va="center", fontsize=7.5, color=RAIL)
ax.annotate("", xy=(rl + 15, z_top + 1), xytext=(rl + 15, z_col - 3), arrowprops=dict(arrowstyle="->", color=REF, lw=1.0))
ax.text(rl + 17, (z_top + z_col) / 2 - 1, "to\ndisplay", fontsize=8, color=REF, va="center")
dim_h(ax, -ri, ri, z_top + 4.0, "49.0 clear aperture", ext_from=z_top)
dim_h(ax, -rs, rs, -13.5, "55.3 socket ID *", off=-4.0, ext_from=0)
dim_v(ax, 0, z_top, rl + 7, "24.0", ext_from=rl)
dim_v(ax, 0, socket_depth, -rl - 8, "5.0 socket", off=-2.0, ext_from=-ro)
dim_h(ax, -rl, rl, z_top + 11.0, "79.0 over lip", ext_from=z_top)
ax.text(rc + 1.5, (gz0 + gz1) / 2, "groove", fontsize=7.5, color=PART, ha="left", va="center")
ax.text(rl + 1.5, z_top - lip_w / 2, "lip", fontsize=7.5, color=PART, ha="left", va="center")
ax.set_xlim(-rl - 22, rl + 30)
ax.set_ylim(-20, z_top + 18)

# ======================= D: notes =======================
ax = fig.add_axes([0.79, 0.05, 0.20, 0.38])
ax.axis("off")
ax.set_title("D  Notes", fontsize=12, loc="left")
notes = (
    "Kinematic stage\n"
    "- Print the carrier with\n"
    "  -D carrier_include_base=false.\n"
    "- Collar + carrier + tilting plate:\n"
    "  4x M3 x 25, nuts in hex recesses\n"
    "  on the back of the tilting plate.\n"
    "- 3x M3 x 25 adjusters from behind,\n"
    "  springs OD 6-7 between the plates,\n"
    "  nuts in traps on the FRONT of the\n"
    "  tilting plate (closed by the carrier);\n"
    "  tips end in 4 mm relief holes.\n"
    "- +/-3 deg: screw travel +/-%.1f\n"
    "  (gap %.1f .. %.1f).\n"
    "- Base: 2x M5 + T-nuts on the rails.\n"
    "- Panel centre stays at axis height\n"
    "  camera_optical_axis_z + sled.\n"
    "\n"
    "52 mm adapter\n"
    "- Bond / press-fit onto a commercial\n"
    "  52 mm metal filter ring; no printed\n"
    "  M52 x 0.75 thread.\n"
    "- Clear aperture 49.0 >= 48.\n"
    "- Shroud tube over the collar, held by\n"
    "  the groove (band) and the lip.\n"
    "- * measure ring OD, ring height and\n"
    "  lens barrel OD before printing."
)
ax.text(0.0, 0.98, notes % (travel, kin_gap - travel, kin_gap + travel), va="top", ha="left", fontsize=8.6,
        family="DejaVu Sans")

png = os.path.join(OUT, "kinematic_and_shroud_adapter_drawing.png")
svg = os.path.join(OUT, "kinematic_and_shroud_adapter_drawing.svg")
fig.savefig(svg)
cairosvg.svg2png(url=svg, write_to=png, output_width=2400)
print(png)
print(svg)
