# Protocole scellé : films, plis et pôles dans l'Écosystème mixte (4 décembre 2026)

Écrit et scellé (SHA-256) avant toute mesure. Le code de mesure est `primordial/plis.py`, scellé avec ce texte.
Seul essai avant le scellé : la graine 1 (hors liste) sur 20 pas, pour vérifier que le code tourne ; aucune mesure lue.

## D'où viennent les questions
Observations du propriétaire sur ses images de l'Écosystème mixte : la vie de Bays rend la matière des créatures de Chan
(bleu et violet) plus fine, comme un film, avec des plis qui se font seuls ; des petits mouvements d'environ 40 pas qui
fondent ensuite ; des états ponctuels qui attirent la matière et creusent autour en attirant.

## Monde
`eco.preset(48, rng_seed=graine)`, murs Pac-Man : terrain, vie de Bays 5766 (planeurs et soupes), trois créatures de Chan,
matière conservative, soupe d'acides aminés. Graines : 23758, 31677, 39596, 47515, 55434, 63353, 71272, 79191, 87110, 95029.
**Jumeaux** : le même monde deux fois ; dans le jumeau, les cellules de Bays sont retirées au pas 0, tout le reste est
identique. Les deux avancent ensemble 150 pas ; un regard tous les 5 pas ; mesures des pas 50 à 150.

## Mesures (PROPOSITIONS, scellées)
- **Part de film** de la matière de Chan (les trois populations additionnées) : matière sur la peau des morceaux
  (cases au-dessus de 0,1 ayant une voisine de face à 0,1 ou moins) sur toute la matière au-dessus de 0,1.
  Une feuille vaut 1 ; une boule de rayon 6 vaut 0,38.
- **Pôles** : autour de chaque cellule de Bays vivante, matière de Chan moyenne dans le cœur (au plus 1 case sur
  chaque axe) et dans l'anneau (de 2 à 4 cases), avec Bays et, aux mêmes endroits, dans le jumeau.
- **Mouvements courts (B1, description seulement)** : morceaux de Bays (cellules à 3 cases ou moins les unes des
  autres) suivis de regard en regard. B1 = suivi au moins 40 pas, au moins 2 cases en ligne droite (bouts moyennés
  sur un quart des regards), puis il fond (disparaît sans être avalé). On note s'il vient des cellules posées au
  départ, d'une division, ou s'il est né plus tard.
  La condition « à travers » prévue avant ne s'applique pas ici : une cellule de Bays n'est portée par aucun courant.

## Hypothèses testées
Par graine, on fait la moyenne sur les regards des écarts (avec Bays moins sans Bays).
- **P1, films** : la part de film est plus haute avec Bays.
- **P2a, attire** : la matière de Chan du cœur est plus haute avec Bays.
- **P2b, creuse** : la matière de Chan de l'anneau est plus basse avec Bays.
Test exact des signes sur les 10 graines (1 024 tirages), unilatéral dans le sens annoncé ; correction de Holm sur
les trois, seuil 0,05. Une hypothèse est **soutenue** si elle passe Holm ; sinon **non soutenue**. Une graine sans
créature de Chan placée, ou sans Bays vivant après le pas 50, sort du test concerné (le nombre restant est donné).

## Ce qui est déjà connu, ou vient des règles (ce ne serait pas une découverte)
- Les planeurs de Bays 5766 sont connus depuis 1987 (Bays, Complex Systems 1, 373-400). Le monde type en **pose** au
  départ : des petits mouvements qui meurent au contact d'autre matière sont attendus.
- Avec le couplage 0,25, une case entourée de matière dense compte environ 6,5 voisins pour Bays : des cellules de
  Bays peuvent naître dans la matière des autres. C'est la règle.
- L'érosion est active dans le monde type : le terrain touché par la matière est mangé et devient gaz. Creuser le
  terrain est donc une règle ; P2b ne porte que sur la matière de Chan.

## Pas testé ici
« Apprennent » et les colonnes d'énergie : pas de définition scellée. Rien n'est déclaré vivant.
