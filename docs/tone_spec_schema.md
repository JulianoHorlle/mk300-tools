# Tone spec — gerando presets a partir de uma descrição de timbre

`tools/generate_preset.py` recebe um JSON ("tone spec") e produz um `.dzh`
pronto pra importar no MK300. A ideia: pedir pra uma IA descrever o timbre
de uma música nesse formato, e gerar o arquivo direto — sem precisar montar
o preset manualmente no app.

## Schema

Todos os campos são opcionais. Só o que for incluído é alterado; o resto
vem do preset base (por padrão, `samples/dzh/MK300_WTWTA INTRO BASE.dzh`).

```json
{
  "name": "string, até 19 caracteres ASCII",
  "bpm": 120,
  "preset_vol": 60,

  "amp":  {"model": "J900_HV", "gain": 70, "level": 60, "bass": 55,
           "middle": 50, "treble": 60, "reso": 0, "presence": 55, "bright": 100},
  "cab":  {"enabled": true, "model": "MAR1960_412", "level": 80,
           "low_cut": 20, "high_cut_hz": 8000},
  "ds":   {"enabled": true, "model": "TS8", "gain": 55, "level": 50,
           "bass": 50, "middle": 55, "treble": 50, "reso": 0,
           "presence": 50, "bright": 50},
  "gate": {"enabled": true, "model_index": 0, "gate": 60, "bias": 50},
  "wah":  {"enabled": false, "model_index": 0, "value": 50, "gain": 50, "level": 50},
  "fx":   {"enabled": false, "model_index": 0, "speed_hz": 2.5, "q": 50,
           "mix": 80, "width": 25, "level": 50},
  "mod":  {"enabled": false, "model_index": 0, "speed_hz": 1.0, "depth": 50, "mix": 50},
  "dly":  {"enabled": true, "model_index": 0, "time_ms": 350,
           "feedback": 20, "mix": 15},
  "rev":  {"enabled": true, "model_index": 2, "decay": 25, "mix": 20,
           "high_pass": 80, "low_pass": 80, "mod_depth": 0},
  "eq":   {"enabled": false, "model_index": 0,
           "bands_db": [0, 0, 0, 0, 0, 0]}
}
```

`"model"` (por nome) só funciona em **amp, cab e ds** — os únicos blocos com
catálogo oficial documentado (`docs/MK300_Preset_EN.pdf`, extraído em
`src/mk300tools/catalogs/*.json`). Pros outros blocos, use `"model_index"`
com um número — ver a tabela abaixo pros poucos valores já confirmados.

## Índices de modelo conhecidos (blocos sem catálogo oficial)

O manual não documenta os tipos de GATE/WAH/FX/MOD/DLY/REV/EQ. Só temos os
exemplos que já testamos (ver `docs/offsets.md`):

| Bloco | Índice | Nome |
|-------|-------:|------|
| GATE  | 0 | AI Gate (default) |
| GATE  | 2 | Hard Gate |
| WAH   | 0 | X-Wah (default) |
| WAH   | 3 | Cry-Wah |
| FX    | 0 | Wah-Wah (default) |
| MOD   | 0 | Chorus (default) |
| DLY   | 0 | Clean (default) |
| REV   | 0 | Room (default) |
| REV   | 2 | Plate |
| REV   | 6 | Cloud |
| EQ    | 0 | Guitar EQ (default, bandas 100/200/400/800/1600/3200Hz) |
| EQ    | 1 | Bass EQ (bandas ainda não confirmadas) |

Fora dessa lista, o índice existe mas não sabemos o nome — dá pra usar um
número "no escuro" (o MK300 vai mostrar *algum* tipo, só não sabemos qual)
ou ficar nos valores confirmados até mapearmos mais.

## Uso

```bash
python tools/generate_preset.py minha_musica.json saida.dzh
```

## Prompt pronto pra colar numa IA

> Descreva o timbre de guitarra da música/trecho abaixo em JSON, seguindo
> EXATAMENTE este schema (ele controla uma pedaleira M-VAVE MK300):
>
> [cole aqui o schema da seção "Schema" acima]
>
> Regras:
> - Para "amp", "cab" e "ds", use o campo "model" com o nome exato de um
>   item do catálogo oficial (posso te mandar a lista se precisar).
> - Para os outros blocos (gate, wah, fx, mod, dly, rev, eq), use
>   "model_index" com um dos valores já confirmados na tabela abaixo, ou
>   omita o campo "model_index"/"enabled" se não for usar aquele efeito.
> - Todos os parâmetros numéricos (gain, level, mix, etc.) vão de 0 a 100,
>   exceto onde indicado (Hz, ms, dB).
> - Responda só com o JSON, sem comentários.
>
> [cole aqui a tabela de "Índices de modelo conhecidos"]
>
> Música: <nome da música/artista/trecho>
