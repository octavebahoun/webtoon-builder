"""Rendus couleur de la chaîne, peints par NOTRE code à partir de l'encrage 1-bit et du guide de couleurs à plat
(mêmes zones, même palette, mêmes corrections pts/polys que auto.py). L'IA ne fait que le trait et le guide.
Vocabulaire des styles (type de trait à demander + rendu) : config/styles.py. Validés : aquarelle, coreen, encre.

  coreen   : webtoon numérique. Aplats, ombres franches (cel shading), dégradé doux, reflets brillants dans les
             cheveux, joues rosées, lumière de contour colorée, fond néon avec rectangles « glitch ».
  encre    : encre et aquarelle. Notre aquarelle poussée (lavis plus libres, bords plus marqués), palette chaude
             limitée, taches, éclaboussures et coulures, bas du personnage fondu dans le papier, trait noir franc.
  realiste : peinture réaliste. Modelé doux (volume), lumière chaude et ombres froides, touches de pinceau (filtre de
             Kuwahara), trait fondu dans la couleur, bas inachevé, fond blanc.
  semi     : semi-réaliste. Modelé lissé (aérographe), reflets doux, joues rosées, trait fin teinté, fond sombre.
  aquarelle: l'aquarelle d'auto.py (même sortie), pour tout passer par ce seul outil.
  (semi et realiste : en essai, pas encore validés.)

Le volume vient de la forme des zones : chaque zone est « gonflée » (distance au bord -> relief arrondi), puis
éclairée par une lumière venant du haut à gauche.

Usage : python 04_aquarelle/rendus.py <storyboard.py> <dossier> [ids...]
  style = champ « rendu » de la case, sinon RENDU du storyboard ; lit lineart/<id>_simple.png + guide/<id>.png ;
  écrit rendu/<id>_<style>.png (montage : montage.py $S $D/rendu $D/export ch1 _<style>.png).
Champs facultatifs d'une case : joues=[(x, y, rayon)] en fractions de l'image (joues, nez, oreilles),
lumiere=(lx, ly, lz), fond (ambiance ; 'neon' pour le coréen), taches (encre : 0 = sans, 1 = normal),
fondu_bas (encre : False pour garder le bas). Une matière « cou » (couleur de la peau, posée par pts) reçoit l'ombre
du menton.
"""
import os, sys
import cv2, numpy as np
from PIL import Image
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import auto
from auto import hexc, WC, charger_storyboard

LUMIERE = (-0.45, -0.55, 0.70)          # vers la lumière : haut-gauche, devant


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def masque(M, mats, *motifs):
    ii = [i for i, m in enumerate(mats) if any(t in m for t in motifs)]
    return np.isin(M, ii) if ii else np.zeros(M.shape, bool)


def bombe(d, etiq, n):
    """Profil arrondi : hauteur selon la distance au bord, rapportée au rayon de la région."""
    dmax = np.asarray(ndi.maximum(d, etiq, index=np.arange(n)), np.float32)
    R = np.maximum(np.nan_to_num(dmax), 1)[etiq]
    return R * np.sqrt(np.clip(1 - (1 - np.clip(d / R, 0, 1)) ** 2, 0, 1))


# part du relief « par zone » (chaque mèche, chaque pli) ajoutée au relief « par matière » (grandes formes)
DETAIL = {'cheveux': 1.0, 'peau': 0.06, 'cou': 0.06, 'levres': 0.1}


