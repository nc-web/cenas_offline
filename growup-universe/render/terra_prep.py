"""Prepara a textura de detalhe da Terra (sem o texto) para a fazer rodar para a frente."""
import cv2, numpy as np
P=cv2.imread('/root/y/plate361.png').astype(np.float32)
cx,cy,R=np.load('/root/earth/earth_circle.npy')
Y0,Y1=1560,2160
TM=np.load('/root/hf/textm2.npy')
reg=P[Y0:Y1].copy(); tm=TM[Y0:Y1]
hole=(tm>0.15).astype(np.uint8)
# linha vermelha entre UNIVERSE e a frase
lum=reg.mean(2); box=np.zeros_like(hole); box[2070-Y0:2120-Y0,1650:2100]=1
hole|=((lum>90)&(box>0)).astype(np.uint8)
hole=cv2.dilate(hole,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(71,71)))
hole=cv2.morphologyEx(hole,cv2.MORPH_CLOSE,np.ones((1,301),np.uint8))
np.save('/root/earth/hole.npy',hole)
# iluminação estimada sem o texto (convolução normalizada) e detalhe = imagem / iluminação
keep=(1-hole).astype(np.float32)
num=cv2.GaussianBlur(reg*keep[...,None],(0,0),35); den=cv2.GaussianBlur(keep,(0,0),35)[...,None]
Lr=num/np.maximum(den,1e-3)+4
Dr=reg/Lr
kq=cv2.resize(1-hole.astype(np.float32),(w_:=hole.shape[1]//4, h_:=hole.shape[0]//4),interpolation=cv2.INTER_AREA)
dq=cv2.resize(Dr.astype(np.float32),(w_,h_),interpolation=cv2.INTER_AREA)
fq=cv2.GaussianBlur(dq*kq[...,None],(0,0),30)/np.maximum(cv2.GaussianBlur(kq,(0,0),30),1e-4)[...,None]
fill=cv2.resize(fq,(hole.shape[1],hole.shape[0]),interpolation=cv2.INTER_LINEAR)
m=np.clip(cv2.GaussianBlur(cv2.dilate(hole,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(91,91))).astype(np.float32),(0,0),45)*2,0,1)[...,None]
D=np.clip(Dr*(1-m)+fill*m,0,3)
np.save('/root/earth/detail.npy',D.astype(np.float32)); np.save('/root/earth/light.npy',Lr.astype(np.float32))
cv2.imwrite('/root/earth/inp.jpg',cv2.resize(np.clip(D*Lr,0,255),(1920,300)))
