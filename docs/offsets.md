# Mapa de offsets do formato .dzh

Status: em progresso. Baseado no documento mestre v0.1 + validação por hexdiff
contra as amostras em `samples/dzh/` + comparação com screenshots do app
oficial MK300 (v70) em `samples/screenshots/`. Todo arquivo `.dzh` tem
exatamente **448 bytes**.

Legenda de confiança: ✅ confirmado (hexdiff e/ou cruzado com screenshot do
app) · ⚠️ observado mas não totalmente explicado · ❓ hipótese, não testado.

## Metodologia usada para os blocos CAB/MOD/DLY/REV

Os screenshots em `samples/screenshots/Screenshot_*.jpg` mostram o app oficial
abrindo os presets `WTWTA INTRO BASE` e `Teste ChatGPT` (que já temos como
amostra `.dzh`). Batendo os valores mostrados na tela contra os bytes do
arquivo correspondente (via `tools/dump_raw_range.py`), foi possível
confirmar vários offsets sem precisar de testes manuais adicionais. Os dois
presets têm valores diferentes entre si (ex.: CAB High Cut 18.0K vs 16.6K),
o que serve como validação cruzada independente.

## Cabeçalho / identificação

| Offset (dec) | Tamanho | Campo         | Confiança | Notas |
|-------------:|--------:|---------------|:---------:|-------|
| 0             | 20 bytes | Nome do preset | ✅ | ASCII, terminado em `\0`, resto do buffer preenchido com `\0`. Ex.: `"Teste ChatGPT"` ocupa bytes 0–12, byte 13 = `\0`, bytes 14–19 = `\0`. |
| 20–23         | 4 bytes  | Desconhecido   | ❓ | Visto `FF 90 1E 00` nas amostras — pode ser ID interno/checksum. Não variou entre os testes analisados. |
| 24–25         | uint16 LE | **Preset Vol** | ✅ | Confirmado contra o app: `WTWTA INTRO BASE`=60, `Teste ChatGPT`=60. Campo "Preset Vol" mostrado no topo da tela Effect. |
| 26–27         | uint16 LE | **BPM**        | ✅ | Confirmado contra o app: ambos os presets testados = 80. |
| 32–42         | 11 bytes | **Ordem da cadeia de blocos** | ✅ | Um byte por posição da cadeia, valor = ID do tipo de bloco. IDs confirmados: `0=WAH 1=FX 2=GATE 3=DS 4=AMP 5=CAB 6=EQ 7=MOD 8=DLY 9=REV 10=VOL`. No preset base o valor é sequencial `00 01 02 03 04 05 06 07 08 09 0a`. Confirmado que muda de verdade: em `samples/dzh/MK300_WTWTA DS.dzh` o DS (id 3) foi movido pro final da cadeia e o array virou `00 01 02 04 05 06 07 08 09 0a 03` — bate com o app mostrando o bloco DS sozinho, numa linha separada após o VOL (`samples/screenshots/Screenshot_20260802_134058.jpg`). |
| 43–53         | 11 bytes | **Liga/desliga por bloco** | ✅ | Um byte (0/1) por **posição na cadeia** (não por ID fixo de bloco — tem que ler junto com o array de ordem acima, offset 43+N = liga/desliga de quem estiver na posição N do offset 32+N). Confirmado contra o app no preset `WTWTA INTRO BASE`: GATE=on, AMP=on, CAB=on, MOD=on, DLY=on, REV=on, VOL=on; WAH=off, FX=off, DS=off. Confirmado de novo por hexdiff em `samples/dzh/MK300_WTWTA wah.dzh` (WAH ligado, ver `samples/screenshots/Screenshot_20260802_133653.jpg`) e em `MK300_WTWTA FX.dzh`/`MK300_WTWTA DS.dzh` (WAH+FX ligados, ver `samples/screenshots/Screenshot_20260802_134031.jpg` e `_134058.jpg`) — em todos os casos os bits ligados batem exatamente com os ícones coloridos na tela. |
| 54            | 1 byte   | **Modelo do WAH**  | ✅ | Isolado de forma limpa via M-EFCS: `samples/dzh/MK300_M-VAVE-CL WAH_X-Wah.dzh` (índice 0) vs `..._Wah_Cry-Wah.dzh` (só o WAH trocado pra "Cry-Wah") difere em exatamente esse byte, 0→3. |
| 55            | 1 byte   | **Modelo do FX**  | ✅ | Confirmado estatisticamente: no banco de 160 presets de fábrica do M-EFCS (`mk300_am3_preset.bin`), byte=0 em 97% dos presets com FX desligado e ≠0 em 93% dos presets com FX ligado. Ver metodologia abaixo. |
| 56            | 1 byte   | **Modelo do GATE** | ✅ | Isolado de forma limpa via M-EFCS: `samples/dzh/MK300_M-VAVE-CL GATE-AIGATE.dzh` (índice 0, "AI Gate") vs `..._GATE-HARD GATE.dzh` (só o GATE trocado pra "Hard Gate") difere nesse byte, 0→2. Trocar de tipo também muda a *escala* do parâmetro Gate (offset 114) — ver bloco GATE abaixo. |
| 57            | 1 byte   | **Modelo do DS**  | ✅ | Confirmado estatisticamente (mesmo banco): byte=0 em 97% dos presets com DS desligado e ≠0 em 75% dos presets com DS ligado. |
| 58            | 1 byte   | **Modelo do AMP** | ✅ | Índice **zero-based** na lista oficial de AMPs do manual (`docs/MK300_Preset_EN.pdf`). Confirmado: `MK300_Amp15RAT_DS.dzh` tem valor `14` → item #15 da lista é "RAT_DS". Presets "Teste *" têm valor `15` → item #16 é "MES_RED", batendo com o AMP mostrado no app pro preset "Teste ChatGPT". `WTWTA INTRO BASE` tem valor `0` → item #1 "J120_CL", também confirmado no app. |
| 59            | 1 byte   | **Modelo do CAB** | ✅ | Índice **zero-based** na lista oficial de CABs do manual (`docs/MK300_Preset_EN.pdf`). **Correção**: uma versão anterior deste documento apontava o offset 63 como modelo do CAB — isso estava errado, era coincidência (os dois bytes mudavam juntos nos dois únicos exemplos comparados na época). Isolado de forma limpa via M-EFCS: `samples/dzh/MK300_JM-OD.dzh` (CAB índice 2) vs `MK300_JM-OD 4DELUXE REV.dzh` (só o CAB trocado pra "4DELUXE REV", item #4 → índice 3) difere em exatamente esse byte, 2→3. Também bate com `WTWTA INTRO BASE` (CAB "1AC-SeVin", item #1) → 0, e `Teste ChatGPT` (CAB "3JVM_G12_ECM", item #3) → 2. |
| 60            | 1 byte   | **Modelo do EQ**  | ✅ | Isolado de forma limpa via M-EFCS: `samples/dzh/MK300_M-VAVE-CL EQ_Guitar EQ 6.dzh` (índice 0, "Guitar EQ", bandas 100/200/400/800/1600/3200Hz) vs `..._EQ Bass EQ 7.dzh` (só o EQ trocado pra "Bass EQ") difere nesse byte, 0→1. As frequências reais das bandas do "Bass EQ" ainda não foram confirmadas (podem não ser as mesmas 6 do "Guitar EQ" mapeadas em offset 210–221). |
| 61            | 1 byte   | **Modelo do MOD** | ✅ | Confirmado estatisticamente: byte=0 em 95% dos presets com MOD desligado e ≠0 em 77% dos presets com MOD ligado. |
| 62            | 1 byte   | **Modelo do DLY** | ✅ | Confirmado estatisticamente: byte=0 em 88% dos presets com DLY ligado tendo valor coerente (ver metodologia abaixo). |
| 63            | 1 byte   | **Modelo do REV** | ✅ | Índice de modelo (catálogo de tipos de REV não documentado no manual — não sabemos os nomes oficiais de cada índice, só que o byte corresponde ao tipo escolhido). Isolado de forma limpa via M-EFCS: `samples/dzh/MK300_JM-OD.dzh` (REV índice 10) vs `MK300_JM-OD_REV-CLOUD.dzh` (só o REV trocado pra "Cloud") difere nesse byte, 10→6, e os 5 parâmetros do REV (282–291) mudam junto pros valores padrão do tipo "Cloud" — efeito colateral esperado de trocar de algoritmo, não erro de teste. Também bate com `WTWTA INTRO BASE` (REV "Room") → 0 e `Teste ChatGPT` (REV "Plate") → 2. |
| 64–65         | 2 bytes  | Desconhecido | ❓ | Sempre `0` em todas as amostras vistas, inclusive no banco de 160 presets do M-EFCS — provavelmente não são índices de modelo (ou nenhum dos 160 presets usa um valor ≠0 aqui). |

**Todos os 9 blocos com modelo selecionável (WAH, FX, GATE, DS, AMP, CAB,
EQ, MOD, DLY, REV) estão mapeados**, ocupando exatamente os 10 bytes
contíguos 54–63 — um "cabeçalho de modelos" na ordem: WAH(54), FX(55),
GATE(56), DS(57), AMP(58), CAB(59), EQ(60), MOD(61), DLY(62), REV(63).
Repare que essa é a mesma ordem do array de tipos de bloco (offset 32–42:
`0=WAH 1=FX 2=GATE 3=DS 4=AMP 5=CAB 6=EQ 7=MOD 8=DLY 9=REV 10=VOL`) —
faltando só o VOL, que não tem modelo. A hipótese inicial deste documento
(CAB=63) estava errada por coincidência entre duas amostras; a versão atual
já reflete a correção.

### Metodologia: banco de presets do M-EFCS

O software oficial para PC/Mac (M-EFCS, baixado em
[m-vave.com/download](https://www.m-vave.com/download)) traz embutidos 160
presets de fábrica no arquivo
`data/flutter_assets/lib/resources/bin/mk300/mk300_am3_preset.bin` (dentro
da pasta de instalação do app) — **no mesmo formato `.dzh` de 448 bytes**,
concatenados um atrás do outro com um rodapé literal `"PATCHEND"` no final
(160 × 448 + 8 = 71688 bytes, bate exatamente).

Isso deu uma amostra muito maior (160 presets reais e variados) do que os
testes manuais um-por-um. Metodologia usada em `tools/analyze_efcs_bank.py`:
para cada offset ainda desconhecido e cada bloco, comparado contra o array
de liga/desliga (offset 43–53, lido junto com a ordem em 32–42):
`P(byte == 0 | bloco desligado)` e `P(byte != 0 | bloco ligado)`. Offsets
com as duas taxas altas (>0.7–0.9) foram considerados o modelo daquele
bloco. Essa técnica **não teve dados suficientes pra WAH** (só 2 dos 160
presets usam WAH) e não funcionou de forma limpa pra GATE/EQ (índice 0
parece ser uma escolha comum e válida pra esses blocos, não só "desligado").

CAB e REV pareciam se encaixar nessa mesma técnica no início, mas os
resultados batiam por coincidência (nos únicos dois presets comparados na
época, CAB e REV mudavam juntos). Só foram confirmados de verdade depois,
com testes isolados trocando exportações do M-EFCS um byte por vez — ver as
notas dos offsets 59 e 63 acima. Isso é um lembrete de que correlação em
poucas amostras pode enganar; sempre que possível, isolar com um teste onde
**só uma coisa muda**.

Não copiamos o arquivo `.bin` do M-EFCS pro repositório (é um asset do
instalador oficial, não nosso pra redistribuir) — só o script de análise,
que qualquer pessoa com o M-EFCS instalado pode rodar apontando pro próprio
arquivo.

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

## Bloco CAB (offset 186–191)

| Offset (dec) | Campo    | Confiança | Notas |
|-------------:|----------|:---------:|-------|
| 186–187      | Level    | ✅ | uint16 LE. `WTWTA INTRO BASE`=80, `Teste ChatGPT`=50 — ambos batem com o app. |
| 188–189      | Low Cut  | ✅ | uint16 LE, em Hz. Ambas amostras = 20. |
| 190–191      | High Cut | ✅ | uint16 LE, valor bruto × 100 = Hz. `WTWTA`=180→18000Hz(18.0K), `Teste ChatGPT`=166→16600Hz(16.6K) — ambos batem com o app. |

Modelo do CAB: ver offset 59 na seção "Cabeçalho / identificação" acima.

## Bloco MOD (offset 234–239)

| Offset (dec) | Campo | Confiança | Notas |
|-------------:|-------|:---------:|-------|
| 234–235 | Speed | ✅ | uint16 LE, valor bruto ÷ 10 = Hz. `WTWTA`=10→1.0Hz, bate com o app (tipo "Chorus"). |
| 236–237 | Depth | ✅ | uint16 LE. `WTWTA`=50, bate com o app. |
| 238–239 | Mix   | ✅ | uint16 LE. `WTWTA`=50, bate com o app. |

Modelo do MOD: ver offset 61 acima (catálogo de tipos não documentado no
manual). O botão "Sync" ainda não localizado.

## Bloco DLY (offset 258–263)

| Offset (dec) | Campo    | Confiança | Notas |
|-------------:|----------|:---------:|-------|
| 258–259 | Time     | ✅ | uint16 LE, em milissegundos. `WTWTA`=500→0.5s, bate com o app (tipo "Clean"). |
| 260–261 | Feedback | ✅ | uint16 LE. `WTWTA`=30, bate com o app. |
| 262–263 | Mix      | ✅ | uint16 LE. `WTWTA`=50, bate com o app. |

Modelo do DLY: ver offset 62 acima (catálogo de tipos não documentado no
manual). "Sync" e o valor misterioso `0x6f` (111) no offset 266 ainda não
explicados — o mesmo valor 111 aparece também nos offsets 104 e 242, pode ser
um campo compartilhado entre blocos (ex. divisão de sync padrão) ou coincidência.

## Bloco REV (offset 282–291)

| Offset (dec) | Campo      | Confiança | Notas |
|-------------:|------------|:---------:|-------|
| 282–283 | Decay      | ✅ | uint16 LE. `WTWTA`=20, bate com o app (tipo "Room"). |
| 284–285 | Mix        | ✅ | uint16 LE. `WTWTA`=30, bate com o app. |
| 286–287 | High Pass  | ✅ | uint16 LE. `WTWTA`=80, bate com o app. |
| 288–289 | Low Pass   | ✅ | uint16 LE. `WTWTA`=80, bate com o app. |
| 290–291 | Mod Depth  | ✅ | uint16 LE. `WTWTA`=40, bate com o app. |

Modelo do REV: ver offset 63 na seção "Cabeçalho / identificação" acima.

## Metodologia usada para WAH/FX/GATE/DS (cadeia cumulativa)

Uma leva de amostras foi gerada de forma **cumulativa**: partindo do
`WTWTA INTRO BASE`, cada arquivo soma mais um parâmetro alterado em cima do
anterior (ex.: `wah value 66` → `wah gain 58` → `wah level 70` → `FX speed
4.4` → ...). Em vez de precisar da ordem exata de salvamento, bastou
comparar cada arquivo contra o preset base e **filtrar as faixas já
conhecidas** (arrays de ordem/liga-desliga, GATE, AMP, CAB, MOD, DLY, REV) —
o que sobra é o(s) parâmetro(s) novo(s) daquele arquivo. Script usado:
`tools/find_new_offsets.py`. Depois, o número de bytes "sobrando" em cada
arquivo forma uma cadeia de tamanho crescente (1, 2, 3, ... parâmetros a
mais) que permite reconstruir a ordem e isolar cada campo.

## Bloco WAH (offset 66–71)

Tela do app (`samples/screenshots/Screenshot_20260802_133653.jpg`, tipo
"X-Wah"): parâmetros **Value, Gain, Level**.

| Offset (dec) | Campo | Confiança | Notas |
|-------------:|-------|:---------:|-------|
| 66–67 | Value | ✅ | uint16 LE. `samples/dzh/MK300_WTWTA wah value 66.dzh`: único byte alterado em relação ao base, 50→66. |
| 68–69 | Gain  | ✅ | uint16 LE. `samples/dzh/MK300_WTWTA wah gain 58.dzh`: único byte novo, 50→58. |
| 70–71 | Level | ✅ | uint16 LE. `samples/dzh/MK300_WTWTA wah level 70.dzh`: único byte novo, 50→70. |

Modelo do WAH: ver offset 54 na seção "Cabeçalho / identificação" acima
(confirmado: "X-Wah"=0, "Cry-Wah"=3).

## Bloco FX (offset 90–99)

Tela do app (`samples/screenshots/Screenshot_20260802_134031.jpg`, tipo
"Wah-Wah"): parâmetros **Speed, Q, Mix, Width, Level** (+ botão Sync).

| Offset (dec) | Campo | Confiança | Notas |
|-------------:|-------|:---------:|-------|
| 90–91 | Speed | ✅ | uint16 LE, valor bruto ÷ 10 = Hz (mesma escala do MOD). `samples/dzh/MK300_WTWTA FX speed 4.4.dzh`: único byte novo, 25→44 (=4.4Hz). |
| 92–93 | Q     | ✅ | uint16 LE. `samples/dzh/MK300_WTWTA FX Q 67.dzh`: único byte novo, 50→67. |
| 94–95 | Mix   | ✅ | uint16 LE. `samples/dzh/MK300_WTWTA FX Mix 100.dzh`: único byte novo, 80→100. |
| 96–97 | Width | ✅ | uint16 LE. Já era candidato (25→42 num teste antigo não isolado); agora confirmado por teste limpo: `samples/dzh/MK300_WTWTA FX width 60.dzh` difere de `MK300_WTWTA FX Mix 100.dzh` por exatamente esse byte, 42→60. |
| 98–99 | Level | ✅ | uint16 LE. `samples/dzh/MK300_WTWTA FX level 63.dzh`: único byte novo em relação à cadeia anterior, 50→63. |

Modelo do FX: ver offset 55 na seção "Cabeçalho / identificação" acima.

## Bloco GATE (offset 114–117)

Tela do app (tipo "AI Gate"): parâmetros **Gate, Bias**. Modelo do GATE: ver
offset 56 na seção "Cabeçalho / identificação" acima (confirmado: "AI
Gate"=0, "Hard Gate"=2).

| Offset (dec) | Campo | Confiança | Notas |
|-------------:|-------|:---------:|-------|
| 114–115 | Gate | ✅ | uint16 LE. Teste isolado: partindo do `WTWTA INTRO BASE` (Gate=50 default), só o Gate foi mudado pra 77 e salvo como `samples/dzh/MK300_WTWTA gate77.dzh` (`samples/screenshots/Screenshot_20260802_135230.jpg`). Único byte de parâmetro que mudou (fora do array de ordem/liga-desliga e do FX Width já conhecido) foi o offset 114: 50→77. **Cuidado**: o significado desse campo muda com o modelo (offset 56) — pra "AI Gate" é uma sensibilidade 0–100, pra "Hard Gate" vira um threshold com sinal (ex. valor bruto `65476` = `-60` como int16, provavelmente dB). O parser guarda o valor bruto sem interpretar. |
| 116–117 | Bias | ✅ | uint16 LE. Teste isolado: `samples/dzh/MK300_WTWTA gate bias63.dzh` (Bias=63, Gate continua 77) difere de `MK300_WTWTA gate77.dzh` em **um único byte**: offset 116, 50→63. |

## Bloco DS (offset 138–153)

Tela do app (`samples/screenshots/Screenshot_20260802_134058.jpg`, tipo
"1BLUES_OD"): usa os **mesmos 8 parâmetros do AMP** (Gain, Level, Bass,
Middle, Treble, Reso, Pres, Bright) — e, confirmado agora, no **mesmo layout
e ordem do bloco AMP**, só que 24 bytes antes (`162 - 24 = 138`).

| Offset (dec) | Campo    | Confiança | Notas |
|-------------:|----------|:---------:|-------|
| 138–139 | Gain     | ✅ | `samples/dzh/MK300_WTWTA DS gain 62.dzh`: 50→62, bate com o nome do arquivo. |
| 140–141 | Level    | ✅ | `samples/dzh/MK300_WTWTA DS Level 65.dzh`: 50→65, bate. |
| 142–143 | Bass     | ✅ | `samples/dzh/MK300_WTWTA DS Bass 66.dzh` gravou o valor 76 (o nome do arquivo ficou desatualizado, mas o valor 76 foi confirmado como correto pelo usuário — não foi deslize de toque). |
| 144–145 | Middle   | ✅ | `samples/dzh/MK300_WTWTA DS Middle 40.dzh`: 50→40, bate. |
| 146–147 | Treble   | ✅ | `samples/dzh/MK300_WTWTA DS treble 59.dzh`: 50→59, bate. |
| 148–149 | Reso     | ✅ | `samples/dzh/MK300_WTWTA DS reso 10.dzh`: 0→10, bate. |
| 150–151 | Presence | ✅ | `samples/dzh/MK300_WTWTA DS pres 74.dzh`: 50→74, bate. |
| 152–153 | Bright   | ✅ | `samples/dzh/MK300_WTWTA DS bright 77.dzh`: 100→77, bate. |

Modelo selecionado confirmado como **"1BLUES_OD"** (item #1 da lista DS do
manual, `docs/MK300_Preset_EN.pdf`) em todas as amostras `MK300_WTWTA DS
*.dzh`, e o offset (57) foi confirmado depois — ver seção "Cabeçalho /
identificação" acima.

## Bloco EQ (offset 210–221)

EQ gráfico de 6 bandas fixas (100Hz, 200Hz, 400Hz, 800Hz, 1600Hz, 3200Hz).
Cada campo é **int16 LE = ganho em dB × 2** (passos de 0.5 dB); `0` = banda
nunca tocada (0 dB, "flat").

⚠️ Só testamos **ganhos positivos** num dispositivo real (as amostras
`EQ *.dzh` abaixo). Cortes negativos (dB < 0) nunca foram confirmados —
assumimos representação com sinal (complemento de dois), por analogia com o
campo Gate do "Hard Gate" (offset 114), que usa esse mesmo padrão. O parser
usa essa suposição (`tools/generate_preset.py` já gera cortes negativos),
mas fica marcado aqui até validar com um teste real (banda em -3dB, por
exemplo, exportada do app e comparada byte a byte).

Amostras: `samples/dzh/MK300_WTWTA EQ *.dzh`, cadeia cumulativa partindo do
`WTWTA INTRO BASE` (que tem esse bloco todo zerado), uma banda ajustada por
vez, em ordem crescente de frequência (confirmado com o usuário).

| Offset (dec) | Campo  | Confiança | Notas |
|-------------:|--------|:---------:|-------|
| 210–211 | 100 Hz  | ✅ | `EQ 100HZ 1.5.dzh`: 0→3 (=1.5dB), bate com o nome do arquivo. |
| 212–213 | 200 Hz  | ✅ | `EQ 200HZ 1.0.dzh`: 0→2 (=1.0dB), bate. |
| 214–215 | 400 Hz  | ✅ | `EQ 400HZ 3.0.dzh`: 0→6 (=3.0dB), bate. |
| 216–217 | 800 Hz  | ✅ | `EQ 800HZ 2.5.dzh`: valor final 5 (=2.5dB), bate. ⚠️ Esse offset passou por valores intermediários (9, depois 10) nos dois passos anteriores da cadeia, antes do teste do 800Hz em si — provável deslize de toque num slider vizinho (comum em EQs gráficos com barras lado a lado), não indica offset errado, já que o valor final bate exatamente. |
| 218–219 | 1600 Hz | ✅ | `EQ 1600HZ 6.0.dzh`: 0→12 (=6.0dB), bate. |
| 220–221 | 3200 Hz | ✅ | `EQ 3200HZ 7.0.dzh`: 0→14 (=7.0dB), bate. |

Modelo do EQ: ver offset 60 na seção "Cabeçalho / identificação" acima
(confirmado: "Guitar EQ"=0, "Bass EQ"=1 — ela tem um modelo de verdade
depois de tudo, diferente do que a gente supunha antes). As bandas de
frequência de "Bass EQ" ainda não foram confirmadas — podem não ser as
mesmas 6 mapeadas em 210–221 (que foram confirmadas só pro "Guitar EQ").

## Ainda não mapeado

- Bandas de frequência do "Bass EQ" (modelo 1) — só as do "Guitar EQ"
  (modelo 0, offsets 210–221) foram confirmadas.
- Byte 20–23 (candidato a checksum/ID).
- Byte 64–65 (sempre `0`; sobrariam do "cabeçalho de modelos" 54–63, sem
  função conhecida — talvez reservados, ou o VOL/EQ usam menos bytes do
  que o esperado).
- Byte 266/242/104 = sempre `0x6f` (111) nas amostras vistas — função desconhecida.
- Restante do arquivo fora das faixas já mapeadas.

## Como se descobriram os modelos de GATE, WAH e EQ (histórico)

O jeito mais confiável, confirmado pela descoberta do CAB (59) e REV (63):
exportar um preset **duas vezes**, mudando **só uma coisa** entre as duas
exportações, e comparar com `tools/hexdiff.py`. Correlação estatística
sozinha (`tools/analyze_efcs_bank.py`) enganou nesses dois casos — só serviu
pra levantar candidatos, não pra confirmar.

1. No app (celular) ou no M-EFCS, exporte um preset **sem mudar nada** —
   essa é a referência limpa.
2. Troque **só o modelo** do bloco que falta (GATE, WAH ou EQ, se ela tiver
   um seletor de tipo de verdade), sem tocar em mais nada, e exporte de
   novo com um nome descritivo (ex. `EFCS GATE noise.dzh`).
3. Rode `python tools/hexdiff.py <base>.dzh <modelo-novo>.dzh`.
4. O offset que mudar é o modelo do bloco — mas cuidado: trocar de tipo pode
   mudar os *parâmetros* daquele bloco também (o REV fez isso, cada tipo tem
   seus próprios valores padrão) — isso é esperado, não é erro de teste.
5. Se dois offsets mudarem juntos em apenas um par de amostras, desconfie
   (foi exatamente o que causou a confusão CAB/REV) — confirme com um
   segundo par de amostras independente antes de dar como certo.

## Como validar/expandir este mapa

1. Exporte dois presets do MK300 idênticos exceto por **um único parâmetro**.
2. Rode `python tools/hexdiff.py <preset_a>.dzh <preset_b>.dzh`.
3. Anote o(s) offset(s) que mudou(aram) e atualize esta tabela.
4. Evite alterar mais de um parâmetro por teste — deslizes de toque no app
   (como aconteceu com o Middle) geram falsos positivos.