def relief(r, aplat=0.6, flou=0.003, lumiere=LUMIERE):
    """Relief = grandes formes (chaque région d'une même matière, bombée) + détail (chaque zone de l'encrage,
    surtout les mèches), puis éclairage diffus et spéculaire."""
    lab, n, S, M, mats = r['lab'], r['n'], r['S'], r['M'], r['mats']
    dz = ndi.distance_transform_edt(lab > 0).astype(np.float32)
    hz = bombe(dz, lab, n)
    etiq = np.zeros(M.shape, np.int32); dm = np.zeros(M.shape, np.float32); k = 1
    w = np.full(M.shape, 0.3, np.float32)                   # détail par défaut (plis des vêtements)
    for i, m_ in enumerate(mats):
        if i == 0: continue
        m = M == i
        if not m.any(): continue
        lb, nb = ndi.label(m); etiq[m] = lb[m] + k - 1; k += nb
        dm[m] = ndi.distance_transform_edt(m)[m]
        for cle, v in DETAIL.items():
            if cle in m_: w[m] = v
    hm = bombe(dm, etiq, k)
    h = aplat * np.where(w >= 1, hz, hm + w * hz)
    h[M == 0] = 0
    h = cv2.GaussianBlur(h, (0, 0), max(1.0, S * flou))
    gy, gx = np.gradient(h)
    nz = 1 / np.sqrt(gx ** 2 + gy ** 2 + 1); nx, ny = -gx * nz, -gy * nz
    l = np.array(lumiere, np.float32); l /= np.linalg.norm(l)
    diffus = np.clip(nx * l[0] + ny * l[1] + nz * l[2], 0, 1)
    hv = l + np.array([0, 0, 1], np.float32); hv /= np.linalg.norm(hv)
    spec = np.clip(nx * hv[0] + ny * hv[1] + nz * hv[2], 0, 1)
    return diffus, spec


def portee(M, mats, occ, rec, dist, lumiere=LUMIERE):
    """Ombre portée des matières `occ` sur les matières `rec`, décalée à l'opposé de la lumière."""
    o = masque(M, mats, *occ); rc = masque(M, mats, *rec)
    if not o.any() or not rc.any(): return np.zeros(M.shape, bool)
    l = np.array(lumiere[:2], np.float32); l /= np.linalg.norm(l)
    sh = ndi.shift(o.astype(np.uint8), (-l[1] * dist, -l[0] * dist), order=0, mode='constant') > 0
    return rc & sh & ~o


def ombres_portees(r, lumiere):
    M, mats, S = r['M'], r['mats'], r['S']
    p = portee(M, mats, ('cheveux',), ('peau', 'cou'), S * 0.012, lumiere)      # mèches sur le front
    p |= portee(M, mats, ('peau', 'cheveux'), ('cou',), S * 0.03, lumiere)     # menton sur le cou
    p |= portee(M, mats, ('veste',), ('cou', 'tshirt'), S * 0.012, lumiere)    # col sur le cou
    return p.astype(np.float32)


def joues(c, H, W, S):
    a = np.zeros((H, W), np.float32)
    yy, xx = np.ogrid[0:H, 0:W]
    for x, y, rad in c.get('joues', []):
        rr = rad * S
        a = np.maximum(a, np.exp(-2 * (((xx - x * W) ** 2 + (yy - y * H) ** 2) / rr ** 2)).astype(np.float32))
    return a


def trait(img, L, S, couleur=None, alpha=1.0, flou=None, local=None):
    """Remet le trait : noir (couleur) ou teinté par la couleur locale (local = facteur d'assombrissement)."""
    a = np.clip(cv2.GaussianBlur(L.astype(np.float32), (0, 0), flou or S / 2500), 0, 1)[..., None] * alpha
    if local is not None:
        col = cv2.GaussianBlur(img, (0, 0), 3) * local
    else:
        col = np.array(couleur, np.float32)            # une couleur, ou une image de couleurs (couleur_traits)
    return img * (1 - a) + col * a


def couleur_traits(c, H, W, base):
    """Couleur du trait pixel par pixel : base partout, sauf dans les polygones de traits_couleur=[(hex, [[(x, y)...]])]
    (ex. une coulée de sang dessinée en trait plein, à mettre en rouge)."""
    col = np.empty((H, W, 3), np.float32); col[:] = base
    for hx, polys in c.get('traits_couleur', []):
        col[WC.poly_mask(H, W, polys)] = hexc(hx)
    return col


def ecran(a, b): return 255 - (255 - a) * (255 - b) / 255


