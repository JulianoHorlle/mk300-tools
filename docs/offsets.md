# Mapa de offsets do formato .dzh

Status: em progresso. Baseado no documento mestre v0.1 + validação por hexdiff
contra as amostras em `samples/dzh/`. Todo arquivo `.dzh` tem exatamente
**448 bytes**.

Legenda de confiança: ✅ confirmado por diff binário · ⚠️ observado mas não
totalmente explicado · ❓ hipótese, não testado.

## Cabeçalho / identificação

| Offset (dec) | Tamanho | Campo         | Confiança | Notas |
|-------------:|--------:|---------------|:---------:|-------|
| 0             | 20 bytes | Nome do preset | ✅ | ASCII, terminado em `\0`, resto do buffer preenchido com `\0`. Ex.: `"Teste ChatGPT"` ocupa bytes 0–12, byte 13 = `\0`, bytes 14–19 = `\0`. |
| 20–23         | 4 bytes  | Desconhecido   | ❓ | Visto `FF 90 1E 00` nas amostras — pode ser ID interno/checksum. Não variou entre os testes analisados. |
| 24–25         | uint16 LE | Desconhecido | ❓ | Valor `0x003C` (60) constante nas amostras vistas. |
| 26–27         | uint16 LE | Desconhecido | ❓ | Valor `0x0050` (80) constante nas amostras vistas. |
| 58            | 1 byte   | Modelo do AMP  | ✅ | `0` = modelo usado no preset "WTWTA INTRO BASE"; `14`/`15` = modelos usados nos presets "Teste *"/"Amp15RAT_DS". Precisa de mais amostras para mapear o ID completo pro catálogo do manual. |
| 59            | 1 byte   | Desconhecido   | ⚠️ | Sempre `2` quando offset 58 ≠ 0, sempre `0` quando offset 58 = 0. Amostra pequena demais pra confirmar correlação. |

## Bloco AMP (offset 162–177)

Cada parâmetro ocupa **2 bytes (uint16 little-endian)**, não 1 byte como a
v0.1 do documento assumia — os offsets pares faziam sentido porque o byte
alto é sempre `0x00` nos valores observados (0–100).

| Offset (dec) | Campo    | Confiança | Notas |
|-------------:|----------|:---------:|-------|
| 162–163      | Gain     | ✅ | |
| 164–165      | Level    | ✅ | |
| 166–167      | Bass     | ✅ | |
| 168–169      | Middle   | ✅ | Confirmado por `MK300_Teste middle51.dzh`. Um valor "estranho" (73) em outras amostras foi um deslize de toque do usuário durante o teste, não um erro de offset. |
| 170–171      | Treble   | ✅ | |
| 172–173      | Reso     | ✅ | Também chamado de "peso" pelo usuário nos nomes de teste. |
| 174–175      | Presence | ✅ | |
| 176–177      | Bright   | ✅ | Default observado = 100; demais parâmetros têm default 50. |

Evidência: `tools/dump_amp_block.py` e `tools/dump_raw_range.py` tabulam esses
offsets para todas as amostras em `samples/dzh/`.

## Ainda não mapeado

- Bloco CAB
- Bloco Gate
- Bloco Reverb
- Demais efeitos (delay, mod, etc. — conforme roadmap do documento mestre)
- Byte 20–27 (candidatos a checksum/ID)
- Restante do arquivo entre offset ~178 e 448

## Como validar/expandir este mapa

1. Exporte dois presets do MK300 idênticos exceto por **um único parâmetro**.
2. Rode `python tools/hexdiff.py <preset_a>.dzh <preset_b>.dzh`.
3. Anote o(s) offset(s) que mudou(aram) e atualize esta tabela.
4. Evite alterar mais de um parâmetro por teste — deslizes de toque no app
   (como aconteceu com o Middle) geram falsos positivos.
