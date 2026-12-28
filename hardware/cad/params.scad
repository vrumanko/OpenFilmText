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
rail_center_spacing  = 60.0;   // [DESIGN] centre-to-centre spacing of the two parallel 2020 rails (40 mm inner gap, 80 mm outer-to-outer); rails bolt on top of 3x 300 mm under-rail cross members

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
carrier_gusset_overlap = 16.0; // [DESIGN] min. height the gussets reach up the plate back (from the plate bottom)
carrier_skirt_overlap  = 4.0;  // [DESIGN] skirt (plate extension down to the base) overlap with the plate

// ---------------------------------------------------------------- optical axis height
// Height of the lens optical axis above the BOTTOM of the AE Motor Drive FN
// (the face that rests on the camera sled). Canon publishes only overall sizes
// (New F-1 body 147 x 97 x 48 mm; with AE Motor Drive FN + Battery Pack FN
// 157(W) x 127(H) x 82(D) mm), not this height.  // VERIFY ON UNIT
// Measure from the face that rests on the sled TOP to the lens centre, with everything that
// sits between sled and camera installed: if you use a macro focusing rail and/or a
// quick-release clamp (assembly_guide.md section 3), their full height belongs in this value.
camera_optical_axis_z = 70.0;  // PLACEHOLDER - measure on your unit (camera + optional focusing rail / clamp)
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
sled_m5_cb_w         = 10.5;   // counterbore slot width for M5 button heads (ISO 7380, head d 9.5)
sled_m5_cb_depth     = 3.2;    // head height 2.75 -> head 0.45 below the sled top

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

// front lip on the carrier that locates the light-shroud collar / panel outline
lip_gap              = 0.6;    // clearance between panel outline and lip
lip_w                = 3.0;    // lip width
lip_h                = 2.0;    // lip height toward the camera
lip_outer_round      = 1.0;    // outer edge rounding of the lip (offset r = 1 grows the outline by 1 mm)
lip_outer_w          = panel_w + 2*(lip_gap + lip_w + lip_outer_round); // 149.6 real outer size of the lip
lip_outer_h          = panel_h + 2*(lip_gap + lip_w + lip_outer_round); // 83.96

// ---------------------------------------------------------------- display-side light-shroud collar
// The collar is a tray: its rear pocket houses the whole panel (the glass stands
// panel_front_to_standoff = 8.7 mm in front of the carrier plate) plus collar_air_gap,
// so the front wall and the baffle start IN FRONT of the glass and never press on it.
collar_open_w        = crop_w + 2.0;  // 105.0 opening, 1.0 mm outside the 3:2 crop on each side
collar_open_h        = crop_h + 1.2;  // 69.9 opening, 0.6 mm outside active height (top/bottom bezel is 3.03)
collar_wall          = 3.0;
collar_depth         = 22.0;   // baffle depth toward the lens, measured from the collar front wall
collar_flange_w      = panel_w + 2*carrier_margin_x; // matches carrier plate width
collar_flange_h      = 100.0;
collar_air_gap       = 0.5;    // [DESIGN] air gap between the panel glass and the collar front wall
collar_front_t       = 2.4;    // [DESIGN] front wall thickness in front of the glass (covers the bezel)
collar_panel_clear   = 0.6;    // [DESIGN] clearance around the panel outline inside the pocket
collar_lip_clear     = 0.4;    // [DESIGN] clearance around the carrier front lip (per side)
collar_pocket_depth  = panel_front_to_standoff + collar_air_gap;   // 9.2 panel pocket depth
collar_flange_t      = collar_pocket_depth + collar_front_t;       // 11.6 tray thickness
collar_cb_depth      = 1.6;    // M3 head counterbore depth on the camera side
collar_cable_notch_depth = panel_front_to_pcb_back + 0.5;  // 5.2: cable notches stay behind the glass
collar_tube_lip_h    = 6.0;    // front lip height (axial) that locates the shroud sleeve
collar_lip_raise     = 1.5;    // [DESIGN] radial step of the front lip beyond the baffle outer wall (retention step)
collar_bolt_dx       = panel_w/2 + 6.0;  // M3 bolts outside the panel outline
collar_bolt_dz       = 44.0;
collar_front_x       = -(collar_flange_t + collar_depth + collar_tube_lip_h); // -39.6: collar front in bench X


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

