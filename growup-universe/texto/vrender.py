import cv2, numpy as np, json
POLY=json.load(open('/root/txt/text_polys.json'))
def mask(name, W=3840, H=2160, S=4):
    m=np.zeros((H*S//4*4//4*1 if False else H, W), np.uint8)
    big=np.zeros((H*S, W*S), np.uint8) if False else None
    # desenhar com subpixel: fillPoly com shift=4 (1/16 px) e LINE_AA, sobreamostrado 2x
    SS=2
    canvas=np.zeros((H*SS, W*SS), np.uint8)
    outs=[np.round(np.array(p['pts'])*SS*16).astype(np.int32) for p in POLY[name] if not p['hole']]
    holes=[np.round(np.array(p['pts'])*SS*16).astype(np.int32) for p in POLY[name] if p['hole']]
    cv2.fillPoly(canvas, outs, 255, lineType=cv2.LINE_AA, shift=4)
    if holes: cv2.fillPoly(canvas, holes, 0, lineType=cv2.LINE_AA, shift=4)
    return cv2.resize(canvas,(W,H),interpolation=cv2.INTER_AREA).astype(np.float32)/255
