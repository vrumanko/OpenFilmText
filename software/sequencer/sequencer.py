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

RPiBackend (--backend rpi, alias --backend gpio)
    Raspberry Pi hardware backend: fullscreen 1:1 HDMI output to the
    Waveshare 5.5inch HDMI AMOLED (fbdev or pygame) plus a GPIO
    optocoupler shutter trigger (default BCM 17 / physical pin 11).
    The AE Motor Drive FN advances the film automatically after the
    shutter closes, so advance() only records that step.
    --backend gpio is kept as an alias of --backend rpi.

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
import signal
import datetime as dt
import json
import os
import hashlib
import sys
import time
from dataclasses import dataclass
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


class RPiBackend(Backend):
    """Raspberry Pi backend: HDMI framebuffer/pygame display + GPIO optocoupler."""

    name = "rpi"

    def __init__(self, gpio_pin: int = 17, gpio_active_low: bool = False,
                 display_driver: str = "fbdev", fb_device: str = "/dev/fb0",
                 display=None, shutter=None, verbose: bool = True,
                 display_kwargs: dict | None = None):
        self.verbose = verbose
        self.display_obj = display
        self.shutter_obj = shutter
        self._closed = False
        here = Path(__file__).resolve().parent
        if str(here) not in sys.path:
            sys.path.insert(0, str(here))
        from rpi_display import RPiDisplay, DisplayError
        from rpi_gpio import RPiGPIOShutter, GPIOError
        try:
            if self.display_obj is None:
                self.display_obj = RPiDisplay(display_driver, fb_device, **(display_kwargs or {}))
            if self.shutter_obj is None:
                self.shutter_obj = RPiGPIOShutter(pin=gpio_pin, active_low=gpio_active_low)
        except (DisplayError, GPIOError) as exc:
            self.close()
            raise RuntimeError(str(exc)) from exc
        except Exception:
            self.close()
            raise

    def _say(self, msg: str) -> None:
        if self.verbose:
            print(f"    [rpi] {msg}")

    def setup(self) -> None:
        self.display_black()
        self.shutter_close()

    def display(self, frame_index: int, image: Path | None) -> None:
        if image is None:
            raise RuntimeError("--backend rpi needs --frames-dir with rendered PNG frames")
        self.display_obj.display_frame(image)
        self._say(f"display frame {frame_index} from {image}")

    def display_frame(self, image: Path) -> None:
        self.display_obj.display_frame(image)

    def display_black(self) -> None:
        if self.display_obj is not None:
            self.display_obj.display_black()

    def shutter(self, pulse_ms: int, hold: bool = False) -> None:
        if hold:
            self.shutter_open()
            try:
                if pulse_ms > 0:
                    time.sleep(pulse_ms / 1000.0)
            finally:
                self.shutter_close()
        else:
            self.shutter_trigger(pulse_ms)

    def shutter_open(self) -> None:
        self.shutter_obj.shutter_open()

    def shutter_close(self) -> None:
        if self.shutter_obj is not None:
            self.shutter_obj.shutter_close()

    def shutter_trigger(self, pulse_ms: int) -> None:
        self.shutter_obj.shutter_trigger(pulse_ms)

    def advance(self) -> None:
        self.advance_film()

    def advance_film(self) -> None:
        self._say("motor drive advances film by one frame (automatic after shutter closes)")

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        try:
            self.shutter_close()
        except Exception:
            pass
        try:
            if self.display_obj is not None:
                self.display_obj.display_black()
                self.display_obj.close()
        except Exception:
            pass
        try:
            if self.shutter_obj is not None:
                self.shutter_obj.close()
        except Exception:
            pass


# Documented alias: --backend gpio selects the Raspberry Pi backend.
GpioBackend = RPiBackend


class SerialBackend(Backend):
    """Stub for a serial-connected trigger controller. See module docstring."""

    name = "serial"

    def __init__(self, *_, **__):
        raise NotImplementedError(
            "SerialBackend is not implemented yet. Use --dry-run. "
            "Planned protocol: DISP/SHUT/ADV? lines over USB serial.")


BACKENDS = {"dry-run": DryRunBackend, "rpi": RPiBackend, "gpio": RPiBackend, "serial": SerialBackend}


@dataclass
class FrameSpec:
    """One exposure: image path (or None for simulated dry-run frames) and timing."""
    index: int
    path: Path | None
    exposure_ms: int
    label: str = ""
    sha256: str | None = None


