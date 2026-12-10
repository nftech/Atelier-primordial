# Écosystèmes à règnes permis : résultats

4 décembre 2026, 1 h 30. Protocole écrit et scellé avant de lancer (`PROTOCOLE_REGNES.md`, SHA-256 120abfcd…, vérifié).
18 mondes (les neuf mondes retenus × 2 graines) × 7 ensembles de règnes, cube de 32, 1 200 pas. Rien n'est créé ni perdu
(écart au plus 1,5e-13). Détail : `comparaison_18_mondes.jsonl`, `analyse.txt`.

**R1 — plus de matière vivante quand les plantes sont permises : non soutenue.** Différence moyenne +0,0025 ; positive
dans 8 mondes sur 18 ; p = 0,88.

**R2 — témoin de mécanisme : moins de nourriture libre quand les champignons sont permis : soutenue.** Différence
moyenne −0,033 ; négative dans 12 mondes sur 18 ; p = 0,013. Les champignons font ce pour quoi ils sont écrits : ils
prennent la matière qui se défait avant qu'elle ne devienne nourriture.

**Pourquoi les plantes ne changent presque rien (explication, pas un résultat testé).** La lumière qui entre est la
même dans tous les ensembles (environ 0,80 de la matière de départ en 1 200 pas). Une case sans chlorophylle change la
lumière en chaleur, et dans ce monde la chaleur refroidit en nourriture : toute la lumière finit en nourriture, avec ou
sans plantes. La chlorophylle change seulement la vitesse. Pour que les plantes comptent, il faudrait que la chaleur
ne devienne pas toute nourriture (refroidir plus lentement, ou une chaleur qui se perd).

**Pistes, sans test** (moyennes sur les 18 mondes) :
- Un seul règne : matière vivante 0,83 (plantes seules, mangeurs seuls) à 0,87 (champignons seuls). Deux ou trois
  règnes : 0,87 à 0,89. Les mélanges semblent tenir plus de matière.
- Divisions durables : 1,56 par monde avec les trois règnes, 0,61 à 1,06 pour les autres ensembles ; les plantes seules
  en ont le moins (0,78).
- Aucun planeur dans aucun ensemble.
Ces pistes demandent leur propre protocole avant d'être dites. Rien n'est déclaré vivant.
