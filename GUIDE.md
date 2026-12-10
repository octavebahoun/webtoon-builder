# Guide — comment on fait le webtoon « Sans étoile »

Ce guide raconte comment le pipeline a été construit, ce qu'on a finalement choisi, et comment refaire
le processus de A à Z jusqu'aux fichiers prêts pour WEBTOON Canvas.

## 1. Comment on a procédé

### 1.1 La première direction artistique (v1), rejetée
La v1 était faite de cases générées en couleur, chacune comme une illustration complète : rendu **brillant
et peint**, textures, éclairage de cinéma, lueurs et particules dorées. Toutes les cases avaient le même
format, avec des espaces réguliers. Octave a jugé que ça « sentait trop l'IA ».
Le prompt de style de cette v1 est gardé dans `prompts/style_v1.md`, comme contre-exemple.

### 1.2 Le choix du style BL (v2)
Octave a envoyé un BL de référence pour montrer comment il exploite l'espace. On en a retenu :
- **beaucoup d'espace vide** : 40 à 50 % de la hauteur du scroll est du blanc ;
- **1 à 2 cases par écran** de téléphone, rarement 3 ;
- **des cases muettes** et des silences (« …… ») avant et après les répliques fortes ;
- **beaucoup de gros plans** et de lamelles (bandeaux fins : un œil, une main) entre les plans larges ;
- **des fonds simples** : blanc, dégradé ; décor détaillé seulement pour installer un lieu ;
- **des bulles ovales blanches** à trait fin, texte en **capitales, police Mali**.

La v2 (47 cases) a été faite ainsi, en couleur à plat. Le prompt de style est dans `prompts/style_v2_bl.md`.

### 1.3 La version noir et blanc, puis l'encrage « livre de coloriage »
Octave voulait une version noir et blanc pure à 300 DPI pour la colorier lui-même dans Photoshop.
- Premier essai : convertir les cases couleur en noir et blanc. Résultat : traits mouchetés, taches noires.
- Deuxième essai : générer **directement** le dessin en **line art façon livre de coloriage**, puis
  l'agrandir et le passer en noir et blanc pur. Octave a approuvé ce rendu.

### 1.4 Le coloriage en aplats par code
Octave a demandé de colorier les images « comme avant », sans rien générer. On a transféré par code la
palette de la version couleur v2 sur le nouvel encrage :
1. aligner la case couleur d'origine sur l'encrage (transformation affine) ;
2. réduire la couleur à une palette de 18 teintes ;
3. dilater le trait pour fermer les petits trous, puis découper l'image en zones blanches ;
4. donner à chaque zone sa couleur dominante ; découper les grandes zones mélangées ;
5. prolonger la couleur sous le trait, puis remettre le trait noir par-dessus.

