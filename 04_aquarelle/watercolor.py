"""Aquarelle par code pour les encrages simples (Sans étoile, ép. 2 test).
Étapes :
 1. Charger l'encrage 1-bit, réduire à ~2000 px sur le grand côté.
 2. Barrière de segmentation = encrage + prolongement (invisible) des traits coupés par les bords bas/côtés.
 3. Segmentation « bille roulante » : on érode le blanc d'un rayon r (la bille ne passe pas par les trous < 2r),
    on étiquette, puis on réattribue chaque pixel blanc à l'étiquette la plus proche.
 4. Couleurs assignées à la main, zone par zone (voir PALETTES), + masques polygones pour les masses de cheveux
    dessinées en mèches ouvertes (queue-de-cheval de Taïwo, twists de Sacha).
 5. Effets aquarelle : éclaircissement, bruit basse fréquence, bords de zone assombris, débord irrégulier,
    granulation + papier, ombre en lavis directionnel, reflets réservés, fond en lavis, trait remultiplié adouci.
Usage : python watercolor.py [c36 c02]
"""
import numpy as np, sys, os, cv2
from PIL import Image
from scipy import ndimage as ndi
HERE=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,os.path.join(HERE,'wc')); from regions_lib import load
from close_borders import close_to_borders
sys.path.insert(0,os.path.join(HERE,'..','config')); import chemins
import json
# Entrées : encrages simples <nom>_simple.png dans IN_DIR ; sorties : <nom>_aquarelle.png dans OUT_DIR
IN_DIR=os.environ.get('IN_DIR',chemins.LINEART)
OUT_DIR=os.environ.get('OUT_DIR',chemins.AQUARELLE)
# Paramètres de couleurs et de zones par case : config/couleurs_ep2_test.json (s'il existe, il remplace P et PANELS ci-dessous)
CONFIG_JSON=os.environ.get('COULEURS_JSON',os.path.join(chemins.CONFIG,'couleurs_ep2_test.json'))
Image.MAX_IMAGE_PIXELS=None

def hexc(h): return np.array([int(h[i:i+2],16) for i in (0,2,4)],np.float32)

