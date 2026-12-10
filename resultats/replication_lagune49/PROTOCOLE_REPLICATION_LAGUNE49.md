# Protocole scellé : réplication de « Planeur ? 1 (Lagune › 49) » (4 décembre 2026)

Écrit et scellé (SHA-256) avant toute mesure A1 de ce candidat.

## Le candidat
Trouvé sur le PC du propriétaire : recherche de 60 essais, graine 361520, score 2,29 (4,23 rayons pour 1 000 pas,
droiture 0,85, matière stable).
Reconstruit ici sans son fichier. Toutes les physiques ont 9 noyaux, donc chaque essai consomme autant de tirages,
quel que soit son parent. Le rejeu des tirages de la graine 361520 redonne exactement l'essai 49 de la recherche
refaite ici. Avec Lagune comme parent, il redonne l'essai du propriétaire : score 2,293, 4,23 rayons, droiture 0,846.
Fichier : `candidat_lagune_49.json`, SHA-256 c25392b9eb2e287eaa860be4bc6e45af33a47f155179ae96419bf453d244206f.

Note de reproductibilité : la recherche refaite ici a suivi celle du PC jusqu'à l'essai 31. À l'essai 32, la même
physique a donné une droiture de 0,675 ici contre 0,72 sur le PC (petits écarts de calcul entre machines). Elle est
passée sous le seuil de 0,7, son score a changé, et la suite des parents a divergé.

## Critère (identique à PROTOCOLE_REPLICATION.md, SHA-256 12084cec6dc671cb…)
- Mondes de la recherche (cherche_planeurs.world) : cube de 40, murs ouverts, quatre taches de matière au hasard ;
  rien ne pousse. 200 pas, puis 1 000 pas, un regard tous les 20 pas. SciPy coupé, comme sur le PC du propriétaire.
- Un corps compte s'il remplit A1 (planeurs.py) et si, sur sa fenêtre, le centre de toute la matière du monde a
  bougé de moins du tiers de son propre trajet (témoin de dérive).
- Graines 7919 k + 1 pour k = 3 à 12. **Le candidat se réplique si au moins 5 graines sur 10 ont un corps qui
  compte** ; sinon il ne se réplique pas.
- À part, et sans entrer dans le verdict : les graines k = 0, 1, 2 de « Vérifier A1 » (A1 seul, comme la fenêtre),
  avec la dérive notée.

Rien n'est déclaré vivant ni nouveau ; voir LITTERATURE.md dans replication_planeurs.
