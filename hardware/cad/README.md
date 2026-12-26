# CAD files

This directory will hold the mechanical design sources for the OpenFilmText optical bench. No CAD models have been published yet; this page defines the planned assemblies and the conventions for contributions.

## Planned assemblies

| Assembly | Planned files | Description |
|---|---|---|
| **Camera sled** | `camera_sled.FCStd`, `camera_sled.step` | Sliding carriage on the 2020 rails holding the camera body (via 1/4"-20 tripod screw) and optionally the lens on a macro focusing rail. Includes locking clamps and fine-position scale reference. |
| **3-point kinematic OLED carrier plate** | `oled_carrier.FCStd`, `oled_carrier.step` | Flat plate holding the Waveshare 5.5" HDMI AMOLED (M2.5 mounting holes; screws must not exceed M2.5 × 4 mm) or, for the fallback, the 2×2 or 2×3 OLED modules, supported on three adjustment screws (e.g. M3 or M4 fine thread) with springs, allowing tip/tilt and small rotation adjustment so the grid plane can be made parallel to the film plane. |
| **Light baffle / shroud** | `light_shroud.FCStd`, `light_shroud.step` | Matte-black enclosure or bellows between the OLED grid and the lens (and lens to camera) to block ambient light and internal reflections. |
| **2020 extrusion rail mounts** | `rail_mounts.FCStd`, `rail_mounts.step` | Feet, cross-member brackets, end stops and mounting plates for two parallel 2020 rails, including vibration-damping feet. |
| **Controller and electronics bracket** | `electronics_bracket.FCStd`, `electronics_bracket.step` | Mount for Raspberry Pi / ESP32, optocoupler board and cable strain relief, placed so cables do not transmit vibration to the bench. |

## File formats

- **Source:** FreeCAD (`.FCStd`), preferably FreeCAD 1.0 or later. Note the version used in the commit message or file README.
- **Exchange:** STEP AP214 or AP242 (`.step`) exported from the source, for users of other CAD tools.
- **Optional:** STL or 3MF for printed parts, clearly marked with print orientation and material (e.g. PETG, matte black).
- Do not commit FreeCAD backup files (`.FCStd1`, `.FCBak`); they are ignored by `.gitignore`.

## Contribution conventions

1. **Units:** millimetres and degrees.
2. **Parametric design:** use a spreadsheet or named constraints for key dimensions (rail spacing, grid size, lens flange distance) so variants (2×2 vs 2×3 grid, different cameras) can be derived.
3. **Coordinate system:** rail axis = X (optical axis), horizontal across the bench = Y, vertical = Z. Origin at the film plane centre unless noted.
4. **Naming:** `<assembly>_<part>_v<major>.<minor>.FCStd`, lower case, underscores.
5. **Drawings:** include a dimensioned PDF or SVG drawing for parts that must be machined or drilled.
6. **Hardware callouts:** list screws, T-nuts and inserts in [../BOM.csv](../BOM.csv).
7. **Licence:** CAD files are hardware design sources licensed under CERN-OHL-S-2.0 (see [../../LICENSE-HARDWARE](../../LICENSE-HARDWARE)). Keep the copyright and licence notice with the files.
8. **Verification:** state whether a part has been printed/machined and tested, or is a design proposal.