class Sequencer:
    def __init__(self, backend: Backend, args, frames: list):
        self.backend = backend
        self.args = args
        self.frames = frames
        self.completed: list[int] = list(getattr(args, "completed_frames", []) or [])
        self.started_at = utc_now()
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
        # On resume, the leader was already advanced in the interrupted run.
        leader_count = 0 if getattr(a, "resume", False) and self.completed else a.leader_frames
        for i in range(leader_count):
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
        for spec in self.frames:
            idx = spec.index
            image = spec.path
            if idx in self.completed:
                self.log("SKIP_FRAME", idx, note="already completed; resume")
                continue
            exposure_ms = spec.exposure_ms
            self.log("LOAD_FRAME", idx, image=str(image) if image else None,
                     exposure_ms=exposure_ms, exposure_s=round(exposure_ms / 1000.0, 6),
                     label=spec.label or None)

            self.log("DISPLAY_BLACK", idx, phase="before shutter open")
            self.backend.display_black()

            self.log("SHUTTER_OPEN", idx, camera_mode="B (Bulb)")
            self.backend.shutter_open()
            self.shutter_held = True

            self.log("MIRROR_SETTLE", idx, mirror_settle_ms=a.mirror_settle_ms)
            self.wait(a.mirror_settle_ms)

            self.log("DISPLAY_FRAME", idx, exposure_ms=exposure_ms,
                     exposure_s=round(exposure_ms / 1000.0, 6))
            self.backend.display(idx, image)
            self.wait(exposure_ms)

            self.log("DISPLAY_BLACK", idx, phase="after exposure", post_blank_ms=a.post_blank_ms)
            self.backend.display_black()
            self.wait(a.post_blank_ms)

            self.log("SHUTTER_CLOSE", idx)
            self.backend.shutter_close()
            self.shutter_held = False
            self.exposed += 1

            last = idx == self.frames[-1].index
            if not last or a.advance_last:
                self.log("ADVANCE", idx, dwell_ms=a.advance_dwell_ms,
                         note="motor drive advances automatically after shutter closes")
                self.backend.advance()
                self.advanced += 1
                self.wait(a.advance_dwell_ms)
            self.mark_completed(idx)

    def run_shutter_timed(self) -> None:
        a = self.args
        total = len(self.frames)
        for spec in self.frames:
            idx = spec.index
            image = spec.path
            if idx in self.completed:
                self.log("SKIP_FRAME", idx, note="already completed; resume")
                continue
            exposure_ms = spec.exposure_ms
            self.log("LOAD_FRAME", idx, image=str(image) if image else None,
                     exposure_ms=exposure_ms, exposure_s=round(exposure_ms / 1000.0, 6),
                     label=spec.label or None)

            self.log("DISPLAY", idx)
            self.backend.display(idx, image)

            self.log("SETTLE", idx, settle_ms=a.settle_ms)
            self.wait(a.settle_ms)

            self.log("EXPOSE", idx, shutter_pulse_ms=a.shutter_pulse_ms,
                     exposure_ms=exposure_ms, exposure_s=round(exposure_ms / 1000.0, 6),
                     bulb=a.bulb)
            if a.bulb:
                self.backend.shutter(exposure_ms, hold=True)
            else:
                self.backend.shutter(a.shutter_pulse_ms)
                self.wait(exposure_ms)
            self.exposed += 1

            last = idx == self.frames[-1].index
            if not last or a.advance_last:
                self.log("ADVANCE", idx, dwell_ms=a.advance_dwell_ms)
                self.backend.advance()
                self.advanced += 1
                self.wait(a.advance_dwell_ms)
            self.mark_completed(idx)


    def mark_completed(self, idx: int) -> None:
        """Record a finished frame and atomically update the checkpoint."""
        if idx not in self.completed:
            self.completed.append(idx)
        path = getattr(self.args, "state_file", None)
        if not path:
            return
        state_path = Path(path)
        state_path.parent.mkdir(parents=True, exist_ok=True)
        record = {
            "project": "OpenFilmText",
            "completed_frames": sorted(self.completed),
            "last_completed_index": max(self.completed) if self.completed else None,
            "started": self.started_at,
            "updated": utc_now(),
            "mode": self.args.mode,
            "manifest": str(self.args.manifest) if getattr(self.args, "manifest", None) else None,
            "frames_total": len(self.frames),
        }
        tmp = state_path.with_name(state_path.name + ".tmp")
        tmp.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, state_path)


def default_exposure_ms(args) -> int:
    if getattr(args, "exposure_s", None) is not None:
        return int(round(args.exposure_s * 1000.0))
    return args.exposure_ms


