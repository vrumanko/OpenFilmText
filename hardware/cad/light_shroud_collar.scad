// OpenFilmText - Display-side light-shroud collar for the Waveshare 5.5" HDMI AMOLED (SKU 16103)
// SPDX-License-Identifier: CERN-OHL-S-2.0
// Copyright (c) 2026 Vladimir Rumanko / BLUEGEM
//
// The collar is a tray that bolts to the carrier plate with 4x M3 screws:
//   - a shallow rear pocket fits over the carrier front lip (lip outer outline + 0.4 mm per side,
//     lip_h + 0.3 deep), which registers the collar on the carrier;
//   - a deeper pocket houses the whole panel (outline + 0.6 mm per side): the panel standoffs
//     hold the glass front panel_front_to_standoff = 8.7 mm in front of the carrier plate, the
//     pocket is 9.2 mm deep, so there is a 0.5 mm air gap and the collar never presses the glass;
//   - a 2.4 mm front wall in front of the glass covers the glossy bezel outside the opening.
//     The opening (105.0 x 69.9) is slightly larger than the centred 103.0 x 68.7 mm 3:2 crop,
//     so no imaged pixel is covered.
// Cable notches in the bottom and left tray walls match the carrier notches (bottom-edge
// HDMI / USB / audio plugs and the side Micro-USB). They are only collar_cable_notch_depth
// (5.2 mm) deep, i.e. behind the glass; seal them with black tape after cabling.
// The forward baffle carries the display half of the telescoping shroud
// (shroud_tube_tapered.scad). The front lip is a real retention step, collar_lip_raise
// (1.5 mm) proud of the baffle on every side, so the shroud sleeve slides over the baffle and
// locates positively against the step; a rubber band or tape behind the step holds it.
// (Lens side: lens_shroud_adapter_52mm.scad or lens_shroud_clamp_barrel.scad.)
//
// Coordinates of this file (= print orientation): X = horizontal on the bench (front view
// from the camera, + to the right), Y = vertical (+ up), Z = toward the camera; Z = 0 is the
// face that sits on the carrier plate. In bench coordinates: X_bench = -Z, Y_bench = -X,
// Z_bench = optical axis + Y (see check_assembly.scad).
//
// Print: matte black PETG/PLA, plate-side (pocket) face down, 0.2 mm layers, 3+ perimeters.
// SUPPORTS REQUIRED inside the panel pocket only (its 2.4 mm front-wall ceiling spans
// 142 x 76 mm): use tree/organic supports "touching build plate", none elsewhere. The raised
// front lip has a 45 degree chamfer underneath, so it needs no support.
//   openscad -o stl/light_shroud_collar.stl light_shroud_collar.scad

include <params.scad>

flange_w = collar_flange_w;
flange_h = collar_flange_h;
tube_w = collar_open_w + 2 * collar_wall;
tube_h = collar_open_h + 2 * collar_wall;
pocket_w = panel_w + 2 * collar_panel_clear;   // 141.6
pocket_h = panel_h + 2 * collar_panel_clear;   // 75.96
lip_pocket_r = lip_outer_round + collar_lip_clear;
z_front = collar_flange_t;                     // front face of the tray (camera side)

module rrect(w, h, r) {
  offset(r = r) square([w - 2*r, h - 2*r], center = true);
}

