import torch, torch.nn as nn, torch.nn.functional as F, numpy as np
from PIL import Image
class RDB(nn.Module):
    def __init__(s,nf=64,gc=32):
        super().__init__()
        s.conv1=nn.Conv2d(nf,gc,3,1,1); s.conv2=nn.Conv2d(nf+gc,gc,3,1,1); s.conv3=nn.Conv2d(nf+2*gc,gc,3,1,1)
        s.conv4=nn.Conv2d(nf+3*gc,gc,3,1,1); s.conv5=nn.Conv2d(nf+4*gc,nf,3,1,1); s.lrelu=nn.LeakyReLU(0.2,True)
    def forward(s,x):
        x1=s.lrelu(s.conv1(x)); x2=s.lrelu(s.conv2(torch.cat((x,x1),1))); x3=s.lrelu(s.conv3(torch.cat((x,x1,x2),1)))
        x4=s.lrelu(s.conv4(torch.cat((x,x1,x2,x3),1))); x5=s.conv5(torch.cat((x,x1,x2,x3,x4),1)); return x5*0.2+x
class RRDB(nn.Module):
    def __init__(s,nf=64,gc=32):
        super().__init__(); s.rdb1=RDB(nf,gc); s.rdb2=RDB(nf,gc); s.rdb3=RDB(nf,gc)
    def forward(s,x): return s.rdb3(s.rdb2(s.rdb1(x)))*0.2+x
class RRDBNet(nn.Module):
    def __init__(s,nb=6,nf=64,gc=32):
        super().__init__()
        s.conv_first=nn.Conv2d(3,nf,3,1,1); s.body=nn.Sequential(*[RRDB(nf,gc) for _ in range(nb)])
        s.conv_body=nn.Conv2d(nf,nf,3,1,1); s.conv_up1=nn.Conv2d(nf,nf,3,1,1); s.conv_up2=nn.Conv2d(nf,nf,3,1,1)
        s.conv_hr=nn.Conv2d(nf,nf,3,1,1); s.conv_last=nn.Conv2d(nf,3,3,1,1); s.lrelu=nn.LeakyReLU(0.2,True)
    def forward(s,x):
        f=s.conv_first(x); f=f+s.conv_body(s.body(f))
        f=s.lrelu(s.conv_up1(F.interpolate(f,scale_factor=2,mode='nearest')))
        f=s.lrelu(s.conv_up2(F.interpolate(f,scale_factor=2,mode='nearest')))
        return s.conv_last(s.lrelu(s.conv_hr(f)))
class SRVGG(nn.Module):
    def __init__(s,nf=64,nc=16,scale=4):
        super().__init__(); s.scale=scale; s.body=nn.ModuleList()
        s.body.append(nn.Conv2d(3,nf,3,1,1)); s.body.append(nn.PReLU(nf))
        for _ in range(nc): s.body.append(nn.Conv2d(nf,nf,3,1,1)); s.body.append(nn.PReLU(nf))
        s.body.append(nn.Conv2d(nf,3*scale*scale,3,1,1)); s.up=nn.PixelShuffle(scale)
    def forward(s,x):
        o=x
        for l in s.body: o=l(o)
        return s.up(o)+F.interpolate(x,scale_factor=s.scale,mode='nearest')
def load(name,wdir=None):
    if wdir is None:
        import sys, os
        sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','config')); import chemins
        wdir=chemins.MODELS
    if name=='anime6B':
        m=RRDBNet(6); sd=torch.load(wdir+'/anime6B.pth',map_location='cpu'); sd=sd.get('params_ema',sd.get('params',sd))
    else:
        m=SRVGG(); sd=torch.load(wdir+'/animevideov3.pth',map_location='cpu'); sd=sd.get('params',sd)
    m.load_state_dict(sd); return m.eval()
@torch.no_grad()
def upscale(m,im,tile=256,pad=16):
    a=torch.from_numpy(np.asarray(im.convert('RGB'),dtype=np.float32)/255).permute(2,0,1)[None]
    _,_,H,W=a.shape; out=torch.zeros(1,3,H*4,W*4)
    for y in range(0,H,tile):
        for x in range(0,W,tile):
            y0,x0=max(y-pad,0),max(x-pad,0); y1,x1=min(y+tile+pad,H),min(x+tile+pad,W)
            r=m(a[:,:,y0:y1,x0:x1]).clamp(0,1)
            ys,xs=(y-y0)*4,(x-x0)*4; h=min(tile,H-y)*4; w=min(tile,W-x)*4
            out[:,:,y*4:y*4+h,x*4:x*4+w]=r[:,:,ys:ys+h,xs:xs+w]
    return Image.fromarray((out[0].permute(1,2,0).numpy()*255+.5).astype('uint8'))