# ------------------------------------------------------------------ coréen
def fond_neon(H, W):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    t = np.clip(0.5 + 0.75 * (xx / W - 0.5) - 0.75 * (yy / H - 0.5), 0, 1)[..., None]
    bleu, violet, rose = hexc('8ec8f6'), hexc('c4a6f0'), hexc('f4a7ea')
    img = np.where(t < 0.5, bleu * (1 - 2 * t) + violet * 2 * t, violet * (2 - 2 * t) + rose * (2 * t - 1))
    rng = np.random.default_rng(3)
    for _ in range(26):                                     # rectangles « glitch »
        w, h = rng.uniform(0.02, 0.16) * W, rng.uniform(0.008, 0.02) * H
        x0, y0 = rng.uniform(-0.05, 1) * W, rng.uniform(0, 1) * H
        x1, y1, x2, y2 = int(max(0, x0)), int(max(0, y0)), int(min(W, x0 + w)), int(min(H, y0 + h))
        a = rng.uniform(0.25, 0.55)
        img[y1:y2, x1:x2] = img[y1:y2, x1:x2] * (1 - a) + 255 * a
    return img


def r_coreen(r, c, tune):
    L, H, W, S, M, mats, pigl, isbg = (r[k] for k in ('L', 'H', 'W', 'S', 'M', 'mats', 'pigl', 'isbg'))
    lum = c.get('lumiere', LUMIERE)
    diffus, spec = relief(r, aplat=0.6, flou=0.003, lumiere=lum)
    base = pigl[M].astype(np.float32)
    peau = masque(M, mats, 'peau', 'cou'); cheveux = masque(M, mats, 'cheveux')
    ombre = base * np.array([0.70, 0.70, 0.84], np.float32)                 # ombre froide violacée
    ombre[peau] = base[peau] * np.array([0.90, 0.78, 0.79], np.float32)      # peau : ombre rosée
    t = np.maximum(smoothstep(0.47, 0.37, diffus), ombres_portees(r, lum))   # ombre franche (cel)
    t = cv2.GaussianBlur(t, (0, 0), 0.8)[..., None]
    img = base * (1 - t) + ombre * t
    img *= (1.05 - 0.12 * np.linspace(0, 1, H, dtype=np.float32))[:, None, None]   # dégradé doux haut -> bas
    hl = cv2.GaussianBlur((smoothstep(0.80, 0.88, spec) * cheveux).astype(np.float32), (0, 0), 0.8)[..., None]
    img = img * (1 - 0.75 * hl) + np.array([235, 225, 255], np.float32) * 0.75 * hl    # reflets brillants
    a = (joues(c, H, W, S) * peau)[..., None] * 0.35
    img = img * (1 - a) + hexc('f07f8a') * a
    bg = fond_neon(H, W) if c.get('fond') == 'neon' else auto.fond(c.get('fond', 'papier'), H, W, S)
    perso = ~isbg
    dist, ind = ndi.distance_transform_edt(perso, return_indices=True)
    rim = (np.exp(-(dist / (S * 0.007)) ** 2) * perso).astype(np.float32)[..., None] * 0.55
    img = img * (1 - rim) + ecran(img, bg[ind[0], ind[1]]) * rim             # lumière de contour colorée
    img[isbg] = bg[isbg]
    img = trait(img, L, S, couleur=(28, 22, 38))
    return np.clip(img, 0, 255).astype(np.uint8)


# ------------------------------------------------------------------ semi-réaliste
def modele(r, c, aplat, flou, amb, dif, flou_f, chaud, froid, rouge):
    """Modelé doux commun au semi-réaliste et au réaliste : base fondue, lumière chaude, ombre froide, peau rosée."""
    L, H, W, S, M, mats, pigl = (r[k] for k in ('L', 'H', 'W', 'S', 'M', 'mats', 'pigl'))
    lum = c.get('lumiere', LUMIERE)
    diffus, spec = relief(r, aplat=aplat, flou=flou, lumiere=lum)
    base = cv2.GaussianBlur(pigl[M].astype(np.float32), (0, 0), 1.5)
    peau = masque(M, mats, 'peau', 'cou'); cheveux = masque(M, mats, 'cheveux')
    f = cv2.GaussianBlur(amb + dif * diffus, (0, 0), S * flou_f)
    f *= 1 - 0.30 * cv2.GaussianBlur(ombres_portees(r, lum), (0, 0), S * 0.004)
    img = base * f[..., None]
    o = np.clip((1 - f) / 0.4, 0, 1)[..., None]; cl = np.clip((f - 1) / 0.2, 0, 1)[..., None]
    teinte_o = np.where(peau[..., None], np.array(rouge, np.float32), np.array(froid, np.float32))
    img = img * (1 + o * (teinte_o - 1)) * (1 + cl * (np.array(chaud, np.float32) - 1))
    return img, spec, peau, cheveux


