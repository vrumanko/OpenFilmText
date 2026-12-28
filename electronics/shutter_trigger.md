# Shutter trigger (galvanically isolated)

How to release the camera shutter from the controller without electrically connecting the controller to the camera.

> **Safety first:** before wiring any vintage camera or motor drive, measure the **open-circuit voltage and polarity** of its remote release contacts with a multimeter. See [camera_pinouts.md](camera_pinouts.md). Never connect a GPIO pin directly to a camera terminal.

## 1. Principle

Most electronic remote releases fire the shutter when two contacts are **shorted together** (a switch closure). The controller therefore only needs to provide an isolated switch:

- an **optocoupler** (e.g. PC817, LTV-817): a GPIO drives the internal LED; the phototransistor output closes the camera circuit. Small, cheap, fast, silent.
- a **reed relay**: a GPIO (usually through a transistor) energizes a coil; the reed contacts close the camera circuit. A true dry contact, works regardless of polarity, slightly slower and needs a flyback diode.

Galvanic isolation means there is **no conductive path** between controller ground/supply and the camera circuit.

## 2. Why galvanic isolation protects vintage camera electronics

- The voltage and polarity present on a camera's remote terminal are often undocumented and differ between models. Some terminals carry a few volts from the camera battery; others may be referenced differently.
- Connecting grounds of two battery/mains-powered systems can create ground loops or apply unexpected voltages to sensitive, irreplaceable electronics.
- Vintage cameras may use germanium or early silicon transistors and are difficult to repair; a wiring mistake can destroy them.
- Isolation also protects the controller (Raspberry Pi / ESP32 GPIO) from the camera's voltage.
- An optocoupler or reed relay behaves like a push-button: it only closes the circuit, as the original remote switch does.

## 3. Optocoupler circuit

```
 CONTROLLER SIDE (3.3 V GPIO)                 CAMERA SIDE (isolated)
                                          remote contact A
                                                 │
 GPIO ────[ R_LED ]────┬──|>|──┐                 │ C (collector)
                       │  LED  │  PC817 /        │
                       │       │  LTV-817     ┌──┴──┐
                       │       │              │     │ phototransistor
 GND  ─────────────────┴───────┘              └──┬──┘
                                                 │ E (emitter)
                                                 │
                                          remote contact B

 No connection between controller GND and camera contacts.
```

Pinout of PC817 / LTV-817 (DIP-4), typical:

| Pin | Function |
|---|---|
| 1 | LED anode |
| 2 | LED cathode |
| 3 | Phototransistor emitter |
| 4 | Phototransistor collector |

Check the datasheet of the exact part; pin numbering is standard for DIP-4 but verify orientation (dot/notch marks pin 1).

### Resistor sizing

The LED forward voltage *V_f* is typically about 1.2 V. For LED current *I_f*:

```
R_LED = (V_GPIO − V_f) / I_f
```

| GPIO voltage | Target I_f | Calculated R | Use |
|---|---|---|---|
| 3.3 V (Raspberry Pi, ESP32) | 5 mA | (3.3 − 1.2) / 0.005 = 420 Ω | 390–470 Ω |
| 3.3 V | 10 mA | (3.3 − 1.2) / 0.010 = 210 Ω | 220 Ω |
| 5 V | 10 mA | (5 − 1.2) / 0.010 = 380 Ω | 390 Ω |

Keep GPIO current within the controller's limits (Raspberry Pi: a few mA per pin is comfortable; stay well below the per-pin maximum). 5 mA is usually enough because the phototransistor only has to sink the small current of the camera's release circuit.

The **current transfer ratio (CTR)** of PC817 is typically 50–600 % depending on rank. At 5 mA LED current, even 50 % CTR allows ~2.5 mA collector current, which is generally sufficient for a shutter release input. If the camera does not trigger, increase LED current moderately or use a higher-CTR optocoupler, after checking polarity.

## 4. Polarity notes

