"""Núcleo de luz da formação: mantém o brilho do núcleo (como aos 2,5 s) até quase ao impacto (~7,4 s).
Pré-calcula, por frame, o défice radial em relação ao frame 75 e guarda em nucleo.npy (240 x R x 3)."""
import cv2, numpy as np
SRC='/root/x/GrowUp_Universe_Intro_v8_IA_4K.mp4'
cx,cy=1852,878; R=110            # anéis de 4 px (a 960x540) -> raio 440 px em 4K
yy,xx=np.mgrid[0:540,0:960]; rr=np.hypot(xx-cx/4,yy-cy/4); ri=np.floor(rr).astype(int)
def prof(f):
    sm=cv2.resize(f,(960,540),interpolation=cv2.INTER_AREA).astype(np.float32)
    out=np.zeros((R,3),np.float32)
    for k in range(R):
        m=ri==k; out[k]=np.median(sm[m],axis=0)
    return out
v=cv2.VideoCapture(SRC); P=[]
for i in range(240):
    ok,f=v.read(); P.append(prof(f) if i>=60 else None)
ref=np.mean([P[i] for i in range(66,85)],axis=0)          # núcleo estável 2,2–2,8 s
taper=np.clip((R*0.8-np.arange(R))/(R*0.5),0,1)[:,None]**1.5
D=np.zeros((240,R,3),np.float32)
for i in range(60,240): D[i]=np.clip(ref-P[i],0,None)*taper
# suavizar no tempo e no raio
D=cv2.GaussianBlur(D.reshape(240,-1),(1,0),sigmaX=0.1,sigmaY=3).reshape(240,R,3) if False else D
from scipy.ndimage import gaussian_filter1d
D=gaussian_filter1d(D,3,axis=0); D=gaussian_filter1d(D,1.5,axis=1)
np.save('/root/core/nucleo.npy',D); np.save('/root/core/nucleo_ref.npy',ref)
print('max deficit per frame', [round(float(D[i,:5].mean()),1) for i in range(90,240,15)])
