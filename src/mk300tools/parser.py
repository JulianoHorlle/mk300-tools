"""Parser/writer for the M-VAVE MK300 .dzh preset format.

Offsets confirmed by hexdiff against the samples in samples/dzh/, and by
cross-referencing values shown in the official app (samples/screenshots/)
against the corresponding preset bytes — see docs/offsets.md for the full
map and confidence levels.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass
from pathlib import Path

FILE_SIZE = 448

NAME_OFFSET = 0
NAME_LENGTH = 20

PRESET_VOL_OFFSET = 24
BPM_OFFSET = 26

AMP_MODEL_OFFSET = 58

WAH_OFFSET = 66
WAH_PARAM_FIELDS = ("value", "gain", "level")
WAH_PARAMS_STRUCT = f"<{len(WAH_PARAM_FIELDS)}H"

FX_OFFSET = 90
FX_PARAM_FIELDS = ("speed_raw", "q", "mix", "width", "level")
FX_PARAMS_STRUCT = f"<{len(FX_PARAM_FIELDS)}H"

GATE_OFFSET = 114
GATE_PARAM_FIELDS = ("gate", "bias")
GATE_PARAMS_STRUCT = f"<{len(GATE_PARAM_FIELDS)}H"

DS_OFFSET = 138
DS_PARAM_FIELDS = ("gain", "level", "bass", "middle", "treble", "reso", "presence", "bright")
DS_PARAMS_STRUCT = f"<{len(DS_PARAM_FIELDS)}H"

AMP_PARAMS_OFFSET = 162
AMP_PARAM_FIELDS = ("gain", "level", "bass", "middle", "treble", "reso", "presence", "bright")
AMP_PARAMS_STRUCT = f"<{len(AMP_PARAM_FIELDS)}H"  # 8x uint16 little-endian

CAB_OFFSET = 186
CAB_PARAM_FIELDS = ("level", "low_cut", "high_cut_raw")
CAB_PARAMS_STRUCT = f"<{len(CAB_PARAM_FIELDS)}H"

MOD_OFFSET = 234
MOD_PARAM_FIELDS = ("speed_raw", "depth", "mix")
MOD_PARAMS_STRUCT = f"<{len(MOD_PARAM_FIELDS)}H"

DLY_OFFSET = 258
DLY_PARAM_FIELDS = ("time_ms", "feedback", "mix")
DLY_PARAMS_STRUCT = f"<{len(DLY_PARAM_FIELDS)}H"

REV_OFFSET = 282
REV_PARAM_FIELDS = ("decay", "mix", "high_pass", "low_pass", "mod_depth")
REV_PARAMS_STRUCT = f"<{len(REV_PARAM_FIELDS)}H"


@dataclass
class WahBlock:
    value: int
    gain: int
    level: int


@dataclass
class FxBlock:
    speed_raw: int  # raw value; actual speed in Hz = speed_raw / 10
    q: int
    mix: int
    width: int
    level: int

    @property
    def speed_hz(self) -> float:
        return self.speed_raw / 10


@dataclass
class GateBlock:
    gate: int
    bias: int


@dataclass
class DsBlock:
    gain: int
    level: int
    bass: int
    middle: int
    treble: int
    reso: int
    presence: int
    bright: int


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
class CabBlock:
    level: int
    low_cut: int
    high_cut_raw: int  # raw value; actual cutoff in Hz = high_cut_raw * 100

    @property
    def high_cut_hz(self) -> int:
        return self.high_cut_raw * 100


@dataclass
class ModBlock:
    speed_raw: int  # raw value; actual speed in Hz = speed_raw / 10
    depth: int
    mix: int

    @property
    def speed_hz(self) -> float:
        return self.speed_raw / 10


@dataclass
class DlyBlock:
    time_ms: int
    feedback: int
    mix: int


@dataclass
class RevBlock:
    decay: int
    mix: int
    high_pass: int
    low_pass: int
    mod_depth: int


@dataclass
class Preset:
    name: str
    preset_vol: int
    bpm: int
    wah: WahBlock
    fx: FxBlock
    gate: GateBlock
    ds: DsBlock
    amp: AmpBlock
    cab: CabBlock
    mod: ModBlock
    dly: DlyBlock
    rev: RevBlock
    raw: bytes  # full 448-byte original file, for round-tripping unmapped regions


def load(path: str | Path) -> Preset:
    data = Path(path).read_bytes()
    if len(data) != FILE_SIZE:
        raise ValueError(f"esperado {FILE_SIZE} bytes, arquivo tem {len(data)}: {path}")

    name_field = data[NAME_OFFSET:NAME_OFFSET + NAME_LENGTH]
    name = name_field.split(b"\x00", 1)[0].decode("ascii", errors="replace")

    preset_vol = struct.unpack_from("<H", data, PRESET_VOL_OFFSET)[0]
    bpm = struct.unpack_from("<H", data, BPM_OFFSET)[0]

    wah = WahBlock(*struct.unpack_from(WAH_PARAMS_STRUCT, data, WAH_OFFSET))
    fx = FxBlock(*struct.unpack_from(FX_PARAMS_STRUCT, data, FX_OFFSET))
    gate = GateBlock(*struct.unpack_from(GATE_PARAMS_STRUCT, data, GATE_OFFSET))
    ds = DsBlock(*struct.unpack_from(DS_PARAMS_STRUCT, data, DS_OFFSET))

    amp_model = data[AMP_MODEL_OFFSET]
    amp_values = struct.unpack_from(AMP_PARAMS_STRUCT, data, AMP_PARAMS_OFFSET)
    amp = AmpBlock(amp_model, *amp_values)

    cab = CabBlock(*struct.unpack_from(CAB_PARAMS_STRUCT, data, CAB_OFFSET))
    mod = ModBlock(*struct.unpack_from(MOD_PARAMS_STRUCT, data, MOD_OFFSET))
    dly = DlyBlock(*struct.unpack_from(DLY_PARAMS_STRUCT, data, DLY_OFFSET))
    rev = RevBlock(*struct.unpack_from(REV_PARAMS_STRUCT, data, REV_OFFSET))

    return Preset(
        name=name,
        preset_vol=preset_vol,
        bpm=bpm,
        wah=wah,
        fx=fx,
        gate=gate,
        ds=ds,
        amp=amp,
        cab=cab,
        mod=mod,
        dly=dly,
        rev=rev,
        raw=data,
    )


def save(path: str | Path, preset: Preset) -> None:
    """Writes preset back to disk, patching only the mapped fields into a
    copy of the original raw bytes. Everything else in the 448-byte file is
    preserved untouched, since large parts of the format are still unmapped
    (see docs/offsets.md)."""
    if len(preset.raw) != FILE_SIZE:
        raise ValueError(f"preset.raw precisa ter {FILE_SIZE} bytes")

    data = bytearray(preset.raw)

    name_bytes = preset.name.encode("ascii")[:NAME_LENGTH - 1]
    data[NAME_OFFSET:NAME_OFFSET + NAME_LENGTH] = name_bytes.ljust(NAME_LENGTH, b"\x00")

    struct.pack_into("<H", data, PRESET_VOL_OFFSET, preset.preset_vol)
    struct.pack_into("<H", data, BPM_OFFSET, preset.bpm)

    wah_values = tuple(getattr(preset.wah, field) for field in WAH_PARAM_FIELDS)
    struct.pack_into(WAH_PARAMS_STRUCT, data, WAH_OFFSET, *wah_values)

    fx_values = tuple(getattr(preset.fx, field) for field in FX_PARAM_FIELDS)
    struct.pack_into(FX_PARAMS_STRUCT, data, FX_OFFSET, *fx_values)

    gate_values = tuple(getattr(preset.gate, field) for field in GATE_PARAM_FIELDS)
    struct.pack_into(GATE_PARAMS_STRUCT, data, GATE_OFFSET, *gate_values)

    ds_values = tuple(getattr(preset.ds, field) for field in DS_PARAM_FIELDS)
    struct.pack_into(DS_PARAMS_STRUCT, data, DS_OFFSET, *ds_values)

    data[AMP_MODEL_OFFSET] = preset.amp.model
    amp_values = tuple(getattr(preset.amp, field) for field in AMP_PARAM_FIELDS)
    struct.pack_into(AMP_PARAMS_STRUCT, data, AMP_PARAMS_OFFSET, *amp_values)

    cab_values = tuple(getattr(preset.cab, field) for field in CAB_PARAM_FIELDS)
    struct.pack_into(CAB_PARAMS_STRUCT, data, CAB_OFFSET, *cab_values)

    mod_values = tuple(getattr(preset.mod, field) for field in MOD_PARAM_FIELDS)
    struct.pack_into(MOD_PARAMS_STRUCT, data, MOD_OFFSET, *mod_values)

    dly_values = tuple(getattr(preset.dly, field) for field in DLY_PARAM_FIELDS)
    struct.pack_into(DLY_PARAMS_STRUCT, data, DLY_OFFSET, *dly_values)

    rev_values = tuple(getattr(preset.rev, field) for field in REV_PARAM_FIELDS)
    struct.pack_into(REV_PARAMS_STRUCT, data, REV_OFFSET, *rev_values)

    Path(path).write_bytes(bytes(data))
