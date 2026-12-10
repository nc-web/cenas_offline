# growup-graficos — instruções para o Claude

Projeto de edição de artes da **Grow uP Esports** (Nuno / OFF). Pedido típico:
"põe esta imagem em FHD 16:9 sem perder qualidade e ajusta o texto".
Responder sempre em **português de Portugal**.

## Arranque rápido (fazer logo no início)
1. `bash tools/setup.sh` (instala rembg, descarrega EDSR_x2 e o modelo isnet).
2. **Lançar já o upscale em background** — é o passo mais lento (~10 min/MP com 2 CPUs):
   `nohup python3 tools/upscale.py ORIGINAL.jpg work/x_sr2.png > work/sr.log 2>&1 &`
3. Enquanto corre: recortes (`tools/cutout.py`), caixas de texto (`find_text_rows`),
   e montar o layout com fallback Lanczos (os exemplos já fazem isto se o *_sr2.png não existir).
4. Quando o SR acabar, renderizar de novo e entregar PNG + JPG (q97, 4:4:4).

Limites do ambiente: 2 CPUs, ~7 GB RAM. EDSR na imagem inteira → OOM (usar blocos, já incluído).
Não correr rembg e EDSR ao mesmo tempo. Comandos >10 min passam para background: esperar com
`while pgrep -f upscale.py >/dev/null; do sleep 15; done`.

## Tipos de pedido

### A) Arte vertical 4:5 (896x1120, vinda do WhatsApp) → 16:9 FHD
Layout que o Nuno aprovou: **pessoa(s) à direita/centro-direita, bloco de texto à esquerda**
(cx ≈ 330–470), logos mantidos.
- Pessoas: recorte rembg; escala ≈ 1.4–1.5 (orig→canvas) a partir do SR 2x (reduz → nítido).
  Corte pela cintura/tronco na base do canvas.
- Texto e logos: **reaproveitar os píxeis do original** (fontes idênticas), nunca redesenhar:
  - texto liso claro (creme) → `luma_key_flat`
  - texto dourado com gradiente → `keyed(lo=.04, hi=.26, med=61-81)`
  - logo Grow uP → recorte rembg na caixa do logo, limpar alpha `clip((a-.3)/.5)`
- Nomes compridos lado a lado → empilhar ("Nome1 / e / Nome2").
- Fundo:
  - arte fotográfica (ex.: Expedition 33) → manter a arte original atrás das pessoas, lado
    esquerdo = espelho desfocado (sigma ~28) e escurecido; topo em falta = replicar + blur.
  - fundo gráfico/padrão (ex.: Streamers de Ouro, bordô com losangos dourados) → **gerar
    proceduralmente** (gradiente radial, losangos concêntricos, pontos halftone, brilhos) —
    fica nítido em FHD, ao contrário de ampliar o padrão.
- Exemplos completos: `exemplos/expedition33_16x9.py`, `exemplos/streamers_de_ouro_16x9.py`.

### B) Fotos de eventos / prints de carrossel do Instagram → 16:9
"Só pôr em 16:9 e tirar setas e bolinhas": `tools/carousel_to_16x9.py`.
Corta faixa em cima/baixo (largura inteira) e escolhe `--y0` para manter cabeças/neons.
Avisar o utilizador do que ficou cortado (pés, QR code…) e que a nitidez está limitada pela
resolução do print (~870 px) — pedir os originais do fotógrafo se houver.
Exemplo de valores reais: `exemplos/madeira_carrossel.py`.

## Verificação antes de entregar
- Ver a imagem final inteira + zooms do texto (procurar halos escuros, linhas soltas da caixa,
  texto espelhado no topo).
- Nomes de ficheiro: `Evento_Nome_16x9_FHD.png/.jpg`.

## Marca
- Grow uP Esports: vermelho/branco; camisolas bordô/preto com riscas (adidas).
- Identidade atual "Grow uP Universe" (ver memória do Nuno para intros de vídeo).
