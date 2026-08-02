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

BLOCK_NAMES = ("WAH", "FX", "GATE", "DS", "AMP", "CAB", "EQ", "MOD", "DLY", "REV", "VOL")
BLOCK_ORDER_OFFSET = 32
BLOCK_ENABLED_OFFSET = 43

WAH_MODEL_OFFSET = 54
FX_MODEL_OFFSET = 55
GATE_MODEL_OFFSET = 56
DS_MODEL_OFFSET = 57
AMP_MODEL_OFFSET = 58
CAB_MODEL_OFFSET = 59
EQ_MODEL_OFFSET = 60
MOD_MODEL_OFFSET = 61
DLY_MODEL_OFFSET = 62
REV_MODEL_OFFSET = 63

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

EQ_OFFSET = 210
EQ_PARAM_FIELDS = ("hz100_raw", "hz200_raw", "hz400_raw", "hz800_raw", "hz1600_raw", "hz3200_raw")
# Signed: cuts (negative dB) are unconfirmed on real hardware, but GATE's
# threshold field showed the same two's-complement pattern for negative
# values (see docs/offsets.md) — used here by inference, not yet verified.
EQ_PARAMS_STRUCT = f"<{len(EQ_PARAM_FIELDS)}h"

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
    model: int
    value: int
    gain: int
    level: int


@dataclass
class FxBlock:
    model: int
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
    # "gate"'s raw meaning depends on model: 0-100 sensitivity for "AI Gate"
    # (model 0), but a signed dB-ish threshold for "Hard Gate" (model 2) —
    # seen as a large uint16 like 65412, which is -60 as a signed int16.
    # Stored here as the raw unsigned value; interpret per model as needed.
    model: int
    gate: int
    bias: int


@dataclass
class DsBlock:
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
class EqBlock:
    """6-band graphic EQ. Each raw value is dB gain * 2 (half-dB steps);
    0 means the band hasn't been touched (0 dB / flat). `model` selects the
    band-frequency set, e.g. 0="Guitar EQ" (100/200/400/800/1600/3200 Hz),
    1="Bass EQ" (likely different frequencies — not yet confirmed)."""
    model: int
    hz100_raw: int
    hz200_raw: int
    hz400_raw: int
    hz800_raw: int
    hz1600_raw: int
    hz3200_raw: int

    @property
    def hz100_db(self) -> float:
        return self.hz100_raw / 2

    @property
    def hz200_db(self) -> float:
        return self.hz200_raw / 2

    @property
    def hz400_db(self) -> float:
        return self.hz400_raw / 2

    @property
    def hz800_db(self) -> float:
        return self.hz800_raw / 2

    @property
    def hz1600_db(self) -> float:
        return self.hz1600_raw / 2

    @property
    def hz3200_db(self) -> float:
        return self.hz3200_raw / 2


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
    model: int
    level: int
    low_cut: int
    high_cut_raw: int  # raw value; actual cutoff in Hz = high_cut_raw * 100

    @property
    def high_cut_hz(self) -> int:
        return self.high_cut_raw * 100


@dataclass
class ModBlock:
    model: int
    speed_raw: int  # raw value; actual speed in Hz = speed_raw / 10
    depth: int
    mix: int

    @property
    def speed_hz(self) -> float:
        return self.speed_raw / 10


@dataclass
class DlyBlock:
    model: int
    time_ms: int
    feedback: int
    mix: int


