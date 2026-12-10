import sys,os,torch,numpy as np
_HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,_HERE); import esr
sys.path.insert(0,os.path.join(_HERE,'..','config')); import chemins
from PIL import Image
from scipy import ndimage as ndi
Image.MAX_IMAGE_PIXELS=None
torch.set_num_threads(int(os.environ.get('NT','8')))
T=12
# map.txt : une ligne par case « nom  chemin_de_l_image_generee » (dossier courant par défaut)
MAP=os.environ.get('MAP','map.txt')
items=[l.split() for l in open(MAP) if l.strip()]
if len(sys.argv)>1: items=[i for i in items if i[0] in sys.argv[1:]]
m=esr.load('anime6B')
OUT_DIR=os.environ.get('OUT_DIR',chemins.LINEART); os.makedirs(OUT_DIR,exist_ok=True)
GEN_COPY=os.path.join(OUT_DIR,'_gen'); os.makedirs(GEN_COPY,exist_ok=True)
def orig(n):
    # rapport largeur/hauteur de référence : case couleur v2 si présente, sinon l'image générée elle-même
    ref=os.path.join(chemins.REF_COLOR,f'{"cover_art_v2" if n=="cover_art" else n}.jpg')
    if os.path.exists(ref): return Image.open(ref).size
    return Image.open(dict(items)[n]).size
for n,p in items:
    out=os.path.join(OUT_DIR,f'{n}_lineart.png')
    if os.path.exists(out) and len(sys.argv)==1: continue
    im=Image.open(p).convert('RGB'); im.save(os.path.join(GEN_COPY,f'{n}_gen.jpg'),quality=95)
    if n=='q43': im=im.crop((0,94,im.width,482))
    W,H=im.size; ow,oh=orig(n); r=ow/oh
    if abs(W/H-r)>0.01:
        g=np.asarray(im.convert('L'))<128
        if W/H<r: # too tall -> crop height
            h=round(W/r); prof=g.sum(1)
            if r>2.0: c=np.convolve(prof,np.ones(h),'valid'); y=int(np.argmax(c))
            else: y=(H-h)//2
            im=im.crop((0,y,W,y+h))
        else:
            w=round(H*r); prof=g.sum(0)
            if r<0.6 or n=='q43': c=np.convolve(prof,np.ones(w),'valid'); x=int(np.argmax(c))
            else: x=(W-w)//2
            im=im.crop((x,0,x+w,H))
    u=esr.upscale(m,im)
    g=np.asarray(u.convert('L'),dtype=np.float32)
    bg=ndi.gaussian_filter(ndi.maximum_filter(g,size=61),20)
    gn=np.clip(g/np.maximum(bg,1)*255,0,255)
    ink=ndi.binary_opening(gn<150,iterations=1)
    lab,k=ndi.label(ink)
    if k: ar=ndi.sum(ink,lab,range(1,k+1)); ink=np.concatenate([[False],ar>=120])[lab]
    inv=~ink; lab,k=ndi.label(inv)
    if k: ar=ndi.sum(inv,lab,range(1,k+1)); ink|=np.isin(lab,np.flatnonzero(ar<60)+1)
    d=ndi.distance_transform_edt(ink); core=d>T
    lab,k=ndi.label(core)
    if k: ar=ndi.sum(core,lab,range(1,k+1)); core=np.isin(lab,np.flatnonzero(ar>3000)+1)
    inner=ndi.binary_dilation(core,iterations=T)&ink
    di=ndi.distance_transform_edt(inner)
    res=(ink&~inner)|(inner&(di<=T))
    Image.fromarray(np.where(res,0,255).astype('uint8'),'L').convert('1',dither=Image.Dither.NONE).save(out,dpi=(300,300),optimize=True)
    print(n,u.size,round(res.mean(),3),flush=True)
