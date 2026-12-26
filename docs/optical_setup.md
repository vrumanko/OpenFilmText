# Optical setup

This document describes how to choose and set up the optics that image the OLED text grid onto a 24 × 36 mm film frame. Values are design estimates unless stated otherwise; verify them on the bench.

## 1. Geometry and reproduction ratio

The 35 mm full frame is **24 × 36 mm**. The OLED grid is the *object*; the film is the *image*. Because the grid is larger than the frame, the system works in **reduction**.

Define the magnification (reproduction ratio) as

```
m = image size / object size = 36 mm / W_grid        (long side)
                              = 24 mm / H_grid        (short side)
```

where *W_grid* and *H_grid* are the active (lit) dimensions of the OLED grid. The grid aspect ratio should match 3:2, otherwise the frame is not filled or the grid is cropped.

| Grid active width W | Magnification m | Reduction | Comment |
|---|---|---|---|
| 72 mm | 0.50 | 1:2 | Short bench, larger characters on OLED needed |
| 108 mm | 0.33 | 1:3 | Moderate |
| 144 mm | 0.25 | 1:4 | Typical target for a 2×3 grid of small modules |
| 180 mm | 0.20 | 1:5 | Longer bench; lens must cover the field well |

The physical gaps (bezels) between OLED modules are imaged as dark bands. Either keep them narrow relative to character size, or lay out text per tile so that no character crosses a gap (the renderer does the latter by default).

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

Approximate lens-to-OLED distance *s_o* and total track:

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

  where *N* is the f-number and *λ* the wavelength. Example: λ = 550 nm, N = 8, m = 0.25 → d ≈ 2.44 × 0.55 µm × 8 × 1.25 ≈ **13 µm**. At N = 16 it doubles to ≈ 27 µm.

- A practical compromise for flat-field reproduction is usually **f/5.6 to f/8** (effective f-number is N·(1+m), but the difference is small at strong reduction). Determine the optimum empirically with the calibration chart: photograph it at each aperture and compare centre and corner resolution.

Note: if the lens is extended significantly beyond infinity focus, the effective f-number increases and exposure must be compensated (bellows factor (1 + m)²). At m = 0.25 this is only about +0.6 EV, but it matters for exposure calibration.

## 4. Parallel plane alignment

The film plane and the OLED plane must be **parallel**. If the planes are tilted relative to each other by an angle θ, the object distance changes across the grid by approximately *W · tan θ* over a grid width *W*. The corresponding focus shift at the film is smaller by about *m²* (longitudinal magnification), but at high resolution even small tilts soften one side of the frame. In practice, judge parallelism by comparing corner focus.

Depth of focus on the image side is small at high resolution. As a rule of thumb, the tolerable focus error is on the order of the circle of confusion you can accept (a few micrometres to a few tens of micrometres on film).

Procedure (see also [../hardware/assembly_guide.md](../hardware/assembly_guide.md)):

1. Make the bench rail straight and square.
2. Mount the camera so the film plane is perpendicular to the rail axis.
3. Mount the OLED carrier on a **3-point kinematic adjustment** (three fine screws) so tip and tilt can be trimmed.
4. Use the **mirror trick**: place a flat front-surface mirror in the film plane (or against the film rails with the back open), illuminate from the OLED side, and check that the reflection of the grid is symmetric; or use a laser pointer along the axis and compare reflections.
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

## 6. Vibration and stray light

- Use mirror lock-up where available, and allow the mirror and shutter to settle before and after the exposure.
- Trigger electrically through the isolated release; do not touch the camera during exposure.
- Mount the bench on a heavy, damped base.
- Use a matte black light baffle/shroud between lens and OLED grid, and keep lens surfaces clean.

## 7. Checklist before a test roll

- [ ] Grid aspect ratio matches 3:2 or cropping is intentional.
- [ ] Magnification set so the grid fills the frame with a small margin for fiducials.
- [ ] Focus checked at centre and all four corners.
- [ ] Aperture chosen from a bracketed test.
- [ ] Exposure chosen from a bracketed test at the intended OLED brightness.
- [ ] No PWM banding visible.
- [ ] Room darkened, shroud fitted.
