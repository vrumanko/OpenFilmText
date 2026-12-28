#!/usr/bin/env python3
"""Run the README "Software quickstart" commands exactly as written.

Extracts every bash block of the "## Software quickstart" section of README.md and runs
them in a fresh working directory (default /tmp/oft_quickstart_test) with
`bash -euo pipefail`, so any failing command fails the check.

Default (CI): the `git clone https://github.com/...` line clones this checkout instead of
GitHub, so the commit under test is checked; every other line runs verbatim, including
`python3 -m venv`, `source .venv/bin/activate` and `pip install`.

--no-install: skip the clone, venv and pip lines and run the remaining commands in a copy
of software/ with the current Python interpreter (used by software/tests/test_docs.py).

SPDX-License-Identifier: MIT
Copyright (c) 2026 Vladimir Rumanko / BLUEGEM
"""
import argparse
import os
import re
import shlex
import shutil
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
INSTALL_PREFIXES = ("python3 -m venv", "source .venv/bin/activate", "pip install")


def quickstart_blocks(readme_text):
    m = re.search(r"^## Software quickstart\s*$(.*?)(?=^## |\Z)", readme_text, re.M | re.S)
    if not m:
        raise SystemExit("README.md has no '## Software quickstart' section")
    blocks = re.findall(r"^```bash\n(.*?)^```", m.group(1), re.M | re.S)
    if not blocks:
        raise SystemExit("no bash blocks in the quickstart section")
    return blocks


def build_script(blocks, source, install=True):
    out = []
    for block in blocks:
        for line in block.splitlines():
            s = line.strip()
            if s.startswith("git clone "):
                if not install:
                    continue
                line = "git clone --quiet " + shlex.quote(source) + " " + s.split()[-1].rsplit("/", 1)[-1].removesuffix(".git")
            elif s.startswith("cd ") and not install:
                continue
            elif s.startswith(INSTALL_PREFIXES) and not install:
                continue
            out.append(line)
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--workdir", default="/tmp/oft_quickstart_test")
    ap.add_argument("--source", default=ROOT, help="git repository to clone instead of GitHub")
    ap.add_argument("--no-install", action="store_true")
    args = ap.parse_args(argv)

    with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as fh:
        blocks = quickstart_blocks(fh.read())
    script = build_script(blocks, args.source, install=not args.no_install)
    shutil.rmtree(args.workdir, ignore_errors=True)
    os.makedirs(args.workdir)
    env = dict(os.environ)
    if args.no_install:
        shutil.copytree(os.path.join(ROOT, "software"), os.path.join(args.workdir, "software"),
                        ignore=shutil.ignore_patterns("__pycache__", "tests"))
        env["PATH"] = os.path.dirname(sys.executable) + os.pathsep + env.get("PATH", "")
    print("--- running README quickstart in", args.workdir, flush=True)
    rc = subprocess.run(["bash", "-euo", "pipefail", "-x", "-c", script], cwd=args.workdir, env=env).returncode
    print("--- README quickstart", "OK" if rc == 0 else f"FAILED (exit {rc})", flush=True)
    return rc


if __name__ == "__main__":
    sys.exit(main())
