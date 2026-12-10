"""Chemins communs du pipeline (aucun chemin absolu en dur dans les scripts).

Chaque chemin peut être redéfini par une variable d'environnement du même nom.
Par défaut, tout est rangé sous <racine du dépôt>/data/ :

  data/gen/            images brutes générées (trait de départ, avant traitement)
  data/lineart/        encrages 1-bit 300 DPI (sortie de 02_upscale_nb/proc_lineart.py)
  data/ref_couleur/    cases couleur v2 d'origine, utilisées comme référence de palette
  data/color/          cases coloriées en aplats (sortie de 03_coloriage_aplat/)
  data/aquarelle/      cases aquarelle (sortie de 04_aquarelle/)
  data/export/         pages lettrées, tranches et PDF (sortie de 05_lettrage_export/)
  models/              poids Real-ESRGAN (*.pth), non versionnés
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

def _p(name, default):
    return os.environ.get(name, default)

DATA      = _p('SANS_ETOILE_DATA', os.path.join(ROOT, 'data'))
GEN_DIR   = _p('GEN_DIR',   os.path.join(DATA, 'gen'))
LINEART   = _p('LINEART',   os.path.join(DATA, 'lineart'))
REF_COLOR = _p('REF_COLOR', os.path.join(DATA, 'ref_couleur'))
COLOR     = _p('COLOR',     os.path.join(DATA, 'color'))
AQUARELLE = _p('AQUARELLE', os.path.join(DATA, 'aquarelle'))
EXPORT    = _p('EXPORT',    os.path.join(DATA, 'export'))
MODELS    = _p('ESR_WEIGHTS', os.path.join(ROOT, 'models'))
FONTS     = _p('FONTS_DIR', '/usr/share/fonts/truetype/sand-box/google')
CONFIG    = HERE
