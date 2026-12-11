"""Moteur de montage et de lettrage réutilisable (repris de assemble_color.py, sans montage écrit en dur).

Un épisode = un fichier storyboard qui définit la liste E (fonds, dégradés, blocs titre/fin, cases + textes)
et TITRE. Ce module place les cases, dessine bulles et narrations, sauve la bande complète puis la découpe
en tranches de 800 px de large et 1280 px de haut maximum.

Usage :
  python 05_lettrage_export/montage.py <storyboard.py> <dossier_cases> <dossier_sortie> [prefixe] [suffixe]
  suffixe des fichiers de cases : _aquarelle.png par défaut. Une case absente est remplacée par son trait
  (lineart/<id>_simple.png) ou par un cadre gris, pour voir le montage avant la fin du coloriage.
"""
import glob, importlib.util, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, '..', 'config')); import chemins
Image.MAX_IMAGE_PIXELS = None

G = chemins.FONTS
F_DLG = G + '/Mali/Mali-SemiBold.ttf'; F_WH = G + '/Mali/Mali-MediumItalic.ttf'
F_NAR = G + '/Mali/Mali-Medium.ttf'; F_SFX = G + '/Caveat Brush/CaveatBrush-Regular.ttf'
F_TIT = G + '/Cinzel/Cinzel-VariableFont_wght.ttf'
W = 800; WHITE = (255, 255, 255); BLACK = (0, 0, 0); NAVY = (12, 31, 63); INK = (20, 20, 24)
MAROON = (128, 24, 36); OCHRE = (196, 132, 30)


def fnt(p, s):
    f = ImageFont.truetype(p, s)
    try:
        if 'Cinzel' in p: f.set_variation_by_axes([800])
    except Exception: pass
    return f


# ---------- textes : x en px du canevas, y en fraction de la hauteur de la case ----------
def B_(txt, x, y, tx=None, ty=None, **o): return dict(kind='bubble', txt=txt, x=x, y=y, tx=tx, ty=ty, o=o)
def SH(txt, x, y, tx=None, ty=None, **o): return dict(kind='shout', txt=txt, x=x, y=y, tx=tx, ty=ty, o=o)
def WH(txt, x, y, tx=None, ty=None, **o): return dict(kind='whisper', txt=txt, x=x, y=y, tx=tx, ty=ty, o=o)
def TH(txt, x, y, tx=None, ty=None, **o): return dict(kind='thought', txt=txt, x=x, y=y, tx=tx, ty=ty, o=o)
def TEL(txt, x, y, tx=None, ty=None, **o): return dict(kind='tel', txt=txt, x=x, y=y, tx=tx, ty=ty, o=o)  # voix au téléphone
def NB(txt, x, y, **o): return dict(kind='narr', txt=txt, x=x, y=y, o=o)
def NF(txt, x, y, **o): return dict(kind='narr_free', txt=txt, x=x, y=y, o=o)
def SFX(txt, x, y, size=80, rot=0, fill=MAROON, **o):
    return dict(kind='sfx', txt=txt, x=x, y=y, o=dict(size=size, rot=rot, fill=fill, **o))


# ---------- dessin ----------
def _ouvrir(e, dossier, suffixe):
    for p in (os.path.join(dossier, e['name'] + suffixe),
              os.path.join(dossier, '..', 'lineart', e['name'] + '_simple.png')):
        if os.path.exists(p):
            return Image.open(p).convert('RGB')
    im = Image.new('RGB', (800, 600), (225, 225, 225))
    ImageDraw.Draw(im).text((20, 20), e['name'] + ' (à venir)', fill=(90, 90, 90), font=fnt(F_NAR, 40))
    return im


def load_panel(e, dossier, suffixe):
    im = _ouvrir(e, dossier, suffixe)
    w = e['w'] or W
    s = w / im.width; im = im.resize((w, round(im.height * s)), Image.LANCZOS)
    if e['crop']:
        fy, oh = e['crop']
        cy = fy * im.height; top = int(min(max(cy - oh / 2, 0), max(im.height - oh, 0)))
        im = im.crop((0, top, w, top + oh))
    return im


def fade_mask(size, f, full_width):
    w, h = size
    if f <= 0: return Image.new('L', size, 255)
    def ramp(n):
        r = np.ones(n); k = np.linspace(0, 1, min(f, n)) ** 1.4
        r[:len(k)] = np.minimum(r[:len(k)], k); r[-len(k):] = np.minimum(r[-len(k):], k[::-1]); return r
    ry = ramp(h); rx = np.ones(w) if full_width else ramp(w)
    return Image.fromarray((np.outer(ry, rx) * 255).astype('uint8'), 'L')


