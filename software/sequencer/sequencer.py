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
    shutter closes, so advance() only records that step; leader frames
    (--leader-frames) are advanced by firing the shutter with the display
    black. Waits run in real time (--time-scale defaults to 1.0 on this
    backend; 0 is refused because it would expose every frame for 0 ms).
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
Copyright (c) 2026 Vladimir Rumanko / BLUEGEM
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import os
import re
import signal
import sys
import time
from dataclasses import dataclass
from pathlib import Path

STATES = ("IDLE", "LOAD_FRAME", "DISPLAY", "SETTLE", "EXPOSE", "ADVANCE", "COMPLETE")
DARK_SHROUD_STATES = ("IDLE", "LOAD_FRAME", "DISPLAY_BLACK", "SHUTTER_OPEN", "MIRROR_SETTLE",
                      "DISPLAY_FRAME", "DISPLAY_BLACK", "SHUTTER_CLOSE", "ADVANCE", "COMPLETE")
HARDWARE_BACKENDS = ("rpi", "gpio")
STATE_VERSION = 2
EXPECTED_FRAME_SIZE = (1920, 1080)


def parse_frame_list(text: str) -> set[int]:
    """Parse '3,5-7' into {3, 5, 6, 7}; raise ValueError on anything else."""
    wanted: set[int] = set()
    for part in str(text).split(","):
        part = part.strip()
        if not part:
            continue
        m = re.fullmatch(r"(\d+)(?:-(\d+))?", part)
        if not m:
            raise ValueError(f"expected frame numbers like '3,5-7', got {part!r}")
        lo = int(m.group(1))
        hi = int(m.group(2)) if m.group(2) else lo
        if lo < 1 or hi < lo:
            raise ValueError(f"invalid frame range {part!r}")
        wanted.update(range(lo, hi + 1))
    if not wanted:
        raise ValueError("no frame numbers given")
    return wanted


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="milliseconds")


def _silence(name: str) -> None:
    """Send further output of sys.<name> to /dev/null after the terminal went away."""
    try:
        devnull = open(os.devnull, "w", encoding="utf-8")
    except OSError:
        return
    old = getattr(sys, name, None)
    setattr(sys, name, devnull)
    try:
        # Point the old descriptor at /dev/null too, so the interpreter's final
        # flush cannot fail (that would turn the exit status into 120).
        os.dup2(devnull.fileno(), old.fileno())
    except (AttributeError, OSError, ValueError):
        pass


def _print(*args, file=None, **kw) -> None:
    """print() that never fails: a closed terminal (dropped SSH session, closed
    window) must not stop the cleanup, the state checkpoint or the run log."""
    name = "stderr" if file is not None and file is sys.stderr else "stdout"
    stream = sys.stdout if file is None else file
    try:
        print(*args, file=stream, flush=True, **kw)
    except (BrokenPipeError, OSError, ValueError):
        _silence(name)


def is_dry_run_state(data: dict) -> bool:
    """True if a state file records simulated (dry-run) progress only."""
    return isinstance(data, dict) and (data.get("is_dry_run") is True or data.get("backend") == "dry-run")


def format_frames(indices) -> str:
    """Compact frame list: [3, 4, 5, 9] -> '3-5, 9'."""
    nums = sorted(set(indices))
    parts: list[str] = []
    i = 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        parts.append(str(nums[i]) if i == j else f"{nums[i]}-{nums[j]}")
        i = j + 1
    return ", ".join(parts)


class Backend:
    name = "base"

    def setup(self) -> None:
        pass

    def check_frame_size(self, size: tuple[int, int]) -> str | None:
        """Return an error message if frames of this size cannot be shown 1:1."""
        return None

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
            _print(f"    [dry-run] {msg}")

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
            # Shutter first: the release contact is driven to its safe state
            # before anything else touches the hardware.
            if self.shutter_obj is None:
                self.shutter_obj = RPiGPIOShutter(pin=gpio_pin, active_low=gpio_active_low)
            if self.display_obj is None:
                self.display_obj = RPiDisplay(display_driver, fb_device, **(display_kwargs or {}))
        except (DisplayError, GPIOError) as exc:
            self.close()
            raise RuntimeError(str(exc)) from exc
        except Exception:
            self.close()
            raise

    def _say(self, msg: str) -> None:
        if self.verbose:
            _print(f"    [rpi] {msg}")

    def setup(self) -> None:
        self.shutter_close()
        self.display_black()

    def check_frame_size(self, size: tuple[int, int]) -> str | None:
        disp = self.display_obj
        if disp is None:
            return None
        want = getattr(disp, "logical_size", None) or (getattr(disp, "width", None),
                                                        getattr(disp, "height", None))
        if None in want:
            return None
        if tuple(size) != tuple(want):
            return (f"frames are {size[0]}x{size[1]} px but the display shows {want[0]}x{want[1]} px "
                    "1:1; re-render the frames for this display or fix the display mode "
                    "(see software/sequencer/rpi_config_waveshare16103.txt)")
        return None

    def display(self, frame_index: int, image: Path | None) -> None:
        if image is None:
            raise RuntimeError("--backend rpi needs --frames-dir or --manifest with rendered PNG frames")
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
        # Release the contact before anything else can fail.
        try:
            self.shutter_close()
        except Exception:
            pass
        try:
            if self.display_obj is not None:
                self.display_obj.display_black()
        except Exception:
            pass
        try:
            if self.shutter_obj is not None:
                self.shutter_obj.close()
        except Exception:
            pass
        try:
            if self.display_obj is not None:
                self.display_obj.close()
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
    kind: str = ""
    content_hash: str | None = None  # stable content identity used for resume checks


