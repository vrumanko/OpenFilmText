# Optical setup

This document describes how to choose and set up the optics that image the display onto a 24 × 36 mm film frame. The primary display is the **Waveshare 5.5" HDMI AMOLED (SKU 16103)**; a tiled monochrome SPI PMOLED grid remains a low-density fallback. Values are design estimates unless stated otherwise; verify them on the bench.

## 1. Geometry and reproduction ratio

The 35 mm full frame is **24 × 36 mm**. The display is the *object*; the film is the *image*. Because the grid is larger than the frame, the system works in **reduction**.

Define the magnification (reproduction ratio) as

```
m = image size / object size = 36 mm / W_grid        (long side)
                              = 24 mm / H_grid        (short side)
```

where *W_grid* and *H_grid* are the active (lit) dimensions of the display area that is imaged. That area should match 3:2, otherwise the frame is not filled or the display is cropped.

### Primary display: Waveshare 5.5" HDMI AMOLED (SKU 16103)

| Property | Value |
|---|---|
| Panel | 5.5" AMOLED, RGB, 1920 × 1080 landscape (~400 PPI, ~0.0635 mm pixel pitch) |
| Active area | 121.8 × 68.7 mm (16:9) |
| 3:2 crop for 35 mm film | centred **1620 × 1080 px**, ~**103.0 × 68.7 mm** |
| Module outline | 140.4 × 74.76 mm; thickness 4.8 mm (AMOLED + PCB), 11 mm with HDMI holder |
| Interface | HDMI (driver-free on Raspberry Pi); 5 V DC via Micro-USB, 250 mA (all black) to 650 mA (all white) |
| Cover | glossy toughened glass (6H), capacitive touch (touch not used) |

The panel is 16:9, while the film frame is 3:2. The renderer therefore draws the frame into the centred 1620 × 1080 region of a 1920 × 1080 image and leaves 150 px black pillarboxes on the left and right. Those pillarboxes are unlit AMOLED pixels (true black) and fall outside the film frame.

```
m = 36.0 mm / 103.0 mm ≈ 0.350      (long side)
m = 24.0 mm / 68.7 mm  ≈ 0.349      (short side)
reduction ≈ 103.0 / 36.0 ≈ 2.86 : 1
```

One display pixel (~0.0635 mm) is imaged to about 0.0635 × 0.35 ≈ **22 µm** on film.

| Object area imaged | Width | Magnification m | Reduction | Comment |
|---|---|---|---|---|
| **Waveshare 16103, centred 3:2 crop** | **103.0 mm** | **≈ 0.35** | **≈ 1:2.86** | **Primary configuration** |
| Waveshare 16103, full 16:9 width (not used for 3:2 frames) | 121.8 mm | ≈ 0.30 | ≈ 1:3.4 | Would letterbox vertically on 3:2 film |

### Other display sizes (fallback tiled grids)

| Grid active width W | Magnification m | Reduction | Comment |
|---|---|---|---|
| 72 mm | 0.50 | 1:2 | Short bench, larger characters on the display needed |
| 108 mm | 0.33 | 1:3 | Moderate |
| 144 mm | 0.25 | 1:4 | Typical target for a 2×3 grid of small modules |
| 180 mm | 0.20 | 1:5 | Longer bench; lens must cover the field well |

For tiled fallback grids, the physical gaps (bezels) between OLED modules are imaged as dark bands. Either keep them narrow relative to character size, or lay out text per tile so that no character crosses a gap (the renderer does the latter by default).

## 2. Working distance and lens choice

For a thin lens of focal length *f*, the object distance *s_o* (lens to object) and image distance *s_i* (lens to image) satisfy

```
1/s_o + 1/s_i = 1/f
m = s_i / s_o
⇒ s_o = f · (1 + 1/m)
⇒ s_i = f · (1 + m)
⇒ total object-to-image distance ≈ f · (2 + m + 1/m)
```

