# Résultats mesurés · 0.4

*1er décembre 2026 · Linux, processeur seul. Des comptes et des sommes ; aucune conclusion sur ce qui serait « vivant » ou « intéressant ». Les fichiers bruts sont dans `resultats/`, échecs compris.*

## 1. Bays 5766 dans 128³ rempli de structures

Même terrain (masse 98 145, 243 786 voxels occupés, dont 1 041 de roche pleine), même peuplement (150 planeurs, 25 soupes, 3 236 cellules), 90 pas.

| Comment le vivant rencontre le terrain | Cellules au pas 90 | Dont contre le terrain |
|---|---|---|
| La roche pleine est fermée | 1 293 | 174 |
| La masse compte au contact du vivant | 41 645 | 33 033 |

Sur 80 pas, avec 120 planeurs et 20 soupes : terrain ignoré 1 075 cellules ; roche fermée 1 067 ; masse toujours comptée 80 089 (58 829 contre le terrain).

Ce que ces nombres disent, sans plus :
- **Terrain ignoré ou roche fermée : presque pareil.** Seule la roche de densité ≥ 0,99 ferme un voxel, et il y en a peu ; les coques et plans moins denses sont traversés.
- **Masse toujours comptée : le terrain donne naissance tout seul**, sans aucune cellule au départ, là où la somme de ses densités voisines arrondit à 6.
- **Masse comptée au contact : le terrain seul ne démarre rien**, mais une cellule qui le touche s'y propage, et les structures se couvrent.
- Dans les quatre cas le terrain reste identique : sa masse ne bouge pas.

**4555, soupes seules (64³, 30 soupes)** : 2 547 cellules au départ, 222 au pas 20, 48 au pas 40, 28 au pas 60.

## 2. La base de Chan (Lenia publié)

Mon pas de calcul est comparé, dans les essais, à une seconde écriture de la formule publiée (noyau centré, FFT complète) : écart ≤ 1e-12. **Je n'ai pas exécuté le programme de Chan lui-même** : la comparaison directe a été bloquée ici (exécuter du code téléchargé), et je ne l'ai pas contournée.

- **2D, 548 créatures, 300 pas, chacune seule** : 544 encore présentes, 4 vides. Parmi les 528 de rayon ≥ 8 : 259 ont déplacé leur centre de masse d'au moins un rayon ; 459 gardent leur masse à 5 % près. Orbium : masse 77 → 74, environ 0,6 voxel par pas.
- **3D, 36 créatures, 80 pas** : 34 présentes, 2 vides. La plupart ne se déplacent pas (sphères, polyèdres qui tournent sur place) ; Diguttome saliens avance de 3 voxels. Quatre changent de masse de plus de 5 %.
- **Les membranes (Stylomembranome, Planomembranome) sont des plans** : elles ne tiennent que dans un monde de leur propre taille (64), où elles se rejoignent d'un bord à l'autre ; posées dans un monde plus grand elles disparaissent en 16 à 33 pas. Leur « trajet » mesuré n'a pas de sens (le centre d'un plan qui fait le tour du monde n'est pas défini).
- Lenia ne conserve pas la masse : elle varie à chaque pas, même quand la créature tient.

## 3. Recherche de formes qui se déplacent, moteurs conservatifs

240 essais tirés à l'avance (graine fixée), 24³, 120 pas, graine à deux lobes inégaux (les graines de l'atelier sont symétriques : leur centre ne peut pas bouger).

| Moteur | Essais | Trajet médian | Trajet maximal | ≥ 2 voxels |
|---|---|---|---|---|
| Flow-Lenia adapté | 120 | 0,02 | 1,62 | 0 |
| Transport par faces | 120 | 0,05 | 1,29 | 0 |

**Aucune forme mobile trouvée.** Les plus grands trajets sont des masses qui se concentrent (pic multiplié par 4 à 8), pas des formes qui avancent. Ce que la recherche ne dit pas : qu'il n'en existe pas. Elle n'a exploré que quatre paramètres, une famille de graines, un petit volume ; et notre version n'a pas les paramètres locaux qui voyagent avec la matière, que les auteurs de Flow-Lenia tiennent pour essentiels.

## 4. Ce qui reste à ta décision

1. **Ce que la densité du terrain fait à la règle** : la compter comme des voisins (ce que j'ai montré) n'est qu'une convention possible ; elle peut aussi déplacer les seuils de naissance et de survie, ou freiner.
2. **Détruire, transformer** : aujourd'hui rien n'entame le terrain. Décidé le 1er décembre : ce qui est détruit devient matière ou chaleur. Reste ouvert : ce qui détruit.
3. **État de la matière et propriétés atomiques** : le catalogue atomique existe à part (`chemistry.py`) et n'est branché sur rien. Quelles propriétés portent une coque, un plan, un point chaud ?
