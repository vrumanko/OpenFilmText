# 35 mm film development and archival processing

How to develop, fix, wash, dry, inspect and store the 35 mm black-and-white films used by OpenFilmText, so that micro-text stays readable and the silver image lasts. This guide covers the three stocks in the [density testing](density_testing.md) film matrix: **Adox CMS 20 II** (primary high-density target), **Ilford Pan F Plus 50** and **Ilford Delta 100 Professional**.

> **Accuracy note.** Every concrete time, dilution, temperature and capacity below was taken from the manufacturer datasheet or the institutional source cited next to it (see [Sources](#sources)). Where no official figure exists for a combination, the text says so and calls the value a starting point that needs a clip or bracketing test. Nothing here has been validated on an OpenFilmText roll yet.

## Contents

1. [Why archival micro-text differs from pictorial photography](#1-why-archival-micro-text-differs-from-pictorial-photography)
2. [Darkroom equipment and chemicals](#2-darkroom-equipment-and-chemicals)
3. [Film-specific development recipes](#3-film-specific-development-recipes)
4. [Stop bath, fixing and archival washing](#4-stop-bath-fixing-and-archival-washing)
5. [Drying, cutting, inspection and archival storage](#5-drying-cutting-inspection-and-archival-storage)
6. [Safety and chemical disposal](#6-safety-and-chemical-disposal)
7. [Processing log template](#7-processing-log-template)
8. [Sources](#sources)

## 1. Why archival micro-text differs from pictorial photography

Pictorial development aims for a smooth range of grey tones that prints well. OpenFilmText records **binary, high-contrast text**: white `(255,255,255)` or green `(0,255,0)` glyphs on true black `#000000`. The processing goals are therefore different:

| Goal | Why it matters for micro-text |
|---|---|
| Crisp edge acutance | Glyph strokes are only a few tens of micrometres wide on film (see [density_testing.md](density_testing.md)); soft edges close the counters of `e`, `a`, `8`. |
| Minimal base + fog | The unexposed background (the black OLED area) should stay as clear as the film base, giving maximum contrast against the letters. |
| No halation or bloom | Light scattering around bright strokes thickens letters and fills counters. CMS 20 II has an anti-halation layer between emulsion and base for this reason (Adox CMS 20 II & Adotech IV datasheet). |
| Dense, stable silver image | The letters must stay opaque and chemically stable for long-term storage. |

**Negative polarity is an advantage.** On negative film the bright glyphs expose the emulsion and become dense silver, while the black background stays clear. The developed negative therefore shows **dark letters on a clear film base**, which is exactly what is easy to read on a light table with an 8×–10× loupe. (Adox notes that CMS 20 II has a completely clear base, which also allows reversal processing as a B&W slide film; OpenFilmText uses ordinary negative processing.)

**Contrast is a tool, not a defect.** A pictorial lab aims for "average contrast suitable for printing" (Ilford datasheets). For text, somewhat higher contrast can help separate strokes from background, but too much development also raises fog and thickens strokes. Treat contrast as a variable to bracket on the first test roll.

## 2. Darkroom equipment and chemicals

A full darkroom is not required. Loading the film onto the reel is the only step that needs total darkness, and a changing bag does that.

### Minimal home daylight-tank setup

| Item | Notes |
|---|---|
| Changing bag (or a completely dark room) | For opening the cassette and loading the reel. Practise with a scrap film first. |
| Daylight developing tank + 35 mm reel(s) (e.g. Paterson or Jobo) | Daylight tanks let you pour solutions in and out in room light after loading. |
| Thermometer, ideally readable to ±0.2 °C | Development times assume a known temperature. |
| Graduates / measuring cylinders | Separate ones for developer and fixer avoid contamination. |
| Storage bottles, full and tightly capped | Label each bottle with chemical, dilution and date. |
| Timer | Phone or darkroom timer. |
| Film clips, one weighted | For hanging the film vertically to dry. |
| Dust-free drying space | A closed shower cubicle or cabinet works well. |
| Distilled or demineralised water | Required for Adotech IV working solution (Adox); also recommended for the final rinse. |
| Wetting agent (e.g. Ilford ILFOTOL) | Final rinse; see [section 4](#final-rinse-and-wetting-agent). |
| Lint-free cotton or nitrile gloves | For handling dry negatives. |

Chemicals: developer (film-specific, see section 3), acid stop bath (e.g. Ilford ILFOSTOP), rapid fixer (e.g. Ilford Rapid Fixer or Hypam), wetting agent.

### Home processing vs a commercial lab

| Film | Commercial B&W lab? |
|---|---|
| Ilford Delta 100 Professional | Yes. Ilford states it "can be processed in all types of processing equipment" and is compatible with standard processes. Good choice for the first calibration rolls. |
| Ilford Pan F Plus 50 | Yes. Ilford states it "is compatible with all major processing systems". Ask the lab to use a standard developer and record which one. |
| **Adox CMS 20 II** | **Not in a standard pictorial process.** Adox describes CMS 20 II + Adotech IV as "a closed imaging system" and writes: "you should not develop CMS 20 in just any other developer. If you use a generic developer, the results will be high in contrast, unpredictable and poor." A lab is only suitable if it will develop CMS 20 II in **Adotech IV** exactly as specified, or run a documented process you have agreed and tested. Otherwise develop it yourself in a daylight tank. |

High contrast from a non-dedicated developer is not automatically useless for text, but because Adox calls such results unpredictable, any such process must be established with a clip test or a bracketing roll, and it is not an official Adox recommendation.

## 3. Film-specific development recipes

### 3.1 Adox CMS 20 II with Adotech IV (primary target)

Source: Adox *CMS 20 II & Adotech IV* datasheet and the Adox *Data Sheet for ADOX Adotech IV*.

Key film data from the datasheet:

- Spectral sensitivity: **orthopanchromatic**; the sensitivity spectrum "ranges from 400 nm to just below 650 nm". Both white and green OLED text fall inside this range, so green text is recorded; compare white and green on the bracketing roll rather than assuming one is better.
- Resolution: **800 lp/mm** at a contrast ratio of 1000:1.
- Base (35 mm/120): **clear PET, 100 micron** (polyester).
- Reciprocity failure: 1 s → +1/2 stop; 10 s → +1 stop; 1/1000 s → +1/2 stop. Relevant if dark-shroud exposures become long.
- Film speed: ISO 12/12° at normal to high image contrast; ISO 20/14° at reduced to normal image contrast. The exposure must be consistent throughout the film because it requires matched processing.
- The emulsion layer is thinner than normal B&W films, so Adox recommends stopping down at least one or two apertures to keep depth of field for any focus-plane shift. (For OpenFilmText this interacts with diffraction; test aperture as in [optical_setup.md](optical_setup.md).)
- Because of the clear base, light can travel along the perforations into the 35 mm cartridge and affect the first frames. Store the film in a black film container before and after exposure and load in subdued light.

Official Adotech IV developing data (applies equally to 35 mm and 120 film):

| Film speed ISO | Dilution | Filling temperature | Time (min) | Agitation after first 30 s continuous | Contrast |
|---|---|---|---|---|---|
| 3/6° | 1+14 | 20 °C | 7.5 | 1× every minute | Normal (N) |
| 6/9° | 1+14 | 20 °C | 10.5–11 | 1× every minute | Normal (N) |
| 10/11° | 1+14 | 22 °C | 10.5 | 1× every minute | Normal (N) |
| 12/12° | 1+14 | 23 °C | 10 | 1× every minute | Normal (N) |
| 20/14° | 1+14 | 24 °C | 11 | 1× every 2 minutes | Normal (N) |
| 25/15° | 1+14 | 26 °C | 11 | 1× every 2 minutes | Slightly higher (N+0.5) |

Adox process notes that matter in practice:

- **The dilution is always 1+14.** Different film speeds are obtained by changing filling temperature, agitation rhythm and time.
- **Temperatures are filling temperatures** of the working solution. Do **not** keep the tank in a water bath to hold the temperature; Adox says this would falsify or damage the results. The room should be at normal room temperature, about 20–21 °C. At higher room temperatures the development time must be reduced.
- **Mix the working solution with distilled water.** Adox warns that even slightly harder water can affect quality, sensitivity and contrast.
- **No pre-wash.** Pre-washing is not needed and increases contrast.
- **Agitation:** continuous for the first half minute, then one gentle tilt per the table. Tilt gently, imitating a sideways rotation. If unevenness appears around the perforations, agitate more slowly and steadily. If contrast is too high, decrease the time slightly; if too low, increase it slightly.
- **Capacity:** 250 ml or 300 ml working solution develops one 35 mm film; do not reuse it. With 500–600 ml, two 35 mm films can be developed; if processed one after the other, the second should be developed within the next two hours (CMS 20 II datasheet).
- **Shelf life:** diluted Adotech IV lasts up to 14 days in fully filled bottles (longer in the fridge). Do **not** store the concentrate in the refrigerator (risk of precipitation); keep it above about 11–13 °C.
- **Quality vs speed:** at low speed the grain is slightly finer and resolution and dynamic range slightly higher; sharpness and detail contrast are slightly better at higher speeds.

**Continuous-tone vs text/document development.** All times in the table are Adox's pictorial (continuous-tone) recommendations. Adox's product page states that when CMS 20 II is used "for high contrast purposes the usable speed increases to 80 ASA", and that in non-dedicated low-contrast developers (e.g. HC-110, cafenol) it can be exposed at 3–6 ASA, while adding that Adox does not recommend a different developer and cannot guarantee the results. **No official Adox development time or dilution for a high-contrast document process was found in the datasheets consulted.** Treat any high-contrast CMS 20 II process as a starting point that must be established with a clip test or bracketing roll, not as an official figure.

**Suggested OpenFilmText starting point (not a measured result):** begin with the official pictorial data for the speed you exposed at (for example ISO 12/12°: 1+14, 23 °C filling temperature, 10 min), inspect the bracketing roll, and only then vary time or speed. Record every parameter.

### 3.2 Ilford Pan F Plus 50 (accessible fine-grain film)

Source: Ilford *PAN F PLUS Technical Information* (B26, May 2026).

- ISO 50/18°, measured by Ilford using ID-11 at 20 °C with intermittent agitation in a spiral tank. Good image quality is also obtained at EI 25/15°.
- **35 mm base: 0.125 mm / 5-mil acetate.**
- Reciprocity: no adjustment between 1/2 and 1/10 000 s; for exposures longer than 1/2 s, Ilford gives the formula Ta = Tm^1.33.
- **Latent-image keeping:** "Once exposed, process PAN F Plus as soon as practical – we recommend within 3 months." For OpenFilmText, develop test and archive rolls promptly and log exposure and development dates.

Development times, 35 mm and roll film, spiral tank, **minutes at 20 °C / 68 °F**, intermittent agitation:

| Developer | Dilution | EI 25/15 | EI 50/18 | EI 64/19 |
|---|---|---|---|---|
| ILFOTEC DD-X | 1+4 | 7 | 8 | – |
| ILFOSOL 3 | 1+14 | – | 4½ | – |
| ILFOTEC HC | 1+31 | – | 4 | – |
| ILFOTEC LC29 | 1+19 | – | 4 | – |
| ILFOTEC LC29 | 1+29 | – | 5½ | – |
| ID-11 | stock | 4½ | 6½ | – |
| ID-11 | 1+1 | 6 | 8½ | – |
| ID-11 | 1+3 | 12½ | 15 | – |
| MICROPHEN | stock | – | 4½ | 6 |
| MICROPHEN | 1+1 | – | 6 | 9 |
| MICROPHEN | 1+3 | – | 11 | 14½ |
| PERCEPTOL | stock | 9 | 14 | – |
| Kodak D-76 | stock | 4½ | 6½ | – |
| Kodak D-76 | 1+1 | 6 | 8½ | – |
| Kodak D-76 | 1+3 | 12½ | 15 | – |
| Rodinal | 1+25 | – | 6 | – |
| Rodinal | 1+50 | – | 11 | – |

Ilford notes: times are a guide and produce negatives of average contrast suitable for printing; times for other manufacturers' developers are only a general guide. With continuous agitation, reduce spiral-tank times by up to 15 %. A pre-rinse is not recommended because it can lead to uneven processing. Ilford lists ILFOTEC DD-X and ID-11 (1+3) under "maximum sharpness" for manual processing.

### 3.3 Ilford Delta 100 Professional (robust baseline test film)

Source: Ilford *DELTA 100 PROFESSIONAL Technical Information* (April 2023).

- ISO 100/21°; EI 50/18 to EI 200/24 usable.
- **35 mm base: 0.125 mm / 5-mil acetate.**
- Reciprocity: no adjustment between 1/10 000 s and 1 s; longer than 1 s, Ta = Tm^1.26.
- Exposed film: "Once exposed, process Delta 100 Professional as soon as practical."
- When fixing, Ilford recommends "slightly longer times than used with conventional film" for best results.

Development times, 35 mm and roll film, spiral tank, **minutes at 20 °C / 68 °F**, intermittent agitation:

| Developer | Dilution | EI 50/18 | EI 100/21 | EI 200/24 |
|---|---|---|---|---|
| ILFOTEC DD-X | 1+4 | 8 | 10½ | 12½ |
| ILFOSOL 3 | 1+9 | – | 5 | – |
| ILFOSOL 3 | 1+14 | – | 7½ | – |
| ILFOTEC HC | 1+31 | 5 | 6 | 8 |
| ILFOTEC LC29 | 1+19 | 5 | 6 | 8 |
| ILFOTEC LC29 | 1+29 | 5½ | 7½ | 10 |
| ID-11 | stock | 7 | 8½ | 10½ |
| ID-11 | 1+1 | 10 | 11 | 13 |
| ID-11 | 1+3 | 15 | 20 | – |
| MICROPHEN | stock | – | 6½ | 8 |
| MICROPHEN | 1+1 | – | 10 | 14 |
| MICROPHEN | 1+3 | – | 14 | 20 |
| PERCEPTOL | stock | 12 | 15 | – |
| Kodak D-76 | stock | 7 | 9 | 11 |
| Kodak D-76 | 1+1 | 9½ | 12 | 14 |
| Kodak D-76 | 1+3 | 14 | 22 | – |
| Rodinal | 1+25 | 7 | 9 | – |
| Rodinal | 1+50 | 10 | 14 | – |

Same Ilford notes on guide times, continuous agitation (reduce by up to 15 %) and no pre-rinse apply.

### 3.4 Agitation for Ilford films

Ilford intermittent agitation for spiral tanks: invert the tank four times during the first 10 seconds, then invert four times during the first 10 seconds of each further minute. Handle both Ilford films in total darkness.

## 4. Stop bath, fixing and archival washing

Keep all solutions at the same temperature, or at least within 5 °C (9 °F) of the developer temperature (Ilford).

### Stop bath or water rinse

- **Ilford Pan F Plus and Delta 100:** Ilford says the film can be rinsed in water after development, but recommends an acid stop bath such as **ILFOSTOP**. ILFOSTOP: dilution **1+19**, 18–24 °C, **10 s at 20 °C** (minimum time), capacity 15 × 135-36 films per litre unreplenished. The indicator dye in ILFOSTOP turns from yellow to purple when exhausted (Ilford Rapid Fixer datasheet).
- **Adox CMS 20 II:** Adox says explicitly: "After the development, do not stop by using water." Use either an **acidic stop bath** or fix directly with an **acidic fixer** straight after development.

### Fixing

Ilford Rapid Fixer (ammonium thiosulphate, non-hardening; must not be used with fix hardeners), from the Ilford *Rapid Fixer* technical information (July 2010):

| Parameter | Official value |
|---|---|
| Dilution for all film fixing | 1+4 |
| Fixing time, general purpose film, fresh fixer, 20 °C | 2–5 minutes (range covers different film types) |
| Agitation | 4 inversions during the first 10 seconds, repeated during the first 10 seconds of each subsequent minute |
| Capacity, unreplenished, 1+4 | 24 × 135-36 films per litre of working strength fixer |
| Temperature range | 18–40 °C |
| Working solution life, unreplenished | up to 6 months in full tightly capped bottles; 2 months in a tank with floating lid; 1 month in a half-full tightly capped bottle |

The Pan F Plus and Delta 100 datasheets give the same fixer data for ILFORD RAPID FIXER or HYPAM: 1+4, 18–24 °C, 2–5 min at 20 °C, 24 × 135-36 per litre. For Delta 100, remember Ilford's note to fix slightly longer than conventional film.

**Adox CMS 20 II:** "The fixing time is only 30 to 60 seconds in any rapid fixer due to the small silver grains."

**Clearing-time check (Ilford):** film should remain in the fixer for **twice the time it takes the emulsion to clear**. To measure: put a drop of working-strength fixer on the emulsion side of a scrap of unprocessed film until a clear spot forms, immerse the scrap in the fixer and time how long the rest takes to clear; the required fixing time is double that. Discard the fixer when the clearing time in used fixer exceeds twice the clearing time in fresh fixer. Ilford adds that silver in a film fixing bath can rise to 8–10 g/l without serious effect.

**Two-bath fixing (Ilford), recommended for archival rolls:** make up two separate fixing baths of the same volume. Fix in the first bath for half the recommended fixing time, then transfer to the second bath for the remainder. When the first bath reaches its capacity, discard it, move the second bath into its place and prepare a completely fresh second bath. The film is then always finished in relatively fresh fixer.

### Washing

- Running-water wash (Ilford): 5–10 minutes at a temperature within 5 °C (9 °F) of the process temperature.
- **Ilford spiral-tank wash sequence** (faster, uses less water, "still gives negatives suitable for long term storage"):
  1. After fixing, fill the spiral tank with water at the same temperature ±5 °C as the processing solutions and **invert it five times**. Drain and refill.
  2. **Invert the tank ten times.** Drain and refill.
  3. **Invert the tank twenty times** and drain.
- **Adox CMS 20 II:** Adox says the final rinse "should be shortened to 5 minutes for complete archival stability" (the Adotech IV data sheet says washing "can be shortened to 5 minutes for complete archive security").

**Hypo clearing agent:** Ilford WASHAID is documented by Ilford for washing **fibre-base paper**. The film datasheets consulted here do not give a WASHAID step for film, so it is treated as optional for film and not assigned a time.

### Final rinse and wetting agent

- Ilford: add ILFOTOL wetting agent to water, starting with **5 ml per litre (1+200)**; adjust for local water quality and drying method, because too little or too much can cause uneven drying.
- Use distilled or demineralised water for the final rinse so dissolved minerals do not dry as spots on micro-text.
- **Adox CMS 20 II:** the wetting-agent bath "should not be as concentrated as for conventional films" and should be done outside the developing tank, preferably in a clean tray. Rinse reels well afterwards and clean tanks thoroughly of fixer traces; Adox suggests ideally a separate tank just for Adotech IV, because dried wetting-agent residues can foam and cause air bubbles and development errors next time.

## 5. Drying, cutting, inspection and archival storage

### Drying

- Ilford: dry at 30–40 °C in a drying cabinet or at room temperature in a clean, dust-free area.
- Hang the film vertically with a clip at the top and a weighted clip at the bottom, in a dust-free place, and leave it until fully dry.
- **Do not squeegee OpenFilmText negatives.** Ilford's datasheets suggest a clean squeegee or chamois cloth to avoid drying marks, and Adox recommends gently wiping CMS 20 II with the soft side of plain white kitchen paper after the wetting-agent bath. Both are written for pictorial film. For micro-text, a single scratch across a stroke a few tens of micrometres wide can destroy characters, so OpenFilmText recommends drip-drying after a correctly diluted wetting-agent rinse instead. This is a project recommendation, not a manufacturer instruction.

### Cutting and handling

- Cut dry film into strips of **6 frames** (a 36-exposure roll gives six strips).
- Handle negatives only by the sprocket edges, wearing lint-free cotton or nitrile gloves. The NPS *Conserve O Gram 14/2* advises avoiding bare-hand handling because oils and perspiration can damage emulsions.

### Inspection

Inspect on a daylight-balanced light pad with an 8×–10× achromatic loupe, using the frame labels and record sheet produced by [`software/calibration/exposure_bracket.py`](../software/calibration/exposure_bracket.py). Grade legibility as in [density_testing.md](density_testing.md).

| Symptom on the negative | Likely cause | What to change |
|---|---|---|
| Letters thin or broken, letter density weak, background clear | Underexposure | Increase exposure time or display brightness; check the longer-exposure frames of the bracket. |
| Counters of `e`, `a`, `8` closed; strokes thickened; glow around strokes | Overexposure, bloom or halation | Reduce exposure; check shroud and reflections; compare with shorter-exposure frames. |
| Overall low density, weak letter density, low contrast, clear background | Underdevelopment (time, temperature or exhausted developer) | Check time, filling temperature and developer age; repeat with fresh developer. |
| Background (unexposed areas) grey instead of clear; fogged edges or leader | Overdevelopment, light leak or old film | Shorten development; check cassette light leaks (CMS 20 II leader warning); check film expiry. |
| Corners soft, centre sharp | Field curvature or tilted planes | See alignment in [optical_setup.md](optical_setup.md). |
| One side or one corner soft | Film plane and display plane not parallel | Adjust tip/tilt alignment. |
| Sharpness varies along the strip | Film flatness (CMS 20 II has a thin emulsion) | Check film tension/pressure plate; consider a smaller aperture and retest. |
| Spots, streaks or drying marks on text | Water spots, dust, bubbles or contamination | Distilled final rinse, clean tank and reel, dust-free drying. |

Remember that on the negative the letters are dark and the background is clear, so "background grey" means unwanted density in the unexposed areas.

### Archival storage

Relevant standards (titles and scope verified on iso.org):

- **ISO 18901:2010**, *Imaging materials — Processed silver-gelatin-type black-and-white films — Specifications for stability*. Applies to silver-gelatin B&W films on safety cellulose ester or polyester base, processed to a B&W silver image. Confirmed in 2025.
- **ISO 18911:2010**, *Imaging materials — Processed safety photographic films — Storage practices*. Recommendations for storage conditions, facilities, handling and inspection of processed safety photographic films, including extended-term storage.
- **ISO 18916**, *Photographic activity test (PAT) for enclosure materials*. The current edition is **ISO 18916:2025**. ISO notes that passing the PAT alone does not indicate that a material is archival; quality requirements for photo-safe enclosures are covered in **ISO 18902**, which includes passing the PAT.

**Base material matters:**

| Film (35 mm) | Base | Source |
|---|---|---|
| Adox CMS 20 II | Clear PET (polyester), 100 micron | Adox CMS 20 II & Adotech IV datasheet |
| Ilford Pan F Plus | 0.125 mm / 5-mil acetate | Ilford Pan F Plus datasheet |
| Ilford Delta 100 Professional | 0.125 mm / 5-mil acetate | Ilford Delta 100 datasheet |

Storage conditions:

- **Manufacturer (Ilford, Pan F Plus and Delta 100 processed negatives):** store in a cool (**10–20 °C / 50–68 °F**), dry place, in the dark. Suitable sleeves: cellulose triacetate, Mylar, paper (pH 6.5–7.5) or inert polyester.
- **ISO recommendations as summarised by the Image Permanence Institute (IPI Media Storage Quick Reference, citing ISO 18911):**
  - B&W silver-gelatin on **polyester** base: maximum temperature **21 °C (70 °F)**, maximum RH **50 %**.
  - B&W on **acetate** base: maximum temperature depends on maximum RH: **2 °C (36 °F) at 50 % RH**, **5 °C (41 °F) at 40 % RH**, **7 °C (45 °F) at 30 % RH**. Acetate is prone to vinegar syndrome.
  - IPI also lists harmful enclosures and poor air quality as concerns, and advises that sustained RH above about 70 % for more than a few days should be avoided (mould risk).
- **Practical consequence:** for the longest life, the polyester-base CMS 20 II is the more tolerant archive stock; acetate-base Pan F Plus and Delta 100 benefit from colder storage. If cold storage is used, let the enclosure warm to room temperature before opening, to avoid condensation. The full numeric tables of ISO 18911:2010 were not consulted directly (the standard is paywalled); the values above are IPI's summary of the ISO recommendations.

Enclosures:

- Use **polyester, polypropylene or polyethylene** sleeves or pages from a photographic archival supplier, ideally stated to meet ISO 18902 / pass the PAT (ISO 18916). The IPI quick reference says for plastics: "Do not use PVC or acetate; do use polyester, polypropylene, or polyethylene." NPS *Conserve O Gram 14/2* likewise calls PVC (vinyl) enclosures unacceptable for archival photographic storage.
- **Glassine / pergamyn:** NPS *Conserve O Gram 14/2* states "Glassine enclosures are not recommended." Avoid glassine for archive strips.
- Paper sleeves: Ilford accepts paper of pH 6.5–7.5; NPS notes that "acid-free" alone does not guarantee photographic inertness and that the PAT is the way to be certain.
- Store sleeved strips in boxes made for photographic storage, in the dark, away from heat sources, damp basements and attics.

## 6. Safety and chemical disposal

- Wear gloves, eye protection and an apron or overall when handling and mixing chemicals, and follow the health and safety information on each product and its safety data sheet (Ilford Rapid Fixer technical information).
- Work in a ventilated area. Keep chemicals labelled and away from food, children and pets.
- Never mix chemicals or pour one concentrate into another unless the instructions say so.
- **Spent fixer contains dissolved silver.** Collect used fixer (and developer) in labelled containers and dispose of it through your local household hazardous-waste collection or a photo lab that accepts it. Do not pour silver-laden fixer down domestic drains where local regulations forbid it. Ilford notes that silver recovery systems can reduce silver in processor effluent to very low levels.
- Follow your local regulations; rules differ by country and municipality.

## 7. Processing log template

| Field | Value |
|---|---|
| Roll ID / archive ID | |
| Film stock, batch, expiry | |
| Exposure date | |
| Development date | |
| Developer, dilution, water (distilled?) | |
| Temperature (filling temperature for Adotech IV) / room temperature | |
| Development time, agitation | |
| Stop bath, dilution, time | |
| Fixer, dilution, time, bath age / films fixed | |
| Clearing time measured | |
| Wash method (running water / 5-10-20 inversions) | |
| Final rinse, wetting agent dilution | |
| Drying method | |
| Inspection notes (loupe, grades) | |
| Storage location and conditions | |

## Sources

- Adox Fotowerke, *CMS 20 II & Adotech IV* datasheet (© 2019): <https://cdn.shopify.com/s/files/1/0339/5113/files/ADOX_CMS_20_II_Datasheet.pdf>
- Adox, *Data Sheet for ADOX Adotech IV*: <https://fotoimpex.com/shop/images/products/media/33535_4_MSDS_EN.pdf>
- Adox, CMS 20 II product page (high-contrast speed note): <https://www.adox.de/films/cms20ii-en/>
- Ilford Photo / Harman Technology, *PAN F PLUS Technical Information* (B26): <https://www.ilfordphoto.com/amfile/file/download/file/1905/product/699/>
- Ilford Photo / Harman Technology, *DELTA 100 PROFESSIONAL Technical Information* (April 2023): <https://www.ilfordphoto.com/amfile/file/download/file/3/product/423/>
- Ilford Photo / Harman Technology, *RAPID FIXER Technical Information* (July 2010): <https://cdn.shopify.com/s/files/1/0019/1053/8295/files/Rapid_Fixer_technical_data_sheet.pdf>
- ISO 18901:2010: <https://www.iso.org/standard/51029.html>
- ISO 18911:2010: <https://committee.iso.org/standard/46602.html>
- ISO 18916:2025: <https://www.iso.org/standard/84731.html>
- Image Permanence Institute, *Media Storage Quick Reference* (Peter Z. Adelstein): <https://www.rit.edu/ipi/sites/rit.edu.ipi/files/documents/msqr.pdf>
- National Park Service, *Conserve O Gram 14/2, Storage Enclosures for Photographic Prints and Negatives*: <https://www.nps.gov/subjects/museums/upload/14-02_508.pdf>
