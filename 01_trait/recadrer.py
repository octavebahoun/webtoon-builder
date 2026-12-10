"""Nettoie une image générée avant les étapes suivantes (à faire AVANT le guide de couleur et le noir et blanc).
  --cadre  : retire le cadre rectangulaire que le générateur dessine parfois autour de la scène (coupe à l'intérieur)
  --marges : retire les grandes marges blanches autour du dessin (garde 3 % de marge)
L'original est gardé dans <dossier>/_brut/.
Usage : python 01_trait/recadrer.py image.png [--cadre] [--marges]
"""
import os, shutil, sys
import numpy as np
from PIL import Image


def plus_long_trait(a):
    """Longueur du plus long segment noir continu de chaque ligne de `a` (booléen 2D)."""
    out = np.zeros(a.shape[0], int)
    for i, row in enumerate(a):
        d = np.diff(np.concatenate([[0], row.astype(np.int8), [0]]))
        s, e = np.flatnonzero(d == 1), np.flatnonzero(d == -1)
        if len(s): out[i] = (e - s).max()
    return out


def cadre(im, aire_min=0.3):
    """Cherche un rectangle de 4 longs traits droits (haut, bas, gauche, droite) et coupe à l'intérieur."""
    from scipy import ndimage as ndi
    g = ndi.binary_dilation(np.asarray(im.convert('L')) < 140, iterations=1); H, W = g.shape
    r = np.flatnonzero(plus_long_trait(g) > 0.45 * W); c = np.flatnonzero(plus_long_trait(g.T) > 0.45 * H)
    haut = [y for y in r if y < 0.4 * H]; bas = [y for y in r if y > 0.6 * H]
    gauche = [x for x in c if x < 0.4 * W]; droite = [x for x in c if x > 0.6 * W]
    if not (haut and bas and gauche and droite):
        return im, False
    m = max(4, int(0.006 * max(W, H)))
    box = (max(gauche) + m, max(haut) + m, min(droite) - m, min(bas) - m)
    if (box[2] - box[0]) * (box[3] - box[1]) < aire_min * W * H:   # trop petit : une porte, une fenêtre…
        return im, False
    return im.crop(box), True


def marges(im, garde=0.03):
    g = np.asarray(im.convert('L')) < 200; H, W = g.shape
    ys, xs = np.nonzero(g)
    if not len(ys): return im
    p = int(garde * max(W, H))
    return im.crop((max(0, xs.min() - p), max(0, ys.min() - p), min(W, xs.max() + p), min(H, ys.max() + p)))


if __name__ == '__main__':
    p = sys.argv[1]; im = Image.open(p).convert('RGB'); avant = im.size
    brut = os.path.join(os.path.dirname(p), '_brut'); os.makedirs(brut, exist_ok=True)
    if not os.path.exists(os.path.join(brut, os.path.basename(p))):
        shutil.copyfile(p, os.path.join(brut, os.path.basename(p)))
    if '--cadre' in sys.argv:
        im, ok = cadre(im); print('cadre', 'retiré' if ok else 'non trouvé')
    if '--marges' in sys.argv:
        im = marges(im)
    im.save(p); print(p, avant, '->', im.size)