// ---------------------------------------------------------------- 3-point kinematic tip/tilt stage
// Base on the two 2020 rails + tilting plate bolted to the back of the Waveshare carrier.
// The carrier must be printed WITHOUT its own base bracket and gussets for this
// (waveshare_16103_carrier.scad, -D carrier_include_base=false).
kin_base_t           = 6.0;   // [DESIGN] base foot thickness on the rails
kin_base_len         = 56.0;  // [DESIGN] base foot length along the rails (X), behind the fixed plate
kin_base_extra_y     = 16.0;  // [DESIGN] base foot extends beyond the rail outer faces
kin_fixed_t          = 5.0;   // [DESIGN] fixed vertical plate thickness
kin_tilt_t           = 8.0;   // [DESIGN] tilting plate thickness (nut traps open on its FRONT face)
kin_gap              = 11.0;  // [DESIGN] nominal gap between tilting plate back and fixed plate front
kin_plate_half_y     = 86.0;  // [DESIGN] half width of tilting / fixed plates (carrier half width 82.2)
// Plate heights follow the optical axis (= carrier plate extents), so changing
// camera_optical_axis_z moves the whole stage with the carrier.
kin_plate_bot        = optical_axis_above_rail - panel_h/2 - carrier_bottom_drop;  // = carrier plate bottom
kin_plate_top        = optical_axis_above_rail + panel_h/2 + carrier_top_margin;   // = carrier plate top
kin_fixed_bot        = 0.0;   // fixed plate starts on the rail top / foot
// 3 adjustment points, right triangle, [Y, Z offset from the optical axis] in bench
// coordinates. Chosen inside the panel outline, clear of the M2.5 counterbores, the
// HDMI/audio relief pockets and the cable notches of the carrier.
kin_pivot_rel        = [-22.0, -8.0];  // [DESIGN] pivot corner
kin_tip_rel          = [ 22.0, -8.0];  // [DESIGN] horizontal from pivot: rotation about the vertical axis
kin_tilt_rel         = [-22.0, 36.0];  // [DESIGN] vertical above pivot: rotation about the horizontal axis
kin_pivot            = [kin_pivot_rel[0], optical_axis_above_rail + kin_pivot_rel[1]];
kin_tip_screw        = [kin_tip_rel[0],   optical_axis_above_rail + kin_tip_rel[1]];
kin_tilt_screw       = [kin_tilt_rel[0],  optical_axis_above_rail + kin_tilt_rel[1]];
kin_adjust_range_deg = 3.0;   // [DESIGN] required +/- tip/tilt range
kin_spring_od        = 7.0;   // [DESIGN] compression spring outer diameter 6-7 mm (OFT-017). VERIFY ON UNIT
kin_spring_free_len  = 18.0;  // [DESIGN] spring free length 15-20 mm. VERIFY ON UNIT
kin_spring_seat_d    = 7.8;   // plain locating recess for the spring (spring OD + 0.8)
kin_spring_seat_depth = 1.2;
kin_fixed_hole_d     = 5.0;   // adjuster hole in the fixed plate: room for the +/-3 deg screw angle
kin_nut_trap_depth   = 4.0;   // adjuster nut trap depth from the tilting plate FRONT face
kin_adjust_screw_len = 25;    // M3 x 25 adjusters
kin_washer_t         = 0.5;   // M3 washer under the adjuster head
kin_relief_d         = 4.0;   // blind relief hole in the carrier back for the adjuster tip
kin_relief_depth     = 3.4;   // (carrier 5.0 mm: 1.6 mm web remains)
assert(kin_plate_bot >= 1, "camera_optical_axis_z too small: tilting plate would hit the rails");
m3_clear_d           = 3.4;   // M3 clearance hole
m3_nut_af            = 5.5;   // M3 hex nut across flats
m3_nut_trap_af       = 5.8;   // nut trap across flats
m3_nut_t             = 2.4;   // M3 hex nut thickness
m3_nut_trap_depth    = 2.8;

