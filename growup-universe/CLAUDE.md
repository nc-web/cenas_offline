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
- **V9b (10/12/2026):** a nuvem de partículas com o núcleo de luz dura até aos **5 s** (pedido do Nuno).
  `render/retime_formacao.py` gera `/root/x/v8_retime_4K.mp4` (0–1 s igual, 1–5 s ← fonte 1–3,3 s,
  5–7 s ← fonte 3,3–7 s, depois igual; PCHIP + mistura de frames). Os renders usam esse ficheiro
  como fonte da formação (`render_v9b.py` = `render.py` com o caminho trocado). A música não muda:
  é um crescendo contínuo até ao impacto aos ~8,4 s, que fica no mesmo sítio.

## Onde estão os dados (não estão no git: o repo é público)
No PC do Nuno (`grow-up-esport5`, Windows, RTX 3070), pastas ligadas à sessão:
- `D:\GrowUp_Universe_Render\dados\growup_universe_dados.zip` — **tudo o que os scripts
  carregam** (luts, máscaras, textura IA do planeta, plate 4K, logo4x, áudios). ~35 MB.
- `D:\GrowUp_Universe_Render\Entregaveis\GrowUp_Universe_Intro_v8_IA_4K.mp4` — fonte da formação.
- `D:\GrowUp_Universe_Render\Entregaveis\v9b\` e `...\Natal_v9b\` — entregáveis atuais (v9/Natal_v9 = versão anterior).
- `D:\GrowUp_Universe_Render\GrowUp_Universe_HyperFrames\` — projetos HyperFrames.
- `C:\Users\nc\Downloads\GrowUp_Universe_Intro_Natal.mp4` e `..._B_FINAL.mp4` — fontes do Natal.
- Real-ESRGAN: `D:\GrowUp_Universe_Render\ferramentas\realesrgan\` (usar `-n realesrgan-x4plus -s 4 -t 128`;
  `-s 2` dá artefactos de blocos).

## Arranque rápido
1. Trazer os ficheiros do PC com `device_stage_files` (zip + v8 IA 4K; + Natal/B_FINAL se for Natal).
2. `bash growup-universe/setup.sh <zip> <v8_IA_4K.mp4> [Natal.mp4] [B_FINAL.mp4]`
   → desempacota para `/root/x`, `/root/y`, `/root/hf`, `/root/natal` (caminhos fixos dos scripts).
3. Renderizar (single process; ~16–20 min a intro 4K, ~1 h o loop de 40 s):
   - Intro V9: `cd /root/y && python3 render.py intro` → `/root/y/v9_intro_4K.mp4`
   - Marca de água: `python3 render.py wm` → ProRes 4444 (16-bit alfa, ~1 GB) — depois reduzir
     com `prores_ks -profile:v 4 -qscale:v 12 -alpha_bits 8` (~360 MB) e fazer WebM a partir do MOV.
   - Fundo de stream 40 s: `python3 render.py stream`
   - Natal: `python3 /path/natal/extrair_overlay.py` (gera `/root/natal/ov/*.png`, ~2 min) e
     depois `python3 render_natal.py intro` → `/root/natal/natal_v9_4K.mp4`.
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
