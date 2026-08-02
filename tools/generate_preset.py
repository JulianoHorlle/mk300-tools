#!/usr/bin/env python3
"""Generate a MK300 .dzh preset from a JSON "tone spec" — the kind of
structured description an AI can produce when asked to translate a song's
tone into MK300 parameters.

Only fields present in the JSON are changed; everything else is kept as-is
from the base preset (default: samples/dzh/MK300_WTWTA INTRO BASE.dzh),
including any part of the format we haven't mapped yet.

Usage:
    python tools/generate_preset.py tone.json output.dzh [--base base.dzh]

Tone spec schema (all fields optional; see docs/tone_spec_schema.md for the
full reference and an example meant to be pasted into an AI prompt):

{
  "name": "string, up to 19 ASCII chars",
  "bpm": int,
  "preset_vol": int (0-100),

  "amp":  {"model": "catalog name, e.g. J900_HV", "model_index": int,
           "gain": int, "level": int, "bass": int, "middle": int,
           "treble": int, "reso": int, "presence": int, "bright": int},
  "cab":  {"enabled": bool, "model": "catalog name", "model_index": int,
           "level": int, "low_cut": int, "high_cut_hz": int},
  "ds":   {"enabled": bool, "model": "catalog name", "model_index": int,
           "gain": int, "level": int, "bass": int, "middle": int,
           "treble": int, "reso": int, "presence": int, "bright": int},
  "gate": {"enabled": bool, "model_index": int, "gate": int, "bias": int},
  "wah":  {"enabled": bool, "model_index": int, "value": int, "gain": int,
           "level": int},
  "fx":   {"enabled": bool, "model_index": int, "speed_hz": float,
           "q": int, "mix": int, "width": int, "level": int},
  "mod":  {"enabled": bool, "model_index": int, "speed_hz": float,
           "depth": int, "mix": int},
  "dly":  {"enabled": bool, "model_index": int, "time_ms": int,
           "feedback": int, "mix": int},
  "rev":  {"enabled": bool, "model_index": int, "decay": int, "mix": int,
           "high_pass": int, "low_pass": int, "mod_depth": int},
  "eq":   {"enabled": bool, "model_index": int,
           "bands_db": [100hz, 200hz, 400hz, 800hz, 1600hz, 3200hz]}
}

"model" (by name) only works for amp/cab/ds — those are the only blocks
with an officially documented catalog (docs/MK300_Preset_EN.pdf). For
mod/dly/rev/gate/wah/eq, use "model_index" directly — see docs/offsets.md
for the handful of known index/name pairs.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from mk300tools import catalogs, load, save, set_block_enabled  # noqa: E402

DEFAULT_BASE = Path(__file__).resolve().parent.parent / "samples" / "dzh" / "MK300_WTWTA INTRO BASE.dzh"

# Blocks with an official name catalog vs. index-only blocks.
NAMED_CATALOG_BLOCKS = {"amp": "amp", "cab": "cab", "ds": "ds"}


def resolve_model(block_key: str, spec: dict, current: int) -> int:
    if "model" in spec:
        catalog = NAMED_CATALOG_BLOCKS.get(block_key)
        if catalog is None:
            raise ValueError(f"bloco {block_key!r} não tem catálogo de nomes — use 'model_index'")
        return catalogs.index_for_name(catalog, spec["model"])
    if "model_index" in spec:
        return spec["model_index"]
    return current


def apply_block(target, spec: dict, block_key: str, scaled_fields: dict[str, tuple[str, callable]] | None = None) -> None:
    """Copies matching fields from `spec` onto the `target` dataclass
    instance. `scaled_fields` maps a spec-key to (attribute_name, scale_fn)
    for fields that need unit conversion (e.g. speed_hz -> speed_raw, x10)."""
    if hasattr(target, "model") and ("model" in spec or "model_index" in spec):
        target.model = resolve_model(block_key, spec, target.model)

    scaled_fields = scaled_fields or {}
    for key, value in spec.items():
        if key in ("model", "model_index", "enabled"):
            continue
        if key in scaled_fields:
            attr, scale_fn = scaled_fields[key]
            setattr(target, attr, scale_fn(value))
            continue
        if not hasattr(target, key):
            raise ValueError(f"campo desconhecido em '{block_key}': {key!r}")
        setattr(target, key, value)


def apply_eq(preset, spec: dict) -> None:
    if "model" in spec or "model_index" in spec:
        preset.eq.model = resolve_model("eq", spec, preset.eq.model)
    if "bands_db" in spec:
        bands = spec["bands_db"]
        if len(bands) != 6:
            raise ValueError("eq.bands_db precisa ter exatamente 6 valores (100/200/400/800/1600/3200 Hz)")
        fields = ("hz100_raw", "hz200_raw", "hz400_raw", "hz800_raw", "hz1600_raw", "hz3200_raw")
        for field, db in zip(fields, bands):
            setattr(preset.eq, field, round(db * 2))


def generate(spec: dict, base_path: Path):
    preset = load(base_path)

    if "name" in spec:
        preset.name = spec["name"]
    if "bpm" in spec:
        preset.bpm = spec["bpm"]
    if "preset_vol" in spec:
        preset.preset_vol = spec["preset_vol"]

    hz_scale = lambda v: round(v * 10)  # noqa: E731
    high_cut_scale = lambda v: round(v / 100)  # noqa: E731

    if "amp" in spec:
        apply_block(preset.amp, spec["amp"], "amp")
    if "cab" in spec:
        apply_block(preset.cab, spec["cab"], "cab", {"high_cut_hz": ("high_cut_raw", high_cut_scale)})
    if "ds" in spec:
        apply_block(preset.ds, spec["ds"], "ds")
    if "gate" in spec:
        apply_block(preset.gate, spec["gate"], "gate")
    if "wah" in spec:
        apply_block(preset.wah, spec["wah"], "wah")
    if "fx" in spec:
        apply_block(preset.fx, spec["fx"], "fx", {"speed_hz": ("speed_raw", hz_scale)})
    if "mod" in spec:
        apply_block(preset.mod, spec["mod"], "mod", {"speed_hz": ("speed_raw", hz_scale)})
    if "dly" in spec:
        apply_block(preset.dly, spec["dly"], "dly")
    if "rev" in spec:
        apply_block(preset.rev, spec["rev"], "rev")
    if "eq" in spec:
        apply_eq(preset, spec["eq"])

    # "enabled" flags live outside any single block's dataclass, so patch
    # preset.raw directly — save() copies it as the base for anything it
    # doesn't explicitly overwrite from the dataclasses.
    raw = bytearray(preset.raw)
    for block_key, block_name in (
        ("cab", "CAB"), ("ds", "DS"), ("gate", "GATE"), ("wah", "WAH"),
        ("fx", "FX"), ("mod", "MOD"), ("dly", "DLY"), ("rev", "REV"), ("eq", "EQ"),
    ):
        block_spec = spec.get(block_key)
        if block_spec and "enabled" in block_spec:
            set_block_enabled(raw, block_name, block_spec["enabled"])
    preset.raw = bytes(raw)

    return preset


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tone_spec", type=Path, help="Arquivo JSON com a descrição do timbre")
    ap.add_argument("output", type=Path, help="Caminho do .dzh a gerar")
    ap.add_argument("--base", type=Path, default=DEFAULT_BASE, help="Preset base (default: WTWTA INTRO BASE)")
    args = ap.parse_args()

    spec = json.loads(args.tone_spec.read_text(encoding="utf-8"))
    preset = generate(spec, args.base)
    save(args.output, preset)
    print(f"Gerado: {args.output}")


if __name__ == "__main__":
    main()
