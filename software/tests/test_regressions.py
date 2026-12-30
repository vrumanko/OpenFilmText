#!/usr/bin/env python3
"""Regression tests for the issues found in the 2026-12-28 repository test.

Each test reproduces one reported failure (ID in the test name) and checks
the fixed behaviour.

SPDX-License-Identifier: MIT
Copyright (c) 2026 Vladimir Rumanko / BLUEGEM
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import re
import shlex
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[2]
SOFTWARE = ROOT / "software"
for sub in ("", "renderer", "sequencer", "calibration"):
    path = str(SOFTWARE / sub) if sub else str(SOFTWARE)
    if path not in sys.path:
        sys.path.insert(0, path)

import archive_pipeline as ap  # noqa: E402
import exposure_bracket as eb  # noqa: E402
import generate_test_chart as gtc  # noqa: E402
import render_frame as rf  # noqa: E402
import rpi_display  # noqa: E402
import sequencer  # noqa: E402
import verify_scan as vs  # noqa: E402

PIPELINE = SOFTWARE / "archive_pipeline.py"
SEQUENCER = SOFTWARE / "sequencer" / "sequencer.py"
RENDERER = SOFTWARE / "renderer" / "render_frame.py"
BRACKET = SOFTWARE / "calibration" / "exposure_bracket.py"
VERIFY = SOFTWARE / "verify_scan.py"


def run(args, **kw):
    return subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True, **kw)


class Tmp(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, name: str, text: str) -> Path:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path


# --------------------------------------------------------------------------
# Renderer
# --------------------------------------------------------------------------
class RendererRegressions(Tmp):
    def test_c5_indentation_and_whitespace_lines_preserved(self):
        font, _ = rf.load_font(None, 12)
        text = "def f():\n    x = 1\n\tif x:\n        return  x\n   \nend\n"
        _a, _t, pages, *_ = ap.paginate_file(text, font, 12)
        lines = ap.page_text(pages[0]).split("\n")
        self.assertEqual(lines, ["def f():", "    x = 1", "    if x:", "        return  x", "   ", "end"])
        self.assertEqual(rf.wrap_paragraph("    x = 1", 80, "word"), ["    x = 1"])
        self.assertEqual(rf.wrap_paragraph("    ", 80, "word"), ["    "])

    def test_c5_wrapped_page_break_keeps_spacing(self):
        font, _ = rf.load_font(None, 12)
        _a, tiles, _p, *_ = ap.paginate_file("x", font, 12)
        rows, cols = tiles[0].rows, tiles[0].cols
        para = " ".join(f"w{i:03d}  two" for i in range(rows * cols // 6))
        _a, _t, pages, *_ = ap.paginate_file(para, font, 12)
        self.assertGreater(len(pages), 1)
        joined = " ".join(" ".join(ap.page_text(p).split("\n")) for p in pages)
        self.assertEqual(joined, para)

    def test_m4_exact_page_has_no_blank_extra_frame(self):
        font, _ = rf.load_font(None, 12)
        _a, tiles, _p, *_ = ap.paginate_file("x", font, 12)
        rows = tiles[0].rows
        exact = "\n".join(f"line {i}" for i in range(rows)) + "\n"
        _a, _t, pages, *_ = ap.paginate_file(exact, font, 12)
        self.assertEqual(len(pages), 1)
        _a, _t, pages, *_ = ap.paginate_file(exact + "one more\n", font, 12)
        self.assertEqual(len(pages), 2)
        self.assertEqual(pages[1][0], ["one more"])

    def test_h11_missing_glyphs_and_controls_are_rejected(self):
        font, _ = rf.load_font(None, 12)
        bad = rf.find_unsupported_chars("ok \u4e2d \U0001F600 \x07", font)
        self.assertEqual(bad, sorted(["\u4e2d", "\U0001F600", "\x07"]))
        self.assertEqual(rf.find_unsupported_chars("Žluťoučký kůň Grüße Ωμέγα Привет\t\n", font), [])
        src = self.write("cjk.txt", "Hello \u4e2d\u6587\n")
        proc = run([RENDERER, src, "--output", self.root / "out"])
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertIn("U+4E2D", proc.stderr)
        proc = run([PIPELINE, src, "--out-dir", self.root / "arch"])
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertIn("U+4E2D", proc.stderr)
        self.assertFalse((self.root / "arch").exists())

    def test_l2_line_spacing_nan_is_clean_error(self):
        src = self.write("a.txt", "hello\n")
        proc = run([RENDERER, src, "--output", self.root / "o", "--line-spacing", "nan"])
        self.assertEqual(proc.returncode, 2)
        self.assertNotIn("Traceback", proc.stderr)

    def test_l7_chart_uses_shared_font_search(self):
        self.assertEqual(gtc.load_font(None, 14).path, rf.load_font(None, 14)[0].path)


# --------------------------------------------------------------------------
# Archive pipeline
# --------------------------------------------------------------------------
class PipelineRegressions(Tmp):
    def test_m2_cover_index_fits_and_reports_overflow(self):
        for n in (11, 35, 60):
            rows = [{"file": f"file_{i:02d}.txt", "frames": f"{i + 2:02d}"} for i in range(n)]
            img, lines = ap.render_cover("T", 1, 1, rows, "0" * 64, "white", None, "now", "now")
            self.assertLessEqual(img.info["oft_bottom_y"], 1080)
            # Rows are written in reading order, several cells per line.
            listed = [name for ln in lines for name in re.findall(r"file_\d+\.txt", ln)]
            more = [int(m) for ln in lines for m in re.findall(r"\+(\d+) more", ln)]
            if n <= 35:
                self.assertEqual(len(listed), n)
                self.assertEqual(more, [])
            else:
                self.assertEqual(len(more), 1)
                self.assertEqual(len(listed) + more[0], n)

    def test_m3_same_named_files_stay_distinct(self):
        a = self.write("a/notes.txt", "alpha\n")
        mid = self.write("mid.txt", "middle\n")
        b = self.write("b/notes.txt", "beta\n")
        out = self.root / "out"
        proc = run([PIPELINE, a, mid, b, "--out-dir", out])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        cover = (out / "roll_01" / "frame_0001.txt").read_text(encoding="utf-8")
        self.assertIn("a/notes.txt 02", cover)
        self.assertIn("mid.txt 03", cover)
        self.assertIn("b/notes.txt 04", cover)
        self.assertNotIn("02-04", cover)

    def test_m5_stale_output_is_refused_or_cleaned(self):
        big = self.write("big.txt", ("Long archival line of text for many frames. " * 60 + "\n") * 40)
        small = self.write("small.txt", "small\n")
        out = self.root / "out"
        self.assertEqual(run([PIPELINE, big, "--out-dir", out, "--frames-per-roll", "3"]).returncode, 0)
        self.assertTrue((out / "roll_02").is_dir())
        proc = run([PIPELINE, small, "--out-dir", out, "--frames-per-roll", "3"])
        self.assertEqual(proc.returncode, 2)
        self.assertIn("--overwrite", proc.stderr)
        proc = run([PIPELINE, small, "--out-dir", out, "--frames-per-roll", "3", "--overwrite"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(sorted(p.name for p in out.glob("roll_*")), ["roll_01"])
        self.assertEqual(sorted(p.name for p in (out / "roll_01").glob("frame_*.png")),
                         ["frame_0001.png", "frame_0002.png"])
        # Re-rendering the same archive (resume workflow) stays allowed.
        proc = run([PIPELINE, small, "--out-dir", out, "--frames-per-roll", "3"])
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_m6_damaged_content_png_is_rejected(self):
        src = self.write("a.txt", "content\n")
        out = self.root / "out"
        self.assertEqual(run([PIPELINE, src, "--out-dir", out]).returncode, 0)
        manifest = out / "roll_01" / "manifest.json"
        frame = json.loads(manifest.read_text())["frames"][1]
        self.assertEqual(frame["sha256_of"], "file")
        self.assertNotEqual(frame["sha256"], frame["text_sha256"])
        Image.new("RGB", (1920, 1080), (255, 255, 255)).save(out / "roll_01" / "frame_0002.png")
        proc = run([SEQUENCER, "--manifest", manifest, "--quiet"])
        self.assertEqual(proc.returncode, 2)
        self.assertIn("sha256 mismatch", proc.stderr)

    def test_m19_c1_pipeline_passes_roll_size_and_no_forced_time_scale(self):
        src = self.write("a.txt", "content\n")
        proc = run([PIPELINE, src, "--out-dir", self.root / "out", "--frames-per-roll", "38",
                    "--run-sequencer"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        cmd_line = next(ln for ln in proc.stdout.splitlines() if ln.startswith("sequencer:"))
        self.assertIn("--max-frames 38", cmd_line)
        self.assertNotIn("--time-scale", cmd_line)

    def test_h3_resume_with_different_content_is_refused(self):
        a = self.write("a.txt", "first archive\n")
        b = self.write("b.txt", "second archive\n")
        out = self.root / "out"
        proc = run([PIPELINE, a, "--out-dir", out, "--run-sequencer"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        proc = run([PIPELINE, b, "--out-dir", out, "--run-sequencer", "--resume"])
        self.assertEqual(proc.returncode, 2)
        self.assertNotIn("all rolls already completed", proc.stdout)
        # Same content again: correctly recognised as complete.
        proc = run([PIPELINE, a, "--out-dir", out, "--run-sequencer", "--resume"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("all rolls already completed", proc.stdout)


# --------------------------------------------------------------------------
# Sequencer (dry-run, in-process)
# --------------------------------------------------------------------------
def make_manifest(directory: Path, n: int = 4, colour=(0, 0, 0), mode="dark-shroud") -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    frames = []
    for i in range(1, n + 1):
        name = f"frame_{i:04d}.png"
        Image.new("RGB", (1920, 1080), (colour[0], colour[1] + i, colour[2])).save(directory / name)
        frames.append({"index": i, "file": name, "exposure_s": 0.1, "label": f"frame {i}"})
    path = directory / "manifest.json"
    path.write_text(json.dumps({"roll_number": 1, "mode": mode, "frames": frames}), encoding="utf-8")
    return path


class Interrupt:
    """Patch a DryRunBackend method to raise KeyboardInterrupt on its n-th call."""

    def __init__(self, method: str, nth: int, predicate=None):
        self.method, self.nth, self.calls = method, nth, 0
        self.predicate = predicate
        self.orig = getattr(sequencer.DryRunBackend, method)

    def __enter__(self):
        outer = self

        def wrapper(backend, *a, **kw):
            if outer.predicate is None or outer.predicate(*a):
                outer.calls += 1
                if outer.calls == outer.nth:
                    raise KeyboardInterrupt("test abort")
            return outer.orig(backend, *a, **kw)

        setattr(sequencer.DryRunBackend, self.method, wrapper)
        return self

    def __exit__(self, *exc):
        setattr(sequencer.DryRunBackend, self.method, self.orig)
        return False


class SequencerRegressions(Tmp):
    def seq(self, *args):
        return sequencer.main([*map(str, args), "--quiet"])

    def state(self) -> dict:
        return json.loads((self.root / "state.json").read_text())

    def test_h6_aborted_frame_counts_against_roll(self):
        manifest = make_manifest(self.root / "roll", 4)
        st = self.root / "state.json"
        with Interrupt("display", 3):
            self.assertEqual(self.seq("--manifest", manifest, "--state-file", st, "--max-frames", "4"), 1)
        data = self.state()
        self.assertEqual(data["completed_frames"], [1, 2])
        self.assertEqual(data["shutter_releases"], 3)
        # 3 releases used + frames 3 and 4 = 5 > 4: refused instead of running off the roll.
        self.assertEqual(self.seq("--manifest", manifest, "--state-file", st, "--resume",
                                  "--max-frames", "4"), 3)
        self.assertEqual(self.seq("--manifest", manifest, "--state-file", st, "--resume",
                                  "--max-frames", "5"), 0)
        self.assertEqual(self.state()["shutter_releases"], 5)
        self.assertEqual(self.state()["completed_frames"], [1, 2, 3, 4])

    def test_h6_abort_during_advance_does_not_reshoot(self):
        manifest = make_manifest(self.root / "roll", 3)
        st = self.root / "state.json"
        with Interrupt("advance", 1):
            self.assertEqual(self.seq("--manifest", manifest, "--state-file", st), 1)
        self.assertEqual(self.state()["completed_frames"], [1])
        log = self.root / "resume.json"
        self.assertEqual(self.seq("--manifest", manifest, "--state-file", st, "--resume", "--log", log), 0)
        shown = [e["frame"] for e in json.loads(log.read_text())["events"] if e["state"] == "DISPLAY_FRAME"]
        self.assertEqual(shown, [2, 3])

    def test_h3_state_from_other_frames_is_refused(self):
        a = make_manifest(self.root / "a", 3)
        b = make_manifest(self.root / "b", 3, colour=(0, 50, 0))
        st = self.root / "state.json"
        self.assertEqual(self.seq("--manifest", a, "--state-file", st), 0)
        self.assertEqual(self.seq("--manifest", b, "--state-file", st, "--resume"), 2)
        self.assertEqual(self.seq("--manifest", a, "--state-file", st, "--resume"), 0)

    def test_l10_existing_state_needs_resume_or_new_state(self):
        manifest = make_manifest(self.root / "roll", 2)
        st = self.root / "state.json"
        self.assertEqual(self.seq("--manifest", manifest, "--state-file", st), 0)
        self.assertEqual(self.seq("--manifest", manifest, "--state-file", st), 2)
        self.assertEqual(self.seq("--manifest", manifest, "--state-file", st, "--new-state"), 0)

    def test_l10_abort_before_first_frame_is_resumable(self):
        manifest = make_manifest(self.root / "roll", 2)
        st = self.root / "state.json"
        with Interrupt("display_black", 1):
            self.assertEqual(self.seq("--manifest", manifest, "--state-file", st), 1)
        self.assertTrue(st.is_file())
        self.assertEqual(self.seq("--manifest", manifest, "--state-file", st, "--resume"), 0)

    def test_h4_leader_frames_fire_shutter_in_dry_run_log(self):
        log = self.root / "run.json"
        self.assertEqual(self.seq("--count", "1", "--leader-frames", "2", "--log", log), 0)
        data = json.loads(log.read_text())
        self.assertEqual(sum(1 for e in data["events"] if e["state"] == "LEADER"), 2)
        self.assertEqual(data["shutter_releases"], 3)

    def test_m11_bulb_rejected_when_manifest_selects_dark_shroud(self):
        manifest = make_manifest(self.root / "roll", 1)
        self.assertEqual(self.seq("--manifest", manifest, "--bulb"), 2)

    def test_l1_quiet_suppresses_dry_run_lines(self):
        proc = run([SEQUENCER, "--count", "2", "--quiet"])
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(proc.stdout, "")

    def test_l2_bad_inputs_are_clean_errors(self):
        roll = self.root / "roll"
        manifest = make_manifest(roll, 1)
        data = json.loads(manifest.read_text())
        for patch in ({"index": None}, {"exposure_s": float("inf")}, {"index": True}):
            frame = dict(data["frames"][0], **patch)
            manifest.write_text(json.dumps(dict(data, frames=[frame])))
            proc = run([SEQUENCER, "--manifest", manifest, "--quiet"])
            self.assertEqual(proc.returncode, 2, (patch, proc.stderr))
            self.assertNotIn("Traceback", proc.stderr)
        manifest = make_manifest(roll, 1)
        st = self.write("state.json", "[1, 2]")
        proc = run([SEQUENCER, "--manifest", manifest, "--state-file", st, "--resume", "--quiet"])
        self.assertEqual(proc.returncode, 2)
        self.assertNotIn("Traceback", proc.stderr)
        proc = run([SEQUENCER, "--count", "1", "--log", self.root, "--quiet"])
        self.assertEqual(proc.returncode, 2)
        self.assertNotIn("Traceback", proc.stderr)


# --------------------------------------------------------------------------
# Raspberry Pi backend with recording stubs
# --------------------------------------------------------------------------
class StubShutter:
    def __init__(self, events):
        self.events = events
        self.asserted = False
        self.closed = False

    def shutter_open(self):
        self.asserted = True
        self.events.append(("on", time.monotonic()))

    def shutter_close(self):
        if self.asserted:
            self.events.append(("off", time.monotonic()))
        self.asserted = False

    def shutter_trigger(self, pulse_ms):
        self.shutter_open()
        time.sleep(pulse_ms / 1000.0)
        self.shutter_close()

    def close(self):
        self.shutter_close()
        self.closed = True


class StubDisplay:
    def __init__(self, events, size=(64, 32)):
        self.events = events
        self.width, self.height = size
        self.logical_size = size
        self.on_black = None

    def display_frame(self, path):
        with Image.open(path) as im:
            if im.size != (self.width, self.height):
                raise rpi_display.DisplayError("size")
        self.events.append(("frame", time.monotonic()))

    def display_black(self):
        self.events.append(("black", time.monotonic()))
        if self.on_black:
            self.on_black()

    def close(self):
        self.events.append(("close", time.monotonic()))


class RPiStubBase(Tmp):
    def setUp(self):
        super().setUp()
        self.frames = self.root / "frames"
        self.frames.mkdir()
        for i in range(2):
            Image.new("RGB", (64, 32), (i * 50, 200, 30)).save(self.frames / f"frame_{i + 1:04d}.png")
        self.events: list = []
        self.shutter = StubShutter(self.events)
        self.display = StubDisplay(self.events)
        self.orig = sequencer.RPiBackend
        outer = self

        def factory(**kw):
            kw["display"] = outer.display
            kw["shutter"] = outer.shutter
            kw["verbose"] = False
            return outer.orig(**kw)

        sequencer.RPiBackend = factory

    def tearDown(self):
        sequencer.RPiBackend = self.orig
        super().tearDown()

    def seq(self, *args):
        return sequencer.main(["--backend", "rpi", "--frames-dir", str(self.frames), "--quiet",
                               "--log", str(self.root / "run.json"), *map(str, args)])

    def kinds(self):
        return [k for k, _t in self.events]


class RPiRegressions(RPiStubBase):

    def test_c1_default_time_scale_exposes_in_real_time(self):
        rc = self.seq("--exposure-ms", "150", "--mirror-settle-ms", "0", "--post-blank-ms", "0",
                      "--advance-dwell-ms", "0")
        self.assertEqual(rc, 0)
        frame_times = [t for k, t in self.events if k == "frame"]
        self.assertEqual(len(frame_times), 2)
        for ft in frame_times:
            black_after = min(t for k, t in self.events if k == "black" and t > ft)
            self.assertGreaterEqual(black_after - ft, 0.14)
        self.assertEqual(json.loads((self.root / "run.json").read_text())["time_scale"], 1.0)

    def test_c1_time_scale_zero_refused_on_hardware(self):
        self.assertEqual(self.seq("--time-scale", "0"), 2)
        self.assertNotIn("on", self.kinds())

    def test_h4_leader_frames_release_shutter_with_display_black(self):
        rc = self.seq("--leader-frames", "2", "--time-scale", "0.01", "--shutter-pulse-ms", "5")
        self.assertEqual(rc, 0)
        kinds = self.kinds()
        first_frame = kinds.index("frame")
        before = kinds[:first_frame]
        self.assertEqual(before.count("on"), 3)  # 2 leader pulses + Bulb open of frame 1
        self.assertNotIn("frame", before)
        self.assertIn("black", before[:before.index("on")])

    def _abort_with(self, sig):
        orig_frame = self.display.display_frame

        def frame_then_signal(path):
            orig_frame(path)
            os.kill(os.getpid(), sig)

        self.display.display_frame = frame_then_signal
        return self.seq("--time-scale", "0.01")

    def test_h5_sighup_releases_shutter(self):
        if not hasattr(signal, "SIGHUP"):
            self.skipTest("no SIGHUP on this platform")
        if signal.getsignal(signal.SIGHUP) == signal.SIG_IGN:  # suite started under nohup
            signal.signal(signal.SIGHUP, signal.SIG_DFL)
            self.addCleanup(signal.signal, signal.SIGHUP, signal.SIG_IGN)
        prev = signal.getsignal(signal.SIGHUP)
        rc = self._abort_with(signal.SIGHUP)
        self.assertEqual(rc, 1)
        self.assertFalse(self.shutter.asserted)
        self.assertEqual(self.kinds()[-1], "close")
        self.assertIn("ABORTED", (self.root / "run.json").read_text())
        self.assertEqual(signal.getsignal(signal.SIGHUP), prev)

    def test_m12_second_signal_during_cleanup_still_releases(self):
        state = {"armed": False}

        def second_ctrl_c():
            if state["armed"]:
                state["armed"] = False
                os.kill(os.getpid(), signal.SIGINT)

        orig_frame = self.display.display_frame

        def frame_then_sigint(path):
            orig_frame(path)
            state["armed"] = True
            os.kill(os.getpid(), signal.SIGINT)

        self.display.display_frame = frame_then_sigint
        self.display.on_black = second_ctrl_c
        rc = self.seq("--time-scale", "0.01")
        self.assertEqual(rc, 1)
        self.assertFalse(self.shutter.asserted)
        kinds = self.kinds()
        frame_at = kinds.index("frame")
        self.assertLess(kinds.index("off", frame_at), kinds.index("black", frame_at))

    def test_m1_wrong_frame_size_rejected_before_shutter(self):
        self.display.width, self.display.height = 128, 64
        self.display.logical_size = (128, 64)
        self.assertEqual(self.seq("--time-scale", "0.01"), 2)
        self.assertNotIn("on", self.kinds())

    def test_m1_rpi_without_frames_rejected_before_hardware(self):
        rc = sequencer.main(["--backend", "rpi", "--count", "2", "--quiet"])
        self.assertEqual(rc, 2)
        self.assertEqual(self.events, [])

    def test_h2_portrait_framebuffer_rotates_landscape_frames(self):
        fbdir = self.root / "fb"
        sysfs = fbdir / "sys"
        sysfs.mkdir(parents=True)
        (sysfs / "virtual_size").write_text("32,64\n")
        (sysfs / "bits_per_pixel").write_text("32\n")
        (sysfs / "stride").write_text(f"{32 * 4}\n")
        dev = fbdir / "fb0"
        dev.write_bytes(b"\xff" * (32 * 4 * 64))
        img = Image.new("RGB", (64, 32))
        img.putdata([((x * 3) % 256, (y * 7) % 256, 9) for y in range(32) for x in range(64)])
        png = self.root / "land.png"
        img.save(png)
        for rotate, transpose in (("auto", Image.Transpose.ROTATE_270), ("270", Image.Transpose.ROTATE_90)):
            d = rpi_display.FbdevDisplay(str(dev), sysfs_dir=str(sysfs), manage_console=False, rotate=rotate)
            self.assertEqual(d.logical_size, (64, 32))
            d.display_frame(png)
            self.assertEqual(dev.read_bytes(), img.transpose(transpose).tobytes("raw", "BGRX"))
            d.close()


# --------------------------------------------------------------------------
# Scan verifier
# --------------------------------------------------------------------------
class VerifyBase(Tmp):
    def prepare(self):
        src = self.write("src/alpha.txt", ("Alpha archival paragraph about film text. " * 30 + "\n") * 4)
        out = self.root / "archive"
        proc = run([PIPELINE, src, "--out-dir", out, "--frames-per-roll", "5"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        manifest = out / "roll_01" / "manifest.json"
        frame = json.loads(manifest.read_text())["frames"][1]
        expected = (out / "roll_01" / frame["text_file"]).read_text(encoding="utf-8")
        return out / "roll_01" / "frame_0002.png", manifest, frame, expected

    def verify(self, image, manifest, frame_no, ocr_text, *extra):
        ocr = self.write(f"ocr_{time.monotonic_ns()}.txt", ocr_text)
        report = self.root / f"r_{time.monotonic_ns()}.json"
        proc = run([VERIFY, image, "--manifest", manifest, "--frame", frame_no, "--ocr-text", ocr,
                    "--report-json", report, *extra])
        return proc, (json.loads(report.read_text()) if report.is_file() else None)


class VerifyRegressions(VerifyBase):

    def test_h10_manifest_text_file_used_and_garbage_body_fails(self):
        image, manifest, frame, expected = self.prepare()
        footer = f"SHA256: {frame['text_sha256'][:16]}"
        proc, rep = self.verify(image, manifest, 2, f"{frame['label']}\n{expected}\n{footer}\n")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(rep["result"], "PASS")
        proc, rep = self.verify(image, manifest, 2, f"{frame['label']}\n{'xq zv ' * 200}\n{footer}\n")
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(rep["result"], "FAIL")

    def test_h10_footer_only_is_not_verified_and_empty_ocr_fails(self):
        image, manifest, frame, expected = self.prepare()
        data = json.loads(manifest.read_text())
        for f in data["frames"]:
            f.pop("text_file", None)
        legacy = manifest.with_name("legacy.json")
        legacy.write_text(json.dumps(data))
        footer = f"SHA256: {frame['text_sha256'][:16]}"
        proc, rep = self.verify(image, legacy, 2, f"{frame['label']}\ngarbage\n{footer}\n")
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(rep["result"], "NOT VERIFIED")
        self.assertIn("NOT VERIFIED", proc.stdout)
        cover = image.with_name("frame_0001.png")
        for mf in (manifest, legacy):
            proc, rep = self.verify(cover, mf, 1, "\n")
            self.assertEqual(proc.returncode, 1)
            self.assertEqual(rep["result"], "FAIL")

    def test_m7_footer_ocr_confusions(self):
        self.assertEqual(vs.parse_footer("SHA256: cOf1l23S56789abc"), ("found", "c0f1123556789abc"))
        self.assertEqual(vs.parse_footer("SHA256: ##"), ("missing", None))
        self.assertEqual(vs.parse_footer("SHA256: xyzwxyzw")[0], "unreadable")
        self.assertEqual(vs.compare_footer("c0f1123556789abd", "c0f1123556789abc" + "0" * 48),
                         "match (1 OCR substitution)")
        image, manifest, frame, expected = self.prepare()
        h = frame["text_sha256"][:16]
        confused = h.replace("0", "O").replace("1", "l")
        proc, rep = self.verify(image, manifest, 2, f"{frame['label']}\n{expected}\nSHA256: {confused}\n")
        self.assertEqual(proc.returncode, 0, proc.stdout)
        proc, rep = self.verify(image, manifest, 2, f"{frame['label']}\n{expected}\nSHA256: xyzwxyzwxyzw\n")
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("unreadable", rep["checksum_status"])

    def test_m8_body_sha_line_is_not_the_footer(self):
        image, manifest, frame, expected = self.prepare()
        ocr = (f"{frame['label']}\nSHA256: deadbeefdeadbeef\n{expected}\n"
               f"SHA256: {frame['text_sha256'][:16]}\n")
        self.assertEqual(vs.parse_footer_sha(ocr), frame["text_sha256"][:16])
        stripped = vs.strip_header_footer(ocr)
        self.assertIn("SHA256: deadbeefdeadbeef", stripped)
        self.assertNotIn(frame["text_sha256"][:16], stripped)

    def _negative(self):
        image, *_ = self.prepare()
        with Image.open(image) as im:
            gray = im.convert("L")
        return gray, ImageOps.invert(gray)

    def test_m9_16bit_scan_is_scaled_not_clipped(self):
        gray, negative = self._negative()
        img16 = negative.convert("I").point(lambda v: v * 257).convert("I;16")
        path = self.root / "scan16.tif"
        img16.save(path)
        with Image.open(path) as im:
            self.assertTrue(im.mode.startswith("I;16"))
        clean = vs.preprocess_image(path)
        self.assertGreater(clean.histogram()[0], 1000)  # text survives
        self.assertEqual(clean.getpixel((960, 540)), vs.preprocess_image(self._save(negative)).getpixel((960, 540)))

    def _save(self, img):
        path = self.root / f"img_{time.monotonic_ns()}.png"
        img.save(path)
        return path

    def test_l11_dark_film_holder_does_not_flip_inversion(self):
        gray, negative = self._negative()
        w, h = negative.size
        framed = Image.new("L", (w * 2, h * 2), 0)
        framed.paste(negative, (w // 2, h // 2))
        full_mean = sum(i * c for i, c in enumerate(framed.histogram())) / (4 * w * h)
        self.assertLess(full_mean, 128)  # the old whole-image rule would invert
        clean = vs.preprocess_image(self._save(framed))
        self.assertEqual(clean.getpixel((w // 2 + 10 + 150, h // 2 + 10 + 100)), 255)  # base stays white


# --------------------------------------------------------------------------
# Exposure bracket
# --------------------------------------------------------------------------
class BracketRegressions(Tmp):
    def test_m10_default_roll_keeps_half_stop_steps(self):
        out = self.root / "br"
        proc = run([BRACKET, "--output", out])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertNotIn("warning", proc.stderr)
        frames = json.loads((out / "manifest.json").read_text())["frames"]
        self.assertEqual(len(frames), 36)
        groups: dict = {}
        for f in frames:
            groups.setdefault((f["color"], f["font_size"]), []).append(f["exposure_s"])
        ladders = list(groups.values())
        self.assertTrue(all(lad == ladders[0] for lad in ladders))
        self.assertTrue(all(abs(s - 0.5) < 0.02 for s in eb.ev_steps(ladders[0])))

    def test_m10_thinned_ladder_is_reported(self):
        out = self.root / "br"
        proc = run([BRACKET, "--output", out, "--font-sizes", "8,10,12", "--exposure-min", "0.125",
                    "--exposure-max", "8"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("thinned", proc.stderr)
        manifest = json.loads((out / "manifest.json").read_text())
        self.assertTrue(any(s > 0.5 for s in manifest["ev_steps_actual"]))
        self.assertIn("actual steps", (out / "bracket_sheet.md").read_text())

    def test_m10_single_exposure_message(self):
        proc = run([BRACKET, "--output", self.root / "b1", "--frames", "4"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("a single exposure of", proc.stderr)
        self.assertNotIn("actual steps  EV", proc.stderr)

    def test_l2_bracket_bad_values(self):
        for extra in (["--exposure-min", "nan"], ["--film-stock", "x" * 200]):
            proc = run([BRACKET, "--output", self.root / "b", *extra])
            self.assertEqual(proc.returncode, 2, extra)
            self.assertNotIn("Traceback", proc.stderr)


# --------------------------------------------------------------------------
# Retest report (report 2): N1-N16
# --------------------------------------------------------------------------
DEJAVU_MONO = next((p for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
                                "/usr/share/fonts/dejavu/DejaVuSansMono.ttf",
                                "/usr/share/fonts/TTF/DejaVuSansMono.ttf") if Path(p).is_file()), None)


def _dp_levenshtein(a, b) -> int:
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        cur = [i]
        for j, cb in enumerate(b, start=1):
            cur.append(min(cur[j - 1] + 1, prev[j] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


class BrokenStream:
    """A terminal that went away: every write fails like a hung-up tty."""

    def write(self, _s):
        raise OSError(5, "Input/output error")

    def flush(self):
        raise OSError(5, "Input/output error")


class RetestSequencer(Tmp):
    """Dry-run sequencer cases (N1, N3, N4, N16)."""

    def seq(self, *args):
        return sequencer.main([*map(str, args), "--quiet"])

    def state(self, path=None) -> dict:
        return json.loads((path or self.root / "state.json").read_text())

    def test_n1_state_records_backend(self):
        manifest = make_manifest(self.root / "roll", 2)
        st = self.root / "state.json"
        self.assertEqual(self.seq("--manifest", manifest, "--state-file", st), 0)
        self.assertEqual(self.state()["backend"], "dry-run")
        self.assertTrue(self.state()["is_dry_run"])
        self.assertTrue(sequencer.is_dry_run_state(self.state()))
        self.assertFalse(sequencer.is_dry_run_state({"backend": "rpi", "is_dry_run": False}))

    def test_n3_failed_start_leaves_no_empty_state_file(self):
        manifest = make_manifest(self.root / "roll", 4)
        st = self.root / "state.json"
        log = self.root / "run.json"
        # Roll too long: refused after the write test.
        self.assertEqual(self.seq("--manifest", manifest, "--state-file", st, "--log", log,
                                  "--max-frames", "2"), 3)
        self.assertFalse(st.exists())
        self.assertFalse(log.exists())
        # Backend start failure (GPIO unavailable) on hardware.
        orig = sequencer.RPiBackend

        def failing(**_kw):
            raise RuntimeError("GPIO unavailable")

        sequencer.RPiBackend = failing
        try:
            rc = self.seq("--manifest", manifest, "--state-file", st, "--backend", "rpi",
                          "--time-scale", "0.01")
        finally:
            sequencer.RPiBackend = orig
        self.assertEqual(rc, 1)
        self.assertFalse(st.exists())
        # An empty file left by an older version no longer blocks the next start.
        st.write_text("")
        self.assertEqual(self.seq("--manifest", manifest, "--state-file", st), 0)
        self.assertEqual(self.state()["completed_frames"], [1, 2, 3, 4])

    def test_n4_resume_of_interrupted_full_roll_shoots_what_fits(self):
        manifest = make_manifest(self.root / "roll", 6)
        st = self.root / "state.json"
        log = self.root / "resume.json"
        with Interrupt("display", 3):
            self.assertEqual(self.seq("--manifest", manifest, "--state-file", st, "--max-frames", "6"), 1)
        self.assertEqual(self.state()["shutter_releases"], 3)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            rc = self.seq("--manifest", manifest, "--state-file", st, "--resume", "--max-frames", "6",
                          "--log", log)
        self.assertEqual(rc, 3, err.getvalue())
        data = self.state()
        self.assertEqual(data["completed_frames"], [1, 2, 3, 4, 5])
        self.assertEqual(data["shutter_releases"], 6)
        self.assertEqual(data["unshot_frames"], [6])
        self.assertIn("3 frame(s) that still fit (3-5)", err.getvalue())
        self.assertIn("frame(s) 6 remain unshot", err.getvalue())
        run_log = json.loads(log.read_text())
        self.assertEqual(run_log["status"], "END_OF_ROLL")
        self.assertEqual(run_log["unshot_frames"], [6])
        # The roll is now full: nothing more is fired, the missing frame is named.
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            rc = self.seq("--manifest", manifest, "--state-file", st, "--resume", "--max-frames", "6")
        self.assertEqual(rc, 3)
        self.assertIn("roll is full; frame(s) 6 were never shot", err.getvalue())
        self.assertEqual(self.state()["shutter_releases"], 6)

    def test_n4_fresh_overlong_roll_is_still_refused_with_options(self):
        manifest = make_manifest(self.root / "roll", 7)
        st = self.root / "state.json"
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            rc = self.seq("--manifest", manifest, "--state-file", st, "--max-frames", "6")
        self.assertEqual(rc, 3)
        self.assertIn("options:", err.getvalue())
        self.assertIn("no spare release", err.getvalue())
        self.assertFalse(st.exists())

    def test_n16_closed_terminal_still_writes_run_log(self):
        log = self.root / "run.json"
        proc = subprocess.Popen([sys.executable, str(SEQUENCER), "--count", "3", "--log", str(log)],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        proc.stdout.close()  # the terminal goes away before the first line
        err = proc.stderr.read().decode()
        proc.stderr.close()
        self.assertEqual(proc.wait(), 0, err)
        self.assertNotIn("Traceback", err)
        self.assertEqual(json.loads(log.read_text())["status"], "COMPLETE")

    def test_n16_output_errors_during_run_are_tolerated(self):
        log = self.root / "run.json"
        saved = sys.stdout
        sys.stdout = BrokenStream()
        try:
            rc = sequencer.main(["--count", "2", "--log", str(log)])
        finally:
            replaced, sys.stdout = sys.stdout, saved
            if replaced is not saved and hasattr(replaced, "close") and not isinstance(replaced, BrokenStream):
                replaced.close()
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(log.read_text())["status"], "COMPLETE")


class RetestRPi(RPiStubBase):
    """Hardware-backend cases with recording stubs (N1, N8, N11)."""

    def dry(self, *args):
        return sequencer.main(["--frames-dir", str(self.frames), "--quiet", *map(str, args)])

    def frames_shown(self):
        return self.kinds().count("frame")

    def test_n1_dry_run_state_never_blocks_or_fakes_a_real_run(self):
        st = self.root / "state.json"
        self.assertEqual(self.dry("--state-file", st), 0)
        self.assertEqual(json.loads(st.read_text())["backend"], "dry-run")
        # Normal start: the dry-run state is replaced, every frame is shot.
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            rc = sequencer.main(["--backend", "rpi", "--frames-dir", str(self.frames), "--state-file",
                                 str(st), "--time-scale", "0.01", "--log", str(self.root / "run.json")])
        self.assertEqual(rc, 0, err.getvalue())
        self.assertIn("dry-run progress only", err.getvalue())
        self.assertEqual(self.frames_shown(), 2)
        data = json.loads(st.read_text())
        self.assertEqual((data["backend"], data["is_dry_run"]), ("rpi", False))
        self.assertTrue(json.loads((self.root / "run.json").read_text())["replaced_dry_run_state"])
        # A dry run must not touch real progress...
        self.assertEqual(self.dry("--state-file", st), 2)
        self.assertEqual(self.dry("--state-file", st, "--resume"), 2)
        self.assertEqual(json.loads(st.read_text())["backend"], "rpi")
        # ...unless the user discards it explicitly.
        self.assertEqual(self.dry("--state-file", st, "--new-state"), 0)
        # --resume on a dry-run state shoots everything instead of "already completed".
        self.events.clear()
        self.assertEqual(self.seq("--state-file", st, "--resume", "--time-scale", "0.01"), 0)
        self.assertEqual(self.frames_shown(), 2)
        self.assertEqual(json.loads(st.read_text())["completed_frames"], [1, 2])

    def test_n1_pipeline_hardware_run_after_dry_run(self):
        src = self.write("a.txt", "content for the real roll\n")
        out = self.root / "arch"
        proc = run([PIPELINE, src, "--out-dir", out, "--run-sequencer"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        roll = out / "roll_01"
        self.assertEqual(ap.roll_state(roll, "dark-shroud", "dry-run")[0], "complete")
        self.assertEqual(ap.roll_state(roll, "dark-shroud", "rpi"), ("none", 0))
        self.display.width, self.display.height = 1920, 1080
        self.display.logical_size = (1920, 1080)
        calls = []
        orig_run = ap.subprocess.run

        def fake_run(cmd, *a, **kw):
            if len(cmd) < 2 or not str(cmd[1]).endswith("sequencer.py"):
                return orig_run(cmd, *a, **kw)
            calls.append(cmd)
            return subprocess.CompletedProcess(cmd, sequencer.main([*map(str, cmd[2:]), "--quiet"]))

        ap.subprocess.run = fake_run
        out_buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(io.StringIO()):
                rc = ap.main([str(src), "--out-dir", str(out), "--run-sequencer", "--backend", "rpi",
                              "--resume", "--time-scale", "0.01"])
        finally:
            ap.subprocess.run = orig_run
        self.assertEqual(rc, 0)
        self.assertNotIn("all rolls already completed", out_buf.getvalue())
        self.assertEqual(self.frames_shown(), 2)  # cover + content frame really shot
        self.assertEqual(ap.roll_state(roll, "dark-shroud", "rpi")[0], "complete")
        # --new-state is accepted and forwarded; it cannot be combined with --resume.
        proc = run([PIPELINE, src, "--out-dir", out, "--run-sequencer", "--new-state"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("--new-state", next(ln for ln in proc.stdout.splitlines() if ln.startswith("sequencer:")))
        proc = run([PIPELINE, src, "--out-dir", out, "--run-sequencer", "--new-state", "--resume"])
        self.assertEqual(proc.returncode, 2)

    def test_n8_nohup_keeps_ignoring_sighup(self):
        if not hasattr(signal, "SIGHUP"):
            self.skipTest("no SIGHUP on this platform")
        prev = signal.signal(signal.SIGHUP, signal.SIG_IGN)
        try:
            orig_frame = self.display.display_frame

            def frame_then_hangup(path):
                orig_frame(path)
                os.kill(os.getpid(), signal.SIGHUP)

            self.display.display_frame = frame_then_hangup
            rc = self.seq("--time-scale", "0.01")
            self.assertEqual(signal.getsignal(signal.SIGHUP), signal.SIG_IGN)
        finally:
            signal.signal(signal.SIGHUP, prev)
        self.assertEqual(rc, 0)
        self.assertEqual(self.frames_shown(), 2)
        self.assertIn("COMPLETE", (self.root / "run.json").read_text())

    def test_n11_zero_exposure_refused_on_hardware(self):
        for extra in (["--exposure-ms", "0"], ["--exposure-s", "0.0004"]):
            self.assertEqual(self.seq("--time-scale", "0.01", *extra), 2, extra)
        self.assertEqual(self.events, [])
        # Still allowed on dry-run.
        self.assertEqual(sequencer.main(["--count", "1", "--exposure-ms", "0", "--quiet"]), 0)


class RetestPipeline(Tmp):
    """Archive pipeline cases (N6, N7, N10, N12)."""

    def test_n6_cover_text_in_reading_order(self):
        rows = [{"file": f"file_{i:02d}.txt", "frames": f"{i + 2:02d}"} for i in range(20)]
        _img, lines = ap.render_cover("T", 1, 1, rows, "0" * 64, "white", None, "now", "now")
        self.assertIn("File Frames File Frames", lines)
        self.assertIn("file_00.txt 02 file_10.txt 12", lines)
        self.assertIn("file_09.txt 11 file_19.txt 21", lines)

    def test_n7_overwrite_keeps_unrelated_folders(self):
        a = self.write("a.txt", "first\n")
        b = self.write("b.txt", "second\n")
        out = self.root / "out"
        self.assertEqual(run([PIPELINE, a, "--out-dir", out]).returncode, 0)
        (out / "roll_scans").mkdir()
        (out / "roll_scans" / "scan_01.tif").write_bytes(b"scan")
        (out / "roll_99").mkdir()
        (out / "roll_99" / "notes.txt").write_text("my notes")
        (out / "roll_07").mkdir()
        (out / "roll_07" / "frame_0001.png").write_bytes(b"stale")
        proc = run([PIPELINE, b, "--out-dir", out, "--overwrite"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual((out / "roll_scans" / "scan_01.tif").read_bytes(), b"scan")
        self.assertEqual((out / "roll_99" / "notes.txt").read_text(), "my notes")
        self.assertFalse((out / "roll_07").exists())
        self.assertTrue((out / "roll_01" / "manifest.json").is_file())

    def test_n10_index_header_never_overlaps_next_column(self):
        fonts = [None] + ([DEJAVU_MONO] if DEJAVU_MONO else [])
        for font_path in fonts:
            for size, _row_h, cols in ap.COVER_TABLE_LAYOUTS:
                font, _ = rf.load_font(font_path, size)
                col_w, name_w, dx = ap.cover_table_columns(font, cols, ap.ACTIVE_W - 96)
                self.assertGreater(name_w, 100)
                for word in ("Frames", "00-00"):
                    self.assertLess(dx + rf.text_width(font, word), col_w,
                                    f"{word} overlaps the next column ({font_path}, {size}px, {cols} cols)")

    def test_n12_interrupted_render_is_reported_as_incomplete(self):
        src = self.write("a.txt", "content\n")
        out = self.root / "out"
        self.assertEqual(run([PIPELINE, src, "--out-dir", out]).returncode, 0)
        (out / "archive_index.json").unlink()  # render stopped before the index was written
        proc = run([PIPELINE, src, "--out-dir", out])
        self.assertEqual(proc.returncode, 2)
        self.assertIn("incomplete earlier render", proc.stderr)
        self.assertIn("--overwrite", proc.stderr)
        self.assertNotIn("different archive", proc.stderr)
        self.assertEqual(run([PIPELINE, src, "--out-dir", out, "--overwrite"]).returncode, 0)


class RetestRenderer(Tmp):
    """Glyph check from the font's cmap (N9)."""

    def test_n9_unmapped_combining_marks_are_rejected(self):
        fonts = [None] + ([DEJAVU_MONO] if DEJAVU_MONO else [])
        for font_path in fonts:
            font, name = rf.load_font(font_path, 12)
            if rf.font_codepoints(font) is None:
                continue
            bad = rf.find_unsupported_chars("a\u0342 \u05d0\u05b8 ok", font)
            self.assertIn("\u0342", bad, name)
            self.assertIn("\u05b8", bad, name)
            self.assertEqual(rf.find_unsupported_chars("Žluťoučký kůň Grüße Ωμέγα Привет\t\n", font), [])
        if DEJAVU_MONO:
            cmap = rf.font_codepoints(rf.load_font(DEJAVU_MONO, 12)[0])
            self.assertIn(ord("A"), cmap)
            self.assertNotIn(0x0342, cmap)
            self.assertNotIn(0x05B8, cmap)
        self.assertIsNone(rf._parse_cmap(b"not a font at all"))
        src = self.write("niqqud.txt", "\u05d0\u05b8\n")
        proc = run([PIPELINE, src, "--out-dir", self.root / "arch"])
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertIn("U+05B8", proc.stderr)


