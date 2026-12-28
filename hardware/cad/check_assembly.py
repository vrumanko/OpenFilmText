#!/usr/bin/env python3
"""Assembly and interference check for the OpenFilmText printed parts.

Renders probe geometries from hardware/cad/check_assembly.scad with OpenSCAD (parts placed
in bench coordinates) and checks their volumes:
  - parts that must not touch do not overlap (collar / panel / carrier / tilting plate /
    fixed plate / screws / shroud halves / sled screw heads),
  - parts that must stop against a seat really collide when pushed 0.5 mm further,
  - material that must exist is there (nut-trap backing, the carrier face closing the
    adjuster nut traps, the web in front of the relief holes, both barrel-clamp lugs),
and checks the fastener stack-ups (screw lengths, thread engagement, adjuster tip travel)
with the values from params.scad.

It also checks that every exported STL in hardware/cad/stl/ is ONE connected body (a part
that falls apart into separate shells cannot be printed as one piece), and repeats the
carrier-with-base checks at a tall camera height (camera_optical_axis_z = TALL_AXIS_Z) on a
temporary copy of the sources, where the carrier must also export as one body.

Usage (from the repository root or from hardware/cad):
  python3 hardware/cad/check_assembly.py [--openscad openscad]

Exit status 0 when every check passes, 1 otherwise.

SPDX-License-Identifier: CERN-OHL-S-2.0
Copyright (c) 2026 Vladimir Rumanko / BLUEGEM
"""
import argparse
import glob
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_stl_sync import read_stl  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SCAD = os.path.join(HERE, "check_assembly.scad")
EPS_VOL = 0.05  # mm^3: anything below counts as "no overlap"
STL_DIR = os.path.join(HERE, "stl")
TALL_AXIS_Z = 110.0  # mm: tall camera / focusing-rail setup checked besides the default


def stl_components(path):
    """Number of separate bodies in a mesh: triangles sharing a vertex are connected."""
    parent = {}

    def find(x):
        root = x
        while parent.setdefault(root, root) != root:
            root = parent[root]
        while parent[x] != root:
            parent[x], x = root, parent[x]
        return root

    for tri in read_stl(path):
        keys = [tuple(round(c, 4) for c in v) for v in tri]
        a = find(keys[0])
        for k in keys[1:]:
            b = find(k)
            if a != b:
                parent[b] = a
    return len({find(k) for k in list(parent)})


def tall_copy(out_dir, axis_z):
    """Copy the .scad sources with camera_optical_axis_z replaced (used files keep their own
    globals, so a -D override on the probe file alone would not move the carrier)."""
    dst = os.path.join(out_dir, f"tall_{axis_z:g}")
    os.makedirs(dst, exist_ok=True)
    for src in glob.glob(os.path.join(HERE, "*.scad")):
        shutil.copy(src, dst)
    pfile = os.path.join(dst, "params.scad")
    with open(pfile) as fh:
        text = fh.read()
    text, n = re.subn(r"^camera_optical_axis_z\s*=\s*[-0-9.]+;", f"camera_optical_axis_z = {axis_z};",
                      text, count=1, flags=re.M)
    if n != 1:
        raise SystemExit("could not set camera_optical_axis_z in the params.scad copy")
    with open(pfile, "w") as fh:
        fh.write(text)
    return dst