def lines_of(t): return t.split('\n')
def tblock(d, lines, f, sp=4):
    a, de = f.getmetrics(); lh = a + de + sp
    return max(d.textlength(l, font=f) for l in lines), lh * len(lines) - sp, lh
def dtext(d, cx, cy, lines, f, fill, sp=4, stroke=0, sf=None):
    tw, th, lh = tblock(d, lines, f, sp); y = cy - th / 2
    for l in lines:
        w = d.textlength(l, font=f); d.text((cx - w / 2, y), l, font=f, fill=fill, stroke_width=stroke, stroke_fill=sf); y += lh
def ell_pt(cx, cy, rx, ry, a): return (cx + rx * math.cos(a), cy + ry * math.sin(a))


def tail(d, cx, cy, rx, ry, tx, ty, fill, width=2):
    a = math.atan2(ty - cy, tx - cx)
    ex, ey = ell_pt(cx, cy, rx * 0.96, ry * 0.96, a)
    L = min(max(math.hypot(tx - ex, ty - ey) * 0.6, 22), 58)
    px, py = ex + L * math.cos(a), ey + L * math.sin(a)
    nx, ny = -math.sin(a), math.cos(a); b = 9
    p1 = (ex + nx * b, ey + ny * b); p2 = (ex - nx * b, ey - ny * b)
    d.polygon([p1, (px, py), p2], fill=fill); d.line([p1, (px, py), p2], fill=INK, width=width)
    ix, iy = ell_pt(cx, cy, rx * 0.9, ry * 0.9, a)
    d.polygon([(ix + nx * (b - 2), iy + ny * (b - 2)), (ex + nx * (b - 2) + math.cos(a) * 3, ey + ny * (b - 2) + math.sin(a) * 3),
               (ex - nx * (b - 2) + math.cos(a) * 3, ey - ny * (b - 2) + math.sin(a) * 3), (ix - nx * (b - 2), iy - ny * (b - 2))], fill=fill)


def tail_eclair(d, cx, cy, rx, ry, tx, ty, fill):
    """Queue en zigzag pour une voix qui sort d'un téléphone."""
    a = math.atan2(ty - cy, tx - cx); ux, uy = math.cos(a), math.sin(a); nx, ny = -uy, ux
    ex, ey = ell_pt(cx, cy, rx * 0.93, ry * 0.93, a)
    L = min(max(math.hypot(tx - ex, ty - ey) * 0.7, 34), 74)
    P = lambda t, n: (ex + ux * L * t + nx * n, ey + uy * L * t + ny * n)
    pts = [P(0, 9), P(0.42, 12), P(0.38, 1), P(1.0, 0), P(0.6, -12), P(0.64, -1), P(0, -9)]
    d.polygon(pts, fill=fill); d.line(pts, fill=INK, width=2)
    d.polygon([P(-0.25, 7), P(0.05, 7), P(0.05, -7), P(-0.25, -7)], fill=fill)


