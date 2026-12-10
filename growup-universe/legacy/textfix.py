"""Crisp edges for 'GROW UP UNIVERSE' + slogan: rebuild the text matte with sharp, vector-like edges and recompose."""
import cv2, numpy as np
X0, Y0, X1, Y1 = 1070, 1580, 2770, 2140
F = cv2.imread('tx_15.0.png').astype(np.float32)           # static text frame (region)
b, g, r = F[..., 0], F[..., 1], F[..., 2]
lum = F.mean(2); sat = F.max(2) - F.min(2)
silver = np.clip((lum - 95) / 70, 0, 1) * np.clip((140 - sat) / 60, 0, 1)
red = np.clip((r - g - 110) / 60, 0, 1) * np.clip((r - 150) / 50, 0, 1)
h, w = lum.shape; yy = np.mgrid[0:h, 0:w][0]
red *= (yy > 140) & (yy < 330)                               # only the 'UP' letters row
m = np.maximum(silver, red)
m *= (yy > 120)                                              # keep the horizon glow out
m[yy < 120] = 0
# remove specks (city lights, stars): keep components that are letter-sized
mb = (m > 0.5).astype(np.uint8)
n, lab, st, _ = cv2.connectedComponentsWithStats(mb, connectivity=8)
keep = np.zeros(n, bool)
for i in range(1, n):
    x, y, ww, hh, a = st[i]
    keep[i] = a > 120 or (a > 25 and hh > 12)               # slogan letters are small but tall enough
K = keep[lab]
K = cv2.dilate(K.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool)
m = m * K
# crisp edge: smooth the contour like a vector outline, then a steep threshold
mm = cv2.GaussianBlur(m, (0, 0), 1.6)
crisp = np.clip((mm - 0.5) / 0.12 + 0.5, 0, 1)
crisp = cv2.GaussianBlur(crisp, (0, 0), 0.6)
# pure colours: text colour pushed out to the edge, background pulled in under it (normalised convolution)
def spread(img, wgt, s):
    num = cv2.GaussianBlur(img * wgt[..., None], (0, 0), s); den = cv2.GaussianBlur(wgt, (0, 0), s)[..., None]
    return num / np.maximum(den, 1e-4)
inner = (m > 0.85).astype(np.float32); outer = (cv2.dilate((m > 0.05).astype(np.uint8), np.ones((5, 5), np.uint8)) == 0).astype(np.float32)
tc = np.where(inner[..., None] > 0, F, spread(F, inner, 3))
bg = np.where(outer[..., None] > 0, F, spread(F, outer, 6))
np.save('text_crisp.npy', crisp.astype(np.float32)); np.save('text_col.npy', tc.astype(np.float32)); np.save('text_bgw.npy', outer)
new = tc * crisp[..., None] + bg * (1 - crisp[..., None])
zone = cv2.GaussianBlur(cv2.dilate((m > 0.05).astype(np.uint8), np.ones((9, 9), np.uint8)).astype(np.float32), (0, 0), 2)
np.save('text_zone.npy', zone.astype(np.float32))
out = F * (1 - zone[..., None]) + new * zone[..., None]
cv2.imwrite('text_cmp.png', np.vstack([F[150:420, 100:1300], out[150:420, 100:1300]]).clip(0, 255).astype(np.uint8))
cv2.imwrite('text_cmp2.png', np.vstack([F[440:540, 0:1700], out[440:540, 0:1700]]).clip(0, 255).astype(np.uint8))
