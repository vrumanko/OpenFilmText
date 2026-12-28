// OpenFilmText - sliding camera sled for Canon New F-1 + AE Motor Drive FN on two 2020 rails
// SPDX-License-Identifier: CERN-OHL-S-2.0
// Copyright (c) 2026 Vladimir Rumanko / BLUEGEM
//
// - 1/4"-20 slot along the optical axis (X) for the tripod screw into the AE Motor Drive FN tripod socket
// - anti-rotation rear reference lip: push the back edge of the motor drive against it so the
//   film plane stays perpendicular to the rails
// - M5 locking slots over the top slot of each 2020 rail, near both ends, with counterbore
//   slots on the top so M5 button-head screws (ISO 7380, head 9.5 x 2.75) sit below the
//   sled top and never touch the motor-drive base
// - underside guide ribs drop into the top slots of the rails so the sled slides without yaw
//
// Local coordinates: X along the rails, Y centred across the bench, Z = 0 at the rail top.
//
// print_orientation = true (default): exported ready for the slicer, standing on the flat
//   rear end face (X = 0), where the rear reference lip is flush with the plate rear, so the
//   110 mm plate rises vertically. Z_min = 0.
//   Why not flat: ribs-down leaves the plate underside 1.8 mm above the bed between the ribs;
//   top-down leaves the plate top 6 mm above the bed because the rear lip is 6 mm taller.
//   Why the rear end rather than the front end: the rear face is 14 mm thick (plate + lip),
//   the front face is only 8 mm, and the guide ribs start 7 mm from the rear but end 2 mm
//   from the front. Standing on the rear, the rib ends are small downward faces 7 mm up.
// print_orientation = false: bench assembly coordinates, ribs down to Z = -1.8.
//
// Print: matte black PETG, 0.2 mm layers, 4 perimeters, 40 % infill, no supports.
//   openscad -o stl/camera_sled_2020.stl camera_sled_2020.scad

include <params.scad>

// true (default): ready-to-slice print orientation, grounded at Z = 0.
// false: bench assembly coordinates (X along the rails, Z = 0 rail top).
print_orientation = true;

sled_w = rail_center_spacing + rail_size + 2 * sled_extra_y;
guide_w = rail_slot_mouth - 0.4;   // rib fits the 6 mm slot mouth with sliding clearance. VERIFY ON UNIT
guide_h = 1.8;

// slot along X
module slot_x(len, w, h) {
  hull() for (dx = [-len/2 + w/2, len/2 - w/2])
    translate([dx, 0, 0]) cylinder(h = h, d = w);
}
// slot along Y
module slot_y(len, w, h) {
  hull() for (dy = [-len/2 + w/2, len/2 - w/2])
    translate([0, dy, 0]) cylinder(h = h, d = w);
}

module sled() {
  difference() {
    union() {
      translate([0, -sled_w/2, 0]) cube([sled_len, sled_w, sled_thickness]);
      // rear reference lip
      translate([0, -sled_w/2, sled_thickness - 0.01])
        cube([sled_lip_t, sled_w, sled_lip_h]);
      // underside guide ribs along each rail centre line (overlap plate by 0.4)
      for (s = [-1, 1])
        translate([sled_lip_t + 2, s * rail_center_spacing/2 - guide_w/2, -guide_h])
          cube([sled_len - sled_lip_t - 4, guide_w, guide_h + 0.4]);
    }
    // 1/4"-20 slot along the optical axis, centred across the bench
    translate([sled_len/2 + 6, 0, -guide_h - 1])
      slot_x(tripod_slot_len, tripod_slot_w, sled_thickness + guide_h + 2);
    // underside counterbore slot for the 1/4"-20 screw head
    translate([sled_len/2 + 6, 0, -guide_h - 0.01])
      slot_x(tripod_slot_len + 4, tripod_head_cb_w, tripod_head_cb_depth + guide_h);
    // M5 locking slots over each rail, elongated across the rail for lateral adjustment
    for (s = [-1, 1], x = [sled_lip_t + 12, sled_len - 12])
      translate([x, s * rail_center_spacing/2, -guide_h - 1])
        slot_y(12, m5_slot_w, sled_thickness + guide_h + 2);
    // counterbore slots for the M5 button heads on the top face
    for (s = [-1, 1], x = [sled_lip_t + 12, sled_len - 12])
      translate([x, s * rail_center_spacing/2, sled_thickness - sled_m5_cb_depth])
        slot_y(12 - m5_slot_w + sled_m5_cb_w, sled_m5_cb_w, sled_m5_cb_depth + 1);
  }
}

module sled_print() {
  if (!print_orientation) sled();
  else {
    // Rear end face X = 0 onto the bed; +X becomes +Z, plate rises vertically.
    rotate([0, -90, 0]) sled();
  }
}

sled_print();

echo(str("Sled size = ", sled_len, " x ", sled_w, " x ", sled_thickness, " mm"));
