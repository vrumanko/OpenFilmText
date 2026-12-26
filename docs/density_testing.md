# Density testing

How to measure how many **loupe-readable characters** fit on one 24 × 36 mm frame, and how to compare films, optics and settings. No density result has been measured for this project yet; the numbers below are targets and calculations.

## 1. Targets

| Level | Characters per frame | Purpose |
|---|---|---|
| Baseline | ~2,000 | Prove the optical path, alignment and exposure |
| Intermediate | ~5,000 | Validate tiled OLED grid and focus uniformity |
| Target | >10,000 | Demonstrate archival density with loupe legibility |

## 2. Resolution math

Frame area: 24 × 36 mm = **864 mm²**.

Area per character cell:

```
A_cell = 864 mm² / N_chars
```

For a monospace cell with height/width ratio *k* (including line spacing), cell width *w* = sqrt(A_cell / k) and cell height *h* = k · w.

| Characters/frame | Area per cell | Cell size (k ≈ 1.6) | Grid (cols × rows, 3:2 frame) |
|---|---|---|---|
| 2,000 | 0.432 mm² | ≈ 0.52 × 0.83 mm | ≈ 69 × 29 |
| 5,000 | 0.173 mm² | ≈ 0.33 × 0.53 mm | ≈ 110 × 46 |
| 10,000 | 0.086 mm² | ≈ 0.23 × 0.37 mm | ≈ 155 × 65 |
| 15,000 | 0.058 mm² | ≈ 0.19 × 0.30 mm | ≈ 190 × 79 |

These grids ignore margins, headers, footers and fiducials, which reduce capacity by a few percent.

**Required resolving power.** A legible character typically needs the strokes and gaps to be resolved; as a working rule, plan for about **5 line pairs across the character height** as a minimum and 7–10 for comfortable reading. For a 0.37 mm cell height:

```
5 lp / 0.37 mm ≈ 13.5 lp/mm
8 lp / 0.37 mm ≈ 22 lp/mm
```

This is far below the resolution of fine-grain films, so the limiting factors are expected to be the **lens, focus, alignment, vibration, exposure and OLED pixel structure**, not the film itself. Verify this assumption by testing.

**OLED pixel requirement.** Each character on the OLED needs enough pixels to form distinguishable glyphs, typically at least 5×7 pixels plus spacing (about 6×9 to 8×12 pixels per cell). For ~155 × 65 characters, the grid needs roughly 1,000–1,250 × 600–780 pixels in total. Choose OLED modules and grid size accordingly; low-resolution modules (e.g. 128×64) limit density regardless of optics.

**Loupe readability.** A 10× loupe makes a 0.37 mm character appear about 3.7 mm high, which is readable for most people. Record the loupe magnification used for every legibility judgement.

## 3. Film test matrix

| Film | Type | Notes |
|---|---|---|
| **Adox CMS 20 II** | Ultra-high-resolution document film, ISO 12–20 depending on contrast/processing | Datasheet: resolving power 800 lp/mm at 1000:1 contrast. Requires Adox Adotech developer for its characteristic results; very sensitive to exposure and processing. |
| **Ilford Pan F Plus 50** | Fine-grain ISO 50 pictorial film | Widely available, conventional processing, very fine grain. |
| **Ilford Delta 100** | ISO 100 tabular-grain film | Easy to obtain and process; good sharpness. |

For each film, record: batch, developer, dilution, temperature, time, agitation, and storage conditions.

Test variables:

| Variable | Values to test |
|---|---|
| Character density | 2,000 / 5,000 / 10,000 / 15,000 chars per frame |
| Aperture | f/4, f/5.6, f/8, f/11 |
| Exposure | 5-step bracket around the metered/estimated value |
| OLED brightness | low / medium / high |
| Magnification | at least two grid sizes if practical |

## 4. Test procedure

1. Generate the calibration chart:
   ```bash
   python3 software/calibration/generate_test_chart.py --output output/calibration_chart.png --width 512 --height 768
   ```
2. Render test pages with known text at each density. Use text with varied characters, including easily confused pairs (`0 O`, `1 l I`, `5 S`, `8 B`, `rn m`, `; :`).
   ```bash
   python3 software/renderer/render_frame.py sample.txt --output output/frames --font-size 10 --checksum
   ```
3. Align and focus the system (see [optical_setup.md](optical_setup.md)).
4. Expose the calibration chart and test pages across the matrix. Keep a written log mapping frame numbers to settings.
5. Develop the film consistently.
6. Evaluate each frame.

## 5. Evaluation

### Loupe legibility criteria

Use a loupe of known magnification (e.g. 8× or 10×) or a microscope. For each frame, read sample regions: four corners, centre, and edges.

| Grade | Criterion |
|---|---|
| A – Archive quality | ≥ 99.5 % of characters correctly identified in all regions, including corners |
| B – Readable | ≥ 98 % correct; occasional ambiguity in confused pairs |
| C – Marginal | 90–98 % correct, or corners noticeably worse than centre |
| F – Fail | < 90 % correct, or any region illegible |

A density level is considered **achieved** when at least three consecutive frames reach grade A or B with the same settings.

### Scanner evaluation (optional, objective)

- Scan negatives with a film scanner at known optical resolution (e.g. 4000 dpi ≈ 157 px/mm).
- Measure the modulation of line-pair groups on the calibration chart.
- Optionally run OCR on the scan and compute character error rate against the source text. OCR is only an aid; the archive must remain human-readable.

### Recording results

Use a table like:

| Frame | Film | Density | Lens | Aperture | Exposure | OLED brightness | Loupe | Grade | Notes |
|---|---|---|---|---|---|---|---|---|---|
| 01 | CMS 20 II | 2,000 | 100 mm macro | f/8 | 1/4 s | medium | 10× | – | – |

## 6. Common failure modes

- **Corners soft, centre sharp:** field curvature or tilted planes.
- **One side soft:** film plane and OLED plane not parallel.
- **Closed counters (e, a, 8):** overexposure, blooming or insufficient resolution.
- **Broken strokes:** underexposure or focus error.
- **Horizontal banding:** OLED PWM or refresh interacting with shutter speed.
- **Double edges / blur in one direction:** vibration or mirror slap.
- **Dark bands across text:** gaps between OLED modules crossing characters.
