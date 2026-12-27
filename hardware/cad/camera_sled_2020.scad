// OpenFilmText - sliding camera sled for Canon New F-1 + AE Motor Drive FN on two 2020 rails
// SPDX-License-Identifier: CERN-OHL-S-2.0
// Copyright (c) 2026 Vladimir Rumanko / BLUEGEM
//
// - 1/4"-20 slot along the optical axis (X) for the tripod screw into the AE Motor Drive FN tripod socket
// - anti-rotation rear reference lip: push the back edge of the motor drive against it so the
//   film plane stays perpendicular to the rails
// - M5 locking slots over the top slot of each 2020 rail, near both ends
// - underside guide ribs drop into the top slots of the rails so the sled slides without yaw
//
// Local coordinates: X along the rails, Y centred across the bench, Z = 0 at the rail top.
//
// Print: matte black PETG, flat top face down (guide ribs pointing up), 0.2 mm layers,
// 4 perimeters, 40 % infill, no supports. The STL is exported with the ribs down, so flip it in the slicer.
//   openscad -o stl/camera_sled_2020.stl camera_sled_2020.scad

include <params.scad>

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
  }
}

sled();

echo(str("Sled size = ", sled_len, " x ", sled_w, " x ", sled_thickness, " mm"));
