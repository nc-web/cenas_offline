# growup-universe — instruções para o Claude

Intro animada **Grow uP Universe** da Grow uP Esports (Nuno / OFF), e as versões derivadas
(fundo de stream, marca de água transparente, Natal, projetos HyperFrames).
Responder sempre em **português de Portugal**. O Nuno costuma dizer "podes usar o PC".

## Versão atual aprovada: V9
- Planeta separado do logo, a girar **para a esquerda** (`SPIN_SIGN = -1` em `scene.py`;
  +phi movia a superfície para a direita, confirmado por optical flow).
- **Riscos de luz em órbita** visíveis a girar (cometas nas elipses dos anéis; metade de trás
  tapada pelo planeta). Elipse 4K: centro (1850,850), RA 1740, RB 430, inclinação −3,5°.
- **Filtro de cinema sem granulado** (`grade()`): saturação ×0,8, curva S, preto esmagado,
  sombras teal / altas luzes quentes, roll-off, halation suave, vinheta 0,5, exposição ×0,95.
  Resultado: tons **laranja** (o original era vermelho).
- Logo oficial (vetor, com bevel) por cima de tudo; brilho a passar no logo 13,6–14,6 s.
- Música remasterizada `aud_master.wav` (−13,9 LUFS).
- 4K 3840x2160, 30 fps, 480 frames (16 s). Formação 0–11 s vem do v8 com upscale IA
  (Real-ESRGAN x4plus). A partir de 11 s o planeta é a camada nova.
- **V9c (10/12/2026):** o **núcleo de luz** da formação mantém-se até quase ao impacto (~7,4 s),
  com a velocidade original da formação. `render/nucleo_prep.py` mede o perfil radial do núcleo
  aos 2,2–2,8 s e calcula, por frame, o brilho em falta (só raio ≤ ~350 px em 4K) → `/root/core/nucleo.npy`;
  `render/nucleo_lib.nucleo(f, frame)` soma-o antes do filtro (entra 3,0–3,3 s, sai 6,9–7,5 s, respiração ±4 %).
  Os renders chamam `nucleo()` sobre a frame da formação (centro do núcleo em 4K: 1852,878).
  **Não abrandar a formação** (V9b, com retime 1–5 s, foi rejeitada: rotação lenta demais).
- **V9d (10/12/2026):** igual à V9c + **Terra a rodar para a frente** (superfície vem do horizonte
  para baixo) a partir de quando aparece (frame 285, 9,5 s): arranque mais rápido que abranda
  (θ = 3°/s·d + 6°·(1−e^(−d/0,8))). Modelo: esfera ortográfica do limbo (círculo em 4K: centro
  (1863, 7264), R 5657, `earth_circle.npy`); `render/terra_prep.py` faz a textura de detalhe
  (imagem/iluminação) sem o texto (preenchido linha a linha com luminância dos lados) →
  `/root/earth/detail.npy`; `render/terra_lib.earth(f, frame)` reamostra o detalhe em β+θ (banda
  67–80°, período 12°, costura 3°) e multiplica a frame pelo rácio, exceto letras e o limbo (fixos).
  Texto: só fica fixo onde a frame já mostra as letras (teste de presença vs plate, letras claras >110,
  componentes >400 px; frase e linha vermelha de baixo sem filtro de área). Clarão branco (f≈299–303):
  sem rotação. O centro por trás do texto não tem textura (detalhe = média local), para não haver letras-fantasma.
  Memória: renders com x264 `rc-lookahead=15:threads=2` (com o default deu OOM). `render/splice_frames.py`
  refaz só um intervalo de frames e recodifica (útil para corrigir sem renderizar tudo).
  Natal V9d: overlays com `natal/extrair_overlay_v9d.py` (sem forçar a faixa inteira da frase, senão
  ficava uma faixa de Terra parada).
- **V9e (10/12/2026):** V9d + **texto vetorial** ("GROW uP", "UNIVERSE", "ONE PLATFORM. ONE ECOSYSTEM.")
  sem o contorno preto do original. `texto/vetorizar_texto.py` vetoriza as letras do plate (contornos +
  approxPolyDP, guardado em `texto/text_polys.json`, editável); `texto/text_lib.apply(f, frame)` desenha-as
  com anti-aliasing **depois** do filtro de cinema, com gradientes medidos (`text_colors.json`) e a mesma
  animação (GROW uP: varrimento 320→333; UNIVERSE 333→352; frase letra a letra 349→356; no Natal a frase
  sai em 362–366 para entrar a frase dourada). O texto antigo é tirado pela camada da Terra
  (`terra_lib`: só a linha vermelha fica da frame) e há um fundo escuro suave por trás (não é contorno).
  Renders: `render_v9e.py`, `render_natal_v9e.py`.
