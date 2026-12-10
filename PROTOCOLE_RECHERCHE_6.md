# Protocole de recherche n° 6 : CRISPR contre un témoin qui fait naître autant de nouvelles règles, et CRISPR sans naissances

Écrit **avant** de tirer les graines (5 décembre 2026). Demande du propriétaire, après la prépublication
(doi:10.5281/zenodo.24850515) : « Go », pour le test qu'un relecteur demanderait d'abord. Revu avant tout sceau, à
la demande du propriétaire (« tous les rôles de CRISPR ne sont peut-être pas compris ») : un quatrième bras,
CRISPR sans ajout, sépare les naissances du reste.
Scripts : `primordial/etude_crispr6.py` (plan, passages, analyse) et `primordial/temoin_ajouts.py` (le témoin). Les
mesures sont celles des études n° 4 et 5 (`primordial/etude_crispr.py`, fonction `measures`, inchangée).
Les mondes tournent **sur le PC du propriétaire**, pas chez Claude.

## La question
Les études n° 4 et 5 ont trouvé, avec CRISPR, une diversité effective des règles plus haute (5,6 → 9,1 ; puis 6,3 →
10,6). Mais quand une coupe est réparée par un **ajout**, CRISPR fait naître une nouvelle règle, par construction. La
hausse de diversité pourrait donc venir seulement de ces règles en plus, et pas de ce que fait CRISPR (des coupes
guidées, et des cellules qui passent à la règle de celle qui coupe).

**Est-ce que CRISPR monte la diversité au-delà de ce que font autant de nouvelles règles, nées au même moment, au
même endroit, de la même façon ? Et est-ce qu'il la monte encore quand il ne fait naître aucune règle ?**

Dans ce modèle, CRISPR joue plusieurs rôles : la mémoire (un porteur garde 20 lettres de l'espèce qu'il touche), la
défense ciblée (il ne coupe que ce qu'il a rencontré), la naissance (réparation « ajout » : une nouvelle espèce qui
échappe au guide), la conquête (réparation « modèle » : les cases coupées prennent la règle de celle qui coupe),
l'héritage (les mutants gardent les guides de leur parent). La mort (réparation « perte ») n'existe que dans un monde
avec nourriture : elle est absente ici, comme dans les études n° 4 et 5.

## Le témoin (le bras T)
Pour chaque monde avec CRISPR, on note chaque réparation par ajout : le pas, et le nombre de cases. Le monde témoin
repart du même départ, **sans CRISPR**, et refait au même pas le même nombre d'ajouts, avec le même nombre de cases :
- une paire de règles qui se touchent (au moins 4 faces, comme CRISPR) est tirée au hasard parmi toutes ;
- les cases de la règle touchée qui touchent l'autre sont prises au hasard, autant que dans le monde CRISPR (toutes
  s'il y en a moins ; le manque est compté) ;
