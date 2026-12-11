"""Contrôle d'un trait généré par l'IA : pas de couleur, pas d'aplat gris ou noir, pas trop de traits.
Le générateur ne garantit rien : on mesure chaque image, on la redemande si elle ne passe pas (avec un rappel
ajouté au prompt), on garde le meilleur essai, et s'il reste de la couleur ou des aplats on ne garde que les lignes
(aplats.py, original dans _brut/).
Usage : python 01_trait/controle.py image.png [...]      affiche les mesures et les défauts
"""
import os, shutil, sys
import cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generer import generer
from aplats import nettoyer

# seuils réglés sur des traits simples déjà validés (qui passent) et sur des fiches trop chargées (refusées)
SEUILS = dict(couleur=0.002,    # part de pixels nettement colorés
              gris=0.005,       # part de surface en aplat gris (l'anticrénelage des traits ne compte pas)
              noir=0.008,       # part de surface en aplat noir (les pupilles passent)
              longueur=12.0,    # longueur totale de trait, rapportée à la taille de l'image
              petits=400,       # petits traits isolés (hachures, rides, éclaboussures) par mégapixel
              epaisseur=6.5)    # épaisseur moyenne des traits, en pixels
NOMS = dict(couleur='couleur', gris='aplats gris', noir='aplats noirs', longueur='trop de traits',
            petits='hachures', epaisseur='traits trop épais')
RAPPEL_PROPRE = ("IMPORTANT: this is a coloring book page. Use ONLY black outlines on a pure white background: no color "
                 "at all, no grey, no shading, nothing filled in black. Every area inside the outlines stays white.")
RAPPEL_SIMPLE = ("IMPORTANT: draw it much simpler, with far fewer lines: only clean outlines, no hatching, no shading "
                 "strokes, no wrinkles drawn line by line, no texture, no ink splatter, thinner lines.")


def mesurer(chemin):
    im = cv2.imread(chemin); g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY); hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
    b = (g < 128).astype(np.uint8)
    a = cv2.connectedComponentsWithStats(b, connectivity=8)[2][1:, cv2.CC_STAT_AREA]
    d = cv2.distanceTransform(b, cv2.DIST_L2, 3)
    crete = (d >= cv2.dilate(d, np.ones((3, 3), np.uint8))) & (b > 0)
    ep = float(2 * d[crete].mean()) if crete.any() else 0.0
    return dict(couleur=float(((hsv[..., 1] > 64) & (hsv[..., 2] > 40)).mean()),
                gris=float(cv2.erode(((g > 70) & (g < 200)).astype(np.uint8), np.ones((5, 5), np.uint8)).mean()),
                noir=float(cv2.erode((g < 60).astype(np.uint8), np.ones((9, 9), np.uint8)).mean()),
                longueur=float(b.sum() / max(ep, 1.0) / sum(g.shape)),
                petits=float(((a >= 6) & (a <= 300)).sum() / (g.size / 1e6)), epaisseur=ep)


def defauts(m, seuils=None):
    s = dict(SEUILS, **(seuils or {}))
    return [k for k in s if m[k] > s[k]]


def score(m, seuils=None):
    s = dict(SEUILS, **(seuils or {}))
    return sum(max(0.0, m[k] / s[k] - 1) for k in s)


def generer_controle(prompt, sortie, refs=(), ratio=None, seuils=None, essais=3, prep=None, journal=None, nom=''):
    """Dessine jusqu'à `essais` fois et garde le meilleur. prep(chemin) : retouche de chaque essai (ex. cadre).
    Retourne (mesures, défauts restants)."""
    meilleur = None; p = prompt
    for k in range(essais):
        tmp = f'{sortie}.essai{k}.png'
        try:
            generer(p, tmp, refs=refs, ratio=ratio)
        except Exception as e:                        # quota épuisé, etc. : on garde le meilleur essai déjà reçu
            if meilleur is None: raise
            print(f'{nom} : nouvel essai impossible ({str(e)[:60]}…), on garde le meilleur', flush=True); break
        if prep: prep(tmp)
        m = mesurer(tmp); d = defauts(m, seuils); sc = score(m, seuils)
        if journal:
            journal(f"{nom} essai {k + 1} : " + ', '.join(f'{c}={m[c]:.4g}' for c in m) +
                    (' -> ' + ', '.join(NOMS[x] for x in d) if d else ' -> ok'))
        if meilleur is None or sc < meilleur[0]:
            if meilleur: os.remove(meilleur[1])
            meilleur = (sc, tmp, m, d)
        else: os.remove(tmp)
        if not d: break
        print(f'refait {nom} :', ', '.join(NOMS[x] for x in d), flush=True)
        rappels = ([RAPPEL_PROPRE] if set(d) & {'couleur', 'gris', 'noir'} else []) + \
                  ([RAPPEL_SIMPLE] if set(d) & {'longueur', 'petits', 'epaisseur'} else [])
        p = prompt + ' ' + ' '.join(rappels)
    _, tmp, m, d = meilleur
    brut = os.path.join(os.path.dirname(sortie), '_brut', os.path.basename(sortie))
    if set(d) & {'couleur', 'gris', 'noir'}:          # on ne garde que les lignes ; original dans _brut/
        os.makedirs(os.path.dirname(brut), exist_ok=True); shutil.copy(tmp, brut)
        nettoyer(tmp, brut=brut)                      # nettoyé avant la mise en place : jamais vu sale par la suite
        print(f'{nom} : couleur ou aplats retirés (original dans _brut/)', flush=True)
    elif os.path.exists(brut): os.remove(brut)        # ancien original d'une version précédente
    os.replace(tmp, sortie)
    return m, d


if __name__ == '__main__':
    for p in sys.argv[1:]:
        m = mesurer(p); d = defauts(m)
        print(p, ' '.join(f'{c}={m[c]:.4g}' for c in m), '->', ', '.join(NOMS[x] for x in d) or 'ok')