// ---------------------------------------------------------------- 52 mm lens light-shroud adapter
// Canon New FD 100mm f/4 Macro filter thread 52 mm [CANON]. The adapter is bonded or
// press-fitted onto a commercial 52 mm metal filter / step-up ring, so no printed M52x0.75 thread.
lens_front_barrel_od = 60.0;  // front barrel outer diameter of the FD 100mm f/4 Macro. VERIFY ON UNIT
filter_ring_od       = 55.0;  // outer diameter of the commercial 52 mm filter / step-up ring. VERIFY ON UNIT
filter_ring_h        = 6.0;   // height of that ring. VERIFY ON UNIT
adapter_ring_fit     = 0.3;   // [DESIGN] diametral clearance of the ring socket (glue / press fit)
adapter_socket_wall  = 3.0;   // [DESIGN] wall around the ring socket
adapter_socket_depth = 5.0;   // [DESIGN] depth of the ring socket
adapter_clear_d      = 49.0;  // [DESIGN] clear aperture (>= 48 mm, no vignetting at 1:2.86)
adapter_collar_od    = 74.0;  // [DESIGN] outer diameter of the lens-side shroud sleeve
adapter_collar_h     = 16.0;  // [DESIGN] lens-side shroud sleeve height above the shoulder
adapter_lip_h        = 2.5;   // [DESIGN] raised retention lip height (radial)
adapter_lip_w        = 3.0;   // [DESIGN] raised retention lip width (axial)
adapter_groove_depth = 1.2;   // [DESIGN] retention groove for a rubber band / tie
adapter_groove_w     = 3.0;
adapter_shoulder_t   = 3.0;   // [DESIGN] shoulder thickness between socket and shroud sleeve

// ---------------------------------------------------------------- telescoping light-shroud tube (shroud_tube_tapered.scad)
// Two printed halves between the display-side collar and the lens-side shroud sleeve (74 mm OD,
// shared by lens_shroud_adapter_52mm.scad and lens_shroud_clamp_barrel.scad).
// Display half: rectangular socket over the raised collar lip -> round spigot.
// Lens half: round socket over the spigot -> round socket over the lens-side shroud sleeve.
shroud_wall            = 2.4;   // [DESIGN] wall thickness of both halves
shroud_fit             = 0.6;   // [DESIGN] diametral / per-side sliding clearance at every slip joint
shroud_display_len     = 180.0; // [DESIGN] display half length along the optical axis (<= 190 mm, prints upright)
shroud_lens_len        = 180.0; // [DESIGN] lens half length along the optical axis (<= 190 mm, prints upright)
shroud_spigot_od       = 96.0;  // [DESIGN] outer diameter of the round telescoping spigot / overlap zone
shroud_overlap_nom     = 40.0;  // [DESIGN] nominal telescoping overlap (adjustable ~15-60 mm)

// ---------------------------------------------------------------- lens barrel clamp shroud adapter (lens_shroud_clamp_barrel.scad)
// Slip-on split-ring clamp on the lens front barrel: alternative to gluing a 52 mm filter ring.
clamp_fit              = 0.4;   // [DESIGN] diametral clearance of the clamp bore on the barrel (before tightening)
clamp_len              = 14.0;  // [DESIGN] clamp ring length along the barrel
clamp_wall             = 4.0;   // [DESIGN] clamp ring wall
clamp_slit_w           = 2.0;   // [DESIGN] split gap
clamp_lug_t            = 7.0;   // [DESIGN] lug thickness along the clamp screw axis
clamp_lug_w            = 12.0;  // [DESIGN] lug width along the optical axis
clamp_lug_h            = 12.0;  // [DESIGN] lug height (radial)
clamp_screw_offset     = 5.5;   // [DESIGN] screw axis distance outside the clamp outer surface

// ---------------------------------------------------------------- fastener stack-ups (checked by check_assembly.py)
m3_nut_recess_depth  = 3.0;    // hex recess for the collar-bolt nuts on the back of the tilting plate
// grip of the collar bolts: under-head face to nut bearing face
collar_bolt_grip_base = collar_flange_t - collar_cb_depth + carrier_plate_t;                        // 15.0
collar_bolt_grip_kin  = collar_flange_t - collar_cb_depth + carrier_plate_t + (kin_tilt_t - m3_nut_recess_depth); // 20.0
collar_bolt_len_base  = 20;    // M3 x 20: carrier with base (nut on the carrier back)
collar_bolt_len_kin   = 25;    // M3 x 25: collar + carrier (no base) + tilting plate
clamp_screw_len       = 16;    // M3 x 16 across the two barrel-clamp lugs
