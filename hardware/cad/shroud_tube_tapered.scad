// OpenFilmText - 2-section telescoping rectangular-to-round tapered light-shroud tube
// SPDX-License-Identifier: CERN-OHL-S-2.0
// Copyright (c) 2026 Vladimir Rumanko / BLUEGEM
//
// Bridges the Display-side light-shroud collar (light_shroud_collar.scad) to the round
// 74 mm lens-side shroud sleeve, which is identical on the lens-side 52 mm filter-ring
// adapter (lens_shroud_adapter_52mm.scad) and on the lens-side barrel-clamp adapter
// (lens_shroud_clamp_barrel.scad).
//
// Two printed parts:
//   display_half - rectangular socket that slides over the collar's raised retention lip
//                  (114.0 x 78.9) until the lip's front edge seats on a 45 degree internal
//                  shoulder (printable without supports); the socket wall overlaps the lip
//                  by about 6.6 mm. Tapers to a round spigot
//                  (OD shroud_spigot_od = 96 mm).
//   lens_half    - round socket that slides over that spigot (telescoping overlap,
//                  nominal shroud_overlap_nom = 40 mm, adjustable about 15-60 mm),
//                  tapering to a round socket that slides over the lip (OD 79) of the
//                  74 mm lens-side shroud sleeve until an internal shoulder seats on the
//                  lip; held by a rubber band or tie in the sleeve groove.
// Sliding the overlap sets the shroud length to the real focusing distance (thin-lens
// lens-to-display distance about 386 mm) and lets the display tilt +/-3 deg on the
// kinematic stage without loading the carrier.
//
// part = "both" (default, preview side by side) | "display_half" | "lens_half"
//   openscad -o stl/shroud_tube_display_half.stl -D 'part="display_half"' shroud_tube_tapered.scad
//   openscad -o stl/shroud_tube_lens_half.stl    -D 'part="lens_half"'    shroud_tube_tapered.scad
//
// Print: matte black PETG/PLA, upright, 0.2 mm layers, 3 perimeters, no supports.
//   display_half: rectangular socket end on the bed.
//   lens_half:    overlap socket end (the larger end) on the bed.
// Both halves are <= 190 mm tall and fit a 220 x 220 mm bed. Line the inside with matte
// black flocking if the printed surface is glossy.

include <params.scad>

part = "both";

wall = shroud_wall;
fit  = shroud_fit;

// display-side socket over the collar's raised retention lip
lip_out_w  = collar_open_w + 2 * collar_wall + 2 * collar_lip_raise;  // 114.0
lip_out_h  = collar_open_h + 2 * collar_wall + 2 * collar_lip_raise;  // 78.9
sock_in_w  = lip_out_w + 2 * fit;   // 115.2
sock_in_h  = lip_out_h + 2 * fit;   // 80.1
// internal shoulder opening: smaller than the lip, larger than the collar opening
stop_w     = collar_open_w + 2.0;   // 107.0
stop_h     = collar_open_h + 2.0;   // 71.9
shoulder_h = max(sock_in_w - stop_w, sock_in_h - stop_h) / 2;   // 4.1: 45 degree shoulder
sock_out_w = sock_in_w + 2 * wall;
sock_out_h = sock_in_h + 2 * wall;

spig_od = shroud_spigot_od;          // 96
spig_id = spig_od - 2 * wall;

// lens half overlap socket over the spigot
ov_in_d  = spig_od + 2 * fit;
ov_out_d = ov_in_d + 2 * wall;

// lens-side socket over the lens-side shroud sleeve lip
sleeve_lip_od = adapter_collar_od + 2 * adapter_lip_h;   // 79
ls_in_d  = sleeve_lip_od + 2 * fit;
ls_stop_d = sleeve_lip_od - 4.0;   // internal shoulder, smaller than the lip, larger than the 49 mm aperture
ls_out_d = ls_in_d + 2 * wall;

