// OpenFilmText - assembly / interference checks (driven by check_assembly.py)
// SPDX-License-Identifier: CERN-OHL-S-2.0
// Copyright (c) 2026 Vladimir Rumanko / BLUEGEM
//
// Places the printed parts in bench coordinates (X optical axis, camera at -X, Z = 0 rail top)
// and renders ONE probe geometry selected with -D 'check="..."'. check_assembly.py exports
// each probe to STL and compares its volume with the expected value:
//   clash_*  : intersection of two parts that must not touch       -> volume 0
//   solid_*  : material that must be present (backing, webs, lugs)  -> volume >= expected
//   stop_*   : parts pushed 0.5 mm past their seat must collide     -> volume > 0
// gap = kinematic gap for the adjuster checks (nominal kin_gap, +/- travel).

include <params.scad>
use <waveshare_16103_carrier.scad>
use <light_shroud_collar.scad>
use <kinematic_tip_tilt_stage.scad>
use <lens_shroud_clamp_barrel.scad>
use <lens_shroud_adapter_52mm.scad>
use <shroud_tube_tapered.scad>
use <camera_sled_2020.scad>

check = "none";
gap = kin_gap;
idx = 0;           // index for per-point probes

axis = optical_axis_above_rail;
E = 0.01;          // contact surfaces are shrunk by E so touching faces do not count

x_tilt_f  = carrier_plate_t;
x_tilt_b  = x_tilt_f + kin_tilt_t;
x_fixed_f = x_tilt_b + kin_gap;
x_fixed_b = x_fixed_f + kin_fixed_t;
adjust_pts = [kin_pivot, kin_tip_screw, kin_tilt_screw];
collar_pts = [for (sy = [-1, 1], sz = [-1, 1]) [sy * collar_bolt_dx, axis + sz * collar_bolt_dz]];

module along_x(x0, len, d) { translate([x0, 0, 0]) rotate([0, 90, 0]) cylinder(h = len, d = d); }
module ring_x(x0, len, d_out, d_in) {
  difference() { along_x(x0, len, d_out); along_x(x0 - 1, len + 2, d_in); }
}

// collar file coordinates (x right in front view, y up, z toward camera) -> bench
module collar_bench() {
  multmatrix([[0, 0, -1, 0], [-1, 0, 0, 0], [0, 1, 0, axis], [0, 0, 0, 1]]) collar();
}

module rrect_yz(w, h, r) { offset(r = r) square([w - 2*r, h - 2*r], center = true); }

// panel envelope: glass + PCB, M2.5 standoffs and the rear parts proud of the standoff plane
module panel_env() {
  // glass + PCB
  translate([-panel_front_to_standoff, 0, axis]) rotate([0, 90, 0]) rotate([0, 0, 90])
    linear_extrude(panel_front_to_pcb_back) rrect_yz(panel_w, panel_h, panel_corner_r);
  // standoffs (rear face at X = 0)
  for (h = panel_holes)
    translate([-(panel_front_to_standoff - panel_front_to_pcb_back), -h[0], axis + h[1]])
      rotate([0, 90, 0]) cylinder(h = panel_front_to_standoff - panel_front_to_pcb_back - E, d = 4.5);
  // HDMI shell and audio jack, proud of the standoff plane
  for (b = [[hdmi_box, standoff_proud], [audio_box, 0.79]])
    translate([-(panel_front_to_standoff - panel_front_to_pcb_back), -b[0][1], axis + b[0][2]])
      cube([panel_front_to_standoff - panel_front_to_pcb_back + b[1], b[0][1] - b[0][0], b[0][3] - b[0][2]]);
}

// adjuster screw (M3 x kin_adjust_screw_len, major diameter 3.0) with the plates at gap g:
// the fixed plate stays, carrier + tilting plate move by (kin_gap - g) along X
module adj_screw(p) {
  x_head = x_fixed_b + kin_washer_t;
  translate([0, p[0], p[1]]) along_x(x_head - kin_adjust_screw_len, kin_adjust_screw_len, 3.0);
}
module moved(g) { translate([kin_gap - g, 0, 0]) children(); }

