#!/usr/bin/env python3
"""Tests for the Raspberry Pi display + GPIO backend.

Runs on a normal Linux box: the framebuffer is a temporary file and GPIO is
a gpiozero MockFactory (or an injected stub if gpiozero is missing).

SPDX-License-Identifier: MIT
Copyright (c) 2026 Vladimir Rumanko / BLUEGEM
"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SEQ_DIR = ROOT / "software" / "sequencer"
sys.path.insert(0, str(SEQ_DIR))

import rpi_display  # noqa: E402
import rpi_gpio  # noqa: E402
import sequencer  # noqa: E402

W, H = 64, 32


def make_png(path: Path, size=(W, H)) -> Image.Image:
    img = Image.new("RGB", size)
    px = img.load()
    for y in range(size[1]):
        for x in range(size[0]):
            px[x, y] = ((x * 7) % 256, (y * 11) % 256, (x * 3 + y * 5) % 256)
    img.save(path)
    return img


def expected_bgra(img: Image.Image) -> bytes:
    return img.convert("RGB").tobytes("raw", "BGRX")


def expected_rgb565(img: Image.Image) -> bytes:
    out = bytearray()
    rgb = img.convert("RGB").tobytes()
    for i in range(0, len(rgb), 3):
        r, g, b = rgb[i], rgb[i + 1], rgb[i + 2]
        v = ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)
        out += v.to_bytes(2, "little")
    return bytes(out)


class FakeFB:
    def __init__(self, tmp: Path, width=W, height=H, bpp=32, stride=None):
        self.dir = tmp
        self.dev = tmp / "fb0"
        self.sysfs = tmp / "sys"
        self.sysfs.mkdir(exist_ok=True)
        self.width = width
        self.height = height
        self.bpp = bpp
        self.stride = stride or width * (bpp // 8)
        (self.sysfs / "virtual_size").write_text(f"{width},{height}\n")
        (self.sysfs / "bits_per_pixel").write_text(f"{bpp}\n")
        (self.sysfs / "stride").write_text(f"{self.stride}\n")
        self.dev.write_bytes(b"\xff" * (self.stride * height))

    def open(self, **kw):
        args = dict(device=str(self.dev), sysfs_dir=str(self.sysfs), manage_console=False)
        args.update(kw)
        return rpi_display.FbdevDisplay(**args)

    def data(self) -> bytes:
        return self.dev.read_bytes()


class FbdevTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.png = self.root / "frame.png"
        self.img = make_png(self.png)

    def tearDown(self):
        self.tmp.cleanup()

    def test_black_is_all_zero_32(self):
        fb = FakeFB(self.root, bpp=32)
        d = fb.open()
        d.display_black()
        self.assertEqual(fb.data(), b"\x00" * (fb.stride * fb.height))
        d.close()

    def test_frame_bgra_exact(self):
        fb = FakeFB(self.root, bpp=32)
        d = fb.open()
        self.assertEqual((d.width, d.height, d.bpp), (W, H, 32))
        d.display_frame(self.png)
        self.assertEqual(fb.data(), expected_bgra(self.img))
        d.close()
        # close blanks the framebuffer
        self.assertEqual(fb.data(), b"\x00" * len(fb.data()))

    def test_frame_rgb565_exact(self):
        fb = FakeFB(self.root, bpp=16)
        d = fb.open()
        d.display_frame(self.png)
        self.assertEqual(fb.data(), expected_rgb565(self.img))
        d.display_black()
        self.assertEqual(fb.data(), b"\x00" * (fb.stride * fb.height))
        d.close()

    def test_rgb565_pure_python_matches(self):
        img = self.img.convert("RGB")
        self.assertEqual(rpi_display._encode_rgb565_python(img), expected_rgb565(img))

    def test_stride_padding(self):
        stride = W * 4 + 16
        fb = FakeFB(self.root, bpp=32, stride=stride)
        d = fb.open()
        d.display_frame(self.png)
        raw = expected_bgra(self.img)
        row = W * 4
        expect = b"".join(raw[y * row:(y + 1) * row] + b"\x00" * 16 for y in range(H))
        self.assertEqual(fb.data(), expect)
        d.close()

    def test_resolution_mismatch_is_clean(self):
        fb = FakeFB(self.root, width=W, height=H, bpp=32)
        d = fb.open()
        before = fb.data()
        big = self.root / "big.png"
        Image.new("RGB", (W + 1, H), (255, 255, 255)).save(big)
        with self.assertRaises(rpi_display.DisplayError) as cm:
            d.display_frame(big)
        self.assertIn("refusing to scale", str(cm.exception))
        self.assertEqual(fb.data(), before)
        d.close()

    def test_rendered_1920x1080_frame(self):
        out = self.root / "rendered"
        subprocess.run(
            [sys.executable, str(ROOT / "software" / "renderer" / "render_frame.py"),
             str(self._text()), "--output", str(out), "--max-frames", "1"],
            check=True, capture_output=True)
        png = sorted(out.glob("frame_*.png"))[0]
        with Image.open(png) as im:
            self.assertEqual(im.size, (1920, 1080))
            img = im.convert("RGB")
        fb = FakeFB(self.root, width=1920, height=1080, bpp=32)
        d = fb.open()
        d.display_frame(png)
        self.assertEqual(fb.data(), expected_bgra(img))
        fb16 = FakeFB(self.root, width=1920, height=1080, bpp=16)
        d16 = fb16.open()
        d16.display_frame(png)
        self.assertEqual(fb16.data(), expected_rgb565(img))
        d.close()
        d16.close()

    def _text(self) -> Path:
        p = self.root / "text.txt"
        p.write_text("OpenFilmText framebuffer test.\nSecond line.\n", encoding="utf-8")
        return p

    def test_missing_device_error(self):
        with self.assertRaises(rpi_display.DisplayError) as cm:
            rpi_display.open_display("fbdev", str(self.root / "no-such-fb"),
                                     sysfs_dir=str(self.root / "no-sys"), manage_console=False)
        self.assertIn("pygame", str(cm.exception))

    def test_rpdisplay_facade(self):
        fb = FakeFB(self.root, bpp=32)
        d = rpi_display.RPiDisplay("fbdev", str(fb.dev), sysfs_dir=str(fb.sysfs), manage_console=False)
        d.display_frame(self.png)
        self.assertEqual(fb.data(), expected_bgra(self.img))
        d.display_black()
        self.assertEqual(fb.data(), b"\x00" * len(fb.data()))
        d.close()


def make_shutter(active_low=False, pin=17):
    factory = rpi_gpio.make_mock_factory()
    if factory is not None:
        sh = rpi_gpio.RPiGPIOShutter(pin=pin, active_low=active_low, pin_factory=factory)
        return sh, factory
    holder = {}

    def dev_factory(pin, active_high, initial):
        dev = rpi_gpio.StubOutputDevice(pin, active_high, initial)
        holder["dev"] = dev
        return dev

    sh = rpi_gpio.RPiGPIOShutter(pin=pin, active_low=active_low, device_factory=dev_factory)
    return sh, holder["dev"]


def physical(sh, factory_or_dev):
    if callable(getattr(factory_or_dev, "pin", None)):
        return bool(factory_or_dev.pin(sh.pin).state)
    # stub stores logical value; derive physical level
    logical = bool(sh.dev.value)
    return logical if sh.dev.active_high else (not logical)


class GpioTests(unittest.TestCase):
    def test_initial_state_released_active_high(self):
        sh, fac = make_shutter(False)
        self.assertFalse(sh.is_asserted)
        self.assertFalse(physical(sh, fac))
        sh.close()

    def test_active_high_levels(self):
        sh, fac = make_shutter(False)
        sh.shutter_open()
        self.assertTrue(sh.is_asserted)
        self.assertTrue(physical(sh, fac))
        sh.shutter_close()
        self.assertFalse(sh.is_asserted)
        self.assertFalse(physical(sh, fac))
        sh.close()

    def test_active_low_levels(self):
        sh, fac = make_shutter(True)
        self.assertFalse(sh.is_asserted)
        self.assertTrue(physical(sh, fac))  # released = pin high when active low
        sh.shutter_open()
        self.assertTrue(sh.is_asserted)
        self.assertFalse(physical(sh, fac))
        sh.shutter_close()
        self.assertFalse(sh.is_asserted)
        self.assertTrue(physical(sh, fac))
        sh.close()

    def test_bulb_open_close(self):
        sh, _ = make_shutter(False)
        sh.shutter_open()
        self.assertTrue(sh.is_asserted)
        time.sleep(0.01)
        self.assertTrue(sh.is_asserted)
        sh.shutter_close()
        self.assertFalse(sh.is_asserted)
        sh.shutter_close()
        self.assertFalse(sh.is_asserted)
        sh.close()

    def test_momentary_trigger(self):
        sh, _ = make_shutter(False)
        seen = []
        orig = sh.dev.on

        def on():
            orig()
            seen.append(sh.is_asserted)

        sh.dev.on = on
        t0 = time.monotonic()
        sh.shutter_trigger(30)
        self.assertGreaterEqual(time.monotonic() - t0, 0.025)
        self.assertEqual(seen, [True])
        self.assertFalse(sh.is_asserted)
        sh.close()

    def test_close_releases_after_exception(self):
        sh, fac = make_shutter(False)
        try:
            with sh:
                sh.shutter_open()
                raise RuntimeError("simulated abort")
        except RuntimeError:
            pass
        self.assertTrue(sh.closed)
        self.assertFalse(sh.is_asserted)
        if callable(getattr(fac, "pin", None)):
            self.assertFalse(bool(fac.pin(sh.pin).state))

    def test_stub_device_records_history(self):
        devs = []

        def factory(pin, active_high, initial):
            d = rpi_gpio.StubOutputDevice(pin, active_high, initial)
            devs.append(d)
            return d

        sh = rpi_gpio.RPiGPIOShutter(pin=17, device_factory=factory)
        sh.shutter_open()
        sh.shutter_close()
        sh.close()
        self.assertEqual(devs[0].history[0], False)
        self.assertIn(True, devs[0].history)
        self.assertFalse(devs[0].value)
        self.assertTrue(devs[0].closed)


class SequencerE2E(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.frames = self.root / "frames"
        self.frames.mkdir()
        self.images = []
        for i in range(2):
            p = self.frames / f"frame_{i+1:04d}.png"
            img = Image.new("RGB", (W, H), (10 + i * 40, 200, 30))
            img.save(p)
            self.images.append(img)
        self.fb = FakeFB(self.root, bpp=32)

    def tearDown(self):
        self.tmp.cleanup()

    def backend(self, active_low=False):
        disp = rpi_display.RPiDisplay("fbdev", str(self.fb.dev), sysfs_dir=str(self.fb.sysfs),
                                      manage_console=False)
        sh, fac = make_shutter(active_low)
        be = sequencer.RPiBackend(display=disp, shutter=sh, verbose=False)
        return be, sh, fac

    def run_seq(self, mode, be):
        return sequencer.main([
            "--backend", "rpi", "--frames-dir", str(self.frames), "--mode", mode,
            "--quiet", "--log", str(self.root / "run.json"), "--time-scale", "0.01",
        ])

    def test_dark_shroud(self):
        be, sh, fac = self.backend()
        # inject via monkeypatch of constructor path: call main with prepared objects
        orig = sequencer.RPiBackend

        def factory(**kw):
            kw["display"] = be.display_obj
            kw["shutter"] = be.shutter_obj
            kw["verbose"] = False
            return orig(**kw)

        sequencer.RPiBackend = factory
        try:
            rc = self.run_seq("dark-shroud", be)
        finally:
            sequencer.RPiBackend = orig
        self.assertEqual(rc, 0)
        self.assertFalse(sh.is_asserted)
        self.assertTrue(sh.closed)
        log = (self.root / "run.json").read_text()
        self.assertIn("SHUTTER_OPEN", log)
        self.assertIn("DISPLAY_FRAME", log)
        self.assertIn('"status": "COMPLETE"', log)

    def test_shutter_timed(self):
        be, sh, fac = self.backend()
        orig = sequencer.RPiBackend

        def factory(**kw):
            kw["display"] = be.display_obj
            kw["shutter"] = be.shutter_obj
            kw["verbose"] = False
            return orig(**kw)

        sequencer.RPiBackend = factory
        try:
            rc = sequencer.main([
                "--backend", "gpio", "--frames-dir", str(self.frames),
                "--mode", "shutter-timed", "--shutter-pulse-ms", "5", "--time-scale", "0.01",
                "--quiet", "--log", str(self.root / "run.json"),
            ])
        finally:
            sequencer.RPiBackend = orig
        self.assertEqual(rc, 0)
        self.assertFalse(sh.is_asserted)
        log = (self.root / "run.json").read_text()
        self.assertIn('"backend": "gpio"', log)
        self.assertIn("EXPOSE", log)

    def test_sigterm_releases_bulb(self):
        be, sh, fac = self.backend()
        orig = sequencer.RPiBackend

        def factory(**kw):
            kw["display"] = be.display_obj
            kw["shutter"] = be.shutter_obj
            kw["verbose"] = False
            return orig(**kw)

        # Abort while the shutter is held: raise from display() during DISPLAY_FRAME
        real_display = be.display

        def boom(self, frame_index, image):
            real_display(frame_index, image)
            os.kill(os.getpid(), signal.SIGTERM)

        orig_display = sequencer.RPiBackend.display
        sequencer.RPiBackend.display = boom
        sequencer.RPiBackend = factory
        try:
            rc = sequencer.main([
                "--backend", "rpi", "--frames-dir", str(self.frames),
                "--mode", "dark-shroud", "--quiet", "--log", str(self.root / "abort.json"),
                "--time-scale", "0.01",
            ])
        finally:
            sequencer.RPiBackend = orig
            sequencer.RPiBackend.display = orig_display
        self.assertEqual(rc, 1)
        self.assertFalse(sh.is_asserted)
        self.assertFalse(physical(sh, fac))
        self.assertEqual(self.fb.data(), b"\x00" * len(self.fb.data()))
        self.assertIn("ABORTED", (self.root / "abort.json").read_text())


if __name__ == "__main__":
    unittest.main()
