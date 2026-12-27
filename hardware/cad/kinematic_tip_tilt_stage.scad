// OpenFilmText - 3-point kinematic tip/tilt stage for the Waveshare 5.5" HDMI AMOLED carrier
// SPDX-License-Identifier: CERN-OHL-S-2.0
// Copyright (c) 2026 Vladimir Rumanko / BLUEGEM
//
// Two printed parts:
//   base  - foot on the two parallel 2020 rails (M5 slots over the top slots) + fixed vertical plate
//   tilt  - tilting plate bolted to the BACK of the Waveshare carrier
//
// Carrier preparation: print the carrier WITHOUT its own base bracket and gussets:
//   openscad -D carrier_include_base=false -o stl/waveshare_16103_carrier_no_base.stl waveshare_16103_carrier.scad
// The carrier is bolted to the tilting plate through the 4 existing M3 light-shroud collar holes
// (display-side collar + carrier + tilting plate, M3 x 20 screws, nuts in recesses on the back of the tilting plate).
// Fit the 8x M2.5x4 panel screws BEFORE attaching the tilting plate (their heads are recessed
// in the carrier counterbores, 3.4 mm deep).
//
// Adjustment (spring preloaded, no backlash):
//   3x M3 x 25 adjustment screws enter from BEHIND the fixed plate, pass through a compression
//   clearance hole in the fixed plate, through a compression spring (OD 6-7 mm) located in the
//   gap between the two plates, and thread into an M3 nut trapped in the back of the tilting
//   plate. The screw head (use an M3 washer) bears on the back of the fixed plate. The spring
//   pushes the plates apart, so the head stays seated and there is no backlash: the gap at each
//   point is set by how far the screw is threaded into its nut.
//   Right triangle of points (viewed from behind, +X):
//     pivot       lower left
//     tip screw   horizontal from the pivot  -> rotation about the vertical axis (left/right)
//     tilt screw  vertical above the pivot   -> rotation about the horizontal axis (up/down)
//   Turning all three equally moves the display along the optical axis by a small amount.
//
// Coordinate system as in params.scad: X optical axis (camera at -X), Y across the bench,
// Z up, Z = 0 rail top. Carrier back face at X = carrier_plate_t.
//
// part = "both" (default, printable layout side by side) | "base" | "tilt"
//   openscad -o stl/kinematic_tip_tilt_base.stl  -D 'part="base"' kinematic_tip_tilt_stage.scad
//   openscad -o stl/kinematic_tip_tilt_plate.stl -D 'part="tilt"' kinematic_tip_tilt_stage.scad
//
// print_orientation = true (default): exported ready for the slicer, Z_min = 0.
//   base: flat on the FRONT face of the fixed plate, rail foot pointing straight up (+Z),
//         45 degree gussets sloping upward. Spring seats on the front face are 1.2 mm
//         recesses opening onto the bed (small bridges). Nut access windows are vertical holes.
//   tilt: lying flat with its FRONT face (carrier side) on the bed, centred near X = 0, Y = 0,
//         so the nut traps and spring seats on the back face open upward.
//   both: side-by-side preview; the tilt plate stays in front of the upright base.
// print_orientation = false: bench assembly coordinates for the base; the tilt plate stays flat
//   but is not re-centred.
//
// Print: matte black PETG/PLA, 0.2 mm layers, 4 perimeters, 40 % infill, no supports.

include <params.scad>

part = "both";
// true (default): ready-to-slice print orientation, grounded at Z = 0.
// false: bench assembly coordinates for the base.
print_orientation = true;

axis_z     = optical_axis_above_rail;
x_tilt_f   = carrier_plate_t;                 // tilting plate front face against carrier back
x_tilt_b   = x_tilt_f + kin_tilt_t;           // tilting plate back face
x_fixed_f  = x_tilt_b + kin_gap;              // fixed plate front face
x_fixed_b  = x_fixed_f + kin_fixed_t;         // fixed plate back face
foot_x1    = x_fixed_b + kin_base_len;
base_w     = rail_center_spacing + rail_size + 2 * kin_base_extra_y;
half_y     = kin_plate_half_y;

adjust_pts = [kin_pivot, kin_tip_screw, kin_tilt_screw];
// carrier <-> tilting plate bolts = the 4 M3 collar holes of the carrier
collar_pts = [for (sy = [-1, 1], sz = [-1, 1]) [sy * collar_bolt_dx, axis_z + sz * collar_bolt_dz]];

function wy(px) = -px;

module slot_x(len, w, h) {
  hull() for (dx = [-len/2 + w/2, len/2 - w/2])
    translate([dx, 0, 0]) cylinder(h = h, d = w);
}

// hex nut trap, opening toward +X (back), axis along X
module nut_trap_x(depth) {
  rotate([0, 90, 0])
    cylinder(h = depth, d = m3_nut_trap_af / cos(30), $fn = 6);
}