# ---------------- palettes (couleurs « pigment », éclaircies ensuite) ----------------
P = dict(
  taiwo_skin=hexc('6e4630'), taiwo_hair=hexc('221d22'),
  sacha_skin=hexc('b07a52'), sacha_hair=hexc('2c2428'),
  sacha_hoodie=hexc('a49cae'), taiwo_top=hexc('3c4370'),
  star=hexc('f2c23a'), bronze=hexc('b07a3a'), pants=hexc('3a3a46'),
  shoe=hexc('f1ece2'), sole=hexc('d8cfbf'),
  wall=hexc('d9b48c'), floor=hexc('c79d74'), night=hexc('2b3766'), moon=hexc('f3e3a8'),
)
PANELS = {
 'c36': dict(src='ep2_36_closeup_simple.png', out='ep2_36_aquarelle.png', ball=10,
   labels={1:'bg', 3:'taiwo_hair', 6:'sacha_hair', 9:'taiwo_skin', 17:'taiwo_skin', 19:'sacha_skin',
           32:'taiwo_top', 33:'taiwo_top', 34:'sacha_hoodie', 35:'taiwo_skin', 37:'sacha_skin',
           38:'bg', 41:'sacha_hoodie', 42:'taiwo_top'},
   polys={'taiwo_hair': [[(0.176,0.080),(0.190,0.058),(0.214,0.044),(0.238,0.030),(0.262,0.032),(0.283,0.046),
                          (0.300,0.064),(0.292,0.076),(0.282,0.082),(0.274,0.088),(0.267,0.100),
                          (0.261,0.112),(0.259,0.125),(0.257,0.140),(0.258,0.155),(0.254,0.165),
                          (0.250,0.175),(0.246,0.185),(0.244,0.195),(0.242,0.210),(0.241,0.225),
                          (0.241,0.240),(0.242,0.252),(0.244,0.265),(0.246,0.278),(0.248,0.290),
                          (0.251,0.300),(0.254,0.312),(0.257,0.325),(0.259,0.338),(0.260,0.350),
                          (0.258,0.362),(0.255,0.372),(0.251,0.382),(0.244,0.392),(0.234,0.400),(0.205,0.404),
                          (0.180,0.400),(0.158,0.388),(0.150,0.372),(0.150,0.345),(0.156,0.315),
                          (0.162,0.296),(0.150,0.300),(0.138,0.312),(0.126,0.318),(0.120,0.300),
                          (0.121,0.276),(0.126,0.256),(0.134,0.242),(0.143,0.230),(0.150,0.222),
                          (0.140,0.204),(0.130,0.192),(0.122,0.184),(0.128,0.172),(0.140,0.160),
                          (0.150,0.146),(0.158,0.132),(0.164,0.116),(0.172,0.096)]]},
   bg='closeup'),
 'c02': dict(src='ep2_02_prison_simple.png', out='ep2_02_aquarelle.png', ball=6,
   labels={1:'wall', 128:'floor', 2:'night', 4:'wall', 60:'wall',
           11:'sacha_hair', 35:'sacha_hair', 46:'sacha_skin', 104:'sacha_skin',
           103:'sacha_hoodie', 105:'sacha_hoodie', 106:'sacha_hoodie', 108:'sacha_hoodie',
           110:'bronze', 112:'bronze', 107:'bronze',
           119:'sacha_skin', 111:'sacha_skin',
           118:'pants', 122:'pants',
           129:'sacha_skin', 135:'sacha_skin', 138:'sacha_skin',
           131:'shoe', 140:'shoe', 142:'sole', 143:'sole'},
   polys={},
   compfill={'sacha_hair_bg': dict(r=4, sel=[[(0.150,0.300),(0.150,0.200),(0.200,0.170),(0.260,0.140),(0.340,0.128),
                          (0.420,0.140),(0.480,0.170),(0.520,0.220),(0.510,0.270),(0.440,0.262),
                          (0.360,0.270),(0.290,0.275),(0.280,0.330),(0.200,0.325)]])},
   bg='prison'),
}
LIGHTEN = {'bg':0.0,'wall':0.25,'floor':0.25,'night':0.05,'taiwo_hair':0.12,'sacha_hair':0.12,
           'taiwo_skin':0.18,'sacha_skin':0.22,'sacha_hoodie':0.25,'taiwo_top':0.18,'star':0.0,
           'bronze':0.2,'pants':0.15,'shoe':0.1,'sole':0.1}

def _keys_int(d):
    return {(int(k) if isinstance(k,str) and k.isdigit() else k): v for k,v in d.items()}

def load_config(path=CONFIG_JSON):
    """Charge palette + réglages par case depuis le JSON (tuples de points reconvertis)."""
    global P, PANELS, LIGHTEN
    if not os.path.exists(path): return
    c=json.load(open(path,encoding='utf-8'))
    P={k:hexc(v) for k,v in c['palette'].items()}
    LIGHTEN=c.get('eclaircissement',LIGHTEN)
    panels={}
    for name,cfg in c['cases'].items():
        cfg=dict(cfg)
        cfg['labels']={int(k):v for k,v in cfg.get('labels',{}).items()}
        cfg['polys']={m:[[tuple(pt) for pt in poly] for poly in polys] for m,polys in cfg.get('polys',{}).items()}
        if 'compfill' in cfg:
            cfg['compfill']={m:dict(r=cf['r'],sel=[[tuple(pt) for pt in poly] for poly in cf['sel']]) for m,cf in cfg['compfill'].items()}
        if 'blush' in cfg: cfg['blush']=[tuple(b) for b in cfg['blush']]
        panels[name]=cfg
    PANELS=panels
    return c

