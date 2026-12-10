# Chasse aux planeurs (A1) : résultats

3 décembre 2026, 22 h 30. Protocole écrit et scellé avant de lancer (`PROTOCOLE_A1.md`, SHA-256 ccb79f81…, vérifié).

**Témoin positif : réussi.** Parmi les 27 créatures 3D de Chan qui tiennent dans un cube de 80 (200 pas d'échauffement,
puis 1 000 pas), le détecteur voit Diguttome tardus (1,25 rayon, droiture 0,77) et Triguttome labens (2,54 rayons,
droiture 0,87). Il ne voit aucune des créatures qui restaient sur place. Il manque Diguttome saliens : 3,4 rayons,
mais en zigzag (droiture 0,67, pour un seuil de 0,7). Les membranes de Chan bougent beaucoup sans aller droit : non
comptées, comme prévu. Détail : `temoin_chan_1000_pas.json`.

**Les neuf mondes, 3 graines chacun, cube de 40, 1 200 pas : aucun corps ne remplit A1 (0 sur 27 mondes).**
Le meilleur corps de chaque monde parcourt de 0,5 à 5,8 rayons pour 1 000 pas, mais jamais assez droit (droiture au
mieux 0,60) et jamais avec une matière stable à 20 % près. Dans ces mondes, les corps bougent en échangeant de la
matière : ils se déforment, fusionnent et se séparent, plutôt qu'ils ne glissent. Détail : `chasse_27_mondes.jsonl`.

**Ce que cela veut dire.** Nos neuf mondes ont été choisis pour leurs divisions, jamais pour le mouvement, et ils
n'ont pas de planeurs au sens de Chan. Ce n'est pas une preuve que la physique de l'atelier ne peut pas en faire :
c'est la question de la recherche guidée qui suit (`primordial/cherche_planeurs.py`).
