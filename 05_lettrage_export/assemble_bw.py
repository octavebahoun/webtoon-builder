import math, os, glob, sys, json
import sys as _s; _s.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','02_upscale_nb'))
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi
sys.path.insert(0,os.path.dirname(__file__)); import bw
exec(open(os.path.join(os.path.dirname(__file__),'spec_head.py')).read())
INK=0; WH_=255
Image.MAX_IMAGE_PIXELS=None
# per-panel conversion overrides
PAR=json.load(open(os.path.join(chemins.CONFIG,'par_nb.json'))) if os.path.exists(os.path.join(chemins.CONFIG,'par_nb.json')) else {}

def border_lum(im):
    a=np.asarray(im.convert('L'),dtype=np.float32); h,w=a.shape; b=max(4,int(min(h,w)*0.03))
    return float(np.median(np.concatenate([a[:b].ravel(),a[-b:].ravel(),a[:,:b].ravel(),a[:,-b:].ravel()])))

def convert(im,name):
    p=dict(PAR.get(name,{})); m=border_lum(im)
    bgw=p.pop('bgwhite',None); tb=p.pop('tb',22)
    if p.get('stars') is not None: pass
    if 'thr' not in p: p['thr']=float(np.clip(m*0.55,8,30)) if m<70 else 30
    if bgw is None: bgw = m<12
    out=bw.to_bw(im,scale=S,**p)
    if bgw:
        a=np.asarray(im.convert('L'),dtype=np.float32)<tb
        lab,n=ndi.label(a); edge=set(np.unique(np.concatenate([lab[0],lab[-1],lab[:,0],lab[:,-1]])))-{0}
        bgm=np.isin(lab,list(edge))
        ink=np.asarray(out)==0
        ink&=~bgm
        ring=ndi.binary_dilation(bgm,iterations=int(2*S)+1)&~bgm
        ink|=ring
        out=Image.fromarray(np.where(ink,0,255).astype('uint8'),'L')
    return out

def load_panel(e):
    im=Image.open(f"{P}/{e['name']}.jpg").convert('RGB')
    w=(e['w'] or W)*S
    s=w/im.width; im=im.resize((w,round(im.height*s)),Image.LANCZOS)
    if e['crop']:
        fy,oh=e['crop']; oh*=S
        cy=fy*im.height; top=int(min(max(cy-oh/2,0),im.height-oh)); im=im.crop((0,top,w,top+oh))
    return convert(im,e['name'])

def fnt(p,s):
    f=ImageFont.truetype(p,int(round(s*S)))
    try:
        if 'Cinzel' in p: f.set_variation_by_axes([800])
    except Exception: pass
    return f
def lines_of(t): return t.split('\n')
def tblock(d,lines,f,sp=4):
    a,de=f.getmetrics(); lh=a+de+sp*S
    return max(d.textlength(l,font=f) for l in lines), lh*len(lines)-sp*S, lh
def dtext(d,cx,cy,lines,f,fill,sp=4,stroke=0,sf=None):
    tw,th,lh=tblock(d,lines,f,sp); y=cy-th/2
    for l in lines:
        w=d.textlength(l,font=f); d.text((cx-w/2,y),l,font=f,fill=fill,stroke_width=stroke,stroke_fill=sf); y+=lh
def ell_pt(cx,cy,rx,ry,a): return (cx+rx*math.cos(a),cy+ry*math.sin(a))
def tail(d,cx,cy,rx,ry,tx,ty):
    a=math.atan2(ty-cy,tx-cx); ex,ey=ell_pt(cx,cy,rx*0.96,ry*0.96,a)
    dist=math.hypot(tx-ex,ty-ey); L=min(max(dist*0.6,22*S),58*S)
    px,py=ex+L*math.cos(a),ey+L*math.sin(a); nx,ny=-math.sin(a),math.cos(a); b=9*S
    p1=(ex+nx*b,ey+ny*b); p2=(ex-nx*b,ey-ny*b)
    d.polygon([p1,(px,py),p2],fill=WH_); d.line([p1,(px,py),p2],fill=INK,width=2*S,joint='curve')
    ix,iy=ell_pt(cx,cy,rx*0.9,ry*0.9,a); bb=b-2*S
    d.polygon([(ix+nx*bb,iy+ny*bb),(ex+nx*bb+math.cos(a)*3*S,ey+ny*bb+math.sin(a)*3*S),
               (ex-nx*bb+math.cos(a)*3*S,ey-ny*bb+math.sin(a)*3*S),(ix-nx*bb,iy-ny*bb)],fill=WH_)

