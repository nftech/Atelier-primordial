# Protocole de recherche n° 5 : réplication de l'étude n° 4, et test de sa piste

Écrit **avant** de tirer les graines (3 décembre 2026). Demande du propriétaire : « il faut vérifier nos
résultats ». Script : `primordial/etude_crispr5.py` (le plan et l'analyse) ; les mondes et les mesures sont ceux
de l'étude n° 4 (`primordial/etude_crispr.py`, inchangé, empreinte scellée dans l'étude n° 4).

## Déjà vérifié avant ce protocole
- Recomptage indépendant des mesures de l'étude n° 4, avec un code écrit à neuf : mêmes nombres (écart 2e-15).
- Deux autres tests statistiques sur les mêmes données (signes, Wilcoxon) : mêmes conclusions.
- Trois mondes de l'étude n° 4 rejoués : identiques, nombre pour nombre.
Aucune donnée de l'étude n° 4 n'est réutilisée ici : toutes les graines sont nouvelles.

## Ce qu'on vérifie
1. **Réplication** : l'étude n° 4 a trouvé qu'avec CRISPR la diversité monte à l'intérieur des lignées, sans
   plus de lignées. Est-ce que ça se reproduit sur d'autres graines ?
2. **La piste** : dans les boîtes fermées, plus de divisions durables avec CRISPR (vu dans 3 paires sur 6, non
   prévu, p = 0,19). Est-ce réel ?

## Le plan
- Mêmes mondes que l'étude n° 4 : cube de 40, 800 pas, réglages livrés, CRISPR aux taux par défaut de la 1.5.0.
- **Groupe A (réplication)** : les 9 physiques × 2 nouvelles graines = 18 paires.
- **Groupe B (boîtes fermées)** : les 3 physiques fermées (Essaim, Bourgeons, Scissions lentes) × 6 nouvelles
  graines = 18 paires. Les 2 premières graines de chacune sont aussi celles du groupe A : ces 6 paires comptent
  dans les deux groupes, elles ne sont pas jouées deux fois.
- Donc 30 paires, 60 mondes. Graines tirées d'un générateur de graine 20261205. Aucune exclusion, sauf un monde
  qui plante (il serait signalé, sa paire avec).

## L'aveugle
Comme l'étude n° 4 : codes tirés au hasard (S00 à S59), clé dans `sealed/cle.json` ; empreintes du protocole, du
script et de la clé dans `SCEAU.txt` avant le premier monde ; mesures figées et leur empreinte notée avant
l'ouverture de la clé ; à l'ouverture, la clé est vérifiée par son empreinte.

## Les deux tests qui décident (confirmatoires)
- **C1, groupe A** : diversité effective (pas 400 à 800), avec − sans. Prédiction : plus haute avec CRISPR.
- **C2, groupe B** : divisions durables à la fin, avec − sans. Prédiction : plus nombreuses avec CRISPR.
- Test exact par retournement des signes, bilatéral, 18 paires chacun ; p corrigés de Holm sur les deux tests.
- **Réplication réussie** si C1 a un p corrigé sous 0,05 dans le sens prédit. **Piste confirmée** si C2 a un p
  corrigé sous 0,05 dans le sens prédit. Sinon on dit « non répliqué » ou « non confirmé », sans détour.

## Secondaires (rapportées avec leur p, sans décider)
- Groupe A : règles à plus de 1 % (prédiction : plus) ; lignées fondatrices à plus de 1 % (prédiction : pas plus ;
  l'étude n° 4 a vu un peu moins) ; part de la plus grosse lignée ; corps en moyenne.
- Groupe B : divisions confirmées ; divisions rejointes.

## Ce qui sera dit quoi qu'il arrive
- Les deux résultats, même s'ils contredisent l'étude n° 4.
- Que les deux études partagent tout sauf les graines : une même erreur de conception toucherait les deux.
- Une taille, une durée, des réglages ; rien n'est déclaré vivant.
