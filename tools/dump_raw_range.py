#!/usr/bin/env python3
"""Print a raw byte range (decimal) for every .dzh sample, side by side.

Usage:
    python tools/dump_raw_range.py <start> <end> [samples_dir]
"""
import sys
from pathlib import Path


def main() -> None:
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)

    start, end = int(sys.argv[1]), int(sys.argv[2])
    samples_dir = Path(sys.argv[3]) if len(sys.argv) > 3 else Path("samples/dzh")
    files = sorted(samples_dir.glob("*.dzh"))

    offsets = list(range(start, end))
    header = f"{'arquivo':<32}" + "".join(f"{o:>5}" for o in offsets)
    print(header)
    print("-" * len(header))
    for f in files:
        data = f.read_bytes()
        row = f"{f.name:<32}"
        for o in offsets:
            val = data[o] if o < len(data) else None
            row += f"{val if val is not None else '--':>5}"
        print(row)


if __name__ == "__main__":
    main()