// ---------------------------------------------------------------- base
module kin_base() {
  difference() {
    union() {
      // foot on the rails, behind the fixed plate
      translate([x_fixed_b - 0.01, -base_w/2, 0]) cube([kin_base_len + 0.01, base_w, kin_base_t]);
      // fixed vertical plate
      translate([x_fixed_f, -half_y, kin_fixed_bot]) cube([kin_fixed_t, 2*half_y, kin_plate_top - kin_fixed_bot]);
      // rear gussets from the fixed plate onto the foot
      for (s = [-1, 1])
        translate([x_fixed_b - 0.01, s * (rail_center_spacing/2 + 14) + gusset_t/2, kin_base_t - 0.01])
          rotate([90, 0, 0])
            linear_extrude(gusset_t)
              polygon([[0, 0], [kin_base_len - 8, 0], [0, 46]]);
    }

    // M3 clearance holes for the 3 adjustment screws
    for (p = adjust_pts)
      translate([x_fixed_f - 1, p[0], p[1]]) rotate([0, 90, 0])
        cylinder(h = kin_fixed_t + 2, d = m3_clear_d);
    // spring locating seats on the front face of the fixed plate (spring sits in the gap)
    for (p = adjust_pts)
      translate([x_fixed_f - 1, p[0], p[1]]) rotate([0, 90, 0])
        cylinder(h = kin_spring_seat_depth + 1, d = kin_spring_seat_d);

    // access windows behind the 4 carrier bolt nuts (tighten from behind with the stage assembled)
    for (p = collar_pts)
      translate([x_fixed_f - 1, p[0], p[1]]) rotate([0, 90, 0])
        cylinder(h = kin_fixed_t + 2, d = 11.0);

    // M5 slots in the foot over the top slot of each rail, along the rail
    for (s = [-1, 1])
      translate([x_fixed_b + kin_base_len/2, s * rail_center_spacing/2, -1])
        slot_x(m5_slot_len, m5_slot_w, kin_base_t + 2);
  }
}

// ---------------------------------------------------------------- tilting plate
module kin_tilt() {
  plate_bot = kin_plate_bot;
  difference() {
    union() {
      translate([x_tilt_f, -half_y, plate_bot]) cube([kin_tilt_t, 2*half_y, kin_plate_top - plate_bot]);
    }

    // 4x M3 holes matching the carrier collar holes, nut recess on the back face
    for (p = collar_pts) {
      translate([x_tilt_f - 1, p[0], p[1]]) rotate([0, 90, 0]) cylinder(h = kin_tilt_t + 2, d = m3_clear_d);
      translate([x_tilt_b - 3.0, p[0], p[1]]) rotate([0, 90, 0]) cylinder(h = 3.0 + 0.01, d = 6.6);
    }

    // 3x M3 nut traps on the back face + clearance for the screw tip through the remaining web
    for (p = adjust_pts) {
      translate([x_tilt_b - m3_nut_trap_depth, p[0], p[1]]) nut_trap_x(m3_nut_trap_depth + 0.01);
      translate([x_tilt_f - 1, p[0], p[1]]) rotate([0, 90, 0]) cylinder(h = kin_tilt_t + 2, d = m3_clear_d);
    }
    // spring locating seats on the back face around the nut traps
    for (p = adjust_pts)
      translate([x_tilt_b - kin_spring_seat_depth, p[0], p[1]]) rotate([0, 90, 0])
        difference() {
          cylinder(h = kin_spring_seat_depth + 0.01, d = kin_spring_seat_d + 2.4);
          translate([0, 0, -0.5]) cylinder(h = kin_spring_seat_depth + 1.1, d = kin_spring_seat_d);
        }
    // NOTE: the spring seat above is an annular groove; the nut trap is inside it.

    // cable notches matching the carrier bottom notches
    for (c = [usb_bottom_x, hdmi_x, audio_x]) {
      y0 = wy(c[1]) - 3; y1 = wy(c[0]) + 3;
      translate([x_tilt_f - 1, y0, plate_bot - 1])
        cube([kin_tilt_t + 2, y1 - y0, (axis_z + pcb_bottom_z + 1.0) - (plate_bot - 1)]);
    }
    // side cable window matching the carrier (second Micro-USB)  // VERIFY ON UNIT
    translate([x_tilt_f - 1, wy(usb_side_x[0]), axis_z + usb_side_z[0] - 3])
      cube([kin_tilt_t + 2, half_y + 1 - wy(usb_side_x[0]), usb_side_z[1] - usb_side_z[0] + 6]);
  }
}

// printable layout: tilt plate laid flat, back face up, in front of the base
module tilt_flat() {
  // rotate so that X (thickness) becomes Z; front face down, lowest point on Z = 0
  translate([0, 0, -x_tilt_f]) rotate([0, -90, 0]) kin_tilt();
}

module kin_base_print() {
  if (!print_orientation) kin_base();
  else {
    // Front face of the fixed plate (X = x_fixed_f) onto the bed; the foot behind it points up.
    translate([0, 0, -x_fixed_f]) rotate([0, -90, 0]) kin_base();
  }
}

module tilt_flat_print() {
  if (!print_orientation) tilt_flat();
  else {
    // Centre the flat tilt plate near X = 0, Y = 0. Its assembly X span becomes print X.
    // After rotate([0,-90,0]), assembly Z becomes -X, assembly X becomes +Z.
    cx = (kin_plate_bot + kin_plate_top) / 2;
    translate([cx, 0, 0]) tilt_flat();
  }
}

if (part == "base") kin_base_print();
else if (part == "tilt") tilt_flat_print();
else {
  kin_base();
  translate([-kin_tilt_t - 30, 0, 0]) tilt_flat();
}

echo(str("Optical axis height above rail top = ", axis_z, " mm"));
echo(str("Nominal gap tilting/fixed plate = ", kin_gap, " mm"));
echo(str("Tip lever = ", kin_tip_screw[0] - kin_pivot[0], " mm, tilt lever = ", kin_tilt_screw[1] - kin_pivot[1], " mm"));
echo(str("Travel at tip screw for +/-", kin_adjust_range_deg, " deg = +/-", (kin_tip_screw[0] - kin_pivot[0]) * tan(kin_adjust_range_deg), " mm"));
echo(str("Travel at tilt screw for +/-", kin_adjust_range_deg, " deg = +/-", (kin_tilt_screw[1] - kin_pivot[1]) * tan(kin_adjust_range_deg), " mm"));
