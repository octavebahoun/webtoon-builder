"""Guides de couleur à plat pour l'aquarelle automatique : nano-banana colorie le trait généré de chaque case.
Le guide sert seulement à savoir quelle couleur va dans quelle zone ; la peinture reste faite par auto.py.
Usage : python 04_aquarelle/guides.py <storyboard.py> <dossier_case> [c01 c02 ...]
  lit <dossier_case>/gen/<id>.png, écrit <dossier_case>/guide/<id>.png. Sans liste : seulement les guides absents.
Le storyboard doit fournir prompt_guide(case).

Le générateur ne sort que certains formats (1:1, 3:4, 16:9…). Si le dessin a été recadré, on le complète en blanc
jusqu'au format le plus proche avant l'envoi, puis on recoupe le guide reçu : il reste calé pile sur le dessin.
"""
import concurrent.futures as cf, math, os, sys
from PIL import Image
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, '..', '01_trait')); sys.path.insert(0, os.path.join(_HERE, '..', '05_lettrage_export'))
from generer import generer
from montage import charger_storyboard

FORMATS = {'1:1': 1, '2:3': 2 / 3, '3:2': 3 / 2, '3:4': 3 / 4, '4:3': 4 / 3, '4:5': 4 / 5, '5:4': 5 / 4,
           '9:16': 9 / 16, '16:9': 16 / 9, '21:9': 21 / 9}


def format_proche(w, h):
    return min(FORMATS, key=lambda k: abs(math.log(FORMATS[k] / (w / h))))


def guide(sb, c, D):
    src = os.path.join(D, 'gen', c['id'] + '.png'); out = os.path.join(D, 'guide', c['id'] + '.png')
    im = Image.open(src).convert('RGB'); w, h = im.size
    fmt = format_proche(w, h); r = FORMATS[fmt]
    W, H = (w, round(w / r)) if w / h > r else (round(h * r), h)
    W, H = max(W, w), max(H, h)
    x0, y0 = (W - w) // 2, (H - h) // 2
    pad = Image.new('RGB', (W, H), (255, 255, 255)); pad.paste(im, (x0, y0))
    tmp_in = out + '.in.png'; tmp_out = out + '.tmp.png'
    os.makedirs(os.path.dirname(out), exist_ok=True); pad.save(tmp_in)
    try:
        generer(sb.prompt_guide(c), tmp_out, refs=[tmp_in], ratio=fmt)
        g = Image.open(tmp_out).convert('RGB').resize((W, H), Image.LANCZOS).crop((x0, y0, x0 + w, y0 + h))
        g.save(out)
    finally:
        for p in (tmp_in, tmp_out):
            if os.path.exists(p): os.remove(p)
    return out


if __name__ == '__main__':
    sb = charger_storyboard(sys.argv[1]); D = sys.argv[2]; ids = sys.argv[3:]
    todo = [c for c in sb.CASES if os.path.exists(os.path.join(D, 'gen', c['id'] + '.png')) and
            (c['id'] in ids or (not ids and not os.path.exists(os.path.join(D, 'guide', c['id'] + '.png'))))]
    with cf.ThreadPoolExecutor(int(os.environ.get('PARALLELE', '2'))) as ex:
        futs = {ex.submit(guide, sb, c, D): c['id'] for c in todo}
        for f in cf.as_completed(futs):
            try: f.result(); print('ok', futs[f], flush=True)
            except Exception as e: print('ECHEC', futs[f], e, flush=True)
