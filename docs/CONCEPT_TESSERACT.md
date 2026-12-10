# Le tesseract · le concept du propriétaire, et ce que j'en comprends

*1er décembre 2026 · une première version est construite en 0.8 (voir la fin). La première partie rapporte tes mots ; la seconde est ma lecture, à corriger.*

## Tes mots (17 h 29 à 17 h 36)

- « You might want to study tesseract walla. » — « Yeah it's the concept. »
- « It's like pacman wall, 3d. »
- « There are 4 dimensions, times 3 8 plus the tesseract itself. »
- « It's Baloo's dimension top to bottom. »
- « Art tech crafts science, their derivatives and primitives are dimensions that are first, neighbors, hypercube. »
- 19 h 18, sur mes deux questions : « Good questions but not identical. »

## Ce que Baloo contient déjà (`baloo/matrice4d.py`, 8.17.0.0)

| Dans Baloo | Combien | Dans un tesseract |
|---|---|---|
| Les pôles : arts, sciences, savoirs, techniques | 4 | les 4 dimensions |
| Un axe signé par pôle (tradition/expérimentation, théorique/empirique, tacite/explicite, manuel/automatisé) | 4 × 2 = 8 | les 8 cubes qui le bordent : deux par dimension |
| Les primitives, une par paire de pôles (formaliser, transmettre, incarner, vérifier, expérimenter, opérationnaliser) | 6 | les 6 paires de dimensions |
| Les dérivées, deux par primitive, orientées d'un pôle vers un autre | 12 | les 12 façons de passer d'une dimension à une autre |

Les comptes tombent juste, et c'est ce qui me fait croire que je lis bien ta phrase « 4 dimensions, fois 2, 8, plus le tesseract lui-même ».

## Ma lecture

1. **Huit territoires cubiques**, un par bout d'axe : arts-tradition, arts-expérimentation, sciences-théorique, sciences-empirique, savoirs-tacite, savoirs-explicite, techniques-manuel, techniques-automatisé.
2. **Les murs sont des portes, façon Pac-Man** : chaque cube a six murs, et chacun donne sur un des six cubes des trois autres pôles (jamais sur son opposé, qui est de l'autre côté du tesseract). En allant tout droit on traverse quatre cubes et on revient.
3. **Un mur porte une primitive, et le franchir est une dérivée** : passer du cube des arts à celui des sciences, c'est franchir le mur « formaliser » dans le sens « diagramme testable » ; dans l'autre sens, « preuve visuelle ».
4. **« Plus le tesseract lui-même »** : le tout, vu comme un seul monde. Je ne sais pas si tu veux dire le volume 4D (un automate à quatre dimensions dont les huit cubes sont la peau) ou seulement l'ensemble des huit.

## Ce que cela demande

- Une géométrie de collage : la couche de voisins au-delà d'un mur vient du cube voisin, tournée comme il faut. Aux arêtes, trois cubes se touchent au lieu de quatre : le réseau y a un défaut, et une cellule y a moins de voisins. C'est la courbure du tesseract, pas une erreur ; il faut dire comment on compte là.
- Le transport de matière à travers les murs doit conserver la masse exactement : il se fait sur le graphe des voisins, pas cube par cube.
- Taille : huit cubes de 64 font autant de voxels qu'un cube de 128.
- Ce qui existe en 0.7 et servira : le moteur unique à populations, et les murs Pac-Man simples (un seul cube qui se referme sur lui-même), qui sont le cas à un territoire.

## Où on en est (0.8)

Construit : les huit territoires, non semblables ; le collage des murs (vérifié voxel par voxel dans les essais : chaque porte marche dans les deux sens, six portes par cube, jamais vers l'opposé, tout droit on revient après quatre cubes) ; la vie de Bays et les créatures de Chan qui ressentent et passent les portes ; la vue dépliée en croix ; les primitives et dérivées sur les murs.

Reste ouvert :

1. **La nature de chaque territoire.** Tu as dit qu'ils ne sont pas semblables ; tu n'as pas dit en quoi. Mon tableau est arbitraire.
2. **« Le tesseract lui-même »** : le volume à quatre dimensions, ou l'ensemble des huit cubes ? Pas de réponse encore ; seule la peau est construite.
3. **Ce que franchir une porte fait.** Aujourd'hui la primitive et la dérivée sont des étiquettes sur le mur : franchir ne change rien à ce qui franchit. Est-ce qu'une dérivée transforme la matière qui passe ?
4. Faire passer les portes aux acides aminés, à la matière conservative et à la chimie (transport exact sur le graphe des voisins).
