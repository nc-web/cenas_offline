"""Amplia uma imagem 2x com EDSR (OpenCV dnn_superres), em blocos para não rebentar a memória.

Uso:  python3 tools/upscale.py entrada.jpg saida_2x.png

Tempo: com 2 CPUs, ~10 min por megapixel. Corre em background
(nohup ... &) e vai fazendo o resto (recortes, layout) com Lanczos entretanto.
Nunca corras 2 em paralelo nem com o rembg ao mesmo tempo: fica muito mais lento.
"""
import sys, os, cv2, numpy as np

MODEL = os.path.join(os.path.dirname(__file__), '..', 'models', 'EDSR_x2.pb')

def upscale2x(im, tile=192, pad=16):
    sr = cv2.dnn_superres.DnnSuperResImpl_create()
    sr.readModel(MODEL); sr.setModel('edsr', 2)
    H, W = im.shape[:2]
    out = np.zeros((H * 2, W * 2, 3), np.uint8)
    for y in range(0, H, tile):
        for x in range(0, W, tile):
            y0, x0 = max(0, y - pad), max(0, x - pad)
            y1, x1 = min(H, y + tile + pad), min(W, x + tile + pad)
            t = sr.upsample(im[y0:y1, x0:x1])
            ye, xe = min(H, y + tile), min(W, x + tile)
            out[2*y:2*ye, 2*x:2*xe] = t[2*(y-y0):2*(ye-y0), 2*(x-x0):2*(xe-x0)]
    return out

if __name__ == '__main__':
    im = cv2.imread(sys.argv[1])
    out = upscale2x(im)
    cv2.imwrite(sys.argv[2], out)
    print(out.shape)
