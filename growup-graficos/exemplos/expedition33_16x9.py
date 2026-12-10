import cv2, numpy as np
from PIL import Image, ImageFilter
W,H=1920,1080
orig=np.asarray(Image.open('/mnt/user-data/uploads/b87de501-image.jpg').convert('RGB')).astype(np.float32)/255
sr=cv2.cvtColor(cv2.imread('/home/claude/sr2.png'),cv2.COLOR_BGR2RGB).astype(np.float32)/255
cut=np.asarray(Image.open('/home/claude/cut.png'))[...,3].astype(np.float32)/255
oh,ow=orig.shape[:2]

def rs(img,s):  # resize float img by factor from its own size
    h,w=img.shape[:2]; nw,nh=round(w*s),round(h*s)
    return cv2.resize(img,(nw,nh),interpolation=cv2.INTER_AREA if s<1 else cv2.INTER_LANCZOS4)

def paste(dst,src,a,x,y):
    h,w=src.shape[:2]; x0,y0=max(0,x),max(0,y); x1,y1=min(W,x+w),min(H,y+h)
    if x1<=x0 or y1<=y0: return
    s=src[y0-y:y1-y,x0-x:x1-x]; al=a[y0-y:y1-y,x0-x:x1-x,None]
    dst[y0:y1,x0:x1]=dst[y0:y1,x0:x1]*(1-al)+s*al

# ---- 1. background: remove people/title/text, blur, cover canvas
m=np.zeros((oh,ow),np.uint8)
m[cut[:]>0.05]=255
m[:290,:]=0; m[0:285,140:760]=255          # title
m[680:1050,100:800]=255                     # logo + text
m=cv2.dilate(m,np.ones((25,25),np.uint8))
o8=(orig*255).astype(np.uint8)
inp=cv2.inpaint(o8,m,15,cv2.INPAINT_TELEA)
# cover: use lower/middle rocks + sky; scale to width W
s_bg=W/ow
bg=cv2.resize(inp,(W,round(oh*s_bg)),interpolation=cv2.INTER_CUBIC).astype(np.float32)/255
cy=round(560*s_bg); bg=bg[cy-H//2:cy+H//2]
bg=cv2.GaussianBlur(bg,(0,0),18)
canvas=bg*0.62
_tmp=np.zeros((H,W,3),np.float32)

# ---- 2. main image (title + people) on the right, from SR source
s=1.5                      # orig px -> canvas px
y_cut=688                  # cut just above the logo
src=sr[:y_cut*2]; src=rs(src,s/2)
pm=cv2.resize(cut[:y_cut],(src.shape[1],src.shape[0]),interpolation=cv2.INTER_LINEAR)
PAD=80
src=cv2.copyMakeBorder(src,PAD,0,0,0,cv2.BORDER_REPLICATE)
_b=cv2.GaussianBlur(src[:PAD+40],(0,0),14); _r=np.clip(np.arange(PAD+40)/(PAD+40),0,1)[:,None,None]
src[:PAD+40]=_b*(1-_r)+src[:PAD+40]*_r
src[:PAD]*=np.linspace(0.55,1,PAD)[:,None,None]; pm=cv2.copyMakeBorder(pm,PAD,0,0,0,cv2.BORDER_CONSTANT,value=0)
pm=np.clip((pm-0.1)/0.6,0,1)
h,w=src.shape[:2]
x_off=W-w+22; y_off=H-h
xs=np.arange(w)[None,:]; ys=np.arange(h)[:,None]
fx=np.clip((xs-20)/300,0,1); fy=np.clip((ys-0)/110,0,1)*0.0+1.0
fx=fx*fx*(3-2*fx); fy=fy*fy*(3-2*fy)
feather=fx*fy
# also fade right edge slightly
fr=np.clip((w-1-xs)/40,0,1)
alpha=np.maximum(feather*fr,pm*fy)
_full=np.zeros((H,W,3),np.float32); paste(_full,src,np.ones(src.shape[:2],np.float32),x_off,y_off)
_full[:, :x_off+5]=_full[:, x_off+5:x_off+6]
mir=cv2.GaussianBlur(_full[:, ::-1].copy(),(0,0),28)
canvas=mir*0.55
paste(canvas,src,alpha,x_off,y_off)

# ---- 3. left panel darkening for legibility
gx=np.linspace(0,1,W)[None,:,None]
dark=np.clip(1-(gx/0.42),0,1)**1.4*0.45
canvas=canvas*(1-dark)

# vignette
yy,xx=np.mgrid[0:H,0:W]; d=np.sqrt(((xx-W/2)/(W/1.6))**2+((yy-H/2)/(H/1.4))**2)
canvas=canvas*(1-np.clip(d-0.45,0,1)*0.6)[...,None]

# ---- 4. logo from SR with rembg alpha
lb=(210,680,675,920)
la=np.asarray(Image.open('/home/claude/logo_cut.png'))[...,3].astype(np.float32)/255
la=np.clip((la-0.35)/0.45,0,1)
lsrc=sr[lb[1]*2:lb[3]*2,lb[0]*2:lb[2]*2]
ls=1.22
lsrc=rs(lsrc,ls/2); la=cv2.resize(la,(lsrc.shape[1],lsrc.shape[0]),interpolation=cv2.INTER_LINEAR)

# ---- 5. text pieces (luminance key, recoloured cream)
L_sr=cv2.cvtColor((sr*255).astype(np.uint8),cv2.COLOR_RGB2GRAY).astype(np.float32)
def text_piece(box,scale,lo=95,hi=205):
    x0,y0,x1,y1=box
    reg=sr[y0*2:y1*2,x0*2:x1*2]; L=L_sr[y0*2:y1*2,x0*2:x1*2]
    a=np.clip((L-lo)/(hi-lo),0,1)
    col=np.median(reg[L>215],axis=0) if (L>215).sum()>20 else np.array([.95,.88,.74])
    rgb=np.ones_like(reg)*col
    rgb=rs(rgb,scale/2); a=rs(a,scale/2)
    return rgb,np.clip(a,0,1)
xana=text_piece((116,912,416,968),1.55)
e_=text_piece((438,912,464,968),1.25)
nova=text_piece((494,912,776,968),1.55)
divd=text_piece((318,970,580,985),1.45,lo=80,hi=190)
sub=text_piece((176,996,704,1044),1.08)

def shadow(dst,a,x,y,blur=6,op=0.7,dy=3):
    sh=cv2.GaussianBlur(a,(0,0),blur)*op
    paste(dst,np.zeros(a.shape+(3,),np.float32),sh,x,y+dy)

cx=330
items=[('logo',lsrc,la,0),('xana',*xana,24),('e',*e_,-14),('nova',*nova,-14),('div',*divd,18),('sub',*sub,16)]
total=sum(it[1].shape[0]+it[3] for it in items)
y=(H-total)//2-10
for name,rgb,a,gap in items:
    y+=gap
    x=cx-rgb.shape[1]//2
    shadow(canvas,a,x,y,blur=10 if name=='logo' else 5,op=0.8)
    paste(canvas,rgb,a,x,y)
    y+=rgb.shape[0]

out=(np.clip(canvas,0,1)*255+0.5).astype(np.uint8)
Image.fromarray(out).save('/home/claude/out/Expedition33_GrowUp_16x9_FHD.png',optimize=True)
Image.fromarray(out).save('/home/claude/out/Expedition33_GrowUp_16x9_FHD.jpg',quality=97,subsampling=0)
print('ok')
