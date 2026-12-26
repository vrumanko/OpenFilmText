# Camera remote release pinouts (reference notes)

> **WARNING:** Vintage camera remote terminals are not standardized across brands and generations. Before wiring **any** camera or motor drive:
>
> 1. Measure the **open-circuit voltage** between the remote contacts with a multimeter (DC volts).
> 2. Determine **polarity** (which contact is positive).
> 3. Check whether briefly shorting the contacts with an insulated wire releases the shutter (camera without film).
> 4. Use a **galvanically isolated** trigger (optocoupler or reed relay). Never connect GPIO directly.
>
> The notes below are general conventions gathered for orientation; they are **not** a substitute for measurement and the official manual.

## 1. Canon AE Motor Drive FN (with Canon New F-1): 2.5 mm remote control socket

- The **Canon AE Motor Drive FN** uses a **2.5 mm sub-miniature remote control socket**, **not** the Canon T3 connector. (The T3 connector was introduced on later bodies such as the T70, T90 and EOS.)
- Use a standard **2.5 mm remote plug/cable**. Wire its release contacts through the galvanically isolated optocoupler (PC817 / LTV-817) or a reed relay; see [shutter_trigger.md](shutter_trigger.md).
- A 2.5 mm plug may be TS (tip/sleeve) or TRS (tip/ring/sleeve). Identify which contacts release the shutter by measurement and by a careful manual short with the camera unloaded; do not assume a pin assignment.
- **Measure the open-circuit voltage and polarity with a multimeter before wiring.**
- Check whether the socket is active only when the drive is switched on, and use single-frame mode.
- For the dark-shroud exposure mode the contact must be **held closed** while the camera is in **B (Bulb)**, and opened to end the exposure (see [motor_advance.md](motor_advance.md)).

## 2. Nikon remote terminals

- Nikon used several remote connectors:
  - **Nikon 10-pin remote terminal** on later professional bodies (e.g. F5, F100, D-series): multi-function, includes release and other signals. Not typical for F3-era equipment.
  - **MD-4 (for F3)**: the MD-4 has a remote terminal for accessories; consult the MD-4 instruction manual for its pin assignment. Do not assume it matches the 10-pin layout.
  - **MD-12 (for FM2/FE2)**: has a remote socket; check the manual.
  - Some Nikon accessories use a **two-pin** or threaded cable release; mechanical cable releases fit the shutter button thread on many Nikon bodies and can be used for manual tests.
- Because Nikon pinouts vary, measure voltage and identify the release contacts by testing with a manual short before connecting an optocoupler.

## 3. 2.5 mm shutter release plugs (Canon AE Motor Drive FN, Canon E3 type and generic)

Many cameras and inexpensive remote releases use a **2.5 mm stereo (TRS)** jack:

```
      tip     ring    sleeve
       │       │       │
  ─────●───────●───────●─────
       │       │       │
    shutter  focus   ground     (common Canon E3 convention)
```

- Common convention: **tip = shutter**, **ring = focus**, **sleeve = ground**. Shorting tip to sleeve releases the shutter; shorting ring to sleeve (or all together) activates metering/focus.
- Some generic "2.5 mm" remotes use TS (mono) wiring with only shutter and ground.
- Other manufacturers use 2.5 mm jacks with different functions; verify.

## 4. Mechanical cable release

Most mechanical SLRs, including the Canon New F-1 and many Nikons, accept a standard threaded mechanical cable release in the shutter button. This is useful for **Phase 0/1 manual tests** without any electronics, but cannot be automated easily without a solenoid.

## 5. Measurement procedure

1. Camera off? Some terminals are only live when the camera/drive is powered on; switch on.
2. Multimeter DC volts, 20 V range: probe the candidate contact pairs. Record voltage and polarity.
3. If voltage is present, the positive contact goes to the optocoupler **collector**, the negative to the **emitter**.
4. If no voltage is present, try resistance mode to see if contacts are passive, and test a brief manual short with film removed.
5. Check that shorting does not cause continuous shooting (drive mode).
6. Document your findings (model, serial range, measured voltage, polarity, connector) and contribute them to this file.