def fond_sombre(H, W, S):
    g = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    img = hexc('2c2e32') * (1 - g) + hexc('4a4d53') * g
    return img * (1 - 0.05 * (WC.noise(H, W, S / 5, 21)[..., None] - 0.5))


def r_semi(r, c, tune):
    L, H, W, S, isbg = (r[k] for k in ('L', 'H', 'W', 'S', 'isbg'))
    img, spec, peau, cheveux = modele(r, c, 0.5, 0.006, 0.64, 0.52, 0.004,
                                      chaud=(1.03, 1.0, 0.97), froid=(0.92, 0.95, 1.06), rouge=(1.04, 0.86, 0.84))
    sh = cv2.GaussianBlur((spec ** 14 * cheveux * 0.28 + spec ** 40 * peau * 0.12).astype(np.float32), (0, 0), S * 0.004)
    img = img + (255 - img) * sh[..., None]                                    # reflets doux
    a = (joues(c, H, W, S) * peau)[..., None] * 0.22
    img = img * (1 - a) + hexc('e88a8a') * a
    bg = fond_sombre(H, W, S); img[isbg] = bg[isbg]
    img = trait(img, L, S, alpha=0.9, flou=0.9, local=0.33)                    # trait fin teinté
    img *= (1 + 0.025 * (WC.noise(H, W, S / 400, 22) - 0.5))[..., None]       # grain léger
    return np.clip(img, 0, 255).astype(np.uint8)


# ------------------------------------------------------------------ peinture réaliste
def kuwahara(img, rayon):
    """Filtre de Kuwahara : dans chacun des 4 quarts autour du pixel, on garde la moyenne du quart le plus uniforme."""
    k = rayon + 1; h = rayon // 2
    m = cv2.blur(img, (k, k)); v = (cv2.blur(img * img, (k, k)) - m * m).sum(2)
    P = lambda a: np.pad(a, ((h, h), (h, h)) + ((0, 0),) * (a.ndim - 2), mode='edge')
    mp, vp = P(m), P(v); H, W = v.shape
    best = np.full((H, W), np.inf, np.float32); out = np.zeros_like(img)
    for dy in (0, 2 * h):
        for dx in (0, 2 * h):
            vv = vp[dy:dy + H, dx:dx + W]; mm = mp[dy:dy + H, dx:dx + W]
            pick = vv < best; best[pick] = vv[pick]; out[pick] = mm[pick]
    return out


def coups_de_pinceau(H, W, S, angle=35, long=0.04, graine=31):
    rng = np.random.default_rng(graine)
    bruit = cv2.GaussianBlur(rng.random((H, W), dtype=np.float32), (0, 0), 3.0)
    n = max(5, int(S * long)); k = np.zeros((n, n), np.float32)
    c = (n - 1) / 2; t = np.radians(angle)
    for i in np.linspace(-c, c, 3 * n):
        k[int(round(c + i * np.sin(t))), int(round(c + i * np.cos(t)))] = 1
    tex = cv2.filter2D(bruit, -1, k / k.sum())
    return (tex - tex.mean()) / (tex.std() + 1e-6)


