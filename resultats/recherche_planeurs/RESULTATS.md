# Recherche guidée de physiques où les corps avancent : résultats

3 décembre 2026, 22 h 30 à 0 h 30. Exploratoire : pas de protocole scellé pour la recherche elle-même ; le contrôle de
ses trouvailles, lui, applique A1 tel qu'il a été scellé pour la chasse (`../chasse_planeurs/PROTOCOLE_A1.md`), avec une
correction faite avant ce contrôle : un corps qui fait le tour du monde par un mur ouvert (« réseau ») n'a pas de centre
et n'est plus suivi (cette correction ne peut que retirer des détections ; elle ne change rien à la chasse, qui en
avait zéro).

**La recherche** (`primordial/cherche_planeurs.py`) : deux fois 90 essais. Un essai : une physique, un cube de 32 aux murs
ouverts, quatre taches de matière au hasard, 600 pas. La première recherche part des neuf mondes, la seconde de
physiques tirées au hasard ; puis un tiers de physiques nouvelles et deux tiers de variations des meilleures.
Seize physiques gardées (`*/meilleurs/`), dont onze où le meilleur corps semblait avancer droit sans perdre sa matière.

**Le contrôle A1** (trois graines, cube de 40, 200 pas puis 1 000 pas) de ces onze physiques :
- 9 sur 11 : aucun corps ne remplit A1, sur aucune graine. Le score d'un seul essai court était trompeur.
- *Essaim › 17 › 21 › 76 › 77* (une variation d'Essaim) : 1 graine sur 3. Un grand corps (rayon 14) avance de 17,6
  cases en 1 000 pas, très droit (0,97), matière stable. Direction sans lien avec la nourriture ou la chaleur : « planeur ».
- *Lagune › 71* (une variation de Lagune) : 1 graine sur 3, deux petits corps (rayon 2,9) avancent de 3,6 et 3,8 cases
  en 1 000 pas, droiture 0,76 et 0,71 : juste au-dessus des seuils, lents (0,4 case par 100 pas).
Détail : `confirmations.jsonl`.

**Ce que cela veut dire.** La physique de l'atelier peut faire avancer un corps droit en gardant sa matière, mais
rarement et pas de façon fiable : une graine sur trois, pour deux physiques sur cent quatre-vingts essais. Rien ici n'est
encore un planeur comparable à ceux de Chan, qui avancent à chaque fois. Pistes : chercher plus longtemps autour des deux
physiques retenues, avec des essais plus longs et plusieurs graines par essai (un score moyen, moins trompeur).
Rien n'est déclaré vivant ni nouveau.