class Sequencer:
    def __init__(self, backend: Backend, args, frames: list):
        self.backend = backend
        self.args = args
        self.frames = frames
        prior = getattr(args, "resume_state", None) or {}
        self.completed: list[int] = list(prior.get("completed_frames", []))
        self.releases: int = int(prior.get("shutter_releases", 0))
        self.leader_released: int = int(prior.get("leader_released", 0))
        self.started_at = prior.get("started") or utc_now()
        self.state = "IDLE"
        self.events: list[dict] = []
        self.exposed = 0
        self.advanced = 0
        self.shutter_held = False
        self.in_progress: int | None = None
        # Frames left unshot because the roll has no film left for them (resume
        # of an interrupted full roll, see main()).
        self.deferred: set[int] = set(getattr(args, "deferred_frames", None) or ())
        to_shoot = [f.index for f in frames if f.index not in self.deferred]
        self.last_index = max(to_shoot) if to_shoot else None

    def log(self, state: str, frame: int | None = None, **extra) -> None:
        self.state = state
        ev = {"time": utc_now(), "state": state, "frame": frame}
        ev.update(extra)
        self.events.append(ev)
        if not self.args.quiet:
            label = f" frame {frame}" if frame is not None else ""
            more = " ".join(f"{k}={v}" for k, v in extra.items())
            _print(f"[{state}]{label} {more}".rstrip())

    def wait(self, ms: int) -> None:
        if ms > 0 and self.args.time_scale > 0:
            time.sleep(ms / 1000.0 * self.args.time_scale)

    # -- film accounting -------------------------------------------------
    def _release(self, frame: int | None) -> None:
        """Account for one shutter release (one film frame) *before* it happens."""
        if self.releases >= self.args.max_frames:
            raise RuntimeError(f"end-of-roll protection: {self.releases} shutter releases already "
                               f"used of --max-frames {self.args.max_frames}")
        self.releases += 1
        self.in_progress = frame
        self.save_state()

    def run(self) -> str:
        a = self.args
        self.save_state()  # a checkpoint exists even if the run aborts before frame 1
        self.backend.setup()
        self.log("IDLE", backend=self.backend.name, frames=len(self.frames),
                 leader_frames=a.leader_frames, max_frames=a.max_frames,
                 shutter_releases=self.releases, time_scale=a.time_scale)

        # Leader: fire the shutter with the display black so the motor drive
        # winds past the fogged leader. Leader frames already fired in an
        # interrupted run are not fired again.
        self.backend.display_black()
        while self.leader_released < a.leader_frames:
            n = self.leader_released + 1
            self.log("LEADER", None, leader=n, note="display black; shutter fired to advance film")
            self._release(None)
            self.backend.shutter(a.shutter_pulse_ms)
            self.leader_released = n
            self.in_progress = None
            self.save_state()
            self.log("ADVANCE", None, leader=n, dwell_ms=a.advance_dwell_ms)
            self.backend.advance()
            self.advanced += 1
            self.wait(a.advance_dwell_ms)

        if a.mode == "dark-shroud":
            self.run_dark_shroud()
        else:
            self.run_shutter_timed()

        self.log("COMPLETE", None, exposed=self.exposed, advanced=self.advanced,
                 shutter_releases=self.releases)
        return "COMPLETE"

    def _advance_after(self, idx: int, **extra) -> None:
        a = self.args
        last = idx == self.last_index
        if not last or a.advance_last:
            self.log("ADVANCE", idx, dwell_ms=a.advance_dwell_ms, **extra)
            self.backend.advance()
            self.advanced += 1
            self.wait(a.advance_dwell_ms)

    def run_dark_shroud(self) -> None:
        """Bulb / display-timed exposure; mirror and shutter move in darkness."""
        a = self.args
        for spec in self.frames:
            idx = spec.index
            image = spec.path
            if idx in self.completed:
                self.log("SKIP_FRAME", idx, note="already completed; resume")
                continue
            if idx in self.deferred:
                self.log("NOT_SHOT", idx, note="no film left within --max-frames")
                continue
            exposure_ms = spec.exposure_ms
            self.log("LOAD_FRAME", idx, image=str(image) if image else None,
                     exposure_ms=exposure_ms, exposure_s=round(exposure_ms / 1000.0, 6),
                     label=spec.label or None)

            self.log("DISPLAY_BLACK", idx, phase="before shutter open")
            self.backend.display_black()

            self.log("SHUTTER_OPEN", idx, camera_mode="B (Bulb)")
            self._release(idx)
            self.shutter_held = True
            self.backend.shutter_open()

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
            # The frame is on film now: record it before the advance wait so an
            # abort during the advance does not re-shoot a good frame.
            self.mark_completed(idx)
            self._advance_after(idx, note="motor drive advances automatically after shutter closes")

    def run_shutter_timed(self) -> None:
        a = self.args
        for spec in self.frames:
            idx = spec.index
            image = spec.path
            if idx in self.completed:
                self.log("SKIP_FRAME", idx, note="already completed; resume")
                continue
            if idx in self.deferred:
                self.log("NOT_SHOT", idx, note="no film left within --max-frames")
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
            self._release(idx)
            if a.bulb:
                self.shutter_held = True
                self.backend.shutter(exposure_ms, hold=True)
                self.shutter_held = False
            else:
                self.backend.shutter(a.shutter_pulse_ms)
                self.wait(exposure_ms)
            self.exposed += 1
            self.backend.display_black()
            self.mark_completed(idx)
            self._advance_after(idx)

    def mark_completed(self, idx: int) -> None:
        """Record a finished frame and atomically update the checkpoint."""
        if idx not in self.completed:
            self.completed.append(idx)
        self.in_progress = None
        self.save_state()

    def save_state(self) -> None:
        path = getattr(self.args, "state_file", None)
        if not path:
            return
        state_path = Path(path)
        state_path.parent.mkdir(parents=True, exist_ok=True)
        record = {
            "project": "OpenFilmText",
            "state_version": STATE_VERSION,
            "content_fingerprint": getattr(self.args, "fingerprint", None),
            "completed_frames": sorted(self.completed),
            "last_completed_index": max(self.completed) if self.completed else None,
            "shutter_releases": self.releases,
            "leader_frames": self.args.leader_frames,
            "leader_released": self.leader_released,
            "frame_in_progress": self.in_progress,
            "max_frames": self.args.max_frames,
            "started": self.started_at,
            "updated": utc_now(),
            "backend": self.backend.name,
            "is_dry_run": self.backend.name == "dry-run",
            "unshot_frames": sorted(self.deferred),
            # Every frame of this run that is not on film yet (deferred, the one
            # being exposed when a run is interrupted, and the ones after it).
            # Unlike unshot_frames this is always complete.
            "remaining_frames": sorted(f.index for f in self.frames if f.index not in set(self.completed)),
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


def _file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_manifest(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, IsADirectoryError) as exc:
        raise ValueError(f"manifest not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"manifest is not valid JSON: {exc}") from exc
    except (OSError, UnicodeDecodeError) as exc:
        raise ValueError(f"cannot read manifest {path}: {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("frames"), list) or not data["frames"]:
        raise ValueError("manifest must be a JSON object with a non-empty 'frames' list")
    return data


def _parse_exposure_s(value, where: str) -> int:
    if isinstance(value, bool):
        raise ValueError(f"{where} has invalid exposure_s")
    try:
        exposure_s = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{where} has invalid exposure_s") from exc
    if not math.isfinite(exposure_s) or exposure_s < 0:
        raise ValueError(f"{where} exposure_s must be a finite number >= 0")
    if exposure_s > 24 * 3600:
        raise ValueError(f"{where} exposure_s {exposure_s} is longer than 24 h")
    return int(round(exposure_s * 1000.0))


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
            if not isinstance(item, dict) or not isinstance(item.get("file"), str) or not item["file"]:
                raise ValueError(f"manifest frame {i} must be an object with a non-empty 'file' string")
            raw_index = item.get("index", i)
            if isinstance(raw_index, bool) or not isinstance(raw_index, int) or raw_index < 1:
                raise ValueError(f"manifest frame {i} has an invalid index {raw_index!r} "
                                 "(expected an integer >= 1)")
            index = raw_index
            if index in seen:
                raise ValueError(f"duplicate frame index {index} in manifest")
            seen.add(index)
            frame_path = _resolve_frame_path(base, item["file"])
            if not frame_path.is_file():
                raise ValueError(f"manifest frame {index} file not found: {frame_path}")
            expected = item.get("sha256")
            file_hash = None
            if expected and item.get("sha256_of") == "file":
                file_hash = _file_sha256(frame_path)
                if file_hash != str(expected).lower():
                    raise ValueError(f"manifest frame {index} sha256 mismatch for {frame_path}: "
                                     "the PNG changed since it was rendered")
            if item.get("exposure_s") is not None:
                exposure_ms = _parse_exposure_s(item["exposure_s"], f"manifest frame {index}")
            else:
                exposure_ms = fallback_ms
            kind = str(item.get("kind") or "")
            if item.get("text_sha256"):
                content_hash = "text:" + str(item["text_sha256"]).lower()
            elif kind == "cover":
                content_hash = None  # the cover carries a render timestamp
            else:
                content_hash = "file:" + (file_hash or _file_sha256(frame_path))
            specs.append(FrameSpec(index, frame_path, exposure_ms, str(item.get("label") or ""),
                                   str(expected) if expected else None, kind, content_hash))
        specs.sort(key=lambda spec: spec.index)
        return specs

    if args.frames_dir:
        d = Path(args.frames_dir)
        if not d.is_dir():
            raise ValueError(f"frames directory not found: {d}")
        files = sorted(p for p in d.iterdir() if p.suffix.lower() == ".png" and p.is_file())
        if not files:
            raise ValueError(f"no PNG frames found in {d}")
        return [FrameSpec(i, path, fallback_ms, content_hash="file:" + _file_sha256(path))
                for i, path in enumerate(files, start=1)]
    return [FrameSpec(i, None, fallback_ms) for i in range(1, args.count + 1)]


def content_fingerprint(frames: list[FrameSpec], mode: str, manifest: dict | None = None) -> str:
    """Stable identity of what a run puts on film.

    Covers frame order, content, exposure and mode, plus the archive hash and
    roll number of pipeline manifests. The cover frame's PNG (which carries a
    render timestamp) is excluded, so re-rendering the same archive gives the
    same fingerprint while different content never does.
    """
    manifest = manifest or {}
    record = {
        "mode": mode,
        "archive_sha256": manifest.get("archive_sha256"),
        "roll_number": manifest.get("roll_number"),
        "kind": manifest.get("kind"),
        "frames": [[f.index, f.path.name if f.path else None, f.exposure_ms, f.kind, f.content_hash]
                   for f in frames],
    }
    return hashlib.sha256(json.dumps(record, sort_keys=True).encode("utf-8")).hexdigest()


def manifest_fingerprint(manifest_path: str | Path, mode: str | None = None) -> str:
    """Content fingerprint of a manifest, as stored in the sequencer state file."""
    ns = argparse.Namespace(manifest=str(manifest_path), mode=mode, exposure_s=None,
                            exposure_ms=1000, frames_dir=None, count=1)
    frames = collect_frames(ns)
    return content_fingerprint(frames, ns.mode or "dark-shroud", getattr(ns, "manifest_data", None))


def read_state(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"state file is not valid JSON: {exc}") from exc
    except (OSError, UnicodeDecodeError) as exc:
        raise ValueError(f"cannot read state file {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError("state file must contain a JSON object")
    return data


def load_resume_state(args) -> dict:
    """Validate the checkpoint for --resume, or refuse to overwrite one without it."""
    if not args.state_file:
        if args.resume:
            raise ValueError("--resume requires --state-file")
        return {}
    path = Path(args.state_file)
    backend = getattr(args, "backend", "dry-run")
    hardware = backend in HARDWARE_BACKENDS
    if path.is_file():
        try:
            empty = path.stat().st_size == 0
        except OSError:
            empty = False
        if empty:
            # Left by a failed start of an older version: holds no progress.
            return {}
        try:
            existing = read_state(path)
        except ValueError:
            existing = None
        if existing is not None and hardware and is_dry_run_state(existing):
            # A dry run never put anything on film: it must neither block a
            # real run nor make --resume skip frames that were never shot.
            if not args.quiet:
                _print(f"note: {path} holds dry-run progress only (nothing was shot); "
                       f"ignoring it and replacing it with this --backend {backend} run", file=sys.stderr)
            args.replaced_dry_run_state = True
            return {}
        if (existing is not None and not hardware and not is_dry_run_state(existing)
                and existing.get("backend") in HARDWARE_BACKENDS and not getattr(args, "new_state", False)):
            raise ValueError(
                f"state file {path} records real --backend {existing.get('backend')} progress "
                f"({existing.get('shutter_releases', 0)} shutter release(s)); a dry run must not change it. "
                "Use another --state-file for the dry run")
    if not args.resume:
        if path.is_file() and not getattr(args, "new_state", False):
            try:
                prior = read_state(path)
            except ValueError:
                prior = {}
            used = prior.get("shutter_releases") or len(prior.get("completed_frames") or [])
            raise ValueError(
                f"state file {path} already exists ({used} frame(s) recorded). "
                "Use --resume to continue that roll, or --new-state to discard it and start a new roll.")
        return {}
    if not path.is_file():
        raise ValueError(f"state file not found: {path}")
    data = read_state(path)
    stored = data.get("content_fingerprint")
    if not stored:
        raise ValueError("state file has no content fingerprint (written by an older version); "
                         "cannot prove it belongs to these frames. Check the roll by hand and "
                         "start again with --new-state")
    if stored != args.fingerprint:
        raise ValueError("state file belongs to different frames or settings (content fingerprint "
                         "mismatch); these frames were never shot. Refusing to resume")
    completed = data.get("completed_frames", [])
    if not isinstance(completed, list) or not all(isinstance(x, int) and not isinstance(x, bool)
                                                  for x in completed):
        raise ValueError("state file completed_frames must be a list of integers")
    for key in ("shutter_releases", "leader_released"):
        value = data.get(key, 0)
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValueError(f"state file {key} must be an integer >= 0")
    return data


def parse_args(argv=None):
    p = argparse.ArgumentParser(
        description="OpenFilmText exposure sequencer (dry-run by default).",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    src = p.add_mutually_exclusive_group()
    src.add_argument("--frames-dir", help="directory with rendered frame PNGs (sorted by name)")
    src.add_argument("--count", type=int, default=1, help="number of simulated frames when no --frames-dir is given (dry-run)")
    src.add_argument("--manifest", help="JSON manifest listing frames, optional per-frame exposure_s, and roll metadata")
    p.add_argument("--mode", choices=["dark-shroud", "shutter-timed"], default=None,
                   help="dark-shroud: Bulb, display-timed exposure with mirror movement in darkness; "
                        "shutter-timed: camera shutter speed controls exposure (default: manifest mode or dark-shroud)")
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
    p.add_argument("--fb-rotate", choices=["auto", "0", "90", "180", "270"], default="auto",
                   help="fbdev: rotate frames clockwise before writing them; 'auto' rotates 90 when the "
                        "framebuffer is portrait (1080x1920) and the frames are landscape")
    p.add_argument("--dry-run", action="store_true", help="force the dry-run backend (default behaviour)")
    p.add_argument("--settle-ms", type=int, default=300, help="delay after display before exposure")
    p.add_argument("--shutter-pulse-ms", type=int, default=100,
                   help="shutter contact closure time (shutter-timed frames and leader frames)")
    p.add_argument("--exposure-ms", type=int, default=1000,
                   help="dark-shroud: time the frame is displayed (software-timed exposure); "
                        "shutter-timed: time to wait for the exposure to finish (or bulb hold with --bulb)")
    p.add_argument("--exposure-s", type=float, default=None,
                   help="exposure in seconds; overrides --exposure-ms and is the fallback when a manifest frame has no exposure_s")
    p.add_argument("--state-file", help="JSON checkpoint written atomically at start, at every shutter "
                                        "release and after every completed frame")
    p.add_argument("--resume", action="store_true",
                   help="continue the roll recorded in --state-file (same frames only)")
    p.add_argument("--new-state", action="store_true",
                   help="discard an existing --state-file and start a new roll")
    p.add_argument("--start-frame", type=int, default=None,
                   help="shoot only frames with this index or higher (e.g. the frames left over on a "
                        "full roll, on a fresh roll of film with --new-state and a new --state-file)")
    p.add_argument("--frames", default=None, metavar="LIST",
                   help="shoot only these frame indices, e.g. '3,5-7' (leftover frames that are not one "
                        "run to the end of the manifest); cannot be combined with --start-frame")
    p.add_argument("--advance-dwell-ms", type=int, default=1000, help="time to wait for motor advance")
    p.add_argument("--max-frames", type=int, default=36,
                   help="roll capacity in shutter releases (leader + frames, including frames "
                        "re-shot after an abort); refuse runs that would exceed it")
    p.add_argument("--leader-frames", type=int, default=0,
                   help="fire the shutter this many times with the display black before the first "
                        "exposure, so the motor drive winds past the fogged leader")
    p.add_argument("--advance-last", action="store_true", help="also wait for an advance after the last exposed frame")
    p.add_argument("--bulb", action="store_true",
                   help="shutter-timed only: hold the shutter contact closed for --exposure-ms")
    p.add_argument("--time-scale", type=float, default=None,
                   help="multiply all waits by this factor (default: 1.0 on rpi/gpio, 0 = no waiting on "
                        "dry-run; 0 is refused on hardware)")
    p.add_argument("--log", help="write a JSON run log to this file")
    p.add_argument("--quiet", action="store_true", help="suppress state output")
    return p.parse_args(argv)


def _check_writable(path: Path) -> str | None:
    """Return an error message if a file cannot be created/written at path."""
    try:
        if path.is_dir():
            return f"{path} is a directory"
        existed = path.exists()
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8"):
            pass
        if not existed:
            # Only a write test: a failed start must not leave an empty file
            # that blocks the next start.
            path.unlink()
    except OSError as exc:
        return f"cannot write {path}: {exc}"
    return None


def preflight_frames(frames: list[FrameSpec], backend_name: str) -> tuple[int, int] | None:
    """Open every frame before any hardware moves. Returns the common size."""
    with_path = [f for f in frames if f.path is not None]
    if backend_name in HARDWARE_BACKENDS and len(with_path) != len(frames):
        raise ValueError(f"--backend {backend_name} needs rendered PNG frames: use --manifest or --frames-dir")
    if not with_path:
        return None
    try:
        from PIL import Image
    except ImportError:
        if backend_name in HARDWARE_BACKENDS:
            raise ValueError("Pillow is required: pip install -r software/requirements.txt")
        return None
    sizes: dict[tuple[int, int], list[int]] = {}
    for spec in with_path:
        try:
            with Image.open(spec.path) as im:
                im.verify()
            with Image.open(spec.path) as im:
                sizes.setdefault(tuple(im.size), []).append(spec.index)
        except Exception as exc:
            raise ValueError(f"frame {spec.index} ({spec.path}) is not a readable image: {exc}") from exc
    if len(sizes) > 1:
        desc = ", ".join(f"{w}x{h} (frames {', '.join(map(str, idx[:5]))}{'...' if len(idx) > 5 else ''})"
                         for (w, h), idx in sizes.items())
        raise ValueError(f"frames have different sizes: {desc}")
    return next(iter(sizes))


def main(argv=None) -> int:
    args = parse_args(argv)
    if args.dry_run:
        args.backend = "dry-run"
    hardware = args.backend in HARDWARE_BACKENDS
    if args.exposure_s is not None and (not math.isfinite(args.exposure_s) or args.exposure_s < 0):
        _print("error: --exposure-s must be a finite number >= 0", file=sys.stderr)
        return 2
    if args.resume and not args.state_file:
        _print("error: --resume requires --state-file", file=sys.stderr)
        return 2
    if args.resume and args.new_state:
        _print("error: --resume and --new-state cannot be combined", file=sys.stderr)
        return 2
    for name in ("settle_ms", "shutter_pulse_ms", "exposure_ms", "advance_dwell_ms", "leader_frames",
                 "mirror_settle_ms", "post_blank_ms"):
        if getattr(args, name) < 0:
            _print(f"error: --{name.replace('_', '-')} must be >= 0", file=sys.stderr)
            return 2
    if args.max_frames < 1 or args.count < 1:
        _print("error: --max-frames and --count must be >= 1", file=sys.stderr)
        return 2
    if args.time_scale is None:
        args.time_scale = 1.0 if hardware else 0.0
    if not math.isfinite(args.time_scale) or args.time_scale < 0:
        _print("error: --time-scale must be a finite number >= 0", file=sys.stderr)
        return 2
    if hardware and args.time_scale == 0:
        _print("error: --time-scale 0 skips every wait, so each frame would be exposed for 0 ms on real "
              "hardware; omit --time-scale (real time, 1.0) on --backend rpi/gpio", file=sys.stderr)
        return 2
    if hardware and args.time_scale != 1.0 and not args.quiet:
        _print(f"warning: --time-scale {args.time_scale} scales every exposure and wait on real hardware",
              file=sys.stderr)

    try:
        frames = collect_frames(args)
    except ValueError as exc:
        _print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.frames is not None:
        if args.start_frame is not None:
            _print("error: --frames and --start-frame cannot be combined", file=sys.stderr)
            return 2
        try:
            wanted = parse_frame_list(args.frames)
        except ValueError as exc:
            _print(f"error: --frames: {exc}", file=sys.stderr)
            return 2
        unknown = sorted(wanted - {f.index for f in frames})
        if unknown:
            _print(f"error: --frames: frame(s) {format_frames(unknown)} not in the frame list",
                   file=sys.stderr)
            return 2
        frames = [f for f in frames if f.index in wanted]
    if args.start_frame is not None:
        last = max((f.index for f in frames), default=0)
        if args.start_frame < 1 or args.start_frame > last:
            _print(f"error: --start-frame must be between 1 and {last}", file=sys.stderr)
            return 2
        frames = [f for f in frames if f.index >= args.start_frame]
    if args.mode is None:
        args.mode = "dark-shroud"
    if args.mode == "dark-shroud" and args.bulb:
        _print("error: --bulb applies only to --mode shutter-timed; dark-shroud always uses Bulb",
              file=sys.stderr)
        return 2
    if hardware:
        zero = [f.index for f in frames if f.exposure_ms <= 0]
        if zero:
            _print(f"error: exposure must be > 0 ms on --backend {args.backend} (frame(s) "
                   f"{format_frames(zero)}); a 0 s exposure only flashes the frame for about 1 ms. "
                   "Set --exposure-s/--exposure-ms or the manifest exposure_s", file=sys.stderr)
            return 2
    args.fingerprint = content_fingerprint(frames, args.mode, getattr(args, "manifest_data", None))
    try:
        args.resume_state = load_resume_state(args)
        frame_size = preflight_frames(frames, args.backend)
    except ValueError as exc:
        _print(f"error: {exc}", file=sys.stderr)
        return 2
    for label, value in (("--log", args.log), ("--state-file", args.state_file)):
        if value:
            problem = _check_writable(Path(value))
            if problem:
                _print(f"error: {label}: {problem}", file=sys.stderr)
                return 2

    # End-of-roll protection counts shutter releases, including leader frames
    # and frames that were released but not completed before an abort.
    prior = args.resume_state
    completed = set(prior.get("completed_frames", []))
    used = int(prior.get("shutter_releases", 0))
    leader_left = max(0, args.leader_frames - int(prior.get("leader_released", 0)))
    remaining = sum(1 for f in frames if f.index not in completed)
    needed = used + leader_left + remaining
    args.deferred_frames = []
    if needed > args.max_frames:
        detail = f"{used} release(s) already used + " if used else ""
        summary = (f"{detail}{leader_left} leader frame(s) + {remaining} frame(s) = {needed} shutter "
                   f"releases exceeds --max-frames {args.max_frames} (end-of-roll protection)")
        available = args.max_frames - used - leader_left
        pending = [f.index for f in frames if f.index not in completed]
        if args.resume and prior and available > 0:
            # Resuming an interrupted roll: the frame that was being exposed
            # used up one release, so the tail no longer fits. Shoot what fits
            # and report the rest instead of shooting nothing.
            args.deferred_frames = pending[available:]
            _print(f"warning: {summary}. Shooting the {available} frame(s) that still fit "
                   f"({format_frames(pending[:available])}); frame(s) "
                   f"{format_frames(args.deferred_frames)} will NOT be shot on this roll. "
                   "Raise --max-frames only if the film really has room left", file=sys.stderr)
        else:
            if args.resume and prior:
                hint = (f"the roll is full; frame(s) {format_frames(pending)} were never shot. "
                        "Shoot them on a new roll, or raise --max-frames only if the film really has room")
            else:
                hint = ("options: split the frames over more rolls (archive_pipeline.py --frames-per-roll), "
                        "use fewer --leader-frames, or raise --max-frames only if the film really holds more "
                        "exposures. Note: a roll filled to --max-frames has no spare release, so an "
                        "interrupted exposure later leaves the last frame(s) unshot")
            _print(f"error: {summary}; {hint}", file=sys.stderr)
            return 3

    try:
        if hardware:
            display_kwargs = dict(getattr(args, "display_kwargs", None) or {})
            if args.display_driver == "fbdev":
                display_kwargs.setdefault("rotate", args.fb_rotate)
                if frame_size:
                    display_kwargs.setdefault("frame_size", frame_size)
            backend = RPiBackend(
                gpio_pin=args.gpio_pin,
                gpio_active_low=args.gpio_active_low,
                display_driver=args.display_driver,
                fb_device=args.fb_device,
                verbose=not args.quiet,
                display_kwargs=display_kwargs,
                display=getattr(args, "display", None),
                shutter=getattr(args, "shutter", None),
            )
            if args.backend == "gpio":
                backend.name = "gpio"
        elif args.backend == "dry-run":
            backend = DryRunBackend(verbose=not args.quiet)
        else:
            backend = BACKENDS[args.backend]()
    except NotImplementedError as exc:
        _print(f"error: {exc}", file=sys.stderr)
        return 4
    except Exception as exc:
        _print(f"error: {exc}", file=sys.stderr)
        return 1

    if frame_size:
        problem = backend.check_frame_size(frame_size)
        if problem is None and not hardware and tuple(frame_size) != EXPECTED_FRAME_SIZE and not args.quiet:
            _print(f"warning: frames are {frame_size[0]}x{frame_size[1]} px; the Waveshare 16103 shows "
                  f"{EXPECTED_FRAME_SIZE[0]}x{EXPECTED_FRAME_SIZE[1]} px", file=sys.stderr)
        if problem:
            backend.close()
            _print(f"error: {problem}", file=sys.stderr)
            return 2

    started = utc_now()
    seq = Sequencer(backend, args, frames)
    status = "ERROR"
    error = None
    handled = [s for s in (getattr(signal, "SIGTERM", None), getattr(signal, "SIGINT", None),
                           getattr(signal, "SIGHUP", None)) if s is not None]
    previous = {s: signal.getsignal(s) for s in handled}
    aborting = {"flag": False}

    def _abort(signum, _frame):
        # SIGINT (Ctrl+C), SIGTERM and SIGHUP (dropped SSH session) all abort
        # cleanly. A second signal while aborting is ignored so it cannot
        # interrupt the shutter release.
        if aborting["flag"]:
            return
        aborting["flag"] = True
        raise KeyboardInterrupt(f"signal {signum}")

    sighup = getattr(signal, "SIGHUP", None)
    if sighup is not None and previous.get(sighup) == signal.SIG_IGN:
        # Started under nohup: keep ignoring SIGHUP so a dropped SSH session
        # does not abort the roll.
        handled.remove(sighup)
        previous.pop(sighup)
    for s in handled:
        signal.signal(s, _abort)
    try:
        status = seq.run()
        if status == "COMPLETE" and seq.deferred:
            status = "END_OF_ROLL"
    except KeyboardInterrupt as exc:
        status = "ABORTED"
        error = f"interrupted ({exc})" if str(exc) else "interrupted by user"
    except Exception as exc:  # log unexpected backend failures
        status = "ERROR"
        error = f"{type(exc).__name__}: {exc}"
    finally:
        aborting["flag"] = True
        for s in handled:
            try:
                signal.signal(s, signal.SIG_IGN)
            except (OSError, ValueError):
                pass
        try:
            if status not in ("COMPLETE", "END_OF_ROLL") or getattr(seq, "shutter_held", False):
                # Never leave the shutter open (or the display lit) after an abort or
                # error: release the contact first, then blank the display.
                try:
                    backend.shutter_close()
                except Exception:
                    pass
                seq.shutter_held = False
                try:
                    backend.display_black()
                except Exception:
                    pass
                if status not in ("COMPLETE", "END_OF_ROLL"):
                    try:
                        seq.log("SHUTTER_CLOSE", None, note="safety close after abort/error")
                    except Exception:
                        pass
                try:
                    seq.save_state()
                except Exception:
                    pass
            backend.close()
        finally:
            for s in handled:
                try:
                    signal.signal(s, previous[s])
                except (OSError, ValueError, TypeError):
                    pass

    if args.log:
        log_path = Path(args.log)
        record = {
            "project": "OpenFilmText",
            "started": started,
            "finished": utc_now(),
            "status": status,
            "error": error,
            "backend": backend.name,
            "mode": args.mode,
            "time_scale": args.time_scale,
            "frames": [str(f.path) if getattr(f, "path", None) else None for f in frames],
            "frame_exposures": [
                {"index": f.index, "exposure_ms": f.exposure_ms,
                 "exposure_s": round(f.exposure_ms / 1000.0, 6),
                 "label": f.label or None}
                for f in frames
            ],
            "completed_frames": sorted(getattr(seq, "completed", []) or []),
            "unshot_frames": sorted(getattr(seq, "deferred", set()) or []),
            "remaining_frames": sorted(f.index for f in frames
                                       if f.index not in set(getattr(seq, "completed", []) or [])),
            "replaced_dry_run_state": bool(getattr(args, "replaced_dry_run_state", False)),
            "shutter_releases": seq.releases,
            "content_fingerprint": args.fingerprint,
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
        try:
            log_path.parent.mkdir(parents=True, exist_ok=True)
            log_path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
            if not args.quiet:
                _print(f"run log written: {log_path}")
        except OSError as exc:
            _print(f"error: cannot write run log {log_path}: {exc}", file=sys.stderr)
            if not error:
                return 1

    if error:
        _print(f"error: {error}", file=sys.stderr)
        return 1
    if status == "END_OF_ROLL":
        _print(f"error: end of roll: {seq.exposed} frame(s) shot in this run; frame(s) "
               f"{format_frames(seq.deferred)} remain unshot (no film left within --max-frames "
               f"{args.max_frames}). Shoot them on a new roll", file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    rc = main()
    try:
        sys.stdout.flush()
    except (BrokenPipeError, OSError, ValueError):
        _silence("stdout")
    sys.exit(rc)
