# Prompts du trait de départ

Le trait de départ des cases n'est pas produit par un script : il a été fait avec l'**outil de génération
d'images intégré de l'assistant**. Aucun fichier du projet (notes, scripts, journaux) ne contient le texte
exact des prompts envoyés pour les encrages. Les modèles ci-dessous sont donc **reconstitués** à partir des
règles de style écrites dans le projet et des retours d'Octave :

| Fichier | Statut | Usage |
|---|---|---|
| `style_v1.md` | texte d'origine retrouvé dans `bible.md` (section « Style graphique (prompt commun) ») | v1, jugée trop « IA » : ne plus utiliser, sert de contre-exemple |
| `style_v2_bl.md` | texte d'origine retrouvé dans `v2/style_ref_analysis.md` (« Prompt de style commun ») | v2 couleur, style BL |
| `ep1_lineart_coloriage.md` | reconstitué | encrage « livre de coloriage » de l'épisode 1 (approuvé par Octave) |
| `ep2_trait_simple.md` | reconstitué | trait épais et simple du test du chapitre 2 |

Pour obtenir un encrage : on donne au générateur le prompt de style + la description de la case
(personnages, cadrage, action) + une image de référence des personnages pour garder la cohérence.
Le résultat va dans `data/gen/`, puis on lance l'étape 02 (upscale + noir et blanc pur).
