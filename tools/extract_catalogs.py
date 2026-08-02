#!/usr/bin/env python3
"""Extract the official AMP/CAB/DS model catalogs from docs/MK300_Preset_EN.pdf
into structured JSON files under src/mk300tools/catalogs/.

Each entry's zero-based index (used in .dzh model bytes) is its manual
number minus 1 — confirmed in docs/offsets.md against real samples.

Usage:
    python tools/extract_catalogs.py
"""
import json
import re
from pathlib import Path

import pdfplumber

ROOT = Path(__file__).resolve().parent.parent
PDF_PATH = ROOT / "docs" / "MK300_Preset_EN.pdf"
OUT_DIR = ROOT / "src" / "mk300tools" / "catalogs"

SECTIONS = {
    "AMP": "amp.json",
    "CAB": "cab.json",
    "DS": "ds.json",
}

# Matches the start of an entry: "<number><Name> <type-field> Based on|Sampling ...".
# type-field is a single non-space token (e.g. "Clean", "1x12", "Overdrive").
START_RE = re.compile(
    r"(\d+)([A-Za-z0-9_\- ]+?)\s+(\S+)\s+(?=Based on|Sampling)"
)


def parse_section(section_text: str) -> list[dict]:
    starts = list(START_RE.finditer(section_text))
    entries = []
    for i, m in enumerate(starts):
        number, name, type_ = m.group(1), m.group(2).strip(), m.group(3)
        desc_start = m.end()
        desc_end = starts[i + 1].start() if i + 1 < len(starts) else len(section_text)
        description = " ".join(section_text[desc_start:desc_end].split())
        entries.append({
            "index": int(number) - 1,
            "manual_number": int(number),
            "name": name,
            "type": type_,
            "description": description,
        })
    return entries


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    with pdfplumber.open(PDF_PATH) as pdf:
        full_text = "\n".join((page.extract_text() or "") for page in pdf.pages)

    lines = full_text.split("\n")

    # Slice the raw text into per-section chunks using the section header
    # lines ("AMP", "CAB", "DS", "PRESET") as boundaries.
    boundaries = []
    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped in SECTIONS or stripped == "PRESET":
            boundaries.append((i, stripped))

    section_text = {}
    for idx, (line_no, name) in enumerate(boundaries):
        if name not in SECTIONS:
            continue
        next_line_no = boundaries[idx + 1][0] if idx + 1 < len(boundaries) else len(lines)
        chunk = "\n".join(lines[line_no + 1:next_line_no])
        section_text.setdefault(name, "")
        section_text[name] += "\n" + chunk

    for section, filename in SECTIONS.items():
        entries = parse_section(section_text.get(section, ""))
        out_path = OUT_DIR / filename
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(entries, f, ensure_ascii=False, indent=2)
        print(f"{section}: {len(entries)} itens -> {out_path}")


if __name__ == "__main__":
    main()
