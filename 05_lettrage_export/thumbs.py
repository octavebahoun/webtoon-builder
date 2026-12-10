"""Miniatures de SÉRIE pour WEBTOON Canvas : verticale 1080x1920 et carrée 1080x1080, moins de 500 Ko chacune.
La qualité JPEG est baissée pas à pas jusqu'à passer sous la limite.
Entrée : la couverture coloriée (cover_art_color.png). Usage : python thumbs.py [couverture.png] [dossier_sortie]
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
_HERE=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,os.path.join(_HERE,'..','config')); import chemins
Image.MAX_IMAGE_PIXELS=None
G=chemins.FONTS
COVER=sys.argv[1] if len(sys.argv)>1 else os.path.join(chemins.COLOR,'cover_art_color.png')
OUTD=sys.argv[2] if len(sys.argv)>2 else os.path.join(chemins.EXPORT,'miniatures'); os.makedirs(OUTD,exist_ok=True)
Image.MAX_IMAGE_PIXELS=None
cov=Image.open(COVER).convert('RGB')
W,H=cov.size
def font(size):
    f=ImageFont.truetype(G+'/Baloo 2/Baloo2-VariableFont_wght.ttf',size)
    try: f.set_variation_by_axes([800])
    except Exception as e: print(e)
    return f
def title(img,cx,cy,size,lines=("SANS","ÉTOILE")):
    # draw on RGBA with outline + shadow
    f=font(size)
    layer=Image.new('RGBA',img.size,(0,0,0,0)); d=ImageDraw.Draw(layer)
    lh=size*0.92
    y0=cy-lh*(len(lines)-1)/2
    for k,t in enumerate(lines):
        y=y0+k*lh
        # shadow
        sh=Image.new('RGBA',img.size,(0,0,0,0)); ds=ImageDraw.Draw(sh)
        ds.text((cx+size*0.04,y+size*0.05),t,font=f,fill=(20,10,30,170),anchor='mm',stroke_width=int(size*0.07),stroke_fill=(20,10,30,170))
        sh=sh.filter(ImageFilter.GaussianBlur(size*0.03))
        layer=Image.alpha_composite(layer,sh); d=ImageDraw.Draw(layer)
        d.text((cx,y),t,font=f,fill=(255,250,240,255),anchor='mm',stroke_width=int(size*0.075),stroke_fill=(58,28,70,255))
    return Image.alpha_composite(img.convert('RGBA'),layer).convert('RGB')
def save(img,path,limit):
    for q in range(92,50,-3):
        img.save(path,'JPEG',quality=q,optimize=True,progressive=True)
        import os
        if os.path.getsize(path)<limit: break
    import os; print(path,os.path.getsize(path)//1024,'Ko q',q)

# vertical 1080x1920 : full cover, title top
v=cov.resize((1080,1920),Image.LANCZOS)
v=title(v,540,250,200)
save(v,os.path.join(OUTD,'thumb_vertical_1080x1920.jpg'),500*1024)
# square : crop square of side W from cover, centered on the pair
top=1050
sq=cov.crop((0,top,W,top+W)).resize((1080,1080),Image.LANCZOS)
sq=title(sq,380,140,160)
save(sq,os.path.join(OUTD,'thumb_square_1080.jpg'),500*1024)