class RetestVerify(VerifyBase):
    """Scan verifier cases (N5, N6, N15)."""

    def test_n5_body_with_checksum_or_header_lines_passes(self):
        body = ("Release notes\nSHA256: 0123456789abcdef0123\n"
                "ROLL 01/01 | FR 02/05 | quoted.txt\nend of body\n")
        src = self.write("src/quote.txt", body)
        out = self.root / "q"
        self.assertEqual(run([PIPELINE, src, "--out-dir", out, "--frames-per-roll", "5"]).returncode, 0)
        manifest = out / "roll_01" / "manifest.json"
        frame = json.loads(manifest.read_text())["frames"][1]
        expected = (out / "roll_01" / frame["text_file"]).read_text(encoding="utf-8")
        footer = f"SHA256: {frame['text_sha256'][:16]}"
        proc, rep = self.verify(out / "roll_01" / "frame_0002.png", manifest, 2,
                                f"{frame['label']}\n{expected}\n{footer}\n")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(rep["result"], "PASS")
        self.assertEqual(rep["cer"], 0.0)

    def test_n6_roll_index_with_ocr_blank_lines_passes(self):
        self.assertEqual(vs.normalize_text("a\n\n  \nb  c\n\n"), "a\nb c")
        sources = [self.write(f"src/f{i:02d}.txt", f"file {i}\n") for i in range(20)]
        out = self.root / "idx"
        proc = run([PIPELINE, *sources, "--out-dir", out])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        manifest = out / "roll_01" / "manifest.json"
        expected = (out / "roll_01" / "frame_0001.txt").read_text(encoding="utf-8")
        ocr = "\n\n".join(expected.splitlines()) + "\n\n"  # OCR puts blank lines between rows
        proc, rep = self.verify(out / "roll_01" / "frame_0001.png", manifest, 1, ocr)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(rep["result"], "PASS")
        self.assertEqual(rep["cer"], 0.0)

    def test_n15_edit_distance_is_exact_and_fast(self):
        import random
        rnd = random.Random(15)
        for _ in range(400):
            a = "".join(rnd.choice("ab c\n") for _ in range(rnd.randint(0, 30)))
            b = "".join(rnd.choice("abd c") for _ in range(rnd.randint(0, 30)))
            self.assertEqual(vs.levenshtein(a, b), _dp_levenshtein(a, b), (a, b))
            self.assertEqual(vs.levenshtein(a.split(), b.split()), _dp_levenshtein(a.split(), b.split()))
        ref = "".join(rnd.choice("abcdefghijklmnopqrstuvwxyz0123456789 .,\n") for _ in range(11800))
        hyp = list(ref)
        for _ in range(300):
            pos = rnd.randrange(len(hyp))
            op = rnd.random()
            if op < 0.4:
                hyp[pos] = "#"
            elif op < 0.7:
                hyp.insert(pos, "@")
            else:
                del hyp[pos]
        hyp = "".join(hyp)
        start = time.process_time()
        dist = vs.levenshtein(ref, hyp)
        elapsed = time.process_time() - start
        self.assertLess(elapsed, 1.0)
        self.assertLessEqual(dist, 300)
        self.assertLess(vs.cer(ref, hyp), 0.05)
        # Exact on a slice that the reference DP can still check quickly.
        self.assertEqual(vs.levenshtein(ref[:1500], hyp[:1500]), _dp_levenshtein(ref[:1500], hyp[:1500]))


