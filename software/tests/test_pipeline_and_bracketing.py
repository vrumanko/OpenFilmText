#!/usr/bin/env python3
"""Tests for exposure bracketing, the archival pipeline, and manifest resume.

SPDX-License-Identifier: MIT
Copyright (c) 2026 Vladimir Rumanko / BLUEGEM
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SOFTWARE = ROOT / "software"
BRACKET = SOFTWARE / "calibration" / "exposure_bracket.py"
PIPELINE = SOFTWARE / "archive_pipeline.py"
SEQUENCER = SOFTWARE / "sequencer" / "sequencer.py"
RENDERER = SOFTWARE / "renderer" / "render_frame.py"


def run(args, **kw):
    return subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True, **kw)


class BracketTests(unittest.TestCase):
    def test_default_roll(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "bracket"
            proc = run([BRACKET, "--output", out])
            self.assertEqual(proc.returncode, 0, proc.stderr)
            pngs = sorted(out.glob("frame_*.png"))
            self.assertEqual(len(pngs), 36)
            manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["roll_number"], 1)
            self.assertEqual(len(manifest["frames"]), 36)
            colors = set()
            for item in manifest["frames"]:
                self.assertIn("index", item)
                self.assertIn("file", item)
                self.assertIn("exposure_s", item)
                self.assertGreater(item["exposure_s"], 0)
                self.assertIn("label", item)
                self.assertEqual(len(item["sha256"]), 64)
                colors.add(item["color"])
                with Image.open(out / item["file"]) as img:
                    self.assertEqual(img.size, (1920, 1080))
                    self.assertEqual(img.mode, "RGB")
                digest = hashlib.sha256((out / item["file"]).read_bytes()).hexdigest()
                self.assertEqual(digest, item["sha256"])
            self.assertEqual(colors, {"white", "green"})
            exposures = [item["exposure_s"] for item in manifest["frames"]]
            self.assertAlmostEqual(min(exposures), 0.25, places=3)
            self.assertAlmostEqual(max(exposures), 4.0, places=3)
            self.assertTrue((out / "bracket_sheet.md").is_file())
            self.assertTrue((out / "bracket_sheet.csv").is_file())

    def test_custom_frame_count(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "bracket"
            proc = run([BRACKET, "--output", out, "--frames", "6", "--ev-step", "1/3",
                        "--colors", "green", "--font-sizes", "10"])
            self.assertEqual(proc.returncode, 0, proc.stderr)
            manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(len(manifest["frames"]), 6)
            self.assertTrue(all(item["color"] == "green" for item in manifest["frames"]))


class PipelineTests(unittest.TestCase):
    def test_roll_split_and_checksums(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "src"
            src.mkdir()
            (src / "alpha.txt").write_text(("Alpha archival paragraph about film text. " * 80 + "\n") * 8,
                                           encoding="utf-8")
            (src / "beta.md").write_text(("Beta markdown note for the second file. " * 80 + "\n") * 8,
                                         encoding="utf-8")
            out = Path(tmp) / "archive"
            proc = run([PIPELINE, src, "--title", "Test Archive", "--out-dir", out,
                        "--frames-per-roll", "5", "--exposure-s", "0.5"])
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            index = json.loads((out / "archive_index.json").read_text(encoding="utf-8"))
            self.assertEqual(index["total_rolls"], 2)
            self.assertEqual(len(index["archive_sha256"]), 64)
            rolls = sorted(out.glob("roll_*"))
            self.assertEqual([p.name for p in rolls], ["roll_01", "roll_02"])

            for roll_dir in rolls:
                manifest = json.loads((roll_dir / "manifest.json").read_text(encoding="utf-8"))
                self.assertEqual(manifest["frames"][0]["index"], 1)
                self.assertEqual(manifest["frames"][0]["kind"], "cover")
                with Image.open(roll_dir / manifest["frames"][0]["file"]) as cover:
                    self.assertEqual(cover.size, (1920, 1080))
                content = [f for f in manifest["frames"] if f["kind"] == "content"]
                self.assertGreaterEqual(len(content), 1)
                self.assertLessEqual(len(manifest["frames"]), 5)
                for frame in content:
                    self.assertEqual(len(frame["sha256"]), 64)
                    self.assertEqual(frame["sha256_of"], "file")
                    self.assertEqual(frame["sha256"],
                                     hashlib.sha256((roll_dir / frame["file"]).read_bytes()).hexdigest())
                    text = (roll_dir / frame["text_file"]).read_bytes()
                    self.assertEqual(hashlib.sha256(text).hexdigest(), frame["text_sha256"])
                    with Image.open(roll_dir / frame["file"]) as img:
                        self.assertEqual(img.size, (1920, 1080))
                    self.assertEqual(frame["exposure_s"], 0.5)
                # Cover is frame 1; content indices are contiguous from 2.
                self.assertEqual([f["index"] for f in manifest["frames"]],
                                 list(range(1, len(manifest["frames"]) + 1)))

            roll1 = json.loads((out / "roll_01" / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(len(roll1["frames"]), 5)
            sources = {f.get("source") for f in roll1["frames"] if f["kind"] == "content"}
            self.assertTrue(sources <= {"alpha.txt", "beta.md"})


class SequencerManifestTests(unittest.TestCase):
    def _small_manifest(self, directory: Path) -> Path:
        directory.mkdir(parents=True, exist_ok=True)
        frames = []
        for i, exposure in enumerate((0.125, 0.5, 1.0, 2.0), start=1):
            name = f"frame_{i:04d}.png"
            Image.new("RGB", (1920, 1080), (0, 0, 0)).save(directory / name)
            frames.append({
                "index": i,
                "file": name,
                "exposure_s": exposure,
                "label": f"frame {i}",
            })
        manifest = {
            "roll_number": 1,
            "total_rolls": 1,
            "title": "resume test",
            "mode": "dark-shroud",
            "frames": frames,
        }
        path = directory / "manifest.json"
        path.write_text(json.dumps(manifest), encoding="utf-8")
        return path

    def test_per_frame_exposure_in_log(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = self._small_manifest(root / "roll")
            log = root / "run.json"
            proc = run([SEQUENCER, "--manifest", manifest, "--backend", "dry-run",
                        "--quiet", "--log", log])
            self.assertEqual(proc.returncode, 0, proc.stderr)
            data = json.loads(log.read_text(encoding="utf-8"))
            self.assertEqual(data["status"], "COMPLETE")
            shown = [e for e in data["events"] if e["state"] == "DISPLAY_FRAME"]
            self.assertEqual([e["exposure_s"] for e in shown], [0.125, 0.5, 1.0, 2.0])
            self.assertEqual([e["exposure_ms"] for e in shown], [125, 500, 1000, 2000])

    def test_resume_skips_completed_frames(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = self._small_manifest(root / "roll")
            state = root / "state.json"
            # Simulate a mid-roll interruption after two completed frames.
            sys.path.insert(0, str(SEQUENCER.parent))
            import sequencer
            state.write_text(json.dumps({
                "state_version": 2,
                "content_fingerprint": sequencer.manifest_fingerprint(manifest),
                "completed_frames": [1, 2],
                "last_completed_index": 2,
                "shutter_releases": 2,
                "mode": "dark-shroud",
            }), encoding="utf-8")
            log = root / "resume.json"
            proc = run([SEQUENCER, "--manifest", manifest, "--backend", "dry-run",
                        "--state-file", state, "--resume", "--quiet", "--log", log])
            self.assertEqual(proc.returncode, 0, proc.stderr)
            data = json.loads(log.read_text(encoding="utf-8"))
            self.assertEqual(data["status"], "COMPLETE")
            skipped = [e["frame"] for e in data["events"] if e["state"] == "SKIP_FRAME"]
            exposed = [e["frame"] for e in data["events"] if e["state"] == "DISPLAY_FRAME"]
            self.assertEqual(skipped, [1, 2])
            self.assertEqual(exposed, [3, 4])
            checkpoint = json.loads(state.read_text(encoding="utf-8"))
            self.assertEqual(checkpoint["completed_frames"], [1, 2, 3, 4])
            self.assertEqual(checkpoint["last_completed_index"], 4)

    def test_shutter_timed_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = self._small_manifest(root / "roll")
            log = root / "run.json"
            proc = run([SEQUENCER, "--manifest", manifest, "--mode", "shutter-timed",
                        "--backend", "dry-run", "--quiet", "--log", log])
            self.assertEqual(proc.returncode, 0, proc.stderr)
            data = json.loads(log.read_text(encoding="utf-8"))
            exposed = [e for e in data["events"] if e["state"] == "EXPOSE"]
            self.assertEqual([e["exposure_ms"] for e in exposed], [125, 500, 1000, 2000])


class FontDiscoveryTests(unittest.TestCase):
    def test_default_font_is_truetype(self):
        sys.path.insert(0, str(SOFTWARE / "renderer"))
        import render_frame
        font, name = render_frame.load_font(None, 12)
        self.assertNotEqual(name, "Pillow default")
        self.assertTrue(Path(name).is_file())


if __name__ == "__main__":
    unittest.main()