def draw_item(img,it,box):
    d=ImageDraw.Draw(img); x0,y0,pw,ph=box
    k=it['kind']; o=it.get('o',{})
    cx=it['x']*S; cy=y0+it['y']*ph
    if k in('bubble','shout','whisper','thought'):
        up=it['txt'].upper()
        f=fnt(F_WH if k=='whisper' else F_DLG, 26 if k!='shout' else 27)
        ls=lines_of(up); tw,th,_=tblock(d,ls,f)
        rx=tw/2*1.18+30*S; ry=th/2*1.22+26*S
        if it['txt']=='……': rx,ry=58*S,34*S
        mrg=1.2 if k=='shout' else 1.12 if k=='thought' else 1.0
        cx=min(max(cx,rx*mrg+12*S),W*S-rx*mrg-12*S)
        tx=None if it['tx'] is None else it['tx']*S; ty=None if it['ty'] is None else y0+it['ty']*ph
        if k=='shout':
            n=30; pts=[]
            for i in range(n):
                a=2*math.pi*i/n; r=1.16 if i%2==0 else 0.97; pts.append(ell_pt(cx,cy,rx*r,ry*r,a))
            if tx is not None:
                a=math.atan2(ty-cy,tx-cx); ex,ey=ell_pt(cx,cy,rx,ry,a)
                L=min(max(math.hypot(tx-ex,ty-ey)*0.6,26*S),64*S); nx,ny=-math.sin(a),math.cos(a)
                tp=[(ex+nx*12*S-math.cos(a)*14*S,ey+ny*12*S-math.sin(a)*14*S),(ex+L*math.cos(a),ey+L*math.sin(a)),(ex-nx*12*S-math.cos(a)*14*S,ey-ny*12*S-math.sin(a)*14*S)]
                d.polygon(tp,fill=WH_); d.line(tp,fill=INK,width=3*S)
            d.polygon(pts,fill=WH_); d.line(pts+[pts[0]],fill=INK,width=3*S,joint='curve')
        elif k=='thought':
            for i in range(16):
                a=2*math.pi*i/16; bx,by=ell_pt(cx,cy,rx*0.9,ry*0.86,a); r=min(rx,ry)*0.42
                d.ellipse((bx-r,by-r,bx+r,by+r),fill=WH_,outline=INK,width=2*S)
            d.ellipse((cx-rx*0.95,cy-ry*0.9,cx+rx*0.95,cy+ry*0.9),fill=WH_)
            if tx is not None:
                a=math.atan2(ty-cy,tx-cx)
                for dd,r in((1.18,11),(1.42,7),(1.62,4)):
                    bx,by=ell_pt(cx,cy,rx*dd,ry*dd,a); r*=S; d.ellipse((bx-r,by-r,bx+r,by+r),fill=WH_,outline=INK,width=2*S)
        else:
            d.ellipse((cx-rx,cy-ry,cx+rx,cy+ry),fill=WH_)
            if k=='whisper':
                n=48
                for i in range(0,n,2):
                    a1=2*math.pi*i/n; a2=2*math.pi*(i+1)/n
                    d.line([ell_pt(cx,cy,rx,ry,a1+(a2-a1)*t/6) for t in range(7)],fill=INK,width=2*S)
            else:
                d.ellipse((cx-rx,cy-ry,cx+rx,cy+ry),outline=INK,width=2*S)
            if tx is not None: tail(d,cx,cy,rx,ry,tx,ty)
        dtext(d,cx,cy,ls,f,INK)
    elif k=='narr':
        f=fnt(F_NAR,24); ls=lines_of(it['txt']); tw,th,_=tblock(d,ls,f,5)
        bw_,bh_=tw+36*S,th+26*S; cx=min(max(cx,bw_/2+10*S),W*S-bw_/2-10*S)
        d.rectangle((cx-bw_/2,cy-bh_/2,cx+bw_/2,cy+bh_/2),fill=WH_,outline=INK,width=2*S)
        dtext(d,cx,cy,ls,f,INK,5)
    elif k=='narr_free':
        f=fnt(F_NAR,27); dtext(d,cx,cy,lines_of(it['txt']),f,INK,8)
    elif k=='sfx':
        f=fnt(F_SFX,o['size']); t=it['txt']
        tw=int(d.textlength(t,font=f))+40*S; th=int(o['size']*S*1.5)
        lay=Image.new('L',(tw,th),0); m=Image.new('L',(tw,th),0)
        ImageDraw.Draw(m).text((20*S,th*0.12),t,font=f,fill=255,stroke_width=5*S,stroke_fill=255)
        ImageDraw.Draw(lay).text((20*S,th*0.12),t,font=f,fill=255,stroke_width=0)
        ImageDraw.Draw(lay).text((20*S,th*0.12),t,font=f,fill=255)
        # black text with white outline: outline mask m (outer), glyph mask g
        g=Image.new('L',(tw,th),0); ImageDraw.Draw(g).text((20*S,th*0.12),t,font=f,fill=255)
        rot=lambda im:im.rotate(o['rot'],expand=True,resample=Image.BICUBIC)
        m=rot(m); g=rot(g); px,py=int(cx-m.width/2),int(cy-m.height/2)
        img.paste(WH_,(px,py),m); img.paste(INK,(px,py),g)

