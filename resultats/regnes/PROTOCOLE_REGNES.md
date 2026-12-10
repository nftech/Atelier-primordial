# Écosystèmes à règnes permis : protocole écrit avant de lancer

3 décembre 2026, 23 h. Écrit avant toute simulation de cette comparaison. Question du propriétaire : « des écosystèmes
où seuls certains règnes sont permis : qu'est-ce qui change ? »

**Règnes** (`primordial/regnes.py`) : plante (chlorophylle ≥ 0,5), champignon (trait champignon ≥ 0,5), mangeur (ni l'un
ni l'autre). Sept ensembles : P, C, M, P+C, P+M, C+M, P+C+M.

**Mondes** : chacun des neuf mondes retenus, 2 graines (1 et 2), cube de 32, 1 200 pas ; dans chaque monde, les sept
ensembles avec la même physique et la même graine. Lumière par toute la face du haut, champignons, échanges, terrain
de l'atelier ; pas de gravité, de moteur, d'ébullition ni de CRISPR. 18 mondes × 7 ensembles = 126 essais.

**Mesures au pas 1 200** : part de la matière vivante (dans les corps) dans le total ; nourriture et chaleur libres ;
lumière entrée ; corps, divisions, divisions durables, fusions ; règles à plus de 1 % ; corps qui remplissent A1.

**Hypothèses**, unité = un monde (physique × graine), test exact des signes (sign-flip) sur les 18 différences :
- **R1** : la matière vivante est plus grande quand les plantes sont permises (moyenne des quatre ensembles avec P,
  moins moyenne des trois sans P). Seuil : p < 0,05.
- **R2 (témoin de mécanisme)** : la nourriture libre est plus faible quand les champignons sont permis (moyenne des
  ensembles avec C moins moyenne de ceux sans C), parce qu'ils prennent la matière qui se défait avant qu'elle ne
  devienne nourriture. Seuil : p < 0,05. Si R2 échoue, le mécanisme des champignons est à revoir avant d'interpréter
  le reste.
- Tout le reste est décrit, sans test : ce sont des pistes.
Rien n'est déclaré vivant.
