# Protocole scellé : le banc de Petri des corps qui ont bougé (4 décembre 2026)

Demande du propriétaire : « Cet objet qui bouge en boîte de Petri, avec et sans partenaire et ressources, ainsi que
toutes les autres. Toujours 3D. » Écrit et scellé avant de couper les corps et de les faire tourner.

## Les corps (corps.json)
Les 12 corps qui ont bougé jusqu'ici : 6 de Lagune › 49 (réplication), 1 de la première réplication (Lagune,
graine 6), 3 de la première recherche (Essaim › … › 77 ; Lagune › 71, deux corps), 2 de la recherche relative en
cours (essais 3 et 4 : « Lagune », qui va contre la dérive, et « Essaim »). Pour ces deux derniers, celui des deux
mondes de l'essai qui contient le corps est retrouvé en rejouant les deux et en comparant le trajet.
Chaque monde est rejoué jusqu'au début de la fenêtre où le corps bougeait ; le corps y est coupé avec son liseré
(boite.cut_out) et posé seul au milieu d'une boîte fermée en 3D, juste assez grande (boite.side_for).

## Conditions (2 × 2)
- Partenaires : « avec » (toutes les règles que porte sa matière) ou « sans » (sa règle principale seule).
- Ressources : « sans » (la matière seule) ou « riche » (échanges, nourriture partout).
1 020 pas, un regard tous les 20 pas, murs fermés.

## Critère
- **Il bouge seul** si A1 tient dans la boîte (sur 1 000 pas : au moins un rayon, droiture >= 0,7, matière à 20 %
  près). Dans une boîte vide il n'y a pas de reste de la matière : le témoin de dérive n'a plus lieu d'être.
- Question principale : combien des 12 corps bougent seuls dans la condition « avec partenaires, sans ressources ».
- Les trois autres conditions disent ce qui l'aide ou l'en empêche. On note aussi le meilleur trajet même sous A1,
  le nombre de corps à la fin et la matière (avec « riche », un corps qui mange grossit et peut sortir des 20 %).
- C'est un banc descriptif : pas de test statistique. Si aucun ne bouge seul, le mouvement vu dans les mondes venait
  du reste de la matière ; si certains bougent seuls, ils seront candidats à une réplication en boîte.

## Double aveugle (PC du propriétaire)
Les 48 passages reçoivent un code au hasard (graine 20261204). Le programme lit le plan, fait tourner chaque code sans
dire ce qu'il est, et écrit un résultat par code. La clé (code -> corps, condition) reste ici ; son SHA-256 est
scellé à côté de ce texte avant tout passage. Le dépouillement se fait à la réception des résultats.

Rien n'est déclaré vivant.
