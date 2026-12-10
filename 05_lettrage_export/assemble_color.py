"""Lettrage et assemblage de l'épisode 1 à partir des cases COLORIÉES (aplats par code), puis découpe en tranches.
Le montage (ordre, taille et position des cases, textes, bulles) est décrit dans ce fichier (liste E).
Usage : PANELS_DIR=data/color OUT_DIR=data/export python assemble_color.py
"""
from PIL import Image as _I; _I.MAX_IMAGE_PIXELS=None
import math, os, glob
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
import sys as _sys
_HERE=os.path.dirname(os.path.abspath(__file__))
_sys.path.insert(0,os.path.join(_HERE,'..','config')); import chemins
# Entrées : cases coloriées (aplats ou aquarelle retouchée) nommées <case>_color.png
# Sorties  : bande complète ch1_full.jpg + tranches ch1/ch1_NN.jpg (800 px de large, 1280 px de haut max)
P=os.environ.get('PANELS_DIR',chemins.COLOR)
OUT=os.environ.get('OUT_DIR',chemins.EXPORT)
G=chemins.FONTS
F_DLG=G+'/Mali/Mali-SemiBold.ttf'; F_WH=G+'/Mali/Mali-MediumItalic.ttf'
F_NAR=G+'/Mali/Mali-Medium.ttf'; F_SFX=G+'/Caveat Brush/CaveatBrush-Regular.ttf'
F_TIT=G+'/Cinzel/Cinzel-VariableFont_wght.ttf'
W=800; WHITE=(255,255,255); BLACK=(0,0,0); NAVY=(12,31,63); INK=(20,20,24)
MAROON=(128,24,36); OCHRE=(196,132,30)
def fnt(p,s):
    f=ImageFont.truetype(p,s)
    try:
        if 'Cinzel' in p: f.set_variation_by_axes([800])
    except Exception: pass
    return f

# ---------- layout spec ----------
# type: L full bleed, F framed, S sliver, D offset, B borderless fade, I tilted
# crop: (focus_y_frac, out_h) for slivers / crops
E=[]
def pn(name,t,w=None,al='c',gap=200,crop=None,tx=(),fade=60,border=None,bw=None):
    E.append(dict(k='panel',name=name,t=t,w=w,al=al,gap=gap,crop=crop,tx=list(tx),fade=fade,border=border))
def bg(color,gap=0): E.append(dict(k='bg',color=color,gap=gap))
def grad(c1,c2,h): E.append(dict(k='grad',c1=c1,c2=c2,h=h))
def block(kind,h,gap=0,**kw): E.append(dict(k='block',kind=kind,h=h,gap=gap,**kw))

# text item helpers: x absolute canvas px, y fraction of panel height (can be <0 or >1)
def B_(txt,x,y,tx=None,ty=None,**o): return dict(kind='bubble',txt=txt,x=x,y=y,tx=tx,ty=ty,o=o)
def SH(txt,x,y,tx=None,ty=None,**o): return dict(kind='shout',txt=txt,x=x,y=y,tx=tx,ty=ty,o=o)
def WH(txt,x,y,tx=None,ty=None,**o): return dict(kind='whisper',txt=txt,x=x,y=y,tx=tx,ty=ty,o=o)
def TH(txt,x,y,tx=None,ty=None,**o): return dict(kind='thought',txt=txt,x=x,y=y,tx=tx,ty=ty,o=o)
def NB(txt,x,y,**o): return dict(kind='narr',txt=txt,x=x,y=y,o=o)
def NF(txt,x,y,**o): return dict(kind='narr_free',txt=txt,x=x,y=y,o=o)
def SFX(txt,x,y,size=80,rot=0,fill=MAROON,**o): return dict(kind='sfx',txt=txt,x=x,y=y,o=dict(size=size,rot=rot,fill=fill,**o))

