# growup-graficos

Ferramentas para adaptar as artes da Grow uP Esports a outros formatos (sobretudo 16:9 Full HD),
sem perder qualidade e reaproveitando o texto e os logos originais.

| Ficheiro | Para quê |
|---|---|
| `tools/setup.sh` | Instala dependências e descarrega os modelos (EDSR x2, rembg isnet) |
| `tools/upscale.py` | Ampliação 2x com IA (EDSR), em blocos |
| `tools/cutout.py` | Recorta pessoas/logos do fundo (PNG transparente) |
| `tools/compose_lib.py` | Funções para montar o 16:9: colar com alpha, extrair texto dourado/creme, sombras |
| `tools/carousel_to_16x9.py` | Prints de carrossel → 16:9 sem setas/bolinhas |
| `exemplos/` | Scripts reais usados: Expedition 33, Streamers de Ouro (SorrisodoZorlak), Madeira |
| `CLAUDE.md` | Workflow e decisões de layout, para pedidos futuros serem rápidos |

Os scripts de `exemplos/` têm caminhos da sessão original (`/mnt/user-data/uploads/...`,
`/home/claude/...`); servem de modelo — copiar e ajustar caixas/escala para a nova arte.
