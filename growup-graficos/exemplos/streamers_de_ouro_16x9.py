import cv2, numpy as np, os
from PIL import Image
W,H=1920,1080
SRC='/mnt/user-data/uploads/09fe9f03-image.jpg'
orig=np.asarray(Image.open(SRC).convert('RGB')).astype(np.float32)/255
srp='/home/claude/p2/zorlak_sr2.png'
if os.path.exists(srp):
    sr=cv2.cvtColor(cv2.imread(srp),cv2.COLOR_BGR2RGB).astype(np.float32)/255
else:
    sr=cv2.resize(orig,(orig.shape[1]*2,orig.shape[0]*2),interpolation=cv2.INTER_LANCZOS4)
def rs(img,s):
    h,w=img.shape[:2]
    return cv2.resize(img,(round(w*s),round(h*s)),interpolation=cv2.INTER_AREA if s<1 else cv2.INTER_LANCZOS4)
def paste(dst,src,a,x,y):
    h,w=src.shape[:2]; x0,y0=max(0,x),max(0,y); x1,y1=min(W,x+w),min(H,y+h)
    s=src[y0-y:y1-y,x0-x:x1-x]; al=a[y0-y:y1-y,x0-x:x1-x,None]
    dst[y0:y1,x0:x1]=dst[y0:y1,x0:x1]*(1-al)+s*al
def crop_sr(box): x0,y0,x1,y1=box; return sr[y0*2:y1*2,x0*2:x1*2]

# ---------- background (procedural, matches original palette)
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
PX,PY=1290,470
d=np.sqrt(((xx-PX)/1300)**2+((yy-PY)/900)**2)
c_in=np.array([92,22,34])/255; c_out=np.array([24,4,9])/255
t=np.clip(d,0,1)[...,None]**0.9
bg=c_in*(1-t)+c_out*t
# second soft glow on left panel so it isn't flat
d2=np.sqrt(((xx-480)/700)**2+((yy-560)/600)**2)
bg+=np.clip(1-d2,0,1)[...,None]**2*np.array([40,8,14])/255
# diamond outlines
lines=np.zeros((H,W),np.float32)
cx,cy=PX,540
for r,op in [(330,.5),(470,.38),(620,.30),(790,.22),(980,.16),(1200,.12)]:
    pts=np.array([[cx,cy-r],[cx+r,cy],[cx,cy+r],[cx-r,cy]],np.int32)
    tmp=np.zeros((H,W),np.float32); cv2.polylines(tmp,[pts],True,op,2,cv2.LINE_AA)
    lines=np.maximum(lines,tmp)
