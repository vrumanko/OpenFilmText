// OpenFilmText - 2020 rail bracket for Raspberry Pi 4/5 + OpenFilmText trigger PCB
// SPDX-License-Identifier: CERN-OHL-S-2.0
// Copyright (c) 2026 Vladimir Rumanko / BLUEGEM
//
// Side-mounts onto ONE 2020 extrusion: a vertical flange bolts to the SIDE slot of the
// rail with 2x M5 screws + T-nuts. A tongue on the outer face of the flange enters the
// rail slot so the bracket sits square and cannot twist. The tongue has a 45 degree
// underside so it prints without support.
//
// Holds the Raspberry Pi 4/5 and the 50 x 35 mm trigger PCB side by side on raised
// standoffs (M2.5 bosses for the Pi, M3 bosses for the trigger PCB).
// The Pi GPIO header faces the trigger PCB J1 input (short 2-wire jumper).
// Open edges: Pi bottom (USB-C / micro HDMI on Pi 4), Pi left (microSD, Pi 5 USB-C),
// trigger PCB outer edge (2.5 mm jack J2).
//
// Coordinates (printed orientation): X along the rail, Y across the plate, Z up.
// Z = 0 is the BACK face (print bed).
//
// Print: matte black PETG/PLA, back face down, 0.2 mm layers, 4 perimeters, 40 % infill,
// no supports.
//   openscad -o stl/electronics_bracket_2020.stl electronics_bracket_2020.scad

include <params.scad>

plate_t   = elec_plate_t;
flange_t  = elec_flange_t;
flange_h  = elec_flange_h;

pi_x0   = elec_margin;
pi_y0   = elec_margin;
trig_x0 = pi_x0 + 4.0;
trig_y0 = pi_y0 + rpi_w + elec_gap;

plate_x1 = pi_x0 + rpi_l + 8.0;          // right edge of the plate, inner face of flange
plate_y1 = trig_y0 + trig_pcb_w + elec_margin;
flange_x1 = plate_x1 + flange_t;

tongue_w   = rail_slot_mouth - 0.6;      // fits the 6 mm slot mouth. VERIFY ON UNIT
tongue_p   = 1.6;                        // projection into the slot
tongue_zc  = plate_t + 10.0;             // slot centre is 10 mm above the rail bottom; plate bottom aligned with rail bottom
tongue_len = 30.0;

m5_slot_len_e = 12.0;

pi_holes = [
  [pi_x0 + rpi_hole_inset, pi_y0 + rpi_hole_inset],
  [pi_x0 + rpi_hole_inset + rpi_hole_pitch_x, pi_y0 + rpi_hole_inset],
  [pi_x0 + rpi_hole_inset, pi_y0 + rpi_hole_inset + rpi_hole_pitch_y],
  [pi_x0 + rpi_hole_inset + rpi_hole_pitch_x, pi_y0 + rpi_hole_inset + rpi_hole_pitch_y]
];
tx_in = (trig_pcb_l - trig_hole_pitch_x) / 2;
ty_in = (trig_pcb_w - trig_hole_pitch_y) / 2;
trig_holes = [
  [trig_x0 + tx_in, trig_y0 + ty_in],
  [trig_x0 + tx_in + trig_hole_pitch_x, trig_y0 + ty_in],
  [trig_x0 + tx_in, trig_y0 + ty_in + trig_hole_pitch_y],
  [trig_x0 + tx_in + trig_hole_pitch_x, trig_y0 + ty_in + trig_hole_pitch_y]
];

module slot_x(len, w, h) {
  hull() for (dx = [-len/2 + w/2, len/2 - w/2])
    translate([dx, 0, 0]) cylinder(h = h, d = w);
}

module bracket() {
  difference() {
    union() {
      // base plate
      cube([plate_x1, plate_y1, plate_t]);
      // vertical flange against the side of the 2020 rail
      translate([plate_x1, 0, 0]) cube([flange_t, plate_y1, flange_h]);
      // alignment tongue + 45 degree support underneath
      translate([flange_x1 - 0.01, plate_y1/2 - tongue_len/2, 0]) {
        translate([0, 0, tongue_zc - tongue_w/2]) cube([tongue_p + 0.01, tongue_len, tongue_w]);
        // 45 degree gusset under the tongue
        hull() {
          translate([0, 0, tongue_zc - tongue_w/2 - tongue_p]) cube([0.01, tongue_len, 0.01]);
          translate([0, 0, tongue_zc - tongue_w/2]) cube([tongue_p + 0.01, tongue_len, 0.01]);
        }
      }
      // Raspberry Pi standoffs
      for (h = pi_holes)
        translate([h[0], h[1], plate_t - 0.01]) cylinder(h = rpi_standoff_h + 0.01, d = rpi_standoff_od);
      // trigger PCB standoffs
      for (h = trig_holes)
        translate([h[0], h[1], plate_t - 0.01]) cylinder(h = trig_standoff_h + 0.01, d = trig_standoff_od);
    }
    // through holes for M2.5 (Pi) and M3 (trigger), nuts on the back
    for (h = pi_holes)
      translate([h[0], h[1], -1]) cylinder(h = plate_t + rpi_standoff_h + 2, d = rpi_hole_d);
    for (h = trig_holes)
      translate([h[0], h[1], -1]) cylinder(h = plate_t + trig_standoff_h + 2, d = trig_hole_d);
    // 2x M5 slots through the flange, along the rail, centred on the rail side slot
    for (y = [plate_y1 * 0.22, plate_y1 * 0.78])
      translate([plate_x1 - 1, y, tongue_zc]) rotate([0, 90, 0]) rotate([0, 0, 90])
        slot_x(m5_slot_len_e, m5_slot_w, flange_t + 2);
  }
}

bracket();

echo(str("Plate = ", plate_x1, " x ", plate_y1, " x ", plate_t, " mm; flange top z = ", flange_h));
echo(str("Pi holes = ", pi_holes));
echo(str("Trigger holes = ", trig_holes));
echo(str("Overall X including tongue = ", flange_x1 + tongue_p));
