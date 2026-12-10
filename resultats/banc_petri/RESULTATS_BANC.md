# Résultats du banc de Petri (4 décembre 2026)

Protocole : PROTOCOLE_BANC.md (SHA-256 347287dd…), scellé avant les coupes ; errata : ERRATA_BANC.md. Données :
passages/ (un fichier par corps et condition), boites/ (les corps coupés). Ces deux dossiers et les clés restent ici
tant que le double aveugle du PC n'est pas levé.

**Aucun des 12 corps ne bouge seul en boîte : 0 passage sur 48 ne remplit A1.**

Meilleur trajet en 1 000 pas (rayons / droiture), corps à la fin :

| Corps | Boîte | Règles | Avec part., sans ress. | Sans part., sans ress. | Avec part., riche | Sans part., riche |
|---|---|---|---|---|---|---|
| lagune_t3 (contre la dérive) | 24 | 1 | 0,26 / 0,44 | 0,26 / 0,44 | 0,06 / 0,35 | 0,06 / 0,35 |
| essaim_t4 (gros morceau) | 64 | 2 | 2,33 / 0,57, 6 corps | 3,63 / 0,63, 2 corps | 0,19 / 0,22 | 0,06 / 0,31 |
| essaim_77 (gros morceau) | 64 | 3 | 0,50 / 0,84 | 0,30 / 0,60 | 3,21 / 0,77, 4 corps | 0,15 / 0,47 |
| lagune71_a | 24 | 1 | 0,05 / 0,93 | 0,05 / 0,93 | 0,05 / 0,18 | 0,05 / 0,18 |
| lagune71_b | 32 | 1 | 0,20 / 0,62 | 0,20 / 0,62 | 0,04 / 0,23 | 0,04 / 0,23 |
| lagune_rep6 | 24 | 2 | 0,42 / 0,59 | 0,16 / 0,72 | 0,04 / 0,08 | 0,04 / 0,11 |
| l49_k4_2 | 24 | 3 | 0,20 / 0,21 | 0,20 / 0,68 | 0,06 / 0,14 | 0,03 / 0,08 |
| l49_k5_2 | 24 | 2 | 0,16 / 0,22 | 0,03 / 1,00 | 0,03 / 0,07 | 0,03 / 0,07 |
| l49_k11_2 | 24 | 3 | 0,23 / 0,28 | 0,17 / 1,00 | 0,04 / 0,10 | 0,01 / 0,04 |
| l49_k11_15 | 24 | 2 | 0,34 / 0,58 | 0,34 / 0,64 | 0,06 / 0,18 | 0,06 / 0,24 |
| l49_k12_14 | 24 | 1 | 0,14 / 0,85 | 0,14 / 0,85 | 0,04 / 0,15 | 0,04 / 0,15 |
| l49_k12_26 | 24 | 2 | 0,24 / 0,52 | 0,24 / 0,52 | 0,04 / 0,23 | 0,04 / 0,24 |

## Lecture
- Les 10 petits corps restent presque sur place, seuls : 0,03 à 0,42 rayon en 1 000 pas, alors qu'ils faisaient 1 à 4
  rayons dans leurs mondes. Leur mouvement venait du reste de la matière autour d'eux.
- Les deux gros morceaux (coupés tôt, 8 496 et 11 615 cases) se cassent en 2 à 6 corps, et des morceaux partent
  jusqu'à 3,6 rayons, mais pas droit (droiture 0,57 à 0,77, sans matière stable) : un éclatement, pas un planeur.
- Avec de la nourriture partout, presque tout s'arrête (0,01 à 0,06 rayon), sauf essaim_77 qui se casse en 4.
- Sans partenaires, rien ne change de façon nette.
- Limites : coupés au début de leur fenêtre, avec leur liseré seulement ; boîtes fermées juste assez grandes ; pas
  de témoin positif (aucun corps connu pour bouger seul en boîte dans ce moteur).

Rien n'est déclaré vivant.
