"""Dessine les cases d'un storyboard avec nano-banana (plusieurs à la fois).
Usage : python 01_trait/generer_cases.py <storyboard.py> <dossier_sortie> [c01 c02 ...]
Sans liste : dessine seulement les cases absentes. Avec une liste : (re)dessine ces cases-là.
Variable PARALLELE : nombre d'appels simultanés (4 par défaut).
Chaque trait est contrôlé (controle.py : couleur, aplats, trop de traits) et redemandé s'il ne passe pas
(ESSAIS_TRAIT essais au plus, 3 par défaut). Une case peut assouplir un seuil : controle=dict(longueur=16).
Mesures de chaque essai : <dossier_sortie>/_journal_trait.txt.
"""
import concurrent.futures as cf, os, sys, threading, time
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.join(_HERE, '..', '05_lettrage_export'))
from controle import generer_controle, NOMS
from montage import charger_storyboard
from recadrer import cadre
from PIL import Image

sb = charger_storyboard(sys.argv[1]); out = sys.argv[2]; ids = sys.argv[3:]
todo = [c for c in sb.CASES if c['id'] in ids or (not ids and not os.path.exists(os.path.join(out, c['id'] + '.png')))]


_verrou = threading.Lock()
os.makedirs(out, exist_ok=True)


def journal(ligne):
    with _verrou, open(os.path.join(out, '_journal_trait.txt'), 'a') as f:
        f.write(time.strftime('%Y-%m-%d %H:%M ') + ligne + '\n')


def une(c):
    """Dessine (plusieurs essais si le contrôle refuse), retire un éventuel cadre dessiné, puis met en place
    (les étapes suivantes ne voient jamais l'image avant nettoyage)."""
    refs = [os.path.join(sb.REFS, r + '.png') for r in c['refs']]
    final = os.path.join(out, c['id'] + '.png')

    def sans_cadre(tmp):
        brut = Image.open(tmp).convert('RGB')
        im, ok = cadre(brut, aire_min=0.45)           # cadre net : retiré tout de suite
        if ok: im.save(tmp); print('cadre retiré', c['id'], flush=True)
        elif cadre(brut)[1]: print('CADRE POSSIBLE à vérifier', c['id'], flush=True)

    m, d = generer_controle(sb.prompt(c), final, refs=refs, ratio=c['ratio'], seuils=c.get('controle'),
                            essais=int(os.environ.get('ESSAIS_TRAIT', '3')), prep=sans_cadre, journal=journal,
                            nom=c['id'])
    if d: print('RESTE', c['id'], ':', ', '.join(NOMS[x] for x in d), flush=True)
    return final


with cf.ThreadPoolExecutor(int(os.environ.get('PARALLELE', '4'))) as ex:
    futs = {ex.submit(une, c): c['id'] for c in todo}
    for f in cf.as_completed(futs):
        try: f.result(); print('ok', futs[f], flush=True)
        except Exception as e: print('ECHEC', futs[f], e, flush=True)
