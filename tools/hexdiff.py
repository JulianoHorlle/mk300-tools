#!/usr/bin/env python3
"""Compare two .dzh files byte-by-byte and report differing offsets.

Usage:
    python tools/hexdiff.py <file_a> <file_b>
"""
import sys
from pathlib import Path


def hexdiff(path_a: Path, path_b: Path) -> list[tuple[int, int, int]]:
    data_a = path_a.read_bytes()
    data_b = path_b.read_bytes()
    length = max(len(data_a), len(data_b))
    diffs = []
    for offset in range(length):
        byte_a = data_a[offset] if offset < len(data_a) else None
        byte_b = data_b[offset] if offset < len(data_b) else None
        if byte_a != byte_b:
            diffs.append((offset, byte_a, byte_b))
    return diffs


def main() -> None:
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)

    path_a, path_b = Path(sys.argv[1]), Path(sys.argv[2])
    diffs = hexdiff(path_a, path_b)

    if not diffs:
        print(f"Nenhuma diferença entre {path_a.name} e {path_b.name}.")
        return

    print(f"{len(diffs)} byte(s) diferentes entre {path_a.name} e {path_b.name}:\n")
    print(f"{'offset':>8} {'hex':>6} {'A (dec)':>8} {'A (hex)':>8} {'B (dec)':>8} {'B (hex)':>8}")
    for offset, byte_a, byte_b in diffs:
        a_dec = "--" if byte_a is None else byte_a
        a_hex = "--" if byte_a is None else f"0x{byte_a:02X}"
        b_dec = "--" if byte_b is None else byte_b
        b_hex = "--" if byte_b is None else f"0x{byte_b:02X}"
        print(f"{offset:>8} {offset:#06x} {a_dec:>8} {a_hex:>8} {b_dec:>8} {b_hex:>8}")


if __name__ == "__main__":
    main()
