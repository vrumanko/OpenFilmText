#!/usr/bin/env python3
"""Check that the committed STL meshes match the OpenSCAD sources.

Recompiles every printable part from hardware/cad/*.scad with OpenSCAD and compares
each fresh mesh with the committed file in hardware/cad/stl/ by geometry, independent
of facet ordering:
  - triangle count
  - multiset of triangles, each triangle a sorted triple of vertices rounded to 0.01 mm
  - bounding box, within 0.01 mm
It also checks that every fresh mesh is manifold (each edge shared by exactly two
triangles, consistently oriented), that OpenSCAD reports no warnings or errors, and
that hardware/cad/stl/ contains no STL that is not produced by this list, and that
every part is grounded in its print orientation (Z_min = 0). Finally it runs the
assembly / interference check, check_assembly.py (skip with --no-assembly).

Usage (from the repository root or from hardware/cad):
  python3 hardware/cad/check_stl_sync.py [--openscad openscad] [--keep DIR]

Exit status 0 when all parts pass, 1 otherwise.

SPDX-License-Identifier: CERN-OHL-S-2.0
Copyright (c) 2026 Vladimir Rumanko / BLUEGEM
"""
import argparse
import collections
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
STL_DIR = os.path.join(HERE, "stl")
TOL = 0.01  # mm

# (committed STL name, source .scad, extra openscad arguments)
PARTS = [
    ("waveshare_16103_carrier.stl", "waveshare_16103_carrier.scad", []),
    ("waveshare_16103_carrier_no_base.stl", "waveshare_16103_carrier.scad", ["-D", "carrier_include_base=false"]),
    ("light_shroud_collar.stl", "light_shroud_collar.scad", []),
    ("camera_sled_2020.stl", "camera_sled_2020.scad", []),
    ("electronics_bracket_2020.stl", "electronics_bracket_2020.scad", []),
    ("kinematic_tip_tilt_base.stl", "kinematic_tip_tilt_stage.scad", ["-D", 'part="base"']),
    ("kinematic_tip_tilt_plate.stl", "kinematic_tip_tilt_stage.scad", ["-D", 'part="tilt"']),
    ("lens_shroud_adapter_52mm.stl", "lens_shroud_adapter_52mm.scad", []),
    ("lens_shroud_clamp_barrel.stl", "lens_shroud_clamp_barrel.scad", []),
    ("shroud_tube_display_half.stl", "shroud_tube_tapered.scad", ["-D", 'part="display_half"']),
    ("shroud_tube_lens_half.stl", "shroud_tube_tapered.scad", ["-D", 'part="lens_half"']),
]


def read_stl(path):
    """Return triangles as lists of 3 (x, y, z) tuples. Supports ASCII and binary STL."""
    with open(path, "rb") as fh:
        data = fh.read()
    tris = []
    if data[:5].lower() == b"solid" and b"facet" in data[:512]:
        cur = []
        for line in data.decode("ascii", "replace").splitlines():
            s = line.split()
            if s and s[0] == "vertex":
                cur.append(tuple(float(v) for v in s[1:4]))
                if len(cur) == 3:
                    tris.append(tuple(cur))
                    cur = []
    else:
        import struct
        n = struct.unpack_from("<I", data, 80)[0]
        off = 84
        for _ in range(n):
            vals = struct.unpack_from("<12fH", data, off)
            tris.append(tuple(tuple(vals[3 + 3 * k:6 + 3 * k]) for k in range(3)))
            off += 50
    return tris


def q(v):
    return tuple(int(round(c / TOL)) for c in v)


def facet_multiset(tris):
    return collections.Counter(tuple(sorted(q(v) for v in tri)) for tri in tris)


def bbox(tris):
    vs = [v for tri in tris for v in tri]
    return ([min(v[i] for v in vs) for i in range(3)], [max(v[i] for v in vs) for i in range(3)])