def r_realiste(r, c, tune):
    L, H, W, S, isbg = (r[k] for k in ('L', 'H', 'W', 'S', 'isbg'))
    img, spec, peau, cheveux = modele(r, c, 0.55, 0.008, 0.50, 0.72, 0.006,
                                      chaud=(1.05, 1.0, 0.94), froid=(0.90, 0.94, 1.07), rouge=(1.06, 0.85, 0.82))
    sh = cv2.GaussianBlur((spec ** 12 * cheveux * 0.35 + spec ** 30 * peau * 0.10).astype(np.float32), (0, 0), S * 0.003)
    img = img + (255 - img) * sh[..., None]
    a = (joues(c, H, W, S) * peau)[..., None] * 0.12
    img = img * (1 - a) + hexc('e07f7a') * a
    img = cv2.bilateralFilter(img.astype(np.float32), 0, 18, S * 0.004)        # peinture lissée, bords gardés
    img = trait(img, L, S, alpha=0.5, flou=1.3, local=0.5)                       # trait fondu dans la couleur
    perso = ~isbg
    var = 0.6 * WC.noise(H, W, S / 25, 41) + 0.4 * WC.noise(H, W, S / 70, 42)   # variations de pâte
    img[perso] *= (1 + 0.06 * (var - 0.5))[perso][:, None]
    img[perso] *= (1 + 0.012 * coups_de_pinceau(H, W, S, angle=60, long=0.02))[perso][:, None]
    blanc = np.empty_like(img); blanc[:] = hexc('fbfaf8')
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    bas = smoothstep(0.78, 0.97, yy + 0.03 * (WC.noise(H, W, S / 20, 33) - 0.5))   # bas qui s'efface doucement
    garde = cv2.GaussianBlur(perso.astype(np.float32), (0, 0), 1.5) * (1 - bas)
    garde = garde[..., None]
    img = img * garde + blanc * (1 - garde)
    return np.clip(img, 0, 255).astype(np.uint8)


# ------------------------------------------------------------------ encre + aquarelle
RAMPE = [(0.0, '1f1a19'), (0.30, '6e3424'), (0.55, 'c8703f'), (0.78, 'ecc9a5'), (1.0, 'f8f2e7')]
# encre : palette limitée selon l'ambiance de la case (champ rampe, sinon d'après fond) + couleurs des taches
RAMPES = {'chaude': RAMPE,
          'crepuscule': [(0.0, '2a1620'), (0.30, '7a2e2a'), (0.55, 'd9743a'), (0.78, 'f2c08f'), (1.0, 'fbefdf')],
          'nuit': [(0.0, '14151f'), (0.30, '2e3550'), (0.55, '5a6f94'), (0.78, 'b9c3d8'), (1.0, 'eef1f7')],
          'souvenir': [(0.0, '2b2420'), (0.30, '6b5040'), (0.55, 'b08d6c'), (0.78, 'e3cfb4'), (1.0, 'f8f1e6')]}
TACHES = {'chaude': ['d9692f', 'b5452a', '8fa58a'], 'crepuscule': ['e07a3a', 'b5452a', 'c9877a'],
          'nuit': ['4d5f8a', '2f3a5c', '8a9ab8'], 'souvenir': ['c89a6a', '9a6b4a', 'a9b59a']}
AMB_RAMPE = {'nuit': 'nuit', 'souvenir': 'souvenir', 'crepuscule': 'crepuscule'}


def rampe(lum, pts=RAMPE):
    xs = [p for p, _ in pts]; cs = np.array([hexc(h) for _, h in pts])
    return np.stack([np.interp(lum, xs, cs[:, k]) for k in range(3)], -1).astype(np.float32)


def tache(img, cx, cy, rad, col, alpha, rng, seul=None):
    """Tache d'aquarelle : bord irrégulier, pigment plus dense au bord, mélange en multiplication."""
    H, W = img.shape[:2]
    x0, x1, y0, y1 = int(max(0, cx - 1.5 * rad)), int(min(W, cx + 1.5 * rad)), int(max(0, cy - 1.5 * rad)), int(min(H, cy + 1.5 * rad))
    if x1 <= x0 or y1 <= y0: return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    ang = np.arctan2(yy - cy, xx - cx)
    k = 1 + sum(rng.uniform(0.03, 0.10) * np.sin(rng.integers(1, 4) * ang + rng.uniform(0, 6.3)) for _ in range(3))
    d = np.hypot(xx - cx, yy - cy) / (rad * k)
    a = (d < 1) * alpha * (0.75 + 0.25 * smoothstep(0.7, 1.0, d))
    if seul is not None: a = a * seul[y0:y1, x0:x1]
    a = a[..., None]
    img[y0:y1, x0:x1] *= 1 - a * (1 - np.array(col, np.float32) / 255)


