"""Carte des zones numérotées, avec la segmentation « bille roulante » de watercolor.py, pour choisir
les numéros de zones à colorier dans config/couleurs_ep2_test.json.
Usage : cd 04_aquarelle && python wc/labelmap.py <encrage.png> <prefixe_sortie> [rayon_bille]
  rayon_bille : 10 pour le gros plan c36, 6 pour la prison c02 (voir « ball » dans le JSON)."""
import os
import numpy as np, sys
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)))); from regions_lib import load, regions
from close_borders import close_to_borders
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi
L=load(sys.argv[1]); o=sys.argv[2]
B,added=close_to_borders(L,exclude=('top',))
ball=float(sys.argv[3]) if len(sys.argv)>3 else 6
dt=ndi.distance_transform_edt(~B)
core=dt>ball; reg,nr=ndi.label(core)
idx=ndi.distance_transform_edt(~core,return_distances=False,return_indices=True)
reg=reg[idx[0],idx[1]]; reg[B]=0
H,W=L.shape
np.save(f'{o}_reg.npy',reg)
rng=np.random.RandomState(3); cols=rng.randint(140,255,(nr+1,3)); cols[0]=0
img=cols[reg]; img[B]=0
pil=Image.fromarray(img.astype(np.uint8)); d=ImageDraw.Draw(pil)
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',26)
area=np.bincount(reg.ravel(),minlength=nr+1)
for i in range(1,nr+1):
    if area[i]<0.0006*H*W: continue
    dt=ndi.distance_transform_edt(reg==i); y,x=np.unravel_index(dt.argmax(),dt.shape)
    d.text((x,y),str(i),fill='black',font=font,anchor='mm',stroke_width=3,stroke_fill='white')
    print(i, round(area[i]/(H*W),4), round(x/W,3), round(y/H,3))
pil.save(f'{o}_labels.jpg',quality=88)