def _resolve_frame_path(base: Path, file_value: str) -> Path:
    path = Path(file_value)
    if not path.is_absolute():
        path = base / path
    return path


def load_manifest(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"manifest not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"manifest is not valid JSON: {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("frames"), list) or not data["frames"]:
        raise ValueError("manifest must be a JSON object with a non-empty 'frames' list")
    return data


def collect_frames(args) -> list[FrameSpec]:
    fallback_ms = default_exposure_ms(args)
    if getattr(args, "manifest", None):
        manifest_path = Path(args.manifest)
        data = load_manifest(manifest_path)
        args.manifest_data = data
        if args.mode is None and data.get("mode") in ("dark-shroud", "shutter-timed"):
            args.mode = data["mode"]
        base = manifest_path.resolve().parent
        specs: list[FrameSpec] = []
        seen: set[int] = set()
        for i, item in enumerate(data["frames"], start=1):
            if not isinstance(item, dict) or "file" not in item:
                raise ValueError(f"manifest frame {i} must be an object with a 'file' field")
            index = int(item.get("index", i))
            if index in seen:
                raise ValueError(f"duplicate frame index {index} in manifest")
            seen.add(index)
            frame_path = _resolve_frame_path(base, str(item["file"]))
            if not frame_path.is_file():
                raise ValueError(f"manifest frame {index} file not found: {frame_path}")
            expected = item.get("sha256")
            if expected:
                digest = hashlib.sha256(frame_path.read_bytes()).hexdigest()
                # Accept either the PNG file hash or a content hash recorded by the pipeline.
                content_hash = item.get("text_sha256")
                if digest != expected and content_hash != expected and len(str(expected)) == 64:
                    # Pipeline stores the UTF-8 text hash, not the PNG hash. Only verify PNG
                    # hashes when the manifest marks them as file hashes.
                    if item.get("sha256_of") == "file":
                        raise ValueError(f"manifest frame {index} sha256 mismatch for {frame_path}")
            if "exposure_s" in item and item["exposure_s"] is not None:
                try:
                    exposure_s = float(item["exposure_s"])
                except (TypeError, ValueError) as exc:
                    raise ValueError(f"manifest frame {index} has invalid exposure_s") from exc
                if exposure_s < 0:
                    raise ValueError(f"manifest frame {index} exposure_s must be >= 0")
                exposure_ms = int(round(exposure_s * 1000.0))
            else:
                exposure_ms = fallback_ms
            specs.append(FrameSpec(index, frame_path, exposure_ms, str(item.get("label") or ""),
                                   str(expected) if expected else None))
        specs.sort(key=lambda spec: spec.index)
        return specs

    if args.frames_dir:
        d = Path(args.frames_dir)
        if not d.is_dir():
            raise ValueError(f"frames directory not found: {d}")
        files = sorted(p for p in d.iterdir() if p.suffix.lower() == ".png" and p.is_file())
        if not files:
            raise ValueError(f"no PNG frames found in {d}")
        return [FrameSpec(i, path, fallback_ms) for i, path in enumerate(files, start=1)]
    return [FrameSpec(i, None, fallback_ms) for i in range(1, args.count + 1)]


def load_resume_state(args) -> list[int]:
    if not args.resume:
        return []
    if not args.state_file:
        raise ValueError("--resume requires --state-file")
    path = Path(args.state_file)
    if not path.is_file():
        raise ValueError(f"state file not found: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"state file is not valid JSON: {exc}") from exc
    completed = data.get("completed_frames", [])
    if not isinstance(completed, list):
        raise ValueError("state file completed_frames must be a list")
    return [int(x) for x in completed]


def parse_args(argv=None):
    p = argparse.ArgumentParser(
        description="OpenFilmText exposure sequencer (dry-run by default).",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    src = p.add_mutually_exclusive_group()
    src.add_argument("--frames-dir", help="directory with rendered frame PNGs (sorted by name)")
    src.add_argument("--count", type=int, default=1, help="number of frames when no --frames-dir is given")
    src.add_argument("--manifest", help="JSON manifest listing frames, optional per-frame exposure_s, and roll metadata")
    p.add_argument("--mode", choices=["dark-shroud", "shutter-timed"], default=None,
                   help="dark-shroud: Bulb, display-timed exposure with mirror movement in darkness; "
                        "shutter-timed: camera shutter speed controls exposure")
    p.add_argument("--mirror-settle-ms", type=int, default=750,
                   help="dark-shroud: wait after shutter opens for mirror-slap vibration to decay")
    p.add_argument("--post-blank-ms", type=int, default=100,
                   help="dark-shroud: safety margin with display black before shutter closes")
    p.add_argument("--backend", choices=sorted(BACKENDS), default="dry-run",
                   help="hardware backend; 'gpio' is an alias of 'rpi'")
    p.add_argument("--gpio-pin", type=int, default=17,
                   help="BCM GPIO pin driving the optocoupler LED (default 17 = physical pin 11)")
    p.add_argument("--gpio-active-low", action="store_true",
                   help="assert the optocoupler LED by driving the GPIO low")
    p.add_argument("--display-driver", choices=["fbdev", "pygame"], default="fbdev",
                   help="rpi display driver: direct framebuffer or fullscreen pygame")
    p.add_argument("--fb-device", default="/dev/fb0", help="framebuffer device for --display-driver fbdev")
    p.add_argument("--dry-run", action="store_true", help="force the dry-run backend (default behaviour)")
    p.add_argument("--settle-ms", type=int, default=300, help="delay after display before exposure")
    p.add_argument("--shutter-pulse-ms", type=int, default=100, help="shutter contact closure time")
    p.add_argument("--exposure-ms", type=int, default=1000,
                   help="dark-shroud: time the frame is displayed (software-timed exposure); "
                        "shutter-timed: time to wait for the exposure to finish (or bulb hold with --bulb)")
    p.add_argument("--exposure-s", type=float, default=None,
                   help="exposure in seconds; overrides --exposure-ms and is the fallback when a manifest frame has no exposure_s")
    p.add_argument("--state-file", help="JSON checkpoint written atomically after every completed frame")
    p.add_argument("--resume", action="store_true",
                   help="skip frames already recorded in --state-file and continue")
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
    if args.exposure_s is not None and args.exposure_s < 0:
        print("error: --exposure-s must be >= 0", file=sys.stderr)
        return 2
    if args.resume and not args.state_file:
        print("error: --resume requires --state-file", file=sys.stderr)
        return 2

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
        args.completed_frames = load_resume_state(args)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.mode is None:
        args.mode = "dark-shroud"

    needed = len(frames) + args.leader_frames
    if needed > args.max_frames:
        print(f"error: {len(frames)} frames + {args.leader_frames} leader frames = {needed} exceeds "
              f"--max-frames {args.max_frames} (end-of-roll protection)", file=sys.stderr)
        return 3

    try:
        if args.backend in ("rpi", "gpio"):
            backend = RPiBackend(
                gpio_pin=args.gpio_pin,
                gpio_active_low=args.gpio_active_low,
                display_driver=args.display_driver,
                fb_device=args.fb_device,
                verbose=not args.quiet,
                display_kwargs=getattr(args, "display_kwargs", None),
                display=getattr(args, "display", None),
                shutter=getattr(args, "shutter", None),
            )
            if args.backend == "gpio":
                backend.name = "gpio"
        else:
            backend = BACKENDS[args.backend]()
    except NotImplementedError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 4
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    started = utc_now()
    seq = Sequencer(backend, args, frames)
    status = "ERROR"
    error = None
    previous_term = signal.getsignal(signal.SIGTERM)
    previous_int = signal.getsignal(signal.SIGINT)

    def _abort(signum, _frame):
        raise KeyboardInterrupt(f"signal {signum}")

    signal.signal(signal.SIGTERM, _abort)
    signal.signal(signal.SIGINT, _abort)
    try:
        status = seq.run()
    except KeyboardInterrupt:
        status = "ABORTED"
        error = "interrupted by user"
    except Exception as exc:  # log unexpected backend failures
        status = "ERROR"
        error = f"{type(exc).__name__}: {exc}"
    finally:
        signal.signal(signal.SIGTERM, previous_term)
        signal.signal(signal.SIGINT, previous_int)
        if status != "COMPLETE" or getattr(seq, "shutter_held", False):
            # Never leave the shutter open (and the display lit) after an abort or error.
            try:
                backend.display_black()
                backend.shutter_close()
                seq.shutter_held = False
                if status != "COMPLETE":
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
            "frames": [str(f.path) if getattr(f, "path", None) else None for f in frames],
            "frame_exposures": [
                {"index": f.index, "exposure_ms": f.exposure_ms,
                 "exposure_s": round(f.exposure_ms / 1000.0, 6),
                 "label": f.label or None}
                for f in frames
            ],
            "completed_frames": sorted(getattr(seq, "completed", []) or []),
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