bg(WHITE)
# PROLOGUE
pn('q01','B',w=800,gap=260,tx=[NF("À Ayô, chacun naît\navec une étoile au poignet.",400,0.02)])
pn('q02','L',gap=170,tx=[NB("Elle s'allume le jour où l'on touche son âme liée.",400,1.0)])
pn('q03','S',w=760,gap=330,crop=(0.55,250))
pn('q04','D',w=480,al='r',gap=360,tx=[NB("Enfin…\npresque tout le monde.",190,0.55)])
block('title',820,gap=200)
grad(WHITE,NAVY,620)
# PARIS
bg(NAVY)
pn('q05','S',w=800,gap=120,crop=(0.5,270),tx=[NB("Paris. 23 h 47.",150,0.0)])
pn('q06','F',w=680,gap=300,tx=[TH("Dernière livraison…\net je dors douze heures.",250,0.02,330,0.2)])
pn('q07','D',w=500,al='l',gap=260,tx=[B_("Oui maman,\nje mange bien.\nPromis.",650,0.3,440,0.28)])
pn('q08','S',w=800,gap=280,crop=(0.62,250),tx=[SFX("splash",600,0.55,size=78,rot=-6,fill=(150,200,235),stroke=NAVY)])
pn('q09','L',gap=300)
pn('q10','D',w=460,al='r',gap=320)
pn('q11','F',w=680,gap=300,tx=[B_("C'est quoi,\nce truc… ?",150,-0.04,230,0.22)])
pn('q12','I',w=660,gap=320,tx=[SFX("CRAAC",560,0.82,size=118,rot=-10)])
pn('q13','F',w=560,gap=300,tx=[SH("Non non non—",230,0.06,330,0.2)])
pn('q14','B',w=640,gap=280,fade=150,tx=[NB("Je me souviens du froid.",400,0.04)])
pn('q15','L',gap=140,fade=0,tx=[NB("Puis… de la lumière.",400,0.95)])
# AYO
bg(WHITE)
pn('q16','S',w=760,gap=420,crop=(0.52,210))
pn('q17','L',gap=260,tx=[B_("Je suis mort… ?",620,0.08,560,0.16)])
pn('q18','D',w=500,al='l',gap=280,tx=[B_("Le paradis\na l'air…\nchaud.",655,0.3,420,0.26)])
pn('q19','S',w=800,gap=320,crop=(0.42,260),tx=[SFX("tchak",180,0.85,size=70,rot=-8)])
pn('q20','F',w=680,gap=360,tx=[SH("Ne bouge pas,\nétranger !",560,-0.14,800,-0.05)])
pn('q21','D',w=470,al='r',gap=280,tx=[B_("Pas d'étoile\nau poignet…",170,0.2,380,0.22)])
pn('q22','S',w=800,gap=260,crop=(0.33,290),tx=[SH("Capitaine !\nOn en tient un !",165,0.5,330,0.4)])
pn('q23','F',w=540,gap=300,tx=[B_("Euh… je livre juste\ndes burgers ?",560,0.02,420,0.2)])
pn('q24','S',w=800,gap=360,crop=(0.62,270),tx=[SFX("clac",640,0.78,size=74,rot=6)])
pn('q25','B',w=800,gap=240,tx=[WH("Le Lion d'Ayô…",400,0.12)])
pn('q26','L',gap=300)
pn('q27','S',w=760,gap=300,tx=[B_("Un Sans-Étoile.",400,1.12,400,0.95)])
pn('q28','D',w=520,al='l',gap=300,tx=[B_("La prophétie\ndisait vrai.",650,0.55,450,0.65)])
pn('q29','F',w=560,gap=340,tx=[TH("OK. Il est beaucoup\ntrop beau pour un rêve.",400,1.04,400,0.85)])
pn('q30','S',w=800,gap=360,crop=(0.45,250),tx=[SFX("shhing",560,0.25,size=76,rot=-4)])
pn('q31','F',w=700,gap=280,tx=[B_("D'où viens-tu ?",210,-0.06,240,0.12)])
pn('q32','D',w=520,al='r',gap=260,tx=[B_("De… Saint-Denis ?\nÇa se voit pas ?",160,0.2,330,0.3)])
pn('q33','F',w=480,gap=280,tx=[B_("……",400,1.04,420,0.85)])
pn('q34','F',w=680,gap=320,tx=[B_("Montre-moi\nton poignet.",170,-0.02,240,0.15)])
pn('q35','S',w=760,gap=240)
pn('q36','L',gap=320,tx=[SFX("VMMM",620,0.13,size=96,rot=-4,fill=OCHRE)])
pn('q37','D',w=520,al='l',gap=340,tx=[B_("… Non.",660,0.3,480,0.4)])
pn('q38','S',w=760,gap=200,tx=[B_("C'est impossible.",560,1.15,500,0.9)])
pn('q39','L',gap=380,tx=[SH("Son étoile… s'est allumée ?!\nAprès vingt-sept ans ?!",400,-0.1,280,0.25)])
pn('q40','S',w=800,gap=300,crop=(0.58,240),tx=[SFX("klonk",200,0.3,size=72,rot=-6)])
pn('q41','F',w=560,gap=320,tx=[SH("Pourquoi j'ai un\ntatouage qui clignote ?!",400,-0.08,420,0.3)])
pn('q42','F',w=760,gap=420,tx=[WH("Toi…",600,1.02,560,0.75)])
pn('q43','D',w=540,al='r',gap=300,tx=[WH("Qu'est-ce que\ntu m'as fait ?",170,0.6,280,0.5)])
grad(WHITE,BLACK,700)
bg(BLACK)
pn('q44','L',gap=160,tx=[B_("Le Sans-Étoile est tombé…\net c'est le Lion qu'il a choisi.",400,-0.12,560,0.2)])
pn('q45','S',w=800,gap=320,crop=(0.5,260))
pn('q46','F',w=500,gap=320,tx=[B_("Avant la prochaine lune,\nl'un des deux devra mourir.",400,1.06,420,0.72)])
pn('q47','L',gap=480,tx=[NB("À suivre…",640,0.96)])
block('end',760,gap=120)

