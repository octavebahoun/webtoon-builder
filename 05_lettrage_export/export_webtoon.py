"""Prépare les fichiers d'envoi pour WEBTOON Canvas (épisode et miniatures).

Ce script ne refait pas de dessin : il part des tranches produites par assemble_color.py
(ou un autre script de lettrage) et :
  1. renomme les tranches en ep<N>page<NN>.jpg (noms alphanumériques, sans tiret ni underscore) ;
  2. vérifie 800 px de large et 1280 px de haut maximum, et recompresse en JPEG si une tranche
     dépasse 210 Ko ;
  3. fabrique la miniature d'ÉPISODE 202x142 à partir de la couverture (recadrage réglable) ;
  4. met le tout dans un dossier prêt à zipper et à glisser dans WEBTOON Canvas.

Usage :
  python export_webtoon.py --slices data/export/ch1 --episode 1 --out data/export/upload_ep1 \
      [--cover data/export/miniatures/thumb_square_1080.jpg] [--crop 0,0.149,1,0.851]
  --cover : image source de la miniature d'épisode. La miniature livrée pour l'épisode 1 a été recadrée
            dans la miniature de série carrée 1080x1080 (qui porte le titre « SANS ÉTOILE »).
  --crop  : gauche,haut,droite,bas en fractions de l'image source.
"""
import argparse, glob, os, re, sys
from PIL import Image
Image.MAX_IMAGE_PIXELS = None

MAX_W, MAX_H = 800, 1280
MAX_SLICE_KB = 210
MAX_THUMB_KB = 500


def save_jpeg_under(im, path, limit_kb, q_start=92, q_min=50):
    for q in range(q_start, q_min - 1, -3):
        im.save(path, 'JPEG', quality=q, optimize=True)
        if os.path.getsize(path) <= limit_kb * 1024:
            return q
    return None


def slice_index(path):
    m = re.findall(r'(\d+)', os.path.basename(path))
    return int(m[-1]) if m else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--slices', required=True, help='dossier des tranches 800 px (jpg/png)')
    ap.add_argument('--episode', type=int, default=1)
    ap.add_argument('--out', required=True, help='dossier de sortie')
    ap.add_argument('--cover', help="image source (miniature de série carrée 1080x1080) pour la miniature d'épisode 202x142")
    ap.add_argument('--crop', default='0,0.149,1,0.851', help='recadrage de la miniature, fractions')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    ep = f'ep{a.episode}'

    files = sorted([f for ext in ('jpg', 'jpeg', 'png') for f in glob.glob(os.path.join(a.slices, f'*.{ext}'))],
                   key=slice_index)
    if not files:
        sys.exit(f'aucune tranche dans {a.slices}')
    problems = []
    for i, f in enumerate(files, 1):
        im = Image.open(f).convert('RGB')
        if im.width != MAX_W:
            problems.append(f'{os.path.basename(f)} : largeur {im.width} px (attendu {MAX_W})')
        if im.height > MAX_H:
            problems.append(f'{os.path.basename(f)} : hauteur {im.height} px (max {MAX_H})')
        out = os.path.join(a.out, f'{ep}page{i:02d}.jpg')
        if f.lower().endswith(('.jpg', '.jpeg')) and os.path.getsize(f) <= MAX_SLICE_KB * 1024:
            import shutil; shutil.copyfile(f, out); q = 'copie'   # pas de recompression : image identique
        else:
            q = save_jpeg_under(im, out, MAX_SLICE_KB)
        if q is None:
            problems.append(f'{os.path.basename(out)} : plus de {MAX_SLICE_KB} Ko même en qualité basse')
    print(f'{len(files)} tranches -> {a.out}/{ep}page01.jpg ... {ep}page{len(files):02d}.jpg')

    if a.cover:
        cov = Image.open(a.cover).convert('RGB')
        W, H = cov.size
        l, t, r, b = [float(v) for v in a.crop.split(',')]
        box = (round(l * W), round(t * H), round(r * W), round(b * H))
        th = cov.crop(box)
        # ajuste au rapport 202:142 par un recadrage centré si besoin
        ratio = 202 / 142
        if th.width / th.height > ratio:
            nw = round(th.height * ratio); x0 = (th.width - nw) // 2; th = th.crop((x0, 0, x0 + nw, th.height))
        else:
            nh = round(th.width / ratio); y0 = (th.height - nh) // 2; th = th.crop((0, y0, th.width, y0 + nh))
        th = th.resize((202, 142), Image.LANCZOS)
        out = os.path.join(a.out, f'{ep}miniature.jpg')
        save_jpeg_under(th, out, MAX_THUMB_KB)
        print(f"miniature d'épisode -> {out} ({os.path.getsize(out) // 1024} Ko)")

    if problems:
        print('À VÉRIFIER :'); [print('  -', p) for p in problems]
    else:
        print('OK : toutes les tranches respectent 800x1280 px max et 210 Ko max.')


if __name__ == '__main__':
    main()
