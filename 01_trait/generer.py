"""Génère une image avec nano-banana (Gemini 2.5 Flash Image) sur Vertex AI.

Sert au trait de départ des cases, aux fiches personnages et aux guides de couleur.
Jeton : `gcloud auth print-access-token`. Projet : variable GCP_PROJECT, sinon le projet par défaut de gcloud
(`gcloud config get-value project`). Modèle : variable IMAGE_MODEL. Régions : variable VERTEX_LOCATIONS.

En module :
    from generer import generer
    generer(prompt, 'sortie.png', refs=['fiche_perso.png'], ratio='3:4')
En ligne de commande :
    python 01_trait/generer.py sortie.png "prompt" [--ratio 3:4] [--ref fiche.png ...]
Ratios acceptés : 1:1 2:3 3:2 3:4 4:3 4:5 5:4 9:16 16:9 21:9
"""
import argparse, base64, json, os, random, subprocess, sys, time, urllib.error, urllib.request

PROJECT = os.environ.get('GCP_PROJECT') or subprocess.run(
    ['gcloud', 'config', 'get-value', 'project'], capture_output=True, text=True).stdout.strip()
MODEL = os.environ.get('IMAGE_MODEL', 'gemini-2.5-flash-image')
# Plusieurs régions : quand l'une répond « quota dépassé » (429), on essaie tout de suite la suivante.
REGIONS = os.environ.get('VERTEX_LOCATIONS', 'global,us-central1,us-east1,europe-west4,europe-west1').split(',')


def url(region):
    hote = 'aiplatform.googleapis.com' if region == 'global' else f'{region}-aiplatform.googleapis.com'
    return f'https://{hote}/v1/projects/{PROJECT}/locations/{region}/publishers/google/models/{MODEL}:generateContent'
_jeton = {'v': None, 't': 0.0}


def jeton():
    if _jeton['v'] is None or time.time() - _jeton['t'] > 1800:
        _jeton['v'] = subprocess.check_output(['gcloud', 'auth', 'print-access-token'], text=True).strip()
        _jeton['t'] = time.time()
    return _jeton['v']


def _mime(chemin):
    return 'image/png' if chemin.lower().endswith('.png') else 'image/jpeg'


def generer(prompt, sortie, refs=(), ratio=None, essais=9):
    """Envoie les images de référence + le prompt, enregistre la première image renvoyée dans `sortie`."""
    parts = [{'inlineData': {'mimeType': _mime(r), 'data': base64.b64encode(open(r, 'rb').read()).decode()}}
             for r in refs]
    parts.append({'text': prompt})
    conf = {'responseModalities': ['IMAGE']}
    if ratio:
        conf['imageConfig'] = {'aspectRatio': ratio}
    corps = json.dumps({'contents': [{'role': 'user', 'parts': parts}], 'generationConfig': conf}).encode()
    derniere = ''; depart = random.randrange(len(REGIONS)); tour = 0
    for k in range(essais * len(REGIONS)):
        region = REGIONS[(depart + k) % len(REGIONS)]
        req = urllib.request.Request(url(region), data=corps, method='POST',
                                     headers={'Authorization': f'Bearer {jeton()}', 'Content-Type': 'application/json'})
        try:
            rep = json.load(urllib.request.urlopen(req, timeout=240))
        except urllib.error.HTTPError as e:
            derniere = f'HTTP {e.code} ({region}) : {e.read().decode()[:300]}'
            if e.code == 401:                            # jeton expiré (ils durent 1 h) : on en reprend un neuf
                _jeton['v'] = None; time.sleep(2); continue
            if e.code in (429, 500, 502, 503, 504):
                if (k + 1) % len(REGIONS):           # région suivante tout de suite
                    time.sleep(1); continue
                tour += 1                            # toutes les régions saturées : attente croissante
                if tour >= essais: break
                time.sleep(min(15 * 2 ** tour, 120) + random.uniform(0, 10)); continue
            raise RuntimeError(derniere)
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            derniere = str(e); time.sleep(5); continue
        for cand in rep.get('candidates', []):
            for part in cand.get('content', {}).get('parts', []):
                if 'inlineData' in part:
                    os.makedirs(os.path.dirname(os.path.abspath(sortie)), exist_ok=True)
                    with open(sortie, 'wb') as f:
                        f.write(base64.b64decode(part['inlineData']['data']))
                    return sortie
        derniere = 'aucune image : ' + json.dumps(rep)[:300]   # refus ou filtre : on retente
        time.sleep(3)
    raise RuntimeError(derniere)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('sortie')
    ap.add_argument('prompt')
    ap.add_argument('--ratio')
    ap.add_argument('--ref', action='append', default=[])
    a = ap.parse_args()
    print(generer(a.prompt, a.sortie, a.ref, a.ratio))