// collar bolt: shank from the counterbore floor, length L, plus the nut envelope at its seat
module collar_bolt(p, L, x_nut) {
  x0 = -(collar_flange_t - collar_cb_depth);
  translate([0, p[0], p[1]]) {
    along_x(x0 + E, L - 2*E, 3.0);
    translate([x_nut + E, 0, 0]) rotate([0, 90, 0]) cylinder(h = m3_nut_t - 2*E, d = m3_nut_af / cos(30) - 0.2, $fn = 6);
  }
}

// display half of the shroud seated on the collar lip, in collar coordinates
sd_disp = collar_tube_lip_h + 1.0;
z_lip_front = collar_flange_t + collar_depth + collar_tube_lip_h;
module display_half_at(extra) {
  // the lip's outer edge meets the 45 degree shoulder shroud_fit past the socket depth
  translate([0, 0, z_lip_front - (sd_disp + shroud_fit) + extra]) display_half();
}
// lens half of the shroud seated on a lens-side sleeve whose top face is at z_top
sl_lens = adapter_lip_w + 4.0;
module lens_half_at(z_top, extra) {
  translate([0, 0, z_top + (shroud_lens_len - sl_lens) - extra]) mirror([0, 0, 1]) lens_half();
}
adapter_top = adapter_socket_depth + adapter_shoulder_t + adapter_collar_h;
clamp_top   = clamp_len + adapter_shoulder_t + adapter_collar_h;
clamp_od    = lens_front_barrel_od + clamp_fit + 2 * clamp_wall;
clamp_lug_x0 = clamp_od / 2 - 1.0;
clamp_lug_x1 = clamp_od / 2 + clamp_screw_offset + 4.0;
clamp_screw_x = clamp_od / 2 + clamp_screw_offset;

// rails, M5 rail bolts in the carrier base slots (ISO 4762 head d 8.5 x 5 at both slot ends,
// shank through the slot) and a hex-key access column above each head
carrier_base_w = rail_center_spacing + rail_size + 2 * carrier_base_extra_y;
module rails_and_rail_bolts() {
  for (s = [-1, 1]) {
    translate([-200, s * rail_center_spacing / 2 - rail_size / 2 + E, -rail_size])
      cube([600, rail_size - 2 * E, rail_size - E]);
    for (dx = [-m5_slot_len / 2 + m5_slot_w / 2, m5_slot_len / 2 - m5_slot_w / 2])
      translate([carrier_plate_t + carrier_base_len / 2 + dx, s * rail_center_spacing / 2, 0]) {
        translate([0, 0, -6]) cylinder(h = 6 + carrier_base_t, d = 5.0 - 2 * E);
        translate([0, 0, carrier_base_t + E]) cylinder(h = 5.0, d = 8.5);
        translate([0, 0, carrier_base_t + 5.0]) cylinder(h = 250, d = 8.5);
      }
  }
}

// sled: M5 button head (ISO 7380 d 9.5 x 2.75) seated in each counterbore
sled_m5_pts = [for (s = [-1, 1], x = [sled_lip_t + 12, sled_len - 12]) [x, s * rail_center_spacing / 2]];

if (check == "clash_collar_panel") intersection() { collar_bench(); panel_env(); }
// the collar seats face to face on the carrier plate (X = 0): offset it by E
else if (check == "clash_collar_carrier") intersection() { translate([-E, 0, 0]) collar_bench(); carrier(include_base = true); }
else if (check == "clash_collar_carrier_nobase") intersection() { translate([-E, 0, 0]) collar_bench(); carrier(include_base = false); }
else if (check == "clash_carrier_panel") intersection() { carrier(include_base = false); panel_env(); }
else if (check == "clash_carrier_base_panel") intersection() { carrier(include_base = true); panel_env(); }
else if (check == "clash_carrier_rails") intersection() { carrier(include_base = true); rails_and_rail_bolts(); }
else if (check == "clash_carrier_tilt") intersection() { carrier(include_base = false); translate([E, 0, 0]) kin_tilt(); }
else if (check == "clash_tilt_base") intersection() { kin_tilt(); kin_base(); }
else if (check == "clash_carrier_base") intersection() { carrier(include_base = false); kin_base(); }
else if (check == "clash_collar_bolts_kin")
  intersection() {
    union() { collar_bench(); carrier(include_base = false); kin_tilt(); }
    for (p = collar_pts) collar_bolt(p, collar_bolt_len_kin, x_tilt_b - m3_nut_recess_depth);
  }
