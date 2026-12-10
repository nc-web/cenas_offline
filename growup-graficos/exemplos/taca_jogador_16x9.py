"""Template "Taça de Portugal — jogador" (fundo preto, jogador à esquerda com brilho vermelho,
TOP N + jogo + nome + caixa de info à direita, patrocinadores em baixo) → 16:9 FHD.

Layout 16:9: jogador à esquerda (altura total), duas colunas à direita
(col. 2: logo Grow uP, taça, TOP N, "Taça de Portugal"; col. 3: logo do jogo, nome, caixa info),
patrocinadores centrados em baixo das colunas.

Uso: python3 exemplos/taca_jogador_16x9.py kirito|kratos   (correr dentro da pasta de trabalho
     com <nome>.png e <nome>_cut.png feito por tools/cutout.py)
As caixas estão em píxeis do original; para uma arte nova do mesmo template, basta medir
as caixas (ver find_text_rows / componentes ligados) e ajustar as escalas.
"""
import sys, os, cv2, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'tools'))
from compose_lib import *

SPECS = {
 'kirito': dict(
    person=(0, 171, 800, 1560), person_fade=(600, 712), person_x=0,
    t=0.9, c2=1010, c3=1560,
    col2=[((440, 0, 915, 175, (860, 118, 915, 175)), 20), ((865, 125, 1170, 422), 10), ((718, 428, 1308, 690), 8), ((790, 690, 1295, 782), 0)],
    col3=[((770, 840, 1300, 920), 40), ((848, 970, 1242, 1122), 34), ((790, 1125, 1295, 1508), 0)],
    sponsors=((70, 1560, 1300, 1686), 0.75)),
 'kratos': dict(
    person=(0, 170, 690, 1345), person_fade=(520, 600), person_x=0,
    t=1.08, c2=1000, c3=1575,
    col2=[((365, 10, 775, 165, (725, 115, 775, 165)), 18), ((730, 120, 990, 380), 8), ((603, 382, 1112, 610), 6), ((665, 608, 1095, 688), 0)],
    col3=[((683, 680, 1068, 832), 26), ((604, 842, 1132, 965), 30), ((690, 985, 1105, 1310), 0)],
    sponsors=((50, 1345, 1050, 1462), 0.9),
    inpaint=[(598, 836, 700, 970)]),   # "K" do nome por cima do braço: apagar antes de recortar o jogador
}

def build(name):
    S = SPECS[name]
    src = load(f'{name}.png'); cut = load_alpha(f'{name}_cut.png')
    psrc = src.copy()  # cópia para o jogador, com texto sobreposto apagado (inpaint)
    for bx0, by0, bx1, by1 in S.get('inpaint', []):
        reg8 = (psrc[by0:by1, bx0:bx1] * 255).astype(np.uint8)
        mk = cv2.dilate((reg8.min(2) > 110).astype(np.uint8) * 255, np.ones((5, 5), np.uint8))
        psrc[by0:by1, bx0:bx1] = cv2.inpaint(reg8, mk, 5, cv2.INPAINT_TELEA).astype(np.float32) / 255
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

    # fundo: preto + brilho vermelho atrás do jogador + partículas vermelhas
    canvas = np.zeros((H, W, 3), np.float32) + 0.012
    g = np.exp(-(((xx - 330) / 520) ** 2 + ((yy - 520) / 650) ** 2))
    canvas += g[..., None] * np.array([0.22, 0.01, 0.01])
    canvas += particles(H, W, 140, (0.85, 0.12, 0.08), seed=3) * 0.55

    # jogador: região inteira com chave sobre preto (traz o brilho vermelho original),
    # desvanecida à direita para não trazer texto; o jogador em si vem pela máscara rembg
    x0, y0, x1, y1 = S['person']
    reg = psrc[y0:y1, x0:x1]; col, a = blackkey(reg)
    f0, f1 = S['person_fade']
    fx = np.clip((f1 - np.arange(x1 - x0)) / (f1 - f0), 0, 1)[None, :]
    pa = cut[y0:y1, x0:x1]
    alpha = np.maximum(a * fx, pa)            # pessoa opaca (máscara rembg)
    col = reg * pa[..., None] + col * (1 - pa[..., None])  # na pessoa usa os píxeis originais
    alpha *= np.clip((np.arange(y1 - y0)[:, None] - 0) / 40, 0, 1)  # suaviza topo
    s = H / (y1 - y0)
    col = rs(col, s); alpha = np.clip(rs(alpha, s), 0, 1)
    # base: desvanece a parte de baixo do tronco
    h = alpha.shape[0]
    alpha *= np.clip((h - 1 - np.arange(h)) / 60, 0.25, 1)[:, None]
    paste(canvas, col, alpha, S['person_x'], 0)

    # colunas de texto (empilhadas e centradas verticalmente acima dos patrocinadores)
    t = S['t']; sb, ss = S['sponsors']
    sp_h = round((sb[3] - sb[1]) * ss); top_area = H - sp_h - 40
    for items, cx in ((S['col2'], S['c2']), (S['col3'], S['c3'])):
        tot = sum(round((b[3] - b[1]) * t) + gap for b, gap in items)
        y = max(20, (top_area - tot) // 2)
        for b, gap in items:
            ex = [b[4]] if len(b) > 4 else []
            _, _, _, nh = place_item(canvas, src, b[:4], t, cx=cx, y=y, exclude=ex)
            y += nh + gap
    place_item(canvas, src, sb, ss, cx=(S['c2'] + S['c3']) // 2, y=H - sp_h - 22)

    v = np.sqrt(((xx - W / 2) / (W * .8)) ** 2 + ((yy - H / 2) / (H * .8)) ** 2)
    canvas *= (1 - np.clip(v - .45, 0, 1) * .8)[..., None]
    return canvas

if __name__ == '__main__':
    for n in sys.argv[1:]:
        save(build(n), f'out/{n}_16x9_FHD')
        print('ok', n)
