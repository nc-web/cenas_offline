"""Texto vetorial limpo (GROW UP / UNIVERSE / frase) aplicado DEPOIS do filtro de cinema, com a mesma animação da V9."""
import sys, json, math, numpy as np, cv2
sys.path.insert(0,'/root/txt')
from vrender import mask, POLY
W,H=3840,2160
DY=180          # V9f: texto ~2,5 cm mais acima (180 px em 4K = 90 px em 1080p)
_C=json.load(open('/root/txt/text_colors.json'))
def _grad(name, ys):
    c=_C[name]; t=np.clip((ys-c['y0'])/(c['y1']-c['y0']),0,1)
    return np.stack([np.polyval(c['coef'][k],t) for k in range(3)],-1)
_M={n:mask(n) for n in ('grow','universe','slogan')}
_COL=np.zeros((H,W,3),np.float32)
yy=np.arange(H,dtype=np.float32)
g=_grad('grow_silver',yy); o=_grad('grow_orange',yy); u=_grad('universe',yy)
# V9f: base dos gradientes mais clara (o texto agora fica sobre o horizonte luminoso)
g=np.maximum(g, g.max(0)*0.68); u=np.maximum(u, u.max(0)*0.72)
_COL[1740:1925,:2080]=g[1740:1925,None,:]
_COL[1740:1925,2080:]=o[1740:1925,None,:]
_COL[1940:2030]=u[1940:2030,None,:]
_COL[2095:2145]=np.array([182,187,187],np.float32)   # frase: cinza claro uniforme (BGR)
_COL=np.clip(_COL,0,255)
# linha vermelha entre UNIVERSE e a frase (vetorial também)
_LN=np.zeros((H,W),np.float32); cv2.rectangle(_LN,(1768,2066),(1984,2071),1.0,-1)
_LN=cv2.GaussianBlur(_LN,(0,0),0.8)
_LG=cv2.GaussianBlur(_LN,(0,0),7)*2.2
def _up(a):
    o=np.zeros_like(a); o[:-DY]=a[DY:]; return o
_M={k:_up(v) for k,v in _M.items()}; _COL=_up(_COL); _LN=_up(_LN); _LG=np.clip(_up(_LG),0,1)
# frase: cada letra (componente) aparece num instante próprio (efeito do original)
_SL=_M['slogan']; n_,lab=cv2.connectedComponents((_SL>0.02).astype(np.uint8))
rng=np.random.default_rng(7); _st=rng.uniform(349,356,n_); _st[0]=1e9
_XX=np.arange(W,dtype=np.float32)
def _wipe(f,f0,f1,x0,x1,soft=80):
    if f<=f0: return np.zeros(W,np.float32)
    if f>=f1: return np.ones(W,np.float32)
    front=x0+(x1-x0)*(f-f0)/(f1-f0)
    return np.clip((front-_XX)/soft,0,1)
def alpha(f, natal=False):
    A=np.zeros((H,W),np.float32)
    A=np.maximum(A,_M['grow']*_wipe(f,320,333,1240,2560)[None,:])
    A=np.maximum(A,_M['universe']*_wipe(f,333,352,1240,2440)[None,:])
    if f>=349:
        t=np.clip((f-_st)/1.5,0,1)            # cada letra acende em ~1,5 frames
        fl=(1-0.6*((f-_st>=0)&(f-_st<4)&((np.floor(f*1.7+_st*3)%2)==0)))  # pequeno piscar inicial
        v=(t*fl)[lab].astype(np.float32)
        s=_SL*v
        if natal: s=s*float(np.clip((366-f)/4,0,1))
        A=np.maximum(A,s)
    return A
def apply(f, img_u8_or_f, natal=False):
    A=alpha(f,natal)
    la=float(np.clip((f-344)/6,0,1))
    if A.max()<=0 and la<=0: return img_u8_or_f
    x=img_u8_or_f.astype(np.float32)
    # sombra larga e suave (não é contorno) para ler bem sobre o planeta/clarão
    q=cv2.resize(A,(W//4,H//4),interpolation=cv2.INTER_AREA); q=cv2.GaussianBlur(q,(0,0),14)
    sh=np.clip(cv2.resize(q,(W,H),interpolation=cv2.INTER_LINEAR)*1.8,0,1)*0.55
    x=x*(1-sh[...,None])
    if la>0:
        x=x+(_LG*la)[...,None]*np.array([30,45,200],np.float32)*0.6
        x=x*(1-(_LN*la)[...,None])+(_LN*la)[...,None]*np.array([235,240,245],np.float32)
    return x*(1-A[...,None])+_COL*A[...,None]
