"""Poster gráfico sem pessoas (Interescolas Sintra — Finals; fundo grunge cinzento com pinceladas
vermelhas/brancas) → 16:9 FHD.

Técnica: fundo grunge = pedaço limpo do original repetido em espelho e modulado; elementos
extraídos por matting de diferença (diffkey) contra o original com os elementos apagados
(cv2.inpaint). Layout: logos à esquerda, FINALS/jogos/data/twitch à direita, pinceladas nos
cantos, patrocinadores em baixo ao centro.

Uso: python3 exemplos/interescolas_16x9.py   (na pasta com interescolas.png)
"""
import sys, os, cv2, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'tools'))
from compose_lib import *

NAME = 'interescolas'
CLEAN_PATCH = (515, 0, 1040, 200)          # zona só com textura grunge
ELEMENTS = {                                # caixa no original
    'logos': (175, 200, 1243, 775), 'finals': (460, 788, 1000, 985),
    'bar': (200, 1035, 1235, 1262), 'date': (340, 1352, 1100, 1422),
    'twitch': (305, 1520, 1130, 1585), 'sponsors': (155, 1650, 1265, 1770),
    'b_tl': (20, 15, 510, 375), 'b_tr': (1040, 0, 1440, 352), 'b_l': (0, 570, 136, 1135),
    'b_r': (1296, 598, 1440, 1182), 'b_bl': (0, 1444, 402, 1800), 'b_br': (1032, 1496, 1440, 1800),
}

src = load(f'{NAME}.png'); h0, w0 = src.shape[:2]
# fundo do próprio poster sem elementos (para o matting)
m = np.zeros((h0, w0), np.uint8)
d = (np.abs(src - cv2.medianBlur((src * 255).astype(np.uint8), 31) / 255).max(2) > 0.12) | (src.max(2) - src.min(2) > 0.25) | (src.min(2) > 0.55)
m[d] = 255; m = cv2.dilate(m, np.ones((9, 9), np.uint8))
for b in ELEMENTS.values():
    x0, y0, x1, y1 = b; m[y0:y1, x0:x1] = np.maximum(m[y0:y1, x0:x1], 255 * d[y0:y1, x0:x1])
small = cv2.resize((src * 255).astype(np.uint8), (w0 // 2, h0 // 2)); ms = cv2.resize(m, (w0 // 2, h0 // 2))
bg_orig = cv2.resize(cv2.inpaint(small, ms, 9, cv2.INPAINT_TELEA), (w0, h0), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255

# fundo 16:9: textura repetida em espelho + modulação suave
x0, y0, x1, y1 = CLEAN_PATCH; p = src[y0:y1, x0:x1]
tile = np.concatenate([np.concatenate([p, p[:, ::-1]], 1), np.concatenate([p[::-1], p[::-1, ::-1]], 1)], 0)
reps = (H // tile.shape[0] + 2, W // tile.shape[1] + 2)
canvas = np.tile(tile, (reps[0], reps[1], 1))[37:37 + H, 91:91 + W].copy()
rng = np.random.default_rng(2)
mod = cv2.GaussianBlur(rng.normal(0, 1, (H // 8, W // 8)).astype(np.float32), (0, 0), 6)
mod = cv2.resize(mod / (np.abs(mod).max() + 1e-6), (W, H))
canvas = np.clip(canvas * (1 + 0.25 * mod[..., None]), 0, 1)
canvas += particles(H, W, 90, (0.9, 0.9, 0.9), seed=9, glow=1) * 0.5

EXCLUDE = {'b_bl': [(150, 1500, 402, 1800)], 'b_br': [(1032, 1500, 1275, 1800)],
           'logos': [(175, 200, 222, 385), (1170, 200, 1243, 300)]}
WHITE = {'sponsors', 'date', 'twitch'}   # só branco: ignora pinceladas vermelhas por trás

def put(key, scale, **kw):
    b = ELEMENTS[key]
    keyer = (lambda r: whitekey(r, lo=0.26, hi=0.6, pure=True)) if key in WHITE else (lambda r, bb=b: diffkey(r, bg_orig[bb[1]:bb[3], bb[0]:bb[2]]))
    if key == 'b_tl':  # a caixa da pincelada branca apanha o topo vermelho do logo UP: tira só o vermelho
        def keyer(r, bb=b):
            col, a = diffkey(r, bg_orig[bb[1]:bb[3], bb[0]:bb[2]])
            red = (r[..., 0] - r[..., 1]) > 0.2
            red = cv2.dilate(red.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
            return col, a * ~red
    return place_item(canvas, src, b, scale, keyer=keyer, feather=6, exclude=EXCLUDE.get(key, ()), **kw)

s = 0.8  # pinceladas nos cantos/laterais
put('b_tl', s, x=0, y=0); put('b_tr', s, x=round(W - 400 * s), y=0)
put('b_l', s, x=0, y=360); put('b_r', s, x=round(W - 144 * s), y=380)
put('b_bl', s, x=0, y=round(H - 356 * s)); put('b_br', s, x=round(W - 408 * s), y=round(H - 304 * s))

put('logos', 0.78, cx=540, y=250)
put('finals', 1.05, cx=1390, y=150)
put('bar', 0.78, cx=1390, y=405)
put('date', 0.85, cx=1390, y=630)
put('twitch', 0.85, cx=1390, y=745)
put('sponsors', 0.8, cx=W // 2, y=H - 118)

os.makedirs('out', exist_ok=True)
save(canvas, f'out/{NAME}_16x9_FHD'); print('ok')
