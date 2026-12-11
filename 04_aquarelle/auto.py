"""Aquarelle automatique d'une case à partir de son encrage 1-bit et d'un guide de couleurs à plat.

Même rendu que watercolor.py (lavis irrégulier, bords foncés, débord, ombre en lavis, reflets des cheveux,
papier, trait adouci), mais sans numéros de zones à relever à la main :
 1. segmentation « bille roulante » de l'encrage (comme watercolor.py) ;
 2. chaque zone prend la couleur médiane du guide (généré par guides.py), recalé sur l'encrage ;
 3. cette couleur est ramenée à la palette de l'histoire quand elle en est proche (personnages constants) ;
 4. les grandes zones blanches qui touchent le bord deviennent le fond (lavis selon l'ambiance de la case) ;
 5. corrections manuelles possibles par case dans le storyboard : pts, polys, ball (voir corriger()).

Usage : python 04_aquarelle/auto.py <storyboard.py> <dossier_case> [c01 c02 ...]
  lit lineart/<id>_simple.png + guide/<id>.png, écrit aquarelle/<id>_aquarelle.png et aquarelle/_controle/.
"""
import os, sys
import cv2, numpy as np
from PIL import Image
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'wc'))
sys.path.insert(0, os.path.join(HERE, '..', '05_lettrage_export'))
import watercolor as WC                      # noise, segment, poly_mask, réglages d'effets (EFFETS)
from regions_lib import load
from montage import charger_storyboard
Image.MAX_IMAGE_PIXELS = None


def hexc(h): return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32)


def to_lab(rgb):
    """RGB 0-255 (…,3) -> L*a*b* (L 0-100)."""
    a = np.asarray(rgb, np.float32).reshape(-1, 1, 3) / 255.0
    return cv2.cvtColor(a, cv2.COLOR_RGB2LAB).reshape(np.shape(rgb))


