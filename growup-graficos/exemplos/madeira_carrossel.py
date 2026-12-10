import cv2, numpy as np
jobs={'Madeira_1':('0befbf48',[],(60,832,468)),
      'Madeira_2':('819034fd',[(18,290),(854,290)],(35,872,490)),
      'Madeira_3':('04b7def8',[(19,292),(855,292)],(50,876,493))}
for name,(f,arrows,(y0,cw,ch)) in jobs.items():
    im=cv2.imread(f'/mnt/user-data/uploads/{f}-image.jpg'); h,w=im.shape[:2]
    m=np.zeros((h,w),np.uint8)
    for (x,y) in arrows: cv2.circle(m,(x,y),14,255,-1)
    cv2.rectangle(m,(384,556),(492,578),255,-1)
    im=cv2.inpaint(im,m,6,cv2.INPAINT_TELEA)
    x0=(w-cw)//2
    cv2.imwrite(f'/home/claude/p2/{name}_clean.png',im[y0:y0+ch,x0:x0+cw])
    print(name,im[y0:y0+ch,x0:x0+cw].shape)
