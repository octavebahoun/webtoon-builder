# Encrage « livre de coloriage » — épisode 1 (prompt reconstitué)

Objectif : obtenir directement un dessin au trait noir sur fond blanc, prêt à colorier, sans passer par une
conversion d'une image couleur (qui donnait des traits mouchetés et des aplats noirs).

## Modèle de prompt

```
Black and white coloring-book line art of a webtoon panel. Clean, crisp black ink outlines on a pure white
background. No color, no grey shading, no gradients, no textures, no glow. Closed shapes so every area can be
filled with color. Keep the character designs exactly like the reference sheet: [personnages].
Scene: [description de la case : cadrage, action, expression].
Lots of empty white space, simple or no background. No text, no speech bubbles, no letters, no borders.
```

## À vérifier sur chaque case générée
- fond bien blanc, traits bien noirs ;
- zones fermées (pas de traits coupés qui laissent fuir la couleur) ;
- cohérence des personnages (étoiles sur le poignet intérieur, vélo noir, pas de logo).

## Ensuite
`02_upscale_nb/proc_lineart.py` : upscale 4x (Real-ESRGAN), normalisation du fond, seuillage, nettoyage
des poussières et évidement des grosses taches noires → encrage 1-bit 300 DPI.
