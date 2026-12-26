// OpenFilmText - parametric dimensions for the 2020 optical bench and
// Waveshare 5.5" HDMI AMOLED (SKU 16103) carrier.
// SPDX-License-Identifier: CERN-OHL-S-2.0
// Copyright (c) 2026 Vladimir Rumanko / BLUEGEM
//
// Units: millimetres. Coordinate convention (docs/hardware CAD README):
//   X = rail / optical axis, Y = horizontal across the bench, Z = vertical up.
//   Z = 0 is the TOP face of the 2020 rails.
//
// Source tags used below:
//   [WS-2D]  Waveshare official 2D drawing "5.5inch HDMI AMOLED" (wiki, 2D Drawing PDF)
//   [WS-3D]  Waveshare official 3D STEP model 5_5INCH-HDMI-AMOLED_ASM (2024-04-29)
//   [WS-WIKI] Waveshare wiki text (M2.5x4 screw limit)
//   [CANON]  Canon Camera Museum specifications
//   [DESIGN] OpenFilmText design choice (free parameter)
//   // VERIFY ON UNIT  -> not published / unit-dependent: measure with calipers before printing

$fn = 48;

// ---------------------------------------------------------------- 2020 rail
rail_size            = 20.0;   // 2020 profile 20 x 20 mm (Misumi HFS5-2020)
rail_slot_mouth      = 6.0;    // B-type slot mouth 6 mm; V-slot mouth is wider at the face. VERIFY ON UNIT
rail_length          = 700.0;  // [DESIGN] recommended rail length (650-750 mm acceptable)
rail_center_spacing  = 60.0;   // [DESIGN] centre-to-centre spacing of the two parallel rails. VERIFY ON UNIT (depends on cross members)

// ---------------------------------------------------------------- Waveshare 16103 panel
panel_w              = 140.40; // [WS-2D] outline width 140.40 +/- 0.05 (CG OD)
panel_h              = 74.76;  // [WS-2D] outline height 74.76 +/- 0.05 (CG OD)
panel_corner_r       = 3.0;    // [WS-3D] approx. outline corner radius (drawing shows rounded corners)
active_w             = 121.76; // [WS-2D] active area 121.76 +/- 0.10 (CG VA); centred horizontally (side bezels 9.32)
active_h             = 68.70;  // [WS-2D] active area 68.70 +/- 0.10 (CG VA); centred vertically (top/bottom bezels 3.03)
crop_w               = 103.0;  // centred 3:2 crop 1620x1080 px (exact 121.76*1620/1920 = 102.735)
crop_h               = 68.70;  // full active height
panel_front_to_pcb_back   = 4.70; // [WS-2D] glass front to PCB back
panel_front_to_standoff   = 8.70; // [WS-2D] glass front to rear face of the M2.5 standoffs
panel_total_depth         = 11.03; // [WS-3D] glass front to rearmost point (HDMI shell); wiki: 11 mm with HDMI holder
standoff_od          = 5.50;   // [WS-3D] SMTSO M2.5 standoff outer diameter
standoff_proud       = panel_total_depth - panel_front_to_standoff; // 2.33: HDMI shell stands proud of standoff rear plane

// 8x M2.5 standoffs [WS-3D], coordinates in the FRONT view (as seen by the camera):
// +X_panel = right, +Y_panel = up. Origin = centre of the module outline (= centre of active area and 3:2 crop).
// Cross-checked with [WS-2D]: outer horizontal span 122.0, vertical span 62.50, 4.0 from PCB edge.
// Pattern is NOT symmetric: check orientation against the drawing before drilling/printing.
panel_holes = [
  [ 61.75,  31.13],
  [ 61.75, -16.60],
  [ 39.75,  25.60],
  [ 39.75, -23.40],
  [-18.25,  25.60],
  [-18.25, -23.40],
  [-60.22,  31.13],
  [-48.25, -31.37]
];

