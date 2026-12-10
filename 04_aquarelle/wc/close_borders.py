import os
import numpy as np, cv2, sys
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)))); from regions_lib import load, regions
from thin import thinning
def endpoints(L,R=30):
    H,W=L.shape
    sk=thinning(L)
    nb=cv2.filter2D(sk.astype(np.uint8),-1,np.ones((3,3),np.uint8),borderType=cv2.BORDER_CONSTANT)-sk
    ep=sk&(nb==1); ys,xs=np.nonzero(ep); out=[]
    for y,x in zip(ys,xs):
        y0,y1=max(0,y-R),min(H,y+R); x0,x1=max(0,x-R),min(W,x+R)
        yy,xx=np.nonzero(sk[y0:y1,x0:x1]); pts=np.stack([xx+x0,yy+y0],1).astype(float)
        if len(pts)<5: continue
        c=pts.mean(0); _,_,vt=np.linalg.svd(pts-c); v=vt[0]
        if np.dot(np.array([x,y])-c,v)<0: v=-v
        out.append((x,y,v))
    return out
def ray_border(x,y,v,W,H):
    ts=[]
    if v[0]>1e-6: ts.append(((W-1-x)/v[0],'right'))
    if v[0]<-1e-6: ts.append(((0-x)/v[0],'left'))
    if v[1]>1e-6: ts.append(((H-1-y)/v[1],'bottom'))
    if v[1]<-1e-6: ts.append(((0-y)/v[1],'top'))
    ts=[t for t in ts if t[0]>=0]
    return min(ts) if ts else (None,None)
def close_to_borders(L, maxd=0.09, exclude=()):
    H,W=L.shape; B=L.copy(); S=max(H,W); added=[]
    for x,y,v in endpoints(L):
        t,side=ray_border(x,y,v,W,H)
        if t is None or t<=1 or t>maxd*S or side in exclude: continue
        ex,ey=x+t*v[0],y+t*v[1]
        cv2.line(B,(int(x),int(y)),(int(round(ex)),int(round(ey))),True,5)
        added.append((round(x/W,3),round(y/H,3),side,round(ex/W,3),round(ey/H,3)))
    return B,added
if __name__=='__main__':
    L=load(sys.argv[1]); B,added=close_to_borders(L)
    for a in added: print(a)
    reg,nr=regions(B); print('regions',nr)
    np.save(f'{sys.argv[2]}_barrier.npy',B)
