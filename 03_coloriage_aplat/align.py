"""Alignement de la case couleur v2 d'origine sur l'encrage line-art (transformation affine, ECC).
Sert à transférer la palette de la version couleur vers le nouvel encrage.
Usage : python align.py [q01 q02 ...]   (écrit des superpositions de contrôle dans data/color/_controle/)"""
import cv2, numpy as np, sys, os
_HERE=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,os.path.join(_HERE,'..','config')); import chemins
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
def names(): return [f'q{i:02d}' for i in range(1,48)]+['cover_art']
def paths(n):
    # encrage 1-bit (à colorier)  +  case couleur v2 d'origine (référence de palette)
    return (os.path.join(chemins.LINEART,f'{n}_lineart.png'),
            os.path.join(chemins.REF_COLOR,f'{"cover_art_v2" if n=="cover_art" else n}.jpg'))
def feats(ink,ref,sg=3):
    a=cv2.GaussianBlur(1-ink,(0,0),sg)
    g=cv2.cvtColor(ref,cv2.COLOR_BGR2GRAY).astype(np.float32)/255
    gx=cv2.Sobel(g,cv2.CV_32F,1,0);gy=cv2.Sobel(g,cv2.CV_32F,0,1)
    b=cv2.GaussianBlur(np.sqrt(gx**2+gy**2),(0,0),sg)
    return (a/(a.max()+1e-6)).astype(np.float32),(b/(b.max()+1e-6)).astype(np.float32)
def load_small(n):
    lp,rp=paths(n); ref=cv2.imread(rp)
    im=Image.open(lp).convert('L'); W,H=im.size[0]//4,im.size[1]//4
    ref=cv2.resize(ref,(W,H),interpolation=cv2.INTER_CUBIC)
    im=im.resize((W,H),Image.BOX)
    return ref,np.asarray(im,dtype=np.float32)/255
def align(n):
    ref,ink=load_small(n); H,W=ref.shape[:2]
    a,b=feats(ink,ref)
    M=np.eye(2,3,dtype=np.float32); cc=0
    for s in (4,2,1):
        aa=cv2.resize(a,(W//s,H//s),interpolation=cv2.INTER_AREA); bb=cv2.resize(b,(W//s,H//s),interpolation=cv2.INTER_AREA)
        Ms=M.copy(); Ms[:,2]/=s
        try:
            cc,Ms=cv2.findTransformECC(bb,aa,Ms,cv2.MOTION_AFFINE,(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,300,1e-7),None,5)
        except cv2.error: break
        M=Ms.copy(); M[:,2]*=s
    return M,cc,ref,ink
if __name__=='__main__':
    os.makedirs(os.path.join(chemins.COLOR,'_controle'),exist_ok=True)
    for n in (sys.argv[1:] or names()):
        M,cc,ref,ink=align(n)
        print(n,round(float(cc),3),np.round(M,3).tolist(),flush=True)
        H,W=ref.shape[:2]
        w=cv2.warpAffine(ref,M,(W,H),borderMode=cv2.BORDER_REPLICATE)
        ov=(0.5*w+0.5*cv2.cvtColor((ink*255).astype('uint8'),cv2.COLOR_GRAY2BGR)).astype('uint8')
        ov=np.minimum(w, cv2.cvtColor((ink*255).astype('uint8'),cv2.COLOR_GRAY2BGR))
        cv2.imwrite(os.path.join(chemins.COLOR,'_controle',f'ov_{n}.jpg'),ov)