# ---------- drawing helpers ----------
def load_panel(e):
    im=Image.open(f"{P}/{e['name']}_color.png").convert('RGB')
    w=e['w'] or W
    if e['crop']:
        fy,oh=e['crop']
        s=w/im.width; im=im.resize((w,round(im.height*s)),Image.LANCZOS)
        cy=fy*im.height; top=int(min(max(cy-oh/2,0),im.height-oh))
        im=im.crop((0,top,w,top+oh))
    else:
        s=w/im.width; im=im.resize((w,round(im.height*s)),Image.LANCZOS)
    return im

def fade_mask(size,f,full_width):
    w,h=size; m=Image.new('L',size,255); d=ImageDraw.Draw(m)
    if f<=0: return m
    for i in range(f):
        a=int(255*(i/f)**1.4)
        d.line([(0,i),(w,i)],fill=a) if True else None
    # build separable mask
    import numpy as np
    def ramp(n):
        r=np.ones(n)
        k=np.linspace(0,1,f)**1.4
        r[:f]=np.minimum(r[:f],k); r[-f:]=np.minimum(r[-f:],k[::-1]); return r
    ry=ramp(h); rx=np.ones(w) if full_width else ramp(w)
    arr=(np.outer(ry,rx)*255).astype('uint8')
    return Image.fromarray(arr,'L')

def lines_of(t): return t.split('\n')
def tblock(d,lines,f,sp=4):
    a,de=f.getmetrics(); lh=a+de+sp
    return max(d.textlength(l,font=f) for l in lines), lh*len(lines)-sp, lh
def dtext(d,cx,cy,lines,f,fill,sp=4,stroke=0,sf=None):
    tw,th,lh=tblock(d,lines,f,sp); y=cy-th/2
    for l in lines:
        w=d.textlength(l,font=f); d.text((cx-w/2,y),l,font=f,fill=fill,stroke_width=stroke,stroke_fill=sf); y+=lh

