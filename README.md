# MK300 Tools

Engenharia reversa do formato de presets `.dzh` da pedaleira **M-VAVE MK300**,
com o objetivo de criar um ecossistema aberto para leitura, edição, geração e
compartilhamento de presets.

Documento mestre original: [`docs/Projeto_MK300_Tools_v0.1.pdf`](docs/Projeto_MK300_Tools_v0.1.pdf).
Mapa de offsets confirmados/hipóteses: [`docs/offsets.md`](docs/offsets.md).

## Status

- [x] Fase 1 (parcial): estrutura do bloco AMP mapeada e validada por hexdiff.
- [ ] Mapear CAB, Gate, Reverb e demais efeitos.
- [ ] Confirmar offsets 20–27 (candidatos a ID/checksum).
- [ ] Parser/writer cobrindo o preset inteiro.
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

Usar o parser em código:

```python
from mk300tools import load, save

preset = load("samples/dzh/MK300_Teste Gain51.dzh")
print(preset.name, preset.amp)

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
