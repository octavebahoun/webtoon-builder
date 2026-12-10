import numpy as np
def thinning(img):
    img=img.copy().astype(np.uint8)
    changed=True
    while changed:
        changed=False
        for step in (0,1):
            P=np.pad(img,1)
            p2=P[:-2,1:-1];p3=P[:-2,2:];p4=P[1:-1,2:];p5=P[2:,2:];p6=P[2:,1:-1];p7=P[2:,:-2];p8=P[1:-1,:-2];p9=P[:-2,:-2]
            B=p2+p3+p4+p5+p6+p7+p8+p9
            seq=[p2,p3,p4,p5,p6,p7,p8,p9,p2]
            A=sum(((seq[i]==0)&(seq[i+1]==1)).astype(np.uint8) for i in range(8))
            if step==0: c1=(p2*p4*p6==0); c2=(p4*p6*p8==0)
            else: c1=(p2*p4*p8==0); c2=(p2*p6*p8==0)
            m=(img==1)&(B>=2)&(B<=6)&(A==1)&c1&c2
            if m.any(): img[m]=0; changed=True
    return img.astype(bool)
