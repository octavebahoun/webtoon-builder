"""Retire les aplats gris (ou la couleur) qu'ajoute parfois le générateur à un trait noir et blanc : on ne garde que
les lignes, c'est-à-dire ce qui est plus sombre que son voisinage. L'original est gardé dans _brut/.
Usage : python 01_trait/aplats.py <dossier>/gen/c05.png [autres images...] [--bloc 21] [--seuil 12]
  bloc  : taille du voisinage (pixels, impair) ; seuil : écart au voisinage pour qu'un pixel compte comme trait.
generer_cases.py l'applique tout seul quand un trait garde de la couleur ou des aplats après ses essais.
"""
import argparse, os, shutil
import cv2


def nettoyer(p, bloc=21, seuil=12, neuf=False, brut=None):
    """neuf=True : l'image vient d'être générée, elle remplace l'original gardé dans _brut/.
    brut : chemin de l'original s'il n'est pas <dossier>/_brut/<nom> (image encore en fichier temporaire)."""
    brut = brut or os.path.join(os.path.dirname(p), '_brut', os.path.basename(p))
    os.makedirs(os.path.dirname(brut), exist_ok=True)
    if neuf or not os.path.exists(brut): shutil.copy(p, brut)    # on repart toujours de l'original
    g = cv2.imread(brut, cv2.IMREAD_GRAYSCALE)
    t = cv2.adaptiveThreshold(cv2.GaussianBlur(g, (3, 3), 0), 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY,
                              bloc | 1, seuil)
    n, lab, st, _ = cv2.connectedComponentsWithStats(255 - t, connectivity=8)
    for i in range(1, n):                                         # poussières isolées
        if st[i, cv2.CC_STAT_AREA] < 12: t[lab == i] = 255
    cv2.imwrite(p, t)
    return float((t < 128).mean())


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('images', nargs='+')
    ap.add_argument('--bloc', type=int, default=21)
    ap.add_argument('--seuil', type=int, default=12)
    a = ap.parse_args()
    for p in a.images:
        print(p, 'trait gardé :', round(nettoyer(p, a.bloc, a.seuil) * 100, 1), "% de l'image")
