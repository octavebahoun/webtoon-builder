"""Retire les aplats gris qu'ajoute parfois le générateur à un trait noir et blanc (cheveux ou vêtements grisés) :
on ne garde que les lignes, c'est-à-dire ce qui est plus sombre que son voisinage. L'original est gardé dans _brut/.
Usage : python 01_trait/aplats.py <dossier>/gen/c05.png [autres images...] [--bloc 21] [--seuil 12]
  bloc  : taille du voisinage (pixels, impair) ; seuil : écart au voisinage pour qu'un pixel compte comme trait.
"""
import argparse, os, shutil
import cv2

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('images', nargs='+')
ap.add_argument('--bloc', type=int, default=21)
ap.add_argument('--seuil', type=int, default=12)
a = ap.parse_args()
for p in a.images:
    brut = os.path.join(os.path.dirname(p), '_brut', os.path.basename(p))
    os.makedirs(os.path.dirname(brut), exist_ok=True)
    if not os.path.exists(brut): shutil.copy(p, brut)          # on repart toujours de l'original
    g = cv2.imread(brut, cv2.IMREAD_GRAYSCALE)
    t = cv2.adaptiveThreshold(cv2.GaussianBlur(g, (3, 3), 0), 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY,
                              a.bloc | 1, a.seuil)
    n, lab, st, _ = cv2.connectedComponentsWithStats(255 - t, connectivity=8)
    for i in range(1, n):                                         # poussières isolées
        if st[i, cv2.CC_STAT_AREA] < 12: t[lab == i] = 255
    cv2.imwrite(p, t)
    print(p, 'trait gardé :', round((t < 128).mean() * 100, 1), '% de l\'image')
