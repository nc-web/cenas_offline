"""Grow uP logo sting with a transparent background (ProRes 4444 + alpha) for overlaying on any video."""
import cv2, numpy as np, math, subprocess as sp
W, H, FPS, DUR = 1920, 1080, 30, 5.0
src = cv2.imread('logo4x.png', cv2.IMREAD_UNCHANGED).astype(np.float32)
LW = 1063; LH = int(round(src.shape[0] * LW / src.shape[1]))
la = cv2.resize(src[..., 3:] / 255, (LW, LH), interpolation=cv2.INTER_AREA)[..., None]
lc = cv2.resize(src[..., :3] * (src[..., 3:] / 255), (LW, LH), interpolation=cv2.INTER_AREA)      # premultiplied
CX, CY = W / 2, H / 2
rng = np.random.default_rng(5)
def sst(a, b, x): t = min(max((x - a) / (b - a), 0), 1); return t * t * (3 - 2 * t)
def bolt(p0, p1, rs, depth=7, dev=0.25):
    pts = [np.array(p0, float), np.array(p1, float)]
    for _ in range(depth):
        new = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            m = (a + b) / 2; d = b - a; n = np.array([-d[1], d[0]]); L = np.linalg.norm(d)
            m = m + n / (L + 1e-6) * rs.normal(0, 1) * L * dev * 0.5
            new += [m, b]
        pts = new
    return np.array(pts, np.int32)
STARTS = [(-60, 120), (W + 60, 200), (300, -60), (W - 250, H + 60), (-60, H - 150), (W + 60, H - 300)]
def logo_layer(t):
    """premultiplied colour + alpha of the logo at time t."""
    C = np.zeros((H, W, 3), np.float32); A = np.zeros((H, W, 1), np.float32)
    if t < 0.75: return C, A
    k = sst(0.75, 1.3, t); s = 1.18 - 0.18 * (1 - (1 - k) ** 3)
    w, h = int(LW * s), int(LH * s)
    c = cv2.resize(lc, (w, h), interpolation=cv2.INTER_AREA); a = cv2.resize(la, (w, h), interpolation=cv2.INTER_AREA)
    if a.ndim == 2: a = a[..., None]
    x0, y0 = int(CX - w / 2), int(CY - h / 2)
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    C[ya:yb, xa:xb] = c[ya - y0:yb - y0, xa - x0:xb - x0]; A[ya:yb, xa:xb] = a[ya - y0:yb - y0, xa - x0:xb - x0]
    over = math.exp(-max(0, t - 0.78) / 0.18)                                  # white-hot right after the strike
    C = C * (1 - 0.8 * over) + np.array([255, 245, 240], np.float32) * A * 0.8 * over
    if 2.0 < t < 2.9:                                                         # light sweep across the logo
        q = (t - 2.0) / 0.9; YY, XX = np.mgrid[0:H, 0:W]
        band = np.exp(-(((XX + 0.5 * YY) - (300 + q * 1700)) / 45.0) ** 2)[..., None]
        C = C + band * A * np.array([200, 210, 255], np.float32) * 0.6 * math.sin(math.pi * q)
    return C, A
def frame(f):
    t = f / FPS
    glow = np.zeros((H, W), np.float32); core = np.zeros((H, W), np.float32)
    rs = np.random.default_rng(f // 2)                                        # bolts change every 2 frames
    if t < 0.8:
        k = sst(0.0, 0.75, t)
        for i, s0 in enumerate(STARTS):
            if t < i * 0.07: continue
            tip = np.array(s0, float) + (np.array([CX, CY]) - np.array(s0, float)) * min(1, k * 1.15)
            pts = bolt(s0, tip, rs)
            cv2.polylines(core, [pts], False, 1.0, 2, cv2.LINE_AA); cv2.polylines(glow, [pts], False, 1.0, 9, cv2.LINE_AA)
    if 0.8 <= t < 1.6:                                                        # arcs crawling on the logo edge
        for _ in range(3):
            a0 = rs.uniform(0, 2 * math.pi); p0 = (CX + math.cos(a0) * 520, CY + math.sin(a0) * 250)
            p1 = (CX + math.cos(a0 + 0.5) * 560, CY + math.sin(a0 + 0.5) * 290)
            pts = bolt(p0, p1, rs, 5, 0.4); amp = 1 - sst(0.8, 1.6, t)
            cv2.polylines(core, [pts], False, float(amp), 1, cv2.LINE_AA); cv2.polylines(glow, [pts], False, float(amp), 7, cv2.LINE_AA)
    g = cv2.GaussianBlur(glow, (0, 0), 10) * 1.6 + cv2.GaussianBlur(glow, (0, 0), 3)
    fl = math.exp(-abs(t - 0.78) / 0.07)                                      # strike flash
    YY, XX = np.mgrid[0:H, 0:W].astype(np.float32); d2 = (XX - CX) ** 2 + (YY - CY) ** 2
    flash = np.exp(-d2 / (2 * 260 ** 2)) * fl
    pulse = (0.55 + 0.15 * math.sin(t * 5)) * sst(0.75, 1.1, t)
    halo = np.exp(-d2 / (2 * 420 ** 2)) * 0 + 0
    # light layers (premultiplied, additive)
    Cl = core[..., None] * np.array([255, 240, 230], np.float32) + g[..., None] * np.array([40, 40, 255], np.float32) \
         + flash[..., None] * np.array([235, 235, 255], np.float32)
    Al = np.clip(core + g * 0.9 + flash, 0, 1)[..., None]
    C, A = logo_layer(t)
    gl = cv2.GaussianBlur(A[..., 0], (0, 0), 22)[..., None] * pulse           # red glow behind the logo
    Cg = gl * np.array([20, 25, 235], np.float32); Ag = gl * 0.85
    # back to front: glow, logo, light
    Cc = Cg * (1 - A) + C; Ac = Ag * (1 - A) + A
    Cc = Cc + Cl * (1 - Ac * 0.5); Ac = np.clip(Ac + Al * (1 - Ac), 0, 1)
    fade = 1 - sst(4.4, 5.0, t)
    Cc *= fade; Ac *= fade
    straight = np.where(Ac > 1e-4, Cc / np.maximum(Ac, 1e-4), 0)
    return np.dstack([np.clip(straight, 0, 255), Ac * 255]).astype(np.uint16) * 257, Cc
p = sp.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgra64le', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
              '-c:v', 'prores_ks', '-profile:v', '4', '-pix_fmt', 'yuva444p10le', '-alpha_bits', '16', '-vendor', 'apl0',
              '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', 'GrowUp_Logo_Sting_ALFA_ProRes4444.mov'], stdin=sp.PIPE)
pv = sp.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
               '-c:v', 'libx264', '-crf', '17', '-pix_fmt', 'yuv420p', 'sting_preview_black.mp4'], stdin=sp.PIPE)
for f in range(int(DUR * FPS)):
    rgba, Cc = frame(f)
    p.stdin.write(rgba.astype('<u2').tobytes()); pv.stdin.write(np.clip(Cc, 0, 255).astype(np.uint8).tobytes())
p.stdin.close(); pv.stdin.close(); p.wait(); pv.wait(); print('ok')
