# growup-universe

Intro **Grow uP Universe** (V9) e derivados: fundo de stream em loop, marca de água transparente,
versão de Natal e projetos para o HyperFrames Studio.

| Pasta / ficheiro | Para quê |
|---|---|
| `setup.sh` | Desempacota o zip de dados (está no PC) para os caminhos que os scripts usam |
| `render/scene.py` | Cena em camadas: planeta a girar para a esquerda, órbitas, logo, filtro de cinema |
| `render/render.py` | `intro` (4K 16 s), `wm` (marca de água com alfa, loop 20 s), `stream` (loop 40 s) |
| `render/render_natal.py` | Intro V9 com os elementos de Natal por cima |
| `natal/extrair_overlay.py` | Extrai árvore, estrela, neve, trenó e frase do vídeo de Natal antigo |
| `formatos.sh` | 1080p, Reel 9:16 e Quadrado 1:1 a partir do master 4K |
| `hyperframes/` | Gerador dos projetos HyperFrames (WebGL) e teste local |
| `pc/` | `.bat` usados para correr comandos no PC do Nuno |
| `legacy/` | Scripts das versões anteriores (v6–v8) |
| `CLAUDE.md` | Workflow, parâmetros e erros já vistos |

Os dados binários (texturas, máscaras, áudio, vídeos) **não** estão no git porque o repositório é público.
Ficam no PC em `D:\GrowUp_Universe_Render\dados\growup_universe_dados_v2.zip`.