// Rear components that stand proud of the standoff rear plane, front-view coordinates [WS-3D]
hdmi_box   = [  4.29, 19.29, -28.89, -16.74]; // [x0, x1, z0, z1] HDMI shell, 2.33 proud
audio_box  = [ -14.41, -6.11, -28.97, -14.97]; // 3.5 mm audio jack, 0.79 proud
// Edge connectors on the BOTTOM long edge (front view), cable plugs exit downward [WS-3D]/[WS-2D]
usb_bottom_x  = [ 27.98, 36.03]; // Micro-USB on bottom edge (front-view x; model X -36.03..-27.98)
hdmi_x        = [  4.29, 19.29]; // HDMI (front-view x)
audio_x       = [-14.41, -6.11]; // 3.5 mm audio jack (front-view x)
usb_side_x    = [-46.36, -40.78]; // second Micro-USB on the back, front-view left half (model X 40.78..46.36)
usb_side_z    = [ 15.57, 23.62]; // its vertical extent; plug direction not confirmed. VERIFY ON UNIT
pcb_bottom_z  = -35.12;          // [WS-3D] PCB lower edge (outline bottom is -37.38)

m25_clear_d      = 2.9;   // M2.5 clearance hole
m25_head_cb_d    = 5.2;   // counterbore for M2.5 socket/pan head
m25_screw_max    = 4.0;   // [WS-WIKI] screws MUST NOT exceed M2.5x4
clamp_web_t      = 1.6;   // [DESIGN] material left under the screw head -> penetration 4.0-1.6 = 2.4 mm into standoff
pocket_clear     = 0.6;   // clearance around proud components

// ---------------------------------------------------------------- carrier plate
carrier_plate_t      = 5.0;   // [DESIGN] vertical plate thickness
carrier_margin_x     = 12.0;  // [DESIGN] plate border beyond panel outline, left/right
carrier_top_margin   = 14.0;  // [DESIGN] plate border above panel outline (fits the 100 mm collar flange)
carrier_bottom_drop  = 14.0;  // [DESIGN] plate extends below panel outline (cable notches)
carrier_base_t       = 6.0;   // [DESIGN] base bracket thickness
carrier_base_len     = 50.0;  // [DESIGN] base bracket length along the rail (X)
carrier_base_extra_y = 16.0;  // [DESIGN] base extends beyond rail outer faces
m5_slot_w            = 5.5;   // M5 clearance slot
m5_slot_len          = 16.0;  // slot length for lateral adjustment
gusset_t             = 4.0;

// ---------------------------------------------------------------- optical axis height
// Height of the lens optical axis above the BOTTOM of the AE Motor Drive FN
// (the face that rests on the camera sled). Canon publishes only overall sizes
// (New F-1 body 147 x 97 x 48 mm; with AE Motor Drive FN + Battery Pack FN
// 157(W) x 127(H) x 82(D) mm), not this height.  // VERIFY ON UNIT
camera_optical_axis_z = 70.0;  // PLACEHOLDER - measure from AE Motor Drive FN base to lens centre on your unit
sled_thickness        = 8.0;   // [DESIGN] camera sled plate thickness
optical_axis_above_rail = camera_optical_axis_z + sled_thickness;

// ---------------------------------------------------------------- camera sled
sled_len             = 110.0;  // [DESIGN] along the rail
sled_extra_y         = 16.0;   // [DESIGN] sled extends beyond rail outer faces
tripod_slot_w        = 6.8;    // 1/4"-20 screw clearance (6.35 mm) + clearance
tripod_slot_len      = 50.0;   // fore-aft adjustment slot
tripod_head_cb_w     = 12.0;   // underside counterbore slot for the 1/4"-20 screw head
tripod_head_cb_depth = 3.5;
sled_lip_h           = 6.0;    // anti-rotation rear reference lip height above sled top
sled_lip_t           = 5.0;
sled_lock_tab_len    = 18.0;

// ---------------------------------------------------------------- camera / lens (layout drawing)
camera_body_w        = 147.0;  // [CANON] New F-1 body with Eye-Level Finder FN: 147 x 97 x 48 mm
camera_body_h        = 97.0;   // [CANON]
camera_body_d        = 48.0;   // [CANON]
combo_w              = 157.0;  // AE Motor Drive FN manual: with Battery Pack FN 157(W) x 127(H) x 82(D)
combo_h              = 127.0;
combo_d              = 82.0;
lens_max_d           = 70.3;   // [CANON] New FD 100mm f/4 Macro max diameter x length 70.3 x 95
lens_length          = 95.0;   // [CANON]
lens_filter_thread   = 52.0;   // [CANON]
fd_flange_focal_dist = 42.0;   // Canon FD flange focal distance (nominal)

