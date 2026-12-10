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


# ---------------------------------------------------------------------------
# Posters com fundo preto/escuro (templates Taça de Portugal, Casa Pia, etc.)
# ---------------------------------------------------------------------------

def blackkey(region, hi=0.30, lo=0.0):
    """'Chave sobre preto': alpha = brilho/hi, cor = rgb/alpha. Colado sobre um fundo
    quase preto reconstrói o original exatamente — serve para QUALQUER recorte retangular
    de um poster de fundo preto (texto, logos, brilhos, partículas) sem halos."""
    a = np.clip((region.max(2) - lo) / (hi - lo), 0, 1)  # lo>0 descarta brilhos/partículas fracas
    # eps 0.2: em zonas quase pretas não amplifica o ruído/compressão (evita blocos cinzentos)
    col = np.clip(region / np.maximum(a[..., None], 0.2), 0, 1)
    return col, a

def diffkey(region, bg_region, lo=0.04, hi=0.22):
    """Matting por diferença contra o fundo do próprio poster com os elementos apagados
    (cv2.inpaint). Para fundos texturados não-pretos (ex.: grunge cinzento)."""
    d = np.abs(region - bg_region).max(2)
    a = np.clip((d - lo) / (hi - lo), 0, 1)
    col = np.clip((region - bg_region * (1 - a[..., None])) / np.maximum(a[..., None], 1e-3), 0, 1)
    return col, a

def soft_rect(h, w, rects, feather=30):
    """Máscara 0..1 (h,w) = união de retângulos (x0,y0,x1,y1) com bordas suaves."""
    m = np.zeros((h, w), np.float32)
    for x0, y0, x1, y1 in rects:
        cv2.rectangle(m, (int(x0), int(y0)), (int(x1), int(y1)), 1.0, -1)
    if feather: m = cv2.GaussianBlur(m, (0, 0), feather / 2)
    return np.clip(m, 0, 1)

def edge_feather(h, w, f=12):
    """Atenua as bordas de um recorte para não se verem cantos."""
    y = np.minimum(np.arange(h), np.arange(h)[::-1])[:, None]
    x = np.minimum(np.arange(w), np.arange(w)[::-1])[None, :]
    return np.clip(np.minimum(x, y) / f, 0, 1).astype(np.float32)

def place_item(dst, src, box, scale, cx=None, y=None, x=None, keyer=blackkey, sx=None, feather=12, exclude=(), **kw):
    """Recorta box (x0,y0,x1,y1) de src, aplica keyer, escala (sx = escala horizontal opcional)
    e cola centrado em cx (ou na esquerda x) com topo em y. Devolve (x, y, w, h) no canvas."""
    x0, y0, x1, y1 = box
    col, a = keyer(src[y0:y1, x0:x1], **kw)
    a = a * edge_feather(*a.shape, f=feather)
    for ex0, ey0, ex1, ey1 in exclude:  # zonas a apagar (coords do original), ex.: pedaço de outro elemento
        a[max(0, ey0 - y0):max(0, ey1 - y0), max(0, ex0 - x0):max(0, ex1 - x0)] = 0
    sx = sx or scale
    nw, nh = max(1, round((x1 - x0) * sx)), max(1, round((y1 - y0) * scale))
    interp = cv2.INTER_AREA if scale < 1 else cv2.INTER_LANCZOS4
    col = cv2.resize(col, (nw, nh), interpolation=interp); a = np.clip(cv2.resize(a, (nw, nh), interpolation=interp), 0, 1)
    if x is None: x = round(cx - nw / 2)
    paste(dst, col, a, x, y)
    return x, y, nw, nh

def particles(h, w, n, color, seed=1, glow=4):
    """Camada de partículas/brilhos (somar ao fundo)."""
    rng = np.random.default_rng(seed); sp = np.zeros((h, w), np.float32)
    for _ in range(n):
        r = int(rng.choice([1, 1, 1, 2, 2, 3])); a = float(rng.uniform(.3, 1))
        cv2.circle(sp, (int(rng.integers(0, w)), int(rng.integers(0, h))), r, a, -1, cv2.LINE_AA)
    sp = sp * 0.8 + cv2.GaussianBlur(sp, (0, 0), glow) * 2.5
    return np.clip(sp, 0, 1.5)[..., None] * np.array(color, np.float32)

def whitekey(region, lo=0.35, hi=0.75, pure=False):
    """Só elementos brancos/claros (logos de patrocinadores, texto branco): alpha pelo mínimo
    dos canais, por isso ignora vermelhos/cores saturadas do fundo."""
    a = np.clip((region.min(2) - lo) / (hi - lo), 0, 1)
    if pure:  # pinta tudo de branco (tira tons do fundo, ex.: logo ipdj sobre vermelho)
        return np.ones_like(region), a
    return np.clip(region, 0, 1), a

_RB = {}
def rembgkey(region, model='isnet-general-use', lo=0.3, hi=0.8):
    """Recorte por IA (rembg) de um elemento inteiro (logo, placa, painel, taça…) quando o fundo
    à volta é foto/ilustração e as outras chaves apanham retângulos de fundo."""
    from rembg import remove, new_session
    from PIL import Image as _I
    if model not in _RB: _RB[model] = new_session(model)
    u8 = (np.clip(region, 0, 1) * 255).astype(np.uint8)
    a = np.asarray(remove(_I.fromarray(u8), session=_RB[model]))[..., 3].astype(np.float32) / 255
    return region, np.clip((a - lo) / (hi - lo), 0, 1)

def brightkey(region, lo=0.5, hi=0.75, close=15, grow=3):
    """Elementos claros/saturados (texto dourado, vermelho vivo, louros) sobre fundo mais escuro
    (bokeh, sala): alpha pelo canal máximo; 'close' fecha buracos (texto escuro dentro de uma faixa
    dourada) e 'grow' alarga para trazer o contorno/sombra escura das letras."""
    a = np.clip((region.max(2) - lo) / (hi - lo), 0, 1)
    if close: a = cv2.morphologyEx(a, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (close, close)))
    if grow: a = np.maximum(a, cv2.dilate(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * grow + 1,) * 2)) * 0.9)
    return region, cv2.GaussianBlur(a, (0, 0), 1.0)

def goldkey(region, lo=0.40, hi=0.65, close=31):
    """Dourado/amarelo/branco (R e G altos) — ignora os vermelhos do fundo. 'close' preenche o texto
    escuro dentro de faixas douradas (ex.: pincelada "Parabéns campeão")."""
    a = np.clip((np.minimum(region[..., 0], region[..., 1]) - lo) / (hi - lo), 0, 1)
    if close: a = cv2.morphologyEx(a, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (close, close)))
    return region, cv2.GaussianBlur(a, (0, 0), 1.0)
