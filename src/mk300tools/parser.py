"""Parser/writer for the M-VAVE MK300 .dzh preset format.

Offsets confirmed by hexdiff against the samples in samples/dzh/ —
see docs/offsets.md for the full map and confidence levels.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass
from pathlib import Path

FILE_SIZE = 448

NAME_OFFSET = 0
NAME_LENGTH = 20

AMP_MODEL_OFFSET = 58

AMP_PARAMS_OFFSET = 162
AMP_PARAM_FIELDS = ("gain", "level", "bass", "middle", "treble", "reso", "presence", "bright")
AMP_PARAMS_STRUCT = f"<{len(AMP_PARAM_FIELDS)}H"  # 8x uint16 little-endian


@dataclass
class AmpBlock:
    model: int
    gain: int
    level: int
    bass: int
    middle: int
    treble: int
    reso: int
    presence: int
    bright: int


@dataclass
class Preset:
    name: str
    amp: AmpBlock
    raw: bytes  # full 448-byte original file, for round-tripping unmapped regions


def load(path: str | Path) -> Preset:
    data = Path(path).read_bytes()
    if len(data) != FILE_SIZE:
        raise ValueError(f"esperado {FILE_SIZE} bytes, arquivo tem {len(data)}: {path}")

    name_field = data[NAME_OFFSET:NAME_OFFSET + NAME_LENGTH]
    name = name_field.split(b"\x00", 1)[0].decode("ascii", errors="replace")

    model = data[AMP_MODEL_OFFSET]
    values = struct.unpack_from(AMP_PARAMS_STRUCT, data, AMP_PARAMS_OFFSET)
    amp = AmpBlock(model, *values)

    return Preset(name=name, amp=amp, raw=data)


def save(path: str | Path, preset: Preset) -> None:
    """Writes preset back to disk, patching only the mapped fields
    (name, amp model, amp params) into a copy of the original raw bytes.
    Everything else in the 448-byte file is preserved untouched, since
    large parts of the format are still unmapped (see docs/offsets.md)."""
    if len(preset.raw) != FILE_SIZE:
        raise ValueError(f"preset.raw precisa ter {FILE_SIZE} bytes")

    data = bytearray(preset.raw)

    name_bytes = preset.name.encode("ascii")[:NAME_LENGTH - 1]
    data[NAME_OFFSET:NAME_OFFSET + NAME_LENGTH] = name_bytes.ljust(NAME_LENGTH, b"\x00")

    data[AMP_MODEL_OFFSET] = preset.amp.model
    values = tuple(getattr(preset.amp, field) for field in AMP_PARAM_FIELDS)
    struct.pack_into(AMP_PARAMS_STRUCT, data, AMP_PARAMS_OFFSET, *values)

    Path(path).write_bytes(bytes(data))
