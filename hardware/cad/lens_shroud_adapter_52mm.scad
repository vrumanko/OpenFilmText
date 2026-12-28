// OpenFilmText - Lens-side 52 mm filter-ring light-shroud adapter for the Canon New FD 100mm f/4 Macro
// SPDX-License-Identifier: CERN-OHL-S-2.0
// Copyright (c) 2026 Vladimir Rumanko / BLUEGEM
//
// The FD 100mm f/4 Macro has a 52 mm filter thread [CANON]. Instead of printing a fragile
// M52 x 0.75 thread, the adapter has a rear socket that is bonded (or press-fitted) onto a
// cheap commercial 52 mm metal filter ring or step-up ring, which screws onto the lens.
// In front of the socket a shoulder steps down to the clear aperture (adapter_clear_d >= 48 mm),
// and a forward shroud sleeve (74 mm OD) carries the lens half of the telescoping shroud
// (shroud_tube_tapered.scad) that runs back to the display-side light-shroud collar
// (light_shroud_collar.scad). Alternative without a donor filter ring: lens_shroud_clamp_barrel.scad.
// A circumferential groove takes a rubber band or tie,
// and a raised lip at the display-side end keeps the tube from sliding off.
//
// Rear = lens side (Z = 0 on the print bed). Front = display side.
//
// Print: matte black PETG/PLA, rear face down, 0.2 mm layers, 4 perimeters, no supports:
// the step from the socket to the sleeve, the shoulder to the clear aperture, the underside
// of the retention lip and the groove ceiling are all 45 degree cones.
//   openscad -o stl/lens_shroud_adapter_52mm.stl lens_shroud_adapter_52mm.scad

include <params.scad>

socket_id   = filter_ring_od + adapter_ring_fit;
socket_od   = socket_id + 2 * adapter_socket_wall;
z_shoulder  = adapter_socket_depth;                  // top of socket / bottom of shoulder
z_collar    = adapter_socket_depth + adapter_shoulder_t;
z_top       = z_collar + adapter_collar_h;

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

module adapter() {
  difference() {
    union() {
      // rear socket wall around the metal ring
      cylinder(h = z_collar, d = socket_od);
      // 45 degree outer step from the socket wall to the sleeve
      translate([0, 0, z_collar - (adapter_collar_od - socket_od) / 2])
        cylinder(h = (adapter_collar_od - socket_od) / 2 + 0.01, d1 = socket_od, d2 = adapter_collar_od);
      // forward shroud sleeve
      translate([0, 0, z_collar - 0.01])
        cylinder(h = adapter_collar_h + 0.01, d = adapter_collar_od);
      retention_lip();
    }
    // clear aperture through the whole part
    translate([0, 0, -1])
      cylinder(h = z_top + 2, d = adapter_clear_d);
    // 45 degree shoulder from the ring socket to the clear aperture
    translate([0, 0, z_shoulder - 0.01])
      cylinder(h = (socket_id - adapter_clear_d) / 2 + 0.01, d1 = socket_id, d2 = adapter_clear_d);
    // ring socket, open at the rear
    translate([0, 0, -1])
      cylinder(h = adapter_socket_depth + 1, d = socket_id);
    retention_groove();
  }
}

adapter();

echo(str("Filter thread = ", lens_filter_thread, " mm; ring OD (VERIFY ON UNIT) = ", filter_ring_od, " mm"));
echo(str("Socket ID = ", socket_id, " mm, depth = ", adapter_socket_depth, " mm"));
echo(str("Clear aperture = ", adapter_clear_d, " mm"));
echo(str("Overall height = ", z_top, " mm, shroud sleeve OD = ", adapter_collar_od, " mm"));
echo(str("Lens front barrel OD (VERIFY ON UNIT) = ", lens_front_barrel_od, " mm"));
