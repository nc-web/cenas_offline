"""Posters com FUNDO FOTOGRÁFICO / ilustrado (não preto): noxtherox Top1 (Tekken, Kazuya atrás),
Kiko Silva 1.º Lugar (pool, sala vermelha com bokeh) → 16:9 FHD.

Técnica:
 1. fundo do poster sem pessoa/texto = cv2.inpaint (meia resolução) com máscara = rembg + caixas;
 2. fundo 16:9 = esse fundo escalado à largura 1920 (cover), janela vertical escolhida, desfocado
    e escurecido (o bokeh/ilustração aguenta bem a ampliação);
 3. "unidade esquerda" = pessoa (rembg) + elemento que lhe está por cima (nome) com as posições
    originais; restantes elementos extraídos por diffkey contra o fundo inpaintado e colocados
    numa coluna à direita.

Uso: python3 exemplos/poster_foto_16x9.py nox kiko   (na pasta com <nome>.png e <nome>_cut.png)
"""
import sys, os, cv2, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'tools'))
from compose_lib import *

SPECS = {
 'nox': dict(
    bg_win_y=250, bg_blur=2.5, bg_dark=0.62,            # janela do fundo (em px do canvas, após cover)
    left=dict(region=(0, 30, 905, 1200), with_items=[], x=30, scale=0.92),   # nome já vem na máscara human_seg
    bg_mode='art', art=(690, 300, 1170, 900), art_scale=1.6, art_x=1152, art_y=110,  # Kazuya atrás, à direita
    items=[((600, 35, 1110, 325), 0.80, 1450, 70, 'rembg'),      # logo Grow uP
           ((695, 878, 1162, 1198), 1.05, 1450, 335,             # Posição obtida / Top1 (painel = polígono)
            ('poly', [(790, 884), (1160, 884), (1150, 940), (1135, 1192), (698, 1192), (758, 942), (772, 936)])),
           ((15, 1205, 1140, 1352), 0.75, 1450, 760,             # barra competição / jogo / data
            ('poly', [(18, 1210), (1140, 1210), (1114, 1352), (18, 1352)]))]),
 'kiko': dict(
    bg_win_y=0, bg_blur=7, bg_dark=0.72,
    left=dict(region=(0, 180, 870, 1500), with_items=[(50, 1155, 835, 1485)], with_key='rembg', x=80, scale=0.818),
    exclude={(795, 1280, 1415, 1505): [(1290, 1280, 1415, 1345)],                      # troféu do fundo
             (280, 1670, 1160, 1735): [(280, 1670, 580, 1735), (865, 1670, 1160, 1735)]},  # bolas desfocadas
    items=[((430, 15, 975, 245), 0.75, 1330, 25, 'rembg'),       # logo
           ((715, 195, 1425, 790), 0.80, 1330, 190, 'bright'),  # 1.º LUGAR + coroa + louros (bokeh à volta funde)
           ((775, 782, 1425, 890), 0.80, 1330, 675, ('rect', 18)),  # 1.º OPEN POOL VNEA
           ((855, 905, 1295, 960), 0.80, 1330, 785, 'white'),    # POOL VNEA
           ((795, 1280, 1415, 1505), 0.65, 1330, 845, 'gold'),  # Parabéns campeão
           ((280, 1670, 1160, 1735), 0.60, 1330, 1028, 'white')]),# growup.gg
}

