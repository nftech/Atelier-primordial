# Protocole de recherche n° 4 : CRISPR-Cas9 garde-t-il plus de lignées en vie ?

Écrit **avant** de lancer quoi que ce soit (3 décembre 2026), avant que la clé des codes existe. Demande du
propriétaire : « traite-le comme de la recherche », « double aveugle ». Script : `primordial/etude_crispr.py`.

## Ce que disent les travaux déjà publiés (d'où viennent les prédictions)
- « Tuer le gagnant » (Thingstad ; Maslov et Sneppen 2017) : un agresseur qui frappe surtout le plus abondant
  empêche un seul de tout prendre, et garde plus d'espèces.
- Modèle de coévolution avec CRISPR (Childs et al. 2012) : hôtes et virus se diversifient et coexistent en
  grand nombre. Modèles suivants (Pilosof et al. 2020) : alternances entre contrôle et épidémies.
- Dans le laboratoire, CRISPR (1.5.0, `immunite.py`) frappe au contact, entre voisins ; chaque espèce est à la
  fois agresseur et cible. Ce n'est pas le système des articles : c'est pour ça qu'on mesure.

## La question
Dans les mondes 3D de l'atelier, avec CRISPR-Cas9 tel qu'il est livré (réglages par défaut de la 1.5.0 :
porteurs 1, acquisition 0,01, coupe 0,05, un regard tous les 10 pas, réparations perte 0,4 / ajout 0,3 /
modèle 0,3 ; sans nourriture, la perte est écartée), les **lignées fondatrices** survivent-elles en plus grand
nombre qu'en l'absence de CRISPR ?

## Le plan
- **Physiques** : les 9 mondes retenus (préréglages 1 à 9 de la fenêtre), tels qu'ils sont livrés (murs, taux de
  mutation : 6 avec mutations et murs ouverts, 3 sans mutation et en boîte fermée).
- **2 graines par physique** (tirées d'un générateur de graine 20261203) : **18 paires**.
- Chaque paire : le **même monde au départ** (même physique, même graine), une fois **sans** CRISPR, une fois
  **avec**. Le hasard de CRISPR est à part : les deux mondes sont identiques jusqu'à la première coupe.
- Cube de **40**, **800 pas**. Parts de matière de chaque règle tous les 10 pas ; corps tous les 20 pas
  (`corps.Bodies`, division durable = 200 pas séparées).
- 36 mondes, tous gardés. Aucune exclusion, sauf un monde qui plante (il serait signalé, sa paire avec).

## L'aveugle
- `plan` tire 36 codes au hasard (R00 à R35) et écrit la clé (code → physique, graine, avec ou sans) dans
  `sealed/cle.json`. Son empreinte SHA-256, celle de ce protocole et celle du script sont écrites dans `SCEAU.txt`
  **avant** le premier monde.
- `run` ne dit que les codes. Ce qu'il écrit dans `runs/CODE/` ne nomme jamais la condition. Le relevé de CRISPR
  va à part dans `sealed/`.
- `measure` lit seulement `runs/` et écrit `mesures.json` (une ligne par code) ; son empreinte est notée.
- `unblind` vérifie que la clé n'a pas changé (empreinte), puis seulement assemble les paires et fait les tests.
- Limite honnête : celui qui écrit le script est aussi celui qui analyse. L'aveugle est tenu par l'ordre des
  étapes et les empreintes, pas par deux personnes différentes. Un monde sans mutation et sans CRISPR garde
  exactement 4 règles : un code pourrait se deviner en lisant les fichiers ; on ne les lit pas avant la fin, et
  les mesures sont calculées par le script figé.

## Les mesures (toutes sur la seconde moitié, pas 400 à 800)
- **Critère principal** : le nombre moyen de **lignées fondatrices** (une règle de départ et toute sa
  descendance) qui tiennent au moins 1 % de la matière. Les règles nées d'une réparation « ajout » comptent dans
  la lignée de la règle coupée : CRISPR ne gagne pas en fabriquant des noms.
- **Prédiction** : plus de lignées avec CRISPR (différence avec − sans > 0).
- **Critères secondaires**, avec leur prédiction :
  1. règles à plus de 1 % (plus avec CRISPR) ;
  2. diversité effective (exponentielle de l'entropie des parts ; plus avec CRISPR) ;
  3. **dominance** : la part de la plus grosse lignée (moins avec CRISPR) ;
  4. changements de la règle en tête, regardée tous les 10 pas (plus avec CRISPR) ;
  5. corps en moyenne (pas de prédiction) ;
  6. divisions durables à la fin (pas de prédiction).
- Notés aussi, sans test : divisions confirmées, rejointes, règles apparues, écart de conservation.

## L'analyse
- Pour chaque mesure : la différence avec − sans, paire par paire.
- **Test** : retournement des signes, exact (les 2^18 façons), bilatéral. Seuil 0,05 pour le critère principal.
- Les 6 secondaires : seuil corrigé de Holm. Pour chaque mesure, on donne aussi la moyenne de chaque condition,
  la différence moyenne et médiane, et le nombre de paires où « avec » dépasse « sans ».
- Exploratoire, après l'ouverture, annoncé comme tel : dans les corps qui durent, les partenaires portent-ils
  moins de guides l'un contre l'autre ?

## Ce qui sera dit quoi qu'il arrive
- Le résultat, même nul ou contraire à la prédiction.
- 18 paires, une taille, une durée, des réglages de CRISPR : un résultat ne vaut que pour ces conditions.
- Rien n'est déclaré vivant.
