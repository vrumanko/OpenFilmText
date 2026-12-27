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
// Print: matte black PETG/PLA, rear face down, 0.2 mm layers, 4 perimeters, no supports.
//   openscad -o stl/lens_shroud_adapter_52mm.stl lens_shroud_adapter_52mm.scad

include <params.scad>

socket_id   = filter_ring_od + adapter_ring_fit;
socket_od   = socket_id + 2 * adapter_socket_wall;
z_shoulder  = adapter_socket_depth;                  // top of socket / bottom of shoulder
z_collar    = adapter_socket_depth + adapter_shoulder_t;
z_top       = z_collar + adapter_collar_h;

module adapter() {
  difference() {
    union() {
      // rear socket wall around the metal ring
      cylinder(h = z_collar, d = socket_od);
      // forward shroud sleeve
      translate([0, 0, z_collar - 0.01])
        cylinder(h = adapter_collar_h + 0.01, d = adapter_collar_od);
      // raised retention lip at the display-side end
      translate([0, 0, z_top - adapter_lip_w])
        cylinder(h = adapter_lip_w, d = adapter_collar_od + 2 * adapter_lip_h);
    }
    // clear aperture through the whole part
    translate([0, 0, -1])
      cylinder(h = z_top + 2, d = adapter_clear_d);
    // ring socket, open at the rear
    translate([0, 0, -1])
      cylinder(h = adapter_socket_depth + 1, d = socket_id);
    // retention groove on the outside of the shroud sleeve, below the lip
    translate([0, 0, z_top - adapter_lip_w - adapter_groove_w - 1.5])
      difference() {
        cylinder(h = adapter_groove_w, d = adapter_collar_od + 2 * adapter_lip_h + 2);
        translate([0, 0, -0.5])
          cylinder(h = adapter_groove_w + 1, d = adapter_collar_od - 2 * adapter_groove_depth);
      }
  }
}

adapter();

echo(str("Filter thread = ", lens_filter_thread, " mm; ring OD (VERIFY ON UNIT) = ", filter_ring_od, " mm"));
echo(str("Socket ID = ", socket_id, " mm, depth = ", adapter_socket_depth, " mm"));
echo(str("Clear aperture = ", adapter_clear_d, " mm"));
echo(str("Overall height = ", z_top, " mm, shroud sleeve OD = ", adapter_collar_od, " mm"));
echo(str("Lens front barrel OD (VERIFY ON UNIT) = ", lens_front_barrel_od, " mm"));
