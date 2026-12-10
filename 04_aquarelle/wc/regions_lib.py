import cv2, numpy as np, sys
from PIL import Image
from scipy import ndimage as ndi
Image.MAX_IMAGE_PIXELS=None
def load(p,big=2000):
    im=Image.open(p).convert('L'); s=big/max(im.size)
    if s<1: im=im.resize((round(im.width*s),round(im.height*s)),Image.LANCZOS)
    return np.asarray(im)<128
def regions(L,r=3):
    ink_d=ndi.binary_dilation(L,iterations=r)
    reg,nr=ndi.label(~ink_d); return reg,nr