- une lettre est ajoutée au gène de la règle touchée, à une place où Cas9 pourrait couper (une copie de la lettre
  d'avant, comme la réparation de CRISPR). Le gène relu est une nouvelle règle dont le parent est la règle touchée ;
  la même lettre ajoutée au même gène redonne la même règle.
- La matière ne bouge pas : seules les cases changent de règle. Rien n'est créé ni perdu.

Ce que le témoin n'a pas : la mémoire et la défense ciblée (il ne vise personne en particulier), et la conquête
(réparations « modèle »). Les réparations « modèle » font baisser le nombre de règles : si CRISPR fait quand même
mieux que le témoin, c'est malgré elles.

## CRISPR sans ajout (le bras M)
Le même CRISPR, aux mêmes taux, mais la part des réparations « ajout » est mise à zéro. Sans nourriture, toutes les
réparations deviennent donc des conquêtes (« modèle »), et CRISPR ne fait naître aucune règle. Il garde la mémoire,
la défense ciblée, la conquête et l'héritage. Comme il coupe au même rythme, il fait environ deux fois plus de
conquêtes que le bras C : c'est voulu, et ce sera dit.

## Le plan
- Mêmes mondes que les études n° 4 et 5 : cube de 40, 800 pas, réglages livrés, CRISPR aux taux par défaut, sans
  nourriture (donc pas de réparation « perte »).
- Les 9 physiques retenues × 2 **nouvelles** graines = 18 départs ; chaque départ est joué quatre fois :
  **S** (sans CRISPR), **C** (avec CRISPR), **M** (CRISPR sans ajout), **T** (le témoin). Donc 72 mondes.
- Graines tirées d'un générateur de graine 20261207. Le plan vérifie qu'aucune graine n'a servi aux études n° 4 et 5.
- Aucune exclusion, sauf un monde qui plante : il serait signalé, et son départ retiré de l'analyse.

## L'aveugle
- Codes tirés au hasard (X00 à X71), clé dans `sealed/cle.json`. Les fichiers de `runs/` ne disent jamais la
  condition.
- Ordre des passages : d'abord tous les S, C et M (par code), puis tous les T, car un témoin a besoin du relevé de
  son monde C. Ce relevé reste dans `sealed/`. La console n'écrit que « monde k sur 72 », jamais le code, pour que
  l'ordre ne trahisse pas les conditions.
- `SCEAU.txt` est écrit **avant le premier monde** : empreintes SHA-256 de ce protocole, des scripts et de la clé.
  Les passages refusent de démarrer sans lui.
- Mesures calculées par le script depuis `runs/` seulement, figées dans `mesures.json`, empreinte notée dans
  `SCEAU_MESURES.txt`, **avant** d'ouvrir la clé ; à l'ouverture, la clé et les mesures sont vérifiées par leurs
  empreintes. Tout se fait d'un seul double-clic (`ETUDE_6.cmd`), sans main humaine entre les mesures et la clé.

## Les trois tests qui décident (confirmatoires)
Mesure : diversité effective des règles, du pas 400 au pas 800 (la même que dans les études n° 4 et 5).
- **C1** : C − S. Prédiction : plus haute avec CRISPR (troisième réplication).
- **C2** : C − T. Prédiction : plus haute avec CRISPR qu'avec le témoin.
- **C3** : M − S. Pas de sens prédit : si la diversité vient des naissances, M ne fait pas mieux que S (les
  conquêtes pourraient même la baisser) ; si elle vient de la défense ciblée ou de la conquête, M fait mieux.
- Test exact par retournement des signes, bilatéral, 18 départs chacun ; p corrigés de Holm sur les trois tests.
- C1 et C2 sont **tenus** si leur p corrigé est sous 0,05 et que la différence moyenne va dans le sens prédit. C3
  est dit **à la hausse** ou **à la baisse** si son p corrigé est sous 0,05, selon le signe de la différence.

## Ce qu'on dira, écrit d'avance
- **C1 non tenu** : l'effet n'est pas répliqué une troisième fois. On le dira tel quel ; C2 et C3 seront rapportés
  sans être interprétés.
- **C1 tenu**, alors selon C2 et C3 :
  - **C2 tenu, C3 à la hausse** : CRISPR monte la diversité au-delà des règles qu'il fait naître, et même sans en
    faire naître aucune. L'effet tient à la défense ciblée ou à la conquête, pas au nombre de règles nouvelles.
  - **C2 tenu, C3 pas à la hausse** : CRISPR fait mieux que des naissances au hasard, mais pas sans naissances.
    Ce qui compte, c'est la combinaison : des naissances là où CRISPR coupe, des espèces qui échappent au guide.
  - **C2 non tenu, C3 à la hausse** : les naissances suffisent à expliquer le niveau de C, mais CRISPR sans
    naissances monte aussi la diversité : deux chemins mènent au même effet.
  - **C2 non tenu, C3 pas à la hausse** : l'effet de CRISPR s'explique, au moins en grande partie, par les nouvelles
    règles qu'il fait naître. On le dira tel quel, et l'article sera corrigé dans ce sens.

## Contrôle des bras (rapporté, ne décide rien)
- Ajouts prévus et faits, cases prévues et faites, nouvelles règles nées, dans C et dans T. Si le témoin a fait moins
  de 90 % des cases prévues, on le dira, départ par départ.
- Dans M : le nombre de coupes et de conquêtes, et zéro ajout (sinon le bras est faux, et on le dira).

## Secondaires (rapportées avec leur p, sans décider)
- Diversité T − S : est-ce que les nouvelles règles seules montent la diversité ?
- Diversité C − M : ce que les naissances ajoutent à CRISPR.
- Règles à plus de 1 % (C − T, M − S) ; lignées fondatrices à plus de 1 % (C − T, M − S) ; part de la plus grosse
  lignée (C − T, M − S).

## Ce qui sera dit quoi qu'il arrive
- Les deux résultats, même s'ils contredisent les études n° 4 et 5 ou l'article.
- Que la défense ciblée et la conquête restent liées dans le bras M : si C3 est à la hausse, on ne saura pas
  laquelle des deux compte. Ce serait la question de l'étude suivante (par exemple, des coupes qui ne changent pas la
  règle). Les rôles de CRISPR que ce modèle ne copie pas (la mort sans nourriture, la régulation, les anti-CRISPR)
  ne sont pas testés ici.
- Une taille, une durée, des réglages ; rien n'est déclaré vivant.
