#!/usr/bin/env python3
"""Print the parsed contents of one or more .dzh preset files.

Usage:
    python tools/inspect_preset.py <file.dzh> [file2.dzh ...]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from mk300tools import load  # noqa: E402


def main() -> None:
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    for arg in sys.argv[1:]:
        preset = load(arg)
        print(f"== {arg} ==")
        print(f"  nome: {preset.name!r}")
        print(f"  amp model: {preset.amp.model}")
        for field in ("gain", "level", "bass", "middle", "treble", "reso", "presence", "bright"):
            print(f"  {field:9s}: {getattr(preset.amp, field)}")
        print()


if __name__ == "__main__":
    main()
