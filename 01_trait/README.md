# 01 — Trait de départ (encrage)

Pas de code à cette étape : le trait de départ est généré avec l'outil de génération d'images intégré de
l'assistant, case par case, à partir d'un prompt de style et d'une image de référence des personnages.

- Prompts : voir `../prompts/` (modèles reconstitués pour l'encrage « livre de coloriage » de l'épisode 1
  et pour le trait simple et épais du test du chapitre 2).
- Entrée : description de la case (script de l'épisode) + fiche personnage.
- Sortie : une image par case (JPG/PNG), à ranger dans `data/gen/`.
- Liste des cases : un fichier `map.txt`, une ligne par case : `nom  chemin_de_l_image_generee`.

Exemple de `map.txt` :
```
ep2_36_closeup data/gen/ep2_36_closeup_gen.jpg
ep2_02_prison  data/gen/ep2_02_prison_gen.jpg
```
