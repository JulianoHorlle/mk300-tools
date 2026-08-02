#!/usr/bin/env python3
"""Dump known/candidate AMP-block offsets for every .dzh sample, side by side.

Usage:
    python tools/dump_amp_block.py [samples_dir]
"""
import sys
from pathlib import Path

# offset -> label, per the v0.1 master document
KNOWN_OFFSETS = {
    58: "AmpModel",
    162: "Gain",
    164: "Level",
    166: "Bass",
    168: "Middle",
    170: "Treble",
    172: "Reso",
    174: "Presence",
    176: "Bright",
}


def main() -> None:
    samples_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("samples/dzh")
    files = sorted(samples_dir.glob("*.dzh"))
    if not files:
        print(f"Nenhum .dzh encontrado em {samples_dir}")
        return

    offsets = sorted(KNOWN_OFFSETS)
    header = f"{'arquivo':<32}" + "".join(f"{KNOWN_OFFSETS[o]:>10}" for o in offsets)
    print(header)
    print("-" * len(header))
    for f in files:
        data = f.read_bytes()
        row = f"{f.name:<32}"
        for o in offsets:
            val = data[o] if o < len(data) else None
            row += f"{val if val is not None else '--':>10}"
        print(row)


if __name__ == "__main__":
    main()