else if (check == "clash_collar_bolts_base")
  intersection() {
    union() { collar_bench(); carrier(include_base = true); }
    for (p = collar_pts) collar_bolt(p, collar_bolt_len_base, carrier_plate_t);
  }
else if (check == "clash_adjusters")
  intersection() {
    union() { moved(gap) { carrier(include_base = false); kin_tilt(); } kin_base(); }
    for (p = adjust_pts) adj_screw(p);
  }
else if (check == "solid_adjuster_nut_backing")   // tilting plate behind the nut trap
  intersection() {
    kin_tilt();
    translate([0, adjust_pts[idx][0], adjust_pts[idx][1]])
      ring_x(x_tilt_f + kin_nut_trap_depth + 0.05, kin_tilt_t - kin_nut_trap_depth - kin_spring_seat_depth - 0.1, 9.0, m3_clear_d + 0.2);
  }
else if (check == "solid_adjuster_trap_cover")    // carrier back face closes the nut trap
  intersection() {
    carrier(include_base = false);
    translate([0, adjust_pts[idx][0], adjust_pts[idx][1]])
      ring_x(carrier_plate_t - 1.0, 1.0 - 0.05, 7.0, kin_relief_d + 0.2);
  }
else if (check == "solid_relief_web")             // relief holes do not break through
  intersection() {
    carrier(include_base = false);
    translate([0, adjust_pts[idx][0], adjust_pts[idx][1]])
      along_x(0.05, carrier_plate_t - kin_relief_depth - 0.1, kin_relief_d - 0.2);
  }
else if (check == "solid_clamp_lug")              // idx 0: +Y lug, idx 1: -Y lug, both at +X
  intersection() {
    clamp_adapter();
    s = idx == 0 ? 1 : -1;
    translate([clamp_lug_x0 + 0.5, s > 0 ? clamp_slit_w / 2 + 0.5 : -clamp_slit_w / 2 - clamp_lug_t + 0.5, 0.5])
      cube([clamp_lug_x1 - clamp_lug_x0 - 1.0, clamp_lug_t - 1.0, clamp_lug_w - 1.0]);
  }
else if (check == "solid_clamp_nut_backing")      // -Y lug material between the nut trap and the slit
  intersection() {
    clamp_adapter();
    translate([clamp_screw_x, -clamp_slit_w / 2 - 0.05, clamp_len / 2]) rotate([90, 0, 0])
      difference() {
        cylinder(h = clamp_lug_t - m3_nut_trap_depth - 0.1, d = 7.0);
        translate([0, 0, -1]) cylinder(h = clamp_lug_t + 2, d = m3_clear_d + 0.2);
      }
  }
else if (check == "clash_display_half") intersection() { collar(); display_half_at(0.05); }
else if (check == "stop_display_half") intersection() { collar(); display_half_at(-0.5); }
else if (check == "clash_lens_half_adapter") intersection() { adapter(); lens_half_at(adapter_top, -0.05); }
else if (check == "stop_lens_half_adapter") intersection() { adapter(); lens_half_at(adapter_top, 0.5); }
else if (check == "clash_lens_half_clamp") intersection() { clamp_adapter(); lens_half_at(clamp_top, -0.05); }
else if (check == "stop_lens_half_clamp") intersection() { clamp_adapter(); lens_half_at(clamp_top, 0.5); }
else if (check == "clash_sled_m5_heads")
  intersection() {
    sled();
    for (p = sled_m5_pts)
      translate([p[0], p[1], sled_thickness - sled_m5_cb_depth + E]) cylinder(h = 2.75, d = 9.5);
  }