def manifold_problems(tris):
    """Edges not shared by exactly two oppositely oriented triangles (exact vertex coordinates;
    rounding is not applied here because it can collapse sliver triangles)."""
    directed = collections.Counter()
    for a, b, c in tris:
        a, b, c = tuple(a), tuple(b), tuple(c)
        for u, v in ((a, b), (b, c), (c, a)):
            directed[(u, v)] += 1
    bad = 0
    for (u, v), n in directed.items():
        if n != 1 or directed.get((v, u), 0) != 1:
            bad += 1
    return bad


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--openscad", default=os.environ.get("OPENSCAD", "openscad"))
    ap.add_argument("--keep", help="directory for the freshly compiled STLs (default: temporary)")
    ap.add_argument("--no-assembly", action="store_true",
                    help="skip the assembly / interference check (check_assembly.py)")
    args = ap.parse_args()

    out_dir = args.keep or tempfile.mkdtemp(prefix="oft_stl_sync_")
    os.makedirs(out_dir, exist_ok=True)
    failures = 0
    passed = 0
    print(f"{'STL':40s} {'tris':>6s}  result")
    for stl_name, src, extra in PARTS:
        fresh = os.path.join(out_dir, stl_name)
        committed = os.path.join(STL_DIR, stl_name)
        cmd = [args.openscad, "-o", fresh] + extra + [os.path.join(HERE, src)]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        log = (proc.stdout or "") + (proc.stderr or "")
        problems = []
        if proc.returncode != 0 or not os.path.exists(fresh):
            problems.append(f"openscad failed (exit {proc.returncode})")
        warn = [ln for ln in log.splitlines() if "WARNING" in ln or "ERROR" in ln]
        if warn:
            problems.append("openscad messages: " + " | ".join(warn))
        if not problems:
            ft = read_stl(fresh)
            bad = manifold_problems(ft)
            if bad:
                problems.append(f"fresh mesh not manifold ({bad} bad directed edges)")
            zmin = bbox(ft)[0][2] if ft else float("nan")
            if not abs(zmin) <= TOL:
                problems.append(f"not grounded: Z_min = {zmin:.3f} (print orientation must start at Z = 0)")
            if not os.path.exists(committed):
                problems.append("committed STL missing")
            else:
                ct = read_stl(committed)
                if len(ct) != len(ft):
                    problems.append(f"triangle count {len(ct)} committed vs {len(ft)} fresh")
                if facet_multiset(ct) != facet_multiset(ft):
                    cf, ff = facet_multiset(ct), facet_multiset(ft)
                    problems.append(f"facet multiset differs ({sum((cf - ff).values())} only committed, {sum((ff - cf).values())} only fresh)")
                cb, fb = bbox(ct), bbox(ft)
                for k in range(2):
                    for i in range(3):
                        if abs(cb[k][i] - fb[k][i]) > TOL:
                            problems.append(f"bounding box differs: committed {cb} vs fresh {fb}")
                            break
                cbad = manifold_problems(ct)
                if cbad:
                    problems.append(f"committed mesh not manifold ({cbad} bad directed edges)")
            ntri = len(ft)
        else:
            ntri = 0
            zmin = float("nan")
        status = (f"PASS (in sync, manifold, Z_min={zmin:.3f})" if not problems
                  else "FAIL: " + "; ".join(problems))
        print(f"{stl_name:40s} {ntri:6d}  {status}")
        failures += bool(problems)
        passed += not problems

    expected = {p[0] for p in PARTS}
    extra_files = sorted(f for f in os.listdir(STL_DIR) if f.endswith(".stl") and f not in expected)
    if extra_files:
        print("FAIL: unexpected STL files in hardware/cad/stl/: " + ", ".join(extra_files))
        failures += 1

    if not args.keep:
        shutil.rmtree(out_dir, ignore_errors=True)
    print(f"{passed}/{len(PARTS)} STL files in sync, manifold and grounded at Z_min = 0")
    if failures:
        print(f"STL sync check FAILED ({failures} problem(s))")
    else:
        print("STL sync check PASSED")
    if not args.no_assembly:
        print()
        print("Assembly / interference check (check_assembly.py):", flush=True)
        rc = subprocess.run([sys.executable, os.path.join(HERE, "check_assembly.py"),
                             "--openscad", args.openscad]).returncode
        failures += rc != 0
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