Octave a adopté ce résultat (« c'est bien beau »).

### 1.5 Le trait simple et l'aquarelle (chapitre 2)
Pour le chapitre 2, Octave a remarqué que même les encrages restaient **trop compliqués** : trop de
détails, de plis et d'ombres, des formes trop parfaites. En coloriant, on avait l'impression de remplir
des cases au lieu de créer, et ça faisait « généré ».
On a donc testé, sur 2 cases du chapitre 2, un **trait volontairement simple et épais**, puis un
**coloriage aquarelle par code**.

## 2. Ce qu'on a finalement choisi
- **Un trait épais, sans ombres ni hachures**, avec peu de détails et beaucoup de blanc, pour laisser la
  place aux choix de couleurs et d'ambiance.
- **Une aquarelle douce faite par code** :
  - couleurs légèrement éclaircies et irrégulières (lavis basse fréquence) ;
  - bords de zones un peu plus foncés (le pigment qui s'accumule au bord) ;
  - bords qui débordent un peu du trait, de façon irrégulière ;
  - texture de papier et granulation ;
  - ombre douce en lavis directionnel, reflets réservés dans les cheveux, blush sur les joues ;
  - fonds en lavis (dégradé de la prison, halo doré du gros plan) ;
  - trait remis par-dessus, adouci en gris très foncé.

## 3. Refaire le processus étape par étape

### Étape 1 — Écrire et valider le script
Écrire le script de l'épisode case par case (cadrage, personnages, texte des bulles) et le faire valider
**avant** toute image.

### Étape 2 — Générer le trait de départ
Le trait est généré avec l'outil de génération d'images intégré de l'assistant (pas de script).
Utiliser le modèle de prompt de `prompts/ep2_trait_simple.md` (trait épais simple) ou
`prompts/ep1_lineart_coloriage.md` (livre de coloriage), plus une image de référence des personnages.
Ranger les images dans `data/gen/` et écrire `map.txt` (`nom  chemin`).

### Étape 3 — Upscale et noir et blanc pur
```bash
python 02_upscale_nb/proc_simple.py       # ou proc_lineart.py pour le style épisode 1
python 02_upscale_nb/sheet.py            # relecture de toutes les cases
```
Le script agrandit 4x (Real-ESRGAN), normalise le fond, seuille, enlève les poussières, évide les grosses
taches noires et enregistre un PNG **1-bit à 300 DPI** dans `data/lineart/`.

### Étape 4 — Colorier
**Option A — aplats** (reprend la palette de la version couleur d'origine) :
```bash
python 03_coloriage_aplat/colorize.py q01 q02 ... cover_art
```
**Option B — aquarelle** (choix actuel) :
```bash
cd 04_aquarelle
python wc/labelmap.py ../data/lineart/<case>_simple.png <nom> <rayon_bille>   # zones numérotées
# reporter les numéros de zones et leur matière dans config/couleurs_ep2_test.json
IN_DIR=../data/lineart OUT_DIR=../data/aquarelle python watercolor.py <nom>
```
Les réglages par case (palette, éclaircissement, numéros de zones, polygones des cheveux, blush, effets)
sont dans `config/couleurs_ep2_test.json`. `watercolor.py` les lit au démarrage.

### Étape 5 — Lettrage et assemblage
```bash
PANELS_DIR=data/aquarelle OUT_DIR=data/export python 05_lettrage_export/assemble_color.py
```
Le script place les cases selon le montage décrit dans le fichier (liste `E` : ordre, largeur, position,
espaces), dessine les bulles et les textes, produit la bande complète puis la découpe en tranches de
800 px de large et 1280 px de haut maximum, en coupant sur une ligne vide quand c'est possible.

### Étape 6 — Miniatures et fichiers d'envoi
```bash
python 05_lettrage_export/thumbs.py <couverture_coloriee.png> data/export/miniatures
python 05_lettrage_export/export_webtoon.py --slices data/export/ch1 --episode 1 \
    --out data/export/upload_ep1 --cover data/export/miniatures/thumb_square_1080.jpg
```

## 4. Mode d'emploi de A à Z pour WEBTOON Canvas

1. **Script** validé.
2. **Trait** généré (étape 2) → `data/gen/`.
3. **Encrage 1-bit 300 DPI** (étape 3) → `data/lineart/`.
4. **Aquarelle** (étape 4, option B) → `data/aquarelle/`.
5. **Lettrage + tranches** (étape 5) → `data/export/ch1/ch1_01.jpg …`.
6. **Miniatures de série** : `thumbs.py` → `thumb_square_1080.jpg` (1080 × 1080) et
   `thumb_vertical_1080x1920.jpg` (1080 × 1920), chacune **moins de 500 Ko** (la qualité JPEG baisse
   automatiquement jusqu'à passer sous la limite).
7. **Fichiers d'envoi de l'épisode** : `export_webtoon.py` →
   - tranches renommées `ep1page01.jpg`, `ep1page02.jpg`, … : **800 px de large**, **1280 px de haut
     maximum**, **moins de 210 Ko** chacune, noms **sans tiret ni underscore** ;
   - miniature d'épisode `ep1miniature.jpg` en **202 × 142**, recadrée dans la miniature de série carrée.
   Le script vérifie les tailles et signale tout fichier hors limites. Les tranches déjà en JPEG et sous
   210 Ko sont copiées sans recompression.
8. Sur WEBTOON Canvas : créer l'épisode, mettre le titre (épisode 1 : « La Chute »), glisser d'un coup
   toutes les tranches `ep1pageNN.jpg` (elles sont déjà dans l'ordre), ajouter `ep1miniature.jpg`.

| Fichier | Format | Poids max | Nom |
|---|---|---|---|
| Tranche d'épisode | 800 px de large × 1280 px de haut max | 210 Ko | `ep1page01.jpg` |
| Miniature d'épisode | 202 × 142 | — | `ep1miniature.jpg` |
| Miniature de série carrée | 1080 × 1080 | 500 Ko | `thumb_square_1080.jpg` |
| Miniature de série verticale | 1080 × 1920 | 500 Ko | `thumb_vertical_1080x1920.jpg` |

## 5. Limites connues
- **Fentes blanches dans les cheveux** : les mèches en traits ouverts ne sont pas des zones fermées.
  Solution actuelle : masques polygones (`polys`) et remplissage par composants (`compfill`), réglés à la main.
- **Aquarelle case par case** : chaque case demande de repérer ses zones (carte numérotée), de choisir le
  rayon de segmentation et de tracer les polygones des cheveux. Long pour un épisode entier.
- **Simplification** : en simplifiant le trait, un personnage peut perdre un élément de costume
  (l'armure de Taïwo sur le gros plan du test) ; vérifier la cohérence à chaque case.
- **Page de fin** : les scripts de lettrage de l'épisode 1 contiennent un bloc de fin « ÉPISODE 2 —
  Abonne-toi… ». Octave a demandé de ne plus ajouter de page « Abonne-toi » : retirer ce bloc
  (`block('end', …)`) du montage pour les prochains épisodes.