class RetestCalibration(Tmp):
    """Calibration input validation (N11)."""

    def test_n11_bracket_wide_range_and_file_output(self):
        proc = run([BRACKET, "--output", self.root / "b", "--exposure-min", "1e-5", "--exposure-max", "100"])
        self.assertEqual(proc.returncode, 2)
        self.assertNotIn("Traceback", proc.stderr)
        self.assertIn("--exposure-min", proc.stderr)
        afile = self.write("plain.txt", "x")
        proc = run([BRACKET, "--output", afile])
        self.assertEqual(proc.returncode, 2)
        self.assertNotIn("Traceback", proc.stderr)
        self.assertEqual(eb.ev_steps([0.0, 0.0, 1.0]), [])

    def test_n11_chart_unwritable_path_and_spokes(self):
        blocker = self.write("blocker", "x")
        chart = SOFTWARE / "calibration" / "generate_test_chart.py"
        proc = run([chart, "--output", blocker / "chart.png"])
        self.assertEqual(proc.returncode, 2)
        self.assertNotIn("Traceback", proc.stderr)
        for spokes in ("0", "-3"):
            proc = run([chart, "--output", self.root / "c.png", "--spokes", spokes])
            self.assertEqual(proc.returncode, 2, spokes)
            self.assertNotIn("Traceback", proc.stderr)