- A phototransistor conducts in **one direction**: collector must be positive relative to emitter.
- If the camera contact polarity is unknown, measure it: set the multimeter to DC volts, connect black probe to one remote contact and red to the other; if the reading is positive, the red probe is on the positive contact.
- Connect **collector (pin 4) to the positive contact** and **emitter (pin 3) to the negative/ground contact**.
- If the terminal is a passive switch input with no defined polarity, or the voltage is AC/unknown, use a **reed relay** instead, or an optocoupler with a bidirectional output (e.g. a PhotoMOS/solid-state relay such as TLP222A, or two phototransistors).
- If the measured open-circuit voltage is 0 V, the contacts may still be a switch input that is sensed differently; test carefully with a manual short using an insulated wire before connecting electronics.

## 5. Reed relay alternative

```
 GPIO ──[ 1 kΩ ]── Base
                   NPN (e.g. 2N2222 / BC547)
                   Emitter ── GND
                   Collector ──┬──────────── relay coil ──── +V_coil
                               │                             
                              [1N4148 flyback diode across coil, cathode to +V_coil]

 Relay reed contacts ──── camera remote contact A
                     ──── camera remote contact B   (polarity independent)
```

- Choose a relay with a coil voltage you can supply (e.g. 5 V). Do not power relay coils from a GPIO.
- Reed relays have low contact ratings but shutter release currents are tiny.

## 6. Connection to the Canon AE Motor Drive FN

- The AE Motor Drive FN remote control socket is a **2.5 mm sub-miniature socket** (not Canon T3). Use a standard 2.5 mm remote plug/cable and connect its release contacts to the isolated output of the optocoupler or reed relay.
- Measure open-circuit voltage and polarity with a multimeter before wiring, and identify the release contacts.

## 7. Pulse timing and Bulb hold

- **Momentary pulse (`--mode shutter-timed`):** cameras typically need the release contacts closed for a short time, similar to a button press: start with **50–150 ms** (sequencer `--shutter-pulse-ms`, default 100 ms). The camera's shutter speed controls the exposure.
- **Bulb hold (`--mode dark-shroud`, default):** with the Canon New F-1 set to **B (Bulb)**, the contacts must stay closed from `SHUTTER_OPEN` until `SHUTTER_CLOSE`. The backend asserts the contact with `shutter_open()` and releases it with `shutter_close()`. The exposure itself is timed by how long the AMOLED shows the frame (`--exposure-ms`), plus `--mirror-settle-ms` before and `--post-blank-ms` after. B works even without the body battery (hybrid shutter).
- In shutter-timed mode, `--bulb` holds the trigger for `--exposure-ms`.
- Make sure the optocoupler LED or relay can stay energised for the whole Bulb period (several seconds) without overheating; the currents involved are small.
- Debounce is not needed; the controller generates a clean pulse.

## 8. Test procedure

1. Build the circuit on a breadboard **without** the camera.
2. Drive the GPIO and measure continuity/resistance across the optocoupler output with a multimeter in diode/resistance mode, or use an LED + resistor as a dummy load.
3. Measure the camera remote terminal open-circuit voltage and polarity.
4. Connect the isolated output to the camera **without film**, with fresh batteries in the camera/motor drive.
5. Trigger manually from the controller shell and confirm single release and advance.
6. Only then load film.

## 9. Raspberry Pi 40-pin header wiring

Default sequencer settings: --backend rpi, --gpio-pin 17 (BCM 17 = physical pin 11), active high. The GPIO sources the optocoupler LED. Use --gpio-active-low only if the LED is wired to be sunk by the pin (anode to 3.3 V); the schematic below is the active-high circuit.

| Raspberry Pi header | Signal | Connects to |
|---|---|---|
| Pin 11 | GPIO 17 (BCM) | 330 Ω resistor, then PC817 pin 1 (LED anode) |
| Pin 9 | GND | PC817 pin 2 (LED cathode) |
| — | isolated output | PC817 pin 4 (collector) and pin 3 (emitter) to the 2.5 mm plug for the Canon AE Motor Drive FN remote socket |

The table and the diagram are for the **PC817 / LTV-817 (DIP-4)** used on the trigger PCB. A **4N35** is a **DIP-6** with a different pinout; if you use one on a breadboard, wire it by its own pins:

| 4N35 (DIP-6) pin | Function | Connects to |
|---|---|---|
| 1 | LED anode | 330 Ω resistor from GPIO 17 (physical pin 11) |
| 2 | LED cathode | Pi GND (physical pin 9) |
| 3 | not connected | — |
| 4 | phototransistor emitter | negative contact of the 2.5 mm plug |
| 5 | phototransistor collector | positive contact of the 2.5 mm plug |
| 6 | base | leave open (or 1 MΩ to pin 4 against noise) |

The 4N35 does not fit the PC817 footprint (U1, DIP-4) of the trigger PCB.

330 Ω gives about (3.3 − 1.2) / 330 ≈ 6 mA LED current, within a comfortable range for a Pi GPIO.

```
 Raspberry Pi 40-pin header                         PC817 / LTV-817 (DIP-4)
 (pin 1 at the end nearest the SD card / corner)

        pin 9  GND  -------------------------------+
                                                   |
        pin 11 BCM17 ----[ 330 ohm ]----+          |
                                        |          |
                                   pin 1|          |pin 2
                                   anode|>|  LED   |cathode
                                        +----------+
                                              ||  optical isolation
                                   pin 4  C --||-- phototransistor
                                          |
                                          +---- tip or sleeve of 2.5 mm plug
                                   pin 3  E
                                          |
                                          +---- other contact of 2.5 mm plug
                                                     |
                                                     v
                                      Canon AE Motor Drive FN
                                      remote socket (2.5 mm, not T3)

 No copper connection between Pi GND and the camera / motor-drive circuit.
```

Polarity on the isolated side: the phototransistor conducts in one direction. Before connecting the motor drive, measure the open-circuit voltage and polarity of the 2.5 mm remote socket with a multimeter (DC volts). Connect collector (pin 4) to the positive contact and emitter (pin 3) to the negative contact. If the reading is 0 V or the polarity is unclear, do not guess: re-check with the multimeter, and use a reed relay if the input is not polarity-defined. See section 4 and [camera_pinouts.md](camera_pinouts.md).

Software behaviour: the pin starts released (contact open). shutter_open() asserts the LED for Bulb; shutter_close() releases it. Aborting the sequencer (Ctrl+C / SIGINT, SIGTERM or SIGHUP) first releases the contact, then blanks the display, so the Canon New F-1 is not left in Bulb; repeated signals during the cleanup are ignored.

## 10. Trigger PCB (KiCad)

A through-hole trigger board is in [`kicad/openfilmtext_trigger/`](kicad/openfilmtext_trigger/): 50.0 x 35.0 mm, 2 layers, 4x M3 mounting holes on a 42.0 x 27.0 mm pitch.

- **J1**: 2-pin header to Raspberry Pi physical pin 11 (BCM17) and pin 9 (GND), through **R1** 330 ohm to the PC817 LED.
- **R2** 1 kohm + **D1**: optional trigger indicator, in parallel with the optocoupler input branch (DNP allowed).
- **U1**: PC817 / LTV-817 across a marked galvanic isolation boundary.
- **JP1**: 2x2 polarity-select header. Both jumpers horizontal = straight (collector to TIP, emitter to SLEEVE); both jumpers vertical = swapped (collector to SLEEVE, emitter to TIP). Set it after the multimeter polarity check in section 4, without desoldering.
- **J2**: 2.5 mm jack (Same Sky / CUI SJ1-2503A footprint, tip + sleeve wired, ring not connected). **VERIFY FOOTPRINT BEFORE FAB** if you use a different 2.5 mm jack.
- **J3**: 2-pin 5.08 mm screw terminal in parallel with J2, for a bare-wire 2.5 mm remote cable.

The matching 2020 rail bracket for the Raspberry Pi and this PCB is [`../hardware/cad/electronics_bracket_2020.scad`](../hardware/cad/electronics_bracket_2020.scad) (printed part [`../hardware/cad/stl/electronics_bracket_2020.stl`](../hardware/cad/stl/electronics_bracket_2020.stl), drawing [`../hardware/cad/drawings/electronics_bracket_drawing.png`](../hardware/cad/drawings/electronics_bracket_drawing.png)). It mounts on the side slot of one 2020 rail and carries the Pi on 4× M2.5 standoffs and this PCB on 4× M3 standoffs (42.0 × 27.0 mm pitch).
