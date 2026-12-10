# Protocole scellé : Recherche 1 reprise en 3D, tirages au hasard, divisions valides et structure portée (4 décembre 2026)

Demande du propriétaire : « Recherche 1 » passée en « en cours » dans le carnet ; choix : nouveaux tirages dans le
moteur 3D actuel. Ses définitions, du même jour : une division est valide quand les filles restent séparées au moins
200 pas, même si elles se rejoignent ensuite ; de 5 à 200 pas, les filles sont « fongibles » ; une reproduction,
c'est en plus que chaque fille porte la bonne structure, le bon moteur. Écrit et scellé avant de lancer.

## Mondes
30 physiques tirées au hasard (`univers3d.draw`, générateur `default_rng(20261204 + i)`, i = 0 à 29), graine du
monde 1000 + i, cube de 40, murs ouverts, départ par défaut (blocs de matière), mutation tirée avec la physique,
1 500 pas, un regard tous les 10 pas (`corps.Bodies`, corps au-dessus de 0,1 et d'au moins 20 cases).

## Mesures
- Divisions confirmées ; **valides** (séparées 200 pas : l'événement « division durable » de corps.py) ;
  **fongibles** (rejointes avant 200 pas) ; la durée de chaque séparation.
- **Structure portée** (PROPOSITION, à valider par le propriétaire) : pour chaque division valide, au moment où elle
  devient valide, chaque fille est comparée à la mère telle qu'elle était au regard d'avant la division :
  (1) même lignée principale (une règle compte avec ses mutantes) ; (2) composition proche : la moitié de la somme
  des écarts de part de chaque lignée, au plus 0,2. Une fille porte la structure si (1) et (2).
- **Reproduction** au sens du propriétaire : une division valide dont les deux filles portent la structure.

## Lecture
Recherche d'indices : on compte, on montre les distributions, sans test. Ce qui se détache (des physiques avec des
reproductions) sera rejoué sur graines neuves dans un protocole suivant. Rien n'est déclaré vivant.
