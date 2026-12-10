"""Texto 'GROW UP / UNIVERSE / ONE PLATFORM. ONE ECOSYSTEM.' redesenhado como vetor (contornos limpos)."""
import cv2, numpy as np, json
P=cv2.imread('/root/y/plate361.png')
H,W=P.shape[:2]
f=P.astype(np.float32); B,G,R=f[...,0],f[...,1],f[...,2]; lum=f.mean(2)
bands={'grow':(1745,1920),'universe':(1948,2024),'slogan':(2100,2140)}
X0,X1=1200,2600
TMd=cv2.dilate((np.load('/root/hf/textm2.npy')>0.3).astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(19,19)))
polys={}
for name,(a,b) in bands.items():
    sub=lum[a:b,X0:X1]
    if name=='grow':
        silver=(sub>55)&(np.abs(R[a:b,X0:X1]-B[a:b,X0:X1])<45)
        orange=(R[a:b,X0:X1]>110)&(R[a:b,X0:X1]>B[a:b,X0:X1]*1.8)&(R[a:b,X0:X1]>G[a:b,X0:X1]*1.4)
        orange[:, :2080-X0]=False
        silver[:, 2080-X0:]&=~orange[:, 2080-X0:]
        m=(silver|orange)
        rs=((silver|orange)&(TMd[a:b,X0:X1]>0)).sum(1); top=int(np.argmax(rs>150)); bot=len(rs)-1-int(np.argmax(rs[::-1]>150))
        m[:top]=False
        print('cap',a+top,'base',a+bot)
    else:
        m=sub>(60 if name=='universe' else 80)
    m=(m&(TMd[a:b,X0:X1]>0)).astype(np.uint8)
    # suavizar em 4x antes de vetorizar
    S=4
    mb=cv2.resize(m.astype(np.float32),None,fx=S,fy=S,interpolation=cv2.INTER_CUBIC)
    mb=cv2.GaussianBlur(mb,(0,0),S*(1.7 if name!='slogan' else 0.9))
    mm=(mb>0.5).astype(np.uint8)
    ko={'grow':3,'universe':3,'slogan':2}[name]
    mm=cv2.morphologyEx(mm,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_RECT,(S*ko,S*ko)))
    mm=cv2.morphologyEx(mm,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(S*3,S*3)))
    if name=='grow':   # buracos/entalhes pequenos no 'uP' (reflexos escuros)
        xs0=(2080-X0)*S
        sub_=mm[:,xs0:]; sub_=cv2.morphologyEx(sub_,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(S*9,S*9))); mm[:,xs0:]=sub_
    cs,hier=cv2.findContours(mm,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE)
    keep=[]
    for i,c in enumerate(cs):
        area=cv2.contourArea(c)
        if area < (S*S)*(60 if name!='slogan' else 12): continue
        ap=cv2.approxPolyDP(c,S*(1.1 if name!='slogan' else 0.5),True)
        pts=(ap.reshape(-1,2).astype(np.float64)/S+[X0,a]).tolist()
        keep.append({'pts':pts,'hole':bool(hier[0][i][3]>=0)})
    polys[name]=keep
    print(name,len(keep),'contornos')
json.dump(polys,open('/root/txt/text_polys.json','w'))
