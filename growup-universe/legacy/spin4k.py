"""v5 4K with the planet as its own layer (fully spinning, no frozen pixels) and the logo on top as a separate object."""
import subprocess as sp, numpy as np, cv2, math, sys
SRC, OUT = sys.argv[1], sys.argv[2]
W, H, FPS = 3840, 2160, 30
S = 2.0
PC, PR = (934.0 * S, 440.0 * S), 340.0 * S
ALB = np.load('alb.npy'); LUT = np.load('lut.npy'); PT = np.load('prof_tab.npy')
up = lambda x: cv2.resize(x, (W, H), interpolation=cv2.INTER_CUBIC)
FLARE = up(np.load('flare.npy')); GLOW = up(np.load('glow.npy'))
RB = cv2.GaussianBlur(up(np.load('ringband.npy').astype(np.float32)), (0, 0), 3)
src = cv2.imread('logo4x.png', cv2.IMREAD_UNCHANGED)
lw = 2126; lh = int(round(src.shape[0] * lw / src.shape[1]))
A4 = np.zeros((H, W), np.float32); A4[280:280 + lh, 850:850 + lw] = cv2.resize(src[..., 3], (lw, lh), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
nx = (XX - PC[0]) / PR; ny = (YY - PC[1]) / PR; rr = nx * nx + ny * ny; r = np.sqrt(rr); nz = np.sqrt(np.clip(1 - rr, 0, 1))
PROF1 = PT[np.clip((r * 100).astype(int), 0, 99)]
DM = np.clip((0.995 - r) / 0.02, 0, 1)                       # planet disk, soft limb
TILT = math.radians(12)                                      # spin axis leans a little, like a real planet
def _sample(phi):
    c, s_ = math.cos(TILT), math.sin(TILT)
    x1 = nx * c + ny * s_; y1 = -nx * s_ + ny * c; z1 = nz
    cp, sp_ = math.cos(-phi), math.sin(-phi)
    x2 = x1 * cp + z1 * sp_; z2 = -x1 * sp_ + z1 * cp
    x3 = x2 * c - y1 * s_; y3 = x2 * s_ + y1 * c
    mx = (934.0 + x3 * 340.0).astype(np.float32); my = (440.0 + y3 * 340.0).astype(np.float32)
    return cv2.remap(ALB, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT), z2
def planet(phi):
    alb, z = _sample(phi)
    # surface that was near the edge (or behind) in the source picture is stretched there: take it from a well-seen area instead
    w = np.clip((0.42 - z) / 0.3, 0, 1)
    if w.max() > 0:
        alt, _ = _sample(phi - 1.15)
        alb = alb * (1 - w) + alt * w
    l = np.clip(alb * PROF1, 0, 255)
    i0 = np.floor(l).astype(np.int32); i1 = np.minimum(i0 + 1, 255); f = (l - i0)[..., None]
    return LUT[i0] * (1 - f) + LUT[i1] * f
def phi_of(t):
    d = max(0.0, t - 11.0); return 0.12 * (d - 0.35 * (1 - math.exp(-d / 0.35)))
rd = sp.Popen(['ffmpeg', '-loglevel', 'error', '-i', SRC, '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=sp.PIPE)
out = sp.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                '-i', SRC, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'slow', '-crf', '14', '-x264-params', 'aq-mode=3',
                '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'copy',
                '-movflags', '+faststart', OUT], stdin=sp.PIPE)
n = W * H * 3; rng = np.random.default_rng(3)
for f in range(480):
    buf = rd.stdout.read(n)
    if len(buf) < n: break
    t = f / FPS
    if t < 11.0:
        out.stdin.write(buf); continue
    V = np.frombuffer(buf, np.uint8).reshape(H, W, 3).astype(np.float32)
    P = planet(phi_of(t)) + FLARE + GLOW
    # ring line in front of the planet: taken from the current frame (it rotates on its own after 13 s)
    g = cv2.cvtColor(np.clip(V, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY)
    op = cv2.morphologyEx(V, cv2.MORPH_OPEN, np.ones((31, 1), np.uint8))
    ring = np.clip(V - op, 0, None) * RB[..., None]
    P = P + ring
    P += rng.normal(0, 2.2, (H // 2, W // 2, 1)).astype(np.float32).repeat(2, 0).repeat(2, 1)     # same fine grain as the rest
    k = min(1.0, (t - 11.0) / 0.3); k = k * k * (3 - 2 * k)
    m = (DM * k)[..., None]
    fr = V * (1 - m) + P * m
    a = A4[..., None]
    fr = fr * (1 - a) + V * a                                 # the logo: a separate object on top, untouched
    out.stdin.write(np.clip(fr + 0.5, 0, 255).astype(np.uint8).tobytes())
out.stdin.close(); out.wait(); print('ok')
