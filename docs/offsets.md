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
| 32–42         | 11 bytes | **Ordem da cadeia de blocos** | ✅ | Um byte por posição da cadeia (WAH,FX,GATE,DS,AMP,CAB,EQ,MOD,DLY,REV,VOL = 11 blocos). Nas amostras vistas o valor é sequencial `00 01 02 03 04 05 06 07 08 09 0a` (ordem padrão). Precisa de um preset com a cadeia reordenada pra confirmar que os valores mudam de fato. |
| 43–53         | 11 bytes | **Liga/desliga por bloco** | ✅ | Um byte (0/1) por posição da cadeia acima. Confirmado contra o app no preset `WTWTA INTRO BASE`: GATE=on, AMP=on, CAB=on, MOD=on, DLY=on, REV=on, VOL=on; WAH=off, FX=off, DS=off — bate exatamente com os ícones acesos/apagados na tela. |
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

## Ainda não mapeado

- Bloco GATE (Gate, Bias — confirmado que existe no app, mas os valores
  default (50/50) coincidem com vários outros bytes na faixa 62–161, então
  não dá pra isolar o offset exato sem uma amostra onde Gate/Bias ≠ 50).
- Bloco WAH, FX, DS (nomes dos parâmetros ainda nem foram vistos no app).
- Modelos de CAB/MOD/DLY/REV (qual efeito está selecionado em cada bloco —
  só temos os *parâmetros*, não o índice do tipo, exceto AMP).
- Byte 20–23 e 59 (candidatos a checksum/ID/categoria).
- Byte 266/242/104 = sempre `0x6f` (111) nas amostras vistas — função desconhecida.
- Restante do arquivo fora das faixas já mapeadas.

## Como confirmar o bloco GATE (e WAH/FX/DS)

A mesma técnica de "mudar um parâmetro por vez" usada pro AMP funciona aqui:

1. No app, ligue o bloco GATE, mude **Gate** para um valor bem diferente de
   50 (ex. 77) mantendo Bias=50, salve como preset novo.
2. Rode `python tools/hexdiff.py <preset_base>.dzh <preset_gate77>.dzh`.
3. O único offset que mudar (na faixa 62–161) é o campo **Gate**. Repita
   trocando só o Bias pra achar o outro offset.
4. O mesmo vale pra WAH/FX/DS — mas primeiro precisamos ver a tela desses
   blocos no app pra saber os nomes dos parâmetros.

## Como validar/expandir este mapa

1. Exporte dois presets do MK300 idênticos exceto por **um único parâmetro**.
2. Rode `python tools/hexdiff.py <preset_a>.dzh <preset_b>.dzh`.
3. Anote o(s) offset(s) que mudou(aram) e atualize esta tabela.
4. Evite alterar mais de um parâmetro por teste — deslizes de toque no app
   (como aconteceu com o Middle) geram falsos positivos.