- **V9f (11/12/2026):** V9e + **"P" corrigido** (pontos editados à mão no polígono 6 de "grow" em
  `texto/text_polys.json` — NÃO voltar a correr `vetorizar_texto.py`, senão perde-se a correção) +
  **todo o texto 2,5 cm mais acima** (`text_lib.DY=180` px em 4K; o Nuno pediu 5 cm mas com 360 px o
  "UNIVERSE" ficava no horizonte claro e no Natal por cima da árvore — escolheu 2,5 cm). Linha vermelha
  agora vetorial (entra 344–350), sombra larga suave, gradientes menos escuros em baixo.
  Terra: `render/terra_clean_prep.py` cria uma Terra limpa (frame 318 do v8 dentro do buraco do texto
  antigo, ganho de cor pelo anel à volta) → `clean.npy`, `clean_m.npy`, `detail.npy` em `/root/earth`;
  `terra_lib` usa banda periódica BHI=82°, PER=12°, BL=5° com `_mod` (sem linha de costura).
  Natal V9f: `natal/extrair_overlay_v9f.py` (→ `/root/natal/ovf`, sem a frase dourada) + `render_natal_v9f.py`
  (compõe a frase dourada subida DY).

- **V9g (11/12/2026):** V9f + **planeta principal a rodar logo após a explosão**: camada do planeta entra
  aos 10,45–10,8 s (antes 11,0–11,3; frames ≥313 passam por `compose`), rotação desde 10,5 s a `TAU/18`
  (20°/s, ~110° até ao fim; antes 9°/s, quase invisível). Renders: `render_v9g.py`, `render_natal_v9g.py`.

- **V9h (11/12/2026):** planeta roda **desde que fica formado (9,0 s)** — confirmado nos frames do v8:
  8,0 s ainda nebulosa/estilhaços, 8,4 s bola luminosa, 9,0 s superfície completa, 9,2 s começa o logo,
  ~10,0 s clarão. De 9,0 a 10,8 s (`spin_early`) soma-se ao vídeo v8 só a diferença `planet(phi)-planet(0)`
  dentro do disco (menos o logo à medida que aparece, e menos onde o clarão satura, lum>215), para manter
  logo e clarão originais; a partir de 10,45 s entra a camada `compose` como na V9g. Rotação TAU/18 desde 9,0 s.

- **V9i (11/12/2026):** V9h + **costura do vídeo IA v8 aos 6,0 s suavizada** (frames 179→180→181 o disco
  de poeira mudava de forma/brilho de repente — fim de um segmento gerado). `costura/seam_prep.py` mede o salto de
  baixa frequência (blur σ6 a 960×540) → `/root/seam/jump.npy`, `mid.npy`; `costura/seam_lib.py` distribui-o por
  168–193 (smoothstep) e põe o 180 a meio. Aplicado ao frame v8 antes do `nucleo`. Para detetar outras costuras:
  diferença média entre frames consecutivos desfocados na zona do núcleo (pico ≈ 2× os vizinhos).
  Feito com `/root/earth/splice.py render_v9i <v9h.mp4> <v9i.mp4> 168 193` (só re-renderiza esses frames).

- **V9j (11/12/2026):** **formação 0–9 s refeita para ficar nítida e realista** (`formacao/`).
  As partículas do v8 IA são traços esborratados (filas de pontos) — redesenhá-las só realçava o defeito, por isso
  a poeira é procedimental: `dust.c` → `libdust.so` (gcc -O3 -shared) desenha ~800 mil splats gaussianos
  (pó fino, grãos, faíscas, anéis exteriores) em órbita kepleriana no plano do disco medido no v8
  (`measure.py` → `disk.json`, ajustado por polinómio grau 3: cx, cy, a, b, ang; ×1,1), sentido horário,
  ~60°/s a r=0,47; colapso final 7,2–8,4 s. Brilho por partícula = mapa de onde o v8 tem partículas
  (`energy_prep.py` → `energy.npy`, energia do passa-alto) ∪ brilho do v8; cor = crominância local do v8.
  Base = baixa frequência do v8 com pretos mais fundos, só dentro do disco (rochas, nuvens e explosão mantêm
  o detalhe original; deixa de mexer a partir de 7,3–7,9 s). Núcleo com perfil de estrela, estrelas de fundo nítidas.
  Tudo sai de cena 9,2–10,1 s. Ordem: seam → nucleo → FORM.enhance → spin_early → earth → grade → texto.
  **Em 2 passos (num só processo dá falta de memória):** 1) `formacao/make_src.py` → `/root/form/v8_form.mp4`
  (v8 com costura + formação, crf 8 yuv444); 2) `splice.py render_v9j <v9i> <v9j> 0 305 /root/form/v8_form.mp4`
  (o 6.º argumento do splice é a fonte). Nesta ordem o `nucleo` fica por cima da formação. Poeira some 8,1–8,5 s. Prep: `measure.py` (cria small.npy + disk.json),
  `energy_prep.py`, compilar `dust.c` em `/root/form`.

