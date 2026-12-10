"""Funções comuns para recompor artes verticais (4:5) em 16:9 FHD.

Convenção: imagens em float32 RGB 0..1. `sr` = original ampliado 2x (tools/upscale.py),
por isso uma caixa (x0,y0,x1,y1) em píxeis do original corresponde a sr[2*y0:2*y1, 2*x0:2*x1].
Escala `s` = píxeis do canvas por píxel do original; ao usar `sr` redimensiona por s/2
(normalmente < 1, ou seja reduz → fica nítido).
"""
import cv2, numpy as np
from PIL import Image

W, H = 1920, 1080

def load(path):
    return np.asarray(Image.open(path).convert('RGB')).astype(np.float32) / 255

def load_alpha(path):
    return np.asarray(Image.open(path))[..., 3].astype(np.float32) / 255

def rs(img, s):
    h, w = img.shape[:2]
    interp = cv2.INTER_AREA if s < 1 else cv2.INTER_LANCZOS4
    return cv2.resize(img, (round(w * s), round(h * s)), interpolation=interp)

def crop_sr(sr, box):
    x0, y0, x1, y1 = box
    return sr[y0*2:y1*2, x0*2:x1*2]

def paste(dst, src, a, x, y):
    """Alpha-blend src (h,w,3) com alpha a (h,w) em dst na posição (x,y); recorta às margens."""
    Hd, Wd = dst.shape[:2]; h, w = src.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(Wd, x + w), min(Hd, y + h)
    if x1 <= x0 or y1 <= y0: return
    s = src[y0-y:y1-y, x0-x:x1-x]; al = a[y0-y:y1-y, x0-x:x1-x, None]
    dst[y0:y1, x0:x1] = dst[y0:y1, x0:x1] * (1 - al) + s * al

def shadow(dst, a, x, y, blur=6, op=0.75, dy=3):
    paste(dst, np.zeros(a.shape + (3,), np.float32), cv2.GaussianBlur(a, (0, 0), blur) * op, x, y + dy)

def keyed(region, lo=0.10, hi=0.45, med=41):
    """Extrai texto/logo claro sobre fundo escuro mantendo as cores originais (ex.: dourado).
    Estima o fundo com median blur; alpha = diferença de brilho; cor = 'unpremultiply'.
    Texto dourado com gradiente: baixa lo/hi (0.04/0.26) e sobe med (61-81).
    Cuidado com a caixa: se apanhar a borda de uma camisola/foto, aparece uma linha."""
    u8 = (region * 255).astype(np.uint8)
    bgc = cv2.medianBlur(u8, med).astype(np.float32) / 255
    a = np.clip((region.max(2) - bgc.max(2) - lo) / (hi - lo), 0, 1)
    a = cv2.GaussianBlur(a, (0, 0), 0.6)
    col = np.clip((region - bgc * (1 - a[..., None])) / np.maximum(a[..., None], 1e-3), 0, 1)
    col = np.where(a[..., None] > 0.02, col, region)
    return col, a

def luma_key_flat(region, color=None, lo=95, hi=205):
    """Texto claro de cor única (ex.: creme) sobre fundo escuro: alpha por luminância,
    recolorido com a cor média do texto. Mais limpo que keyed() quando o texto é liso."""
    L = cv2.cvtColor((region * 255).astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
    a = np.clip((L - lo) / (hi - lo), 0, 1)
    if color is None:
        color = np.median(region[L > 215], axis=0) if (L > 215).sum() > 20 else np.array([.95, .88, .74])
    return np.ones_like(region) * color, a

def place_centered(dst, item, scale, cx, y, with_shadow=True):
    """Coloca (cor, alpha) já em resolução sr, escalado por scale/2, centrado em cx. Devolve y final."""
    col, a = item
    col = rs(col, scale / 2); a = np.clip(rs(a, scale / 2), 0, 1)
    x = round(cx - col.shape[1] / 2)
    if with_shadow: shadow(dst, a, x, y)
    paste(dst, col, a, x, y)
    return y + col.shape[0]

def find_text_rows(gray_u8, y0, y1, x0, x1, th=140):
    """Lista blocos de texto (y_ini, y_fim, x_min, x_max) numa zona — para achar as caixas rapidamente."""
    r = gray_u8[y0:y1, x0:x1] > th; on = r.any(1); segs = []; s = None
    for i, v in enumerate(list(on) + [False]):
        if v and s is None: s = i
        if not v and s is not None:
            xs = np.where(r[s:i].any(0))[0]; segs.append((y0 + s, y0 + i, x0 + xs.min(), x0 + xs.max())); s = None
    return segs

def save(canvas, base):
    out = (np.clip(canvas, 0, 1) * 255 + 0.5).astype(np.uint8)
    Image.fromarray(out).save(base + '.png', optimize=True)
    Image.fromarray(out).save(base + '.jpg', quality=97, subsampling=0)
