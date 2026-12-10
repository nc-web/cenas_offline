"""Template "Taça de Portugal — Grow uP x Casa Pia" (fundo preto/laranja, jogador ao centro
com TOP N/CAMPEÃO gigante atrás, placa com o nome, faixas verde/vermelha, caixas de info
laterais, patrocinadores em baixo) → 16:9 FHD.

Layout 16:9: o bloco central mantém-se como no original (escala = 1080/altura, centrado);
as caixas laterais (e o logo do jogo) vão para as laterais do 16:9; as faixas verde/vermelha
e os traços do topo são esticados na horizontal até às margens; fundo preto + partículas
laranja geradas.

Uso: python3 exemplos/taca_centro_16x9.py raquel grilo   (na pasta com <nome>.png)
"""
import sys, os, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'tools'))
from compose_lib import *

SPECS = {
 'raquel': dict(
    keep=[(165, 175, 1000, 515), (270, 175, 885, 1320), (360, 0, 795, 182)],
    slashL=(65, 20, 375, 178), slashR=(780, 20, 1095, 178),
    swL=(0, 870, 275, 1115), swR=(885, 870, 1152, 1115),
    sides=[((128, 500, 350, 692), 300, 330, 1.05),     # logo FC26 Feminino
           ((88, 1118, 308, 1258), 300, 850, 1.05),    # Grow uP + Casa Pia TOP 5
           ((838, 1115, 1052, 1238), 1620, 860, 1.05)],# Orgulho, garra e Casa Pia
    sponsors=(100, 1308, 1052, 1422)),
 'grilo': dict(
    keep=[(55, 185, 1160, 525), (300, 185, 1000, 1350), (365, 0, 868, 197)],
    slashL=(0, 0, 375, 180), slashR=(880, 0, 1170, 148),
    swL=(0, 880, 300, 1135), swR=(1000, 880, 1170, 1135),
    sides=[((62, 1140, 352, 1278), 300, 850, 1.05),    # Grow uP + Casa Pia 1 Campeão
           ((868, 1140, 1112, 1272), 1620, 850, 1.05)],# Orgulho, garra e Casa Pia
    sponsors=(90, 1345, 1082, 1452)),
}

def build(name):
    S = SPECS[name]; src = load(f'{name}.png'); h0, w0 = src.shape[:2]
    s = H / h0; xo = round(W / 2 - w0 * s / 2)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

    canvas = np.zeros((H, W, 3), np.float32) + 0.01
    g = np.exp(-(((xx - W / 2) / 420) ** 2 + ((yy - 430) / 420) ** 2))
    canvas += g[..., None] * np.array([0.28, 0.12, 0.02])
    canvas += particles(H, W, 260, (1.0, 0.55, 0.15), seed=5, glow=3) * 0.5

    # faixas verde/vermelha e traços do topo esticados até às margens
    for key, side in (('swL', 'L'), ('swR', 'R'), ('slashL', 'L'), ('slashR', 'R')):
        x0, y0, x1, y1 = S[key]
        if side == 'L':
            end = xo + x1 * s; start = 0 if key.startswith('sw') else 30
            place_item(canvas, src, S[key], s, x=round(start), y=round(y0 * s), sx=(end - start) / (x1 - x0), feather=4)
        else:
            start = xo + x0 * s; end = W if key.startswith('sw') else W - 30
            place_item(canvas, src, S[key], s, x=round(start), y=round(y0 * s), sx=(end - start) / (x1 - x0), feather=4)

    # bloco central (chave sobre preto, só dentro das zonas 'keep')
    col, a = blackkey(src)
    excl = [b for b, *_ in S['sides']]
    a = a * soft_rect(h0, w0, S['keep'], feather=40) * (1 - soft_rect(h0, w0, excl, feather=10))
    col = rs(col, s); a = np.clip(rs(a, s), 0, 1)
    paste(canvas, col, a, xo, 0)

    for box, cx, y, sc in S['sides']:
        place_item(canvas, src, box, sc, cx=cx, y=y, lo=0.2, hi=0.5)
    sb = S['sponsors']
    place_item(canvas, src, sb, s, x=round(xo + sb[0] * s), y=round(sb[1] * s))

    v = np.sqrt(((xx - W / 2) / (W * .8)) ** 2 + ((yy - H / 2) / (H * .8)) ** 2)
    canvas *= (1 - np.clip(v - .5, 0, 1) * .8)[..., None]
    return canvas

if __name__ == '__main__':
    for n in sys.argv[1:]:
        save(build(n), f'out/{n}_16x9_FHD'); print('ok', n)
