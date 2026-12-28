#!/usr/bin/env python3
"""Tests for software/verify_scan.py.

SPDX-License-Identifier: MIT
Copyright (c) 2026 Vladimir Rumanko / BLUEGEM
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageEnhance, ImageOps

ROOT = Path(__file__).resolve().parents[2]
SOFTWARE = ROOT / "software"
VERIFY = SOFTWARE / "verify_scan.py"
PIPELINE = SOFTWARE / "archive_pipeline.py"
sys.path.insert(0, str(SOFTWARE))
sys.path.insert(0, str(SOFTWARE / "renderer"))

import archive_pipeline as ap  # noqa: E402
import verify_scan as vs  # noqa: E402


def run(args):
    return subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True)


class MetricTests(unittest.TestCase):
    def test_exact_match(self):
        self.assertEqual(vs.levenshtein("abc", "abc"), 0)
        self.assertEqual(vs.cer("abc", "abc"), 0.0)
        self.assertEqual(vs.wer("one two", "one two"), 0.0)
        self.assertEqual(vs.line_accuracy("a\nb", "a\nb"), 1.0)

    def test_known_edits(self):
        self.assertEqual(vs.levenshtein("kitten", "sitting"), 3)
        self.assertAlmostEqual(vs.cer("abcd", "abXd"), 0.25)
        self.assertAlmostEqual(vs.wer("one two three", "one too three"), 1 / 3)
        self.assertAlmostEqual(vs.line_accuracy("a\nb\nc", "a\nx\nc"), 2 / 3)

    def test_empty_edges(self):
        self.assertEqual(vs.levenshtein("", ""), 0)
        self.assertEqual(vs.levenshtein("", "abc"), 3)
        self.assertEqual(vs.levenshtein("abc", ""), 3)
        self.assertEqual(vs.cer("", ""), 0.0)
        self.assertEqual(vs.cer("", "abc"), 1.0)
        self.assertEqual(vs.cer("abc", ""), 1.0)
        self.assertEqual(vs.wer("", ""), 0.0)
        self.assertEqual(vs.line_accuracy("", ""), 1.0)

    def test_header_footer_parse(self):
        text = "roll 01 / 02 | fr 02 / 36 | alpha.txt\nbody\nsha256: AbCdEf0123456789\n"
        header = vs.parse_header(text)
        self.assertEqual(header["roll"], 1)
        self.assertEqual(header["frame"], 2)
        self.assertEqual(vs.parse_footer_sha(text), "abcdef0123456789")


class PreprocessTests(unittest.TestCase):
    def test_auto_invert_negative_and_positive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "src"
            src.mkdir()
            (src / "alpha.txt").write_text(("Alpha archival paragraph about film text. " * 30 + "\n") * 4,
                                           encoding="utf-8")
            out = root / "archive"
            proc = run([PIPELINE, src / "alpha.txt", "--title", "Verify", "--out-dir", out,
                        "--frames-per-roll", "5"])
            self.assertEqual(proc.returncode, 0, proc.stderr)
            rendered = out / "roll_01" / "frame_0002.png"
            with Image.open(rendered) as im:
                gray = im.convert("L")
            negative = ImageOps.invert(gray)
            negative = ImageEnhance.Contrast(negative).enhance(0.9)
            neg_path = root / "negative.png"
            negative.save(neg_path)

            clean_pos = vs.preprocess_image(rendered, invert="auto")
            clean_neg = vs.preprocess_image(neg_path, invert="auto")
            text_pts = []
            bg = gray.getpixel((10, 10))
            for y in range(gray.size[1]):
                for x in range(gray.size[0]):
                    if gray.getpixel((x, y)) > 200:
                        text_pts.append((x, y))
                        if len(text_pts) >= 12:
                            break
                if len(text_pts) >= 12:
                    break
            self.assertTrue(text_pts)
            self.assertLess(bg, 40)
            for pt in text_pts:
                self.assertEqual(clean_pos.getpixel(pt), 0)
                self.assertEqual(clean_neg.getpixel(pt), 0)
            self.assertEqual(clean_pos.getpixel((10, 10)), 255)
            self.assertEqual(clean_neg.getpixel((10, 10)), 255)


class CliTests(unittest.TestCase):
    def _prepare(self, root: Path):
        src = root / "src"
        src.mkdir()
        (src / "alpha.txt").write_text(("Alpha archival paragraph about film text. " * 30 + "\n") * 4,
                                       encoding="utf-8")
        out = root / "archive"
        proc = run([PIPELINE, src / "alpha.txt", "--title", "Verify", "--out-dir", out,
                    "--frames-per-roll", "5"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        manifest = out / "roll_01" / "manifest.json"
        data = json.loads(manifest.read_text(encoding="utf-8"))
        frame = next(f for f in data["frames"] if f["index"] == 2)
        text = (src / "alpha.txt").read_text(encoding="utf-8")
        font, _ = ap.rf.load_font(None, 12)
        _a, _t, pages, *_rest = ap.paginate_file(text, font, 12)
        expected = ap.page_text(pages[0])
        self.assertEqual(hashlib.sha256(expected.encode("utf-8")).hexdigest(), frame["text_sha256"])
        expected_path = root / "expected.txt"
        expected_path.write_text(expected, encoding="utf-8")
        ocr = root / "ocr.txt"
        ocr.write_text(
            f"{frame['label']}\n{expected}\nSHA256: {frame['text_sha256'][:16]}\n",
            encoding="utf-8",
        )
        bad = root / "ocr_bad.txt"
        bad.write_text(
            f"{frame['label']}\n" + ("xxxx " * 300) + "\nSHA256: deadbeefdeadbeef\n",
            encoding="utf-8",
        )
        image = out / "roll_01" / "frame_0002.png"
        return image, manifest, expected_path, ocr, bad

    def test_manifest_pass_and_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            image, manifest, expected, ocr, bad = self._prepare(root)
            ok = run([VERIFY, image, "--manifest", manifest, "--frame", "2",
                      "--expected-text", expected, "--ocr-text", ocr,
                      "--report-json", root / "ok.json"])
            self.assertEqual(ok.returncode, 0, ok.stderr + ok.stdout)
            report = json.loads((root / "ok.json").read_text(encoding="utf-8"))
            self.assertTrue(report["passed"])
            self.assertEqual(report["cer"], 0.0)
            self.assertEqual(report["checksum_status"], "match")

            fail = run([VERIFY, image, "--manifest", manifest, "--frame", "2",
                        "--expected-text", expected, "--ocr-text", bad])
            self.assertEqual(fail.returncode, 1, fail.stdout)
            self.assertIn("FAIL", fail.stdout)

    def test_missing_tesseract_or_live_ocr(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            image, manifest, expected, ocr, bad = self._prepare(root)
            if shutil.which("tesseract"):
                proc = run([VERIFY, image, "--manifest", manifest, "--frame", "2",
                            "--expected-text", expected, "--max-cer", "0.15"])
                self.assertIn(proc.returncode, (0, 1), proc.stderr)
                self.assertNotIn("not installed", proc.stderr)
            else:
                proc = run([VERIFY, image, "--manifest", manifest, "--frame", "2",
                            "--expected-text", expected])
                self.assertEqual(proc.returncode, 3)
                self.assertIn("sudo apt install tesseract-ocr", proc.stderr)


if __name__ == "__main__":
    unittest.main()
