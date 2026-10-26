#!/usr/bin/env python3
"""CLI entrypoint for Stage 1 of the SIT CSE Knowledge Graph project.

Usage (Windows PowerShell, from inside the extracted project folder):
    python run_pipeline.py --input data\\00_input\\sit-kg-scraper-recovery-bundle.zip --output out

Usage (default args, zero-config, uses the bundled original upload):
    python run_pipeline.py
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from sitkg_pipeline import pipeline  # noqa: E402
from sitkg_pipeline.hashing import HashIntegrityError  # noqa: E402

DEFAULT_INPUT = PROJECT_ROOT / "data" / "00_input" / "sit-kg-scraper-recovery-bundle.zip"
DEFAULT_OUTPUT = PROJECT_ROOT / "out"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT,
                         help="Path to the recovery bundle zip (default: the bundled original upload)")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT,
                         help="Output directory (default: ./out, overwritten on each run)")
    args = parser.parse_args()

    if not args.input.exists():
        print(f"ERROR: input zip not found: {args.input}", file=sys.stderr)
        return 2

    try:
        result = pipeline.run(args.input, args.output)
    except HashIntegrityError as exc:
        print(f"ERROR: snapshot hash integrity check failed, no output written: {exc}", file=sys.stderr)
        return 3

    print(f"Pipeline run complete. Output written to: {result.output_dir}")
    print(f"Verified snapshot sha256: {result.verified_hash}")
    print("")
    print("Record counts:")
    for k, v in result.counts.items():
        print(f"  {k}: {v}")
    print("")
    if result.errors:
        print(f"VALIDATION ERRORS: {len(result.errors)} (see 03_reports/validation_report.md)", file=sys.stderr)
    if result.warnings:
        print(f"Validation warnings: {len(result.warnings)} (see 03_reports/validation_report.md)")

    return 1 if result.errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