def draw_item(img, it, box):
    d = ImageDraw.Draw(img); x0, y0, pw, ph = box
    k = it['kind']; o = it.get('o', {})
    cx = it['x']; cy = y0 + it['y'] * ph
    if k in ('bubble', 'shout', 'whisper', 'thought', 'tel'):
        up = it['txt'].upper()
        f = fnt(F_WH if k == 'whisper' else F_DLG, 27 if k == 'shout' else 26)
        ls = lines_of(up); tw, th, _ = tblock(d, ls, f)
        rx = tw / 2 * 1.18 + 30; ry = th / 2 * 1.22 + 26
        if it['txt'] == '……': rx, ry = 58, 34
        mrg = 1.2 if k == 'shout' else 1.12 if k in ('thought', 'tel') else 1.0
        cx = min(max(cx, rx * mrg + 12), W - rx * mrg - 12)
        tx = it['tx']; ty = None if it['ty'] is None else y0 + it['ty'] * ph
        if k == 'shout':
            n = 30; pts = [ell_pt(cx, cy, rx * (1.16 if i % 2 == 0 else 0.97), ry * (1.16 if i % 2 == 0 else 0.97), 2 * math.pi * i / n) for i in range(n)]
            if tx is not None:
                a = math.atan2(ty - cy, tx - cx); ex, ey = ell_pt(cx, cy, rx, ry, a)
                L = min(max(math.hypot(tx - ex, ty - ey) * 0.6, 26), 64); nx, ny = -math.sin(a), math.cos(a)
                tp = [(ex + nx * 12 - math.cos(a) * 14, ey + ny * 12 - math.sin(a) * 14), (ex + L * math.cos(a), ey + L * math.sin(a)),
                      (ex - nx * 12 - math.cos(a) * 14, ey - ny * 12 - math.sin(a) * 14)]
                d.polygon(tp, fill=WHITE); d.line(tp, fill=INK, width=3)
            d.polygon(pts, fill=WHITE); d.line(pts + [pts[0]], fill=INK, width=3)
        elif k == 'tel':
            n = 64; pts = [ell_pt(cx, cy, rx * (1.04 if i % 2 == 0 else 0.98), ry * (1.04 if i % 2 == 0 else 0.98), 2 * math.pi * i / n) for i in range(n)]
            d.polygon(pts, fill=WHITE); d.line(pts + [pts[0]], fill=INK, width=2)
            if tx is not None: tail_eclair(d, cx, cy, rx, ry, tx, ty, WHITE)
        elif k == 'thought':
            for i in range(16):
                a = 2 * math.pi * i / 16; bx, by = ell_pt(cx, cy, rx * 0.9, ry * 0.86, a); r = min(rx, ry) * 0.42
                d.ellipse((bx - r, by - r, bx + r, by + r), fill=WHITE, outline=INK, width=2)
            d.ellipse((cx - rx * 0.95, cy - ry * 0.9, cx + rx * 0.95, cy + ry * 0.9), fill=WHITE)
            if tx is not None:
                a = math.atan2(ty - cy, tx - cx)
                for dd, r in ((1.18, 11), (1.42, 7), (1.62, 4)):
                    bx, by = ell_pt(cx, cy, rx * dd, ry * dd, a); d.ellipse((bx - r, by - r, bx + r, by + r), fill=WHITE, outline=INK, width=2)
        else:
            d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=WHITE)
            if k == 'whisper':
                n = 48
                for i in range(0, n, 2):
                    a1 = 2 * math.pi * i / n; a2 = 2 * math.pi * (i + 1) / n
                    d.line([ell_pt(cx, cy, rx, ry, a1 + (a2 - a1) * t / 6) for t in range(7)], fill=INK, width=2)
            else:
                d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), outline=INK, width=2)
            if tx is not None: tail(d, cx, cy, rx, ry, tx, ty, WHITE)
        dtext(d, cx, cy, ls, f, INK)
    elif k == 'narr':
        f = fnt(F_NAR, 24); ls = lines_of(it['txt']); tw, th, _ = tblock(d, ls, f, 5)
        bw, bh = tw + 36, th + 26; cx = min(max(cx, bw / 2 + 10), W - bw / 2 - 10)
        d.rectangle((cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2), fill=WHITE, outline=INK, width=2)
        dtext(d, cx, cy, ls, f, INK, 5)
    elif k == 'narr_free':                     # police='titre' : écriture gravée (Cinzel), ex. un document officiel
        if o.get('police') == 'titre':
            f = ImageFont.truetype(F_TIT, o.get('size', 24))
            try: f.set_variation_by_axes([o.get('graisse', 500)])
            except Exception: pass
        else: f = fnt(F_NAR, o.get('size', 27))
        dtext(d, cx, cy, lines_of(it['txt']), f, o.get('fill', INK), 8)
    elif k == 'sfx':
        f = fnt(F_SFX, o['size']); t = it['txt']
        tw = int(d.textlength(t, font=f)) + 40; th = int(o['size'] * 1.5)
        lay = Image.new('RGBA', (tw, th), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        ld.text((20, th * 0.12), t, font=f, fill=o['fill'], stroke_width=5, stroke_fill=o.get('stroke', WHITE))
        lay = lay.rotate(o['rot'], expand=True, resample=Image.BICUBIC)
        img.paste(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)), lay)


def draw_block(img, e, y, cur, titre):
    d = ImageDraw.Draw(img); col = INK if sum(cur) > 380 else WHITE
    if e['kind'] == 'title':
        t1, t2 = titre
        dtext(d, 400, y + e['h'] * 0.42, [t1], fnt(F_TIT, 64), col)
        d.line([(300, y + e['h'] * 0.58), (500, y + e['h'] * 0.58)], fill=col, width=2)
        if t2: dtext(d, 400, y + e['h'] * 0.70, [t2], fnt(F_DLG, 34), MAROON)
    elif e['kind'] == 'fin':      # pas de page « Abonne-toi » (consigne du GUIDE)
        dtext(d, 400, y + e['h'] * 0.5, ['À suivre…'], fnt(F_NAR, 34), col)