Ld = shroud_display_len;
Ll = shroud_lens_len;
sd = collar_tube_lip_h + 1.0;   // socket depth over the 6 mm raised lip + 1 mm
sl = adapter_lip_w + 4.0;   // socket depth over the 3 mm sleeve lip + 4 mm
ov = shroud_overlap_nom + 20;   // straight overlap zone on the lens half: 60 mm of travel range

module rrect(w, h, r) {
  offset(r = r) square([w - 2 * r, h - 2 * r], center = true);
}

// ---------------------------------------------------------------- display half
// z = 0: display end (rectangular socket). z = Ld: lens end (round spigot).
module display_half() {
  spig_len = shroud_overlap_nom + 20;       // straight spigot, 60 mm
  z_spig   = Ld - spig_len;                // start of straight spigot
  difference() {
    union() {
      linear_extrude(sd) rrect(sock_out_w, sock_out_h, 4);
      hull() {
        translate([0, 0, sd - 0.01]) linear_extrude(0.01) rrect(sock_out_w, sock_out_h, 4);
        translate([0, 0, z_spig]) linear_extrude(0.01) circle(d = spig_od);
      }
      translate([0, 0, z_spig - 0.01]) linear_extrude(spig_len + 0.01) circle(d = spig_od);
    }
    union() {
      translate([0, 0, -1]) linear_extrude(sd + 1) rrect(sock_in_w, sock_in_h, 3);
      // 45 degree internal shoulder from the socket to the stop opening
      hull() {
        translate([0, 0, sd - 0.01]) linear_extrude(0.01) rrect(sock_in_w, sock_in_h, 3);
        translate([0, 0, sd + shoulder_h]) linear_extrude(0.01) rrect(stop_w, stop_h, 3);
      }
      hull() {
        translate([0, 0, sd + shoulder_h]) linear_extrude(0.01) rrect(stop_w, stop_h, 3);
        translate([0, 0, z_spig]) linear_extrude(0.01) circle(d = spig_id);
      }
      translate([0, 0, z_spig - 0.01]) linear_extrude(spig_len + 1.01) circle(d = spig_id);
    }
  }
}

// ---------------------------------------------------------------- lens half
// Printed orientation: z = 0 overlap socket end (larger), z = Ll lens-side socket end.
module lens_half() {
  z_taper1 = ov;                 // end of straight overlap socket
  z_sock   = Ll - sl;            // start of straight lens-side socket
  difference() {
    union() {
      linear_extrude(z_taper1) circle(d = ov_out_d);
      hull() {
        translate([0, 0, z_taper1 - 0.01]) linear_extrude(0.01) circle(d = ov_out_d);
        translate([0, 0, z_sock]) linear_extrude(0.01) circle(d = ls_out_d);
      }
      translate([0, 0, z_sock - 0.01]) linear_extrude(sl + 0.01) circle(d = ls_out_d);
    }
    union() {
      translate([0, 0, -1]) linear_extrude(z_taper1 + 1) circle(d = ov_in_d);
      hull() {
        translate([0, 0, z_taper1 - 0.01]) linear_extrude(0.01) circle(d = ov_in_d);
        translate([0, 0, z_sock]) linear_extrude(0.01) circle(d = ls_stop_d);
      }
      translate([0, 0, z_sock - 0.01]) linear_extrude(sl + 1.01) circle(d = ls_in_d);
    }
  }
}

if (part == "display_half") display_half();
else if (part == "lens_half") lens_half();
else {
  display_half();
  translate([sock_out_w / 2 + ov_out_d / 2 + 20, 0, 0]) lens_half();
}

echo(str("Display half: socket inner ", sock_in_w, " x ", sock_in_h, " mm, depth ", sd,
         " mm; spigot OD ", spig_od, " mm; length ", Ld, " mm"));
echo(str("Lens half: overlap socket ID ", ov_in_d, " mm; lens socket ID ", ls_in_d,
         " mm (over sleeve lip OD ", sleeve_lip_od, "), depth ", sl, " mm; length ", Ll, " mm"));
echo(str("Assembled length range = ", Ld + Ll - (shroud_overlap_nom + 20), " .. ", Ld + Ll - 15,
         " mm; nominal overlap ", shroud_overlap_nom, " mm"));
