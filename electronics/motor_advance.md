# Motor advance and sequencing

How film advance is coordinated with exposure. Details depend on the motor drive; consult its manual.

## 1. Principle

With a motor drive (e.g. Canon AE Motor Drive FN, Nikon MD-4, MD-12) attached, releasing the shutter electrically normally also causes the drive to **advance the film automatically** after the exposure, when the drive is in single-frame mode. In that case the controller does not need a separate advance actuator: it triggers the release, waits for the exposure to finish and for the drive to complete the advance, then proceeds.

If a camera/drive combination requires a separate advance signal, the same isolated-contact approach as the shutter trigger can be used on the appropriate input, if one exists.

## 2. Exposure modes and sequence per frame

The sequencer ([`software/sequencer/sequencer.py`](../software/sequencer/sequencer.py)) supports two modes.

### Dark-shroud mode (`--mode dark-shroud`, default)

The Canon New F-1 has **no mirror lock-up**. To keep mirror-slap vibration out of the image, the camera is set to **B (Bulb)** and the exposure is timed by the display, inside a light-tight matte-black shroud. Pure black `(0,0,0)` on the AMOLED emits 0 cd/m², so nothing is recorded while the display is black.

Before the run, close the built-in **eyepiece shutter** of the Canon New F-1 Eye-Level Finder FN (or cap the eyepiece). While the shutter is held open in Bulb, room light entering the viewfinder eyepiece can otherwise leak backward onto the film.

```
LOAD_FRAME     select image for this film frame
DISPLAY_BLACK  AMOLED shows pure black
SHUTTER_OPEN   hold release contact closed (Bulb): mirror flips up and shutter opens in darkness
MIRROR_SETTLE  wait --mirror-settle-ms (default 750 ms) for mirror-slap vibration to decay
DISPLAY_FRAME  show the rendered frame for --exposure-ms (software-timed exposure)
DISPLAY_BLACK  AMOLED back to pure black; wait --post-blank-ms (default 100 ms)
SHUTTER_CLOSE  release contact opens: curtain closes in darkness
ADVANCE        AE Motor Drive FN advances automatically; wait --advance-dwell-ms (default 1000 ms)
(next frame or COMPLETE)
```

```
IDLE -> LOAD_FRAME -> DISPLAY_BLACK -> SHUTTER_OPEN -> MIRROR_SETTLE -> DISPLAY_FRAME
     -> DISPLAY_BLACK -> SHUTTER_CLOSE -> ADVANCE -> (LOAD_FRAME ... | COMPLETE)
```

The release contact is **held** (not pulsed) for the whole Bulb period: mirror settle + exposure + post-blank.

### Shutter-timed mode (`--mode shutter-timed`)

For cameras or setups where Bulb hold is not used; the camera's own shutter speed controls the exposure.

```
LOAD_FRAME   select image for this film frame
DISPLAY      send image to the display; wait until it is updated
SETTLE       wait --settle-ms for display refresh and mechanical vibration to die down
EXPOSE       close isolated shutter contact for --shutter-pulse-ms (momentary pulse)
             wait --exposure-ms for the shutter to open and close (and mirror to return)
ADVANCE      motor drive advances film; wait --advance-dwell-ms
(next frame or COMPLETE)
```

```
IDLE -> LOAD_FRAME -> DISPLAY -> SETTLE -> EXPOSE -> ADVANCE -> (LOAD_FRAME ... | COMPLETE)
```

## 3. Timing guidelines

| Parameter | Typical starting value | Notes |
|---|---|---|
| `--settle-ms` | 300 ms | Increase if vibration or OLED refresh causes blur/banding |
| `--shutter-pulse-ms` | 100 ms | Must be long enough to be recognized as a press |
| `--exposure-ms` | 1000 ms | Must exceed the shutter speed plus mirror movement; for 1/4 s use ≥ 500 ms, for 1 s use ≥ 1500 ms |
| `--advance-dwell-ms` | 1000 ms | Motor drives typically advance one frame in a fraction of a second; allow margin |
| `--mirror-settle-ms` | 750 ms | Dark-shroud mode: mirror-slap decay while the display is black |
| `--post-blank-ms` | 100 ms | Dark-shroud mode: safety margin before the shutter closes |