# dotted (halftone) band between first two diamonds
dots=np.zeros((H,W),np.float32)
md=np.abs(xx-cx)+np.abs(yy-cy)
for y in range(0,H,9):
    for x in range((y//9%2)*5,W,10):
        v=md[y,x]
        if 480<v<610 or 800<v<970:
            cv2.circle(dots,(x,y),1,0.18,-1,cv2.LINE_AA)
gold=np.array([214,160,96])/255
glow=cv2.GaussianBlur(lines,(0,0),6)
bg=bg+(lines*0.22+glow*0.25)[...,None]*gold+dots[...,None]*gold*0.35
# central glow behind person
g=np.exp(-(((xx-PX)/330)**2+((yy-430)/420)**2))
bg=bg+g[...,None]*np.array([150,70,40])/255*0.55
# sparkles
rng=np.random.default_rng(7); sp=np.zeros((H,W),np.float32)
for _ in range(110):
    x,y=rng.integers(0,W),rng.integers(0,H); r=rng.choice([1,1,1,2,2,3]); a=rng.uniform(.35,1)
    cv2.circle(sp,(int(x),int(y)),int(r),float(a),-1,cv2.LINE_AA)
sp=sp*0.8+cv2.GaussianBlur(sp,(0,0),5)*3
bg=bg+np.clip(sp,0,1.5)[...,None]*np.array([255,200,120])/255*0.6
# vignette
v=np.sqrt(((xx-W/2)/(W*0.75))**2+((yy-H/2)/(H*0.75))**2)
bg=bg*(1-np.clip(v-0.35,0,1)*0.9)[...,None]
canvas=np.clip(bg,0,1).astype(np.float32)

# ---------- person
pb=(150,40,740,860); cut_y=830
pa=np.asarray(Image.open('/home/claude/p2/z_person.png'))[...,3].astype(np.float32)/255
pa=pa[:cut_y-pb[1]]
psrc=crop_sr((pb[0],pb[1],pb[2],cut_y))
s=1.38
psrc=rs(psrc,s/2); pa=cv2.resize(pa,(psrc.shape[1],psrc.shape[0]),interpolation=cv2.INTER_LINEAR)
pa=np.clip((pa-0.05)/0.9,0,1)
h,w=pa.shape
fb=np.clip((h-1-np.arange(h))/40,0,1)[:,None]; pa=pa*np.maximum(fb,0.0)
x_off=round(PX-287*s); y_off=H-h+12
# shadow / rim
sh=cv2.GaussianBlur(pa,(0,0),18)*0.55
paste(canvas,np.zeros_like(psrc),sh,x_off,y_off+8)
paste(canvas,psrc,pa,x_off,y_off)
# bottom fade so the shirt dissolves into the frame
fade=np.clip((yy-(H-170))/170,0,1)**1.5*0.75
canvas=canvas*(1-fade[...,None])+(np.array(c_out)*fade[...,None])

# ---------- text/logo keyed from SR with original colours
def keyed(box,lo=0.10,hi=0.45,med=41):
    reg=crop_sr(box)
    u8=(reg*255).astype(np.uint8)
    bgc=cv2.medianBlur(u8,med).astype(np.float32)/255
    L=reg.max(2); Lb=bgc.max(2)
    a=np.clip((L-Lb-lo)/(hi-lo),0,1)
    a=cv2.GaussianBlur(a,(0,0),0.6)
    col=np.clip((reg-bgc*(1-a[...,None]))/np.maximum(a[...,None],1e-3),0,1)
    col=np.where(a[...,None]>0.02,col,reg)
    return col,a
def place(item,scale,cx,y,shadow=True):
    col,a=item; col=rs(col,scale/2); a=np.clip(rs(a,scale/2),0,1)
    x=round(cx-col.shape[1]/2)
    if shadow:
        paste(canvas,np.zeros_like(col),cv2.GaussianBlur(a,(0,0),6)*0.75,x,y+3)
    paste(canvas,col,a,x,y)
    return y+col.shape[0]

LX=470
streamers=keyed((38,36,344,190),lo=.04,hi=.28,med=61)
name=keyed((185,837,735,905),lo=.04,hi=.26,med=81)
div1=keyed((360,916,535,934),lo=.08,hi=.35)
subt=keyed((212,948,678,974))
cat=keyed((142,980,756,1022))
div2=keyed((372,1050,522,1066),lo=.08,hi=.35)

place(streamers,1.32,LX,70)
y=430
y=place(name,1.42,LX,y)+26
y=place(div1,1.42,LX,y)+40
y=place(subt,1.30,LX,y)+20
y=place(cat,1.30,LX,y)+38
place(div2,1.42,LX,y)

# Grow uP logo (rembg alpha)
ga=np.asarray(Image.open('/home/claude/p2/z_gup.png'))[...,3].astype(np.float32)/255
gsrc=crop_sr((565,60,865,240)); gs=1.25
gsrc=rs(gsrc,gs/2); ga=cv2.resize(ga,(gsrc.shape[1],gsrc.shape[0])); ga=np.clip((ga-0.3)/0.5,0,1)
gx=W-gsrc.shape[1]-40; gy=50
paste(canvas,np.zeros_like(gsrc),cv2.GaussianBlur(ga,(0,0),10)*0.7,gx,gy+5)
paste(canvas,gsrc,ga,gx,gy)

out=(np.clip(canvas,0,1)*255+0.5).astype(np.uint8)
os.makedirs('/home/claude/out2',exist_ok=True)
Image.fromarray(out).save('/home/claude/out2/SorrisodoZorlak_16x9_FHD.png',optimize=True)
Image.fromarray(out).save('/home/claude/out2/SorrisodoZorlak_16x9_FHD.jpg',quality=97,subsampling=0)
print('ok', os.path.exists(srp))
