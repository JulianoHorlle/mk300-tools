# MK300 Tools

Engenharia reversa do formato de presets `.dzh` da pedaleira **M-VAVE MK300**,
com o objetivo de criar um ecossistema aberto para leitura, edição, geração e
compartilhamento de presets.

Documento mestre original: [`docs/Projeto_MK300_Tools_v0.1.pdf`](docs/Projeto_MK300_Tools_v0.1.pdf).
Mapa de offsets confirmados/hipóteses: [`docs/offsets.md`](docs/offsets.md).

Também usamos dois documentos oficiais da M-VAVE como referência (baixados de
[m-vave.com/download](https://www.m-vave.com/download)):
[`docs/MK300_Preset_EN.pdf`](docs/MK300_Preset_EN.pdf) — catálogo completo de
modelos AMP/CAB/DS e a lista de presets de fábrica — e
[`docs/MK300_MIDI_Control_Mapping_Table.docx`](docs/MK300_MIDI_Control_Mapping_Table.docx)
— mapeamento de CCs MIDI (looper, drum machine, footswitches; não cobre os
parâmetros de preset).

## Status

- [x] Fase 1: **todos os 10 blocos de parâmetros mapeados** (AMP, CAB, MOD,
      DLY, REV, GATE, WAH, FX, DS, EQ) e validados por hexdiff + comparação
      com o app oficial (ver [`docs/offsets.md`](docs/offsets.md)).
- [x] **Modelo de todos os 9 blocos com tipo selecionável mapeado**: WAH
      (54), FX (55), GATE (56), DS (57), AMP (58), CAB (59), EQ (60), MOD
      (61), DLY (62), REV (63) — um "cabeçalho de modelos" contíguo de 10
      bytes, na mesma ordem do array de tipos de bloco (offset 32–42). A
      maioria veio de correlação estatística no banco de 160 presets do
      M-EFCS; CAB/REV/WAH/GATE/EQ foram confirmados (e no caso do CAB/REV,
      corrigidos) com testes isolados um-byte-por-vez — ver
      [`docs/offsets.md`](docs/offsets.md).
- [ ] Confirmar offset 20–23 (candidato a ID/checksum).
- [ ] Bandas de frequência do modelo "Bass EQ" (só "Guitar EQ" confirmado).
- [ ] Editor gráfico.

## Estrutura do repositório

```
docs/       documentação técnica (documento mestre, mapa de offsets)
samples/
  dzh/          presets .dzh de exemplo/teste
  screenshots/  capturas de tela do app oficial usadas como referência
src/
  mk300tools/   parser/writer Python do formato .dzh
tools/          scripts utilitários (hexdiff, dump de offsets, inspeção)
tests/          testes automatizados do parser
```

## Requisitos

- Python 3.12+ (sem dependências externas até o momento)

## Uso

Inspecionar um preset:

```bash
python tools/inspect_preset.py "samples/dzh/MK300_Teste Gain51.dzh"
```

Comparar dois presets byte a byte (essencial para mapear novos offsets):

```bash
python tools/hexdiff.py "samples/dzh/MK300_Teste ChatGPT.dzh" "samples/dzh/MK300_Teste Gain51.dzh"
```

Tabular o bloco AMP de todas as amostras lado a lado:

```bash
python tools/dump_amp_block.py
```

Isolar o(s) offset(s) novo(s) de um preset editado incrementalmente,
ignorando as faixas já mapeadas (útil pra testes cumulativos):

```bash
python tools/find_new_offsets.py "samples/dzh/MK300_WTWTA INTRO BASE.dzh" "samples/dzh/MK300_WTWTA wah value 66.dzh"
```

Analisar o banco de 160 presets de fábrica embutido no M-EFCS (se instalado
localmente) pra descobrir novos offsets por correlação estatística — veja
"Metodologia: banco de presets do M-EFCS" em
[`docs/offsets.md`](docs/offsets.md):

```bash
python tools/analyze_efcs_bank.py "C:/M-EFCS/data/flutter_assets/lib/resources/bin/mk300/mk300_am3_preset.bin"
```

Usar o parser em código:

```python
from mk300tools import load, save

preset = load("samples/dzh/MK300_Teste Gain51.dzh")
print(preset.name, preset.amp, preset.cab, preset.mod, preset.dly, preset.rev)

preset.amp.gain = 80
save("saida.dzh", preset)
```

Rodar os testes:

```bash
python -m unittest discover -s tests -v
```

## Metodologia para mapear novos offsets

1. Exportar dois presets idênticos exceto por **um único** parâmetro alterado.
2. Rodar `tools/hexdiff.py` entre os dois.
3. Anotar o(s) offset(s) que mudaram em [`docs/offsets.md`](docs/offsets.md).
4. Evitar mexer em mais de um controle por teste — deslizes de toque no app
   geram falsos positivos (já aconteceu com o parâmetro Middle).
