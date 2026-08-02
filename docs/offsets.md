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
| 58            | 1 byte   | **Modelo do AMP** | ✅ | Índice **zero-based** na lista oficial de AMPs do manual (`docs/MK300_Preset_EN.pdf`). Confirmado: `MK300_Amp15RAT_DS.dzh` tem valor `14` → item #15 da lista é "RAT_DS". Presets "Teste *" têm valor `15` → item #16 é "MES_RED", batendo com o AMP mostrado no app pro preset "Teste ChatGPT". `WTWTA INTRO BASE` tem valor `0` → item #1 "J120_CL", também confirmado no app. |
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

## Bloco CAB (offset 186–191)

| Offset (dec) | Campo    | Confiança | Notas |
|-------------:|----------|:---------:|-------|
| 186–187      | Level    | ✅ | uint16 LE. `WTWTA INTRO BASE`=80, `Teste ChatGPT`=50 — ambos batem com o app. |
| 188–189      | Low Cut  | ✅ | uint16 LE, em Hz. Ambas amostras = 20. |
| 190–191      | High Cut | ✅ | uint16 LE, valor bruto × 100 = Hz. `WTWTA`=180→18000Hz(18.0K), `Teste ChatGPT`=166→16600Hz(16.6K) — ambos batem com o app. |

Modelo do CAB (ex.: "1AC-SeVin", "3JVM_G12_ECM") ainda não localizado — candidato a estar perto do offset 58/59 (modelo do AMP) ou logo antes do offset 186.

## Bloco MOD (offset 234–239)

| Offset (dec) | Campo | Confiança | Notas |
|-------------:|-------|:---------:|-------|
| 234–235 | Speed | ✅ | uint16 LE, valor bruto ÷ 10 = Hz. `WTWTA`=10→1.0Hz, bate com o app (tipo "Chorus"). |
| 236–237 | Depth | ✅ | uint16 LE. `WTWTA`=50, bate com o app. |
| 238–239 | Mix   | ✅ | uint16 LE. `WTWTA`=50, bate com o app. |

Tipo do MOD (Chorus/Flanger/etc.) e o botão "Sync" ainda não localizados.

## Bloco DLY (offset 258–263)

| Offset (dec) | Campo    | Confiança | Notas |
|-------------:|----------|:---------:|-------|
| 258–259 | Time     | ✅ | uint16 LE, em milissegundos. `WTWTA`=500→0.5s, bate com o app (tipo "Clean"). |
| 260–261 | Feedback | ✅ | uint16 LE. `WTWTA`=30, bate com o app. |
| 262–263 | Mix      | ✅ | uint16 LE. `WTWTA`=50, bate com o app. |

Tipo do DLY, "Sync" e o valor misterioso `0x6f` (111) no offset 266 ainda não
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

Tipo do REV (Room/Plate/etc.) ainda não localizado.

## Bloco GATE (offset 114–117)

Tela do app (tipo "AI Gate"): parâmetros **Gate, Bias**.

| Offset (dec) | Campo | Confiança | Notas |
|-------------:|-------|:---------:|-------|
| 114–115 | Gate | ✅ | uint16 LE. Teste isolado: partindo do `WTWTA INTRO BASE` (Gate=50 default), só o Gate foi mudado pra 77 e salvo como `samples/dzh/MK300_WTWTA gate77.dzh` (`samples/screenshots/Screenshot_20260802_135230.jpg`). Único byte de parâmetro que mudou (fora do array de ordem/liga-desliga e do FX Width já conhecido) foi o offset 114: 50→77. |
| 116–117 | Bias (provável) | ⚠️ | uint16 LE. Não mudou nesse teste (ficou 50, igual ao default) — forte candidato pela simetria com os outros blocos (todos têm os parâmetros em uint16 LE consecutivos), mas ainda não confirmado por um teste isolado do próprio Bias. |

## Bloco FX (offset 96, parcial)

Tela do app (`samples/screenshots/Screenshot_20260802_134031.jpg`, tipo
"Wah-Wah"): parâmetros **Speed, Q, Mix, Width, Level** (+ botão Sync).

