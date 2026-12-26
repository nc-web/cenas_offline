"""Template "Apresentação da equipa" (896x1120, vários jogadores lado a lado a ocupar a largura toda,
logo + título em cima, nome do jogo em baixo) → 16:9 FHD.  Ex.: MLBB (5 jogadoras), Call of Duty (4).

Layout 16:9: equipa à direita (encostada à margem direita, em baixo), coluna à esquerda com logo,
"APRESENTAÇÃO" / "DA EQUIPA" em duas linhas, etiqueta/linhas e o logo/nome do jogo.
O jogador cortado pela margem esquerda do poster tem o braço desvanecido (fade_px).
Fundo = poster sem pessoas/texto (inpaint) em cover, desfocado e escurecido.
Usa o SR 2x (<nome>_sr2.png) se existir — com 896 px de largura a equipa é ampliada ~1.3x.

Uso: python3 exemplos/equipa_16x9.py mlbb cod   (na pasta com <nome>.png e <nome>_cut.png)
"""
import sys, os, cv2, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'tools'))
from compose_lib import *

SPECS = {
 'mlbb': dict(
    team=(0, 305, 896, 952), team_scale=1.29, team_bottom=0, fade_px=45, team_extra=[],
    bg_y0=744, col_cx=390,
    col=[((270, 20, 625, 172), 1.10, 'logo', 12),
         ((100, 176, 515, 265), 1.22, 'white', 6),
         ((518, 175, 805, 265), 1.22, 'red', 26),
         ((230, 270, 655, 310), 1.10, 'tag', 46),
         ((105, 945, 790, 1115), 0.78, 'rect', 0)]),
 'cod': dict(
    team=(0, 360, 896, 912), team_scale=1.25, team_bottom=0, fade_px=40,
    team_extra=[((40, 815, 860, 905), 'names')],            # nomes por baixo dos jogadores
    bg_y0=0, col_cx=400, exclude={(205, 300, 690, 348): [(600, 300, 636, 317)]},   # cedilha do título de cima
    col=[((285, 35, 615, 200), 1.05, 'logo', 26),
         ((165, 205, 760, 300), 1.08, 'white', 4),
         ((205, 300, 690, 348), 1.08, 'red', 70),
         ((225, 940, 670, 1040), 1.00, 'white', 0)]),
}

def keyer_for(kind):
    return {'rembg': rembgkey,
            'white': lambda r: whitekey(r, lo=0.42, hi=0.75),
            'red': lambda r: (r, np.maximum(brightkey(r, lo=0.5, hi=0.75, close=0, grow=2)[1], whitekey(r, lo=0.4, hi=0.7)[1])),
            'outline': lambda r: (r, cv2.morphologyEx(whitekey(r, lo=0.25, hi=0.55)[1], cv2.MORPH_CLOSE,
                                  cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25)))),   # enche o interior das letras
            'rect': lambda r: (r, np.ones(r.shape[:2], np.float32)),   # bloco inteiro (usar com feather largo)
            'logo': lambda r: (r, rembgkey(r)[1] * np.clip((r.max(2) - 0.3) / 0.15, 0, 1)),  # sem o halo escuro
            'tag': lambda r: (r, np.maximum(cv2.GaussianBlur(cv2.fillPoly(np.zeros(r.shape[:2], np.float32),
                                  [np.array([(230, 10), (650, 10), (620, 70), (215, 70)], np.int32)], 1.0), (0, 0), 1),
                                  whitekey(r, lo=0.3, hi=0.6)[1])),
            'names': lambda r: (r, np.maximum(whitekey(r, lo=0.45, hi=0.8)[1], brightkey(r, lo=0.6, hi=0.8, close=0, grow=0)[1]))}[kind]

def build(name):
    S = SPECS[name]; src = load(f'{name}.png'); h0, w0 = src.shape[:2]
    srp = f'{name}_sr2.png'
    sr = load(srp) if os.path.exists(srp) else cv2.resize(src, (w0 * 2, h0 * 2), interpolation=cv2.INTER_LANCZOS4)
    cut = np.clip((load_alpha(f'{name}_cut.png') - 0.15) / 0.6, 0, 1)   # tira névoa de baixa opacidade
    boxes = [c[0] for c in S['col']]

    # fundo: poster sem equipa nem texto
    m = (cut > 0.2).astype(np.uint8) * 255
    for x0, y0, x1, y1 in boxes: m[y0:y1, x0:x1] = 255
    m = cv2.dilate(m, np.ones((15, 15), np.uint8))
    u8 = (src * 255).astype(np.uint8)
    bgo = cv2.inpaint(u8, m, 9, cv2.INPAINT_TELEA).astype(np.float32) / 255
    big = cv2.resize(bgo, (W, round(h0 * W / w0)), interpolation=cv2.INTER_CUBIC)
    canvas = cv2.GaussianBlur(big[S['bg_y0']:S['bg_y0'] + H], (0, 0), 4) * 0.55
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    canvas *= np.clip(0.55 + xx / W * 0.6, 0, 1)[..., None]          # esquerda mais escura p/ o texto
    v = np.sqrt(((xx - W / 2) / (W * .75)) ** 2 + ((yy - H / 2) / (H * .75)) ** 2)
    canvas *= (1 - np.clip(v - .45, 0, 1) * .8)[..., None]

    # equipa
    x0, y0, x1, y1 = S['team']; s = S['team_scale']
    a = cut[y0:y1, x0:x1].copy()
    for (bx0, by0, bx1, by1), kind in S['team_extra']:
        _, a2 = keyer_for(kind)(src[by0:by1, bx0:bx1])
        sl = (slice(by0 - y0, by1 - y0), slice(bx0 - x0, bx1 - x0)); a[sl] = np.maximum(a[sl], a2)
    a *= np.clip(np.arange(x1 - x0)[None, :] / S['fade_px'], 0, 1)    # braço cortado pela margem
    a *= np.clip((np.arange(y1 - y0)[::-1][:, None]) / 12, 0, 1)
    col = rs(sr[y0 * 2:y1 * 2, x0 * 2:x1 * 2], s / 2); a = np.clip(cv2.resize(a, (col.shape[1], col.shape[0])), 0, 1)
    tx, ty = W - col.shape[1], H - col.shape[0] - S['team_bottom']
    shadow(canvas, a, tx, ty, blur=20, op=0.55, dy=0)
    paste(canvas, col, a, tx, ty)

    # coluna esquerda (empilhada e centrada na vertical)
    tot = sum(round((b[3] - b[1]) * sc) + gap for b, sc, _, gap in S['col'])
    y = (H - tot) // 2
    for b, sc, kind, gap in S['col']:
        bb = tuple(v * 2 for v in b)
        ex = [tuple(v * 2 for v in e) for e in S.get('exclude', {}).get(b, [])]
        _, _, _, nh = place_item(canvas, sr, bb, sc / 2, cx=S['col_cx'], y=y, keyer=keyer_for(kind), feather=130 if kind == 'rect' else 4, exclude=ex)
        y += nh + gap
    return canvas

if __name__ == '__main__':
    for n in sys.argv[1:]:
        save(build(n), f'out/{n}_16x9_FHD'); print('ok', n)
