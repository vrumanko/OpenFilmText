# Motor advance and sequencing

How film advance is coordinated with exposure. Details depend on the motor drive; consult its manual.

## 1. Principle

With a motor drive (e.g. Canon Motor Drive FN, Nikon MD-4, MD-12) attached, releasing the shutter electrically normally also causes the drive to **advance the film automatically** after the exposure, when the drive is in single-frame mode. In that case the controller does not need a separate advance actuator: it triggers the release, waits for the exposure to finish and for the drive to complete the advance, then proceeds.

If a camera/drive combination requires a separate advance signal, the same isolated-contact approach as the shutter trigger can be used on the appropriate input, if one exists.

## 2. Sequence per frame

```
LOAD_FRAME   render/select image for this film frame
DISPLAY      send image to OLED grid; wait until all tiles are updated
SETTLE       wait --settle-ms for display refresh, PWM averaging and mechanical vibration to die down
EXPOSE       close isolated shutter contact for --shutter-pulse-ms
             wait --exposure-ms for the shutter to open and close (and mirror to return)
ADVANCE      motor drive advances film; wait --advance-dwell-ms
(next frame or COMPLETE)
```

State machine implemented in [`software/sequencer/sequencer.py`](../software/sequencer/sequencer.py):

```
IDLE -> LOAD_FRAME -> DISPLAY -> SETTLE -> EXPOSE -> ADVANCE -> (LOAD_FRAME ... | COMPLETE)
```

## 3. Timing guidelines

| Parameter | Typical starting value | Notes |
|---|---|---|
| `--settle-ms` | 300 ms | Increase if vibration or OLED refresh causes blur/banding |
| `--shutter-pulse-ms` | 100 ms | Must be long enough to be recognized as a press |
| `--exposure-ms` | 1000 ms | Must exceed the shutter speed plus mirror movement; for 1/4 s use ≥ 500 ms, for 1 s use ≥ 1500 ms |
| `--advance-dwell-ms` | 500 ms | Motor drives typically advance one frame in a fraction of a second; allow margin |

These are starting points; measure your equipment. Advancing before the shutter has closed causes overlapping or fogged frames; triggering the next exposure before advance completes causes double exposures.

## 4. Single-frame vs continuous mode

- Set the motor drive to **single-frame (S)** mode. In continuous (C/H/L) mode, holding the release could expose multiple frames.
- Keep the trigger pulse short enough that it is released before the drive is ready for the next frame, unless bulb mode is used.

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

- Motor drives draw high peak currents from their own batteries (often AA cells). Use fresh alkaline or NiMH cells as specified by the manufacturer.
- Weak batteries cause slow or incomplete advance, which can desynchronize the sequence. Increase `--advance-dwell-ms` or replace batteries if advance becomes slow.
- Power the controller from its own supply. Keep controller and camera power domains separate; only the isolated trigger connects them.
- If using a mains adapter approved for the motor drive, ensure it is the correct voltage and polarity.
- Keep the controller on a stable supply to avoid resets mid-roll; the JSON log helps detect incomplete runs.

## 8. Checklist

- [ ] Drive in single-frame mode.
- [ ] Batteries fresh.
- [ ] Frame limit set to roll length.
- [ ] Timings tested without film.
- [ ] Leader frames advanced.
- [ ] Run log saved.
