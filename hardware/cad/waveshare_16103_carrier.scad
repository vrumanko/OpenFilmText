// OpenFilmText - vertical carrier plate for the Waveshare 5.5" HDMI AMOLED (SKU 16103)
// with 2020 T-nut base bracket.
// SPDX-License-Identifier: CERN-OHL-S-2.0
// Copyright (c) 2026 Vladimir Rumanko / BLUEGEM
//
// Print: matte black PETG (or PLA), 0.2 mm layers.
//   print_orientation = true (default): exported ready for the slicer, Z_min = 0.
//     without base: flat on the BACK face (X = carrier_plate_t), front lip upward.
//       The back face is the flattest face; rear counterbores open upward.
//     with base: flat on the FRONT locating lip (X = -lip_h), rail base foot upward.
//       The back face cannot lie on the bed because the base and gussets are attached
//       to it. The 2 mm front lip is the bed contact, so the plate (and skirt) front face
//       is 2 mm above the bed: that face needs low (2 mm) supports. The skirt carries the
//       base, so no tall support is needed under it. No axis-aligned orientation of the
//       carrier with its base is fully support-free.
//   print_orientation = false: bench assembly coordinates.
// Panel mounts on the FRONT face (-X), glass facing the camera (-X direction).
// Panel is held by 8x M2.5 screws from the BACK into the panel's M2.5 standoffs.
// CRITICAL: panel screws must not exceed M2.5x4 mm (Waveshare wiki).
//
//   openscad -o stl/waveshare_16103_carrier.stl waveshare_16103_carrier.scad

include <params.scad>

// true: carrier with its own base bracket on the rails (default, unchanged STL).
// false: plate only, for bolting the carrier back to kinematic_tip_tilt_stage.scad
//   openscad -D carrier_include_base=false -o stl/waveshare_16103_carrier_no_base.stl waveshare_16103_carrier.scad
carrier_include_base = true;
// true (default): ready-to-slice print orientation, grounded at Z = 0.
// false: bench assembly coordinates (X optical axis, Z up, Z = 0 rail top).
print_orientation = true;

axis_z    = optical_axis_above_rail;          // panel / crop centre height above rail top
plate_w   = panel_w + 2 * carrier_margin_x;  // along Y
plate_top = axis_z + panel_h/2 + carrier_top_margin;
plate_bot = axis_z - panel_h/2 - carrier_bottom_drop;
base_w    = rail_center_spacing + rail_size + 2 * carrier_base_extra_y;
// With the base, the plate is carried by a skirt (the plate continued down to the rail top
// over the base width) and by two gussets that follow the plate up. Both scale with
// camera_optical_axis_z, so the part stays one solid body for any camera height.
gusset_h  = max(40, plate_bot - carrier_base_t + carrier_gusset_overlap);
skirt_top = plate_bot + carrier_skirt_overlap;


// front-view panel x -> world Y (looking from the camera toward +X, right = -Y)
function wy(px) = -px;

module rounded_plate(w, h, t, r) {
  hull() for (yy = [-w/2 + r, w/2 - r], zz = [r, h - r])
    translate([0, yy, zz]) rotate([0, 90, 0]) cylinder(h = t, r = r);
}

// rectangular ring in the YZ plane, extruded lip_h toward -X from the front face
module front_lip() {
  translate([-lip_h, 0, axis_z]) rotate([0, 90, 0]) linear_extrude(lip_h)
    difference() {
      offset(r = lip_outer_round) square([panel_h + 2*(lip_gap + lip_w), panel_w + 2*(lip_gap + lip_w)], center = true);
      offset(r = 0.8) square([panel_h + 2*lip_gap, panel_w + 2*lip_gap], center = true);
    }
}

