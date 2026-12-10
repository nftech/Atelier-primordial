# Étude n° 4 : résultats (3 décembre 2026)

Protocole : `PROTOCOLE_RECHERCHE_4.md`, écrit avant tout monde. Clé scellée avant le premier monde (empreinte dans
`SCEAU.txt`), mesures figées avant l'ouverture de la clé (`SCEAU_MESURES.txt`). Protocole, script et clé vérifiés
inchangés au moment de mesurer. 36 mondes sur 36 terminés, aucun exclu, conservation à 1e-13 près dans tous.

## Ce qui a été prédit, et ce qui est arrivé

| Mesure (pas 400 à 800) | Prédiction | Sans CRISPR | Avec CRISPR | Paires ↑ / ↓ | p |
|---|---|---|---|---|---|
| **Lignées fondatrices à plus de 1 % (principal)** | plus | 2,72 | 2,48 | 5 / 12 | 0,24 |
| Règles à plus de 1 % | plus | 7,8 | 10,4 | 14 / 4 | 0,002 * |
| Diversité effective | plus | 5,6 | 9,1 | 16 / 2 | 0,002 * |
| Part de la plus grosse lignée | moins | 0,75 | 0,72 | 10 / 8 | 0,53 |
| Changements de la règle en tête | plus | 1,0 | 1,0 | 9 / 5 | 1,00 |
| Corps en moyenne | — | 5,9 | 5,9 | 8 / 9 | 1,00 |
| Divisions durables à la fin | — | 1,0 | 1,9 | 4 / 1 | 0,19 |

\* reste sous 0,05 après la correction de Holm prévue pour les six secondaires.
Test : retournement des signes, exact, bilatéral, 18 paires. Figure : `figure_etude4.png` (tracée par un script
écrit avant l'ouverture de la clé).

## Ce qu'on peut dire
- **La prédiction principale n'est pas confirmée.** CRISPR, tel qu'il est livré, ne garde pas plus de lignées
  fondatrices en vie. Plutôt un peu moins (12 paires sur 18), sans que ce soit sûr.
- **CRISPR diversifie à l'intérieur des lignées.** Plus de règles qui comptent, une diversité nettement plus haute
  (16 paires sur 18), et deux fois plus de règles apparues (93 → 204 en moyenne). Les mondes avec CRISPR ont plus
  de variantes, mais issues de moins de familles.
- Le « tuer le gagnant » entre lignées des articles n'apparaît pas ici. Ce qui apparaît ressemble plutôt à la
  diversification des souches décrite par Childs et al. (2012), à l'intérieur des familles.

## Exploratoire (annoncé comme tel ; rien de ce qui suit n'est testé)
- **Les réparations** : 22 316 coupes ; moitié « modèle » (11 269 : la cellule coupée prend la règle de celle
  qui coupe, une famille en absorbe une autre), moitié « ajout » (11 047 : une variante nouvelle de la famille
  coupée). Aucune « perte » : sans nourriture dans ces mondes, elle est écartée par construction. Cela suffit à
  expliquer les deux résultats : les « modèles » font disparaître des familles, les « ajouts » multiplient les
  variantes.
- **Qui vise qui** : 62 % des correspondances entre un guide et un gène tombent dans la même famille. À ne pas
  lire comme « viser ses proches » : les gènes d'une famille se ressemblent, un guide pris sur l'un touche les autres.
- **Une piste, non prévue** : dans les trois boîtes fermées sans mutation (Essaim, Bourgeons, Scissions lentes),
  plus de divisions durables avec CRISPR dans 3 paires sur 6 (3 → 9, 4 → 9, 2 → 8), une de moins, deux égales.
  Sur l'ensemble, p = 0,19. C'est une **hypothèse pour une étude n° 5**, à préenregistrer, avec plus de graines.

## Limites
- 18 paires, une taille (40), une durée (800 pas), les réglages par défaut de CRISPR, sans nourriture.
- La mesure « changements de tête » était mal choisie : la règle en tête ne change presque jamais (une fois en
  moyenne), elle ne pouvait rien montrer.
- Celui qui a écrit le script a aussi analysé : l'aveugle tient par l'ordre des étapes et les empreintes.
- Rien n'est déclaré vivant.
