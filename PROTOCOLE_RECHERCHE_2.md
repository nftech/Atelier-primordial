# Protocole de recherche n° 2 : suivre le papier

Écrit **avant** de lancer quoi que ce soit. Remplace le protocole n° 1 (tirages au hasard, un canal,
ancienne règle de mélange), arrêté à la demande du propriétaire après 64 mondes non analysés
(gardés dans `search/A0.jsonl`, `A1.jsonl`).

Source : Michel, Cvjetko, Hamon, Oudeyer, Moulin-Frier, *Exploring Flow-Lenia Universes with a
Curiosity-driven AI Scientist*, arXiv 2505.15998v4. Leur programme n'était pas lisible d'ici :
le moteur (`primordial/univers.py`) est écrit d'après leurs équations 1 à 12.

## Ce qui est repris du papier
- 3 canaux, 9 noyaux, règle de négociation (β = 100), mutations locales des règles.
- Recherche guidée (IMGEP) : d'abord des tirages au hasard, puis à chaque essai on tire un but dans
  l'espace des mesures, on prend l'essai passé le plus proche, on perturbe ses réglages (bruit gaussien).
- Mesures : activité évolutive non neutre, taille du film MP4, entropie de la matière à deux échelles.
- Puis on rejoue les mondes les plus variés en grand, en répétant le même départ côte à côte.

## Ce qui diffère, faute de moyens (2 cœurs)
| | Papier | Ici |
|---|---|---|
| Monde de recherche | 256 × 256, 10 000 pas | 64 × 64, 500 pas |
| Nombre d'essais | environ 12 000 | 384 (96 au hasard, puis 288 guidés) |
| Monde final | jusqu'à 1 536 × 1 536, 320 000 pas | 256 × 256, 3 000 pas |

500 pas sont très courts : l'activité évolutive mesurée ici est celle du tout début d'un monde.

## Mes choix là où le papier se tait (PROPOSITIONS, pas des décisions)
- Départ : 4 carrés de matière au hasard, une règle chacun.
- Seules les cases qui envoient de la matière peuvent transmettre leur règle.
- Mutation : carré de 12 cases, bruit 0,15 ; fréquence cherchée entre 0 et 0,05 par pas.
- Force de diffusion θ cherchée entre 1 et 3.
- Perturbation des réglages : bruit de 10 % de l'étendue ; canaux d'un noyau retirés 1 fois sur 10.
- Échantillonnage de l'activité et du film : tous les 10 pas.
- Entropies : grilles 4 × 4 et 32 × 32, divisées par leur maximum.
- But tiré uniformément dans la boîte des mesures déjà atteintes, élargie de 10 %.

## Choix des mondes rejoués en grand
1. Écarter les mondes où la matière est étalée partout (entropie fine > 0,97) ou tassée en un bloc
   (entropie fine < 0,35).
2. Parmi le reste, 6 mondes par échantillonnage « au plus loin » dans l'espace des mesures.
3. Je regarde ensuite la planche de tous les essais. Si j'en ajoute un à l'œil, je le dis.

Tous les essais sont gardés, y compris les ratés. Rien n'est déclaré vivant.