if __name__ == "__main__":
    unittest.main()



# --------------------------------------------------------------------------
# Production-candidate report (report 3): P1-P5 (P6 is a drawing)
# --------------------------------------------------------------------------
def _find_font(*patterns, exclude=("Italic",)):
    import glob
    for pattern in patterns:
        for path in sorted(glob.glob(pattern, recursive=True)):
            if not any(x in path for x in exclude):
                return path
    return None


JETBRAINS_MONO = _find_font("/usr/share/fonts/**/JetBrainsMono-Regular.ttf",
                            "/usr/share/fonts/**/JetBrainsMono*.ttf")
CJK_FONT = _find_font("/usr/share/fonts/**/NotoSansCJK-Regular.ttc", "/usr/share/fonts/**/wqy-zenhei.ttc",
                      "/usr/share/fonts/**/NotoSansCJK*.ttc", "/usr/share/fonts/**/*CJK*.otf")
NOTO_SANS_MONO = _find_font("/usr/share/fonts/**/NotoSansMono-Regular.ttf",
                            "/usr/share/fonts/**/NotoSansMono*.ttf")
CJK_TEXT = ("中文测试，这是一段很长的中文段落，用来检查宽字符的换行。" * 12 + "\n"
            + "第二段：漢字と日本語のテキストも同じように扱われます。" * 8 + "\n")