_CFG_JSON=load_config()
EFFETS=dict((_CFG_JSON or {}).get('effets',{}))
if 'taille_travail_px' in EFFETS: EFFETS['size']=EFFETS.pop('taille_travail_px')
EFFETS={k:v for k,v in EFFETS.items() if isinstance(v,(int,float))}

def noise(H,W,scale,seed):
    rng=np.random.RandomState(seed)
    n=rng.rand(max(2,int(H/scale))+2, max(2,int(W/scale))+2).astype(np.float32)
    n=cv2.resize(n,(W,H),interpolation=cv2.INTER_CUBIC)
    return np.clip(n,0,1)

def segment(L, ball):
    B,_=close_to_borders(L,exclude=('top',))
    dt=ndi.distance_transform_edt(~B)
    core=dt>ball; lab,n=ndi.label(core)
    idx=ndi.distance_transform_edt(~core,return_distances=False,return_indices=True)
    labf=lab[idx[0],idx[1]]; labf[B]=0
    return labf,B

def star_holes(L):
    H,W=L.shape
    cnts,hier=cv2.findContours(L.astype(np.uint8),cv2.RETR_CCOMP,cv2.CHAIN_APPROX_SIMPLE)
    out=[]
    for i,c in enumerate(cnts):
        if hier[0][i][3]!=-1:
            m=np.zeros((H,W),np.uint8); cv2.drawContours(m,[c],-1,1,-1)
            a=m.sum()/(H*W)
            if 0.0002<a<0.002:
                x,y,w,h=cv2.boundingRect(c)
                if 0.6<w/max(h,1)<1.6: out.append(m.astype(bool))
    return out

def poly_mask(H,W,polys):
    m=np.zeros((H,W),np.uint8)
    for p in polys: cv2.fillPoly(m,[np.array([(x*W,y*H) for x,y in p],np.int32)],1)
    return m.astype(bool)

def comp_fill(L, sel, r):
    """color white components (closed by dilating the ink by r) that lie >85% inside the selector polygon"""
    H,W=L.shape
    k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1)) if r>0 else None
    dil=cv2.dilate(L.astype(np.uint8),k).astype(bool) if r>0 else L
    lab,n=ndi.label(~dil)
    keep=np.zeros((H,W),bool)
    for kk in range(1,n+1):
        m=lab==kk
        if m.sum()<3: continue
        if (m&sel).sum()/m.sum()>0.85: keep|=m
    if r>0: keep=cv2.dilate(keep.astype(np.uint8),k).astype(bool)
    return keep&~L