module carrier(include_base = carrier_include_base) {
  difference() {
    union() {
      // vertical plate (front face at X = 0, back face at X = carrier_plate_t)
      translate([0, 0, plate_bot]) rounded_plate(plate_w, plate_top - plate_bot, carrier_plate_t, 4);
      if (include_base) {
        // base bracket on the rails, behind the plate
        translate([carrier_plate_t - 0.01, -base_w/2, 0])
          cube([carrier_base_len, base_w, carrier_base_t]);
        // skirt: the plate continued down to the rail top over the base width, so the
        // plate and the base are one body at any camera_optical_axis_z (and the base's
        // front face is carried by the skirt in the print orientation)
        translate([0, -base_w/2, 0])
          cube([carrier_plate_t, base_w, skirt_top]);
        // gussets behind the plate, down onto the base bracket; their height follows the
        // plate so they always reach carrier_gusset_overlap up its back
        for (s = [-1, 1])
          translate([carrier_plate_t - 0.01, s * (rail_center_spacing/2 + 14) + gusset_t/2, carrier_base_t - 0.01])
            rotate([90, 0, 0])
              linear_extrude(gusset_t)
                polygon([[0, 0], [carrier_base_len - 6, 0], [0, gusset_h]]);
      }
      // front lip locating the light-shroud collar
      front_lip();
    }

    // ---- 8x M2.5 panel mounting holes with rear counterbore (controlled depth) ----
    // Screw length under head = 4.0 mm max. Material under the head = clamp_web_t (1.6 mm),
    // so the screw enters the panel standoff by <= 2.4 mm, below the 4 mm limit.
    // The counterbore recesses the head so cables can lie flat on the back.
    for (h = panel_holes) {
      y = wy(h[0]); z = axis_z + h[1];
      translate([-lip_h - 1, y, z]) rotate([0, 90, 0])
        cylinder(h = carrier_plate_t + lip_h + 2, d = m25_clear_d);
      translate([clamp_web_t, y, z]) rotate([0, 90, 0])
        cylinder(h = carrier_plate_t - clamp_web_t + 1, d = m25_head_cb_d);
    }

    // ---- relief pockets on the front face for rear components proud of the standoff plane ----
    // HDMI shell stands 2.33 mm proud, audio jack 0.79 mm proud [WS-3D].
    pocket(hdmi_box,  standoff_proud + 0.7);
    pocket(audio_box, 1.6);

    // ---- cable notches on the bottom edge, under the bottom-edge connectors ----
    // With the base they continue through the skirt down to the base top, so the plugs'
    // cables can run down and back over the base as before.
    notch_bot = include_base ? carrier_base_t : plate_bot - 1;
    for (c = [usb_bottom_x, hdmi_x, audio_x]) {
      y0 = wy(c[1]) - 3; y1 = wy(c[0]) + 3;
      translate([-lip_h - 1, y0, notch_bot])
        cube([carrier_plate_t + lip_h + 2, y1 - y0, (axis_z + pcb_bottom_z + 1.0) - notch_bot]);
    }
    // side cable window for the second Micro-USB (front-view left edge)  // VERIFY ON UNIT
    translate([-lip_h - 1, wy(usb_side_x[0]), axis_z + usb_side_z[0] - 3])
      cube([carrier_plate_t + lip_h + 2, plate_w/2 + 1 - wy(usb_side_x[0]), usb_side_z[1] - usb_side_z[0] + 6]);

    // ---- M3 holes for the light-shroud collar (4x) ----
    for (sy = [-1, 1], sz = [-1, 1])
      translate([-lip_h - 1, sy * collar_bolt_dx, axis_z + sz * collar_bolt_dz]) rotate([0, 90, 0])
        cylinder(h = carrier_plate_t + lip_h + 2, d = 3.4);

    // ---- no-base variant: blind relief holes for the kinematic adjuster screw tips ----
    // The M3 x 25 adjusters end up to 2.8 mm inside the carrier back over the +/-3 deg range
    // (kinematic_tip_tilt_stage.scad); 3.4 mm deep, 1.6 mm web remains toward the panel.
    if (!include_base)
      for (p = [kin_pivot, kin_tip_screw, kin_tilt_screw])
        translate([carrier_plate_t - kin_relief_depth, p[0], p[1]]) rotate([0, 90, 0])
          cylinder(h = kin_relief_depth + 1, d = kin_relief_d);

    // ---- M5 slots in the base bracket, over the top slot of each rail ----
    if (include_base) for (s = [-1, 1])
      translate([carrier_plate_t + carrier_base_len/2, s * rail_center_spacing/2, -1])
        hull() for (dx = [-m5_slot_len/2 + m5_slot_w/2, m5_slot_len/2 - m5_slot_w/2])
          translate([dx, 0, 0]) cylinder(h = carrier_base_t + 2, d = m5_slot_w);

    // ---- M2.5 x 4 screw-length gauge: blind hole 4.0 mm deep in the base ----
    // Drop the screw in: if it stands proud of the surface, it is longer than 4 mm - do not use it.
    if (include_base)
      translate([carrier_plate_t + carrier_base_len - 8, base_w/2 - 8, carrier_base_t - m25_screw_max])
        cylinder(h = m25_screw_max + 1, d = 3.0);
  }
}

module pocket(b, depth) {
  // b = [x0, x1, z0, z1] in front-view panel coordinates
  y0 = wy(b[1]) - pocket_clear; y1 = wy(b[0]) + pocket_clear;
  translate([-0.01, y0, axis_z + b[2] - pocket_clear])
    cube([depth + 0.01, y1 - y0, (b[3] - b[2]) + 2 * pocket_clear]);
}

module carrier_print() {
  if (!print_orientation) {
    carrier();
  } else if (carrier_include_base) {
    // Front lip (X = -lip_h) onto the bed; +X (base) becomes +Z, so the foot points up.
    translate([0, 0, lip_h]) rotate([0, -90, 0]) carrier();
  } else {
    // Back face (X = carrier_plate_t) onto the bed; front lip points up.
    translate([0, 0, carrier_plate_t]) rotate([0, 90, 0]) carrier();
  }
}

carrier_print();

echo(str("Optical axis height above rail top = ", optical_axis_above_rail, " mm"));
echo(str("Carrier plate bottom/top = ", plate_bot, " / ", plate_top, " mm"));
echo(str("With base: skirt up to Z = ", skirt_top, " mm, gussets up to Z = ", carrier_base_t + gusset_h, " mm"));
echo(str("M2.5x4 penetration into standoff = ", m25_screw_max - clamp_web_t, " mm"));
