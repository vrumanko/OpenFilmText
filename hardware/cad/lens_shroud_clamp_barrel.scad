// OpenFilmText - Lens-side barrel-clamp light-shroud adapter for the Canon New FD 100mm f/4 Macro
// SPDX-License-Identifier: CERN-OHL-S-2.0
// Copyright (c) 2026 Vladimir Rumanko / BLUEGEM
//
// Slip-on alternative to lens_shroud_adapter_52mm.scad: instead of bonding a donor 52 mm
// metal filter ring into a socket, a split ring slips over the lens front barrel
// (lens_front_barrel_od, VERIFY ON UNIT) and is tightened with 1x M3 x 16 screw + M3 nut
// across the two lugs, which sit on either side of the slit (+Y and -Y, both at +X).
// The nut sits in a hex trap in the outer face of the -Y lug; grip 13.2 mm, so the screw
// tip ends flush with that face. Nothing is glued and the filter thread stays free.
//
// In front of the clamp a shoulder steps to the clear aperture (adapter_clear_d = 49 mm),
// and the forward shroud sleeve is identical to the 52 mm adapter: OD adapter_collar_od
// (74 mm), circumferential groove for a rubber band or tie, raised retention lip at the
// display-side end. The lens half of shroud_tube_tapered.scad fits both lens-side adapters.
//
// Rear = lens side (Z = 0 on the print bed). Front = display side.
//
// Print: matte black PETG/PLA, rear face down, 0.2 mm layers, 4 perimeters, no supports
// (the horizontal M3 holes in the lugs are small; the shoulder to the aperture, the step to
// the sleeve, the lip underside and the groove ceiling are 45 degree cones).
// Paint the inside matte black.
//   openscad -o stl/lens_shroud_clamp_barrel.stl lens_shroud_clamp_barrel.scad

include <params.scad>

bore_d     = lens_front_barrel_od + clamp_fit;
clamp_od   = bore_d + 2 * clamp_wall;
z_sh       = clamp_len;                         // top of clamp ring / bottom of shoulder
z_sleeve   = clamp_len + adapter_shoulder_t;
z_top      = z_sleeve + adapter_collar_h;
sleeve_r   = adapter_collar_od / 2;
lip_r      = sleeve_r + adapter_lip_h;

lug_x0     = clamp_od / 2 - 1.0;                // lugs start inside the ring wall
lug_x1     = clamp_od / 2 + clamp_screw_offset + 4.0;
screw_x    = clamp_od / 2 + clamp_screw_offset;
screw_z    = clamp_len / 2;

// raised retention lip at the display-side end, with a 45 degree chamfer underneath
// (printable without supports)
module retention_lip() {
  translate([0, 0, z_top - adapter_lip_w])
    cylinder(h = adapter_lip_w, d = adapter_collar_od + 2 * adapter_lip_h);
  translate([0, 0, z_top - adapter_lip_w - adapter_lip_h])
    cylinder(h = adapter_lip_h + 0.01, d1 = adapter_collar_od, d2 = adapter_collar_od + 2 * adapter_lip_h);
}

// retention groove for a rubber band / tie below the lip chamfer: flat floor, 45 degree ceiling
module retention_groove() {
  r_in = adapter_collar_od / 2 - adapter_groove_depth;
  r_out = adapter_collar_od / 2 + adapter_lip_h + 1;
  z1 = z_top - adapter_lip_w - adapter_lip_h - 0.5 - adapter_groove_depth;  // ceiling start (inner)
  z0 = z1 - adapter_groove_w;                                                    // floor
  rotate_extrude()
    polygon([[r_in, z0], [r_out, z0], [r_out, z1 + (r_out - r_in)], [r_in, z1]]);
}

module clamp_adapter() {
  difference() {
    union() {
      // split clamp ring around the lens barrel
      cylinder(h = z_sleeve, d = clamp_od);
      // 45 degree outer step from the clamp ring to the sleeve (above the split)
      if (adapter_collar_od > clamp_od)
        translate([0, 0, z_sleeve - (adapter_collar_od - clamp_od) / 2])
          cylinder(h = (adapter_collar_od - clamp_od) / 2 + 0.01, d1 = clamp_od, d2 = adapter_collar_od);
      // forward shroud sleeve (same interface as lens_shroud_adapter_52mm.scad)
      translate([0, 0, z_sleeve - 0.01])
        cylinder(h = adapter_collar_h + 0.01, d = adapter_collar_od);
      retention_lip();
      // two clamp lugs at +X, one on each side of the slit (+Y and -Y)
      for (s = [-1, 1])
        translate([lug_x0, s > 0 ? clamp_slit_w / 2 : -clamp_slit_w / 2 - clamp_lug_t, 0])
          cube([lug_x1 - lug_x0, clamp_lug_t, clamp_lug_w]);
    }
    // clear aperture through the shoulder and sleeve
    translate([0, 0, z_sh])
      cylinder(h = z_top - z_sh + 1, d = adapter_clear_d);
    // 45 degree shoulder from the clamp bore to the clear aperture
    translate([0, 0, z_sh - 0.01])
      cylinder(h = (bore_d - adapter_clear_d) / 2 + 0.01, d1 = bore_d, d2 = adapter_clear_d);
    // clamp bore, open at the rear
    translate([0, 0, -1])
      cylinder(h = z_sh + 1, d = bore_d);
    // split through the ring wall and between the lugs
    translate([clamp_od / 2 - clamp_wall - 1, -clamp_slit_w / 2, -1])
      cube([lug_x1 - clamp_od / 2 + clamp_wall + 2, clamp_slit_w, clamp_len + 1]);
    // M3 clamp screw through both lugs (axis along Y)
    translate([screw_x, -clamp_slit_w / 2 - clamp_lug_t - 1, screw_z])
      rotate([-90, 0, 0]) cylinder(h = 2 * clamp_lug_t + clamp_slit_w + 2, d = m3_clear_d);
    // hex nut trap on the outer face of the -Y lug
    translate([screw_x, -clamp_slit_w / 2 - clamp_lug_t - 0.01, screw_z])
      rotate([-90, 0, 0]) cylinder(h = m3_nut_trap_depth + 0.01, d = m3_nut_trap_af / cos(30), $fn = 6);
    retention_groove();
  }
}

clamp_adapter();

echo(str("Lens front barrel OD (VERIFY ON UNIT) = ", lens_front_barrel_od, " mm; clamp bore = ", bore_d, " mm"));
echo(str("Clear aperture = ", adapter_clear_d, " mm; shroud sleeve OD = ", adapter_collar_od,
         " mm; over lip = ", adapter_collar_od + 2 * adapter_lip_h, " mm"));
echo(str("Overall height = ", z_top, " mm; clamp screw M3 x ", clamp_screw_len, " across lugs at x = ", screw_x,
         "; grip = ", 2 * clamp_lug_t + clamp_slit_w - m3_nut_trap_depth, " mm"));
