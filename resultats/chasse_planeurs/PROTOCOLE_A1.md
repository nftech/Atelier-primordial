# Chasse aux planeurs (A1) dans les neuf mondes : protocole écrit avant de lancer

3 décembre 2026, 22 h. Écrit avant toute simulation de cette chasse. Seuil choisi par le propriétaire : « plus petit,
ils vivent dans des mondes très durs ».

**Critère A1** (`primordial/planeurs.py`, tel qu'il est à cette heure). Un corps suivi au moins 1 000 pas, sans division
ni fusion, « avance » si, sur ses 1 000 derniers pas :
- son centre va au moins à **un rayon** (rayon d'une boule de son volume) ;
- son chemin est assez droit : ligne droite / chemin parcouru (regard par regard) ≥ 0,7 ;
- sa matière reste à 20 % près de ce qu'elle était au début de la fenêtre.
Pour chaque corps qui avance : la direction comparée aux pentes de nourriture et de chaleur, et à la lumière ;
« planeur » si aucun cosinus moyen ne dépasse 0,3, sinon la taxie la plus forte.

**Témoin positif** : les créatures 3D de Chan (Lenia d'origine) qui tiennent dans un cube de 80, 200 pas d'échauffement
puis 1 000 pas. Le détecteur n'est pris au sérieux que s'il voit au moins une créature qui avance, et aucune de celles qui
restent sur place dans le contrôle 0.4 (déplacement < 0,01 rayon en 80 pas).

**Mondes** : les neuf mondes retenus, 3 graines chacun (graine du monde, +7919, +15838), cube de 40, sans gravité ni
moteur, 1 200 pas, un regard tous les 20 pas (les 200 premiers pas laissent les corps se former). 27 mondes.

**Ce qu'on rapporte**, sans seuil de réussite : le nombre de corps qui avancent, par monde ; pour chacun, rayons parcourus,
droiture, et « planeur » ou taxie. Zéro est un résultat. Un corps trouvé n'est pas déclaré nouveau : il est comparé au
catalogue de Chan et aux articles de Flow-Lenia avant tout mot de ce genre.
