"""V9j: formação (0-9 s) mais nítida e realista.
Base: baixa frequência do v8 (luz volumétrica sem o 'esborratado' da IA), pretos mais fundos.
Poeira: partículas procedimentais (C, libdust.so) em órbita kepleriana no plano do disco medido no v8,
        brilho modulado pela densidade do v8 (segue o aparecimento e o colapso).
Núcleo: perfil de estrela (centro branco quente + halos). Fundo: estrelas nítidas."""
import numpy as np, cv2, json, ctypes, math
W, H = 3840, 2160
DW, DH = 480, 270
def sst(a, b, x):
    x = min(max((x - a) / (b - a), 0.0), 1.0); return x * x * (3 - 2 * x)

_lib = ctypes.CDLL('/root/form/libdust.so')
_fp = ctypes.POINTER(ctypes.c_float)
_lib.render.argtypes = [_fp, ctypes.c_int, ctypes.c_int, _fp, ctypes.c_int, _fp, _fp, _fp, ctypes.c_int, ctypes.c_int]
def _p(a): return a.ctypes.data_as(_fp)

# ---- geometria do disco (medida no v8, suavizada)
_D = json.load(open('/root/form/disk.json'))
_fr = np.array([d['f'] for d in _D[20:226]], float)
def _fit(key, deg=3):
    y = np.array([d[key] for d in _D[20:226]], float); return np.polyfit(_fr, y, deg)
_PF = {k: _fit(k) for k in ('cx', 'cy', 'a', 'b', 'ang')}
def geom(f):
    ff = min(max(f, 20), 225)
    g = {k: float(np.polyval(p, ff)) for k, p in _PF.items()}
    return g

# ---- partículas (fixas, semente fixa)
_rng = np.random.default_rng(7)
def _make(n, rscale, bmu, bsig, smin, smax):
    r = _rng.gamma(2.0, rscale, n); r = r[r < 1.35]
    m = len(r)
    P = np.zeros((m, 6), np.float32)
    P[:, 0] = r
    P[:, 1] = _rng.uniform(0, 2 * np.pi, m)
    P[:, 2] = _rng.normal(0, 1, m) * (0.03 + 0.06 * r)
    P[:, 3] = np.exp(_rng.normal(bmu, bsig, m))
    P[:, 4] = _rng.uniform(smin, smax, m)
    P[:, 5] = _rng.uniform(-1, 1, m)
    return P
PART = np.ascontiguousarray(np.vstack([_make(480000, 0.30, math.log(8), 0.6, 0.55, 0.85),     # pó fino
                                       _make(30000, 0.32, math.log(36), 0.7, 0.8, 1.25),       # grãos brilhantes
                                       _make(1500, 0.30, math.log(140), 0.5, 1.1, 1.6)]))      # 'faíscas'
_n = 260000                                                                                  # anéis exteriores
_O = np.zeros((_n, 6), np.float32)
_O[:, 0] = np.sqrt(_rng.uniform(0.55 ** 2, 2.7 ** 2, _n)); _O[:, 1] = _rng.uniform(0, 2 * np.pi, _n)
_O[:, 2] = _rng.normal(0, 1, _n) * 0.05 * _O[:, 0]; _O[:, 3] = np.exp(_rng.normal(math.log(22), 0.7, _n))
_O[:, 4] = _rng.uniform(0.55, 0.95, _n); _O[:, 5] = _rng.uniform(-1, 1, _n)
_O = _O[_O[:, 0] < 2.6]
PART = np.ascontiguousarray(np.vstack([PART, _O]))

# ---- mapas de densidade / cor do v8 (480x270)
_SM = np.load('/root/form/small.npy')          # uint8 (poupa memória)
_EN = np.load('/root/form/energy.npy')
def maps(f):
    c = cv2.GaussianBlur(_SM[min(f, len(_SM) - 1)].astype(np.float32), (0, 0), 3)
    L = c.mean(2)
    e = _EN[min(f, len(_EN) - 1)].astype(np.float32)
    dens = np.maximum(np.clip((e - 0.8) / 4.5, 0, 1), 0.5 * np.clip((L - 3) / 40, 0, 1)) ** 0.7
    chrom = c / (L[..., None] + 4)
    return np.ascontiguousarray(dens, np.float32), np.ascontiguousarray(chrom, np.float32)

W0 = 1.05 / 30           # rad/frame a r=0.47 (medido: ~60°/s)
def dust(f):
    g = geom(f); t = float(f)
    S = 1.0 - 0.65 * sst(7.2, 8.4, f / 30)                    # colapso final
    par = np.array([g['cx'], g['cy'], g['a'] * 1.1, g['b'] * 1.1, math.radians(g['ang']), t, W0, S, g['b'] * 1.1], np.float32)
    dens, chrom = maps(f)
    img = np.zeros((H, W, 3), np.float32)
    _lib.render(_p(img), W, H, _p(PART), len(PART), _p(par), _p(dens), _p(chrom), DW, DH)
    return img