def r_encre(r, c, tune):
    L, H, W, S, isbg = (r[k] for k in ('L', 'H', 'W', 'S', 'isbg'))
    t2 = dict(tune); t2.update(wash=0.30, edge_amp=0.32, bleed=0.014, hl=0.12)
    img = auto.aquarelle(r, c, t2).astype(np.float32)
    perso = ~isbg
    lum = (img @ np.array([0.299, 0.587, 0.114], np.float32)) / 255
    amb = c.get('rampe') or AMB_RAMPE.get(c.get('fond'), 'chaude')
    mix = c.get('mix_rampe', 0.5)
    img[perso] = img[perso] * (1 - mix) + rampe(lum[perso], RAMPES[amb]) * mix  # palette limitée (chaude par défaut)
    rng = np.random.default_rng(11)
    COUL = [hexc(h) for h in TACHES[amb]]
    dist = ndi.distance_transform_edt(~perso)
    ys, xs = np.nonzero(perso); cx0, cy0 = xs.mean(), ys.mean()
    lab, _ = ndi.label(isbg)                                                     # fond « ouvert » : relié au bord de l'image, ou grand
    taille = np.bincount(lab.ravel())                                            # (un trou de fond entre bras et buste n'en est pas)
    garder = taille >= 0.02 * H * W
    garder[np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))] = True; garder[0] = False
    ouvert = garder[lab]
    fondm = ouvert.astype(np.float32)                                            # taches et coulures : fond ouvert seulement
    nt = c.get('taches', 1)
    for _ in range(int(8 * nt)):                                                 # grandes taches derrière
        ang = rng.uniform(-np.pi, np.pi); rr = rng.uniform(0.25, 0.42) * S
        tache(img, cx0 + rr * np.cos(ang) * 0.9, cy0 + rr * np.sin(ang) * 0.8, rng.uniform(0.04, 0.08) * S,
              COUL[rng.choice(3, p=[0.5, 0.35, 0.15])], rng.uniform(0.35, 0.55), rng, seul=fondm)
    pts = np.argwhere((dist > 0) & (dist < 0.12 * S))
    visage0 = masque(r['M'], r['mats'], 'peau', 'cou', 'yeux', 'levres')
    visage = ndi.binary_dilation(visage0, iterations=max(2, int(S * 0.01)))
    hors_visage = (~visage).astype(np.float32)                                   # pas de taches sur les visages
    dvis = ndi.distance_transform_edt(~visage0) if visage0.any() else np.full((H, W), np.inf)
    n_trous = 0
    for _ in range(int(170 * nt) if len(pts) else 0):                            # éclaboussures
        y, x = pts[rng.integers(len(pts))]
        rad = S * 0.003 * (1 + 7 * rng.random() ** 3)
        col = COUL[rng.choice(3, p=[0.45, 0.35, 0.2])]
        al = rng.uniform(0.5, 0.8)
        if not ouvert[y, x]: al = 0.0; n_trous += 1                              # dans un trou du fond : rien
        elif dvis[y, x] < 1.4 * rad + S * 0.01: al = 0.0                        # trop près d'un visage : rien (même tirage, le reste ne bouge pas)
        tache(img, x, y, rad, col, al, rng, seul=hors_visage)
    if n_trous: print(c['id'], 'éclaboussures retirées dans des trous du fond :', n_trous, flush=True)
    bords = np.argwhere(isbg & (dist > 0.02 * S) & (dist < 0.08 * S))
    for _ in range(int(4 * nt) if len(bords) else 0):                            # coulures, dans le fond seulement
        y, x = bords[rng.integers(len(bords))]; w = rng.uniform(0.003, 0.006) * S
        col = COUL[rng.choice(2)]
        for k in range(0, int(rng.uniform(0.04, 0.10) * S), 2):
            tache(img, x, y + k, max(1.5, w * (1 - k / (0.12 * S)) ** 0.5), col, 0.10, rng, seul=fondm)
        tache(img, x, y + k, w * 1.4, col, 0.5, rng, seul=fondm)
    papier = auto.fond('papier', H, W, S)
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    bord = yy + 0.07 * (WC.noise(H, W, S / 40, 23) - 0.5) + 0.03 * (WC.noise(H, W, S / 120, 24) - 0.5)
    bas = smoothstep(0.90, 0.93, bord)                                           # bas arrêté net, bord irrégulier
    garde = np.where(isbg, 1.0, 1 - bas).astype(np.float32)[..., None]
    if c.get('fondu_bas', True): img = img * garde + papier * (1 - garde)
    img = trait(img, L, S, couleur=couleur_traits(c, H, W, (22, 18, 20)), alpha=0.9, flou=0.7)  # encre noire franche
    return np.clip(img, 0, 255).astype(np.uint8)


