# Étude n° 5 : résultats (3 décembre 2026)

Réplication de l'étude n° 4 sur des graines nouvelles, et test de sa piste. Protocole :
`PROTOCOLE_RECHERCHE_5.md`, écrit avant de tirer les graines. Clé scellée avant le premier monde (`SCEAU.txt`) ;
protocole, scripts et clé vérifiés inchangés au moment de mesurer ; mesures figées avant l'ouverture
(`SCEAU_MESURES.txt`). 60 mondes sur 60 terminés, aucun exclu.

Avant ce protocole, l'étude n° 4 avait été vérifiée : mesures recomptées avec un code écrit à neuf (mêmes
nombres), deux autres tests statistiques (mêmes conclusions), trois mondes rejoués (identiques).

## Les deux tests qui décident

| Test | Prédiction | Sans CRISPR | Avec CRISPR | Paires ↑ / ↓ / = | p | p corrigé (Holm) |
|---|---|---|---|---|---|---|
| **C1** Diversité effective, 18 paires, toutes physiques | plus | 6,3 | 10,6 | 16 / 2 / 0 | 0,0003 | **0,0005** |
| **C2** Divisions durables, 18 paires, boîtes fermées | plus | 3,9 | 3,5 | 5 / 10 / 3 | 0,79 | **0,79** |

- **C1 : réplication réussie.** Avec CRISPR, la diversité monte, comme dans l'étude n° 4.
- **C2 : piste non confirmée.** Dans les boîtes fermées, CRISPR ne donne pas plus de divisions durables ;
  plutôt moins (10 paires sur 18). Ce que l'étude n° 4 avait vu dans 3 paires était le hasard.

## Secondaires (rapportées, sans décider)

| Mesure (groupe A, 18 paires) | Sans | Avec | ↑ / ↓ / = | p |
|---|---|---|---|---|
| Règles à plus de 1 % | 8,3 | 10,9 | 15 / 3 / 0 | 0,0002 |
| Lignées fondatrices à plus de 1 % | 2,79 | 2,33 | 3 / 11 / 4 | 0,002 |
| Part de la plus grosse lignée | 0,74 | 0,80 | 12 / 6 / 0 | 0,25 |
| Corps en moyenne | 7,4 | 5,8 | 6 / 12 / 0 | 0,24 |

Groupe B : divisions confirmées 9,5 → 8,6 (p = 0,69), rejointes 5,6 → 4,5 (p = 0,17).

## Ce que disent les deux études ensemble
- **Avec cette règle CRISPR, il y a plus de variantes, issues de moins de familles.** La hausse de la diversité
  est vue deux fois, sur des graines différentes (p = 0,002 puis 0,0005 corrigé). La baisse du nombre de familles,
  vue mais incertaine dans l'étude n° 4 (p = 0,24), est nette ici (p = 0,002, mesure secondaire).
- Le mécanisme vu dans l'étude n° 4 l'explique : la moitié des coupes donne la cellule à l'espèce qui coupe (une
  famille en absorbe une autre), l'autre moitié crée une variante de la famille coupée.
- **CRISPR n'aide pas les corps à se diviser durablement.** La piste est écartée.
- C'est le contraire du « tuer le gagnant » des articles sur les bactéries et leurs virus : ici, la règle fait
  gagner des familles et les diversifie de l'intérieur. Ce n'est pas une contradiction de ces travaux : ce n'est
  pas le même système (ici, chaque espèce attaque et est attaquée, et une coupe peut transmettre sa règle).

## Limites
- Les deux études partagent tout sauf les graines : une même erreur de conception toucherait les deux.
- Une taille (40), une durée (800 pas), les taux par défaut de CRISPR, sans nourriture (donc sans réparation
  « perte »).
- Celui qui écrit les scripts analyse aussi : l'aveugle tient par l'ordre des étapes et les empreintes.
- Rien n'est déclaré vivant.
