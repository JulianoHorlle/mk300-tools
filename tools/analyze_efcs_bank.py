#!/usr/bin/env python3
"""Analyze the M-EFCS bundled preset bank (mk300_am3_preset.bin / am4) to
help discover unmapped .dzh offsets. Each bank is 160 records of 448 bytes
followed by an 8-byte "PATCHEND" footer — the exact same layout as our own
.dzh files.

Usage:
    python tools/analyze_efcs_bank.py <bank.bin>
"""
import sys
from pathlib import Path

FILE_SIZE = 448
NUM_RECORDS = 160

# Ranges already understood — see docs/offsets.md.
KNOWN_RANGES = [
    (0, 20), (24, 28), (32, 54), (58, 60), (63, 64),
    (66, 72), (90, 100), (114, 118), (138, 154),
    (162, 178), (186, 192), (210, 222), (234, 240), (258, 264), (282, 292),
]


def in_known_range(offset: int) -> bool:
    return any(lo <= offset < hi for lo, hi in KNOWN_RANGES)


def main() -> None:
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(1)

    data = Path(sys.argv[1]).read_bytes()
    records = [data[i * FILE_SIZE:(i + 1) * FILE_SIZE] for i in range(NUM_RECORDS)]
    footer = data[NUM_RECORDS * FILE_SIZE:]
    print(f"{len(records)} records, footer={footer!r}\n")

    print(f"{'offset':>6} {'#distinct':>9} {'min':>4} {'max':>4}  sample values")
    for offset in range(FILE_SIZE):
        if in_known_range(offset):
            continue
        values = [rec[offset] for rec in records]
        distinct = sorted(set(values))
        if len(distinct) < 2:
            continue  # constant byte, not interesting
        if len(distinct) > 40:
            continue  # too noisy to be a small model index
        sample = distinct[:12]
        print(f"{offset:>6} {len(distinct):>9} {min(distinct):>4} {max(distinct):>4}  {sample}")


if __name__ == "__main__":
    main()
