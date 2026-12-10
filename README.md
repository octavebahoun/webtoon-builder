# Sans étoile — pipeline de dessin

Code du pipeline de dessin du webtoon **« Sans étoile »** : du trait de départ jusqu'à l'export prêt pour
WEBTOON Canvas. **Aucune image n'est incluse**, seulement le code, les réglages et les prompts.

Le guide complet (historique, choix artistiques, mode d'emploi de A à Z) est dans **[GUIDE.md](GUIDE.md)**.

## Le flux en bref

| Étape | Dossier | Entrée | Sortie |
|---|---|---|---|
| 1. Trait de départ | `01_trait/`, `prompts/` | script de la case + fiche personnage | image générée (outil de génération intégré de l'assistant, pas de code) |
| 2. Upscale + noir et blanc pur | `02_upscale_nb/` | image générée | encrage 1-bit 300 DPI |
| 3a. Coloriage en aplats | `03_coloriage_aplat/` | encrage + case couleur v2 d'origine | case en aplats |
| 3b. Aquarelle | `04_aquarelle/`, `config/couleurs_ep2_test.json` | encrage simple + réglages par case | case aquarelle |
| 4. Lettrage, tranches, miniatures | `05_lettrage_export/` | cases coloriées | tranches 800 px, PDF, miniatures, fichiers d'envoi WEBTOON |

## Installation

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
```

Pour l'upscale, placer les poids Real-ESRGAN (`anime6B.pth`, non fournis) dans `models/`, ou définir
`ESR_WEIGHTS=/chemin/du/dossier`. Les polices utilisées (Mali, Caveat Brush, Cinzel, Baloo 2) sont des
Google Fonts libres ; leur dossier se règle avec `FONTS_DIR`.

Tous les chemins de données sont centralisés dans `config/chemins.py` (surchargeables par variables
d'environnement). Par défaut tout va dans `data/`, qui est ignoré par git.

## Commandes par étape

```bash
# 2. Upscale 4x + noir et blanc pur 1-bit 300 DPI
#    map.txt : une ligne par case « nom  chemin_image_generee »
python 02_upscale_nb/proc_lineart.py            # encrage « livre de coloriage » (épisode 1)
python 02_upscale_nb/proc_simple.py             # trait simple (test chapitre 2)
python 02_upscale_nb/sheet.py                  # planche-contact de contrôle

# 3a. Coloriage en aplats par code (palette reprise de la case couleur v2 d'origine)
python 03_coloriage_aplat/colorize.py q01 q02 ... cover_art
python 03_coloriage_aplat/special.py q27 q38 q40 q43   # cases où l'encrage diffère de l'original
python 03_coloriage_aplat/fix_q35.py                   # correction manuelle de q35

# 3b. Aquarelle par code (test des 2 cases du chapitre 2)
IN_DIR=data/lineart OUT_DIR=data/aquarelle python 04_aquarelle/watercolor.py c36 c02
cd 04_aquarelle && python wc/labelmap.py ../data/lineart/ep2_36_closeup_simple.png c36 10   # carte des zones numérotées

# 4. Lettrage + découpe en tranches 800 px
python 05_lettrage_export/assemble_color.py            # à partir des cases coloriées
python 05_lettrage_export/thumbs.py                    # miniatures de série 1080x1080 et 1080x1920 (< 500 Ko)
python 05_lettrage_export/export_webtoon.py --slices data/export/ch1 --episode 1 \
    --out data/export/upload_ep1 --cover data/export/miniatures/thumb_square_1080.jpg
```

## Limites connues
- **Fentes blanches dans les cheveux** : les mèches dessinées en traits ouverts ne forment pas de zones
  fermées, la couleur ne les remplit pas. On les couvre avec des masques polygones réglés à la main
  (`polys` et `compfill` dans `config/couleurs_ep2_test.json`).
- **Aquarelle réglée case par case** : numéros de zones, rayon de la « bille » de segmentation, polygones
  des cheveux et blush sont propres à chaque case. Pour 45 cases, c'est faisable mais long.
- **Aplats** : quand le nouvel encrage ne correspond plus à la case couleur d'origine, le transfert de
  palette échoue (cases 27, 38, 43, 40, 35 de l'épisode 1) et il faut passer par `special.py`/`fix_q35.py`.

## Specs WEBTOON Canvas
- Tranches : **800 px de large**, **1280 px de haut maximum**, moins de 210 Ko chacune.
- Noms de fichiers **alphanumériques**, sans tiret ni underscore : `ep1page01.jpg`, `ep1miniature.jpg`.
- Miniature d'épisode : **202 × 142**.
- Miniatures de série : **1080 × 1080** et **1080 × 1920**, moins de **500 Ko** chacune.
