import numpy as np
from PIL import Image
from scipy import ndimage as ndi

def lum(im): return np.asarray(im.convert('L'),dtype=np.float32)

def to_bw(im, stars=False, thr=30, bh=22, dark=False, th_t=None, r=5, minarea=40, gamma=None, hole=60, scale=3.0, sopen=True, smin=60, sclose=0):
    """im: RGB PIL image at final resolution. Returns 'L' image 0/255 (0=ink)."""
    g=lum(im)
    k=2*max(1,int(round(r*scale/3)))+1
    clo=ndi.grey_closing(g,size=(k,k))
    blackhat=clo-g
    ink=blackhat>bh
    if dark and th_t is not None:
        ope=ndi.grey_opening(g,size=(k,k)); ink|=(g-ope)>th_t
    ink|=g<thr
    if stars:
        rgb=np.asarray(im.convert('RGB'),dtype=np.float32)
        m=(g>stars if isinstance(stars,(int,float)) and not isinstance(stars,bool) else g>190)&((rgb[...,0]-rgb[...,2])>60)&(rgb[...,1]>150)
        if sopen: m=ndi.binary_opening(m,iterations=1)
        if sclose: m=ndi.binary_closing(m,iterations=max(1,round(sclose*scale/6.4)))
        lab,n=ndi.label(m)
        if n:
            ar=ndi.sum(m,lab,range(1,n+1)); keepm=np.concatenate([[False],ar>(smin*(scale/3)**2)]); m=keepm[lab]
        ring=ndi.binary_dilation(m,iterations=max(1,int(1.5*scale/3)))&~ndi.binary_erosion(m,iterations=max(1,int(1.5*scale/3)))
        ink|=ring
    # light smoothing of edges
    f=ndi.gaussian_filter(ink.astype(np.float32),0.9*scale/3)
    ink=f>0.5
    # remove specks
    lab,n=ndi.label(ink)
    if n:
        areas=ndi.sum(ink,lab,range(1,n+1)); keep=np.concatenate([[False],areas>=minarea*(scale/3)**2]); ink=keep[lab]
    # fill tiny white holes inside black
    inv=~ink; lab,n=ndi.label(inv)
    if n:
        areas=ndi.sum(inv,lab,range(1,n+1)); small=np.concatenate([[False],areas<hole*(scale/3)**2]); ink=ink|small[lab]
    return Image.fromarray(np.where(ink,0,255).astype('uint8'),'L')