def ell_pt(cx,cy,rx,ry,a): return (cx+rx*math.cos(a),cy+ry*math.sin(a))
def tail(d,cx,cy,rx,ry,tx,ty,fill,width=2,dashed=False):
    a=math.atan2(ty-cy,tx-cx)
    ex,ey=ell_pt(cx,cy,rx*0.96,ry*0.96,a)
    dist=math.hypot(tx-ex,ty-ey); L=min(max(dist*0.6,22),58)
    px,py=ex+L*math.cos(a),ey+L*math.sin(a)
    nx,ny=-math.sin(a),math.cos(a); b=9
    p1=(ex+nx*b,ey+ny*b); p2=(ex-nx*b,ey-ny*b)
    d.polygon([p1,(px,py),p2],fill=fill)
    d.line([p1,(px,py),p2],fill=INK,width=width)
    # erase outline across base
    ix,iy=ell_pt(cx,cy,rx*0.9,ry*0.9,a)
    d.polygon([(ix+nx*(b-2),iy+ny*(b-2)),(ex+nx*(b-2)+math.cos(a)*3,ey+ny*(b-2)+math.sin(a)*3),
               (ex-nx*(b-2)+math.cos(a)*3,ey-ny*(b-2)+math.sin(a)*3),(ix-nx*(b-2),iy-ny*(b-2))],fill=fill)

def draw_item(img,it,box):
    d=ImageDraw.Draw(img); x0,y0,pw,ph=box
    k=it['kind']; o=it.get('o',{})
    cx=it['x']; cy=y0+it['y']*ph
    if k in('bubble','shout','whisper','thought'):
        up=it['txt'].upper()
        f=fnt(F_WH if k=='whisper' else F_DLG, 26 if k!='shout' else 27)
        ls=lines_of(up); tw,th,_=tblock(d,ls,f)
        rx=tw/2*1.18+30; ry=th/2*1.22+26
        if it['txt']=='……': rx,ry=58,34
        mrg=1.2 if k=='shout' else 1.12 if k=='thought' else 1.0
        cx=min(max(cx,rx*mrg+12),W-rx*mrg-12)
        tx=it['tx']; ty=None if it['ty'] is None else y0+it['ty']*ph
        if k=='shout':
            n=30; pts=[]
            for i in range(n):
                a=2*math.pi*i/n; r=1.16 if i%2==0 else 0.97
                pts.append(ell_pt(cx,cy,rx*r,ry*r,a))
            if tx is not None:
                a=math.atan2(ty-cy,tx-cx); ex,ey=ell_pt(cx,cy,rx,ry,a)
                L=min(max(math.hypot(tx-ex,ty-ey)*0.6,26),64); nx,ny=-math.sin(a),math.cos(a)
                tp=[(ex+nx*12-math.cos(a)*14,ey+ny*12-math.sin(a)*14),(ex+L*math.cos(a),ey+L*math.sin(a)),(ex-nx*12-math.cos(a)*14,ey-ny*12-math.sin(a)*14)]
                d.polygon(tp,fill=WHITE); d.line(tp,fill=INK,width=3)
            d.polygon(pts,fill=WHITE); d.line(pts+[pts[0]],fill=INK,width=3)
        elif k=='thought':
            for i in range(16):
                a=2*math.pi*i/16; bx,by=ell_pt(cx,cy,rx*0.9,ry*0.86,a); r=min(rx,ry)*0.42
                d.ellipse((bx-r,by-r,bx+r,by+r),fill=WHITE,outline=INK,width=2)
            d.ellipse((cx-rx*0.95,cy-ry*0.9,cx+rx*0.95,cy+ry*0.9),fill=WHITE)
            if tx is not None:
                a=math.atan2(ty-cy,tx-cx)
                for dd,r in((1.18,11),(1.42,7),(1.62,4)):
                    bx,by=ell_pt(cx,cy,rx*dd,ry*dd,a); d.ellipse((bx-r,by-r,bx+r,by+r),fill=WHITE,outline=INK,width=2)
        else:
            d.ellipse((cx-rx,cy-ry,cx+rx,cy+ry),fill=WHITE)
            if k=='whisper':
                n=48
                for i in range(n):
                    if i%2: continue
                    a1=2*math.pi*i/n; a2=2*math.pi*(i+1)/n
                    pts=[ell_pt(cx,cy,rx,ry,a1+(a2-a1)*t/6) for t in range(7)]
                    d.line(pts,fill=INK,width=2)
            else:
                d.ellipse((cx-rx,cy-ry,cx+rx,cy+ry),outline=INK,width=2)
            if tx is not None: tail(d,cx,cy,rx,ry,tx,ty,WHITE)
        dtext(d,cx,cy,ls,f,INK)
    elif k=='narr':
        f=fnt(F_NAR,24); ls=lines_of(it['txt']); tw,th,_=tblock(d,ls,f,5)
        bw,bh=tw+36,th+26; cx=min(max(cx,bw/2+10),W-bw/2-10)
        d.rectangle((cx-bw/2,cy-bh/2,cx+bw/2,cy+bh/2),fill=WHITE,outline=INK,width=2)
        dtext(d,cx,cy,ls,f,INK,5)
    elif k=='narr_free':
        f=fnt(F_NAR,27); ls=lines_of(it['txt']); dtext(d,cx,cy,ls,f,o.get('fill',INK),8)
    elif k=='sfx':
        f=fnt(F_SFX,o['size']); t=it['txt']
        tw=int(d.textlength(t,font=f))+40; th=int(o['size']*1.5)
        lay=Image.new('RGBA',(tw,th),(0,0,0,0)); ld=ImageDraw.Draw(lay)
        ld.text((20,th*0.12),t,font=f,fill=o['fill'],stroke_width=5,stroke_fill=o.get('stroke',WHITE))
        lay=lay.rotate(o['rot'],expand=True,resample=Image.BICUBIC)
        img.paste(lay,(int(cx-lay.width/2),int(cy-lay.height/2)),lay)

