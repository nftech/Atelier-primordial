# Protocole : recherche notée contre la dérive du monde, puis réplication scellée (4 décembre 2026)

Écrit et scellé (SHA-256) avant le lancement. La recherche elle-même est exploratoire ; ce qui est scellé, c'est la
règle de choix des candidats et le critère de réplication.

## Pourquoi
Dans les réplications du 4 décembre, les corps qui passaient A1 faisaient 3,5 à 9,3 cases pendant que tout le monde
dérivait de 1 à 6 cases ; le témoin de dérive les écartait (vérifié : il n'était pas biaisé). La première recherche
notait le trajet absolu, sur des essais courts (cube de 32, 600 pas) où la dérive se voit peu : Lagune › 49 y avait
une dérive de 0,73 case seulement.

## Recherche
- `cherche_relatif.search(long=True)`, graine 361520, 35 essais.
- Un essai : 2 mondes de la taille de la réplication (cube de 40, murs ouverts, quatre taches au hasard, 1 200 pas,
  un regard tous les 20 pas), côte à côte ; SciPy coupé.
- Score : la formule de la première recherche (rayons pour 1 000 pas, entier si droiture >= 0,7 et matière stable,
  sinon un cinquième fois la droiture), mais sur le chemin du corps **moins la dérive du centre de toute la matière**.
  Corps suivis au moins 600 pas.
- Départs (fichier `departs.json`) : Lagune › 49, Essaim › 13 › 16, Lagune, Essaim, Bulles ; ensuite un tiers de
  physiques nouvelles, deux tiers de variations des 8 meilleures.

## Choix des candidats (scellé)
Les **2 physiques au meilleur score**, Lagune › 49 exclue (déjà testée). Aucune si leur score est 0.

## Réplication (scellée, identique à PROTOCOLE_REPLICATION.md, SHA-256 12084cec6dc671cb…)
A1 sur le trajet absolu (planeurs.py) et témoin de dérive (centre de toute la matière : moins du tiers du trajet du
corps), graines 7919 k + 1 pour k = 3 à 12, cube de 40, 200 + 1 000 pas. **Un candidat se réplique si au moins 5
graines sur 10 ont un corps qui compte.** À part, sans entrer dans le verdict : k = 0, 1, 2 (comme « Vérifier A1 »).

Rien n'est déclaré vivant ni nouveau.