def stl_volume(path):
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        return 0.0
    vol = 0.0
    for a, b, c in read_stl(path):
        vol += (a[0] * (b[1] * c[2] - b[2] * c[1])
                - a[1] * (b[0] * c[2] - b[2] * c[0])
                + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6.0
    return abs(vol)


def render(openscad, out_dir, name, defines, scad=SCAD):
    out = os.path.join(out_dir, name + ".stl")
    cmd = [openscad, "-o", out]
    for k, v in defines.items():
        cmd += ["-D", f"{k}={v}"]
    cmd.append(scad)
    proc = subprocess.run(cmd, capture_output=True, text=True)
    log = (proc.stdout or "") + (proc.stderr or "")
    empty = "top level object is empty" in log.lower() or "no top level geometry" in log.lower()
    errors = [ln for ln in log.splitlines()
              if ("WARNING" in ln or "ERROR" in ln) and "empty" not in ln.lower()
              and "no top level geometry" not in ln.lower()]
    if errors or (proc.returncode != 0 and not empty):
        return None, " | ".join(errors) or f"openscad exit {proc.returncode}"
    return (0.0 if empty else stl_volume(out)), ""


def params(openscad, out_dir):
    """Evaluate the values the stack-up checks need by echoing them from OpenSCAD."""
    names = ["carrier_plate_t", "kin_tilt_t", "kin_gap", "kin_fixed_t", "kin_nut_trap_depth",
             "kin_adjust_screw_len", "kin_washer_t", "kin_relief_depth", "kin_adjust_range_deg",
             "kin_pivot_rel", "kin_tip_rel", "kin_tilt_rel", "m3_nut_t", "m3_nut_trap_depth",
             "m3_nut_recess_depth", "collar_flange_t", "collar_cb_depth", "collar_pocket_depth",
             "panel_front_to_standoff", "collar_bolt_len_base", "collar_bolt_len_kin",
             "clamp_screw_len", "clamp_lug_t", "clamp_slit_w", "sled_thickness",
             "sled_m5_cb_depth", "kin_plate_bot"]
    src = os.path.join(out_dir, "echo_params.scad")
    with open(src, "w") as fh:
        fh.write(f'include <{os.path.join(HERE, "params.scad")}>\n')
        for n in names:
            fh.write(f'echo(str("PARAM {n}=", {n}));\n')
    echo_file = os.path.join(out_dir, "p.echo")
    proc = subprocess.run([openscad, "-o", echo_file, src], capture_output=True, text=True)
    text = proc.stdout + proc.stderr
    if os.path.exists(echo_file):
        with open(echo_file) as fh:
            text += fh.read()
    vals = {}
    for m in re.finditer(r'PARAM (\w+)=([^"]+)"', text):
        raw = m.group(2).strip()
        vals[m.group(1)] = ([float(x) for x in raw.strip("[]").split(",")] if raw.startswith("[")
                            else float(raw))
    missing = [n for n in names if n not in vals]
    if missing:
        raise SystemExit(f"could not evaluate params: {missing}")
    return vals


def ring(d_out, d_in, h):
    return math.pi / 4 * (d_out ** 2 - d_in ** 2) * h


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--openscad", default=os.environ.get("OPENSCAD", "openscad"))
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 2)
    args = ap.parse_args()
    out_dir = tempfile.mkdtemp(prefix="oft_assembly_")
    p = params(args.openscad, out_dir)
    results = []

    def ok(name, cond, detail):
        results.append((name, bool(cond), detail))

    # ---------------------------------------------------------------- stack-ups (arithmetic)
    travel = max(abs(p["kin_tip_rel"][0] - p["kin_pivot_rel"][0]),
                 abs(p["kin_tilt_rel"][1] - p["kin_pivot_rel"][1])) * math.tan(math.radians(p["kin_adjust_range_deg"]))
    x_tilt_f = p["carrier_plate_t"]
    x_fixed_b = x_tilt_f + p["kin_tilt_t"] + p["kin_gap"] + p["kin_fixed_t"]
    tip = x_fixed_b + p["kin_washer_t"] - p["kin_adjust_screw_len"]
    worst_engage = None
    deepest = 0.0
    for delta in (-travel, 0.0, travel):            # delta > 0: gap smaller, plates closer
        f = x_tilt_f + delta
        nut_lo, nut_hi = f + p["kin_nut_trap_depth"] - p["m3_nut_t"], f + p["kin_nut_trap_depth"]
        engage = nut_hi - max(tip, nut_lo)
        worst_engage = engage if worst_engage is None else min(worst_engage, engage)
        deepest = max(deepest, delta + p["carrier_plate_t"] - tip)   # tip depth into the carrier
    ok("adjuster thread engagement over +/-%.1f mm" % travel, worst_engage >= 1.5,
       f"min engagement {worst_engage:.2f} mm (>= 1.5)")
    ok("adjuster tip inside the carrier relief", deepest <= p["kin_relief_depth"] - 0.3,
       f"tip up to {deepest:.2f} mm into the carrier, relief {p['kin_relief_depth']:.1f} mm")
    ok("adjuster tip reaches the nut at the largest gap", tip < x_tilt_f - travel + p["kin_nut_trap_depth"] - 1.5,
       f"tip X {tip:.2f}")
    under_head = p["collar_flange_t"] - p["collar_cb_depth"]
    grip_base = under_head + p["carrier_plate_t"]
    grip_kin = under_head + p["carrier_plate_t"] + p["kin_tilt_t"] - p["m3_nut_recess_depth"]
    for label, L, grip in (("collar bolts, carrier with base", p["collar_bolt_len_base"], grip_base),
                           ("collar bolts, kinematic stage", p["collar_bolt_len_kin"], grip_kin)):
        spare = L - grip
        ok(label + f": M3 x {L:g}", p["m3_nut_t"] <= spare <= p["m3_nut_t"] + 4.0,
           f"grip {grip:.1f} mm, {spare:.1f} mm past the nut face (nut {p['m3_nut_t']:.1f})")
    kin_tip = -under_head + p["collar_bolt_len_kin"]
    x_fixed_f = x_tilt_f + p["kin_tilt_t"] + p["kin_gap"]
    ok("collar bolt tips clear the fixed plate", kin_tip < x_fixed_f - travel - 1.0,
       f"tip X {kin_tip:.1f}, fixed plate front at smallest gap {x_fixed_f - travel:.1f}")
    clamp_grip = 2 * p["clamp_lug_t"] + p["clamp_slit_w"] - p["m3_nut_trap_depth"]
    ok(f"clamp screw M3 x {p['clamp_screw_len']:g}",
       clamp_grip + p["m3_nut_t"] <= p["clamp_screw_len"] <= clamp_grip + p["m3_nut_trap_depth"] + 0.01,
       f"grip {clamp_grip:.1f} mm, tip {p['clamp_screw_len'] - clamp_grip:.1f} mm past the nut face")
    ok("collar front wall clears the glass", p["collar_pocket_depth"] > p["panel_front_to_standoff"],
       f"pocket {p['collar_pocket_depth']:.1f} mm vs glass at {p['panel_front_to_standoff']:.1f} mm")
    ok("M5 button heads below the sled top", p["sled_m5_cb_depth"] >= 2.75 + 0.2,
       f"counterbore {p['sled_m5_cb_depth']:.2f} mm, ISO 7380 M5 head 2.75 mm")
    ok("kinematic plates above the rails", p["kin_plate_bot"] >= 1.0, f"plate bottom Z {p['kin_plate_bot']:.1f}")

    # ---------------------------------------------------------------- geometry probes
    probes = []   # (label, check, defines, kind, expected)
    clashes = [
        ("collar vs panel (glass, PCB, standoffs, rear parts)", "clash_collar_panel"),
        ("collar vs carrier with base (front lip register)", "clash_collar_carrier"),
        ("collar vs carrier without base", "clash_collar_carrier_nobase"),
        ("carrier vs panel rear parts (relief pockets)", "clash_carrier_panel"),
        ("carrier with base vs panel rear parts", "clash_carrier_base_panel"),
        ("carrier with base vs rails, M5 rail bolts and key access", "clash_carrier_rails"),
        ("carrier vs tilting plate", "clash_carrier_tilt"),
        ("tilting plate vs fixed base", "clash_tilt_base"),
        ("carrier vs fixed base", "clash_carrier_base"),
        ("M3 x 25 collar bolts + nuts through collar/carrier/tilting plate", "clash_collar_bolts_kin"),
        ("M3 x 20 collar bolts + nuts through collar/carrier with base", "clash_collar_bolts_base"),
        ("display shroud half seated on the collar lip", "clash_display_half"),
        ("lens shroud half seated on the 52 mm adapter", "clash_lens_half_adapter"),
        ("lens shroud half seated on the barrel clamp", "clash_lens_half_clamp"),
        ("M5 button heads in the sled counterbores", "clash_sled_m5_heads"),
    ]
    for label, chk in clashes:
        probes.append((label, chk, {}, "clash", 0.0))
    for g, tag in ((p["kin_gap"] - travel, "smallest"), (p["kin_gap"], "nominal"), (p["kin_gap"] + travel, "largest")):
        probes.append((f"adjuster screws vs plates/carrier at {tag} gap {g:.1f} mm", "clash_adjusters",
                       {"gap": f"{g:.3f}"}, "clash", 0.0))
    for label, chk in (("display shroud half stops on the collar lip", "stop_display_half"),
                       ("lens shroud half stops on the 52 mm adapter lip", "stop_lens_half_adapter"),
                       ("lens shroud half stops on the barrel-clamp lip", "stop_lens_half_clamp")):
        probes.append((label, chk, {}, "stop", 1.0))
    m3c = 3.4
    for i, name in enumerate(("pivot", "tip", "tilt")):
        probes.append((f"adjuster nut trap backed by solid plate ({name})", "solid_adjuster_nut_backing", {"idx": i},
                       "solid", ring(9.0, m3c + 0.2, p["kin_tilt_t"] - p["kin_nut_trap_depth"] - 1.2 - 0.1)))
        probes.append((f"carrier back closes the adjuster nut trap ({name})", "solid_adjuster_trap_cover", {"idx": i},
                       "solid", ring(7.0, 4.0 + 0.2, 0.95)))
        probes.append((f"relief hole leaves a web toward the panel ({name})", "solid_relief_web", {"idx": i},
                       "solid", ring(4.0 - 0.2, 0.0, p["carrier_plate_t"] - p["kin_relief_depth"] - 0.1)))
    lug_box = 0.75 * 9.5 * (p["clamp_lug_t"] - 1.0) * 11.0
    probes.append(("barrel clamp lug on the +Y side of the slit", "solid_clamp_lug", {"idx": 0}, "solid", lug_box))
    probes.append(("barrel clamp lug on the -Y side of the slit", "solid_clamp_lug", {"idx": 1}, "solid", lug_box))
    probes.append(("clamp nut trap backed by the -Y lug", "solid_clamp_nut_backing", {}, "solid",
                   ring(7.0, m3c + 0.2, p["clamp_lug_t"] - p["m3_nut_trap_depth"] - 0.1)))

    # carrier with base at a tall camera height, on a copy of the sources
    tall_dir = tall_copy(out_dir, TALL_AXIS_Z)
    tall_scad = os.path.join(tall_dir, "check_assembly.scad")
    for label, chk in (("collar vs carrier with base (front lip register)", "clash_collar_carrier"),
                       ("M3 x 20 collar bolts + nuts through collar/carrier with base", "clash_collar_bolts_base"),
                       ("carrier with base vs panel rear parts", "clash_carrier_base_panel"),
                       ("carrier with base vs rails, M5 rail bolts and key access", "clash_carrier_rails")):
        probes.append((f"{label} @ camera_optical_axis_z {TALL_AXIS_Z:g}", chk, {"_scad": tall_scad}, "clash", 0.0))

    def run(i_probe):
        i, (label, chk, extra, kind, exp) = i_probe
        defines = {"check": f'"{chk}"'}
        defines.update({k: str(v) for k, v in extra.items() if not k.startswith("_")})
        vol, err = render(args.openscad, out_dir, f"{i:02d}_{chk}", defines, extra.get("_scad", SCAD))
        return label, kind, exp, vol, err

    # ---------------------------------------------------------------- one body per part
    for path in sorted(glob.glob(os.path.join(STL_DIR, "*.stl"))):
        n = stl_components(path)
        ok(f"{os.path.basename(path)} is one connected body", n == 1, f"{n} body(ies)")
    tall_stl = os.path.join(out_dir, "carrier_tall.stl")
    proc = subprocess.run([args.openscad, "-o", tall_stl, os.path.join(tall_dir, "waveshare_16103_carrier.scad")],
                          capture_output=True, text=True)
    if proc.returncode != 0 or not os.path.exists(tall_stl):
        ok(f"carrier with base @ camera_optical_axis_z {TALL_AXIS_Z:g} is one body", False,
           "openscad: " + (proc.stderr.strip().splitlines() or ["failed"])[-1])
    else:
        n = stl_components(tall_stl)
        ok(f"carrier with base @ camera_optical_axis_z {TALL_AXIS_Z:g} is one connected body", n == 1,
           f"{n} body(ies)")

    with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as ex:
        for label, kind, exp, vol, err in ex.map(run, enumerate(probes)):
            if vol is None:
                ok(label, False, "openscad: " + err)
            elif kind == "clash":
                ok(label, vol < EPS_VOL, f"overlap {vol:.2f} mm^3")
            elif kind == "stop":
                ok(label, vol > exp, f"overlap when pushed 0.5 mm further {vol:.1f} mm^3 (> {exp:g})")
            else:
                ok(label, vol >= 0.95 * exp, f"material {vol:.1f} mm^3 (expected >= {0.95 * exp:.1f})")

    width = max(len(r[0]) for r in results)
    fails = 0
    for name, passed, detail in results:
        print(f"{'PASS' if passed else 'FAIL'}  {name:{width}s}  {detail}")
        fails += 0 if passed else 1
    print(f"{len(results) - fails}/{len(results)} assembly checks passed")
    if fails:
        print("Assembly check FAILED")
        return 1
    print("Assembly check OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