These are starting points; measure your equipment. Advancing before the shutter has closed causes overlapping or fogged frames; triggering the next exposure before advance completes causes double exposures.

## 4. Single-frame vs continuous mode

- Set the motor drive to **single-frame (S)** mode. In continuous (C/H/L) mode, holding the release could expose multiple frames.
- In shutter-timed mode, keep the trigger pulse short enough that it is released before the drive is ready for the next frame, unless bulb mode is used.
- In dark-shroud mode the contact is held for the Bulb exposure; in continuous mode holding the release could expose multiple frames, so single-frame mode is essential.

## 5. Frame counter synchronization

- Record the camera's frame counter at the start of the roll (usually "S" then 1).
- The sequencer logs each exposed frame with its index and image filename in the JSON run log.
- The renderer prints a frame number in each frame header, so the developed film can be matched to the log even if the mechanical counter differs.
- Leader frames: the first frames after loading are usually fogged by loading; the sequencer supports `--leader-frames` to advance past them without exposing content (advance only), or they can be advanced manually before starting.
- After the run, compare the number of logged exposures with the camera counter.

## 6. End-of-roll protection

- Default `--max-frames 36`. Use 24 for 24-exposure rolls. The sequencer refuses to start if the requested frames (plus leader frames) exceed the limit, and stops before exceeding it.
- At the end of the roll, motor drives may stall or the film may tear if advance is forced. Do not force advance beyond the end.
- Some drives stop automatically at the end of the film or when tension rises. Without feedback, rely on the frame limit and listen for abnormal motor sounds.
- Optional: a microswitch or current sensor on the drive is a possible future enhancement for end-of-roll detection; not part of the current design.
- After the last frame, rewind manually or with the drive's rewind function as described in the manual.

## 7. Power supply notes

- **Canon AE Motor Drive FN / Battery Pack FN:** takes **12× AA alkaline or carbon-zinc cells** (18 V). Canon's manual explicitly warns **not to use AA Ni-Cd cells** in Battery Pack FN; Canon made separate Ni-Cd Pack FN / High Power Ni-Cd Pack FN for rechargeables. Use fresh cells.
- **Canon New F-1 body battery:** the body takes a **6 V 4LR44 / PX28L** battery under the action grip. Check or replace it **before mounting the AE Motor Drive FN**, because the body battery chamber is inaccessible while the drive is mounted.
- **Hybrid shutter:** mechanical speeds 1/2000–1/125 s, 1/90 s and **B (Bulb)** work even without the body battery; the electronic slow speeds (1/60 s–8 s) require the 6 V body battery. Dark-shroud mode uses B, so it does not depend on the electronic slow speeds, but a good body battery is still recommended.
- Other motor drives draw high peak currents from their own batteries. Use the cell type specified by the manufacturer.
- Weak batteries cause slow or incomplete advance, which can desynchronize the sequence. Increase `--advance-dwell-ms` or replace batteries if advance becomes slow.
- Power the controller from its own supply. Keep controller and camera power domains separate; only the isolated trigger connects them.
- If using a mains adapter approved for the motor drive, ensure it is the correct voltage and polarity.
- Keep the controller on a stable supply to avoid resets mid-roll; the JSON log helps detect incomplete runs.

## 8. Checklist

- [ ] Drive in single-frame mode.
- [ ] Camera set to B (Bulb) for dark-shroud mode.
- [ ] Eye-Level Finder FN eyepiece shutter closed (or eyepiece capped) for dark-shroud mode.
- [ ] Body battery checked before mounting the motor drive; Battery Pack FN fitted with alkaline or carbon-zinc AA cells (no Ni-Cd).
- [ ] Batteries fresh.
- [ ] Frame limit set to roll length.
- [ ] Timings tested without film.
- [ ] Leader frames advanced.
- [ ] Run log saved.