def nettoyer_blancs(r):
    """Les zones restées blanches qui touchent le fond deviennent du fond (sinon : halos blancs autour des cheveux
    sur un fond sombre) ; les petites zones blanches presque entourées de cheveux deviennent des cheveux."""
    M, S, mats = r['M'].copy(), r['S'], r['mats']
    b = M == 1
    if not b.any(): return r
    lb, nb = ndi.label(b)
    pres = ndi.binary_dilation(M == 0, iterations=max(2, int(S * 0.008)))
    touche = np.unique(lb[pres & b]); touche = touche[touche > 0]
    M[np.isin(lb, touche)] = 0
    ch = [i for i, m in enumerate(mats) if 'cheveux' in m]
    visage = [i for i, m in enumerate(mats) if any(t in m for t in ('peau', 'cou', 'yeux', 'levres'))]
    for j, sl in enumerate(ndi.find_objects(lb), 1):
        if j in touche or sl is None: continue
        if (lb[sl] == j).sum() > 0.02 * M.size: continue
        ys, xs = sl; pad = max(3, int(S * 0.006))
        sl2 = (slice(max(0, ys.start - pad), ys.stop + pad), slice(max(0, xs.start - pad), xs.stop + pad))
        z2 = lb[sl2] == j
        autour = M[sl2][ndi.binary_dilation(z2, iterations=pad) & ~z2]
        if not len(autour) or np.isin(autour, visage).mean() > 0.3: continue   # blanc des yeux, reflets : on garde
        if ch and np.isin(autour, ch).mean() > 0.6: M[sl2][z2] = ch[0]    # trou entre deux mèches
        else: M[sl2][z2] = 0                                              # trou entre cheveux, fleurs, fond
    return dict(r, M=M, isbg=M == 0)


RENDUS = {'coreen': r_coreen, 'encre': r_encre, 'aquarelle': lambda r, c, tune: auto.aquarelle(r, c, tune),
          'semi': r_semi, 'realiste': r_realiste}

if __name__ == '__main__':
    sb = charger_storyboard(sys.argv[1]); D = sys.argv[2]; ids = sys.argv[3:]
    palette = {k: (v[0], v[1]) for k, v in sb.bible.PALETTE.items()}
    tune = dict(WC.EFFETS)
    for c in sb.CASES:
        style = c.get('rendu') or getattr(sb, 'RENDU', None)
        if (ids and c['id'] not in ids) or style not in RENDUS: continue
        if not (os.path.exists(os.path.join(D, 'lineart', c['id'] + '_simple.png')) and
                os.path.exists(os.path.join(D, 'guide', c['id'] + '.png'))):
            print(c['id'], 'trait ou guide manquant', flush=True); continue
        if hasattr(sb, 'palette_case'): c['snap'] = sb.palette_case(c)
        r = nettoyer_blancs(auto.matieres(c, D, palette, tune))
        out = RENDUS[style](r, c, tune)
        os.makedirs(os.path.join(D, 'rendu'), exist_ok=True)
        dest = os.path.join(D, 'rendu', f"{c['id']}_{style}.png")
        tmp = f'{dest}.{os.getpid()}.tmp.png'                      # nom propre au processus : deux rendus en même temps
        Image.fromarray(out).save(tmp); os.replace(tmp, dest)      # ne se marchent pas dessus ; jamais à moitié écrit
        print(c['id'], style, 'ok', out.shape, 'zones', r['n'] - 1, 'recalage', round(r['cc'], 2), flush=True)
