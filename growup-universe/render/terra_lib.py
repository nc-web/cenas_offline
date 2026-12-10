"""Terra a rodar para a frente (a superfície vem do horizonte para baixo), a partir de quando aparece (~9,5 s)."""
import numpy as np, cv2, math
_cx,_cy,_R=np.load('/root/earth/earth_circle.npy')
_D=np.load('/root/earth/detail.npy')            # (600,3840,3) detalhe sem texto
Y0,Y1=1560,2160
_h,_w=_D.shape[:2]
_yy,_xx=np.mgrid[Y0:Y1,0:_w].astype(np.float32)
_X=(_xx-_cx)/_R; _Y=(_cy-_yy)/_R
_in=(_X**2+_Y**2)<1
_Z=np.sqrt(np.clip(1-_X**2-_Y**2,0,1)); _rho=np.sqrt(np.clip(1-_X**2,1e-6,1))
_beta=np.arctan2(_Y,_Z).astype(np.float32)
_rho=_rho.astype(np.float32)
_xx32=_xx.astype(np.float32)
del _Z
_d=_R-np.hypot(_xx-_cx,_yy-_cy)                   # distância para dentro do limbo (px)
_we=np.clip((_d-6)/50,0,1); _we=_we*_we*(3-2*_we)
_TM=np.load('/root/hf/textm2.npy')[Y0:Y1]
_tk=cv2.dilate((_TM>0.1).astype(np.uint8),np.ones((5,5),np.uint8)).astype(np.float32)
_tk=cv2.GaussianBlur(_tk,(0,0),1.5)
_W=(_we*_in).astype(np.float32)[...,None]
_hole=np.load('/root/earth/hole.npy').astype(np.float32)
_keep_q=cv2.resize(1-_hole,(_w//4,_h//4),interpolation=cv2.INTER_AREA)
_TMb=(_TM>0.1).astype(np.uint8)
_pl0=cv2.imread('/root/y/plate361.png')[Y0:Y1].astype(np.int16)
_LINE=np.zeros_like(_TMb); _LINE[2060-Y0:2078-Y0,1750:2000]=(_pl0[2060-Y0:2078-Y0,1750:2000,2]>60).astype(np.uint8)
_TMb=np.maximum(_TMb,cv2.dilate(_LINE,np.ones((5,5),np.uint8)))
del _pl0
_PL=None
def _plate():
    global _PL
    if _PL is None:
        _PL=cv2.imread('/root/y/plate361.png').astype(np.float32)[Y0:Y1]
    return _PL
def _light(rg, keep):
    q=cv2.resize(rg,(_w//4,_h//4),interpolation=cv2.INTER_AREA)
    kq=cv2.resize(keep,(_w//4,_h//4),interpolation=cv2.INTER_AREA)
    num=cv2.GaussianBlur(q*kq[...,None],(0,0),9); den=cv2.GaussianBlur(kq,(0,0),9)[...,None]
    num2=cv2.GaussianBlur(q*kq[...,None],(0,0),40); den2=cv2.GaussianBlur(kq,(0,0),40)[...,None]
    wsm=np.clip(den/0.3,0,1)
    L=(num/np.maximum(den,1e-4))*wsm+(num2/np.maximum(den2,1e-4))*(1-wsm)
    return cv2.resize(L,(_w,_h),interpolation=cv2.INTER_LINEAR)+4
def _unused(rg):
    q=cv2.resize(rg,(_w//4,_h//4),interpolation=cv2.INTER_AREA)
    num=cv2.GaussianBlur(q*_keep_q[...,None],(0,0),9); den=cv2.GaussianBlur(_keep_q,(0,0),9)[...,None]
    L=num/np.maximum(den,1e-3)
    return cv2.resize(L,(_w,_h),interpolation=cv2.INTER_LINEAR)+4
BHI=math.radians(80.0); PER=math.radians(12.0); BL=math.radians(3.0)
T0=285/30.0
def theta(t):
    d=max(0.0,t-T0)
    return math.radians(3.0*d+6.0*(1-math.exp(-d/0.8)))
def _src(s):
    s=np.where(s>BHI,s-PER,s); s=np.where(s>BHI,s-PER,s)
    ys=_cy-_R*_rho*np.sin(s)
    return ys.astype(np.float32)-Y0
def _samp(ys):
    return cv2.remap(_D,_xx32,ys,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
def earth(f, img):
    t=f/30.0; th=theta(t)
    if th<=1e-5: return img
    s=_beta+th
    a=np.clip((s-(BHI-BL))/BL,0,1)                # zona de costura
    A=_samp(_src(s)); B=_samp(_src(s-PER))
    Dr=A*(1-a[...,None]).astype(np.float32)+B*a[...,None].astype(np.float32)
    rg=img[Y0:Y1].copy()
    pres=((np.abs(rg-_plate()).mean(2)<30)&(_TMb>0)&((_plate().max(2)>110)|(_LINE>0))&((rg.max(2)>110)|(_LINE>0))).astype(np.uint8)
    raw_pres=pres.copy()
    pres=cv2.morphologyEx(pres,cv2.MORPH_OPEN,np.ones((5,5),np.uint8))
    n_,lab_,st_,_c=cv2.connectedComponentsWithStats(pres)
    pres=np.isin(lab_,np.nonzero(st_[:,4]>400)[0][1:]).astype(np.uint8) if n_>1 else pres
    pres[495:]=np.maximum(pres[495:],raw_pres[495:])        # frase pequena em baixo (letras finas)
    pres=cv2.dilate(pres,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(31,31))).astype(np.float32)
    keep=1-np.clip(cv2.dilate(pres,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(41,41))),0,1)
    pres=cv2.GaussianBlur(pres,(0,0),3)[...,None]
    E=_light(rg,keep)*Dr
    k=_W*(1-pres)
    rr_=float(rg[200:].mean())/max(float(_plate()[200:].mean()),1.0)   # clarão branco: a Terra fica como está nessas 3-4 frames
    k=k*float(np.clip((1.35-rr_)/0.2,0,1))
    img[Y0:Y1]=rg*(1-k)+E*k
    out=img
    return out
