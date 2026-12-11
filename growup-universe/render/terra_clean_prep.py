"""V9f: Terra limpa por trás do texto antigo, usando a frame 318 do v8 (Terra já visível, texto ainda não)."""
import cv2, numpy as np
Y0,Y1=1560,2160
P=cv2.imread('/root/y/plate361.png').astype(np.float32)[Y0:Y1]
v=cv2.VideoCapture('/root/x/GrowUp_Universe_Intro_v8_IA_4K.mp4')
for i in range(319): ok,f=v.read()
F=f.astype(np.float32)[Y0:Y1]
hole=np.load('/root/earth/hole.npy').astype(np.uint8)
# brilhos do texto a começar a aparecer na 318 (zona do 'uP'): apagar
g=(F[...,2]>F[...,0]+35)&(F[...,2]>110); g[:, :2150]=False; g[:, 2450:]=False; g[:200]=False; g[380:]=False
ln=(F[...,2]>F[...,0]+20)&(F[...,2]>70); ln[:490]=False; ln[525:]=False; ln[:, :1650]=False; ln[:, 2100:]=False; g|=ln
g=cv2.dilate(g.astype(np.uint8),np.ones((25,25),np.uint8))
F8=np.clip(F,0,255).astype(np.uint8); F8=cv2.inpaint(F8,g,15,cv2.INPAINT_TELEA); F=F8.astype(np.float32)
# acertar cor/brilho da 318 ao plate num anel à volta do buraco
ring=(cv2.dilate(hole,np.ones((121,121),np.uint8))>0)&(hole==0)
gain=(P[ring].mean(0)+1)/(F[ring].mean(0)+1); print('gain',gain)
F=F*gain
m=np.clip(cv2.GaussianBlur(cv2.dilate(hole,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(61,61))).astype(np.float32),(0,0),25)*1.6,0,1)[...,None]
C=P*(1-m)+F*m
np.save('/root/earth/clean.npy',C.astype(np.float32)); np.save('/root/earth/clean_m.npy',m[...,0].astype(np.float32))
L=cv2.GaussianBlur(C,(0,0),35)+4
D=np.clip(C/L,0,3)
np.save('/root/earth/detail.npy',D.astype(np.float32))
cv2.imwrite('/root/earth/clean.jpg',np.clip(C,0,255).astype(np.uint8)[::3,::3])
print('ok')