def draw_star(d,cx,cy,r,fill):
    pts=[]
    for i in range(10):
        a=-math.pi/2+i*math.pi/5; rr=r if i%2==0 else r*0.42
        pts.append((cx+rr*math.cos(a),cy+rr*math.sin(a)))
    d.polygon(pts,fill=fill)

def draw_block(img,e,y,cur):
    d=ImageDraw.Draw(img); h=e['h']
    if e['kind']=='title':
        draw_star(d,400,y+150,26,OCHRE)
        f=fnt(F_TIT,92); dtext(d,400,y+330,["SANS ÉTOILE"],f,INK)
        d.line([(250,y+430),(550,y+430)],fill=INK,width=2)
        f2=fnt(F_NAR,30); dtext(d,400,y+490,["Épisode 1"],f2,INK)
        f3=fnt(F_DLG,40); dtext(d,400,y+550,["LA CHUTE"],f3,MAROON)
    else:
        col=WHITE if cur!=WHITE else INK
        draw_star(d,400,y+120,22,OCHRE)
        f=fnt(F_DLG,30); dtext(d,400,y+240,["ÉPISODE 2"],f,col)
        f2=fnt(F_NAR,34); dtext(d,400,y+300,["« Le Procès du Lion »"],f2,col)
        f3=fnt(F_NAR,22); dtext(d,400,y+450,["Abonne-toi pour ne rien rater","et laisse un like si l'épisode t'a plu !"],f3,col,10)
        f4=fnt(F_NAR,18); dtext(d,400,y+640,["SANS ÉTOILE — histoire et illustrations originales"],f4,(150,150,150) if cur!=WHITE else (110,110,110))

