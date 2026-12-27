# Camera compatibility

Selection notes for motorized 35 mm cameras suitable for OpenFilmText. Specifications of vintage equipment vary by production run and condition; **verify every function and electrical interface on the actual unit** before building an interface.

## Selection criteria

- **Electronic release:** the shutter can be released by an electrical contact closure (on the body or through a motor drive / winder), so the controller can trigger it through an optocoupler.
- **Motorized advance:** a motor drive or winder advances the film automatically after each exposure.
- **Manual or bulb exposure control:** exposure must be repeatable and independent of scene metering; manual shutter speeds or bulb mode are preferred.
- **Mirror lock-up:** reduces vibration from mirror slap during long or critical exposures. Cameras without mirror lock-up, such as the Canon New F-1, can instead use the dark-shroud Bulb/display-timed exposure mode (see below).
- **Flat pressure plate and stable film plane:** film flatness directly affects corner sharpness.
- **Bulb / long exposures:** useful for dim OLEDs or to avoid PWM banding.
- **Availability of remote connector and documentation.**

## Comparison

| Camera + drive | Motorized advance | Electronic release | Mirror lock-up | Exposure control | Notes |
|---|---|---|---|---|---|
| **Canon New F-1 + AE Motor Drive FN** (locked choice) | Yes, AE Motor Drive FN; single mode available | Yes, **2.5 mm sub-miniature remote control socket** on the AE Motor Drive FN (not Canon T3) | **No** mirror lock-up (unlike the earlier F-1/F-1n); instant-return mirror with shock-absorbing mechanism | Hybrid shutter: mechanical 1/2000–1/125 s, 1/90 s and B; electronic 1/60 s–8 s | **Locked platform.** Robust professional body. Mirror slap is avoided with the dark-shroud Bulb/display-timed exposure mode. |
| **Nikon F3 + MD-4** | Yes, MD-4 (up to ~6 fps; single frame) | Yes, remote terminal on MD-4 | Yes | Electronic shutter, manual speeds, T/B | Excellent professional body. The MD-4 remote terminal is a multi-pin socket; confirm pinout from the MD-4 manual. |
| **Nikon FM2 / FE2 + MD-12** | Yes, MD-12 (up to ~3.2 fps) | MD-12 has a remote socket | Neither FM2 nor FE2 has mirror lock-up | FM2: mechanical shutter; FE2: electronic | Compact and reliable, but without mirror lock-up, so rely on settle time and damping. |
| **Olympus OM-2 / OM-4 + Motor Drive 2** | Yes, Motor Drive 2 / Winder 2 | Motor Drive 2 has a remote socket | No mirror lock-up on OM-2/OM-4 (verify) | OM-2: electronic, manual mode; OM-4: electronic | Compact bodies; vibration control relies on settling time. |
| **Canon EOS film bodies** (e.g. EOS 1N, EOS 3, EOS 5) | Built-in motor drive | Yes, remote socket (N3 on pro bodies, E3/2.5 mm on others) | Yes on many models (custom function) | Electronic, manual mode, bulb | Easier electronic integration and autofocus-era electronics; less "mechanical" longevity, depends on batteries and electronics. |

The table summarises commonly documented features; entries marked "verify" are uncertain and must be checked against the manual of the specific camera.

## Notes on specific combinations

### Canon New F-1 + AE Motor Drive FN (locked choice)

- The AE Motor Drive FN attaches to the bottom of the New F-1 and couples to the body.
- Remote release: the AE Motor Drive FN has a **2.5 mm sub-miniature remote control socket**, **not** Canon T3 (T3 appeared on later bodies such as T70/T90/EOS). Use a standard 2.5 mm remote plug/cable wired through the galvanically isolated optocoupler (PC817) or reed relay. Measure open-circuit voltage and polarity with a multimeter before wiring.
- Use single-frame mode so each release advances exactly one frame.
- **No mirror lock-up:** unlike the 1971/1976 F-1/F-1n, the New F-1 has no mirror lock-up; it uses an instant-return mirror with a shock-absorbing mechanism.
- **Dark-shroud exposure mode:** because the Waveshare 5.5" AMOLED emits 0 cd/m² on pure black `(0,0,0)` inside a light-tight matte-black shroud, the sequencer's default `--mode dark-shroud` opens the shutter in **B (Bulb)** while the display is black, waits `--mirror-settle-ms` for vibration to decay, shows the frame for `--exposure-ms`, blanks the display, and then lets the shutter close in darkness. See [../electronics/motor_advance.md](../electronics/motor_advance.md).
- **Eyepiece shutter:** during dark-shroud Bulb exposures, the built-in **eyepiece shutter** of the Canon New F-1 Eye-Level Finder FN must be closed (or the eyepiece capped). The shroud covers only the path between the display and the lens, so room light entering the viewfinder eyepiece can otherwise leak backward onto the film while the shutter is open.
- **Power:** Battery Pack FN takes 12× AA alkaline or carbon-zinc cells (18 V); Canon warns not to use AA Ni-Cd cells in Battery Pack FN (separate Ni-Cd Pack FN / High Power Ni-Cd Pack FN exist). The body takes a 6 V 4LR44 / PX28L battery under the action grip, which must be checked or replaced **before** mounting the motor drive, because the chamber is then inaccessible.
- **Hybrid shutter:** mechanical speeds 1/2000–1/125 s, 1/90 s and B work without the body battery; electronic slow speeds 1/60 s–8 s need it.
- **Lens:** **Canon New FD 100mm f/4 Macro** (locked choice): 5 elements in 3 groups, native 1:2 (0.5×) without extension tubes, 0.45 m minimum focus, 52 mm filter thread, flat-field edge-to-edge sharpness at f/5.6–f/8, comfortable working distance at the ~1:2.86 (m ≈ 0.35×) reduction. Cheaper, more compact alternative: **Canon New FD 50mm f/3.5 Macro** (native 1:2, flat-field).
- **Focusing screens (optional):** **FN-AD** or **FN-PD** (Laser Matte with 7 mm etched grid, useful for copy work and 3:2 frame squaring), or **FN-AC** / **FN-PC** (Overall Laser Matte).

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

The locked platform is the **Canon New F-1 + AE Motor Drive FN** with the **Canon New FD 100mm f/4 Macro**. It offers manual/Bulb exposure, electronic remote release through a 2.5 mm socket and motorized single-frame advance. It has no mirror lock-up, which is handled by the dark-shroud Bulb/display-timed exposure mode.
