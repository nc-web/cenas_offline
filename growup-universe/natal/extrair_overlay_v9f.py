import cv2, numpy as np, sys
sys.path.insert(0,'/root/y')
import scene as S
N_=cv2.VideoCapture('/mnt/user-data/uploads/Downloads/GrowUp_Universe_Intro_Natal.mp4')
B_=cv2.VideoCapture('/mnt/user-data/uploads/Downloads/GrowUp_Universe_Intro_B_FINAL.mp4')
A1=cv2.resize(S.A4,(1920,1080),interpolation=cv2.INTER_AREA)
L=cv2.dilate((A1>0.03).astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(51,51))).astype(np.float32)
L=cv2.GaussianBlur(L,(0,0),4)
MT=np.load('/root/natal/mtree.npy').astype(np.float32)
MTs=cv2.GaussianBlur(MT,(0,0),3)
star=MTs.copy(); star[90:]=0
bx0,bx1,by0,by1=470,1450,1036,1079
band=np.zeros((1080,1920),np.float32); band[by0:by1,bx0:bx1]=1; band=cv2.GaussianBlur(band,(0,0),4)
F0=268
for i in range(480):
    ok1,n=N_.read(); ok2,b=B_.read()
    if not(ok1 and ok2): break
    if i<F0: continue
    nf=cv2.GaussianBlur(n.astype(np.float32),(0,0),1.2); bf=cv2.GaussianBlur(b.astype(np.float32),(0,0),1.2)
    d=np.abs(nf-bf).max(2)
    a=np.clip((d-11)/26,0,1)
    a=cv2.dilate(a,np.ones((3,3),np.uint8)); a=cv2.GaussianBlur(a,(0,0),0.8)
    # allowed regions
    m=(a>0.35).astype(np.uint8)
    nlab,lab,st,_=cv2.connectedComponentsWithStats(m)
    big=np.zeros(m.shape,np.uint8)
    lim = 1500 if i<318 else 60000
    areas=st[:,4]; bad=np.where(areas>lim)[0]; bad=bad[bad>0]
    if len(bad): big=np.isin(lab,bad).astype(np.uint8)
    out_ok=(1-L)*(1-cv2.GaussianBlur(big.astype(np.float32),(0,0),2))
    tree = MTs if i>=296 else star
    allow=np.maximum(tree, out_ok)
    a=a*np.clip(allow,0,1)
    kb=float(np.clip((d[by0:by1,bx0:bx1].mean()-6)/10,0,1))
    a[1030:1080,450:1470]=0   # V9f: a frase dourada é composta à parte, mais acima
    cv2.imwrite(f'/root/natal/ovf/ov_{i:03d}.png',np.dstack([n,np.clip(a*255,0,255).astype(np.uint8)]))
print('ok')
