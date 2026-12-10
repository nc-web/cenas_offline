"""Clean planet (no logo) from the last frame before the spin -> albedo + colour table for a free-spinning planet layer."""
import cv2, numpy as np, math
B = cv2.imread('f329.png').astype(np.float32); H, W = B.shape[:2]
PC, PR = (934.0, 440.0), 340.0
src = cv2.imread('logo4x.png', cv2.IMREAD_UNCHANGED)
lw = 1063; lh = int(round(src.shape[0] * lw / src.shape[1]))
a = cv2.resize(src[..., 3], (lw, lh), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
A = np.zeros((H, W), np.float32); A[140:140 + lh, 425:425 + lw] = a
np.save('logoA1080.npy', A)
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
nx = (XX - PC[0]) / PR; ny = (YY - PC[1]) / PR; rr = nx * nx + ny * ny; DISK = rr < 1; nz = np.sqrt(np.clip(1 - rr, 0, 1))
lum = B.mean(2)
# --- what is NOT planet surface: logo (+glow/shadow), the tail-loop pocket, the ring line in front, the flares
LOGOM = (A > 0.05).astype(np.uint8)
R = cv2.dilate(LOGOM, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41))).astype(bool)
R |= cv2.morphologyEx(LOGOM, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (121, 121))).astype(bool)
lum8 = np.clip(lum, 0, 255).astype(np.uint8)
th = lum8.astype(np.float32) - cv2.morphologyEx(lum8, cv2.MORPH_OPEN, np.ones((15, 1), np.uint8)).astype(np.float32)
RING = (th > 28) & DISK & (YY > PC[1] + 30)
RING = cv2.morphologyEx(RING.astype(np.uint8), cv2.MORPH_OPEN, np.ones((1, 9), np.uint8)).astype(bool)
RINGB = cv2.dilate(RING.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool)
np.save('ringband.npy', cv2.dilate(RING.astype(np.uint8), np.ones((11, 11), np.uint8)).astype(bool))
R |= RINGB
FLc = np.zeros((H, W), bool)
for (cx, cy, r) in ((938, 92, 150), (935, 796, 170)): FLc |= np.hypot(XX - cx, YY - cy) < r
# --- brightness profile vs radius, brightness-only albedo, colour table
bins = np.clip((np.sqrt(rr) * 100).astype(int), 0, 99)
valid = DISK & ~R & ~FLc
p = np.array([np.median(lum[valid & (bins == i)]) if np.any(valid & (bins == i)) else np.nan for i in range(100)])
p = np.interp(np.arange(100), np.where(~np.isnan(p))[0], p[~np.isnan(p)])
p = np.convolve(np.pad(p, 4, mode='edge'), np.ones(9) / 9, 'valid') + 4.0
np.save('prof_tab.npy', p)
PROF1 = p[bins]
ALB = lum / PROF1
vv = valid & (rr < 0.92)
lv = np.clip(lum[vv], 0, 255).astype(int); cols = B[vv]
LUT = np.zeros((256, 3), np.float32); cnt = np.bincount(lv, minlength=256)
for c in range(3): LUT[:, c] = np.bincount(lv, weights=cols[:, c], minlength=256) / np.maximum(cnt, 1)
have = cnt > 20
for c in range(3):
    LUT[:, c] = np.interp(np.arange(256), np.where(have)[0], LUT[have, c])
    LUT[:, c] = np.convolve(np.pad(LUT[:, c], 3, mode='edge'), np.ones(7) / 7, 'valid')
np.save('lut.npy', LUT)
def shade(alb, prof1):
    l = np.clip(alb * prof1, 0, 255)
    i0 = np.floor(l).astype(int); i1 = np.minimum(i0 + 1, 255); f = (l - i0)[..., None]
    return LUT[i0] * (1 - f) + LUT[i1] * f
# --- fill the hidden surface by sampling the visible planet at other rotations (big coherent patches)
hole = R & DISK
BAD = R | FLc | (rr > 0.9)
def rot(nx, ny, nz, ax, ay):
    y1 = ny * math.cos(ax) - nz * math.sin(ax); z1 = ny * math.sin(ax) + nz * math.cos(ax)
    x2 = nx * math.cos(ay) + z1 * math.sin(ay); z2 = -nx * math.sin(ay) + z1 * math.cos(ay)
    return x2, y1, z2