# ---------- pass 1: layout ----------
y=0; cur=WHITE; zones=[]; placed=[]
for e in E:
    if e['k']=='bg': cur=e['color']; continue
    if e['k']=='grad':
        zones.append(('grad',y,y+e['h'],e['c1'],e['c2'])); y+=e['h']; cur=e['c2']; continue
    g=e['gap']; zones.append(('fill',y,y+g,cur)); y+=g
    if e['k']=='block':
        zones.append(('fill',y,y+e['h'],cur)); placed.append(('block',e,y,cur)); y+=e['h']; continue
    im=load_panel(e)
    if e['t']=='I':
        bd=Image.new('RGB',(im.width+4,im.height+4),INK); bd.paste(im,(2,2)); im=bd
        m=Image.new('L',im.size,255); im=im.rotate(-4,expand=True,resample=Image.BICUBIC,fillcolor=(0,0,0)); m=m.rotate(-4,expand=True,resample=Image.BICUBIC)
        mode='I'
    else: m=None; mode=e['t']
    pw,ph=im.size
    if e['al']=='l': x=40
    elif e['al']=='r': x=W-40-pw
    else: x=(W-pw)//2
    if pw>=W: x=0
    zones.append(('fill',y,y+ph,cur)); placed.append(('panel',e,y,cur,im,m,x)); y+=ph
H=y+60; zones.append(('fill',y,H,cur))
canvas=Image.new('RGB',(W,H),WHITE); d=ImageDraw.Draw(canvas)
for z in zones:
    if z[0]=='fill':
        if z[2]>z[1]: d.rectangle((0,z[1],W,z[2]),fill=z[3])
    else:
        _,a,b,c1,c2=z
        for yy in range(a,b):
            t=(yy-a)/max(1,b-a-1); t=t*t*(3-2*t)
            d.line([(0,yy),(W,yy)],fill=tuple(int(c1[i]+(c2[i]-c1[i])*t) for i in range(3)))
boxes={}
for p in placed:
    if p[0]=='block': draw_block(canvas,p[1],p[2],p[3]); continue
    _,e,y,cur,im,m,x=p; t=e['t']
    if t=='B' or (t=='L' and e['name'] in('q15',)) :
        if e['name']=='q15':
            mk=fade_mask(im.size,0,True)
            import numpy as np
            arr=np.ones((im.height,im.width)); f=120; arr[:f]=np.linspace(0,1,f)[:,None]
            mk=Image.fromarray((arr*255).astype('uint8'),'L')
        else:
            mk=fade_mask(im.size,e['fade'],im.width>=W)
        canvas.paste(im,(x,y),mk)
    elif t=='I':
        canvas.paste(im,(x,y),m)
    else:
        canvas.paste(im,(x,y))
        if t in('F','D','S') and not (t=='S' and im.width>=W):
            ImageDraw.Draw(canvas).rectangle((x,y,x+im.width-1,y+im.height-1),outline=INK,width=2)
    boxes[e['name']]=(x,y,im.width,im.height)
for p in placed:
    if p[0]!='panel': continue
    e=p[1]
    for it in e['tx']: draw_item(canvas,it,boxes[e['name']])
os.makedirs(OUT,exist_ok=True)
canvas.save(os.path.join(OUT,'ch1_full.jpg'),quality=92)
print('H',H)
# ---------- slicing (cut in uniform rows when possible) ----------
import numpy as np
SLICES=os.path.join(OUT,'ch1'); os.makedirs(SLICES,exist_ok=True)
for f in glob.glob(SLICES+'/ch1_*.jpg'): os.remove(f)
a=np.asarray(canvas.convert('L')).astype(int)
rowstd=a.std(axis=1); y=0; n=0; MAXH=1280
while y<H:
    end=min(y+MAXH,H)
    if end<H:
        best=None
        for yy in range(end,max(y+700,end-480),-1):
            if rowstd[yy]<1.5: best=yy; break
        if best: end=best
    n+=1; canvas.crop((0,y,W,end)).save(f"{SLICES}/ch1_{n:02d}.jpg",quality=92,optimize=True)
    y=end
print('slices',n)