# ---- estrelas de fundo
_rs = np.random.default_rng(11)
NS = 1800
_SX = _rs.uniform(0, W, NS); _SY = _rs.uniform(0, H, NS)
_SB = np.exp(_rs.normal(math.log(25), 0.9, NS)).clip(0, 400)
_ST = _rs.uniform(0, 1, NS)
_SC = np.stack([np.ones(NS), _rs.uniform(0.85, 1, NS), _rs.uniform(0.7, 1.1, NS)], 1)   # BGR
def stars(f):
    """estrelas em meia resolução, 1 canal"""
    img = np.zeros((H // 2, W // 2), np.float32)
    tw = 1 + 0.15 * np.sin(f * 0.21 + _ST * 40)
    np.add.at(img, ((_SY / 2).astype(int), (_SX / 2).astype(int)), _SB * tw)
    return cv2.GaussianBlur(img, (0, 0), 0.6) * 3.2

# ---- núcleo tipo estrela
_YY, _XX = np.mgrid[0:H // 2, 0:W // 2].astype(np.float32)
def star_core(f, cx=1852, cy=878):
    """núcleo em meia resolução, 3 canais (ou None)"""
    t = f / 30
    a = sst(0.3, 3.0, t) * (1 - sst(8.0, 8.6, t))            # V9k: acende devagar, ao ritmo da poeira
    if a <= 0: return None
    r = np.hypot(_XX - cx / 2, _YY - cy / 2) * 2
    br = a * (0.85 + 0.15 * math.sin(t * 5.1))
    wh = sst(1.5, 4.0, t)                                     # V9k: começa laranja, fica branco-quente aos 1,5-4 s
    cc = np.array([0.30, 0.62, 1.0], np.float32) * (1 - wh) + np.array([0.95, 1.0, 1.0], np.float32) * wh
    w = (np.exp(-r / 7) * 230 * (0.55 + 0.45 * wh) + np.exp(-r / 28) * 70)[..., None] * cc
    y = (np.exp(-r / 110) * 28)[..., None] * np.array([0.25, 0.65, 1.0], np.float32)
    return ((w + y) * br).astype(np.float32)

def enhance(f, t, V):
    """V: float32 4K (é alterado no lugar e devolvido)"""
    if t >= 10.2: return V
    k = 1.0 - sst(9.2, 10.1, t)                                # sai sob o logo / clarão
    Vh = cv2.resize(V, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
    Vloh = cv2.GaussianBlur(Vh, (0, 0), 4); del Vh
    baseh = np.clip(Vloh - 4, 0, None); baseh *= baseh / (baseh + 16) * 1.15   # pretos mais fundos
    # máscara do disco (meia resolução): só aí se tira o 'esborratado'
    g = geom(f); A = g['a'] * 1.1; B = g['b'] * 1.1; an = math.radians(g['ang'])
    xq = (_XX * 2 - g['cx']); yq = (_YY * 2 - g['cy'])
    u = math.cos(an) * xq + math.sin(an) * yq; v = -math.sin(an) * xq + math.cos(an) * yq
    q = np.sqrt((u / A) ** 2 + (v / B) ** 2); del xq, yq, u, v
    e = np.clip((q - 0.8) / 0.5, 0, 1)
    mh = ((1 - e) * 0.88 + e * 0.45) * (1 - sst(7.3, 7.9, t)); del q, e
    dsc = (0.35 + 0.65 * mh / 0.88) * k * (1 - sst(8.1, 8.5, t))   # escala da poeira (some quando o planeta se forma)
    mh = (mh * k).astype(np.float32)
    # extra (meia res): estrelas + núcleo, somados no fim
    ex = (stars(f) * k)[..., None] * np.array([0.95, 0.97, 1.0], np.float32)
    sc = star_core(f)
    if sc is not None: ex += sc * k
    # V += m * (base + 0.12*(V - Vlo) - V)   — feito no lugar, 4K
    Vlo = cv2.resize(Vloh, (W, H)); del Vloh
    d = V - Vlo; d *= 0.12; d += cv2.resize(baseh, (W, H)); del Vlo, baseh
    d -= V; d *= cv2.resize(mh, (W, H))[..., None]; V += d; del d
    img = dust(f); img *= cv2.resize(dsc.astype(np.float32), (W, H))[..., None]; V += img; del img
    V += cv2.resize(ex, (W, H))
    # V9k: o núcleo do v8 acende de repente em branco ao ~1 s -> amortecer e tingir de laranja até ~4 s
    wh = sst(1.5, 4.0, t); lit = sst(0.3, 3.0, t)
    if wh < 1 and t < 8.0:
        cx, cy, R = 1852, 878, 420
        y0, y1, x0, x1 = cy - R, cy + R, cx - R, cx + R
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        cm = np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * 150.0 ** 2)))[..., None]
        P = V[y0:y1, x0:x1]
        lum = P.mean(2, keepdims=True)
        orange = lum * np.array([0.32, 0.66, 1.15], np.float32) * (0.55 + 0.45 * lit)
        f_ = cm * (1 - wh) * 0.85
        V[y0:y1, x0:x1] = P * (1 - f_) + orange * f_
    return V
