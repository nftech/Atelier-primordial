# Errata du banc (4 décembre 2026)

1. Chemin. Dans corps.json (scellé), les réglages de « Essaim › 17 › 21 › 76 › 77 » et de « Lagune › 71 » pointent vers
   `recherche_planeurs/recherches/2026-12-03_22h32m07_planeurs/…` ; le dossier gardé est
   `recherche_planeurs/2026-12-03_22h32m07_planeurs/…` (le fichier de confirmations notait le chemin de travail).
   Seul le chemin est corrigé, au lancement ; les corps, les conditions et le critère ne changent pas. Trouvé quand
   la coupe a échoué, avant tout passage de ces corps.
2. Taille. Coupé au début de sa fenêtre (pas 40, monde encore en train de se former), le corps « essaim_t4 » est un
   gros morceau de 8 496 cases (son rayon médian sur le chemin était 3,0). La règle scellée est suivie : il passe en
   boîte tel quel, dans la plus grande boîte (64). À lire avec cette réserve.