Real lenses are not thin; distances are measured from the principal planes, so treat these as starting estimates and set the final position by focusing on the bench.

**Primary display (m ≈ 0.35, Waveshare 16103 3:2 crop):**

| Lens f | Object distance s_o (lens to display) | Image distance s_i (lens to film) | Total track |
|---|---|---|---|
| 90 mm | ≈ 347 mm | ≈ 122 mm | ≈ 469 mm |
| 100 mm | ≈ 386 mm | ≈ 135 mm | ≈ 521 mm |
| 105 mm | ≈ 405 mm | ≈ 142 mm | ≈ 547 mm |
| 135 mm | ≈ 521 mm | ≈ 182 mm | ≈ 703 mm |
| 150 mm | ≈ 579 mm | ≈ 202 mm | ≈ 782 mm |

A reduction of about 1:2.86 is close to the reproduction ratios that 90–105 mm macro lenses are designed for, which is why they are the preferred choice for the primary display.

### Locked lens: Canon New FD 100mm f/4 Macro

| Property | Value |
|---|---|
| Optical construction | 5 elements in 3 groups |
| Maximum magnification | native 1:2 (0.5×) without extension tubes |
| Minimum focus distance | 0.45 m |
| Filter thread | 52 mm |
| Aperture | flat-field, edge-to-edge sharpness at f/5.6–f/8 |
| Working distance | comfortable at the project's ~1:2.86 (m ≈ 0.35×) reduction; thin-lens estimate for f = 100 mm: lens-to-display ≈ 386 mm, total track ≈ 521 mm |

No extension tubes or bellows are required for this reduction. They are optional only for testing magnifications beyond 1:2.

**Alternative:** Canon New FD 50mm f/3.5 Macro, a cheaper and more compact native 1:2 flat-field lens. Its shorter focal length gives a shorter working distance.

**Focusing screens (optional):** Canon Focusing Screen **FN-AD** or **FN-PD** (Laser Matte with a 7 mm etched grid, useful for copy work and squaring the 3:2 frame), or **FN-AC** / **FN-PC** (Overall Laser Matte) for a brighter, unobstructed view.

**Other magnifications (for reference):**

| Lens f | m = 0.5 | m = 0.33 | m = 0.25 | m = 0.2 |
|---|---|---|---|---|
| 90 mm | s_o 270 mm / track 405 mm | 360 / 480 mm | 450 / 563 mm | 540 / 648 mm |
| 105 mm | 315 / 473 mm | 420 / 560 mm | 525 / 656 mm | 630 / 756 mm |
| 135 mm | 405 / 608 mm | 540 / 720 mm | 675 / 844 mm | 810 / 972 mm |
| 150 mm | 450 / 675 mm | 600 / 800 mm | 750 / 938 mm | 900 / 1080 mm |

Guidelines:

- **90–150 mm macro lenses** designed for 1:1 or 1:2 are a good starting point; at reduction ratios of 1:3 to 1:5 many of them still perform well, but corner performance must be tested.
- **Process and enlarger lenses** (e.g. 80–150 mm) are designed for flat originals and flat fields and are often excellent for this task. Enlarger lenses are usually mounted on a lens board and need a bellows or extension tube and a camera adapter.
- Longer focal lengths give longer working distances and a more convenient bench, at the cost of bench length.
- Avoid wide-angle or retrofocus lenses; their field curvature and distortion are unfavourable for flat-field copying.

## 3. Aperture: diffraction vs. aberrations

- **Wide open**, lenses usually show reduced corner sharpness, field curvature and aberrations.
- **Stopped down**, aberrations decrease but **diffraction** increases. The diameter of the Airy disk on the image side is approximately

