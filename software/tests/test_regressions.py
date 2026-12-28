#!/usr/bin/env python3
"""Regression tests for the issues found in the 2026-12-28 repository test.

Each test reproduces one reported failure (ID in the test name) and checks
the fixed behaviour.

SPDX-License-Identifier: MIT
Copyright (c) 2026 Vladimir Rumanko / BLUEGEM
"""

from __future__ import annotations

import json
import os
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
            listed = [ln for ln in lines if ln.startswith("file_")]
            if n <= 35:
                self.assertEqual(len(listed), n)
            else:
                self.assertTrue(any(ln.startswith("+") and "more" in ln for ln in lines))
                self.assertEqual(len(listed) + int(next(ln for ln in lines if ln.startswith("+"))
                                                   .split()[0][1:]), n)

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


class RPiRegressions(Tmp):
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
class VerifyRegressions(Tmp):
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


if __name__ == "__main__":
    unittest.main()
