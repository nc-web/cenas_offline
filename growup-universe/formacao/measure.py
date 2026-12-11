import subprocess as sp, numpy as np, cv2, json
r=sp.run(['ffmpeg','-v','error','-i','/root/x/GrowUp_Universe_Intro_v8_IA_4K.mp4','-frames:v','300','-vf','scale=480:270:flags=area','-f','rawvideo','-pix_fmt','bgr24','-'],capture_output=True).stdout
F=np.frombuffer(r,np.uint8).reshape(-1,270,480,3).astype(np.float32)
np.save('/root/form/small.npy',F.astype(np.uint8))
ys,xs=np.mgrid[0:270,0:480]
win=((xs-231)/215)**2+((ys-110)/120)**2<1
out=[]
for i,f in enumerate(F):
    L=cv2.GaussianBlur(f.mean(2),(0,0),3); w=np.clip(L-np.percentile(L,40),0,None)*win
    s=w.sum()+1e-6; cx=(w*xs).sum()/s; cy=(w*ys).sum()/s
    mxx=(w*(xs-cx)**2).sum()/s; myy=(w*(ys-cy)**2).sum()/s; mxy=(w*(xs-cx)*(ys-cy)).sum()/s
    ev,evec=np.linalg.eigh(np.array([[mxx,mxy],[mxy,myy]]))
    a,b=2*np.sqrt(ev[1]),2*np.sqrt(ev[0]); ang=np.degrees(np.arctan2(evec[1,1],evec[0,1]))
    if ang>90: ang-=180
    if ang<-90: ang+=180
    out.append(dict(f=i,cx=cx*8,cy=cy*8,a=a*8,b=b*8,ang=ang,lum=float(L[win].mean())))
json.dump(out,open('/root/form/disk.json','w'))
for o in out[::15]: print({k:round(v,1) for k,v in o.items()})