@dataclass
class RevBlock:
    model: int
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
    eq: EqBlock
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

    wah = WahBlock(data[WAH_MODEL_OFFSET], *struct.unpack_from(WAH_PARAMS_STRUCT, data, WAH_OFFSET))
    fx = FxBlock(data[FX_MODEL_OFFSET], *struct.unpack_from(FX_PARAMS_STRUCT, data, FX_OFFSET))
    gate = GateBlock(data[GATE_MODEL_OFFSET], *struct.unpack_from(GATE_PARAMS_STRUCT, data, GATE_OFFSET))
    ds = DsBlock(data[DS_MODEL_OFFSET], *struct.unpack_from(DS_PARAMS_STRUCT, data, DS_OFFSET))

    amp_model = data[AMP_MODEL_OFFSET]
    amp_values = struct.unpack_from(AMP_PARAMS_STRUCT, data, AMP_PARAMS_OFFSET)
    amp = AmpBlock(amp_model, *amp_values)

    eq = EqBlock(data[EQ_MODEL_OFFSET], *struct.unpack_from(EQ_PARAMS_STRUCT, data, EQ_OFFSET))

    cab_model = data[CAB_MODEL_OFFSET]
    cab_values = struct.unpack_from(CAB_PARAMS_STRUCT, data, CAB_OFFSET)
    cab = CabBlock(cab_model, *cab_values)
    mod = ModBlock(data[MOD_MODEL_OFFSET], *struct.unpack_from(MOD_PARAMS_STRUCT, data, MOD_OFFSET))
    dly = DlyBlock(data[DLY_MODEL_OFFSET], *struct.unpack_from(DLY_PARAMS_STRUCT, data, DLY_OFFSET))
    rev = RevBlock(data[REV_MODEL_OFFSET], *struct.unpack_from(REV_PARAMS_STRUCT, data, REV_OFFSET))

    return Preset(
        name=name,
        preset_vol=preset_vol,
        bpm=bpm,
        wah=wah,
        fx=fx,
        gate=gate,
        ds=ds,
        amp=amp,
        eq=eq,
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

    data[WAH_MODEL_OFFSET] = preset.wah.model
    wah_values = tuple(getattr(preset.wah, field) for field in WAH_PARAM_FIELDS)
    struct.pack_into(WAH_PARAMS_STRUCT, data, WAH_OFFSET, *wah_values)

    data[FX_MODEL_OFFSET] = preset.fx.model
    fx_values = tuple(getattr(preset.fx, field) for field in FX_PARAM_FIELDS)
    struct.pack_into(FX_PARAMS_STRUCT, data, FX_OFFSET, *fx_values)

    data[GATE_MODEL_OFFSET] = preset.gate.model
    gate_values = tuple(getattr(preset.gate, field) for field in GATE_PARAM_FIELDS)
    struct.pack_into(GATE_PARAMS_STRUCT, data, GATE_OFFSET, *gate_values)

    data[DS_MODEL_OFFSET] = preset.ds.model
    ds_values = tuple(getattr(preset.ds, field) for field in DS_PARAM_FIELDS)
    struct.pack_into(DS_PARAMS_STRUCT, data, DS_OFFSET, *ds_values)

    data[AMP_MODEL_OFFSET] = preset.amp.model
    amp_values = tuple(getattr(preset.amp, field) for field in AMP_PARAM_FIELDS)
    struct.pack_into(AMP_PARAMS_STRUCT, data, AMP_PARAMS_OFFSET, *amp_values)

    data[EQ_MODEL_OFFSET] = preset.eq.model
    eq_values = tuple(getattr(preset.eq, field) for field in EQ_PARAM_FIELDS)
    struct.pack_into(EQ_PARAMS_STRUCT, data, EQ_OFFSET, *eq_values)

    data[CAB_MODEL_OFFSET] = preset.cab.model
    cab_values = tuple(getattr(preset.cab, field) for field in CAB_PARAM_FIELDS)
    struct.pack_into(CAB_PARAMS_STRUCT, data, CAB_OFFSET, *cab_values)

    data[MOD_MODEL_OFFSET] = preset.mod.model
    mod_values = tuple(getattr(preset.mod, field) for field in MOD_PARAM_FIELDS)
    struct.pack_into(MOD_PARAMS_STRUCT, data, MOD_OFFSET, *mod_values)

    data[DLY_MODEL_OFFSET] = preset.dly.model
    dly_values = tuple(getattr(preset.dly, field) for field in DLY_PARAM_FIELDS)
    struct.pack_into(DLY_PARAMS_STRUCT, data, DLY_OFFSET, *dly_values)

    data[REV_MODEL_OFFSET] = preset.rev.model
    rev_values = tuple(getattr(preset.rev, field) for field in REV_PARAM_FIELDS)
    struct.pack_into(REV_PARAMS_STRUCT, data, REV_OFFSET, *rev_values)

    Path(path).write_bytes(bytes(data))


def block_order(data: bytes) -> list[str]:
    """Chain order, one block name per position (offset 32-42)."""
    return [BLOCK_NAMES[b] for b in data[BLOCK_ORDER_OFFSET:BLOCK_ORDER_OFFSET + 11]]


def block_enabled_map(data: bytes) -> dict[str, bool]:
    """Which blocks are enabled, keyed by block name (positional array at
    offset 43-53, read alongside the order array)."""
    order = block_order(data)
    flags = data[BLOCK_ENABLED_OFFSET:BLOCK_ENABLED_OFFSET + 11]
    return {name: bool(flag) for name, flag in zip(order, flags)}


def set_block_enabled(data: bytearray, block_name: str, enabled: bool) -> None:
    """Mutates `data` in place, toggling one block's enabled flag."""
    order = block_order(bytes(data))
    pos = order.index(block_name)
    data[BLOCK_ENABLED_OFFSET + pos] = 1 if enabled else 0
