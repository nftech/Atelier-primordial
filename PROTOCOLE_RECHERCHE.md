# Protocole de la recherche · écrit avant de lancer, le 1er décembre 2026 à 23 h

*Les mesures et leurs seuils sont fixés ici avant de regarder un seul résultat. Tous les essais sont gardés, ceux qui ne donnent rien aussi. Les seuils sont des conventions : ils disent ce que je compte, pas ce qui est « vivant » ou « intéressant ».*

## Le système

Flow-Lenia avec paramètres portés par la matière, d'après Plantec et coll. et leur programme de référence (github.com/erwanplantec/FlowLenia, commit dce428c, lu et non exécuté ; réécrit en NumPy dans `primordial/flowlenia.py`). Un canal, 10 noyaux par monde, pas de temps 0,2, largeur de dépôt 0,65, mélange des paramètres par tirage au sort proportionnel à la masse entrante, monde 64 × 64 à murs Pac-Man.

Écarts déclarés par rapport à la référence : monde de 64 au lieu de 128 ; rayon de base R tiré entre 2 et 17 au lieu de 2 et 25, pour qu'un noyau ne dépasse pas la moitié du monde ; gradient de Sobel refermé sur lui-même aux bords.

## Les tirages

Paramètres des noyaux tirés uniformément dans les plages de la référence (r 0,2–1 ; m 0,05–0,5 ; s 0,001–0,18 ; a 0–1 ; b 0,001–1 ; w 0,01–0,5). Graine du générateur notée pour chaque monde : un monde se rejoue à l'identique.

- **Phase A, une sorte** : 768 mondes. Un carré de 20 × 20 de matière tirée au hasard, un seul jeu de poids. 400 pas.
- **Phase B, trois sortes** : 384 mondes. Trois carrés de 14 × 14, chacun avec ses propres poids, mêmes noyaux. 400 pas.
- **Phase C, mutations** : 128 mondes. Comme B, plus une mutation locale (carré de 10, tirage normal) avec une chance de 0,1 par pas. 600 pas.

Les trois nombres de mondes ont été divisés par deux à 23 h 05, avant tout lancement, pour tenir sur les deux cœurs disponibles ici.

## Les mesures, à la fin de chaque monde

| Nom | Définition | Seuil pour compter « oui » |
|---|---|---|
| **tient** | part du monde où la matière dépasse 0,05 | entre 0,2 % et 30 % : ni disparue en brume, ni étalée partout |
| **bouge** | trajet du centre de masse (sur le tore) entre le pas T/2 et le pas T | au moins 8 cases, et « tient » |
| **actif** | variation moyenne par pas, rapportée à la masse, sur les 20 derniers pas | au moins 0,002 par pas, et « tient » : pas figé |
| **cohabitent** (B, C) | sortes qui gardent chacune au moins 10 % de la masse | au moins 2 sortes sur 3 |
| **se diversifie** (C) | variantes de paramètres distinctes portant chacune au moins 2 % de la masse | au moins 5 |

La masse totale doit être conservée à 1e-6 près en relatif ; un monde qui ne la conserve pas est compté comme une erreur du programme, pas comme un résultat.

## Ce que cette recherche ne dira pas

Elle ne dit pas qu'une forme est vivante, ni qu'elle se reproduit. « Bouge » mesure un centre de masse, pas une créature. Un monde qui passe les seuils est un candidat à regarder, rien de plus.
