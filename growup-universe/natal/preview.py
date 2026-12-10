import sys; sys.path.insert(0,'/root/y')
import numpy as np, cv2
import scene as S
A4=S.A4
v=cv2.VideoCapture('/root/y/v9_intro_4K.mp4'); want=[300,320,345,380,420,460]; out=[]
for i in range(480):
    ok,f=v.read()
    if i in want:
        o=cv2.imread(f'/root/natal/ov/ov_{i:03d}.png',cv2.IMREAD_UNCHANGED)
        n=cv2.resize(o[...,:3],(3840,2160),interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
        a=cv2.resize(o[...,3],(3840,2160),interpolation=cv2.INTER_LINEAR).astype(np.float32)/255
        ff=f.astype(np.float32)
        r=ff*(1-a[...,None])+n*a[...,None]
        r=r*(1-A4[...,None])+ff*A4[...,None]
        cv2.imwrite(f'p_{i}.jpg',cv2.resize(r,(1920,1080),interpolation=cv2.INTER_AREA))
        out.append(cv2.resize(r,(960,540),interpolation=cv2.INTER_AREA))
cv2.imwrite('prev_sheet.jpg',np.vstack([np.hstack(out[0:2]),np.hstack(out[2:4]),np.hstack(out[4:6])]))
