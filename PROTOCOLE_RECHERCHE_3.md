# Protocole de recherche n° 3 : une physique où les corps se divisent encore

Écrit **avant** de lancer quoi que ce soit (2 décembre 2026). Question du propriétaire : trouver une division
en espace fermé. Constat de départ : dans les essais faits jusqu'ici, presque toutes les divisions arrivent
dans les 160 premiers pas, quand le départ en cubes se réorganise ; ensuite les fusions l'emportent.

## Ce qu'on cherche
Des réglages du monde 3D (`univers3d.py`) pour lesquels des corps **se divisent encore après le pas 300**,
dans une **boîte fermée** (murs fermés sur les trois directions).

## Le monde de chaque essai
- Boîte fermée de 32 × 32 × 32, 3 canaux, 9 noyaux, 4 règles de départ, départ habituel (8 cubes au hasard).
- Pas de mutation (taux 0) : on cherche une physique, pas une évolution. Pas de nourriture, pas de terrain.
- 600 pas. Corps regardés tous les 20 pas (`corps.Bodies`, division confirmée trois regards plus tard).

## La mesure
- **Score** : le nombre de divisions confirmées dont la séparation est vue au pas 300 ou après.
- Notées aussi : divisions confirmées avant 300, fusions après 300, corps au pas 600, **divisions durables**
  (les deux filles encore séparées au pas 600), part des cases occupées au pas 600.
- Un monde où la matière occupe plus de 60 % des cases au pas 600 est noté « brouillard » : son score compte
  quand même, mais il est signalé.

## Les essais
- **Phase A, 55 essais** : les 6 mondes retenus de l'atelier, les réglages du monde Hasard 896204251, et 48
  tirages au hasard (`univers3d.draw`, graine fixe 20261202).
- **Phase B, 2 tours de 24 essais** : à chaque tour, les 6 meilleurs essais (score, puis divisions durables,
  puis corps au pas 600) donnent chacun 4 voisins : chaque nombre déplacé d'un bruit gaussien de 10 % de son
  étendue, chaque canal de noyau retiré une fois sur dix (même opérateur que la recherche n° 2).
- **Phase C, validation** : les 3 meilleurs de tout ce qui précède, rejoués dans une boîte fermée de 48, sur
  1 200 pas. Une physique est « retenue » si elle donne au moins une division confirmée après le pas 300 dans
  cette boîte plus grande aussi.

## Ce qui sera fait du résultat
- Les physiques retenues deviennent des mondes de départ dans l'atelier (touches 7, 8, 9), avec leur score.
- Tous les essais sont gardés (`resultats/recherche_3/`), y compris ceux qui ne donnent rien.
- Si aucune physique n'est retenue, c'est le résultat, et il est dit tel quel.

## Choix faits sans le propriétaire (PROPOSITIONS)
Taille, durée, seuil du pas 300, nombre d'essais (fixé par le temps de calcul : environ 45 minutes sur 2 cœurs),
absence de mutation et de nourriture. Rien n'est déclaré vivant.
