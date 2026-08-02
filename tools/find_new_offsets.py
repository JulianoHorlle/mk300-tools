#!/usr/bin/env python3
"""Diff a batch of cumulative-edit samples against the WTWTA base preset,
filtering out already-mapped offset ranges, to surface the offset(s) that
correspond to each file's (single) new/changed parameter.

Usage:
    python tools/find_new_offsets.py <base.dzh> <file1.dzh> [file2.dzh ...]
"""
import sys
from pathlib import Path

# Ranges already understood — see docs/offsets.md. Changes inside these
# ranges are expected noise from prior cumulative edits and get filtered out.
KNOWN_RANGES = [
    (24, 28),    # preset vol, bpm
    (32, 54),    # block order + enabled arrays
    (58, 60),    # amp model + unknown byte 59
    (63, 64),    # cab model
    (96, 98),    # FX Width (tentative)
    (114, 118),  # GATE: gate, bias
    (162, 178),  # AMP block
    (186, 192),  # CAB block
    (234, 240),  # MOD block
    (258, 264),  # DLY block
    (282, 292),  # REV block
]


def in_known_range(offset: int) -> bool:
    return any(lo <= offset < hi for lo, hi in KNOWN_RANGES)


def main() -> None:
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)

    base_path = Path(sys.argv[1])
    base = base_path.read_bytes()

    for arg in sys.argv[2:]:
        path = Path(arg)
        data = path.read_bytes()
        leftover = [
            (off, base[off], data[off])
            for off in range(len(base))
            if base[off] != data[off] and not in_known_range(off)
        ]
        print(f"== {path.name} ==")
        if not leftover:
            print("  (nada fora das faixas conhecidas)")
        for off, a, b in leftover:
            print(f"  offset {off:3d}: {a:3d} -> {b:3d}")
        print()


if __name__ == "__main__":
    main()
