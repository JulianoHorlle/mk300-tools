"""Lookup tables for the official AMP/CAB/DS model catalogs (from the
M-VAVE manual, docs/MK300_Preset_EN.pdf), extracted by
tools/extract_catalogs.py into src/mk300tools/catalogs/*.json.

Only AMP, CAB and DS have an official, documented catalog. MOD/DLY/REV/
GATE/WAH/EQ model indices are confirmed to exist (see docs/offsets.md) but
their full name lists are not documented anywhere — name lookups for those
blocks are not available here.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

CATALOGS_DIR = Path(__file__).resolve().parent / "catalogs"


@lru_cache(maxsize=None)
def _load(block: str) -> list[dict]:
    path = CATALOGS_DIR / f"{block}.json"
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def entries(block: str) -> list[dict]:
    """Returns the full catalog list for 'amp', 'cab' or 'ds'."""
    return _load(block)


def index_for_name(block: str, name: str) -> int:
    """Case-insensitive exact-match lookup of a model name to its
    zero-based .dzh index. Raises KeyError if not found."""
    target = name.strip().lower()
    for entry in _load(block):
        if entry["name"].lower() == target:
            return entry["index"]
    raise KeyError(f"modelo {block!r} não encontrado no catálogo: {name!r}")


def name_for_index(block: str, index: int) -> str:
    """Reverse lookup: zero-based index to model name. Raises KeyError if
    out of range."""
    for entry in _load(block):
        if entry["index"] == index:
            return entry["name"]
    raise KeyError(f"índice {index} fora do catálogo de {block!r}")
