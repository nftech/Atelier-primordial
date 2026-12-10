# Amendement scellé : un second critère, R2, dans le repère de la matière (4 décembre 2026)

Écrit et scellé pendant la recherche (essai 9 sur 35), **avant toute donnée de réplication** de ce protocole.
Le critère de PROTOCOLE_RECHERCHE_RELATIVE.md reste le critère **principal**, inchangé.

## Ce qui a été vu pendant la recherche (essais 3 et 4)
Le meilleur corps de « Lagune » a fait 11,3 cases dans la grille pendant que tout le monde dérivait de 10,8 cases, et
19,5 cases par rapport à la matière : il allait **contre** la dérive. Le témoin de dérive compare des longueurs sans
regarder les directions : il écarterait ce corps comme s'il était porté.

## R2 (secondaire, PROPOSITION)
Un corps compte en R2 si A1 tient sur son chemin pris **par rapport au centre de toute la matière** (sur 1 000 pas :
au moins un rayon, droiture >= 0,7, matière à 20 % près). Pas de témoin : la dérive est déjà retirée. Un candidat
se réplique en R2 si au moins 5 graines sur 10 (k = 3 à 12) ont un tel corps. Mêmes graines, mêmes mondes, même
calcul (`primordial/replication_relative.py`).
Pour les corps du critère principal, on note aussi le cosinus entre leur trajet et la dérive (1 : portés dans son
sens, −1 : contre).

Remarque : en R2, un corps immobile dans la grille pendant que tout le reste dérive compte ; la grille n'est pas un
repère physique (les règles sont les mêmes partout), la matière l'est. Le propriétaire choisira quel repère fait foi.

Vérification avant le scellé : sur Lagune › 49, graine k = 5, le critère principal recalculé donne exactement le
même corps (3,468 cases, dérive 1,134, compte) ; cos = 0,79 (porté en partie dans le sens de la dérive) ; R2 : aucun.