def build(name):
    S = SPECS[name]; src = load(f'{name}.png'); h0, w0 = src.shape[:2]
    cut = load_alpha(f'{name}_cut.png')
    boxes = [it[0] for it in S['items']] + S['left']['with_items']
    # 1. fundo sem elementos
    m = (cut > 0.25).astype(np.uint8) * 255
    for x0, y0, x1, y1 in boxes: m[y0:y1, x0:x1] = 255
    m = cv2.dilate(m, np.ones((15, 15), np.uint8))
    u8 = (src * 255).astype(np.uint8)
    sm = cv2.inpaint(cv2.resize(u8, (w0 // 2, h0 // 2)), cv2.resize(m, (w0 // 2, h0 // 2)), 7, cv2.INPAINT_TELEA)
    bgo = cv2.resize(sm, (w0, h0), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255
    bgo = np.where((m > 0)[..., None], bgo, src)
    # 2. fundo 16:9
    sc = W / w0
    big = cv2.resize(bgo, (W, round(h0 * sc)), interpolation=cv2.INTER_CUBIC)
    y = S['bg_win_y']; canvas = big[y:y + H].copy()
    canvas = cv2.GaussianBlur(canvas, (0, 0), S['bg_blur']) * S['bg_dark']
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    if S.get('bg_mode') == 'art':
        # fundo escuro avermelhado gerado + a ilustração (sem logo/pessoa) grande à direita
        g1 = np.exp(-(((xx - 420) / 700) ** 2 + ((yy - 500) / 600) ** 2))
        canvas = np.zeros((H, W, 3), np.float32) + 0.025 + g1[..., None] * np.array([0.30, 0.02, 0.02])
        canvas += particles(H, W, 120, (0.9, 0.1, 0.05), seed=4) * 0.5
        ax0, ay0, ax1, ay1 = S['art']; art = bgo[ay0:ay1, ax0:ax1]
        art = rs(art, S['art_scale']); ah, aw = art.shape[:2]
        fa = np.clip(np.minimum(np.arange(aw)[None, :] / 260, (aw - 1 - np.arange(aw))[None, :] / 60), 0, 1) * \
             np.clip(np.minimum(np.arange(ah)[:, None] / 60, (ah - 1 - np.arange(ah))[:, None] / 200), 0, 1)
        paste(canvas, art * 0.6, fa.astype(np.float32), S['art_x'], S['art_y'])
    v = np.sqrt(((xx - W / 2) / (W * .75)) ** 2 + ((yy - H / 2) / (H * .75)) ** 2)
    canvas *= (1 - np.clip(v - .4, 0, 1) * .9)[..., None]
    canvas[:, :W // 2] *= np.clip(0.75 + xx[:, :W // 2, None] / W, 0, 1)  # escurece um pouco a esquerda

    dk = lambda b: (lambda r: diffkey(r, bgo[b[1]:b[3], b[0]:b[2]], lo=0.05, hi=0.20))
    # 3a. unidade esquerda (pessoa + nome/placa)
    L = S['left']; x0, y0, x1, y1 = L['region']
    reg = src[y0:y1, x0:x1]; a = cut[y0:y1, x0:x1].copy(); col = reg.copy()
    for b in L['with_items']:
        c2, a2 = (rembgkey if L.get('with_key') == 'rembg' else dk(b))(src[b[1]:b[3], b[0]:b[2]])
        sl = (slice(b[1] - y0, b[3] - y0), slice(b[0] - x0, b[2] - x0))
        a2 = a2 * edge_feather(*a2.shape, f=6)
        col[sl] = col[sl] * (1 - a2[..., None]) * (a[sl][..., None] > 0) + c2 * a2[..., None] + \
                  col[sl] * (1 - a2[..., None]) * (a[sl][..., None] <= 0)
        a[sl] = np.maximum(a[sl], a2)
    hh = a.shape[0]; a *= np.clip((hh - 1 - np.arange(hh)) / 25, 0, 1)[:, None]
    s = L['scale']; col = rs(col, s); a = np.clip(rs(a, s), 0, 1)
    shadow(canvas, a, L['x'], 0, blur=18, op=0.6, dy=8)
    paste(canvas, col, a, L['x'], 0)
    # 3b. coluna direita
    for b, scl, cx, ty, kname in S['items']:
        fe = 3
        if isinstance(kname, tuple) and kname[0] == 'poly':      # painel geométrico: polígono exato
            pts = np.array([(px - b[0], py - b[1]) for px, py in kname[1]], np.int32)
            def keyer(r, pts=pts):
                mk = np.zeros(r.shape[:2], np.float32); cv2.fillPoly(mk, [pts], 1.0, cv2.LINE_AA)
                return r, cv2.GaussianBlur(mk, (0, 0), 0.8)
        elif isinstance(kname, tuple) and kname[0] == 'rect':    # retângulo com borda larga, sem a pessoa
            fe = kname[1]
            def keyer(r, b=b): return r, 1 - np.clip(cut[b[1]:b[3], b[0]:b[2]] * 2, 0, 1)
        else:
            keyer = {'rembg': rembgkey, 'white': lambda r: whitekey(r, lo=0.45, hi=0.8),
                     'bright': lambda r, b=b: (r, brightkey(r, lo=0.55, hi=0.8, close=41, grow=3)[1] *
                                               (1 - np.clip(cut[b[1]:b[3], b[0]:b[2]] * 2, 0, 1))),
                     'gold': lambda r: goldkey(r)}.get(kname, dk(b))
            if kname == 'bright': fe = 40   # luzes do bokeh perto da borda: desvanecer devagar
        place_item(canvas, src, b, scl, cx=cx, y=ty, keyer=keyer, feather=fe, exclude=S.get('exclude', {}).get(b, ()))
    return canvas

if __name__ == '__main__':
    for n in sys.argv[1:]:
        save(build(n), f'out/{n}_16x9_FHD'); print('ok', n)
