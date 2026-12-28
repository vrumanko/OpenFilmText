#!/usr/bin/env python3
"""Documentation regression tests: README quickstart, relative links, BOM, pinouts,
fastener lengths and copyright lines.

SPDX-License-Identifier: MIT
Copyright (c) 2026 Vladimir Rumanko / BLUEGEM
"""
import csv
import os
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", "output"}


def repo_files(ext):
    for d, dirs, files in os.walk(ROOT):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
        for f in files:
            if f.endswith(ext):
                yield os.path.join(d, f)


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        return fh.read()


class ReadmeQuickstart(unittest.TestCase):
    def test_quickstart_commands_run(self):
        script = os.path.join(ROOT, ".github", "scripts", "check_readme_quickstart.py")
        with tempfile.TemporaryDirectory() as tmp:
            proc = subprocess.run([sys.executable, script, "--no-install", "--workdir", os.path.join(tmp, "qs")],
                                  capture_output=True, text=True, timeout=600)
        self.assertEqual(proc.returncode, 0, proc.stdout[-3000:] + proc.stderr[-3000:])
        self.assertIn("result: PASS", proc.stdout)

    def test_quickstart_scripts_exist(self):
        sys.path.insert(0, os.path.join(ROOT, ".github", "scripts"))
        try:
            import check_readme_quickstart as q
        finally:
            sys.path.pop(0)
        script = q.build_script(q.quickstart_blocks(read("README.md")), ROOT)
        paths = re.findall(r"python3 (software/\S+\.py)", script)
        self.assertGreaterEqual(len(paths), 6)
        for p in paths:
            self.assertTrue(os.path.exists(os.path.join(ROOT, p)), p)


class RelativeLinks(unittest.TestCase):
    LINK = re.compile(r"\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)|<img[^>]+src=\"([^\"]+)\"")

    def test_no_broken_relative_links(self):
        broken = []
        for md in repo_files(".md"):
            text = open(md, encoding="utf-8").read()
            text = re.sub(r"```.*?```", "", text, flags=re.S)   # ignore code blocks
            for m in self.LINK.finditer(text):
                target = m.group(1) or m.group(2)
                if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I) or target.startswith("#"):
                    continue
                path = target.split("#", 1)[0]
                if not path:
                    continue
                if not os.path.exists(os.path.normpath(os.path.join(os.path.dirname(md), path))):
                    broken.append(f"{os.path.relpath(md, ROOT)} -> {target}")
        self.assertEqual(broken, [])


class Bom(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(ROOT, "hardware", "BOM.csv"), newline="", encoding="utf-8") as fh:
            self.rows = [r for r in csv.reader(fh) if r]
        self.text = read("hardware/BOM.csv")

    def test_rows_have_seven_columns_and_unique_ids(self):
        self.assertEqual({len(r) for r in self.rows}, {7})
        ids = [r[0] for r in self.rows[1:]]
        self.assertEqual(len(ids), len(set(ids)))

    def test_fasteners_and_pcb_parts_listed(self):
        for needle in ("M3 x 20 mm", "M3 x 25 mm", "M3 x 16 mm", "M2.5 x 16 mm", "M5 x 12 mm button head",
                       "1/4in-20", "J1:", "J2:", "J3:", "JP1:", "D1:", "R2:", "NPN transistor"):
            self.assertIn(needle, self.text, needle)

    def test_lens_adapter_optional(self):
        row = next(r for r in self.rows if r[0] == "OFT-014")
        self.assertEqual(row[3], "0")

    def test_screw_lengths_match_params(self):
        params = read("hardware/cad/params.scad")
        for name in ("collar_bolt_len_base", "collar_bolt_len_kin", "clamp_screw_len", "kin_adjust_screw_len"):
            n = re.search(name + r"\s*=\s*(\d+)", params).group(1)
            self.assertIn(f"M3 x {n} mm", self.text, name)


class Pinouts(unittest.TestCase):
    def test_4n35_not_wired_as_dip4(self):
        text = read("electronics/shutter_trigger.md")
        for line in text.splitlines():
            if "4N35" in line:
                self.assertNotIn("pin 4 (collector)", line)
                self.assertNotIn("PC817 / 4N35", line)
                self.assertNotIn("4N35 (DIP-4)", line)
        self.assertRegex(text, r"\| 5 \| phototransistor collector")
        self.assertRegex(text, r"\| 4 \| phototransistor emitter")
        self.assertNotIn("4N35", read("software/README.md"))


class Copyright(unittest.TestCase):
    def test_single_copyright_form(self):
        files = list(repo_files(".py")) + list(repo_files(".scad")) + [
            os.path.join(ROOT, f) for f in ("LICENSE-SOFTWARE", "LICENSE-HARDWARE", "README.md")]
        bad = []
        for f in files:
            for line in open(f, encoding="utf-8"):
                if "Copyright (c)" in line and "Vladimir Rumanko / BLUEGEM" not in line:
                    bad.append(os.path.relpath(f, ROOT))
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
