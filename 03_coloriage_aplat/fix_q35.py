"""Correction manuelle de la case q35 (mains et gantelet doré) : couleurs attribuées zone par zone
par leur numéro d'étiquette, puis remplissage des taches blanches parasites enfermées.
Les numéros de zones sont propres à l'encrage de q35."""
import sys, os; _HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,_HERE)
sys.path.insert(0,os.path.join(_HERE,'..','config')); import chemins
import numpy as np, cv2
from PIL import Image
from scipy import ndimage as ndi
import special as S
Image.MAX_IMAGE_PIXELS=None
os.makedirs(chemins.COLOR,exist_ok=True); os.makedirs(os.path.join(chemins.COLOR,'_controle'),exist_ok=True)
L=np.asarray(Image.open(os.path.join(chemins.LINEART,'q35_lineart.png')).convert('L'))<128
H,W=L.shape;reg,nr=S.regions(L);F=S.feats(reg,nr)
WHITE=(255,255,255); GOLD=(190,146,58); GOLD_HI=(236,200,120); GOLD_SH=(146,106,38); GOLD_DK=(110,78,30)
DARK=(84,52,36); MED=(170,116,78)
YEL=(236,190,80); YEL_SH=(206,156,56)
col=np.zeros((nr+1,3),np.uint8); col[:]=WHITE
def s(ids,c):
    for i in ids: col[i]=c
s([4],GOLD_HI)          # rim of gauntlet
s([28],GOLD_DK)         # rivet
s([11,20],GOLD)         # main plate + top highlight strip? 20 small
s([9],GOLD_HI)
s([32,41],GOLD_SH)      # underside
s([14,16,15,21,18],GOLD) # wrist bands
s([24],GOLD_HI)
s([31,35],GOLD_SH)
s([3],DARK)             # left fist
s([2],MED)              # right hand
s([27],YEL)             # cuff
# check remaining non tiny
for i,f in F.items():
    if f['a']/(H*W)>0.0003 and (col[i]==255).all() and i!=1:
        print('unassigned',i,round(f['a']/(H*W),5),round(f['cx']/W,3),round(f['cy']/H,3))
s([19,20,22],GOLD)
img=col[reg]
ii=ndi.distance_transform_edt(reg==0,return_distances=False,return_indices=True)
img=img[ii[0],ii[1]]; img[L]=0
# fill enclosed near-white spots (parasitic) with nearest non-white color
white=(img.astype(int).sum(2)>720)
n,lab,st,_=cv2.connectedComponentsWithStats(white.astype(np.uint8),8)
bad=np.zeros(white.shape,bool)
for k in range(1,n):
    x,y,w,h,a=st[k]
    if not(x==0 or y==0 or x+w==W or y+h==H) and a<20000: bad|=lab==k
bad|= (white & ndi.binary_dilation(L,iterations=0) & False)
src=bad|L
ii=ndi.distance_transform_edt(src,return_distances=False,return_indices=True)
img[bad]=img[ii[0][bad],ii[1][bad]]
Image.fromarray(img).save(os.path.join(chemins.COLOR,'q35_color.png'),dpi=(300,300),optimize=True)
t=Image.fromarray(img);t.thumbnail((1100,1100));t.save(os.path.join(chemins.COLOR,'_controle','fix35.jpg'),quality=90)
