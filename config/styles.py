"""Vocabulaire des styles de la chaîne. Un style = le type de trait demandé à l'IA (noir et blanc, formes fermées)
+ le rendu couleur peint par NOTRE code (04_aquarelle/auto.py ou rendus.py). L'IA ne colorie jamais l'image finale :
elle ne fournit que le trait et un guide de couleurs à plat.

Choisir le style d'une histoire :
    sys.path.insert(0, os.path.join(ROOT, 'config')); from styles import STYLES
    STYLE = STYLES['coreen']['trait']     # dans la bible : type de trait pour les prompts des cases et des fiches
    RENDU = 'coreen'                      # dans le storyboard : rendu de toutes les cases (une case peut changer)
puis : python 04_aquarelle/rendus.py $S $D ; montage avec le suffixe du style (STYLES[...]['suffixe']).

Validés : aquarelle (1re histoire), coreen et encre (test de styles du 2026-12-11).
En essai, pas encore validés : semi, realiste.
Le trait reste simple (peu de lignes, ni hachures ni aplats) : l'effet encre vient du rendu peint par le code.
Ne pas mettre de mots de couleur (« dark », « black », « crimson »…) dans les prompts du trait : ils poussent l'IA
à remplir ou colorier. Les couleurs vont seulement dans la palette de la bible.
"""

FERME = (" Pure black lines on a pure white background: no grey, no color, no shading, no hatching, nothing filled "
         "in black (hair drawn with outlines and strands, white inside). Every shape is a closed outline so it can "
         "be filled with color.")

STYLES = {
    'aquarelle': dict(
        valide=True, rendu='aquarelle', suffixe='_aquarelle.png',
        trait=("Very simple hand-drawn webtoon line art, like a minimal coloring page. Thick, bold, slightly imperfect "
               "black outlines on a pure white background. Few lines: faces drawn with a handful of strokes, hair "
               "drawn as simple closed masses (outline only, no loose strands, no hatching), simple clothing with "
               "almost no folds. No shading, no hatching, no textures, no grey, no color, no solid black fills. Every "
               "shape is a closed outline so it can be filled with color."),
        note="Trait très simple (coloriage). Aquarelle douce, lavis d'ambiance par case (fond=nuit, matin, froid…)."),
    'coreen': dict(
        valide=True, rendu='coreen', suffixe='_coreen.png',
        trait=("Korean webtoon (manhwa) digital line art: crisp clean black lines with tapered ends, realistic "
               "proportions, hair drawn as sharp separate locks, clear eye shapes with a large iris outline and a "
               "highlight spot left white." + FERME),
        note=("Webtoon numérique : aplats, ombres franches (cel), ombres portées des mèches, reflets brillants dans "
              "les cheveux, joues rosées (joues=[(x, y, r)]), lumière de contour colorée. Fond : ambiance de la case, "
              "fond='neon' pour le dégradé rose-bleu à rectangles « glitch ».")),
    'encre': dict(
        valide=True, rendu='encre', suffixe='_encre.png',
        trait=("Clean, simple webtoon line art with a brush-pen feel: smooth black outlines of slightly varying "
               "thickness, realistic proportions, drawn with as few lines as possible. Faces drawn with a handful of "
               "strokes, hair drawn as a few large locks (outlines only), clothes with only the main folds. No "
               "hatching, no cross-hatching, no shading strokes, no texture, no ink splatter, no grey, no color, "
               "nothing filled in black. Pure black lines on a pure white background, like a coloring book page: "
               "every area inside the outlines stays white, the colors are painted later. Every shape is a closed "
               "outline so it can be filled with color."),
        note=("Encre + aquarelle : lavis libres aux bords marqués, palette chaude limitée (orange, rouille, sauge), "
              "taches et éclaboussures (taches=0 pour les retirer), bas du sujet fondu dans le papier (fondu_bas=False "
              "pour le garder). Les contours de ce trait restent souvent ouverts : vêtements à poser avec polys.")),
    'semi': dict(
        valide=False, rendu='semi', suffixe='_semi.png',
        trait=("Semi-realistic manhwa line art: very thin precise black lines, realistic proportions, finely detailed "
               "hair locks, realistic eyes with lashes." + FERME),
        note="En essai. Modelé lissé (aérographe), reflets doux, trait fin teinté, fond sombre."),
    'realiste': dict(
        valide=False, rendu='realiste', suffixe='_realiste.png',
        trait=("Realistic figure drawing in clean black contour lines: realistic anatomy and proportions, realistic "
               "facial features, only contour lines." + FERME),
        note="En essai (limite actuelle : visages un peu boueux). Modelé doux, trait fondu, bas inachevé, fond blanc."),
}