- **V9k (14/12/2026, atual):** núcleo acende aos poucos (o Nuno achou a 'mancha branca' ao 1 s demasiado opaca):
  brilho de estrela 0,3→3,0 s (antes 0,3→1,2) e começa laranja, só fica branco-quente 1,5→4,0 s; o núcleo branco
  do próprio v8 (acende de repente ~1 s) é amortecido e tingido de laranja na mesma curva (fim de `enhance`,
  gaussiana σ150 px à volta de (1852,878)). `make_src.py` + `splice.py render_v9k <v9j> <v9k> 0 125 v8_form.mp4`.

## Onde estão os dados (não estão no git: o repo é público)
No PC do Nuno (`grow-up-esport5`, Windows, RTX 3070), pastas ligadas à sessão:
- `D:\GrowUp_Universe_Render\dados\growup_universe_dados_v3.zip` — **tudo o que os scripts
  carregam** (luts, máscaras, textura IA do planeta, plate 4K, logo4x, áudios). ~35 MB.
- `D:\GrowUp_Universe_Render\Entregaveis\GrowUp_Universe_Intro_v8_IA_4K.mp4` — fonte da formação.
- `D:\GrowUp_Universe_Render\Entregaveis\v9k\` e `...\Natal_v9k\` — entregáveis atuais (v9 … v9j = versões anteriores).
- `D:\GrowUp_Universe_Render\GrowUp_Universe_HyperFrames\` — projetos HyperFrames.
- `C:\Users\nc\Downloads\GrowUp_Universe_Intro_Natal.mp4` e `..._B_FINAL.mp4` — fontes do Natal.
- Real-ESRGAN: `D:\GrowUp_Universe_Render\ferramentas\realesrgan\` (usar `-n realesrgan-x4plus -s 4 -t 128`;
  `-s 2` dá artefactos de blocos).

## Arranque rápido
1. Trazer os ficheiros do PC com `device_stage_files` (zip + v8 IA 4K; + Natal/B_FINAL se for Natal).
2. `bash growup-universe/setup.sh <zip> <v8_IA_4K.mp4> [Natal.mp4] [B_FINAL.mp4]`
   → desempacota para `/root/x`, `/root/y`, `/root/hf`, `/root/natal` (caminhos fixos dos scripts).
3. Antes da V9d: `python3 /root/earth/earth_prep.py` (gera `/root/earth/detail.npy`, ~10 s).
   Renderizar (single process; ~16–20 min a intro 4K, ~1 h o loop de 40 s):
   - Intro atual (V9k): `python3 /root/earth/clean_prep.py` e depois `cd /root/y && python3 render_v9k.py intro` → `/root/y/v9k_intro_4K.mp4`
     (V9d: `render_v9d.py`)
     (`render.py intro` = V9 original)
   - Marca de água: `python3 render.py wm` → ProRes 4444 (16-bit alfa, ~1 GB) — depois reduzir
     com `prores_ks -profile:v 4 -qscale:v 12 -alpha_bits 8` (~360 MB) e fazer WebM a partir do MOV.
   - Fundo de stream 40 s: `python3 render.py stream`
   - Natal: `python3 /path/natal/extrair_overlay.py` (gera `/root/natal/ov/*.png`, ~2 min) e
     depois `python3 render_natal.py intro` → `/root/natal/natal_v9_4K.mp4`.
     Natal atual: `natal/extrair_overlay_v9f.py` + `render_natal_v9k.py intro`.
4. Formatos: `bash growup-universe/formatos.sh master_4K.mp4 Prefixo` (1080p, Reel 9:16, Quadrado 1:1).
5. Entregar: `SendUserFile` e depois `device_commit_files` com o **fileUuid** para
   `D:\GrowUp_Universe_Render\Entregaveis\<versão>\`.

## Limites do ambiente (aprendido a custo)
- 2 CPUs, ~7 GB RAM. **Não usar Pool(2)** a 4K (ficou lentíssimo/OOM) — render em 1 processo.
- Nunca correr 2 ffmpeg 4K em paralelo com um render a decorrer: o kernel mata o render (OOM).
- Comandos de render: `run_in_background` com `timeout` 7200000; esperar com `until ... sleep`.
- Commit para o PC: ficheiros >25 MB ou recém-escritos falham com stagedPath → usar
  `SendUserFile` e passar o `fileUuid`. Reenviar um ficheiro com o mesmo stagedPath pode mandar
  a versão antiga em cache → copiar com nome novo antes (ex.: `job_5.bat`).
- Limite do commit: 400 MB por ficheiro.

## Correr coisas no PC (sem shell remota)
O Explorador de Ficheiros só tem acesso "click" (sem escrever). Método que funciona:
1. Escrever um `.bat` (CRLF) e fazer commit para `D:\GrowUp_Universe_Render\hyperframes\job.bat`.
2. Fazer duplo clique em `Desktop\GrowUp_Universe_Blender\HF_run.bat` (chama o job.bat).
3. O .bat escreve um log em `D:\...`; ler com `device_stage_files`.
Pedir acesso: `computer_resolve_access(["File Explorer"])` → `computer_request_access`
(o nome no PC é "Explorador de Ficheiros"). Atualizar a vista com o botão de refresh.
Node 26 e ffmpeg já estão instalados no PC. Blender da Microsoft Store:
`%LOCALAPPDATA%\Microsoft\WindowsApps\blender-launcher.exe -b -P script.py`.

## Natal (como foi feito)
`GrowUp_Universe_Intro_Natal.mp4` = `B_FINAL` + elementos de Natal (mesmo timing a partir do
frame ~270). Extração por diferença Natal − B_FINAL por frame:
- máscara da árvore = casco dos píxeis verdes (frame 420) + elipse da estrela em (935,76);
- exclui a zona do logo (os logos das versões diferem) e componentes grandes antes do frame 318
  (relâmpagos e formação do logo diferem);
- faixa da frase (x 470–1450, y 1036–1079) passa a 100 % quando a frase dourada aparece (~f364);
- overlay aplicado **antes** do filtro de cinema; o logo V9 é reaplicado por cima (A4);
- áudio: sinos = Natal − 0,9676·B_FINAL (o resto é a música) somados ao `aud_master`, limitador + loudnorm −14 LUFS.

## HyperFrames (Studio)
Projetos em `hyperframes/` são gerados por `mkassets.py` (camadas a partir de `scene.py`) e
`mkproj.py` (3 index.html: intro_v9, fundo_stream, marca_agua) + `universe.js` (WebGL2, tudo
função do tempo t; estado via tween GSAP num proxy). Bate com a V9 a ~2/255.
Erros já vistos: `<img>.width` em vez de `naturalWidth` (textura de 1 px → planeta liso);
procurar imagens por `data-asset` (o bundler troca o `src`); ignorar o aviso "nothing moved"
do `hyperframes check` (não deteta WebGL). Testar localmente com `proj.js` + `gsap_stub.js` (Playwright).
CLI no PC: `npx -y hyperframes@0.9.104 render --resolution landscape-4k` (MOV/WebM com alfa suportados).

## Pedidos anteriores e decisões do Nuno
- Reel 9:16: fundo desfocado escuro, frente grande (1760 px de largura) — aprovado.
- Versões "150 MB": a V9 4K já tem ~111 MB, não precisa.
- Referência de "trabalho profissional": https://www.youtube.com/watch?v=64XOzEU7uiM&t=47s
- Apagar frames temporários no fim, quando já não forem precisos (autorizado).
- `legacy/` = scripts das versões v6–v8 (plate, spin, sting, cross) só para consulta.

## Estado do projeto HyperFrames
O clip `intro_v9\assets\intro_v9_formacao.mp4` no PC é o da **V9c** (texto antigo, para bater com o
`fundo.jpg` do projeto). Se o HyperFrames tiver de passar a ter o texto vetorial, é preciso regenerar
`fundo.jpg`/`texto.png` sem texto (mkassets) e desenhar o texto de `texto/text_polys.json` no HTML (SVG).
