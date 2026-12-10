import numpy as np, math
_D=np.load('/root/core/nucleo.npy'); _R=_D.shape[1]
_cx,_cy=1852,878
_W,_H=3840,2160
_yy,_xx=np.mgrid[0:_H,0:_W].astype(np.float32)
_r4=np.hypot(_xx-_cx,_yy-_cy)/4.0
_mask=_r4<_R-1
def _sst(a,b,x):
    t=min(max((x-a)/(b-a),0.0),1.0); return t*t*(3-2*t)
def nucleo(f, img):
    """img: frame 4K (float32 BGR, antes do filtro). Devolve com o núcleo de luz mantido até ~7,4 s."""
    if f<90 or f>=240: return img
    t=f/30.0
    w=_sst(3.0,3.3,t)*(1-_sst(6.9,7.5,t))*(1+0.04*math.sin(2*math.pi*0.7*t))
    if w<=0: return img
    ys,xs=np.nonzero(_mask) if False else (None,None)
    r=_r4; k=np.clip(r,0,_R-1.001); i0=k.astype(np.int32); u=(k-i0)[...,None]
    lay=_D[f][i0]*(1-u)+_D[f][np.minimum(i0+1,_R-1)]*u
    return img+lay*w