def watercolor(name, tune=None):
    cfg=PANELS[name]; tune=dict(EFFETS,**(tune or {}))
    L=load(cfg['src'] if os.path.isabs(cfg['src']) else os.path.join(IN_DIR,cfg['src']),tune.get('size',2000)); H,W=L.shape; S=max(H,W)
    lab,B=segment(L,cfg['ball'])
    n=lab.max()+1
    # material id per label
    mats=sorted(set(P.keys())|{'bg'}); mid={m:i for i,m in enumerate(mats)}
    lut=np.full(n,mid['bg'],np.int32)
    for k,v in cfg['labels'].items():
        if k<n: lut[k]=mid[v]
    extra=B&~L
    if extra.any():
        idx=ndi.distance_transform_edt(extra,return_distances=False,return_indices=True)
        lab=lab[idx[0],idx[1]]
    M=lut[lab]
    for mat,polys in cfg['polys'].items():
        pm=poly_mask(H,W,polys)
        if mat.endswith('_bg'):
            pm&=(M==mid['bg'])|(M==mid['wall']); mat=mat[:-3]
        M[pm]=mid[mat]
    for mat,cf in cfg.get('compfill',{}).items():
        sel=poly_mask(H,W,cf['sel'])
        km=comp_fill(L,sel,cf['r'])
        if mat.endswith('_bg'):
            km&=(M==mid['bg'])|(M==mid['wall']); mat=mat[:-3]
        M[km]=mid[mat]
    stars=star_holes(L)
    for s in stars:
        if name=='c02':
            # prison: only the moons inside the night-blue window (no wrist stars in this panel)
            if (M[s]==mid['night']).mean()>0.5: M[s]=mid['moon']
        else:
            M[s]=mid['star']
    # base pigment colours
    pig=np.zeros((len(mats),3),np.float32)
    for m_,i in mid.items():
        c=P.get(m_,np.array([255,255,255],np.float32))
        t=LIGHTEN.get(m_,0.2); pig[i]=c*(1-t)+255*t
    # ---------- background washes ----------
    yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
    bgimg=np.full((H,W,3),255,np.float32)
    if cfg['bg']=='prison':
        g=(yy/H)  # top lighter, bottom warmer
        top=hexc('f6ecdc'); bot=hexc('e2c39c')
        bgimg=top*(1-g[...,None])+bot*g[...,None]
        bgimg*= 1-0.06*noise(H,W,S/6,11)[...,None]
    else:
        base=hexc('fbf7ef'); bgimg[:]=base
        # golden halo around hands/stars
        cx,cy=0.50*W,0.80*H
        d=np.sqrt(((xx-cx)/(0.32*W))**2+((yy-cy)/(0.32*W))**2)
        halo=np.clip(1-d,0,1)**1.6
        gold=hexc('f6d98a')
        bgimg=bgimg*(1-0.55*halo[...,None])+gold*(0.55*halo[...,None])
        # faint cool wash in corners
        dc=np.sqrt(((xx-0.5*W)/(0.7*W))**2+((yy-0.3*H)/(0.7*H))**2)
        cool=np.clip(dc-0.5,0,1)*0.25
        bgimg=bgimg*(1-cool[...,None])+hexc('dfe6ee')*cool[...,None]
    isbg=M==mid['bg']
    img=pig[M]
    img[isbg]=bgimg[isbg]
    # ---------- low-frequency uneven wash ----------
    n1=noise(H,W,S/9,1); n2=noise(H,W,S/22,2)
    wash=0.6*n1+0.4*n2
    amp=tune.get('wash',0.16)
    f=1-amp*(wash-0.5)*2*0.5   # +-amp/2
    img=img*f[...,None] + 255*(1-f[...,None])*0.0
    # saturation variation
    hsv=cv2.cvtColor(np.clip(img,0,255).astype(np.uint8),cv2.COLOR_RGB2HSV).astype(np.float32)
    sat=0.85+0.35*noise(H,W,S/14,3)
    hsv[...,1]=np.clip(hsv[...,1]*sat,0,255)
    img=cv2.cvtColor(hsv.astype(np.uint8),cv2.COLOR_HSV2RGB).astype(np.float32)
    # ---------- edge darkening (pooling at zone borders) ----------
    edge=np.zeros((H,W),bool)
    edge[:,:-1]|=M[:,:-1]!=M[:,1:]; edge[:-1,:]|=M[:-1,:]!=M[1:,:]
    edge|=L
    de=ndi.distance_transform_edt(~edge)
    ew=S*tune.get('edge_w',0.012)
    ed=np.exp(-(de/ew)**2)*tune.get('edge_amp',0.16)
    ed*= (0.5+noise(H,W,S/30,4))  # irregular
    img=img*(1-ed[...,None])
    # ---------- directional soft shadow wash ----------
    # shadow side = lower-right of each zone: use distance from "lit" boundary
    sh=np.zeros((H,W),np.float32)
    for m_,i in mid.items():
        if m_ in ('bg','wall','floor','night','star'): continue
        m=M==i
        if m.sum()<50: continue
        # shift mask toward upper-left; the part not covered = shadow side
        off=int(S*0.012)
        shifted=np.zeros_like(m); shifted[:H-off,:W-off]=m[off:,off:]
        side=m&~shifted
        d=ndi.distance_transform_edt(~side)
        s=np.exp(-(d/(S*0.035))**2)*m
        sh=np.maximum(sh,s)
    sh*= (0.6+0.8*noise(H,W,S/18,5))
    img=img*(1-tune.get('shadow',0.14)*sh[...,None])
    # ---------- reserved highlights on hair and cheeks ----------
    hl=np.zeros((H,W),np.float32)
    for m_ in ('taiwo_hair','sacha_hair'):
        m=M==mid[m_]
        if not m.any(): continue
        ys,xs=np.nonzero(m)
        cx,cy=xs.mean(),ys.mean()-0.25*(ys.max()-ys.min())
        rx,ry=0.35*(xs.max()-xs.min()),0.18*(ys.max()-ys.min())
        e=np.exp(-(((xx-cx)/rx)**2+((yy-cy)/ry)**2)*1.5)
        streak=0.6+0.4*np.sin((xx*0.9+yy*0.4)/(S*0.01))
        hl=np.maximum(hl,e*m*streak)
    img=img*(1-tune.get('hl',0.2)*hl[...,None])+255*tune.get('hl',0.2)*hl[...,None]
    # ---------- blush on Sacha's cheeks ----------
    blush_c=cfg.get('blush',[(0.665,0.435)] if name=='c36' else [(0.31,0.335),(0.455,0.335)])
    bl=np.zeros((H,W),np.float32)
    for (bx,by) in blush_c:
        e=np.exp(-(((xx-bx*W)/(0.035*S))**2+((yy-by*H)/(0.022*S))**2))
        bl=np.maximum(bl,e)
    bl*= (M==mid['sacha_skin'])
    pink=hexc('e58a8a')
    img=img*(1-0.45*bl[...,None])+pink*(0.45*bl[...,None])
    # ---------- irregular bleed beyond the lines ----------
    # expand painted zones a little into the background, irregularly
    painted=~isbg
    dpb,ind=ndi.distance_transform_edt(~painted,return_indices=True)
    bn=noise(H,W,S/40,6)
    bleed_w=S*tune.get('bleed',0.006)
    bleed=(~painted)&(dpb<bleed_w*(0.2+1.6*bn))
    near=img[ind[0],ind[1]]
    bl_strength=np.clip(1-dpb/np.maximum(bleed_w*(0.2+1.6*bn),1e-3),0,1)*0.55
    m=bleed
    img[m]=img[m]*(1-bl_strength[m,None])+near[m]*bl_strength[m,None]
    # colour also under the ink lines (fill ink pixels with nearest colour)
    ii=ndi.distance_transform_edt(L,return_distances=False,return_indices=True)
    img[L]=img[ii[0],ii[1]][L]
    # ---------- granulation + paper ----------
    g=noise(H,W,S/350,7); g2=noise(H,W,S/120,8)
    gran=0.955+0.045*g
    paper=0.975+0.025*g2
    img=img*gran[...,None]*paper[...,None]
    # paper tint
    img=img*np.array([1.0,0.995,0.985],np.float32)
    # ---------- ink on top, softened to very dark grey ----------
    ink_soft=cv2.GaussianBlur(L.astype(np.float32),(0,0),S/2500)
    ink_col=np.array([38,34,36],np.float32)
    a=np.clip(ink_soft,0,1)[...,None]*0.92
    img=img*(1-a)+ink_col*a
    out=np.clip(img,0,255).astype(np.uint8)
    os.makedirs(OUT_DIR,exist_ok=True)
    Image.fromarray(out).save(os.path.join(OUT_DIR,cfg['out']),dpi=(300,300))
    # flat colour map for debugging
    flat=pig[M].astype(np.uint8); flat[L]=0
    os.makedirs(os.path.join(OUT_DIR,'_controle'),exist_ok=True)
    Image.fromarray(flat).resize((900,int(900*H/W))).save(os.path.join(OUT_DIR,'_controle',f'{name}_flat.jpg'))
    print(name,'ok',out.shape)

if __name__=='__main__':
    for nm in (sys.argv[1:] or ['c36','c02']):
        watercolor(nm)
