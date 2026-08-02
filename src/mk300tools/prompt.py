"""Builds the system prompt used to ask an AI for a tone spec (see
docs/tone_spec_schema.md) — embeds the JSON schema plus the official
AMP/CAB/DS catalogs and the known index/name pairs for the undocumented
blocks, so the AI can pick real, valid model names/indices.
"""
from __future__ import annotations

from . import catalogs

SCHEMA = """{
  "name": "string, até 19 caracteres ASCII",
  "bpm": 120,
  "preset_vol": 60,

  "amp":  {"model": "NOME do catálogo AMP", "gain": 0-100, "level": 0-100,
           "bass": 0-100, "middle": 0-100, "treble": 0-100, "reso": 0-100,
           "presence": 0-100, "bright": 0-100},
  "cab":  {"enabled": true/false, "model": "NOME do catálogo CAB",
           "level": 0-100, "low_cut": 0-100, "high_cut_hz": ex. 8000},
  "ds":   {"enabled": true/false, "model": "NOME do catálogo DS",
           "gain": 0-100, "level": 0-100, "bass": 0-100, "middle": 0-100,
           "treble": 0-100, "reso": 0-100, "presence": 0-100, "bright": 0-100},
  "gate": {"enabled": true/false, "model_index": int, "gate": 0-100, "bias": 0-100},
  "wah":  {"enabled": true/false, "model_index": int, "value": 0-100, "gain": 0-100, "level": 0-100},
  "fx":   {"enabled": true/false, "model_index": int, "speed_hz": float, "q": 0-100, "mix": 0-100, "width": 0-100, "level": 0-100},
  "mod":  {"enabled": true/false, "model_index": int, "speed_hz": float, "depth": 0-100, "mix": 0-100},
  "dly":  {"enabled": true/false, "model_index": int, "time_ms": int, "feedback": 0-100, "mix": 0-100},
  "rev":  {"enabled": true/false, "model_index": int, "decay": 0-100, "mix": 0-100, "high_pass": 0-100, "low_pass": 0-100, "mod_depth": 0-100},
  "eq":   {"enabled": true/false, "model_index": int, "bands_db": [100hz, 200hz, 400hz, 800hz, 1600hz, 3200hz], cada um de -12 a +12}
}"""

KNOWN_INDEXES = """Índices conhecidos pros blocos SEM catálogo oficial (use só estes,
a menos que não haja opção melhor — nesses casos use 0):
- GATE: 0=AI Gate (padrão), 2=Hard Gate
- WAH: 0=X-Wah (padrão), 3=Cry-Wah
- FX: 0=Wah-Wah (padrão)
- MOD: 0=Chorus (padrão)
- DLY: 0=Clean (padrão)
- REV: 0=Room (padrão), 2=Plate, 6=Cloud
- EQ: 0=Guitar EQ (padrão, bandas 100/200/400/800/1600/3200Hz), 1=Bass EQ"""

INSTRUCTIONS = """Você traduz a descrição de um timbre de guitarra/baixo (de uma música, \
artista, ou descrição livre) em um JSON de configuração para a pedaleira \
M-VAVE MK300, seguindo EXATAMENTE o schema abaixo.

Regras:
- "model" (nome) só existe pra amp/cab/ds — use OBRIGATORIAMENTE um nome \
exato dos catálogos oficiais fornecidos abaixo, nunca invente um nome.
- Pros outros blocos (gate/wah/fx/mod/dly/rev/eq), use "model_index" com um \
dos valores da tabela de índices conhecidos.
- Só inclua um bloco (cab, ds, gate, wah, fx, mod, dly, rev, eq) se ele for \
relevante pro timbre; blocos omitidos ficam desligados/no padrão.
- "enabled": true liga o bloco; omitir "enabled" mantém o estado padrão \
(desligado, exceto amp/cab que já vêm ligados).
- Responda APENAS com o JSON, sem nenhum texto antes ou depois, sem \
comentários, sem markdown."""


def _catalog_listing(block: str, max_words: int = 12) -> str:
    lines = []
    for entry in catalogs.entries(block):
        desc = " ".join(entry["description"].split()[:max_words])
        lines.append(f"{entry['index']}: {entry['name']} ({entry['type']}) — {desc}")
    return "\n".join(lines)


def build_system_prompt() -> str:
    return "\n\n".join([
        INSTRUCTIONS,
        "## Schema JSON\n" + SCHEMA,
        KNOWN_INDEXES,
        "## Catálogo AMP (nome, tipo, descrição)\n" + _catalog_listing("amp"),
        "## Catálogo CAB\n" + _catalog_listing("cab"),
        "## Catálogo DS\n" + _catalog_listing("ds"),
    ])
