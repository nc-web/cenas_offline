"""Layered Grow uP Universe scene at 4K: planet (spins LEFT), orbit light streaks, logo, text, cinema grade."""
import numpy as np, cv2, math
W, H = 3840, 2160
X = '/root/x/'
LUT = np.load(X + 'lut.npy'); PT = np.load(X + 'prof_tab.npy')
up = lambda a: cv2.resize(a, (W, H), interpolation=cv2.INTER_CUBIC)
PC, PR = (934.0 * 2, 440.0 * 2), 340.0 * 2
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
nx = (XX - PC[0]) / PR; ny = (YY - PC[1]) / PR; rr = nx * nx + ny * ny; R = np.sqrt(rr); nz = np.sqrt(np.clip(1 - rr, 0, 1))
PROF4 = PT[np.clip((R * 100).astype(int), 0, 99)]
DM = np.clip((0.995 - R) / 0.012, 0, 1)
# hi-res albedo from the AI-upscaled planet (2800x2800 for the 1080p crop 584..1284 x 90..790)
_p = cv2.imread('/root/y/planet_out.png').astype(np.float32).mean(2)
_yy, _xx = np.mgrid[0:2800, 0:2800].astype(np.float32)
_r = np.sqrt(((_xx / 4 + 584) - 934) ** 2 + ((_yy / 4 + 90) - 440) ** 2) / 340
ALBH = (_p / PT[np.clip((_r * 100).astype(int), 0, 99)]).astype(np.float32)
_in = _r < 0.985
_m = cv2.dilate((~_in).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
ALBH[~_in] = 0; ALBH = cv2.inpaint(np.clip(ALBH / ALBH[_in].max() * 255, 0, 255).astype(np.uint8), _m.astype(np.uint8), 5, cv2.INPAINT_TELEA).astype(np.float32) / 255 * ALBH[_in].max() if False else ALBH
ALBH = np.where(_in, ALBH, np.float32(np.median(ALBH[_in])))
# remove what is not surface (ring lines and flare glow baked into the picture): fill from the same radius 90 deg away
cx, cy = (934 - 584) * 4, (440 - 90) * 4
def _rot(img, deg):
    return cv2.warpAffine(img, cv2.getRotationMatrix2D((cx, cy), deg, 1.0), (2800, 2800), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
lines = np.zeros((2800, 2800), np.uint8)
cv2.line(lines, (230, 2166), (1110, 2150), 1, 70)          # ring line (lower left)
cv2.line(lines, (2060, 2030), (2680, 1960), 1, 70)         # ring line (lower right)
lines = cv2.GaussianBlur(lines.astype(np.float32), (0, 0), 14)
lines = np.clip(lines * 1.6, 0, 1)
fz = np.zeros((2800, 2800), np.float32)
for (fx, fy, fr) in ((938, 92, 175), (935, 796, 200)):
    fz = np.maximum(fz, np.clip(1.25 - np.hypot(_xx / 4 + 584 - fx, _yy / 4 + 90 - fy) / fr, 0, 1))
fz = fz * _in; lines = lines * _in
src = np.where(_yy > cy, _rot(ALBH, 90), _rot(ALBH, -90))
ALBH = ALBH * (1 - fz) + src * fz
ALBH = ALBH * (1 - lines) + _rot(ALBH, 180) * lines
M = np.maximum(fz, lines)
np.save('/root/y/fixmask.npy', M)
ALBH = cv2.GaussianBlur(ALBH, (0, 0), 0.8)
TILT = math.radians(12)
SPIN_SIGN = -1.0         # +phi moved the surface right; -1 = spins LEFT
def _sample(phi):
    c, s_ = math.cos(TILT), math.sin(TILT)
    x1 = nx * c + ny * s_; y1 = -nx * s_ + ny * c; z1 = nz
    cp, sp_ = math.cos(-phi), math.sin(-phi)
    x2 = x1 * cp + z1 * sp_; z2 = -x1 * sp_ + z1 * cp
    x3 = x2 * c - y1 * s_; y3 = x2 * s_ + y1 * c
    mx = ((934.0 + x3 * 340.0) - 584) * 4; my = ((440.0 + y3 * 340.0) - 90) * 4
    return cv2.remap(ALBH, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT), z2
CMAT = None
def planet(phi, raw=False):
    phi = phi if raw else SPIN_SIGN * phi
    alb, z = _sample(phi)
    w = np.clip((0.42 - z) / 0.3, 0, 1)
    if w.max() > 0:
        alt, _ = _sample(phi - 1.15); alb = alb * (1 - w) + alt * w
    l = np.clip(alb * PROF4, 0, 255)
    i0 = np.floor(l).astype(np.int32); i1 = np.minimum(i0 + 1, 255); f = (l - i0)[..., None]
    out = LUT[i0] * (1 - f) + LUT[i1] * f
    if CMAT is not None and not raw:
        out = out.reshape(-1, 3) @ CMAT[:3] + CMAT[3]; out = out.reshape(H, W, 3)
    return out

# ---------------- scene layers
PLATE = cv2.imread('/root/y/plate361.png').astype(np.float32)
_src = cv2.imread(X + 'logo4x.png', cv2.IMREAD_UNCHANGED)
_lw = 2126; _lh = int(round(_src.shape[0] * _lw / _src.shape[1]))
A4 = np.zeros((H, W), np.float32)
A4[280:280 + _lh, 850:850 + _lw] = cv2.resize(_src[..., 3], (_lw, _lh), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
FLARE = up(np.load(X + 'flare.npy')); GLOW = up(np.load(X + 'glow.npy'))
RB = cv2.GaussianBlur(up(np.load(X + 'ringband.npy').astype(np.float32)), (0, 0), 3)
RC4, RA4, RB4, RT = (1850.0, 850.0), 1740.0, 430.0, math.radians(-3.5)
# orbits: (scale, b-ratio, comets[(phase, k)])  k = turns per loop period
ORBITS = [(0.66, 1.00, [(0.3, 5), (3.4, 5)]), (0.78, 1.00, [(1.2, 4), (4.3, 4)]),
          (0.90, 1.00, [(2.0, 3), (5.1, 3)]), (1.00, 1.02, [(0.7, 2), (3.9, 2)])]
def _ell(s, b, th):
    u = np.cos(th) * RA4 * s; v = np.sin(th) * RB4 * s * b
    return RC4[0] + u * math.cos(RT) - v * math.sin(RT), RC4[1] + u * math.sin(RT) + v * math.cos(RT)
def comets(t, period, amp=1.0, orbits=ORBITS):
    """light streaks travelling along the ring orbits. Front half moves LEFT (same way as the planet surface)."""
    q = 2                                                    # draw at half res, upsample
    fc = np.zeros((H // q, W // q), np.float32); fb = np.zeros_like(fc)    # front / back
    gc = np.zeros_like(fc); gb = np.zeros_like(fc)
    for s, b, cs in orbits:
        for ph, k in cs:
            head = ph + 2 * math.pi * k * t / period
            L = 0.9 + 0.25 * s                                  # tail length (rad)
            th = head - np.linspace(0, L, 140)
            x, y = _ell(s, b, th); x /= q; y /= q
            inten = (1 - np.linspace(0, 1, 140)) ** 1.6
            for i in range(139):
                back = math.sin(th[i]) < 0
                a = float(inten[i] * amp)
                p0 = (int(x[i] * 16), int(y[i] * 16)); p1 = (int(x[i + 1] * 16), int(y[i + 1] * 16))
                cv2.line(fb if back else fc, p0, p1, a, 2 if i < 25 else 1, cv2.LINE_AA, 4)
                cv2.line(gb if back else gc, p0, p1, a, 9, cv2.LINE_AA, 4)
    up2 = lambda a: cv2.resize(a, (W, H), interpolation=cv2.INTER_LINEAR)
    occ = 1 - np.clip((1.02 - R) / 0.03, 0, 1)                # behind the planet disk -> hidden
    core = up2(fc) + up2(fb) * occ
    glow = up2(cv2.GaussianBlur(gc, (0, 0), 7) * 1.4 + cv2.GaussianBlur(gc, (0, 0), 22) * 0.8) + \
           up2(cv2.GaussianBlur(gb, (0, 0), 7) * 1.4 + cv2.GaussianBlur(gb, (0, 0), 22) * 0.8) * occ
    return core[..., None] * np.array([235, 245, 255], np.float32) * 1.5 + glow[..., None] * np.array([40, 110, 255], np.float32) * 1.2
def compose(base, phi, t, period, ck=1.0, pk=1.0):
    P = planet(phi) + FLARE + GLOW
    op = cv2.morphologyEx(base, cv2.MORPH_OPEN, np.ones((31, 1), np.uint8))
    P = P + np.clip(base - op, 0, None) * RB[..., None]           # ring line in front of the planet
    m = (DM * pk)[..., None]
    fr = base * (1 - m) + P * m
    if ck > 0: fr = fr + comets(t, period, ck)
    a = A4[..., None]
    return fr * (1 - a) + base * a                                # logo on top, untouched

def _fit():
    global CMAT
    import os
    if os.path.exists('/root/y/cmat.npy'): CMAT = np.load('/root/y/cmat.npy'); return
    src = planet(0.08, raw=True)
    m = (DM > 0.99) & (A4 < 0.01) & (RB < 0.05) & (R < 0.9)
    lin = cv2.GaussianBlur(src, (0, 0), 6)[m]; tgt = cv2.GaussianBlur(PLATE, (0, 0), 6)[m]
    sel = np.random.default_rng(0).choice(len(lin), min(len(lin), 200000), replace=False)
    Xm = np.hstack([lin[sel], np.ones((len(sel), 1), np.float32)])
    coef, *_ = np.linalg.lstsq(Xm, tgt[sel], rcond=None)
    CMAT = coef.astype(np.float32); np.save('/root/y/cmat.npy', CMAT)
_fit()

# ---------------- cinema grade (no grain)
_vy, _vx = np.mgrid[0:H, 0:W].astype(np.float32)
_vr = np.sqrt(((_vx - W / 2) / (W / 2)) ** 2 + ((_vy - H / 2) / (H / 2)) ** 2) / math.sqrt(2)
VIGN = (1 - 0.50 * np.clip(_vr, 0, 1) ** 2.4).astype(np.float32)[..., None]
def grade(img, vign=True):
    x = np.clip(img, 0, None) / 255.0 * 0.95
    lum = x @ np.array([0.114, 0.587, 0.299], np.float32)
    x = lum[..., None] + (x - lum[..., None]) * 0.80                      # tamer saturation
    xc = np.clip(x, 0, 1); x = x * 0.72 + xc * xc * (3 - 2 * xc) * 0.28    # filmic S-curve
    x = np.clip((x - 0.018) / 0.982, 0, None)                              # deep blacks
    sh = (1 - np.clip(lum, 0, 1)) ** 3; hi = np.clip(lum, 0, 1) ** 2
    x[..., 0] += 0.030 * sh; x[..., 1] += 0.010 * sh                       # cool shadows
    x[..., 2] += 0.018 * hi; x[..., 0] -= 0.012 * hi                       # warm highlights
    x = np.where(x > 0.80, 0.80 + 0.20 * np.tanh((x - 0.80) / 0.20), x)    # soft highlight roll-off
    b = cv2.resize(np.clip(lum - 0.72, 0, None) / 0.28, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    b = cv2.resize(cv2.GaussianBlur(b, (0, 0), 10), (W, H), interpolation=cv2.INTER_LINEAR)
    x = x + b[..., None] * np.array([0.02, 0.05, 0.11], np.float32)        # gentle halation
    if vign: x = x * VIGN
    return np.clip(x * 255, 0, 255)

# ---------------- text matte (GROW UP / UNIVERSE / slogan) for the transparent version
def text_matte():
    T = PLATE
    V = T.max(2).astype(np.uint8)
    op = cv2.morphologyEx(V, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (61, 61)))
    m = np.clip((V.astype(np.float32) - op - 18) / 50, 0, 1)
    m[:1745] = 0; m[:, :1240] = 0; m[:, 2520:] = 0; m[2140:] = 0
    Bc, Gc, Rc = T[..., 0], T[..., 1], T[..., 2]
    silver = np.clip((T.max(2) - 120) / 40, 0, 1) * np.clip((18 - (Bc - Rc)) / 12, 0, 1) * np.clip((70 - (T.max(2) - T.min(2))) / 30, 0, 1)
    red = np.clip((Rc - 170) / 30, 0, 1) * np.clip((Rc - Gc - 90) / 30, 0, 1)
    gate = cv2.GaussianBlur(np.maximum(silver, red), (0, 0), 1.2)
    gate = cv2.dilate(gate, np.ones((5, 5), np.uint8))
    m = m * np.clip(gate * 1.3, 0, 1)
    n, lab, st, _ = cv2.connectedComponentsWithStats((m > 0.4).astype(np.uint8), 8)
    keep = np.zeros(n, bool)
    for i in range(1, n):
        x, y, w, h, a = st[i]
        keep[i] = ((a > 150 and h > 18) or (a > 40 and h > 14 and y > 2050)) and not (y < 1790 and h < 100) and y < 2135
    K = cv2.dilate(keep[lab].astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool)
    return m * K
