# Sans étoile — pipeline de dessin

Code du pipeline de dessin du webtoon **« Sans étoile »** : du trait de départ jusqu'à l'export prêt pour
WEBTOON Canvas. **Aucune image n'est incluse**, seulement le code, les réglages et les prompts.

Le guide complet (historique, choix artistiques, mode d'emploi de A à Z) est dans **[GUIDE.md](GUIDE.md)**.

## Le flux en bref

| Étape | Dossier | Entrée | Sortie |
|---|---|---|---|
| 1. Trait de départ | `01_trait/`, `prompts/` | script de la case + fiche personnage | image générée par nano-banana sur Vertex AI (`generer.py`, `generer_cases.py`) |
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

## Chaîne automatique par chapitre (Vertex AI)

Pour un nouveau chapitre : tout part d'un **storyboard** Python (`data/<histoire>/chN/storyboard.py`, ignoré
par git avec le texte de l'histoire) qui décrit chaque case (`case(...)` : format, personnages, scène, bulles)
et d'une **bible** (`data/<histoire>/bible.py` : style, personnages, tenues, palette). Le trait est généré par
nano-banana (Gemini 2.5 Flash Image) sur Vertex AI : `gcloud auth login`, projet = `GCP_PROJECT` ou celui de
gcloud. En cas de quota (429), l'outil passe d'une région à l'autre (`VERTEX_LOCATIONS`).

```bash
S=data/<histoire>/ch1/storyboard.py; D=data/<histoire>/ch1
python 01_trait/generer_cases.py $S $D/gen [c01 c02 ...]     # trait de chaque case (cadre dessiné retiré), contrôlé
                                                             # par controle.py (couleur, aplats, trop de traits) et redemandé
python chaine.py $S $D                                       # en même temps : chaque case avance dès qu'elle est prête
                                                             # (encrage, guide, peinture), sans attendre les autres
python 01_trait/recadrer.py $D/gen/c10.png --cadre --marges  # à la main si un cadre ou des marges restent
cd $D && MAP=map.txt OUT_DIR=lineart ESR_MODEL=animevideov3 python ../../../02_upscale_nb/proc_simple.py; cd -
                                                             # map.txt : une ligne « c01 gen/c01.png » par case
python 04_aquarelle/guides.py $S $D [c01 ...]                # guide de couleurs à plat, calé sur le trait
python 04_aquarelle/auto.py $S $D [c01 ...]                  # aquarelle : zones + guide + palette de la bible
python 04_aquarelle/zones.py $S $D c08 --pts 0.45,0.29       # viser une correction (pts) avant de la noter
python 05_lettrage_export/montage.py $S $D/aquarelle $D/export ch1   # bulles, légendes, tranches 800 px
python 05_lettrage_export/export_webtoon.py --slices $D/export/ch1 --episode 1 --out $D/export/upload_ep1
```

Les corrections de couleur se notent dans le storyboard avec `corriger('c08', pts=[((x, y), 'matière')])`
(coordonnées en fractions, matière = clé de la palette ou `bg` pour le lavis de fond). Points d'attention :
préciser la tenue des personnages dans chaque case (le générateur ne la garde pas d'une case à l'autre),
vérifier les cheveux dans les guides, et orienter chaque bulle vers la personne qui parle dans le texte.

### Styles de rendu (vocabulaire)

Un style = le **type de trait** demandé à l'IA (noir et blanc, formes fermées) + le **rendu couleur peint par
notre code**. L'IA ne colorie jamais l'image finale : elle fournit seulement le trait et le guide de couleurs à plat.
Le vocabulaire est dans `config/styles.py` (texte du trait à mettre dans la bible, note de rendu, suffixe).

| Style | Trait demandé | Rendu peint par le code |
|---|---|---|
| `aquarelle` | coloriage très simple | aquarelle douce, lavis d'ambiance par case (`auto.py`) |
| `coreen` | webtoon numérique net, mèches franches | aplats, ombres franches (cel), reflets brillants, joues rosées, lumière de contour, fond d'ambiance ou `fond='neon'` |
| `encre` | trait simple façon feutre pinceau, peu de lignes | aquarelle poussée, palette limitée selon l'ambiance (chaude, crépuscule, nuit, souvenir), taches et éclaboussures (jamais sur les visages ni dans les trous du fond), bas fondu dans le papier |

`semi` (semi-réaliste) et `realiste` (peinture sans trait) existent aussi, en essai. Le volume vient de la forme des
zones : chaque zone est « gonflée » selon sa distance au bord, puis éclairée depuis le haut à gauche.

```bash
# bible : STYLE = STYLES['coreen']['trait'] ; storyboard : RENDU = 'coreen' (une case peut avoir rendu=...)
python 01_trait/aplats.py $D/gen/c05.png               # si l'IA a grisé des aplats : ne garder que les lignes
python 04_aquarelle/rendus.py $S $D [c01 ...]           # écrit $D/rendu/<id>_<style>.png
python 05_lettrage_export/montage.py $S $D/rendu $D/export ch1 _coreen.png
```

Réglages par case dans le storyboard (avec `corriger`) : `joues=[(x, y, r)]` (rougeurs, en fractions),
`lumiere=(lx, ly, lz)`, `fond` (ambiance), `taches=0`, `fondu_bas=False` et `rampe` (palette d'ambiance) pour l'encre,
`traits_couleur=[('hex', [[(x, y), ...]])]` pour colorer un trait (ex. une coulée de sang dessinée en trait plein).
Au montage, `NF(..., police='titre')` écrit un texte gravé (document officiel). Une matière `cou`
(couleur de la peau, posée avec `pts`) reçoit l'ombre du menton. Les contours ouverts (fréquents à l'encre) se
complètent avec `polys`.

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
