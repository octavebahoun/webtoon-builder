import math, os, glob
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
import sys as _sys
_HERE=os.path.dirname(os.path.abspath(__file__))
_sys.path.insert(0,os.path.join(_HERE,'..','config')); import chemins
V2=chemins.DATA; BWD=chemins.DATA
P=os.environ.get('BW_PANELS',os.path.join(chemins.DATA,'up_nb'))   # cases agrandies à convertir en N&B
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