angles = [(0, 70), (0, -70), (0, 58), (0, -58), (25, 65), (25, -65), (-25, 65), (-25, -65), (0, 82), (0, -82), (40, 55), (40, -55), (-40, 55),
          (-40, -55), (50, 0), (-50, 0), (60, 30), (60, -30), (-60, 30), (-60, -30), (35, 0), (-35, 0)] + \
         [(ax, ay) for ax in range(-60, 61, 15) for ay in range(-75, 76, 15) if (ax, ay) != (0, 0)]
hy, hx = np.nonzero(hole); NH = len(hy)
hnx, hny, hnz = nx[hy, hx], ny[hy, hx], nz[hy, hx]
NA = len(angles); SX = np.zeros((NA, NH), np.int16); SY = np.zeros_like(SX); OK = np.zeros((NA, NH), bool)
IDXv = np.full(NH, NA, np.int32)
for i, (ax_, ay_) in enumerate(angles):
    xs, ys, zs = rot(hnx, hny, hnz, math.radians(ax_), math.radians(ay_))
    sx = np.clip(np.round(PC[0] + xs * PR).astype(int), 0, W - 1); sy = np.clip(np.round(PC[1] + ys * PR).astype(int), 0, H - 1)
    SX[i], SY[i] = sx, sy; OK[i] = (zs > 0.25) & ~BAD[sy, sx] & DISK[sy, sx]
    sel = OK[i] & (IDXv == NA); IDXv[sel] = i
IDX = np.full((H, W), 255, np.uint8); IDX[hy, hx] = np.minimum(IDXv, 255)
IDXs = cv2.medianBlur(cv2.medianBlur(IDX, 45), 45)
k = IDXs[hy, hx].astype(np.int32)
kc = np.minimum(k, NA - 1)
good = (k < NA) & OK[kc, np.arange(NH)]
k = np.where(good, k, IDXv); ok = k < NA; kc = np.minimum(k, NA - 1)
out = ALB.copy()
sxv = SX[kc, np.arange(NH)]; syv = SY[kc, np.arange(NH)]
out[hy[ok], hx[ok]] = ALB[syv[ok], sxv[ok]]
left = np.zeros((H, W), bool); left[hy[~ok], hx[~ok]] = True
K2 = np.full((H, W), 255, np.uint8); K2[hy, hx] = np.minimum(k, 255)
seam = (cv2.morphologyEx(K2, cv2.MORPH_GRADIENT, np.ones((9, 9), np.uint8)) > 0) & hole
sm = cv2.GaussianBlur(seam.astype(np.float32), (0, 0), 4)
out = out * (1 - sm) + cv2.GaussianBlur(out, (0, 0), 3) * sm
if left.any():
    sc_ = float(out[DISK].max())
    o8 = np.clip(out / sc_ * 255, 0, 255).astype(np.uint8)
    o8 = cv2.inpaint(o8, left.astype(np.uint8) * 255, 6, cv2.INPAINT_TELEA)
    out[left] = o8[left].astype(np.float32) / 255 * sc_
# match the brightness statistics of the rebuilt area to the visible planet (log domain, same radii)
inner = hole & (rr < 0.8); vis_ = valid & (rr < 0.8)
lo = np.log(out[inner] + 0.02); lv_ = np.log(ALB[vis_] + 0.02)
out[hole] = np.exp((np.log(out[hole] + 0.02) - lo.mean()) / lo.std() * lv_.std() + lv_.mean()) - 0.02
m = cv2.GaussianBlur(cv2.erode(hole.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(np.float32), (0, 0), 7)
ALBc = ALB * (1 - m) + out * m
np.save('alb.npy', ALBc.astype(np.float32))
P0 = shade(ALBc, PROF1); P0[~DISK] = B[~DISK]
print('visible err', float(np.abs(P0 - B)[DISK & ~R & ~FLc].mean()), 'hole', NH, 'left', int(left.sum()))
# --- light that is not planet surface: flares (fixed), logo glow/shadow (fixed to the logo)
FL = np.zeros((H, W), np.float32)
for (cx, cy, r) in ((938, 92, 130), (935, 796, 150)): FL = np.maximum(FL, np.clip(1 - np.hypot(XX - cx, YY - cy) / r, 0, 1))
FL = FL ** 0.6
band = cv2.GaussianBlur(R.astype(np.float32), (0, 0), 6) * (1 - A)
G = cv2.GaussianBlur(B - P0, (0, 0), 9) * band[..., None]
np.save('flare.npy', ((B - P0) * FL[..., None]).astype(np.float32))
np.save('glow.npy', G.astype(np.float32))
cmp = np.hstack([B[80:800, 560:1310], np.clip(P0 + (B - P0) * FL[..., None], 0, 255)[80:800, 560:1310]])
cv2.imwrite('plate_check.jpg', cmp.astype(np.uint8))
