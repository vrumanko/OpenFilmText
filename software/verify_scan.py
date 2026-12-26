#!/usr/bin/env python3
"""Verify a scanned 35 mm negative (or a rendered PNG) against source text or a manifest.

The image is normalised to black text on a white background, optionally
cropped, rotated and thresholded, then read with Tesseract or with a
pre-extracted OCR text file. The tool reports character error rate (CER),
word error rate (WER), line accuracy, and whether the footer checksum
SHA256: <hex> matches the expected frame text or the roll manifest.

Exit codes:
  0  verification passed
  1  verification failed (CER above --max-cer, or checksum mismatch)
  2  invalid arguments or missing input
  3  tesseract is not installed and --ocr-text was not given

SPDX-License-Identifier: MIT
Copyright (c) 2026 Vladimir Rumanko
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

try:
    from PIL import Image, ImageOps
except ImportError:  # pragma: no cover
    sys.exit("Pillow is required: pip install -r software/requirements.txt")

HEADER_RE = re.compile(
    r"ROLL\s*(\d+)\s*/\s*(\d+)\s*\|\s*FR\s*(\d+)\s*/\s*(\d+)",
    re.IGNORECASE,
)
FOOTER_RE = re.compile(r"SHA\s*256\s*:\s*([0-9a-fA-F]{8,64})", re.IGNORECASE)


def levenshtein(a, b) -> int:
    """Edit distance between two sequences (strings or lists of words)."""
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        cur = [i]
        for j, cb in enumerate(b, start=1):
            ins = cur[j - 1] + 1
            delete = prev[j] + 1
            sub = prev[j - 1] + (0 if ca == cb else 1)
            cur.append(min(ins, delete, sub))
        prev = cur
    return prev[-1]


def cer(reference: str, hypothesis: str) -> float:
    if reference == "" and hypothesis == "":
        return 0.0
    if reference == "":
        return 1.0
    return levenshtein(reference, hypothesis) / len(reference)


def wer(reference: str, hypothesis: str) -> float:
    ref_words = reference.split()
    hyp_words = hypothesis.split()
    if not ref_words and not hyp_words:
        return 0.0
    if not ref_words:
        return 1.0
    return levenshtein(ref_words, hyp_words) / len(ref_words)


def normalize_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    while lines and lines[0] == "":
        lines.pop(0)
    while lines and lines[-1] == "":
        lines.pop()
    return "\n".join(lines)


def line_accuracy(reference: str, hypothesis: str) -> float:
    ref_lines = normalize_text(reference).split("\n") if reference.strip() else []
    hyp_lines = normalize_text(hypothesis).split("\n") if hypothesis.strip() else []
    if not ref_lines and not hyp_lines:
        return 1.0
    if not ref_lines:
        return 0.0
    matches = 0
    for i, line in enumerate(ref_lines):
        if i < len(hyp_lines) and hyp_lines[i] == line:
            matches += 1
    return matches / len(ref_lines)


def parse_header(text: str) -> dict | None:
    match = HEADER_RE.search(text)
    if not match:
        return None
    return {
        "roll": int(match.group(1)),
        "total_rolls": int(match.group(2)),
        "frame": int(match.group(3)),
        "frames_per_roll": int(match.group(4)),
    }


def parse_footer_sha(text: str) -> str | None:
    match = FOOTER_RE.search(text)
    if not match:
        return None
    return match.group(1).lower()


def strip_header_footer(text: str) -> str:
    kept = []
    for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if HEADER_RE.search(line) or FOOTER_RE.search(line):
            continue
        kept.append(line)
    return "\n".join(kept)


def otsu_threshold(hist: list[int]) -> int:
    total = sum(hist)
    if total == 0:
        return 128
    sum_all = sum(i * hist[i] for i in range(256))
    sum_b = 0.0
    w_b = 0
    best = 0.0
    threshold = 128
    for t in range(256):
        w_b += hist[t]
        if w_b == 0:
            continue
        w_f = total - w_b
        if w_f == 0:
            break
        sum_b += t * hist[t]
        m_b = sum_b / w_b
        m_f = (sum_all - sum_b) / w_f
        between = w_b * w_f * (m_b - m_f) ** 2
        if between > best:
            best = between
            threshold = t
    return threshold


def parse_crop(value: str) -> tuple[int, int, int, int]:
    parts = [p.strip() for p in value.split(",")]
    if len(parts) != 4:
        raise ValueError("--crop must be x,y,w,h")
    x, y, w, h = (int(p) for p in parts)
    if w <= 0 or h <= 0 or x < 0 or y < 0:
        raise ValueError("--crop values must be x>=0, y>=0, w>0, h>0")
    return x, y, w, h


def preprocess_image(path: str | Path, invert: str = "auto", crop=None, rotate: int = 0,
                     threshold: int | None = None, autocontrast: bool = True) -> Image.Image:
    """Return a grayscale image with dark text on a light background."""
    with Image.open(path) as src:
        img = src.convert("L")
    if crop is not None:
        x, y, w, h = crop
        img = img.crop((x, y, x + w, y + h))
    if rotate:
        img = img.rotate(-rotate, expand=True)
    if autocontrast:
        img = ImageOps.autocontrast(img)
    hist = img.histogram()
    count = sum(hist) or 1
    mean = sum(i * hist[i] for i in range(256)) / count
    if invert == "always":
        do_invert = True
    elif invert == "never":
        do_invert = False
    elif invert == "auto":
        # Bright text on a dark background (rendered PNG) has a low mean.
        # A B&W negative of an OLED has dark letters on a bright base, mean high.
        do_invert = mean < 128
    else:
        raise ValueError("--invert must be auto, always or never")
    if do_invert:
        img = ImageOps.invert(img)
    cut = otsu_threshold(img.histogram()) if threshold is None else int(threshold)
    img = img.point(lambda p, c=cut: 0 if p <= c else 255)
    return img


def run_tesseract(image: Image.Image, cmd: str, lang: str, psm: int) -> str:
    exe = cmd if Path(cmd).is_file() else shutil.which(cmd)
    if not exe:
        raise FileNotFoundError(cmd)
    with tempfile.TemporaryDirectory() as tmp:
        img_path = Path(tmp) / "scan.png"
        image.save(img_path)
        proc = subprocess.run(
            [exe, str(img_path), "stdout", "--psm", str(psm), "-l", lang],
            capture_output=True, text=True,
        )
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or f"tesseract exited {proc.returncode}")
    return proc.stdout


def load_manifest_frame(manifest_path: Path, frame_no: int) -> dict:
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    frames = data.get("frames")
    if not isinstance(frames, list):
        raise ValueError("manifest has no frames list")
    for item in frames:
        if int(item.get("index", -1)) == frame_no:
            found = dict(item)
            found["_manifest"] = data
            return found
    raise ValueError(f"frame {frame_no} not found in {manifest_path}")


def expected_hash(frame: dict | None, expected_text: str | None) -> str | None:
    if frame is not None:
        if frame.get("text_sha256"):
            return str(frame["text_sha256"]).lower()
        if frame.get("sha256") and frame.get("sha256_of") != "file" and frame.get("kind") != "cover":
            return str(frame["sha256"]).lower()
    if expected_text is not None:
        return hashlib.sha256(expected_text.encode("utf-8")).hexdigest()
    return None


def write_reports(result: dict, json_path: str | None, md_path: str | None) -> None:
    if json_path:
        path = Path(json_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    if md_path:
        path = Path(md_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        lines = [
            "# OpenFilmText scan verification",
            "",
            f"- Result: {'PASS' if result['passed'] else 'FAIL'}",
            f"- CER: {result['cer']}",
            f"- WER: {result['wer']}",
            f"- Line accuracy: {result['line_accuracy']}",
            f"- Checksum: {result['checksum_status']}",
            f"- Header: {result.get('header')}",
            f"- Footer SHA-256 prefix: {result.get('footer_sha256')}",
            "",
        ]
        path.write_text("\n".join(lines), encoding="utf-8")


def parse_args(argv=None):
    p = argparse.ArgumentParser(
        description="Verify a scanned OpenFilmText negative or frame image against source text or manifest.json.")
    p.add_argument("image", help="scanned negative, positive print, or rendered PNG")
    p.add_argument("--expected-text", help="UTF-8 file with the expected frame text")
    p.add_argument("--manifest", help="roll manifest.json")
    p.add_argument("--frame", type=int, help="frame index inside --manifest")
    p.add_argument("--ocr-text", help="pre-extracted OCR text; skips tesseract")
    p.add_argument("--invert", choices=["auto", "always", "never"], default="auto")
    p.add_argument("--crop", help="crop rectangle x,y,w,h before rotation")
    p.add_argument("--rotate", type=int, choices=[0, 90, 180, 270], default=0)
    p.add_argument("--threshold", type=int, help="binarisation threshold 0-255 (default: Otsu)")
    p.add_argument("--no-autocontrast", action="store_true")
    p.add_argument("--save-preprocessed", help="write the cleaned image to this path")
    p.add_argument("--tesseract-cmd", default="tesseract")
    p.add_argument("--lang", default="eng")
    p.add_argument("--psm", type=int, default=6)
    p.add_argument("--max-cer", type=float, default=0.02, help="maximum character error rate (default: 0.02)")
    p.add_argument("--report-json", help="write a JSON report")
    p.add_argument("--report-md", help="write a Markdown report")
    return p.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    image_path = Path(args.image)
    if not image_path.is_file():
        print(f"error: image not found: {image_path}", file=sys.stderr)
        return 2
    if args.manifest and args.frame is None:
        print("error: --manifest requires --frame", file=sys.stderr)
        return 2
    if args.frame is not None and not args.manifest:
        print("error: --frame requires --manifest", file=sys.stderr)
        return 2
    if not args.expected_text and not args.manifest:
        print("error: provide --expected-text or --manifest with --frame", file=sys.stderr)
        return 2
    if args.threshold is not None and not 0 <= args.threshold <= 255:
        print("error: --threshold must be between 0 and 255", file=sys.stderr)
        return 2
    if args.max_cer < 0:
        print("error: --max-cer must be >= 0", file=sys.stderr)
        return 2

    crop = None
    if args.crop:
        try:
            crop = parse_crop(args.crop)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2

    try:
        cleaned = preprocess_image(
            image_path, invert=args.invert, crop=crop, rotate=args.rotate,
            threshold=args.threshold, autocontrast=not args.no_autocontrast,
        )
    except Exception as exc:
        print(f"error: cannot preprocess image: {exc}", file=sys.stderr)
        return 2
    if args.save_preprocessed:
        out = Path(args.save_preprocessed)
        out.parent.mkdir(parents=True, exist_ok=True)
        cleaned.save(out)

    if args.ocr_text:
        ocr_path = Path(args.ocr_text)
        if not ocr_path.is_file():
            print(f"error: OCR text not found: {ocr_path}", file=sys.stderr)
            return 2
        ocr_raw = ocr_path.read_text(encoding="utf-8")
    else:
        try:
            ocr_raw = run_tesseract(cleaned, args.tesseract_cmd, args.lang, args.psm)
        except FileNotFoundError:
            print("error: tesseract is not installed. Install it with: sudo apt install tesseract-ocr",
                  file=sys.stderr)
            print("Alternatively pass pre-extracted text with --ocr-text.", file=sys.stderr)
            return 3
        except RuntimeError as exc:
            print(f"error: tesseract failed: {exc}", file=sys.stderr)
            return 1

    expected_text = None
    if args.expected_text:
        exp_path = Path(args.expected_text)
        if not exp_path.is_file():
            print(f"error: expected text not found: {exp_path}", file=sys.stderr)
            return 2
        expected_text = exp_path.read_text(encoding="utf-8")

    frame = None
    if args.manifest:
        try:
            frame = load_manifest_frame(Path(args.manifest), args.frame)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2

    header = parse_header(ocr_raw)
    footer = parse_footer_sha(ocr_raw)
    body = normalize_text(strip_header_footer(ocr_raw))

    cer_value = None
    wer_value = None
    line_value = None
    cer_ok = True
    if expected_text is not None:
        ref = normalize_text(strip_header_footer(expected_text))
        cer_value = cer(ref, body)
        wer_value = wer(ref, body)
        line_value = line_accuracy(ref, body)
        cer_ok = cer_value <= args.max_cer

    want_hash = expected_hash(frame, expected_text)
    checksum_status = "not checked"
    checksum_ok = True
    if footer and want_hash:
        checksum_ok = want_hash.startswith(footer)
        checksum_status = "match" if checksum_ok else "mismatch"
    elif want_hash and frame is not None and frame.get("kind") == "content":
        checksum_ok = False
        checksum_status = "footer missing"
    elif footer and not want_hash:
        checksum_status = "footer present, no reference hash"
    elif frame is not None and frame.get("kind") == "cover":
        checksum_status = "cover frame has no text checksum"

    header_ok = True
    header_status = "not checked"
    if header and frame is not None:
        manifest = frame.get("_manifest") or {}
        roll_ok = header["frame"] == int(frame["index"])
        if manifest.get("roll_number") is not None:
            roll_ok = roll_ok and header["roll"] == int(manifest["roll_number"])
        header_ok = roll_ok
        header_status = "match" if header_ok else "mismatch"
    elif header:
        header_status = "parsed"

    passed = cer_ok and checksum_ok and header_ok
    result = {
        "passed": passed,
        "cer": None if cer_value is None else round(cer_value, 6),
        "wer": None if wer_value is None else round(wer_value, 6),
        "line_accuracy": None if line_value is None else round(line_value, 6),
        "max_cer": args.max_cer,
        "checksum_status": checksum_status,
        "header_status": header_status,
        "header": header,
        "footer_sha256": footer,
        "expected_sha256": want_hash,
        "frame": args.frame,
        "image": str(image_path),
    }
    print(f"result: {'PASS' if passed else 'FAIL'}")
    if cer_value is None:
        print("CER: n/a (no --expected-text)")
    else:
        print(f"CER: {cer_value:.4f} (max {args.max_cer:.4f})")
        print(f"WER: {wer_value:.4f}")
        print(f"line accuracy: {line_value:.4f}")
    print(f"checksum: {checksum_status}")
    if header:
        print(f"header: ROLL {header['roll']:02d}/{header['total_rolls']:02d} | "
              f"FR {header['frame']:02d}/{header['frames_per_roll']:02d} ({header_status})")
    else:
        print("header: not found")
    if footer:
        print(f"footer SHA256: {footer}")
    write_reports(result, args.report_json, args.report_md)
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
