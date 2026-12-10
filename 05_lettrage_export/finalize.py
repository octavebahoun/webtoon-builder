import os,sys,glob,math
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0,os.path.dirname(__file__))
import assemble_bw as A, bw
import img2pdf
BWD=A.BWD; S=A.S
Image.MAX_IMAGE_PIXELS=None
def cover():
    im=Image.open(A.P+'/cover_art_v2.jpg').convert('RGB')
    w=2400; h=round(w*16/9); im=im.resize((w,h),Image.LANCZOS)
    c=A.convert(im,'cover_art_v2'); d=ImageDraw.Draw(c)
    # clean title zone: white box area top (sky is plain)
    cx=w//2
    from PIL import ImageFont
    A.draw_star(d,cx,230,80,0)
    f=ImageFont.truetype(A.F_TIT,235); f.set_variation_by_axes([800])
    d.text((cx-d.textlength("SANS ÉTOILE",font=f)/2,340),"SANS ÉTOILE",font=f,fill=0)
    f2=ImageFont.truetype(A.F_NAR,64); t="Il est tombé du ciel. Droit dans le cœur du Lion."
    d.text((cx-d.textlength(t,font=f2)/2,720),t,font=f2,fill=0)
    d.rectangle((40,40,w-41,h-41),outline=0,width=12)
    return c
def slice_pages(canvas,maxh=1280*S):
    a=np.asarray(canvas); H=a.shape[0]; rowmin=a.min(axis=1)
    cuts=[0]; y=0
    while y<H:
        end=min(y+maxh,H)
        if end<H:
            ok=np.where(rowmin[max(y+maxh//2,y+1):end]==255)[0]
            # need a run of blank rows: choose last blank row
            if len(ok): end=max(y+maxh//2,y+1)+int(ok[-1])
        cuts.append(end); y=end
    return cuts
def save1(im,path):
    b=im.point(lambda v:255 if v>127 else 0).convert('1',dither=Image.Dither.NONE)
    b.save(path,dpi=(300,300),optimize=True)
if __name__=='__main__':
    PAGES=os.path.join(BWD,'pages'); os.makedirs(PAGES,exist_ok=True)
    for f in glob.glob(PAGES+'/page_*.png'): os.remove(f)
    c=A.main()
    pages=[]
    cv=cover(); save1(cv,PAGES+'/page_000_cover.png'); pages.append(PAGES+'/page_000_cover.png')
    cuts=slice_pages(c)
    for i in range(len(cuts)-1):
        tile=c.crop((0,cuts[i],c.width,cuts[i+1]))
        # trim fully blank leading/trailing is not done: keeps gutters
        p=PAGES+f'/page_{i+1:03d}.png'; save1(tile,p); pages.append(p)
    pdf=BWD+'/Sans_etoile_ep1_NB_300dpi.pdf'
    lay=img2pdf.get_fixed_dpi_layout_fun((300,300))
    with open(pdf,'wb') as fh: fh.write(img2pdf.convert(pages,layout_fun=lay))
    print(len(pages),'pages',os.path.getsize(pdf)//1024,'KB'); 
