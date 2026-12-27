// OpenFilmText - Display-side light-shroud collar for the Waveshare 5.5" HDMI AMOLED (SKU 16103)
// SPDX-License-Identifier: CERN-OHL-S-2.0
// Copyright (c) 2026 Vladimir Rumanko / BLUEGEM
//
// Bolts to the carrier plate with 4x M3 screws and registers against the carrier front lip.
// The flange covers the glossy glass outside the opening; the opening (105.0 x 69.9)
// is slightly larger than the centred 103.0 x 68.7 mm 3:2 crop, so no imaged pixel is covered.
// Display side of the light shroud: the forward baffle carries the display half of the
// telescoping shroud (shroud_tube_tapered.scad). The front lip is a real retention step,
// collar_lip_raise (1.5 mm) proud of the baffle on every side, so the shroud sleeve slides
// over the baffle and locates positively against the step; a rubber band or tape behind the
// step holds it. (Lens side: lens_shroud_adapter_52mm.scad or lens_shroud_clamp_barrel.scad.)
// The flange does not touch the glass: it sits in front of the carrier plate, and the
// panel standoffs hold the glass front about 8.7 mm in front of the plate.
//
// Print: matte black PETG/PLA, flange face down, 0.2 mm layers, 3+ perimeters.
//   openscad -o stl/light_shroud_collar.stl light_shroud_collar.scad

include <params.scad>

flange_w = collar_flange_w;
flange_h = collar_flange_h;
tube_w = collar_open_w + 2 * collar_wall;
tube_h = collar_open_h + 2 * collar_wall;

module rrect(w, h, r) {
  offset(r = r) square([w - 2*r, h - 2*r], center = true);
}

module collar() {
  difference() {
    union() {
      // flange
      linear_extrude(collar_flange_t) rrect(flange_w, flange_h, 4);
      // forward baffle box around the opening
      translate([0, 0, collar_flange_t - 0.01])
        linear_extrude(collar_depth) rrect(tube_w, tube_h, 2);
      // front tube lip: continues the baffle wall
      translate([0, 0, collar_flange_t + collar_depth - 0.01])
        linear_extrude(collar_tube_lip_h)
          difference() {
            rrect(tube_w, tube_h, 2);
            offset(delta = -1.6) rrect(tube_w, tube_h, 2);
          }
      // ... and is raised collar_lip_raise radially beyond the baffle on every side, forming
      // the retention step that locates the shroud sleeve (sleeve slides over the baffle only)
      translate([0, 0, collar_flange_t + collar_depth - 0.01])
        linear_extrude(collar_tube_lip_h)
          difference() {
            rrect(tube_w + 2 * collar_lip_raise, tube_h + 2 * collar_lip_raise, 2 + collar_lip_raise);
            rrect(tube_w - 0.02, tube_h - 0.02, 2);
          }
    }
    // opening
    translate([0, 0, -1])
      linear_extrude(collar_flange_t + collar_depth + collar_tube_lip_h + 2)
        square([collar_open_w, collar_open_h], center = true);
    // register pocket on the plate-facing side: clears and locates the carrier front lip
    // (lip outer size = panel + 2*(lip_gap + lip_w)); leaves >= 1.5 mm of flange
    translate([0, 0, -0.01])
      linear_extrude(lip_h + 0.3)
        offset(delta = 0.4)
          square([panel_w + 2*(lip_gap + lip_w), panel_h + 2*(lip_gap + lip_w)], center = true);
    // M3 clearance holes matching the carrier
    for (sy = [-1, 1], sz = [-1, 1])
      translate([sy * collar_bolt_dx, sz * collar_bolt_dz, -1])
        cylinder(h = collar_flange_t + 2, d = 3.4);
    // shallow counterbore for M3 heads on the camera side of the flange
    for (sy = [-1, 1], sz = [-1, 1])
      translate([sy * collar_bolt_dx, sz * collar_bolt_dz, collar_flange_t - 1.6])
        cylinder(h = 1.6 + 0.01, d = 6.2);
  }
}

// collar lies in XY for printing; X = horizontal, Y = vertical on the bench
collar();

echo(str("Display-side collar opening = ", collar_open_w, " x ", collar_open_h, " mm around the 3:2 crop ", crop_w, " x ", crop_h, " mm"));
echo(str("Baffle outer = ", tube_w, " x ", tube_h, " mm; raised retention lip outer = ", tube_w + 2 * collar_lip_raise, " x ", tube_h + 2 * collar_lip_raise, " mm"));
