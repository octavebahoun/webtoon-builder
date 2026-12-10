# Trait simple et épais — test du chapitre 2 (prompt reconstitué)

Contexte : Octave a trouvé que les encrages de l'épisode 1 étaient encore trop compliqués (trop de détails,
de plis, d'ombres, formes trop parfaites), ce qui donne un coloriage « géométrique » sans créativité.
Le test du chapitre 2 (cases 02 « prison » et 36 « gros plan ») vise un dessin volontairement simple.

## Modèle de prompt

```
Very simple hand-drawn webtoon line art, like a minimal coloring page. Thick, bold, slightly imperfect black
outlines on a pure white background. Few lines: faces drawn with a handful of strokes, simplified hair masses,
simple clothing with almost no folds. No shading, no hatching, no textures, no grey, no color.
Large open white areas left for the colorist to choose colors, shadows and mood.
Almost empty background (one or two simple elements at most).
Characters as in the reference: [Sacha / Taïwo, tenue de capitaine simplifiée].
Scene: [description de la case]. No text, no speech bubbles, no letters.
```

## Remarques du test
- En simplifiant, Taïwo a perdu son armure sur le gros plan et ses mains sont un peu molles : garder sa
  tenue de capitaine, en version simple, sur toutes les cases.
- Les cheveux en mèches ouvertes (queue-de-cheval, twists) ne forment pas de zones fermées : pour l'aquarelle,
  on les remplit avec des masques polygones (voir `config/couleurs_ep2_test.json`).

## Ensuite
`02_upscale_nb/proc_simple.py` (même traitement que `proc_lineart.py`), puis `04_aquarelle/watercolor.py`.