| Offset (dec) | Campo | Confiança | Notas |
|-------------:|-------|:---------:|-------|
| 96–97 | Width (provável) | ⚠️ | uint16 LE. Único byte que mudou (25→42) entre `samples/dzh/MK300_WTWTA FX.dzh`/`MK300_WTWTA DS.dzh` e o preset base, e 42 é exatamente o valor de Width na tela. Não é um teste 100% isolado (o preset foi construído incrementalmente, então não dá pra descartar coincidência) — tratar como forte candidato, não confirmado. |

Speed=2.5, Q=50, Mix=80 e Level=50 não mudaram em relação ao preset base, ou
seja, provavelmente já eram os valores padrão nessa amostra — os offsets
deles continuam desconhecidos.

## Bloco DS (offset desconhecido)

Tela do app (`samples/screenshots/Screenshot_20260802_134058.jpg`, tipo
"1BLUES_OD"): usa os **mesmos 8 parâmetros do AMP** (Gain, Level, Bass,
Middle, Treble, Reso, Pres, Bright), todos em `50/50/50/50/50/0/50/100`
(idênticos ao default do AMP). Como nenhum valor fugiu do padrão, o hexdiff
não revelou os offsets — precisa de um teste com pelo menos um parâmetro do
DS diferente de 50 (ex. Gain=77) pra isolar.

## Ainda não mapeado

- Bloco GATE: só falta confirmar o Bias com um teste isolado (ver Bloco GATE acima).
- Bloco WAH: parâmetros já vistos no app (`samples/screenshots/Screenshot_20260802_133653.jpg`,
  tipo "X-Wah") são **Value, Gain, Level** — mas nas amostras vistas até agora
  esses três sempre estavam em 50/50/50 (default), então ainda não dá pra
  isolar os offsets deles. Falta uma amostra com Value/Gain/Level ≠ 50.
- Bloco FX: Speed, Q, Mix, Level (só Width tem candidato, ver acima).
- Bloco DS: todos os 8 parâmetros (ver acima).
- Modelos selecionados de CAB/MOD/DLY/REV/FX/DS/WAH (índice do tipo, ex.
  "1BLUES_OD" ou "X-Wah" — só o do AMP foi confirmado, offset 58).
- Byte 20–23 e 59 (candidatos a checksum/ID/categoria).
- Byte 266/242/104 = sempre `0x6f` (111) nas amostras vistas — função desconhecida.
- Restante do arquivo fora das faixas já mapeadas.

## Como confirmar os blocos que faltam (GATE, WAH, FX, DS)

A mesma técnica de "mudar um parâmetro por vez, a partir do mesmo preset
base" usada pro AMP funciona aqui — o importante é sempre comparar contra o
`WTWTA INTRO BASE.dzh` original (não contra a última amostra salva), senão
mudanças anteriores acumuladas poluem o diff:

1. Carregue `WTWTA INTRO BASE` no app, ligue **só** o bloco desejado (GATE,
   WAH, FX ou DS), mude **um único** parâmetro pra um valor bem diferente de
   50 (ex. 77), salve como preset novo com um nome descritivo (ex.
   `WTWTA gate77`).
2. Rode `python tools/hexdiff.py "samples/dzh/MK300_WTWTA INTRO BASE.dzh" "samples/dzh/MK300_WTWTA gate77.dzh"`.
3. Ignorando os offsets já conhecidos do array de ordem/liga-desliga
   (32–53), o offset que sobrar na faixa 62–161 é o parâmetro testado.
4. Repita pra cada parâmetro que falta: GATE (Gate, Bias), WAH (Value, Gain,
   Level), FX (Speed, Q, Mix, Level), DS (os 8 parâmetros tipo-AMP).

## Como validar/expandir este mapa

1. Exporte dois presets do MK300 idênticos exceto por **um único parâmetro**.
2. Rode `python tools/hexdiff.py <preset_a>.dzh <preset_b>.dzh`.
3. Anote o(s) offset(s) que mudou(aram) e atualize esta tabela.
4. Evite alterar mais de um parâmetro por teste — deslizes de toque no app
   (como aconteceu com o Middle) geram falsos positivos.
