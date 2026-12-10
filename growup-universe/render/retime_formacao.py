"""Retime da formação: a nuvem de partículas com o núcleo brilhante dura até aos 5 s.
out 0-1 s = src 0-1 s; out 1-5 s = src 1-3.3 s (mais lento); out 5-7 s = src 3.3-7 s (mais rápido); depois igual."""
import numpy as np, subprocess as sp, sys
SRC='/root/x/GrowUp_Universe_Intro_v8_IA_4K.mp4'; OUT=sys.argv[1] if len(sys.argv)>1 else '/root/x/v8_retime_4K.mp4'
W,H,FPS,N=3840,2160,30,480
kx=np.array([0,1.0,5.0,7.0,16.0]); ky=np.array([0,1.0,3.3,7.0,16.0])
# smooth monotone mapping (PCHIP)
from scipy.interpolate import PchipInterpolator
f=PchipInterpolator(kx,ky)
rd=sp.Popen(['ffmpeg','-loglevel','error','-i',SRC,'-f','rawvideo','-pix_fmt','bgr24','-'],stdout=sp.PIPE)
wr=sp.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','-',
             '-c:v','libx264','-preset','medium','-crf','10','-pix_fmt','yuv444p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',OUT],stdin=sp.PIPE)
n=W*H*3; cache={}; nxt=0
def get(i):
    global nxt
    i=min(i,N-1)
    while nxt<=i:
        b=rd.stdout.read(n)
        if len(b)<n: b=cache[nxt-1].tobytes()
        cache[nxt]=np.frombuffer(b,np.uint8).reshape(H,W,3); nxt+=1
    for k in [k for k in cache if k<i-1]: del cache[k]
    return cache[i]
for o in range(N):
    s=float(f(o/FPS))*FPS
    a=int(np.floor(s)); u=s-a
    fa=get(a)
    if u<0.02 or a+1>=N: fr=fa
    else:
        fb=get(a+1); fr=(fa.astype(np.float32)*(1-u)+fb.astype(np.float32)*u+0.5).astype(np.uint8)
    wr.stdin.write(fr.tobytes())
    if o%60==0: print(o, round(s/FPS,3), flush=True)
wr.stdin.close(); wr.wait(); print('done')
