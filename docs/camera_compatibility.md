# Camera compatibility

Selection notes for motorized 35 mm cameras suitable for OpenFilmText. Specifications of vintage equipment vary by production run and condition; **verify every function and electrical interface on the actual unit** before building an interface.

## Selection criteria

- **Electronic release:** the shutter can be released by an electrical contact closure (on the body or through a motor drive / winder), so the controller can trigger it through an optocoupler.
- **Motorized advance:** a motor drive or winder advances the film automatically after each exposure.
- **Manual or bulb exposure control:** exposure must be repeatable and independent of scene metering; manual shutter speeds or bulb mode are preferred.
- **Mirror lock-up:** reduces vibration from mirror slap during long or critical exposures.
- **Flat pressure plate and stable film plane:** film flatness directly affects corner sharpness.
- **Bulb / long exposures:** useful for dim OLEDs or to avoid PWM banding.
- **Availability of remote connector and documentation.**

## Comparison

| Camera + drive | Motorized advance | Electronic release | Mirror lock-up | Exposure control | Notes |
|---|---|---|---|---|---|
| **Canon New F-1 + Motor Drive FN** | Yes, Motor Drive FN (up to ~4.5 fps in high mode; single mode available) | Yes, remote terminal on the Motor Drive FN (Canon T3-type 3-pin remote switch) | Yes (mirror lock lever on body) | Mechanical/electronic shutter; manual speeds; bulb | Primary recommendation. Very robust professional body. Check whether the drive's remote terminal requires the drive to be powered. |
| **Nikon F3 + MD-4** | Yes, MD-4 (up to ~6 fps; single frame) | Yes, remote terminal on MD-4 | Yes | Electronic shutter, manual speeds, T/B | Excellent professional body. The MD-4 remote terminal is a multi-pin socket; confirm pinout from the MD-4 manual. |
| **Nikon FM2 / FE2 + MD-12** | Yes, MD-12 (up to ~3.2 fps) | MD-12 has a remote socket | Neither FM2 nor FE2 has mirror lock-up | FM2: mechanical shutter; FE2: electronic | Compact and reliable, but without mirror lock-up, so rely on settle time and damping. |
| **Olympus OM-2 / OM-4 + Motor Drive 2** | Yes, Motor Drive 2 / Winder 2 | Motor Drive 2 has a remote socket | No mirror lock-up on OM-2/OM-4 (verify) | OM-2: electronic, manual mode; OM-4: electronic | Compact bodies; vibration control relies on settling time. |
| **Canon EOS film bodies** (e.g. EOS 1N, EOS 3, EOS 5) | Built-in motor drive | Yes, remote socket (N3 on pro bodies, E3/2.5 mm on others) | Yes on many models (custom function) | Electronic, manual mode, bulb | Easier electronic integration and autofocus-era electronics; less "mechanical" longevity, depends on batteries and electronics. |

The table summarises commonly documented features; entries marked "verify" are uncertain and must be checked against the manual of the specific camera.

## Notes on specific combinations

### Canon New F-1 + Motor Drive FN

- The Motor Drive FN attaches to the bottom of the New F-1 and couples to the body.
- A remote switch can be connected to the drive's remote control terminal.
- Use single-frame mode so each trigger advances exactly one frame.
- Mirror lock-up is operated on the body; for automation, consider locking the mirror up for the whole roll if the design allows, or accept a settle delay after release.

### Nikon F3 + MD-4

- The MD-4 provides motorized advance and a remote terminal.
- The F3 has mirror lock-up.
- Confirm the MD-4 remote terminal pinout and voltage before wiring.

### Canon EOS film bodies

- Electronic bodies offer convenient remote sockets and often mirror lock-up via custom functions.
- They depend on electronic shutters; long-term repairability differs from mechanical bodies.

## Electrical interface

Regardless of camera, use a **galvanically isolated** trigger (optocoupler or reed relay). See [../electronics/shutter_trigger.md](../electronics/shutter_trigger.md) and [../electronics/camera_pinouts.md](../electronics/camera_pinouts.md).

## Recommendation

Start with a body that offers **manual exposure, electronic remote release and motorized single-frame advance**. Mirror lock-up is strongly preferred. The Canon New F-1 + Motor Drive FN meets these criteria and is the reference platform for the first prototype.
