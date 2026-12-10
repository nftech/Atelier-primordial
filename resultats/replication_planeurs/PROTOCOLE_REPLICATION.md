# Réplication des deux physiques candidates : protocole écrit avant de lancer

4 décembre 2026, 5 h 35. Écrit avant toute simulation de cette réplication, à la demande du propriétaire (« 1234 » :
protocole scellé, témoin de dérive, film après le sceau, comparaison avec la littérature ; « dans des petits batch »).

**Physiques** : `candidat_essaim.json` (Planeur ? 4, une variation d'Essaim) et `candidat_lagune.json` (Planeur ? 8, une
variation de Lagune), telles que la recherche du 3 décembre les a gardées ; empreintes SHA-256 dans
`PROTOCOLE_REPLICATION.sha256.txt` avec ce texte.

**Mondes** : `cherche_planeurs.world` : cube de 40, six murs ouverts, quatre taches de matière au hasard. **Gravité,
moteur, lumière, ébullition, nourriture, terrain et CRISPR coupés** : rien ne pousse les corps. Graines nouvelles :
7919 × k + 1 pour k = 3 à 12 (les graines 0, 1, 2 ont servi au premier contrôle). 200 pas, puis 1 000 pas, un regard
tous les 20 pas. Lancées par lots de deux graines.

**Critère A1** (`primordial/planeurs.py`, tel qu'il est à cette heure) : un corps suivi 1 000 pas, sans division ni
fusion, qui va au moins à un rayon, droiture ≥ 0,7, matière stable à 20 % près ; les corps qui font le tour du monde ne
sont pas suivis.

**Témoin de dérive** : à chaque regard, le centre de toute la matière du monde (moyenne circulaire par axe, les murs
étant ouverts). Un corps qui remplit A1 ne compte que si, sur sa fenêtre, ce centre a bougé de moins du tiers de son
propre déplacement.

**Réussite** : pour chaque physique séparément, au moins **5 graines sur 10** où au moins un corps remplit A1 et passe
le témoin de dérive. Sinon : « ne se réplique pas ».

**Ensuite** : les mesures sont écrites, puis scellées (SHA-256) ; seulement après, un film du meilleur corps de chaque
physique, et la comparaison avec le catalogue de Chan et les articles sur Flow-Lenia. Rien n'est déclaré vivant ni
nouveau avant cette comparaison.
