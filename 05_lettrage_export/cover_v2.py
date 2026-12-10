from PIL import Image, ImageDraw, ImageFont, ImageFilter
import math
import os, sys as _sys
_HERE=os.path.dirname(os.path.abspath(__file__))
_sys.path.insert(0,os.path.join(_HERE,'..','config')); import chemins
V2=chemins.REF_COLOR; OUTD=os.environ.get('OUT_DIR',os.path.join(chemins.EXPORT,'miniatures')); os.makedirs(OUTD,exist_ok=True)
G=chemins.FONTS
art=Image.open(os.path.join(V2,'cover_art_v2.jpg')).convert('RGB')
# remove stray third moon
x,y=125,277; patch=art.crop((x-30,y-60,x+30,y-20)).resize((60,60)); art.paste(patch,(x-30,y-30))
INK=(28,22,40); MAROON=(128,24,36); OCHRE=(196,132,30)
def tit(s):
    f=ImageFont.truetype(G+'/Cinzel/Cinzel-VariableFont_wght.ttf',s)
    try: f.set_variation_by_axes([800])
    except Exception: pass
    return f
def star(d,cx,cy,r,fill):
    pts=[(cx+(r if i%2==0 else r*.42)*math.cos(-math.pi/2+i*math.pi/5),cy+(r if i%2==0 else r*.42)*math.sin(-math.pi/2+i*math.pi/5)) for i in range(10)]
    d.polygon(pts,fill=fill)
def ctext(d,cx,y,t,f,fill,stroke=0,sf=None):
    w=d.textlength(t,font=f); d.text((cx-w/2,y),t,font=f,fill=fill,stroke_width=stroke,stroke_fill=sf)
# vertical 1080x1920
v=art.resize((1080,1920),Image.LANCZOS); d=ImageDraw.Draw(v)
star(d,540,150,30,OCHRE)
ctext(d,540,200,"SANS ÉTOILE",tit(132),INK,4,(255,255,255))
ctext(d,540,370,"Il est tombé du ciel. Droit dans le cœur du Lion.",ImageFont.truetype(G+'/Mali/Mali-Medium.ttf',36),INK)
v.save(os.path.join(OUTD,'cover_vertical_1080x1920.jpg'),quality=88,optimize=True)
# square 1080: crop faces region
s=art.crop((0,300,720,1020)).resize((1080,1080),Image.LANCZOS); d=ImageDraw.Draw(s)
star(d,70,70,24,OCHRE)
d.text((110,30),"SANS ÉTOILE",font=tit(84),fill=INK,stroke_width=4,stroke_fill=(255,255,255))
s.save(os.path.join(OUTD,'cover_square_1080.jpg'),quality=86,optimize=True)
# episode thumbs
for (w,h,n) in [(202,142,'thumb_ep1_202x142.jpg'),(160,151,'thumb_ep1_160x151.jpg')]:
    sc=art.crop((60,420,690,420+int(630*h/w)))
    sc.resize((w,h),Image.LANCZOS).save(os.path.join(OUTD,n),quality=90)
import os
for n in ['cover_vertical_1080x1920.jpg','cover_square_1080.jpg','thumb_ep1_202x142.jpg','thumb_ep1_160x151.jpg']:
    print(n, os.path.getsize(os.path.join(OUTD,n))//1024,'KB')