def draw_star(d,cx,cy,r,fill):
    pts=[]
    for i in range(10):
        a=-math.pi/2+i*math.pi/5; rr=r if i%2==0 else r*0.42; pts.append((cx+rr*math.cos(a),cy+rr*math.sin(a)))
    d.polygon(pts,fill=fill)

def draw_block(img,e,y):
    d=ImageDraw.Draw(img); cx=W*S//2
    if e['kind']=='title':
        draw_star(d,cx,y+150*S,26*S,INK)
        dtext(d,cx,y+330*S,["SANS ÉTOILE"],fnt(F_TIT,92),INK)
        d.line([(250*S,y+430*S),(550*S,y+430*S)],fill=INK,width=2*S)
        dtext(d,cx,y+490*S,["Épisode 1"],fnt(F_NAR,30),INK)
        dtext(d,cx,y+550*S,["LA CHUTE"],fnt(F_DLG,40),INK)
    else:
        draw_star(d,cx,y+120*S,22*S,INK)
        dtext(d,cx,y+240*S,["ÉPISODE 2"],fnt(F_DLG,30),INK)
        dtext(d,cx,y+300*S,["« Le Procès du Lion »"],fnt(F_NAR,34),INK)
        dtext(d,cx,y+450*S,["Abonne-toi pour ne rien rater","et laisse un like si l'épisode t'a plu !"],fnt(F_NAR,22),INK,10)
        dtext(d,cx,y+640*S,["SANS ÉTOILE — histoire et illustrations originales"],fnt(F_NAR,18),INK)

def main(only=None):
    y=0; placed=[]
    for e in E:
        if e['k']=='bg': continue
        if e['k']=='grad': y+=e['h']*S; continue
        y+=e['gap']*S
        if e['k']=='block': placed.append(('block',e,y)); y+=e['h']*S; continue
        im=load_panel(e)
        if e['t']=='I':
            b=2*S; bd=Image.new('L',(im.width+2*b,im.height+2*b),INK); bd.paste(im,(b,b)); im=bd
            m=Image.new('L',im.size,255).rotate(-4,expand=True,resample=Image.BICUBIC)
            im=im.rotate(-4,expand=True,resample=Image.BICUBIC,fillcolor=255).point(lambda v:255 if v>127 else 0)
            m=m.point(lambda v:255 if v>127 else 0)
        else: m=None
        pw,ph=im.size
        x=40*S if e['al']=='l' else (W*S-40*S-pw if e['al']=='r' else (W*S-pw)//2)
        if pw>=W*S: x=0
        placed.append(('panel',e,y,im,m,x)); y+=ph
    H=y+60*S
    canvas=Image.new('L',(W*S,H),255); boxes={}
    for p in placed:
        if p[0]=='block': draw_block(canvas,p[1],p[2]); continue
        _,e,y,im,m,x=p; t=e['t']
        if t=='I': canvas.paste(im,(x,y),m)
        else: canvas.paste(im,(x,y))
        d=ImageDraw.Draw(canvas); bwid=2*S
        if t in('F','D') or (t=='S' and im.width<W*S):
            d.rectangle((x,y,x+im.width-1,y+im.height-1),outline=INK,width=bwid)
        elif t in('L','S'):
            d.rectangle((0,y,im.width-1,y+bwid-1),fill=INK); d.rectangle((0,y+im.height-bwid,im.width-1,y+im.height-1),fill=INK)
        boxes[e['name']]=(x,y,im.width,im.height)
    for p in placed:
        if p[0]!='panel': continue
        for it in p[1]['tx']: draw_item(canvas,it,boxes[p[1]['name']])
    return canvas
if __name__=='__main__':
    c=main(); c.save(os.path.join(BWD,'full_gray.png')); print(c.size)