class FakeWideFont:
    """Font stand-in: ASCII 10 px, CJK 20 px wide (no Raqm, no files)."""

    def getlength(self, s, **_kw):
        return float(sum(20 if ord(c) >= 0x2E80 else 10 for c in s))


def _render(font, text, size=(300, 80), features=None, xy=(5, 5)):
    from PIL import ImageDraw
    img = Image.new("L", size, 0)
    d = ImageDraw.Draw(img)
    if features is False:
        d.text(xy, text, font=font, fill=255)
    else:
        rf.draw_text(d, xy, text, font, fill=255)
    return img


class ReportThreeLigatures(Tmp):
    """P1: OpenType ligatures and contextual alternates are switched off."""

    def test_p1_features_passed_only_with_raqm(self):
        font = rf.load_font(DEJAVU_MONO, 20)[0]
        calls = []

        class Recorder:
            def text(self, xy, text, **kw):
                calls.append(kw)

        orig = rf.RAQM
        try:
            rf.RAQM = True
            rf.draw_text(Recorder(), (0, 0), "a != b", font, fill=255)
            if font.__class__.__name__ == "FreeTypeFont" and getattr(font, "layout_engine", None) == 1:
                self.assertEqual(calls[-1]["features"], ["-liga", "-calt"])
            rf.RAQM = False
            rf.draw_text(Recorder(), (0, 0), "a != b", font, fill=255)
            self.assertNotIn("features", calls[-1])
            self.assertEqual(rf.text_kwargs(font), {})
        finally:
            rf.RAQM = orig

    @unittest.skipUnless(rf.RAQM, "Pillow without Raqm draws no ligatures")
    def test_p1_every_draw_call_disables_ligatures(self):
        from PIL import ImageDraw, ImageFont
        seen = []
        orig_text = ImageDraw.ImageDraw.text

        def spy(draw, xy, text, *a, **kw):
            font = kw.get("font")
            if isinstance(font, ImageFont.FreeTypeFont) and font.layout_engine == ImageFont.Layout.RAQM:
                seen.append((text, kw.get("features")))
            return orig_text(draw, xy, text, *a, **kw)

        src = self.write("code.txt", "if (a != b && c -> d) { i++; }\n")
        ImageDraw.ImageDraw.text = spy
        try:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(ap.main([str(src), "--out-dir", str(self.root / "arch")]), 0)
                self.assertEqual(rf.main([str(src), "-o", str(self.root / "frames"), "--checksum"]), 0)
                self.assertEqual(eb.main(["--frames", "4", "--output", str(self.root / "br")]), 0)
                self.assertEqual(gtc.main(["--output", str(self.root / "chart.png")]), 0)
        finally:
            ImageDraw.ImageDraw.text = orig_text
        self.assertGreater(len(seen), 20)
        bad = [t for t, f in seen if f != ["-liga", "-calt"]]
        self.assertEqual(bad, [], "draw.text calls without features=['-liga', '-calt']")

    @unittest.skipUnless(JETBRAINS_MONO and rf.RAQM, "JetBrains Mono with Raqm not installed")
    def test_p1_jetbrains_neq_is_two_characters(self):
        font = rf.load_font(JETBRAINS_MONO, 40)[0]
        for pair in ("!=", "->", "&&", "//"):
            drawn = _render(font, pair).tobytes()
            ligature = _render(font, pair, features=False).tobytes()
            self.assertNotEqual(drawn, ligature, f"{pair}: the font has no ligature to disable")
            img = _render(font, pair[0])
            from PIL import ImageDraw
            rf.draw_text(ImageDraw.Draw(img), (5 + rf.text_width(font, pair[0]), 5), pair[1], font, fill=255)
            self.assertEqual(drawn, img.tobytes(), f"{pair} is not drawn as two separate characters")
        self.assertEqual(rf.text_width(font, "!="), 2 * rf.text_width(font, "!"))

    def test_p1_combining_accents_still_render(self):
        font = rf.load_font(DEJAVU_MONO, 40)[0]
        e, accented = _render(font, "e"), _render(font, "e\u0301")
        self.assertNotEqual(e.tobytes(), accented.tobytes())
        self.assertLess(accented.getbbox()[1], e.getbbox()[1], "accent not drawn above the e")
        self.assertEqual(rf.text_width(font, "cafe\u0301"), rf.text_width(font, "cafe"))
        if DEJAVU_MONO:  # DejaVu has no ligatures: output identical to plain Pillow
            self.assertEqual(_render(font, "cafe\u0301 != ->").tobytes(),
                             _render(font, "cafe\u0301 != ->", features=False).tobytes())


