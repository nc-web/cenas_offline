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
- **Apresentação da equipa** (vários jogadores a ocupar a largura toda): `exemplos/equipa_16x9.py`
  (MLBB 5 jogadoras, Call of Duty 4 jogadores) — equipa encostada à direita/em baixo com o braço do
  jogador cortado pela margem desvanecido, coluna à esquerda com logo, "APRESENTAÇÃO"/"DA EQUIPA" em
  duas linhas, etiqueta do jogo e logo/nome do jogo. Precisa do SR 2x (equipa ampliada ~1.3x).
  Correr cutouts e depois os 2 EDSR em sequência num só `nohup` (~25 min no total).

### A2) Posters em alta resolução (≥1150 px de largura, ex.: exportados do Instagram em .webp)
**Não é preciso EDSR** (escala final ≤ 1) — converter para PNG e trabalhar direto (~5 min por lote).
Fluxo: `cutout.py` em background para as pessoas → medir caixas (componentes ligados sobre
pixels saturados/claros) → script do template → ver resultado e zooms → corrigir restos.
Templates já feitos (copiar e só mudar as caixas):
- `exemplos/taca_jogador_16x9.py` — Taça de Portugal, jogador à esquerda com brilho vermelho,
  TOP N + jogo + nome + caixa info (Kirito/Tekken, Kratosdatuga/SF6). 16:9: jogador à esquerda,
  2 colunas à direita, patrocinadores em baixo.
- `exemplos/taca_centro_16x9.py` — Grow uP x Casa Pia (Raquel8 TOP5, Gonçalo Grilo CAMPEÃO):
  bloco central igual ao original, caixas laterais para as margens, faixas verde/vermelha e traços
  do topo esticados na horizontal, fundo preto + partículas laranja.
- `exemplos/interescolas_16x9.py` — poster só gráfico com fundo grunge: textura repetida em espelho,
  elementos por `diffkey` contra o poster "apagado" (inpaint), pinceladas nos cantos.
- `exemplos/poster_foto_16x9.py` — fundo fotográfico/ilustrado (noxtherox Top1 com Kazuya; Kiko Silva
  1.º Lugar pool): fundo = poster com pessoa/texto apagados (inpaint) em cover + blur, ou ilustração
  grande à direita sobre fundo gerado; pessoa + nome à esquerda; coluna de elementos à direita.
  Chave por elemento: logo → `rembg`; painéis geométricos → `('poly', [...])`; texto dourado/vermelho
  sobre bokeh → `bright` (com a pessoa excluída e borda larga); faixa dourada → `gold`; texto branco → `white`.
  `rembg` falha em texto/painéis (apaga letras) — não usar nesses.
Chaves (em `compose_lib.py`):
- fundo preto → `blackkey` (reconstrói o original sobre preto; `lo=0.2` para descartar partículas
  e brilhos fracos à volta de um elemento)
- fundo texturado → `diffkey`; logos/texto brancos sobre cores → `whitekey(pure=True)`
- `place_item(..., exclude=[...])` apaga pedaços de outros elementos que caem dentro da caixa;
  `sx=` estica só na horizontal (faixas, traços).
Recorte de pessoas: o `isnet` às vezes corta braços escuros com brilho vermelho — juntar com
`u2net_human_seg` (rembg) abaixo dos ombros; texto sobreposto ao corpo apagar com inpaint (`inpaint=` no spec).
Erros já vistos: pedaço da taça dentro da caixa do logo; letra "T" a entrar pela zona de fade do
jogador; caixas laterais a ficarem "fantasma" no bloco central (subtrair da máscara keep);
pinceladas dos cantos a trazer pedaços de patrocinadores/twitch e do logo UP (logo repetido — tirar só os píxeis vermelhos da pincelada branca).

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
