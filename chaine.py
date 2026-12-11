"""Fait avancer chaque case dès qu'elle est prête, sans attendre les autres :
trait généré (gen/) -> encrage 1 bit (lineart/) -> guide de couleurs (guide/) -> peinture (rendu/).
Usage : python chaine.py <storyboard.py> <dossier> [--attente 900] [--guides 2]
À lancer pendant que 01_trait/generer_cases.py dessine (ou après). S'arrête quand toutes les cases sont peintes,
ou quand plus rien n'arrive pendant --attente secondes. Une case qui échoue 3 fois à une étape est laissée de côté.
"""
import argparse, collections, glob, os, subprocess, sys, time
RACINE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(RACINE, '05_lettrage_export'))
from montage import charger_storyboard
PY = sys.executable


def pret(p, age=8):
    """Présent, plus modifié depuis quelques secondes, et sans fichier d'essai en cours à côté."""
    return (os.path.exists(p) and time.time() - os.path.getmtime(p) > age
            and not glob.glob(glob.escape(p) + '.*'))


ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('storyboard'); ap.add_argument('dossier')
ap.add_argument('--attente', type=int, default=900)
ap.add_argument('--guides', type=int, default=2, help="guides demandés en même temps (quota Vertex AI ; 2 si l'IA dessine encore)")
a = ap.parse_args()
SB = os.path.abspath(a.storyboard); D = os.path.abspath(a.dossier)
sb = charger_storyboard(SB)
ids = [c['id'] for c in sb.CASES]
style = {c['id']: c.get('rendu') or getattr(sb, 'RENDU', None) or 'aquarelle' for c in sb.CASES}
chemin = lambda *p: os.path.join(D, *p)
gen = lambda i: chemin('gen', i + '.png'); trait = lambda i: chemin('lineart', i + '_simple.png')
guide = lambda i: chemin('guide', i + '.png'); rendu = lambda i: chemin('rendu', f'{i}_{style[i]}.png')
with open(chemin('map.txt'), 'w') as f: f.writelines(f'{i} gen/{i}.png\n' for i in ids)
echecs = collections.Counter(); dernier = time.time()

while True:
    ok = lambda i, etape: echecs[(i, etape)] < 3
    a_tracer = [i for i in ids if pret(gen(i)) and not os.path.exists(trait(i)) and ok(i, 'trait')]
    a_guider = [i for i in ids if pret(gen(i)) and not os.path.exists(guide(i)) and ok(i, 'guide')]
    pg = subprocess.Popen([PY, os.path.join(RACINE, '04_aquarelle', 'guides.py'), SB, D] + a_guider,
                          env=dict(os.environ, PARALLELE=str(a.guides))) if a_guider else None
    if a_tracer:
        subprocess.run([PY, os.path.join(RACINE, '02_upscale_nb', 'proc_simple.py')] + a_tracer, cwd=D,
                       env=dict(os.environ, MAP='map.txt', OUT_DIR='lineart', ESR_MODEL='animevideov3', NT='3'))
        for i in a_tracer:
            if not os.path.exists(trait(i)): echecs[(i, 'trait')] += 1
    if pg:
        pg.wait()
        for i in a_guider:
            if not os.path.exists(guide(i)): echecs[(i, 'guide')] += 1
    a_peindre = [i for i in ids if os.path.exists(trait(i)) and pret(guide(i)) and not os.path.exists(rendu(i))
                 and ok(i, 'rendu')]
    for i in a_peindre:
        if subprocess.run([PY, os.path.join(RACINE, '04_aquarelle', 'rendus.py'), SB, D, i]).returncode:
            echecs[(i, 'rendu')] += 1
    n = lambda f: sum(os.path.exists(f(i)) for i in ids)
    print(time.strftime('%H:%M'), f'dessinées {n(gen)}/{len(ids)}  trait {n(trait)}  guide {n(guide)}  '
          f'peintes {n(rendu)}', flush=True)
    if n(rendu) == len(ids): print('toutes les cases sont peintes'); break
    if a_tracer or a_guider or a_peindre: dernier = time.time()
    elif time.time() - dernier > a.attente: print("plus rien n'arrive : arrêt"); break
    else: time.sleep(20)
bloques = sorted({f'{i} ({e})' for (i, e), k in echecs.items() if k >= 3})
if bloques: print('laissées de côté :', ', '.join(bloques))