// ---------------------------------------------------------------- optics
film_w               = 36.0;
focal_length         = 100.0;
magnification        = film_w / crop_w;                 // 0.34951
object_distance      = focal_length * (1 + 1/magnification); // lens -> display, thin lens ~386.1
image_distance       = focal_length * (1 + magnification);   // lens -> film, thin lens ~135.0
film_to_screen       = object_distance + image_distance;     // ~521.1

// ---------------------------------------------------------------- light shroud collar
collar_open_w        = crop_w + 2.0;  // 105.0 opening, 1.0 mm outside the 3:2 crop on each side
collar_open_h        = crop_h + 1.2;  // 69.9 opening, 0.6 mm outside active height (top/bottom bezel is 3.03)
collar_wall          = 3.0;
collar_depth         = 22.0;   // baffle depth toward the lens
collar_flange_w      = panel_w + 2*carrier_margin_x; // matches carrier plate width
collar_flange_h      = 100.0;
collar_flange_t      = 4.0;
collar_tube_lip_h    = 6.0;    // raised lip that locates the shroud tube
collar_bolt_dx       = panel_w/2 + 6.0;  // M3 bolts outside the panel outline
collar_bolt_dz       = 44.0;

// front lip on the carrier that locates the light-shroud collar / panel outline
lip_gap              = 0.6;    // clearance between panel outline and lip
lip_w                = 3.0;    // lip width
lip_h                = 2.0;    // lip height toward the camera

// ---------------------------------------------------------------- Raspberry Pi 4B / 5 (electronics bracket)
// [RPI-4]  Raspberry Pi 4 Model B mechanical drawing RP-008343-DS
// [RPI-5]  Raspberry Pi 5 mechanical drawing RP-008347-DS
// Both boards: outline 85 x 56 mm, four mounting holes 58 x 49 mm centre-to-centre,
// hole centres 3.5 mm from the left, top and bottom edges (23.5 mm from the right / USB edge).
// GPIO header runs along the top long edge; USB-C power + micro HDMI on the bottom edge (Pi 4)
// or left edge / bottom edge (Pi 5); microSD on the left short edge.
rpi_l                = 85.0;   // [RPI-4][RPI-5] board length (long edge, GPIO side)
rpi_w                = 56.0;   // [RPI-4][RPI-5] board width
rpi_hole_pitch_x     = 58.0;   // [RPI-4][RPI-5] mounting hole pitch along the long edge
rpi_hole_pitch_y     = 49.0;   // [RPI-4][RPI-5] mounting hole pitch along the short edge
rpi_hole_inset       = 3.5;    // [RPI-4][RPI-5] hole centre from left / top / bottom edge
rpi_corner_r         = 3.0;    // [RPI-4] corner radius
rpi_standoff_h       = 5.0;    // [DESIGN] standoff height so underside solder joints clear the plate
rpi_standoff_od      = 6.0;    // [DESIGN] M2.5 boss outer diameter
rpi_hole_d           = 2.9;    // M2.5 clearance

// ---------------------------------------------------------------- OpenFilmText trigger PCB (electronics/kicad/openfilmtext_trigger)
// Must match openfilmtext_trigger.kicad_pcb: 50.0 x 35.0 mm outline, 4x M3 holes at 42.0 x 27.0 mm pitch
// (hole centres 4.0 mm from each edge).
trig_pcb_l           = 50.0;   // [DESIGN] trigger PCB length
trig_pcb_w           = 35.0;   // [DESIGN] trigger PCB width
trig_hole_pitch_x    = 42.0;   // [DESIGN] M3 hole pitch, matches KiCad PCB
trig_hole_pitch_y    = 27.0;   // [DESIGN] M3 hole pitch, matches KiCad PCB
trig_standoff_h      = 5.0;    // [DESIGN] standoff height for THT solder joints
trig_standoff_od     = 7.0;    // [DESIGN] M3 boss outer diameter
trig_hole_d          = 3.4;    // M3 clearance

// ---------------------------------------------------------------- electronics bracket on one 2020 rail (side mounted)
elec_plate_t         = 5.0;    // [DESIGN] base plate thickness
elec_flange_t        = 5.0;    // [DESIGN] vertical flange against the rail side
elec_flange_h        = 24.0;   // [DESIGN] flange height above plate bottom
elec_gap             = 10.0;   // [DESIGN] gap between RPi GPIO edge and trigger PCB J1 edge
elec_margin          = 6.0;    // [DESIGN] plate margin around the boards