def assembler(E, dossier_cases, sortie, prefixe='ch1', titre=('CHAPITRE 1', None), suffixe='_aquarelle.png'):
    y = 0; cur = WHITE; zones = []; placed = []
    for e in E:
        if e['k'] == 'bg': cur = e['color']; continue
        if e['k'] == 'grad':
            zones.append(('grad', y, y + e['h'], e['c1'], e['c2'])); y += e['h']; cur = e['c2']; continue
        g = e['gap']; zones.append(('fill', y, y + g, cur)); y += g
        if e['k'] == 'block':
            zones.append(('fill', y, y + e['h'], cur)); placed.append(('block', e, y, cur)); y += e['h']; continue
        im = load_panel(e, dossier_cases, suffixe); m = None
        if e['t'] == 'I':
            bd = Image.new('RGB', (im.width + 4, im.height + 4), INK); bd.paste(im, (2, 2)); im = bd
            m = Image.new('L', im.size, 255).rotate(-4, expand=True, resample=Image.BICUBIC)
            im = im.rotate(-4, expand=True, resample=Image.BICUBIC, fillcolor=(0, 0, 0))
        pw, ph = im.size
        x = 40 if e['al'] == 'l' else (W - 40 - pw if e['al'] == 'r' else (W - pw) // 2)
        if pw >= W: x = 0
        zones.append(('fill', y, y + ph, cur)); placed.append(('panel', e, y, cur, im, m, x)); y += ph
    H = y + 80; zones.append(('fill', y, H, cur))
    canvas = Image.new('RGB', (W, H), WHITE); d = ImageDraw.Draw(canvas)
    for z in zones:
        if z[0] == 'fill':
            if z[2] > z[1]: d.rectangle((0, z[1], W, z[2]), fill=z[3])
        else:
            _, a, b, c1, c2 = z
            for yy in range(a, b):
                t = (yy - a) / max(1, b - a - 1); t = t * t * (3 - 2 * t)
                d.line([(0, yy), (W, yy)], fill=tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3)))
    boxes = {}
    for p in placed:
        if p[0] == 'block': draw_block(canvas, p[1], p[2], p[3], titre); continue
        _, e, y, cur, im, m, x = p; t = e['t']
        if t == 'B':
            canvas.paste(im, (x, y), fade_mask(im.size, e['fade'], im.width >= W))
        elif t == 'I':
            canvas.paste(im, (x, y), m)
        else:
            canvas.paste(im, (x, y))
            if t in ('F', 'D', 'S') and not (t == 'S' and im.width >= W):
                ImageDraw.Draw(canvas).rectangle((x, y, x + im.width - 1, y + im.height - 1), outline=INK, width=2)
        boxes[e['name']] = (x, y, im.width, im.height)
    for p in placed:
        if p[0] == 'panel':
            for it in p[1]['tx']: draw_item(canvas, it, boxes[p[1]['name']])
    os.makedirs(sortie, exist_ok=True)
    canvas.save(os.path.join(sortie, f'{prefixe}_full.jpg'), quality=92)
    # tranches : 800 px de large, 1280 px max, coupe sur une ligne unie quand c'est possible
    dt = os.path.join(sortie, prefixe); os.makedirs(dt, exist_ok=True)
    for f in glob.glob(os.path.join(dt, f'{prefixe}_*.jpg')): os.remove(f)
    rowstd = np.asarray(canvas.convert('L')).astype(int).std(axis=1); y = 0; n = 0
    while y < H:
        end = min(y + 1280, H)
        if end < H:
            for yy in range(end, max(y + 700, end - 480), -1):
                if rowstd[yy] < 1.5: end = yy; break
        n += 1; canvas.crop((0, y, W, end)).save(os.path.join(dt, f'{prefixe}_{n:02d}.jpg'), quality=92, optimize=True)
        y = end
    print('hauteur', H, 'tranches', n, '->', dt)
    return canvas, boxes


def charger_storyboard(chemin):
    spec = importlib.util.spec_from_file_location('storyboard', chemin)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod


if __name__ == '__main__':
    sb = charger_storyboard(sys.argv[1])
    assembler(sb.E, sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else 'ch1',
              getattr(sb, 'TITRE', ('CHAPITRE 1', None)), sys.argv[5] if len(sys.argv) > 5 else '_aquarelle.png')
