"""Carte des zones d'une case, pour placer les corrections à la main (pts de corriger()) sans viser à côté.

Usage : python 04_aquarelle/zones.py <storyboard.py> <dossier_case> <id> [--pts x,y x,y ...] [--zoom x0 y0 x1 y1] [--toutes]
  --pts    points à tester (fractions 0-1) ; sans --pts, ce sont les pts déjà notés dans corriger().
  --zoom   rectangle à agrandir (fractions) ; quadrillage tous les 5 % au lieu de 10 %.
  --toutes chaque zone d'une couleur au hasard (pour voir ce que la segmentation a fusionné).
Écrit <dossier_case>/aquarelle/_controle/<id>_zones.jpg : les zones touchées par les points en couleurs vives
(numérotées), le reste en gris clair ; un point sur un trait (ignoré par auto.py) est marqué d'une croix.
Affiche aussi, pour chaque point, sa zone, son aire et son étendue : une zone énorme = le point a fui dans le fond.
Même segmentation qu'auto.py (même encrage, même taille, même bille), donc mêmes zones.
"""
import argparse, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'wc'))
sys.path.insert(0, os.path.join(HERE, '..', '05_lettrage_export'))
import watercolor as WC
from regions_lib import load
from montage import charger_storyboard

POLICE = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
VIVES = [(230, 60, 60), (40, 150, 240), (60, 190, 90), (240, 160, 30), (170, 80, 220), (20, 190, 190), (240, 90, 180)]


def carte(c, D, pts, zoom=None, toutes=False, largeur=1000):
    L = load(os.path.join(D, 'lineart', c['id'] + '_simple.png'), dict(WC.EFFETS).get('size', 2000))
    H, W = L.shape
    lab, _ = WC.segment(L, c.get('ball', 6))
    if toutes:
        coul = np.random.default_rng(3).integers(150, 250, (lab.max() + 1, 3)).astype(np.uint8)
        img = coul[lab]
    else:
        img = np.full((H, W, 3), 238, np.uint8)
    infos = []
    for n, (fx, fy) in enumerate(pts):
        z = lab[min(H - 1, int(fy * H)), min(W - 1, int(fx * W))]
        if z > 0:
            m = lab == z; img[m] = VIVES[n % len(VIVES)]
            ys, xs = np.nonzero(m)
            infos.append(f'{n + 1} ({fx:.3f}, {fy:.3f}) zone {z} aire {100 * m.mean():.2f} % '
                         f'x {xs.min() / W:.2f}-{xs.max() / W:.2f} y {ys.min() / H:.2f}-{ys.max() / H:.2f}')
        else:
            infos.append(f'{n + 1} ({fx:.3f}, {fy:.3f}) SUR UN TRAIT : ignoré')
    img[L] = 0
    x0, y0, x1, y1 = zoom or (0, 0, 1, 1)
    box = (int(x0 * W), int(y0 * H), int(x1 * W), int(y1 * H))
    im = Image.fromarray(img).crop(box)
    k = largeur / im.width; im = im.resize((largeur, round(im.height * k)), Image.NEAREST)
    d = ImageDraw.Draw(im); f = ImageFont.truetype(POLICE, 15)
    def ecran(fx, fy): return ((fx * W - box[0]) * k, (fy * H - box[1]) * k)
    pas = 0.05 if zoom else 0.1
    for i in range(1, int(round(1 / pas))):
        v = i * pas
        if x0 < v < x1:
            X = ecran(v, 0)[0]; d.line([(X, 0), (X, im.height)], fill=(255, 0, 0), width=1)
            d.text((X + 2, 2), f'{v:.2f}', fill=(200, 0, 0), font=f)
        if y0 < v < y1:
            Y = ecran(0, v)[1]; d.line([(0, Y), (im.width, Y)], fill=(255, 0, 0), width=1)
            d.text((2, Y + 2), f'{v:.2f}', fill=(200, 0, 0), font=f)
    for n, (fx, fy) in enumerate(pts, 1):
        X, Y = ecran(fx, fy)
        d.ellipse([X - 5, Y - 5, X + 5, Y + 5], fill=(255, 255, 255), outline=(0, 0, 0), width=2)
        d.text((X + 8, Y - 9), str(n), fill=(0, 0, 0), font=f, stroke_width=2, stroke_fill=(255, 255, 255))
    out = os.path.join(D, 'aquarelle', '_controle', c['id'] + '_zones.jpg')
    os.makedirs(os.path.dirname(out), exist_ok=True); im.convert('RGB').save(out, quality=88)
    return out, infos


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('storyboard'); ap.add_argument('dossier'); ap.add_argument('id')
    ap.add_argument('--pts', nargs='*'); ap.add_argument('--zoom', nargs=4, type=float)
    ap.add_argument('--toutes', action='store_true')
    a = ap.parse_args()
    sb = charger_storyboard(a.storyboard)
    c = next(c for c in sb.CASES if c['id'] == a.id)
    pts = [tuple(float(v) for v in p.split(',')) for p in a.pts] if a.pts else [p for p, _ in c.get('pts', [])]
    out, infos = carte(c, a.dossier, pts, a.zoom, a.toutes)
    print('\n'.join(infos)); print(out)
