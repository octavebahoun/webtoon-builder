"""Coloriage en aplats « à la main par règles » pour les cases où l'encrage line-art ne correspond plus
à la case couleur d'origine (q27, q38, q43 : gros plans ; q40 : lance et sable).
Les couleurs sont attribuées d'après la forme, la taille et la position des zones.
Usage : python special.py q27 q38 q40 q43"""
import cv2, numpy as np, sys, os
_HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,_HERE)
sys.path.insert(0,os.path.join(_HERE,'..','config')); import chemins
from PIL import Image
from scipy import ndimage as ndi
Image.MAX_IMAGE_PIXELS=None
SKIN=(96,58,38); SHADOW=(66,38,26); HAIR=(22,17,20); AMBER=(205,150,60); SCL=(240,232,215)
def regions(L):
    Hf,Wf=L.shape; r=max(2,int(round(Wf/1280*0.8*1)))
    ink_d=ndi.binary_dilation(L,structure=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1)).astype(bool))
    reg,nr=ndi.label(~ink_d); return reg,nr
def feats(reg,nr):
    objs=ndi.find_objects(reg); area=np.bincount(reg.ravel(),minlength=nr+1)
    F={}
    for i,sl in enumerate(objs,1):
        if sl is None: continue
        h=sl[0].stop-sl[0].start; w=sl[1].stop-sl[1].start
        F[i]=dict(a=area[i],h=h,w=w,ext=area[i]/(h*w),cy=(sl[0].start+sl[0].stop)/2,cx=(sl[1].start+sl[1].stop)/2,sl=sl)
    return F
def closeup(reg,nr,Hf,Wf):
    F=feats(reg,nr); tot=Hf*Wf; col=np.zeros((nr+1,3),np.uint8); col[:]=SKIN
    iris=[]; bigid=max(F,key=lambda k:F[k]['a'])
    for i,f in F.items():
        ar=f['a']/tot; asp=f['w']/f['h']
        if i!=bigid and ar>0.003 and (f['ext']<0.5 or f['cx']/Wf<0.18 or f['cx']/Wf>0.88): col[i]=HAIR
        elif (f['h']/f['w']>=3 or f['w']/f['h']>=3) and f['ext']<0.5 and ar>0.0003: col[i]=HAIR
        elif f['ext']<0.28 and ar>0.0005: col[i]=HAIR
        elif ar<0.004: col[i]=SHADOW
        if 0.5<asp<2.0 and f['ext']>0.4 and 0.0003<ar<0.02:
            m=(reg[f['sl']]==i); holes=ndi.binary_fill_holes(m)&~m
            if holes.sum()>0.015*f['a'] and holes.sum()<0.4*f['a']: iris.append(i); col[i]=AMBER
    # sclera: small regions touching iris
    for i in iris:
        sl=F[i]['sl']; pad=60
        y0,y1=max(0,sl[0].start-pad),min(Hf,sl[0].stop+pad); x0,x1=max(0,sl[1].start-pad),min(Wf,sl[1].stop+pad)
        sub=reg[y0:y1,x0:x1]; m=ndi.binary_dilation(sub==i,iterations=40)
        for j in np.unique(sub[m]):
            if j==0 or j==i or j not in F: continue
            if F[j]['a']/tot<0.02 and not (col[j]==AMBER).all(): col[j]=SCL
    return col
def q40(reg,nr,Hf,Wf):
    F=feats(reg,nr); tot=Hf*Wf
    col=np.zeros((nr+1,3),np.uint8); col[:]=(252,249,242)
    big=max(F,key=lambda k:F[k]['a'])
    yy,xx=np.mgrid[0:Hf:8,0:Wf:8]
    sand=(245,230,200); wood=(142,96,56); gold=(214,168,58); pants=(236,228,208); foot=(120,78,52); strap=(168,128,84); rock=(222,206,178)
    p0=np.array([0.21*Wf,0.68*Hf]); p1=np.array([0.94*Wf,0.43*Hf]); d=p1-p0
    def dline(cx,cy):
        t=np.clip(((cx-p0[0])*d[0]+(cy-p0[1])*d[1])/(d@d),0,1); px=p0+t*d
        return np.hypot(cx-px[0],cy-px[1]),t
    for i,f in F.items():
        if i==big: continue
        ar=f['a']/tot; fy=f['cy']/Hf; fx=f['cx']/Wf
        dist,t=dline(f['cx'],f['cy'])
        if dist<0.035*Hf and 0.05<fx<1 and fy>0.3 and ar>0.0002 and ar<0.05:
            col[i]= gold if t>0.8 else (strap if t<0.08 else wood)
        elif fy<0.36:
            col[i]= pants if fy<0.09 and ar>0.003 else (strap if ar<0.0008 else foot)
        else: col[i]=rock
    return col,big,sand
def run(n):
    L=np.asarray(Image.open(os.path.join(chemins.LINEART,f'{n}_lineart.png')).convert('L'))<128
    Hf,Wf=L.shape; reg,nr=regions(L)
    if n=='q40':
        col,big,sand=q40(reg,nr,Hf,Wf)
    else: col=closeup(reg,nr,Hf,Wf)
    EYES={'q43':[(0.305,0.59),(0.72,0.795)],'q27':[(0.594,0.635),(0.30,0.87)]}
    for (fx,fy) in EYES.get(n,[]):
        y,x=int(fy*Hf),int(fx*Wf); win=reg[max(0,y-80):y+80,max(0,x-80):x+80]
        ids=[k for k in np.unique(win) if k>0 and k!=reg.max()]
        # pick smallest non-hair compact region in window that is not the biggest region
        F=feats(reg,nr); big=max(F,key=lambda k:F[k]['a'])
        cand=[k for k in ids if k!=big and (col[k]!=np.array(HAIR)).any() and F[k]['a']/(Hf*Wf)>0.0004]
        cand.sort(key=lambda k:(F[k]['cx']-x)**2+(F[k]['cy']-y)**2)
        for k in cand[:1]: col[k]=(224,178,92)
    img=col[reg]
    if n=='q40':
        yy,xx=np.mgrid[0:Hf,0:Wf]
        m=(((xx-0.5*Wf)/(0.49*Wf))**2+((yy-0.79*Hf)/(0.15*Hf))**2<1)&(reg==big)
        # also sand under spear region leaks: keep
        img[m]=sand
    ii=ndi.distance_transform_edt(reg==0,return_distances=False,return_indices=True)
    img=img[ii[0],ii[1]]; img[L]=0
    Image.fromarray(img).save(os.path.join(chemins.COLOR,f'{n}_color.png'),dpi=(300,300),optimize=True)
    t=Image.fromarray(img);t.thumbnail((1000,1000));t.save(os.path.join(chemins.COLOR,'_controle',f's_{n}.jpg'))
if __name__=="__main__":
    os.makedirs(chemins.COLOR,exist_ok=True); os.makedirs(os.path.join(chemins.COLOR,'_controle'),exist_ok=True)
    for n in sys.argv[1:]: run(n); print(n,flush=True)
