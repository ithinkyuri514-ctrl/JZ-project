#!/usr/bin/env python3
"""Compare PolyBench deriche dump files with a small floating-point tolerance."""

from __future__ import annotations

import math
import sys
from pathlib import Path


def numbers(path: Path) -> list[float]:
    text = path.read_text()
    if "==BEGIN DUMP_ARRAYS==" in text:
        lines = text.strip().splitlines()
        if (lines[:2] != ["==BEGIN DUMP_ARRAYS==", "begin dump: imgOut"] or
                lines[-2:] != ["end   dump: imgOut", "==END   DUMP_ARRAYS=="]):
            raise ValueError(f"incomplete imgOut dump in {path}")
        text = " ".join(lines[2:-2])
    values = [float(token) for token in text.split()]
    if not values or not all(map(math.isfinite, values)):
        raise ValueError(f"empty or non-finite output in {path}")
    return values


def main() -> int:
    if len(sys.argv) != 3:
        print(f"usage: {sys.argv[0]} BASELINE OPTIMIZED", file=sys.stderr)
        return 2

    base_path = Path(sys.argv[1])
    opt_path = Path(sys.argv[2])
    try:
        base = numbers(base_path)
        opt = numbers(opt_path)
    except (OSError, ValueError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1

    if len(base) != len(opt):
        print(f"FAIL: token count differs: {len(base)} vs {len(opt)}")
        return 1

    max_abs = 0.0
    max_rel = 0.0
    worst = -1
    mismatches = 0
    for index, (left, right) in enumerate(zip(base, opt)):
        absolute = abs(left - right)
        relative = absolute / max(abs(left), abs(right), 1e-12)
        if absolute > max_abs:
            max_abs = absolute
            worst = index
        max_rel = max(max_rel, relative)
        if not math.isclose(left, right, rel_tol=1e-5, abs_tol=1e-6):
            mismatches += 1

    # The default PolyBench dump format prints two decimals. For meaningful
    # floating-point checks, build a temporary copy with a higher-precision
    # DATA_PRINTF_MODIFIER as described in DERICHE_WORK.md.
    ok = mismatches == 0
    status = "PASS" if ok else "FAIL"
    print(f"{status}: values={len(base)} mismatches={mismatches} max_abs={max_abs:.6g} max_rel={max_rel:.6g} worst_index={worst}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