class ReportThreeWideCharacters(Tmp):
    """P2: lines are wrapped by measured width; nothing runs off a tile."""

    def test_p2_wide_glyphs_wrap_by_pixel_width(self):
        tiles = [rf.TileArea(0, 0, 0, 0, cols=10, rows=4, width_px=100),
                 rf.TileArea(0, 1, 0, 0, cols=10, rows=4, width_px=100)]
        text = "ab " + "中" * 23 + " cd\nxy\n"
        font = FakeWideFont()
        for wrap in ("word", "char"):
            pages = rf.paginate(text, tiles, wrap, 4, font)
            lines = [ln for page in pages for tl in page for ln in tl]
            self.assertTrue(all(font.getlength(ln) <= 100 for ln in lines), (wrap, lines))
            self.assertEqual(rf.overflowing_lines(pages, tiles, font), [])
            self.assertEqual("".join(lines).replace(" ", ""), text.replace("\n", "").replace(" ", ""))
        # Without measuring (old behaviour) the CJK lines would be 10 cells = 200 px.
        old = rf.paginate(text, tiles, "char", 4)
        self.assertTrue(rf.overflowing_lines(old, tiles, font))
        with self.assertRaises(ValueError):
            rf.check_pages_fit(old, tiles, font)

    def test_p2_glyph_wider_than_tile_is_refused(self):
        tiles = [rf.TileArea(0, 0, 0, 0, cols=10, rows=4, width_px=15)]
        with self.assertRaisesRegex(ValueError, "wider than the 15 px"):
            rf.paginate("a中b", tiles, "word", 4, FakeWideFont())

    def test_p2_monospace_wrapping_unchanged(self):
        font = rf.load_font(DEJAVU_MONO, 12)[0]
        args = rf.argparse.Namespace(cols=2, rows=3, tile_w=256, tile_h=256, margin=6)
        char_w, line_h = rf.cell_metrics(font, 1.0)
        tiles = rf.build_tiles(args, char_w, line_h, line_h + 4, line_h + 4)
        text = ("def f(x):\n    if x != 0:\n        return x -> y  # Žluťoučký kůň e\u0301\n\n   \n"
                + "lorem ipsum dolor sit amet " * 40 + "\n" + "x" * 150 + "\n") * 3
        for wrap in ("word", "char"):
            self.assertEqual(rf.paginate(text, tiles, wrap, 4, font), rf.paginate(text, tiles, wrap, 4), wrap)
        lines = [ln for page in rf.paginate(text, tiles, "word", 4, font) for tl in page for ln in tl]
        self.assertIn("    if x != 0:", lines)
        self.assertIn("   ", lines)

    @unittest.skipUnless(CJK_FONT, "no CJK font installed")
    def test_p2_cjk_renderer_and_pipeline_lose_nothing(self):
        src = self.write("cjk.txt", CJK_TEXT)
        font = rf.load_font(CJK_FONT, 20)[0]
        tile_w = 1620 - 2 * 24
        expected = CJK_TEXT.replace("\n", "")
        # Archive pipeline: frame text files rebuild the input, every line fits.
        out = self.root / "arch"
        proc = run([PIPELINE, src, "--out-dir", out, "--font", CJK_FONT, "--font-size", "20"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        texts = sorted((out / "roll_01").glob("frame_*.txt"))[1:]  # skip the roll index
        lines = [ln for t in texts for ln in t.read_text(encoding="utf-8").split("\n")]
        self.assertEqual("".join(lines), expected)
        self.assertTrue(all(rf.text_width(font, ln) <= tile_w for ln in lines))
        self.assertGreater(max(len(ln) for ln in lines), 40)
        # Standalone renderer: same pagination, same check.
        proc = run([RENDERER, src, "-o", self.root / "frames", "--font", CJK_FONT, "--font-size", "20"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        args = rf.argparse.Namespace(cols=1, rows=1, tile_w=1620, tile_h=1080, margin=24)
        char_w, line_h = rf.cell_metrics(font, 1.0)
        tiles = rf.build_tiles(args, char_w, line_h, line_h + 4, line_h + 4)
        pages = rf.paginate(CJK_TEXT, tiles, "word", 4, font)
        self.assertEqual(rf.overflowing_lines(pages, tiles, font), [])
        self.assertEqual("".join(ln for p in pages for tl in p for ln in tl), expected)
        self.assertTrue(rf.overflowing_lines(rf.paginate(CJK_TEXT, tiles, "word", 4), tiles, font),
                        "test text no longer exercises wide characters")

    @unittest.skipUnless(NOTO_SANS_MONO, "Noto Sans Mono not installed")
    def test_p2_noto_wide_latin_fits(self):
        src = self.write("dz.txt", "\u01c4" * 300 + "\n")
        out = self.root / "arch"
        proc = run([PIPELINE, src, "--out-dir", out, "--font", NOTO_SANS_MONO])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        font = rf.load_font(NOTO_SANS_MONO, 12)[0]
        lines = (out / "roll_01" / "frame_0002.txt").read_text(encoding="utf-8").split("\n")
        self.assertEqual("".join(lines), "\u01c4" * 300)
        self.assertTrue(all(rf.text_width(font, ln) <= 1620 - 48 for ln in lines))


class ReportThreeInvisibleCharacters(Tmp):
    """P4: U+2028, U+2029 and U+FFFC are refused cleanly."""

    def test_p4_separators_and_blank_glyphs_refused(self):
        fonts = [DEJAVU_MONO] + ([NOTO_SANS_MONO] if NOTO_SANS_MONO else [])
        for font_path in fonts:
            font = rf.load_font(font_path, 12)[0]
            bad = rf.find_unsupported_chars("a\u2028b\u2029c", font)
            self.assertEqual(bad, ["\u2028", "\u2029"], font_path)
            self.assertEqual(rf.find_unsupported_chars("cafe\u0301 \u00e9 x\ty\n", font), [], font_path)
        self.assertIn("\ufffc", rf.find_unsupported_chars("x\ufffc", rf.load_font(DEJAVU_MONO, 12)[0]))
        for ch in ("\u2028", "\u2029", "\ufffc"):
            src = self.write(f"u{ord(ch):04x}.txt", f"before{ch}after\n")
            for cmd in ([PIPELINE, src, "--out-dir", self.root / f"a{ord(ch):x}", "--font", DEJAVU_MONO],
                        [RENDERER, src, "-o", self.root / f"r{ord(ch):x}", "--font", DEJAVU_MONO]):
                proc = run(cmd)
                self.assertEqual(proc.returncode, 2, proc.stderr)
                self.assertIn(f"U+{ord(ch):04X}", proc.stderr)
                self.assertNotIn("Traceback", proc.stderr)
        if NOTO_SANS_MONO:
            src = self.write("zp.txt", "x\u2029y\n")
            proc = run([PIPELINE, src, "--out-dir", self.root / "noto", "--font", NOTO_SANS_MONO])
            self.assertEqual(proc.returncode, 2, proc.stderr)
            self.assertNotIn("raqm_layout", proc.stderr)
        src = self.write("accent.txt", "cafe\u0301\n")
        proc = run([PIPELINE, src, "--out-dir", self.root / "ok", "--font", DEJAVU_MONO])
        self.assertEqual(proc.returncode, 0, proc.stderr)


class ReportThreeOverwrite(Tmp):
    """P5: --overwrite never deletes user files or real shooting progress."""

    def setUp(self):
        super().setUp()
        self.a = self.write("a.txt", "first\n")
        self.b = self.write("b.txt", "second\n")
        self.out = self.root / "out"
        self.assertEqual(run([PIPELINE, self.a, "--out-dir", self.out]).returncode, 0)

    def overwrite(self):
        return run([PIPELINE, self.b, "--out-dir", self.out, "--overwrite"])

    def test_p5_user_files_block_overwrite(self):
        for rel in ("scans/neg.tif", "notes.md"):
            path = self.out / "roll_01" / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"precious")
            proc = self.overwrite()
            self.assertEqual(proc.returncode, 2, proc.stderr)
            self.assertIn(rel.split("/")[0], proc.stderr)
            self.assertIn("did not write", proc.stderr)
            self.assertNotIn("Traceback", proc.stderr)
            self.assertEqual(path.read_bytes(), b"precious")
            self.assertTrue((self.out / "roll_01" / "manifest.json").is_file())
            shutil_rm = path.parent if rel.startswith("scans") else path
            if shutil_rm.is_dir():
                import shutil
                shutil.rmtree(shutil_rm)
            else:
                shutil_rm.unlink()
        self.assertEqual(self.overwrite().returncode, 0)

    def test_p5_hardware_progress_blocks_overwrite(self):
        state = self.out / "roll_01" / "sequencer_state.json"
        state.write_text(json.dumps({"backend": "rpi", "is_dry_run": False, "completed_frames": [1, 2],
                                     "shutter_releases": 3}))
        proc = self.overwrite()
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertIn("real shooting progress", proc.stderr)
        self.assertIn("rpi", proc.stderr)
        self.assertTrue(state.is_file())
        # A dry-run state is no film progress: overwrite proceeds.
        state.unlink()
        proc = run([PIPELINE, self.a, "--out-dir", self.out, "--run-sequencer"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(json.loads(state.read_text())["backend"], "dry-run")
        proc = self.overwrite()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertFalse(state.exists())


class ReportThreeResume(Tmp):
    """P3: --resume skips a full roll with unshot frames and moves on."""

    def test_p3_resume_moves_past_exhausted_roll(self):
        _a, tiles, _p, *_ = ap.paginate_file("x", rf.load_font(None, 12)[0], 12)
        per_page = tiles[0].rows
        src = self.write("long.txt", "".join(f"line {i}\n" for i in range(6 * per_page)))
        out = self.root / "arch"
        fpr = 3
        proc = run([PIPELINE, src, "--out-dir", out, "--frames-per-roll", fpr, "--film-capacity", fpr])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue((out / "roll_03" / "manifest.json").is_file())
        self.assertFalse((out / "roll_04").exists())
        roll1 = out / "roll_01"
        st = roll1 / "sequencer_state.json"
        seq = [*map(str, ["--manifest", roll1 / "manifest.json", "--backend", "dry-run", "--state-file", st,
                          "--mode", "dark-shroud", "--max-frames", fpr]), "--quiet"]
        with Interrupt("display", 2), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(sequencer.main(seq), 1)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(sequencer.main([*seq, "--resume"]), 3)
        unshot = json.loads(st.read_text())["unshot_frames"]
        self.assertEqual(unshot, [3])
        self.assertEqual(ap.roll_state(roll1, "dark-shroud", "dry-run", fpr)[0], "exhausted")

        for roll in ("roll_02", "roll_03"):
            proc = run([PIPELINE, src, "--out-dir", out, "--frames-per-roll", fpr, "--film-capacity", fpr,
                        "--run-sequencer", "--resume"])
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("roll 01 is full", proc.stderr)
            self.assertIn("frame(s) 3 were never shot", proc.stderr)
            self.assertIn(f"{roll}/manifest.json", proc.stdout)
            done = json.loads((out / roll / "sequencer_state.json").read_text())["completed_frames"]
            self.assertEqual(done, [1, 2, 3])
        proc = run([PIPELINE, src, "--out-dir", out, "--frames-per-roll", fpr, "--film-capacity", fpr,
                        "--run-sequencer", "--resume"])
        self.assertEqual(proc.returncode, 3, proc.stderr)
        self.assertIn("some frames were never shot", proc.stderr)
        self.assertIn("--start-frame 3", proc.stderr)
        # The documented way to shoot the leftovers on a fresh roll.
        left = self.root / "leftover_state.json"
        with contextlib.redirect_stderr(io.StringIO()):
            rc = sequencer.main(["--manifest", str(roll1 / "manifest.json"), "--start-frame", "3",
                                 "--state-file", str(left), "--new-state", "--quiet"])
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(left.read_text())["completed_frames"], [3])
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(sequencer.main(["--manifest", str(roll1 / "manifest.json"),
                                             "--start-frame", "9", "--quiet"]), 2)


# ---------------------------------------------------------------------------
# Release-candidate report (report 4): Q1-Q7
# ---------------------------------------------------------------------------

class ReportFourLeftovers(Tmp):
    """Q1/Q2: a full roll with frames missing is skipped by --resume, and the
    reported leftovers are every manifest frame not in completed_frames."""

    FPR = 4

    def make_archive(self):
        _a, tiles, _p, *_ = ap.paginate_file("x", rf.load_font(None, 12)[0], 12)
        per_page = tiles[0].rows
        # 3 content pages per roll x 3 rolls
        src = self.write("long.txt", "".join(f"line {i}\n" for i in range(9 * per_page)))
        out = self.root / "my out"  # a space in the path also covers Q6
        proc = self.pipeline(src, out)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue((out / "roll_03" / "manifest.json").is_file())
        self.assertFalse((out / "roll_04").exists())
        return src, out

    def pipeline(self, src, out, *extra):
        return run([PIPELINE, src, "--out-dir", out, "--frames-per-roll", self.FPR,
                    "--film-capacity", self.FPR, *extra])

    def roll_seq(self, roll_dir, *extra):
        return [*map(str, ["--manifest", roll_dir / "manifest.json", "--backend", "dry-run",
                           "--state-file", roll_dir / "sequencer_state.json", "--mode", "dark-shroud",
                           "--max-frames", self.FPR, *extra]), "--quiet"]

    def finish_and_recover(self, src, out, roll1, expect_missing):
        manifest_frames = [f["index"] for f in json.loads((roll1 / "manifest.json").read_text())["frames"]]
        for roll in ("roll_02", "roll_03"):
            proc = self.pipeline(src, out, "--run-sequencer", "--resume")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("roll 01 is full", proc.stderr)
            self.assertIn(f"frame(s) {sequencer.format_frames(expect_missing)} were never shot", proc.stderr)
            self.assertIn(f"{roll}/manifest.json", proc.stdout)
            done = json.loads((out / roll / "sequencer_state.json").read_text())["completed_frames"]
            self.assertEqual(done, [1, 2, 3, 4])
        proc = self.pipeline(src, out, "--run-sequencer", "--resume")
        self.assertEqual(proc.returncode, 3, proc.stderr)
        self.assertIn("some frames were never shot", proc.stderr)
        line = next(ln for ln in proc.stderr.splitlines() if ln.strip().startswith("roll 01:"))
        cmd = shlex.split(line.split("->", 1)[1])
        self.assertEqual(cmd[:2], ["python", "software/sequencer/sequencer.py"])
        self.assertEqual(cmd[cmd.index("--manifest") + 1], str(roll1 / "manifest.json"))
        self.assertIn("--start-frame", cmd)
        self.assertEqual(cmd[cmd.index("--start-frame") + 1], str(expect_missing[0]))
        state = json.loads((roll1 / "sequencer_state.json").read_text())
        completed = set(state["completed_frames"])
        self.assertEqual(sorted(completed | set(expect_missing)), manifest_frames)
        self.assertFalse(completed & set(expect_missing))
        # The sequencer itself records the full list of frames not on film.
        self.assertEqual(state["remaining_frames"], expect_missing)
        # Running the printed command (on dry-run) puts every missing frame on film.
        cmd[cmd.index("--backend") + 1] = "dry-run"
        rec = subprocess.run([sys.executable, *cmd[1:], "--quiet"], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(rec.returncode, 0, rec.stderr)
        left = json.loads(Path(cmd[cmd.index("--state-file") + 1]).read_text())["completed_frames"]
        self.assertEqual(left, expect_missing)
        self.assertEqual(sorted(completed | set(left)), manifest_frames)

    def test_q2_interrupted_last_frame_resume_moves_on(self):
        src, out = self.make_archive()
        roll1 = out / "roll_01"
        with Interrupt("display", 4), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(sequencer.main(self.roll_seq(roll1)), 1)
        data = json.loads((roll1 / "sequencer_state.json").read_text())
        self.assertEqual(data["completed_frames"], [1, 2, 3])
        self.assertEqual(data["shutter_releases"], 4)
        self.assertEqual(data["unshot_frames"], [])  # the sequencer never got to write it
        self.assertEqual(data["remaining_frames"], [4])
        self.assertEqual(ap.roll_state(roll1, "dark-shroud", "dry-run", self.FPR)[0], "exhausted")
        self.finish_and_recover(src, out, roll1, [4])

    def test_q1_second_interruption_reports_every_missing_frame(self):
        src, out = self.make_archive()
        roll1 = out / "roll_01"
        with Interrupt("display", 3), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(sequencer.main(self.roll_seq(roll1)), 1)
        # Resume: one release left, frame 3 planned, frame 4 postponed; interrupt frame 3 again.
        with Interrupt("display", 1), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(sequencer.main(self.roll_seq(roll1, "--resume")), 1)
        data = json.loads((roll1 / "sequencer_state.json").read_text())
        self.assertEqual(data["completed_frames"], [1, 2])
        self.assertEqual(data["unshot_frames"], [4])  # incomplete on its own
        self.assertEqual(data["remaining_frames"], [3, 4])
        self.assertEqual(ap.roll_missing_frames(roll1), [3, 4])
        self.finish_and_recover(src, out, roll1, [3, 4])

    def test_q1_non_contiguous_leftovers_use_frames_list(self):
        out = self.root / "arch"
        roll = out / "roll_01"
        manifest = make_manifest(roll, 5)
        cmd = ap.recovery_command(out, 1, [3, 5], 36)
        self.assertNotIn("--start-frame", cmd)
        self.assertEqual(cmd[cmd.index("--frames") + 1], "3,5")
        self.assertEqual(ap.recovery_command(out, 1, [4, 5], 36)[4:6], ["--start-frame", "4"])
        st = self.root / "left.json"
        with contextlib.redirect_stderr(io.StringIO()):
            rc = sequencer.main(["--manifest", str(manifest), "--frames", "3,5", "--state-file", str(st),
                                 "--quiet"])
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(st.read_text())["completed_frames"], [3, 5])
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(sequencer.main(["--manifest", str(manifest), "--frames", "3,9", "--quiet"]), 2)
            self.assertEqual(sequencer.main(["--manifest", str(manifest), "--frames", "3", "--start-frame",
                                             "3", "--quiet"]), 2)
            self.assertEqual(sequencer.main(["--manifest", str(manifest), "--frames", "x", "--quiet"]), 2)
        self.assertEqual(sequencer.parse_frame_list("3, 5-7"), {3, 5, 6, 7})


class ReportFourFilmCapacity(Tmp):
    """Q3: --frames-per-roll 35 with the default --film-capacity 36 keeps a spare release."""

    def test_q3_spare_release_lets_interrupted_roll_finish(self):
        _a, tiles, _p, *_ = ap.paginate_file("x", rf.load_font(None, 12)[0], 12)
        per_page = tiles[0].rows
        src = self.write("long.txt", "".join(f"line {i}\n" for i in range(34 * per_page)))
        out = self.root / "arch"
        proc = run([PIPELINE, src, "--out-dir", out, "--frames-per-roll", "35"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("film capacity: 36", proc.stdout)
        roll1 = out / "roll_01"
        manifest = json.loads((roll1 / "manifest.json").read_text())
        self.assertEqual(len(manifest["frames"]), 35)
        self.assertEqual(manifest["film_capacity"], 36)
        self.assertEqual(json.loads((out / "archive_index.json").read_text())["film_capacity"], 36)
        seq = [*map(str, ["--manifest", roll1 / "manifest.json", "--backend", "dry-run", "--state-file",
                          roll1 / "sequencer_state.json", "--mode", "dark-shroud", "--max-frames", 36]), "--quiet"]
        with Interrupt("display", 10), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(sequencer.main(seq), 1)
        proc = run([PIPELINE, src, "--out-dir", out, "--frames-per-roll", "35", "--run-sequencer", "--resume"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        cmd_line = next(ln for ln in proc.stdout.splitlines() if ln.startswith("sequencer:"))
        self.assertIn("--max-frames 36", cmd_line)
        data = json.loads((roll1 / "sequencer_state.json").read_text())
        self.assertEqual(data["completed_frames"], list(range(1, 36)))
        self.assertEqual(data["shutter_releases"], 36)
        self.assertEqual(data["remaining_frames"], [])

    def test_q3_film_capacity_validation(self):
        src = self.write("a.txt", "content\n")
        for cap in ("35", "0", "-1"):
            proc = run([PIPELINE, src, "--out-dir", self.root / "o", "--frames-per-roll", "36",
                        "--film-capacity", cap])
            self.assertEqual(proc.returncode, 2, proc.stderr)
            self.assertIn("--film-capacity", proc.stderr)
            self.assertNotIn("Traceback", proc.stderr)
        proc = run([PIPELINE, src, "--out-dir", self.root / "o", "--frames-per-roll", "20",
                    "--film-capacity", "24", "--run-sequencer"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("--max-frames 24", proc.stdout)

    def test_q3_older_archive_without_capacity_resumes(self):
        src = self.write("a.txt", "content\n")
        out = self.root / "old"
        self.assertEqual(run([PIPELINE, src, "--out-dir", out, "--film-capacity", "40"]).returncode, 0)
        # Recorded capacity is reused when not given again.
        proc = run([PIPELINE, src, "--out-dir", out, "--run-sequencer"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("--max-frames 40", proc.stdout)
        # Simulate an archive rendered before film_capacity existed.
        index_path = out / "archive_index.json"
        index = json.loads(index_path.read_text())
        index.pop("film_capacity")
        index_path.write_text(json.dumps(index))
        for roll in out.glob("roll_*/manifest.json"):
            m = json.loads(roll.read_text())
            m.pop("film_capacity")
            roll.write_text(json.dumps(m))
        proc = run([PIPELINE, src, "--out-dir", out, "--run-sequencer", "--resume"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("older version", proc.stderr)
        self.assertIn("all rolls already completed", proc.stdout)
        self.assertEqual(json.loads(index_path.read_text())["film_capacity"], 36)


class ReportFourFont(Tmp):
    """Q4: an existing but unloadable --font file warns before falling back."""

    def test_q4_unloadable_font_warns(self):
        bad = self.write("broken.ttf", "")
        rf._FONT_WARNED.discard(str(bad))
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            _font, name = rf.load_font(str(bad), 12)
        self.assertNotEqual(name, str(bad))
        self.assertIn("cannot be loaded", err.getvalue())
        self.assertIn(str(bad), err.getvalue())
        src = self.write("a.txt", "hello\n")
        proc = run([RENDERER, src, "--output", self.root / "frames", "--font", bad])
        self.assertIn("cannot be loaded", proc.stderr)
        proc = run([PIPELINE, src, "--out-dir", self.root / "arch", "--font", bad])
        self.assertIn("cannot be loaded", proc.stderr)

    def test_q4_readme_fallback_order_matches_code(self):
        readme = (SOFTWARE / "README.md").read_text(encoding="utf-8")
        self.assertFalse("falls back to DejaVu Sans Mono / Liberation Mono / Menlo" in readme)
        self.assertIn("JetBrains Mono, IBM Plex Mono", readme)


class ReportFourOverwrite(Tmp):
    """Q5: --overwrite refuses damaged/legacy state files and unlisted frame files."""

    def setUp(self):
        super().setUp()
        self.a = self.write("a.txt", "first\n")
        self.b = self.write("b.txt", "second\n")
        self.out = self.root / "out"
        self.assertEqual(run([PIPELINE, self.a, "--out-dir", self.out]).returncode, 0)
        self.state = self.out / "roll_01" / "sequencer_state.json"

    def overwrite(self):
        return run([PIPELINE, self.b, "--out-dir", self.out, "--overwrite"])

    def assert_refused(self, *needles):
        proc = self.overwrite()
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertIn("--overwrite refused", proc.stderr)
        for n in needles:
            self.assertIn(n, proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)
        self.assertTrue((self.out / "roll_01" / "manifest.json").is_file())

    def test_q5_damaged_state_blocks_overwrite(self):
        self.state.write_text('{"backend": "rpi", "completed_frames": [1, 2], "shutter_rel')
        self.assert_refused("cannot be read")
        self.assertTrue(self.state.is_file())

    def test_q5_legacy_state_without_backend_blocks_overwrite(self):
        self.state.write_text(json.dumps({"completed_frames": [1], "shutter_releases": 1}))
        self.assert_refused("not which backend")
        self.state.write_text(json.dumps({"completed_frames": [], "shutter_releases": 2}))
        self.assert_refused("not which backend")
        # No progress recorded: nothing on film, overwrite proceeds.
        self.state.write_text(json.dumps({"completed_frames": [], "shutter_releases": 0}))
        self.assertEqual(self.overwrite().returncode, 0)

    def test_q5_unlisted_frame_file_blocks_overwrite(self):
        extra = self.out / "roll_01" / "frame_0099.png"
        extra.write_bytes(b"user scan")
        self.assert_refused("frame_0099.png", "did not write")
        self.assertEqual(extra.read_bytes(), b"user scan")
        extra.unlink()
        # Clean archive and dry-run state still overwrite.
        self.assertEqual(run([PIPELINE, self.a, "--out-dir", self.out, "--run-sequencer"]).returncode, 0)
        self.assertEqual(self.overwrite().returncode, 0)
        self.assertFalse(self.state.exists())


class ReportFourQuoting(Tmp):
    """Q6: the printed leftover command survives paths with spaces."""

    def test_q6_summary_paths_are_quoted(self):
        out = self.root / "my out"
        make_manifest(out / "roll_01", 4)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            ap.print_unshot_summary(out, [(1, [4])], 36)
        line = next(ln for ln in err.getvalue().splitlines() if "roll 01:" in ln)
        args = shlex.split(line.split("->", 1)[1])
        self.assertEqual(args[args.index("--manifest") + 1], str(out / "roll_01" / "manifest.json"))
        self.assertEqual(args[args.index("--state-file") + 1], str(out / "leftover_roll_01_state.json"))
        self.assertEqual(args[args.index("--start-frame") + 1], "4")
        self.assertEqual(args[args.index("--max-frames") + 1], "36")


class ReportFourCombining(unittest.TestCase):
    """Q7: a base letter and its combining accents always stay on one line."""

    def test_q7_combining_marks_stay_with_base(self):
        font, _ = rf.load_font(None, 12)
        word = "e\u0301" * 320
        for mode in ("word", "char"):
            lines = rf.wrap_paragraph(word, 80, mode, font, 600)
            self.assertGreater(len(lines), 1)
            self.assertEqual("".join(lines), word)
            for ln in lines:
                self.assertFalse(rf.is_combining_mark(ln[0]), repr(ln[:3]))

    def test_q7_pathological_cluster_still_progresses(self):
        fitter = rf.LineFitter(10)
        s = "a" + "\u0301" * 50
        n = fitter.longest_prefix(s)
        self.assertGreater(n, 0)  # cluster longer than a line: break inside it rather than loop
        self.assertEqual(rf.LineFitter(10).longest_prefix("abcdefghe\u0301\u0302x"), 8)

