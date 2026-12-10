"""Prints de carrossel do Instagram → 16:9 FHD sem setas nem bolinhas.

Uso:
  python3 tools/carousel_to_16x9.py entrada.jpg saida.jpg --y0 50 [--arrows 19,292 855,292] [--dots 384,556,492,578] [--no-upscale]

 --y0      linha (no original) onde começa o corte 16:9 (largura inteira; altura = largura*9/16).
           Escolhe para manter cabeças e texto importante (ex.: neon no topo).
 --arrows  centros das setas ‹ › (círculos ~28 px). Nos prints de ~875x582 estão em
           x≈18-19 e x≈w-20, y≈290. A 1.ª foto do carrossel não tem seta esquerda.
 --dots    retângulo das bolinhas de paginação. Nos prints ~875x582: x 384-492, y 556-578
           (muitas vezes já fica fora do corte 16:9).
Remove com cv2.inpaint (Telea) — ótimo em fundos desfocados/lisos.
Upscale EDSR 2x (lento, ~5 min) e depois Lanczos para 1920x1080.
"""
import argparse, os, sys, cv2, numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from upscale import upscale2x

p = argparse.ArgumentParser()
p.add_argument('src'); p.add_argument('dst')
p.add_argument('--y0', type=int, default=None)
p.add_argument('--arrows', nargs='*', default=[])
p.add_argument('--dots', default=None)
p.add_argument('--radius', type=int, default=14)
p.add_argument('--no-upscale', action='store_true')
a = p.parse_args()

im = cv2.imread(a.src); h, w = im.shape[:2]
m = np.zeros((h, w), np.uint8)
for xy in a.arrows:
    x, y = map(int, xy.split(',')); cv2.circle(m, (x, y), a.radius, 255, -1)
if a.dots:
    x0, y0, x1, y1 = map(int, a.dots.split(',')); cv2.rectangle(m, (x0, y0), (x1, y1), 255, -1)
if m.any(): im = cv2.inpaint(im, m, 6, cv2.INPAINT_TELEA)

ch = round(w * 9 / 16)
if ch <= h:
    y0 = (h - ch) // 2 if a.y0 is None else max(0, min(a.y0, h - ch))
    im = im[y0:y0 + ch]
else:  # imagem já mais larga que 16:9 → corta dos lados
    cw = round(h * 16 / 9); x0 = (w - cw) // 2; im = im[:, x0:x0 + cw]

if not a.no_upscale: im = upscale2x(im)
out = cv2.resize(im, (1920, 1080), interpolation=cv2.INTER_AREA if im.shape[1] > 1920 else cv2.INTER_LANCZOS4)
cv2.imwrite(a.dst, out, [cv2.IMWRITE_JPEG_QUALITY, 96])
print('ok', a.dst)