module collar() {
  difference() {
    union() {
      // tray
      linear_extrude(z_front) rrect(flange_w, flange_h, 4);
      // forward baffle box around the opening
      translate([0, 0, z_front - 0.01])
        linear_extrude(collar_depth) rrect(tube_w, tube_h, 2);
      // front tube lip: continues the baffle wall ...
      translate([0, 0, z_front + collar_depth - 0.01])
        linear_extrude(collar_tube_lip_h)
          difference() {
            rrect(tube_w, tube_h, 2);
            offset(delta = -1.6) rrect(tube_w, tube_h, 2);
          }
      // 45 degree chamfer under the raised lip: the step grows out of the baffle wall, so no
      // horizontal overhang is left outside the panel pocket in the print orientation
      hull() {
        translate([0, 0, z_front + collar_depth - collar_lip_raise])
          linear_extrude(0.01) rrect(tube_w - 0.02, tube_h - 0.02, 2);
        translate([0, 0, z_front + collar_depth - 0.01])
          linear_extrude(0.01) rrect(tube_w + 2 * collar_lip_raise, tube_h + 2 * collar_lip_raise, 2 + collar_lip_raise);
      }
      // ... and is raised collar_lip_raise radially beyond the baffle on every side, forming
      // the retention step that locates the shroud sleeve (sleeve slides over the baffle only)
      translate([0, 0, z_front + collar_depth - 0.01])
        linear_extrude(collar_tube_lip_h)
          difference() {
            rrect(tube_w + 2 * collar_lip_raise, tube_h + 2 * collar_lip_raise, 2 + collar_lip_raise);
            rrect(tube_w - 0.02, tube_h - 0.02, 2);
          }
    }
    // opening
    translate([0, 0, -1])
      linear_extrude(z_front + collar_depth + collar_tube_lip_h + 2)
        square([collar_open_w, collar_open_h], center = true);
    // register pocket for the carrier front lip: real lip outline (incl. its r = 1 outer
    // rounding) grown by collar_lip_clear
    translate([0, 0, -0.01])
      linear_extrude(lip_h + 0.3 + 0.01)
        offset(r = lip_pocket_r)
          square([panel_w + 2*(lip_gap + lip_w), panel_h + 2*(lip_gap + lip_w)], center = true);
    // panel pocket: houses glass + PCB, 0.5 mm air gap in front of the glass
    translate([0, 0, -0.01])
      linear_extrude(collar_pocket_depth + 0.01)
        rrect(pocket_w, pocket_h, panel_corner_r + collar_panel_clear);
    // cable notches in the bottom tray wall (match the carrier notches), behind the glass only
    for (c = [usb_bottom_x, hdmi_x, audio_x])
      translate([c[0] - 3, -flange_h/2 - 1, -0.01])
        cube([c[1] - c[0] + 6, flange_h/2 + 1 + pcb_bottom_z + 1.0, collar_cable_notch_depth + 0.01]);
    // side cable window in the left tray wall (second Micro-USB)  // VERIFY ON UNIT
    translate([-flange_w/2 - 1, usb_side_z[0] - 3, -0.01])
      cube([flange_w/2 + 1 + usb_side_x[0], usb_side_z[1] - usb_side_z[0] + 6, collar_cable_notch_depth + 0.01]);
    // M3 clearance holes matching the carrier
    for (sy = [-1, 1], sz = [-1, 1])
      translate([sy * collar_bolt_dx, sz * collar_bolt_dz, -1])
        cylinder(h = z_front + 2, d = m3_clear_d);
    // counterbore for M3 heads on the camera side of the tray
    for (sy = [-1, 1], sz = [-1, 1])
      translate([sy * collar_bolt_dx, sz * collar_bolt_dz, z_front - collar_cb_depth])
        cylinder(h = collar_cb_depth + 0.01, d = 6.2);
  }
}

collar();

echo(str("Display-side collar opening = ", collar_open_w, " x ", collar_open_h, " mm around the 3:2 crop ", crop_w, " x ", crop_h, " mm"));
echo(str("Collar tray thickness = ", z_front, " mm (panel pocket ", collar_pocket_depth, " mm, glass at ", panel_front_to_standoff, " mm)"));
echo(str("Baffle outer = ", tube_w, " x ", tube_h, " mm; raised retention lip outer = ", tube_w + 2 * collar_lip_raise, " x ", tube_h + 2 * collar_lip_raise, " mm"));
echo(str("Collar front face at bench X = ", collar_front_x, " mm"));
