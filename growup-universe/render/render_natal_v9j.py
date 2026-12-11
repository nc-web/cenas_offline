"""Renders: intro v9 (4K), stream background loop (4K, 40 s), transparent watermark loop (1080p, 20 s)."""
import sys, math, subprocess as sp, numpy as np, cv2
sys.path.insert(0, '/root/core')
from nucleo_lib import nucleo
sys.path.insert(0, '/root/earth')
from earth_lib import earth
sys.path.insert(0, '/root/seam')
from seam_lib import seam
# V9j: a fonte é /root/form/v8_form.mp4 (formacao/make_src.py: costura + poeira/núcleo já aplicados)
sys.path.insert(0, '/root/txt')
import text_lib as TXT
from multiprocessing import Pool
MODE = sys.argv[1] if len(sys.argv) > 1 else ""
W, H, FPS = 3840, 2160, 30
TAU = 2 * math.pi
S = None
def init():
    global S
    import scene as _s; S = _s
def sst(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0); return t * t * (3 - 2 * t)

# ---------------- natal overlay
def natal(f, fr):
    if f < 268: return fr
    o = cv2.imread(f'/root/natal/ovf/ov_{f:03d}.png', cv2.IMREAD_UNCHANGED)
    n = cv2.resize(o[..., :3], (W, H), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
    n = np.clip(n + 0.45 * (n - cv2.GaussianBlur(n, (0, 0), 1.6)), 0, 255)
    a = cv2.resize(o[..., 3], (W, H), interpolation=cv2.INTER_LINEAR).astype(np.float32)[..., None] / 255
    out = fr * (1 - a) + n * a
    if f >= 355:                                        # frase dourada do Natal, subida como o resto do texto
        y0, y1, x0, x1 = 2060, 2160, 900, 2960
        b = n[y0:y1, x0:x1]
        gold = ((b[..., 2] + b[..., 1]) / 2 - b[..., 0])
        ga = np.clip((gold - 35) / 50, 0, 1) * np.clip((b[..., 2] - 90) / 60, 0, 1)
        ga = cv2.GaussianBlur(ga, (0, 0), 0.7)[..., None]
        dy = TXT.DY
        out[y0 - dy:y1 - dy, x0:x1] = out[y0 - dy:y1 - dy, x0:x1] * (1 - ga) + b * ga
    A = S.A4[..., None]
    return out * (1 - A) + fr * A

# ---------------- intro
W_INTRO = TAU / 18          # V9g: planeta roda bem visivel apos a explosao
def phi_intro(t):
    d = max(0.0, t - 9.0); return W_INTRO * (d - 0.3 * (1 - math.exp(-d / 0.3)))
_P0 = None
def spin_early(f, t, V):
    # V9h: planeta roda desde que fica formado (9,0 s); soma só a diferença da rotação ao vídeo original,
    # para manter o aparecimento do logo e o clarão
    global _P0
    if f < 270 or f >= 325: return V
    if _P0 is None: _P0 = S.planet(0.0)
    w = S.DM * (1 - S.A4 * sst(9.15, 10.4, t)) * sst(9.0, 9.15, t)
    lum = cv2.resize(cv2.GaussianBlur(cv2.resize(V.mean(2), (W // 4, H // 4)), (0, 0), 6), (W, H))
    w = w * np.clip((215 - lum) / 60, 0, 1)                    # clarão: a imagem satura, não somar a rotação
    return V + (S.planet(phi_intro(t)) - _P0) * w[..., None]
def job_intro(args):
    f, buf = args
    t = f / FPS
    V = spin_early(f, t, nucleo(f, np.frombuffer(buf, np.uint8).reshape(H, W, 3).astype(np.float32)))   # fonte: /root/form/v8_form.mp4 (costura + formação já aplicadas)
    if f < 313:
        return np.clip(TXT.apply(f, S.grade(natal(f, earth(f, V))), natal=True), 0, 255).astype(np.uint8).tobytes()
    kb = sst(11.95, 12.15, t)                                  # v8 frame -> clean static plate
    base = earth(f, V * (1 - kb) + S.PLATE * kb)
    fr = S.compose(base, phi_intro(t), t - 11.0, 40.0, ck=sst(11.4, 12.4, t), pk=sst(10.45, 10.8, t))
    if 13.6 < t < 14.6:                                        # light glint across the logo
        q = (t - 13.6) / 1.0; pos = 900 + q * 3400
        band = np.exp(-(((S.XX + 0.45 * S.YY) - pos) / 70.0) ** 2) * S.A4
        fr = fr + band[..., None] * np.array([210, 225, 255], np.float32) * 0.5 * math.sin(math.pi * q)
    return np.clip(TXT.apply(f, S.grade(natal(f, fr)), natal=True), 0, 255).astype(np.uint8).tobytes()

# ---------------- stream background (seamless 40 s loop)
P_STREAM = 40.0
def job_stream(f):
    t = f / FPS
    fr = S.compose(S.PLATE, TAU * t / P_STREAM, t, P_STREAM, ck=1.0, pk=1.0)
    return np.clip(TXT.apply(f, S.grade(fr), natal=True), 0, 255).astype(np.uint8).tobytes()

# ---------------- transparent watermark (seamless 20 s loop)
P_WM = 20.0
ORB_WM = [(0.66, 1.00, [(0.3, 3), (3.4, 3)]), (0.78, 1.00, [(1.2, 2), (4.3, 2)]),
          (0.90, 1.00, [(2.0, 2), (5.1, 2)]), (1.00, 1.02, [(0.7, 1), (3.9, 1)])]
def job_wm(f):
    t = f / FPS
    TM = np.load('/root/y/textm.npy')
    P = S.planet(TAU * t / P_WM) + S.GLOW + S.FLARE * (S.DM[..., None])
    A = S.DM.copy(); C = P * A[..., None]
    halo = np.exp(-np.clip(S.R - 0.99, 0, None) / 0.045) * (S.R > 0.97)
    L = S.comets(t, P_WM, 1.0, ORB_WM) + halo[..., None] * np.array([40, 110, 255], np.float32) * 0.85
    aL = np.clip(L.max(2) / 255.0, 0, 1)
    C = L + C * (1 - aL)[..., None]; A = aL + A * (1 - aL)
    for col, a in ((S.PLATE, TM), (S.PLATE, S.A4)):
        C = col * a[..., None] + C * (1 - a)[..., None]; A = a + A * (1 - a)
    straight = C / np.maximum(A, 1e-4)[..., None]
    g = S.grade(straight, vign=False)
    Cg = g * A[..., None]
    C2 = cv2.resize(Cg, (1920, 1080), interpolation=cv2.INTER_AREA); A2 = cv2.resize(A, (1920, 1080), interpolation=cv2.INTER_AREA)
    st = np.where(A2[..., None] > 1e-4, C2 / np.maximum(A2, 1e-4)[..., None], 0)
    rgba = np.dstack([np.clip(st, 0, 255), np.clip(A2, 0, 1) * 255])
    return (rgba * 257).astype('<u2').tobytes()

def enc(out, size, extra_in=None, vcodec=None):
    cmd = ['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', size, '-r', str(FPS), '-i', '-']
    if extra_in: cmd += ['-i', extra_in, '-map', '0:v', '-map', '1:a', '-c:a', 'aac', '-b:a', '320k', '-shortest']
    cmd += vcodec + ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', out]
    return sp.Popen(cmd, stdin=sp.PIPE)
H264 = ['-c:v', 'libx264', '-preset', 'slow', '-crf', '15', '-x264-params', 'aq-mode=3:rc-lookahead=15:threads=2', '-pix_fmt', 'yuv420p']

if __name__ == '__main__':
    init()
    class _P:
        map = staticmethod(lambda f, xs: [f(x) for x in xs])
    pool = _P()
    if MODE == 'intro':
        rd = sp.Popen(['ffmpeg', '-loglevel', 'error', '-i', '/root/x/GrowUp_Universe_Intro_v8_IA_4K.mp4', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=sp.PIPE)
        out = enc('/root/natal/natal_v9j_4K.mp4', f'{W}x{H}', '/root/natal/aud_natal.wav', H264)
        n = W * H * 3; f = 0
        while f < 480:
            batch = []
            for _ in range(2):
                b = rd.stdout.read(n)
                if len(b) < n: break
                batch.append((f, b)); f += 1
            if not batch: break
            for r in pool.map(job_intro, batch): out.stdin.write(r)
            if f % 30 == 0: print('intro', f, flush=True)
        out.stdin.close(); out.wait()
    elif MODE == 'stream':
        out = enc('/root/y/v9_stream_4K.mp4', f'{W}x{H}', None, ['-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-x264-params', 'aq-mode=3:keyint=60', '-pix_fmt', 'yuv420p'])
        N = int(P_STREAM * FPS)
        for i in range(0, N, 2):
            for r in pool.map(job_stream, list(range(i, min(N, i + 2)))): out.stdin.write(r)
            if i % 60 == 0: print('stream', i, flush=True)
        out.stdin.close(); out.wait()
    elif MODE == 'wm':
        common = ['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgra64le', '-s', '1920x1080', '-r', str(FPS), '-i', '-']
        pr = sp.Popen(common + ['-c:v', 'prores_ks', '-profile:v', '4', '-pix_fmt', 'yuva444p10le', '-alpha_bits', '16', '-vendor', 'apl0',
                                '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '/root/y/v9_wm_prores4444.mov'], stdin=sp.PIPE)
        wb = None and sp.Popen(common + ['-c:v', 'libvpx-vp9', '-pix_fmt', 'yuva420p', '-b:v', '0', '-crf', '24', '-row-mt', '1', '-auto-alt-ref', '0',
                                '/root/y/v9_wm.webm'], stdin=sp.PIPE)
        N = int(P_WM * FPS)
        for i in range(0, N, 2):
            for k, r in enumerate(pool.map(job_wm, list(range(i, min(N, i + 2))))):
                pr.stdin.write(r)
                if i + k == 0:
                    a = np.frombuffer(r, '<u2').reshape(1080, 1920, 4); cv2.imwrite('/root/y/v9_wm_still.png', (a // 257).astype(np.uint8))
            if i % 60 == 0: print('wm', i, flush=True)
        for p in (pr,): p.stdin.close(); p.wait()
    print('done', MODE)