```
d_Airy ≈ 2.44 · λ · N · (1 + m)
```

  where *N* is the f-number and *λ* the wavelength. Example: λ = 550 nm, N = 8, m = 0.25 → d ≈ 2.44 × 0.55 µm × 8 × 1.25 ≈ **13 µm**. At N = 16 it doubles to ≈ 27 µm. For the primary display (m ≈ 0.35): N = 5.6 → ≈ 10 µm, N = 8 → ≈ 14.5 µm, N = 11 → ≈ 20 µm. Compare with the imaged pixel size of ≈ 22 µm.

- A practical compromise for flat-field reproduction is usually **f/5.6 to f/8** (effective f-number is N·(1+m), but the difference is small at strong reduction). Determine the optimum empirically with the calibration chart: photograph it at each aperture and compare centre and corner resolution.

Note: if the lens is extended significantly beyond infinity focus, the effective f-number increases and exposure must be compensated (bellows factor (1 + m)²). At m = 0.25 this is only about +0.6 EV; at m ≈ 0.35 it is about +0.9 EV. It matters for exposure calibration.

## 4. Parallel plane alignment

The film plane and the OLED plane must be **parallel**. If the planes are tilted relative to each other by an angle θ, the object distance changes across the grid by approximately *W · tan θ* over a grid width *W*. The corresponding focus shift at the film is smaller by about *m²* (longitudinal magnification), but at high resolution even small tilts soften one side of the frame. In practice, judge parallelism by comparing corner focus.

Depth of focus on the image side is small at high resolution. As a rule of thumb, the tolerable focus error is on the order of the circle of confusion you can accept (a few micrometres to a few tens of micrometres on film).

Procedure (see also [../hardware/assembly_guide.md](../hardware/assembly_guide.md)):

1. Make the bench rail straight and square.
2. Mount the camera so the film plane is perpendicular to the rail axis.
3. Mount the display carrier on the printed **3-point kinematic tip/tilt stage** ([../hardware/cad/kinematic_tip_tilt_stage.scad](../hardware/cad/kinematic_tip_tilt_stage.scad): fixed base plus tilting plate on three M3 screws with compression springs, at least ±3°) so tip and tilt can be trimmed.
4. Use the **mirror trick**: place a flat front-surface mirror in the film plane (or against the film rails with the back open), illuminate from the display side, and check that the reflection of the display is symmetric; or use a laser pointer along the axis and compare reflections.
5. Photograph the calibration chart and compare the four corners and the centre. Adjust tip/tilt until all corners are equally sharp.

## 5. Exposure for self-emissive OLEDs

OLEDs emit their own light, so exposure depends on OLED luminance, magnification, aperture and film speed, not on ambient light.

- **Darken the room** and shroud the optical path so that ambient light and reflections do not reduce contrast.
- Many OLED modules use **PWM dimming**. If the exposure time is shorter than several PWM periods, frames may be unevenly exposed. Prefer exposure times of at least several tens of milliseconds, or longer, and test.
- Some OLED controllers refresh in a way that produces rolling bands in short exposures. Inspect test frames for banding.
- **Metering:** through-the-lens meters in vintage cameras may work if the OLED is bright enough, but readings on a mostly-black text image can be misleading. Prefer a fixed, calibrated exposure determined by test strips:
  1. Display the calibration chart at the intended brightness.
  2. Expose a series of frames at different shutter speeds (e.g. 1/15, 1/8, 1/4, 1/2, 1 s).
  3. Develop normally and choose the exposure that gives a dense background where the OLED was lit and clean, open strokes without halation or blooming.
- On the negative, white OLED pixels become **dense**, and the black background stays clear. Overexposure causes halation and thickened strokes that close counters in small characters (e, a, 8). Underexposure gives thin, broken strokes.
- Mind **reciprocity failure** for exposures longer than about 1 s (CMS 20 II datasheet: +1/2 stop at 1 s).
- Keep OLED brightness moderate: very high brightness increases blooming and shortens OLED life; very low brightness may increase PWM artefacts.

### Glossy cover glass and reflections

The Waveshare 16103 has a **glossy toughened-glass cover**. Glass reflects light coming from the lens/camera side and from the surroundings:

- Enclose the path between the display and the lens in a **matte-black shroud** so the glass only "sees" black surfaces. The printed shroud consists of the display-side collar (a tray around the panel, 0.5 mm clear of the glass, with a raised 114.0 × 78.9 mm retention lip), the 2-piece telescoping rectangular-to-round tube (about 300–345 mm adjustable span, 15–60 mm overlap) and one lens-side adapter: the 52 mm filter-ring adapter bonded to a donor metal ring, or the barrel-clamp adapter tightened on the lens front barrel with an M3 × 16 screw and nut. See the [light-shroud assembly drawing](../hardware/cad/drawings/light_shroud_assembly_drawing.png) and [../hardware/assembly_guide.md](../hardware/assembly_guide.md).
- Fit a **matte-black anti-reflection mask** around the lens barrel / front of the camera, so the lens and camera body are not reflected in the glass and imaged back onto the film.
- Eliminate **off-axis stray light**: darken the room, cover indicator LEDs, and avoid light entering the shroud from the sides.
- Keep the glass clean; fingerprints and dust scatter light and reduce contrast.
- Check reflections with a dark test frame: display an all-black image and expose; any density above film base indicates stray light or reflections.

### White vs. green rendering

White pixels on an RGB AMOLED are made of red, green and blue sub-pixels. A lens focuses different wavelengths at slightly different distances (**longitudinal chromatic aberration**) and at slightly different magnifications (**lateral chromatic aberration**), which can blur or fringe small characters on film.

- Render pure white `(255,255,255)` text on true black `(0,0,0)` as the baseline.
- Also test pure green `(0,255,0)` text on true black (`--color green` in the renderer and calibration chart). Using mainly the green channel narrows the spectrum and can reduce chromatic-aberration blur on panchromatic B&W film.
- Green may need a different exposure because film sensitivity and panel luminance differ by colour; bracket exposure separately.
- Compare white and green frames at the same density with a loupe or scanner, especially near the corners where lateral chromatic aberration is strongest.

## 6. Vibration and stray light

- The Canon New F-1 has **no mirror lock-up**. Use the dark-shroud exposure mode (`sequencer.py --mode dark-shroud`, default): the shutter opens in B (Bulb) while the AMOLED shows pure black, the system waits `--mirror-settle-ms` (default 750 ms) for mirror-slap vibration to decay, and only then is the frame displayed. The display returns to black before the shutter closes.
- On cameras with mirror lock-up, use it, and allow the mirror and shutter to settle before and after the exposure.
- Trigger electrically through the isolated release; do not touch the camera during exposure.
- Mount the bench on a heavy, damped base.
- Use the matte-black light shroud between lens and display, and keep lens surfaces clean.
- **Viewfinder eyepiece:** in dark-shroud Bulb mode the shutter stays open while the display is black, so the built-in **eyepiece shutter** of the Canon New F-1 Eye-Level Finder FN must be closed (or the eyepiece capped) during the exposure. Otherwise room light entering the eyepiece from outside the shroud can leak backward through the viewfinder onto the film.

## 7. Checklist before a test roll

- [ ] Imaged area aspect ratio matches 3:2 (Waveshare: centred 1620 × 1080 crop) or cropping is intentional.
- [ ] Display shows the 1920 × 1080 image 1:1 without scaling or rotation errors.
- [ ] Glossy glass reflections checked with an all-black test frame.
- [ ] Magnification set so the imaged area fills the frame with a small margin for fiducials.
- [ ] Focus checked at centre and all four corners.
- [ ] Aperture chosen from a bracketed test.
- [ ] Exposure chosen from a bracketed test at the intended OLED brightness.
- [ ] No PWM banding visible.
- [ ] Room darkened, shroud fitted.
- [ ] Eye-Level Finder FN eyepiece shutter closed (or eyepiece capped) for dark-shroud Bulb exposures.
