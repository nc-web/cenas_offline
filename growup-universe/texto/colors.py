import sys; sys.path.insert(0,'/root/txt')
import cv2, numpy as np, json
from vrender import mask
F=cv2.imread('/root/txt/f14.png').astype(np.float32)   # V9d graded frame (texto completo)
out={}
for name,(a,b),xr in [('grow_silver',(1760,1900),(1250,2080)),('grow_orange',(1760,1900),(2080,2530)),('universe',(1950,2022),(1250,2420)),('slogan',(2100,2140),(1200,2520))]:
    base='grow' if name.startswith('grow') else name
    m=mask(base)>0.99
    m=cv2.erode(m.astype(np.uint8),np.ones((5,5),np.uint8) if base!='slogan' else np.ones((2,2),np.uint8)).astype(bool)
    rows=[];ys=[]
    for y in range(a,b):
        sel=m[y,xr[0]:xr[1]]
        if sel.sum()>20: rows.append(np.median(F[y,xr[0]:xr[1]][sel],axis=0)); ys.append(y)
    ys=np.array(ys,float); rows=np.array(rows)
    t=(ys-ys.min())/(ys.max()-ys.min())
    deg=4 if base!='slogan' else 1
    coef=[np.polyfit(t,rows[:,c],deg).tolist() for c in range(3)]
    out[name]={'y0':float(ys.min()),'y1':float(ys.max()),'coef':coef}
    print(name, rows[0].round(), rows[len(rows)//2].round(), rows[-1].round())
json.dump(out,open('/root/txt/text_colors.json','w'))
