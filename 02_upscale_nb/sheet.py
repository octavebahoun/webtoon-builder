"""Planche-contact de tous les encrages, pour relire l'ensemble d'un coup d'œil.
Usage : python sheet.py [dossier_encrage] [sortie.jpg]"""
import os, sys, glob
from PIL import Image, ImageDraw, ImageFont
_HERE=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,os.path.join(_HERE,'..','config')); import chemins
Image.MAX_IMAGE_PIXELS=None
SRC=sys.argv[1] if len(sys.argv)>1 else chemins.LINEART
OUT=sys.argv[2] if len(sys.argv)>2 else os.path.join(SRC,'contact_sheet.jpg')
names=['cover_art']+[f'q{i:02d}' for i in range(1,48)]
files=[(n,os.path.join(SRC,f'{n}_lineart.png')) for n in names]
files=[(n,p) for n,p in files if os.path.exists(p)]
if not files:  # autres noms (ex. test épisode 2)
    files=[(os.path.basename(p).rsplit('.',1)[0],p) for p in sorted(glob.glob(os.path.join(SRC,'*.png')))]
C=8;TW=300;TH=300
sheet=Image.new('L',(C*TW,((len(files)+C-1)//C)*(TH+30)),255);d=ImageDraw.Draw(sheet)
try:
    f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',22)
except OSError:
    f=ImageFont.load_default()
for i,(n,p) in enumerate(files):
    im=Image.open(p).convert('L'); im.draft('L',(TW,TH)); im.thumbnail((TW-10,TH-10),Image.LANCZOS)
    x=(i%C)*TW;y=(i//C)*(TH+30)
    sheet.paste(im,(x+(TW-im.width)//2,y+30+(TH-im.height)//2)); d.rectangle([x+2,y+28,x+TW-3,y+TH+28],outline=160)
    d.text((x+8,y+3),n,fill=0,font=f)
sheet.save(OUT,quality=80); print(OUT,sheet.size)
