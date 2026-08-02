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
        print(f"  preset vol: {preset.preset_vol}")
        print(f"  bpm: {preset.bpm}")
        print(f"  wah: model={preset.wah.model} value={preset.wah.value} gain={preset.wah.gain} "
              f"level={preset.wah.level}")
        print(f"  fx: model={preset.fx.model} speed={preset.fx.speed_hz}Hz q={preset.fx.q} "
              f"mix={preset.fx.mix} width={preset.fx.width}")
        print(f"  gate: model={preset.gate.model} gate={preset.gate.gate} bias={preset.gate.bias}")
        print(f"  ds model: {preset.ds.model}")
        for field in ("gain", "level", "bass", "middle", "treble", "reso", "presence", "bright"):
            print(f"    ds.{field:9s}: {getattr(preset.ds, field)}")
        print(f"  amp model: {preset.amp.model}")
        eq = preset.eq
        print(f"  eq: model={eq.model} 100Hz={eq.hz100_db}dB 200Hz={eq.hz200_db}dB 400Hz={eq.hz400_db}dB "
              f"800Hz={eq.hz800_db}dB 1600Hz={eq.hz1600_db}dB 3200Hz={eq.hz3200_db}dB")
        for field in ("gain", "level", "bass", "middle", "treble", "reso", "presence", "bright"):
            print(f"    {field:9s}: {getattr(preset.amp, field)}")
        print(f"  cab: model={preset.cab.model} level={preset.cab.level} low_cut={preset.cab.low_cut} "
              f"high_cut={preset.cab.high_cut_hz}Hz")
        print(f"  mod model: {preset.mod.model}")
        print(f"  dly model: {preset.dly.model}")
        print(f"  mod: speed={preset.mod.speed_hz}Hz depth={preset.mod.depth} mix={preset.mod.mix}")
        print(f"  dly: time={preset.dly.time_ms}ms feedback={preset.dly.feedback} mix={preset.dly.mix}")
        print(f"  rev: model={preset.rev.model} decay={preset.rev.decay} mix={preset.rev.mix} "
              f"high_pass={preset.rev.high_pass} low_pass={preset.rev.low_pass} "
              f"mod_depth={preset.rev.mod_depth}")
        print()


if __name__ == "__main__":
    main()
