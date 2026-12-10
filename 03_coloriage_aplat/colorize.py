"""Coloriage en aplats par code (sans génération) : la palette vient de la case couleur v2 d'origine,
alignée sur l'encrage line-art ; chaque zone blanche fermée reçoit sa couleur dominante, les grandes zones
mélangées sont découpées, puis la couleur est prolongée sous le trait et le trait noir remis par-dessus.
Usage : python colorize.py q01 q02 ... cover_art"""
import cv2, numpy as np, sys, os, time
from PIL import Image
from scipy import ndimage as ndi
_HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,_HERE)
sys.path.insert(0,os.path.join(_HERE,'..','config')); import chemins
from align import align, paths, names
Image.MAX_IMAGE_PIXELS=None
K=18
def run(n, out):
    t=time.time()
    M,cc,ref,ink_s=align(n)
    h,w=ref.shape[:2]
    lp,_=paths(n)
    L=np.asarray(Image.open(lp).convert('L'))<128
    Hf,Wf=L.shape; sx=Wf/w; sy=Hf/h
    wr=cv2.warpAffine(ref,M,(w,h),borderMode=cv2.BORDER_REPLICATE,flags=cv2.INTER_CUBIC)
    wr=cv2.medianBlur(wr,5)
    # palette
    lab=cv2.cvtColor(wr,cv2.COLOR_BGR2LAB).reshape(-1,3).astype(np.float32)
    idx=np.random.RandomState(0).choice(len(lab),min(len(lab),200000),replace=False)
    cv2.setRNGSeed(1)
    _,_,cent=cv2.kmeans(lab[idx],K,None,(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_MAX_ITER,50,0.5),3,cv2.KMEANS_PP_CENTERS)
    d=((lab[:,None,:]-cent[None])**2).sum(2); cls=d.argmin(1).reshape(h,w).astype(np.uint8)
    # centroid in BGR = mean of pixels of the class
    wr_f=wr.reshape(-1,3); cf=cls.reshape(-1)
    pal=np.zeros((K,3),np.float32)
    for c in range(K):
        m=cf==c
        pal[c]=np.median(wr_f[m],0) if m.any() else 255
    pal_rgb=pal[:,::-1].astype(np.uint8)
    # regions
    r=max(2,int(round(sx*0.8)))
    ink_d=ndi.binary_dilation(L,structure=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1)).astype(bool))
    reg,nr=ndi.label(~ink_d)
    clsF=cv2.resize(cls,(Wf,Hf),interpolation=cv2.INTER_NEAREST)
    nz=reg>0
    cnt=np.bincount((reg[nz].astype(np.int64)*K+clsF[nz]),minlength=(nr+1)*K).reshape(nr+1,K)
    tot=cnt.sum(1); dom=cnt.argmax(1); share=cnt.max(1)/np.maximum(tot,1)
    final=np.zeros((nr+1,),np.uint8); final[:]=dom  # class per region
    out_cls=np.zeros((Hf,Wf),np.uint8)
    lutc=dom.astype(np.uint8)
    out_cls=lutc[reg]
    # split non-dominant big regions
    objs=ndi.find_objects(reg)
    nsplit=0
    minfrag=int(0.0006*Wf*Hf)
    for i,sl in enumerate(objs,1):
        if sl is None or tot[i]<minfrag*2 or share[i]>=0.80: continue
        # classes with meaningful presence
        present=[c for c in range(K) if cnt[i,c]>=0.04*tot[i] and cnt[i,c]>=minfrag/2]
        if len(present)<2: continue
        nsplit+=1
        y0,y1,x0,x1=sl[0].start,sl[0].stop,sl[1].start,sl[1].stop
        m=(reg[sl]==i)
        ry0,ry1=int(y0/sy),min(h,int(np.ceil(y1/sy))+1); rx0,rx1=int(x0/sx),min(w,int(np.ceil(x1/sx))+1)
        crop=cls[ry0:ry1,rx0:rx1]
        P=np.zeros((len(present),y1-y0,x1-x0),np.float32)
        for k,c in enumerate(present):
            oh=cv2.GaussianBlur((crop==c).astype(np.float32),(0,0),1.0)
            big=cv2.resize(oh,(int(round((rx1-rx0)*sx)),int(round((ry1-ry0)*sy))),interpolation=cv2.INTER_LINEAR)
            oy=int(round(y0-ry0*sy)); ox=int(round(x0-rx0*sx))
            big=big[oy:oy+(y1-y0),ox:ox+(x1-x0)]
            if big.shape!=P[k].shape:
                big=np.pad(big,((0,P[k].shape[0]-big.shape[0]),(0,P[k].shape[1]-big.shape[1])),mode='edge')
            P[k]=big
        arg=P.argmax(0)
        pc=np.array(present,np.uint8)[arg]
        # remove small fragments
        bad=np.zeros(m.shape,bool)
        for c in present:
            lc,nc=ndi.label((pc==c)&m)
            if nc:
                ar=ndi.sum(np.ones_like(lc),lc,range(1,nc+1))
                bad|=np.isin(lc,np.flatnonzero(ar<minfrag)+1)
        if bad.any() and (~bad&m).any():
            ii=ndi.distance_transform_edt(bad|~m,return_distances=False,return_indices=True)
            pc=pc[ii[0],ii[1]]
        sub=out_cls[sl]; sub[m]=pc[m]
    # color image of regions, then fill under ink by nearest
    colimg=pal_rgb[out_cls]
    bgmask=reg==0
    ii=ndi.distance_transform_edt(bgmask,return_distances=False,return_indices=True)
    colimg=colimg[ii[0],ii[1]]
    colimg[L]=0
    Image.fromarray(colimg).save(out,dpi=(300,300),optimize=True)
    print(n,'cc=%.2f'%cc,'regions',nr,'split',nsplit,'%.0fs'%(time.time()-t),flush=True)
if __name__=='__main__':
    os.makedirs(chemins.COLOR,exist_ok=True)
    for n in sys.argv[1:]:
        run(n,os.path.join(chemins.COLOR,f'{n}_color.png'))