def aligner(guide, L):
    """Recale le guide sur l'encrage (affine, ECC). Repli sur l'identité si le recalage est douteux."""
    H, W = L.shape; f = 4
    a = cv2.GaussianBlur(L.astype(np.float32), (0, 0), 4)
    b = cv2.GaussianBlur((cv2.cvtColor(guide, cv2.COLOR_RGB2GRAY) < 90).astype(np.float32), (0, 0), 4)
    a = cv2.resize(a, (W // f, H // f), interpolation=cv2.INTER_AREA)
    b = cv2.resize(b, (W // f, H // f), interpolation=cv2.INTER_AREA)
    M = np.eye(2, 3, dtype=np.float32)
    try:
        cc, M = cv2.findTransformECC(a, b, M, cv2.MOTION_AFFINE,
                                     (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-6), None, 5)
    except cv2.error:
        return guide, 0.0
    sx, sy = np.hypot(M[0, 0], M[1, 0]), np.hypot(M[0, 1], M[1, 1])
    if cc < 0.3 or not (0.9 < sx < 1.1 and 0.9 < sy < 1.1) or abs(M[0, 2]) > 0.06 * W / f or abs(M[1, 2]) > 0.06 * H / f:
        return guide, float(cc)
    M[:, 2] *= f
    # ECC : guide(M·x) ≈ encrage(x)  ->  lecture inverse
    return cv2.warpAffine(guide, M, (W, H), flags=cv2.INTER_LINEAR + cv2.WARP_INVERSE_MAP,
                          borderMode=cv2.BORDER_REPLICATE), float(cc)


def fond(kind, H, W, S):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    g = (yy / H)[..., None]
    if kind == 'nuit':
        img = hexc('dde2ee') * (1 - g) + hexc('f0f2f7') * g
    elif kind == 'matin':
        img = hexc('fff5df') * (1 - g) + hexc('fdfaf3') * g
        d = np.clip(1 - np.hypot((xx - 0.1 * W) / (0.9 * W), (yy - 0.05 * H) / (0.9 * H)), 0, 1)[..., None] ** 1.5
        img = img * (1 - 0.25 * d) + hexc('fde3a0') * 0.25 * d
    elif kind == 'froid':
        img = hexc('e6eaf0') * (1 - g) + hexc('d4dbe4') * g
    elif kind == 'crepuscule':
        img = hexc('f4d2b2') * (1 - g) + hexc('fbf0e4') * g
    elif kind == 'souvenir':
        img = hexc('f6eddf') * (1 - g) + hexc('efe3cf') * g
    elif kind == 'halo':
        img = np.empty((H, W, 3), np.float32); img[:] = hexc('fbf7ef')
        d = np.clip(1 - np.hypot((xx - 0.5 * W) / (0.45 * W), (yy - 0.45 * H) / (0.45 * W)), 0, 1)[..., None] ** 1.4
        img = img * (1 - 0.6 * d) + hexc('f8dc8e') * 0.6 * d
    else:
        img = np.empty((H, W, 3), np.float32); img[:] = hexc('fbf7ef')
        dc = np.clip(np.hypot((xx - 0.5 * W) / (0.7 * W), (yy - 0.4 * H) / (0.7 * H)) - 0.5, 0, 1)[..., None] * 0.25
        img = img * (1 - dc) + hexc('dfe6ee') * dc
    return img * (1 - 0.03 * WC.noise(H, W, S / 6, 11)[..., None])


TEINTES = {'nuit': (0.97, 0.98, 1.0), 'matin': (1.01, 1.0, 0.98), 'souvenir': (1.02, 0.99, 0.94), 'halo': (1.01, 1.0, 0.98),
           'froid': (0.97, 0.985, 1.01), 'crepuscule': (1.03, 0.99, 0.95)}
DESATURE = {'souvenir': 0.3, 'froid': 0.2}   # part de gris mêlée aux couleurs


def matieres(c, D, palette, tune):
    """Encrage + guide -> zones et matière de chaque pixel (palette, corrections pts/polys). Sert à tous les rendus."""
    nom = c['id']
    L = load(os.path.join(D, 'lineart', nom + '_simple.png'), tune.get('size', 2000))
    H, W = L.shape; S = max(H, W)
    lab, B = WC.segment(L, c.get('ball', 6))
    n = lab.max() + 1
    guide = np.asarray(Image.open(os.path.join(D, 'guide', nom + '.png')).convert('RGB'))
    guide = cv2.resize(guide, (W, H), interpolation=cv2.INTER_AREA)
    guide, cc = aligner(guide, L)
    G = to_lab(guide.astype(np.float32))
    # ---- couleur médiane du guide dans l'intérieur de chaque zone ----
    inter = (~ndi.binary_dilation(B, iterations=3)) & (lab > 0)
    idx = np.flatnonzero(inter); zl = lab.ravel()[idx]
    order = np.argsort(zl, kind='stable'); zl = zl[order]; px = G.reshape(-1, 3)[idx[order]]
    ids, starts = np.unique(zl, return_index=True)
    med = np.full((n, 3), np.nan, np.float32)
    for k, i in enumerate(ids):
        seg = px[starts[k]:(starts[k + 1] if k + 1 < len(ids) else len(px))]
        if len(seg) > 4000: seg = seg[::len(seg) // 4000 + 1]
        med[i] = np.median(seg, 0)
    area = np.bincount(lab.ravel(), minlength=n)
    bord = np.zeros(n, bool); bord[np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))] = True
    # ---- matières : palette de l'histoire, blanc, fond, ou couleur propre ----
    pkeys = [k for k in palette if k in c.get('snap', palette)]   # snap : couleurs permises dans cette case
    plab = to_lab(np.array([hexc(palette[k][0]) for k in pkeys]))
    mats = ['bg', 'blanc']; pig = [np.array([255, 255, 255], np.float32), np.array([247, 244, 237], np.float32)]
    light = [0.0, 0.0]; zmat = np.zeros(n, np.int32); seuil = tune.get('accroche', 20.0)
    def mat_id(key, col, lt):
        if key not in mats: mats.append(key); pig.append(np.asarray(col, np.float32)); light.append(lt)
        return mats.index(key)
    for i in range(1, n):
        m = med[i]
        if np.isnan(m[0]): zmat[i] = -1; continue
        if bord[i] and area[i] > 0.5 * H * W:                # fond uni (« Plain background ») : lavis d'ambiance
            zmat[i] = 0; continue
        chroma = np.hypot(m[1], m[2])
        if m[0] > 88 and chroma < 10:
            zmat[i] = 0 if (bord[i] or area[i] > 0.05 * H * W) else 1; continue
        d = np.sqrt(((plab - m) ** 2).sum(1)); j = int(d.argmin())
        if d[j] < seuil:
            zmat[i] = mat_id(pkeys[j], hexc(palette[pkeys[j]][0]), palette[pkeys[j]][1])
        else:
            rgb = cv2.cvtColor(m.reshape(1, 1, 3).astype(np.float32), cv2.COLOR_LAB2RGB).reshape(3) * 255
            key = 'c_%02x%02x%02x' % tuple(int(v) // 12 * 12 for v in np.clip(rgb, 0, 255))
            zmat[i] = mat_id(key, np.clip(rgb, 0, 255), 0.15)
    # ---- carte des matières par pixel (le trait et les zones sans couleur prennent la zone voisine) ----
    M = np.where(lab > 0, zmat[lab], -1)
    for (fx, fy), mat in c.get('pts', []):                  # corrections manuelles par point
        z = lab[min(H - 1, int(fy * H)), min(W - 1, int(fx * W))]
        if z > 0: M[lab == z] = mat_id(mat, hexc(palette[mat][0]) if mat in palette else pig[mats.index(mat)], palette.get(mat, (0, 0.15))[1])
    for mat, polys in c.get('polys', {}).items():           # masques polygones (mèches ouvertes, etc.)
        pm = WC.poly_mask(H, W, polys) & ~L
        M[pm] = mat_id(mat, hexc(palette[mat][0]), palette[mat][1])
    vide = M < 0
    if vide.any():
        ii = ndi.distance_transform_edt(vide, return_distances=False, return_indices=True); M = M[ii[0], ii[1]]
    pig = np.array(pig); light = np.array(light)
    pigl = pig * (1 - light[:, None]) + 255 * light[:, None]
    isbg = M == 0
    return dict(nom=nom, L=L, H=H, W=W, S=S, lab=lab, n=n, M=M, mats=mats, pig=pig, light=light, pigl=pigl,
                isbg=isbg, cc=cc)


def aquarelle(r, c, tune):
    """Rendu aquarelle à partir des matières (voir matieres()). Renvoie l'image RGB uint8."""
    L, H, W, S, M, mats, pigl, isbg = (r[k] for k in ('L', 'H', 'W', 'S', 'M', 'mats', 'pigl', 'isbg'))
    img = pigl[M]; img[isbg] = fond(c.get('fond', 'papier'), H, W, S)[isbg]
    # ---- lavis irrégulier + variation de saturation ----
    wash = 0.6 * WC.noise(H, W, S / 9, 1) + 0.4 * WC.noise(H, W, S / 22, 2)
    f = 1 - tune.get('wash', 0.16) * (wash - 0.5)
    f[isbg] = 1 - 0.3 * tune.get('wash', 0.16) * (wash[isbg] - 0.5)   # fond : lavis plus discret
    img = img * f[..., None]
    hsv = cv2.cvtColor(np.clip(img, 0, 255).astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32)
    hsv[..., 1] = np.clip(hsv[..., 1] * (0.85 + 0.35 * WC.noise(H, W, S / 14, 3)), 0, 255)
    img = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB).astype(np.float32)
    # ---- bords de zones assombris (pigment accumulé) ----
    edge = np.zeros((H, W), bool)
    edge[:, :-1] |= M[:, :-1] != M[:, 1:]; edge[:-1, :] |= M[:-1, :] != M[1:, :]; edge |= L
    de = ndi.distance_transform_edt(~edge)
    ed = np.exp(-(de / (S * 0.008)) ** 2) * tune.get('edge_amp', 0.16) * (0.5 + WC.noise(H, W, S / 30, 4))
    ed[isbg] *= 0.4
    # pigment accumulé : on assombrit chaque couleur avec elle-même (le blanc reste blanc, la couleur s'intensifie)
    img = img * (1 - 2.2 * ed[..., None] * (1 - np.clip(img, 0, 255) / 255))
    # ---- ombre douce en lavis directionnel (côté bas-droit de chaque matière) ----
    sh = np.zeros((H, W), np.float32); off = int(S * 0.012)
    for i, m_ in enumerate(mats):
        if m_ in ('bg', 'mur'): continue
        m = M == i
        if m.sum() < 50: continue
        shifted = np.zeros_like(m); shifted[:H - off, :W - off] = m[off:, off:]
        d = ndi.distance_transform_edt(~(m & ~shifted))
        sh = np.maximum(sh, np.exp(-(d / (S * 0.035)) ** 2) * m)
    sh *= (0.6 + 0.8 * WC.noise(H, W, S / 18, 5))
    ombre = 1 - np.array([0.78, 0.80, 0.92], np.float32)            # ombre de lavis légèrement froide
    img = img * (1 - 0.65 * sh[..., None] * ombre)
    # ---- reflets réservés dans les cheveux ----
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    hl = np.zeros((H, W), np.float32)
    for i, m_ in enumerate(mats):
        if 'cheveux' not in m_: continue
        m = M == i
        if m.sum() < 200: continue
        lb, nb = ndi.label(m)
        for sl_i, sl in enumerate(ndi.find_objects(lb), 1):
            mm = lb[sl] == sl_i
            if mm.sum() < 200: continue
            ys, xs = np.nonzero(mm); ys = ys + sl[0].start; xs = xs + sl[1].start
            cx, cy = xs.mean(), ys.mean() - 0.25 * (ys.max() - ys.min())
            rx, ry = max(0.35 * (xs.max() - xs.min()), 3), max(0.18 * (ys.max() - ys.min()), 3)
            e = np.exp(-(((xx[sl] - cx) / rx) ** 2 + ((yy[sl] - cy) / ry) ** 2) * 1.5)
            streak = 0.6 + 0.4 * np.sin((xx[sl] * 0.9 + yy[sl] * 0.4) / (S * 0.01))
            hl[sl] = np.maximum(hl[sl], e * mm * streak)
    a_hl = tune.get('hl', 0.2)
    img = img * (1 - a_hl * hl[..., None]) + 255 * a_hl * hl[..., None]
    # ---- débord irrégulier de la couleur dans le fond ----
    painted = ~isbg
    dpb, ind = ndi.distance_transform_edt(~painted, return_indices=True)
    bn = WC.noise(H, W, S / 40, 6); bw = S * tune.get('bleed', 0.006) * (0.2 + 1.6 * bn)
    m = (~painted) & (dpb < bw)
    st = np.clip(1 - dpb / np.maximum(bw, 1e-3), 0, 1) * 0.55
    near = img[ind[0], ind[1]]
    img[m] = img[m] * (1 - st[m, None]) + near[m] * st[m, None]
    # ---- teinte d'ambiance ----
    t = TEINTES.get(c.get('fond', 'papier'))
    if t:
        k = DESATURE.get(c.get('fond'), 0)
        if k:
            gris = img.mean(2, keepdims=True); img = img * (1 - k) + gris * k
        img = img * np.array(t, np.float32)
    # ---- granulation + papier ----
    img = img * (0.955 + 0.045 * WC.noise(H, W, S / 350, 7))[..., None] * (0.975 + 0.025 * WC.noise(H, W, S / 120, 8))[..., None]
    img = img * np.array([1.0, 0.995, 0.985], np.float32)
    # ---- trait remis par-dessus, adouci en gris très foncé ----
    a = np.clip(cv2.GaussianBlur(L.astype(np.float32), (0, 0), S / 2500), 0, 1)[..., None] * 0.92
    img = img * (1 - a) + np.array([38, 34, 36], np.float32) * a
    return np.clip(img, 0, 255).astype(np.uint8)


def peindre(c, D, palette, tune):
    r = matieres(c, D, palette, tune)
    out = aquarelle(r, c, tune)
    nom, L, H, W, n, M, mats, pigl, cc = (r[k] for k in ('nom', 'L', 'H', 'W', 'n', 'M', 'mats', 'pigl', 'cc'))
    os.makedirs(os.path.join(D, 'aquarelle', '_controle'), exist_ok=True)
    Image.fromarray(out).save(os.path.join(D, 'aquarelle', nom + '_aquarelle.png'))
    plat = pigl[M].astype(np.uint8); plat[L] = 0
    Image.fromarray(plat).resize((700, round(700 * H / W))).save(os.path.join(D, 'aquarelle', '_controle', nom + '_plat.jpg'), quality=85)
    print(nom, 'ok', out.shape, 'zones', n - 1, 'matières', len(mats), 'recalage', round(cc, 2), flush=True)


if __name__ == '__main__':
    sb = charger_storyboard(sys.argv[1]); D = sys.argv[2]; ids = sys.argv[3:]
    palette = {k: (v[0], v[1]) for k, v in sb.bible.PALETTE.items()}
    tune = dict(WC.EFFETS)
    for c in sb.CASES:
        if ids and c['id'] not in ids: continue
        if not (os.path.exists(os.path.join(D, 'lineart', c['id'] + '_simple.png')) and os.path.exists(os.path.join(D, 'guide', c['id'] + '.png'))):
            continue
        if hasattr(sb, 'palette_case'): c['snap'] = sb.palette_case(c)
        peindre(c, D, palette, tune)
