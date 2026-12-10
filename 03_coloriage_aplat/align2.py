"""Variante d'align.py : recherche d'abord l'échelle et la translation par corrélation (template matching),
puis affine par ECC. Utile quand l'encrage line-art recadre ou agrandit la composition d'origine."""
import cv2, numpy as np, sys, os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from align import *
def align2(n):
    ref,ink=load_small(n); H,W=ref.shape[:2]
    a,b=feats(ink,ref,sg=4)
    # shrink for search
    f=0.5 if max(W,H)>800 else 1.0
    a_s=cv2.resize(a,None,fx=f,fy=f,interpolation=cv2.INTER_AREA); b_s0=cv2.resize(b,None,fx=f,fy=f,interpolation=cv2.INTER_AREA)
    ph,pw=a_s.shape[0]//2,a_s.shape[1]//2
    ap=cv2.copyMakeBorder(a_s,ph,ph,pw,pw,cv2.BORDER_CONSTANT,value=0)
    best=(-1,None)
    for s in np.arange(0.8,2.1,0.1):
        bs=cv2.resize(b_s0,None,fx=s,fy=s,interpolation=cv2.INTER_AREA)
        if bs.shape[0]>=ap.shape[0] or bs.shape[1]>=ap.shape[1] or bs.shape[0]<0.5*a_s.shape[0] or bs.shape[1]<0.5*a_s.shape[1]: continue
        r=cv2.matchTemplate(ap,bs,cv2.TM_CCOEFF_NORMED)
        _,mx,_,loc=cv2.minMaxLoc(r)
        if mx>best[0]: best=(mx,(s,loc))
    mx,(s,loc)=best
    # ref pt p (full coords at ref-res) -> lineart: s*p + (loc - pad)/f   (b_s0 = f*p, bs = s*f*p, position in a_s = bs_pos+loc-pad)
    tx=(loc[0]-pw)/f; ty=(loc[1]-ph)/f
    M=np.array([[s,0,tx],[0,s,ty]],np.float32)
    cc=0
    for sc in (4,2,1):
        aa=cv2.resize(a,(W//sc,H//sc),interpolation=cv2.INTER_AREA); bb=cv2.resize(b,(W//sc,H//sc),interpolation=cv2.INTER_AREA)
        Ms=M.copy(); Ms[:,2]/=sc
        try: cc,Ms=cv2.findTransformECC(bb,aa,Ms,cv2.MOTION_AFFINE,(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,300,1e-7),None,5)
        except cv2.error: break
        M=Ms.copy(); M[:,2]*=sc
    return M,cc,mx,ref,ink
if __name__=='__main__':
    for n in sys.argv[1:]:
        M,cc,mx,ref,ink=align2(n); H,W=ref.shape[:2]
        print(n,'tm',round(mx,2),'cc',round(float(cc),2),np.round(M,2).tolist())
        w=cv2.warpAffine(ref,M,(W,H),borderValue=(128,128,128))
        ov=np.minimum(w,cv2.cvtColor((ink*255).astype('uint8'),cv2.COLOR_GRAY2BGR))
        ov=cv2.resize(ov,None,fx=600/W,fy=600/W)
        os.makedirs(os.path.join(chemins.COLOR,'_controle'),exist_ok=True)
        cv2.imwrite(os.path.join(chemins.COLOR,'_controle',f'ov2_{n}.jpg'),ov)
