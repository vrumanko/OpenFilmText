#!/usr/bin/env python3
"""OpenFilmText exposure sequencer.

Drives the exposure state machine that writes rendered frames to film.

Two exposure modes (``--mode``):

dark-shroud (default)
    Bulb / display-timed exposure for the Canon New F-1 (no mirror lock-up)
    with AE Motor Drive FN, inside a light-tight matte-black shroud. The
    AMOLED shows pure black while the mirror flips and the shutter opens and
    closes, so mirror-slap vibration never reaches the film image:

    IDLE -> LOAD_FRAME -> DISPLAY_BLACK -> SHUTTER_OPEN -> MIRROR_SETTLE
         -> DISPLAY_FRAME -> DISPLAY_BLACK -> SHUTTER_CLOSE -> ADVANCE -+
                 ^                                                      |
                 +-------------------- more frames ---------------------+

shutter-timed
    The frame is displayed first and the camera's own shutter speed controls
    the exposure:

    IDLE -> LOAD_FRAME -> DISPLAY -> SETTLE -> EXPOSE -> ADVANCE -+
                 ^                                                 |
                 +------------------- more frames -----------------+
                                                                   |
                 COMPLETE <----------------------------------------+

Backends
--------
DryRunBackend (default)
    Prints and logs every action; touches no hardware. Safe anywhere.

GpioBackend (stub)
    Planned Raspberry Pi / ESP32 GPIO backend. Intended pin assignment
    (BCM numbering, to be confirmed on the prototype):
        GPIO 17 -> optocoupler LED (shutter trigger), active high
        GPIO 27 -> optional advance / end-of-roll sense input
        GPIO 22 -> status LED
    Display output to the OLED grid is handled separately (SPI/I2C/HDMI).
    Not implemented yet: selecting it exits with an error.

SerialBackend (stub)
    Planned backend for a microcontroller trigger board connected over USB
    serial. Planned line protocol (newline terminated ASCII):
        DISP <filename>   -> controller forwards frame to display driver
        SHUT <ms>         -> pulse isolated shutter output for <ms>
        ADV?              -> query advance complete (if sensed)
        PONG / OK / ERR   -> replies
    Not implemented yet: selecting it exits with an error.

SPDX-License-Identifier: MIT
Copyright (c) 2026 Vladimir Rumanko
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import time
from pathlib import Path

STATES = ("IDLE", "LOAD_FRAME", "DISPLAY", "SETTLE", "EXPOSE", "ADVANCE", "COMPLETE")
DARK_SHROUD_STATES = ("IDLE", "LOAD_FRAME", "DISPLAY_BLACK", "SHUTTER_OPEN", "MIRROR_SETTLE",
                      "DISPLAY_FRAME", "DISPLAY_BLACK", "SHUTTER_CLOSE", "ADVANCE", "COMPLETE")


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="milliseconds")


class Backend:
    name = "base"

    def setup(self) -> None:
        pass

    def display(self, frame_index: int, image: Path | None) -> None:
        raise NotImplementedError

    def display_black(self) -> None:
        """Show pure black (0,0,0) on the display (AMOLED: 0 cd/m^2)."""
        raise NotImplementedError

    def shutter(self, pulse_ms: int, hold: bool = False) -> None:
        raise NotImplementedError

    def shutter_open(self) -> None:
        """Close (assert) the isolated release contact and keep it closed (Bulb)."""
        raise NotImplementedError

    def shutter_close(self) -> None:
        """Open (release) the isolated release contact so the shutter closes."""
        raise NotImplementedError

    def advance(self) -> None:
        raise NotImplementedError

    def close(self) -> None:
        pass


class DryRunBackend(Backend):
    """Safe backend that only reports what would happen."""

    name = "dry-run"

    def __init__(self, verbose: bool = True):
        self.verbose = verbose
        self.actions: list[str] = []

    def _say(self, msg: str) -> None:
        self.actions.append(msg)
        if self.verbose:
            print(f"    [dry-run] {msg}")

    def display(self, frame_index: int, image: Path | None) -> None:
        self._say(f"display frame {frame_index}" + (f" from {image}" if image else " (no image file)"))

    def display_black(self) -> None:
        self._say("display pure black (0,0,0)")

    def shutter(self, pulse_ms: int, hold: bool = False) -> None:
        if hold:
            self._say(f"hold shutter contact closed for {pulse_ms} ms (bulb)")
        else:
            self._say(f"pulse shutter contact for {pulse_ms} ms")

    def shutter_open(self) -> None:
        self._say("close release contact (hold): mirror flips up, shutter opens in darkness")

    def shutter_close(self) -> None:
        self._say("open release contact: shutter closes in darkness")

    def advance(self) -> None:
        self._say("motor drive advances film by one frame")


class GpioBackend(Backend):
    """Stub for direct GPIO control. See module docstring for pin plan."""

    name = "gpio"

    def __init__(self, *_, **__):
        raise NotImplementedError(
            "GpioBackend is not implemented yet. Use --dry-run. "
            "Planned: GPIO17 -> optocoupler shutter trigger (see electronics/shutter_trigger.md).")


class SerialBackend(Backend):
    """Stub for a serial-connected trigger controller. See module docstring."""

    name = "serial"

    def __init__(self, *_, **__):
        raise NotImplementedError(
            "SerialBackend is not implemented yet. Use --dry-run. "
            "Planned protocol: DISP/SHUT/ADV? lines over USB serial.")


BACKENDS = {"dry-run": DryRunBackend, "gpio": GpioBackend, "serial": SerialBackend}


class Sequencer:
    def __init__(self, backend: Backend, args, frames: list[Path | None]):
        self.backend = backend
        self.args = args
        self.frames = frames
        self.state = "IDLE"
        self.events: list[dict] = []
        self.exposed = 0
        self.advanced = 0
        self.shutter_held = False

    def log(self, state: str, frame: int | None = None, **extra) -> None:
        self.state = state
        ev = {"time": utc_now(), "state": state, "frame": frame}
        ev.update(extra)
        self.events.append(ev)
        if not self.args.quiet:
            label = f" frame {frame}" if frame is not None else ""
            more = " ".join(f"{k}={v}" for k, v in extra.items())
            print(f"[{state}]{label} {more}".rstrip())

    def wait(self, ms: int) -> None:
        if ms > 0 and self.args.time_scale > 0:
            time.sleep(ms / 1000.0 * self.args.time_scale)

    def run(self) -> str:
        a = self.args
        self.backend.setup()
        self.log("IDLE", backend=self.backend.name, frames=len(self.frames),
                 leader_frames=a.leader_frames, max_frames=a.max_frames)

        # Leader: advance past fogged frames without exposing content.
        for i in range(a.leader_frames):
            self.log("ADVANCE", None, leader=i + 1)
            self.backend.advance()
            self.advanced += 1
            self.wait(a.advance_dwell_ms)

        if a.mode == "dark-shroud":
            self.backend.display_black()
            self.run_dark_shroud()
        else:
            self.run_shutter_timed()

        self.log("COMPLETE", None, exposed=self.exposed, advanced=self.advanced)
        return "COMPLETE"

    def run_dark_shroud(self) -> None:
        """Bulb / display-timed exposure; mirror and shutter move in darkness."""
        a = self.args
        total = len(self.frames)
        for idx, image in enumerate(self.frames, start=1):
            self.log("LOAD_FRAME", idx, image=str(image) if image else None)

            self.log("DISPLAY_BLACK", idx, phase="before shutter open")
            self.backend.display_black()

            self.log("SHUTTER_OPEN", idx, camera_mode="B (Bulb)")
            self.backend.shutter_open()
            self.shutter_held = True

            self.log("MIRROR_SETTLE", idx, mirror_settle_ms=a.mirror_settle_ms)
            self.wait(a.mirror_settle_ms)

            self.log("DISPLAY_FRAME", idx, exposure_ms=a.exposure_ms)
            self.backend.display(idx, image)
            self.wait(a.exposure_ms)

            self.log("DISPLAY_BLACK", idx, phase="after exposure", post_blank_ms=a.post_blank_ms)
            self.backend.display_black()
            self.wait(a.post_blank_ms)

            self.log("SHUTTER_CLOSE", idx)
            self.backend.shutter_close()
            self.shutter_held = False
            self.exposed += 1

            last = idx == total
            if not last or a.advance_last:
                self.log("ADVANCE", idx, dwell_ms=a.advance_dwell_ms,
                         note="motor drive advances automatically after shutter closes")
                self.backend.advance()
                self.advanced += 1
                self.wait(a.advance_dwell_ms)

    def run_shutter_timed(self) -> None:
        a = self.args
        total = len(self.frames)
        for idx, image in enumerate(self.frames, start=1):
            self.log("LOAD_FRAME", idx, image=str(image) if image else None)

            self.log("DISPLAY", idx)
            self.backend.display(idx, image)

            self.log("SETTLE", idx, settle_ms=a.settle_ms)
            self.wait(a.settle_ms)

            self.log("EXPOSE", idx, shutter_pulse_ms=a.shutter_pulse_ms,
                     exposure_ms=a.exposure_ms, bulb=a.bulb)
            if a.bulb:
                self.backend.shutter(a.exposure_ms, hold=True)
            else:
                self.backend.shutter(a.shutter_pulse_ms)
                self.wait(a.exposure_ms)
            self.exposed += 1

            last = idx == total
            if not last or a.advance_last:
                self.log("ADVANCE", idx, dwell_ms=a.advance_dwell_ms)
                self.backend.advance()
                self.advanced += 1
                self.wait(a.advance_dwell_ms)


def collect_frames(args) -> list[Path | None]:
    if args.frames_dir:
        d = Path(args.frames_dir)
        if not d.is_dir():
            raise ValueError(f"frames directory not found: {d}")
        files = sorted(p for p in d.iterdir() if p.suffix.lower() == ".png" and p.is_file())
        if not files:
            raise ValueError(f"no PNG frames found in {d}")
        return list(files)
    return [None] * args.count


def parse_args(argv=None):
    p = argparse.ArgumentParser(
        description="OpenFilmText exposure sequencer (dry-run by default).",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    src = p.add_mutually_exclusive_group()
    src.add_argument("--frames-dir", help="directory with rendered frame PNGs (sorted by name)")
    src.add_argument("--count", type=int, default=1, help="number of frames when no --frames-dir is given")
    p.add_argument("--mode", choices=["dark-shroud", "shutter-timed"], default="dark-shroud",
                   help="dark-shroud: Bulb, display-timed exposure with mirror movement in darkness; "
                        "shutter-timed: camera shutter speed controls exposure")
    p.add_argument("--mirror-settle-ms", type=int, default=750,
                   help="dark-shroud: wait after shutter opens for mirror-slap vibration to decay")
    p.add_argument("--post-blank-ms", type=int, default=100,
                   help="dark-shroud: safety margin with display black before shutter closes")
    p.add_argument("--backend", choices=sorted(BACKENDS), default="dry-run", help="hardware backend")
    p.add_argument("--dry-run", action="store_true", help="force the dry-run backend (default behaviour)")
    p.add_argument("--settle-ms", type=int, default=300, help="delay after display before exposure")
    p.add_argument("--shutter-pulse-ms", type=int, default=100, help="shutter contact closure time")
    p.add_argument("--exposure-ms", type=int, default=1000,
                   help="dark-shroud: time the frame is displayed (software-timed exposure); "
                        "shutter-timed: time to wait for the exposure to finish (or bulb hold with --bulb)")
    p.add_argument("--advance-dwell-ms", type=int, default=1000, help="time to wait for motor advance")
    p.add_argument("--max-frames", type=int, default=36,
                   help="roll capacity; refuse runs that would exceed it (end-of-roll protection)")
    p.add_argument("--leader-frames", type=int, default=0,
                   help="advance this many frames before the first exposure (fogged leader)")
    p.add_argument("--advance-last", action="store_true", help="also advance after the last exposed frame")
    p.add_argument("--bulb", action="store_true",
                   help="shutter-timed only: hold the shutter contact closed for --exposure-ms")
    p.add_argument("--time-scale", type=float, default=0.0,
                   help="multiply all waits by this factor (0 = no waiting, useful for dry runs)")
    p.add_argument("--log", help="write a JSON run log to this file")
    p.add_argument("--quiet", action="store_true", help="suppress state output")
    return p.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    if args.dry_run:
        args.backend = "dry-run"

    if args.mode == "dark-shroud" and args.bulb:
        print("error: --bulb applies only to --mode shutter-timed; dark-shroud always uses Bulb",
              file=sys.stderr)
        return 2
    for name in ("settle_ms", "shutter_pulse_ms", "exposure_ms", "advance_dwell_ms", "leader_frames",
                 "mirror_settle_ms", "post_blank_ms"):
        if getattr(args, name) < 0:
            print(f"error: --{name.replace('_', '-')} must be >= 0", file=sys.stderr)
            return 2
    if args.max_frames < 1 or args.count < 1 or args.time_scale < 0:
        print("error: --max-frames and --count must be >= 1 and --time-scale >= 0", file=sys.stderr)
        return 2

    try:
        frames = collect_frames(args)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    needed = len(frames) + args.leader_frames
    if needed > args.max_frames:
        print(f"error: {len(frames)} frames + {args.leader_frames} leader frames = {needed} exceeds "
              f"--max-frames {args.max_frames} (end-of-roll protection)", file=sys.stderr)
        return 3

    try:
        backend = BACKENDS[args.backend]()
    except NotImplementedError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 4

    started = utc_now()
    seq = Sequencer(backend, args, frames)
    status = "ERROR"
    error = None
    try:
        status = seq.run()
    except KeyboardInterrupt:
        status = "ABORTED"
        error = "interrupted by user"
    except Exception as exc:  # log unexpected backend failures
        status = "ERROR"
        error = f"{type(exc).__name__}: {exc}"
    finally:
        if getattr(seq, "shutter_held", False):
            # Never leave the shutter open (and the display lit) after an abort or error.
            try:
                backend.display_black()
                backend.shutter_close()
                seq.log("SHUTTER_CLOSE", None, note="safety close after abort/error")
            except Exception:
                pass
        backend.close()

    if args.log:
        log_path = Path(args.log)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        record = {
            "project": "OpenFilmText",
            "started": started,
            "finished": utc_now(),
            "status": status,
            "error": error,
            "backend": backend.name,
            "mode": args.mode,
            "frames": [str(f) if f else None for f in frames],
            "timings_ms": {
                "settle_ms": args.settle_ms,
                "shutter_pulse_ms": args.shutter_pulse_ms,
                "exposure_ms": args.exposure_ms,
                "advance_dwell_ms": args.advance_dwell_ms,
                "mirror_settle_ms": args.mirror_settle_ms,
                "post_blank_ms": args.post_blank_ms,
            },
            "max_frames": args.max_frames,
            "leader_frames": args.leader_frames,
            "bulb": args.bulb,
            "exposed": seq.exposed,
            "advanced": seq.advanced,
            "events": seq.events,
        }
        log_path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        if not args.quiet:
            print(f"run log written: {log_path}")

    if error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
