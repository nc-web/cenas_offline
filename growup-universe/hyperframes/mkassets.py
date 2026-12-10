import sys; sys.path.insert(0,'/root/y')
import numpy as np, cv2, math
import scene as S
O='/root/hf/assets/'
# 1) albedo texture (front orthographic image space, 2800->2048), normalized 16-bit split into 2x8bit (hi/lo) for precision
A=S.ALBH; mx=float(A.max()); print('alb max',mx, 'p99',np.percentile(A,99))
a=cv2.resize(A,(2048,2048),interpolation=cv2.INTER_AREA)/mx
q=np.clip(np.round(a*65535),0,65535).astype(np.uint32)
img=np.dstack([(q&255).astype(np.uint8),(q>>8).astype(np.uint8),np.zeros_like(q,np.uint8)])  # BGR: B=lo,G=hi
cv2.imwrite(O+'planet_albedo.png',img)
# 2) profile (100) and LUT folded with CMAT -> 256x2 RGBA PNG; row0 LUT (BGR->rgb), row1 profile
LUT=S.LUT@S.CMAT[:3]+S.CMAT[3]
lut=np.clip(LUT,0,255)
prof=S.PT
print('prof range',prof.min(),prof.max(),'alb*prof max',mx*prof.max())
tab=np.zeros((2,256,3),np.float32); tab[0]=lut
pi=np.interp(np.linspace(0,99,256),np.arange(100),prof); tab[1]=np.clip(pi[:,None],0,255)
cv2.imwrite(O+'planet_tables.png',np.round(tab).astype(np.uint8))
# 3) background plate at 1080p
base=S.PLATE
cv2.imwrite(O+'fundo.jpg',np.clip(base,0,255).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,95])
# 4) static additive light over the planet: FLARE+GLOW + ring line in front (signed -> store offset 128 scaled)
op=cv2.morphologyEx(base,cv2.MORPH_OPEN,np.ones((31,1),np.uint8))
add=S.FLARE+S.GLOW+np.clip(base-op,0,None)*S.RB[...,None]
print('add range',add.min(),add.max())
add=cv2.resize(add,(1920,1080),interpolation=cv2.INTER_AREA)
cv2.imwrite(O+'luz_planeta.png',np.clip(add*0.5+128,0,255).astype(np.uint8))
# 5) logo RGBA from plate (lit logo as in the art)
al=S.A4
rgba=np.dstack([base,al*255])
c=rgba[...,:3]; aa=rgba[...,3:]/255; c=np.where(aa>1e-3,c/np.maximum(aa,1e-3),0)  # premult->straight
cv2.imwrite(O+'logo.png',np.dstack([np.clip(c,0,255),rgba[...,3]]).astype(np.uint8))
# 6) text RGBA (GROW UP UNIVERSE + slogan) for transparent version
TM=np.load('/root/hf/textm2.npy')
t=np.dstack([base*TM[...,None],TM*255])
aa=t[...,3:]/255; c=np.where(aa>1e-3,t[...,:3]/np.maximum(aa,1e-3),0)
cv2.imwrite(O+'texto.png',np.dstack([np.clip(c,0,255),t[...,3]]).astype(np.uint8))
print('ok')
