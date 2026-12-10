# Avant la sortie / Before the release

*English below.*

**Pas de sortie publique avant que tous les paramètres de tous les modèles tournent ensemble dans l'atelier**
(décision du propriétaire, 9 décembre 2026). Leurs modèles doivent rendre le mien plus précis, dans un modèle
métaordial. Ce qui est fait, ce qui reste :

| | Condition | État |
|---|---|---|
| 1 | Les cinq modèles publiés dans l'atelier, chacun avec sa fiche, son code, ses tests, corrigeable sur GitHub | fait (`modeles/`) |
| 2 | Vues 1D, 2D, 3D (allumé, auto, éteint), même graine, votre moteur à côté, plusieurs fenêtres, instances, boîtes | fait |
| 3 | Échelle : taille, rayon de l'anneau, densité du départ égale en 1D, 2D, 3D ; coupes plutôt qu'ombres (rien d'aplati) | fait |
| 4 | Tous les paramètres de tous les modèles au même endroit (onglet Paramètres), partagés liés ; réglages à côté du modèle, changés pendant qu'il tourne | fait pour les cinq et le métaordial ; ceux de Rouxel Lenia+ restent dans le monde vivant |
| 5 | Modèle métaordial, une seule règle : chaque modèle publié en est un réglage, nombre pour nombre (1D, 2D, 3D) | fait (`modeles/metaordial.py`, `tests/test_modeles.py`) |
| 6 | Rouxel Lenia+ dans le métaordial : son pas devient un module de `modeles/`, puis un opérateur du métaordial ; à une règle et un canal, comparé nombre pour nombre | fait : `modeles/rouxel_lenia.py`, égal au moteur scellé à l'arrondi près (1e-10, deux bibliothèques FFT) ; sans sa pente lissée, c'est Flow-Lenia nombre pour nombre ; sixième opérateur du métaordial, allumé par défaut (`tests/test_modeles.py`) |
| 6b | Le monde vivant sur la base de n'importe quel modèle, avec CRISPR, murs, terrain, nourriture, chaleur, lumière ; les lois par endroit (chaque règle porte son mélange des cinq lois, et le transmet) ; une base d'essai commune | fait (`primordial/bases.py`, `tests/test_bases.py`) ; base d'essai : première course, pas un résultat |
| 7 | Un monde partagé : plusieurs populations, chacune avec son modèle, une règle de rencontre ; densité de règles comme réglage | fait : `modeles/monde_partage.py`, onglet « Un monde partagé » ; trois règles de rencontre (aveugles, voient tout, partagent la place), chacune vérifiée sur ce qui la définit (`tests/test_monde_partage.py`) ; aucune n'est choisie : à comparer, puis à sceller |
| 7b | L'air et le sol mouillé : chaque case a sa place, la matière pousse la matière, la même limite pour toutes les lois ; le sol mangé s'ouvre | fait (`primordial/air.py`) ; les tempêtes, l'air qui porte la chaleur : à faire |
| 7c | Un champignon : mycélium dans le sol, pied et chapeau dans l'air, spores dispersées par l'air soufflé d'en haut, nouvelles colonies, pourriture en nourriture | fait (`primordial/champignon.py`, `tests/test_champignon.py`, `outils/film_champignon.py`) ; à revoir avec le propriétaire |
| 8 | Les créatures de Chan (548 en 2D, 36 en 3D) dans chaque modèle, jouables | fait : dans les boîtes de Petri, dans son Lenia ou dans un autre modèle ; clic : nourrir, clic droit : détruire, une boule de rayon réglable |
| 8b | Les boîtes de Petri comme avant : la paillasse de Rouxel Lenia+ (3D), des boîtes 2D et 3D pour leurs modèles | fait |
| 8c | La taille des boîtes se choisit (jamais plus petite que le corps) ; des bocaux plus tard (des boîtes plus hautes, rendues par `bocal.py`) | taille : fait ; bocaux : à faire |
| 9 | Agnosiophobie : reproduction dans Lenia (sans sceau), pilote, puis protocole scellé pour les autres modèles et le vôtre | à faire |
| 10 | La page du site avec le même sélecteur 1D, 2D, 3D | fait : bascule 1D / 2D / 3D en haut à gauche de models.html, un modèle ou tous côte à côte ; 1D : la ligne au fil du temps ; 3D : trois coupes par le milieu, comme dans l'appli (Gray-Scott n'a pas de 3D) |
| 11 | Le dépôt GitHub, `langs/projet.json`, l'étiquette `approved` | au propriétaire |

---

**No public release before every parameter of every model runs together in the Atelier** (the owner's decision,
9 December 2026). Their models should make mine more precise, in a metaordial model. Done so far: the five models with
their cards and checks, correctable on GitHub; 1D/2D/3D views with your engine beside them, windows, instances,
dishes; scale (size, ring, equal density across dimensions, cuts instead of flattening shadows); every parameter of
the five and of the metaordial model in one tab; the metaordial rule, of which each published model is a setting,
number for number; the live world on the base of any model, with the laws per spot and a shared test base (6b); air and
wet soil (7b); a first mushroom, from mycelium to spores and back to food (7c); Rouxel Lenia+ as a module and the
metaordial model's sixth operator, equal to the sealed engine at one rule (6); a shared world with three meeting rules,
each checked, none chosen, and the density of rules as a setting (7); Chan's creatures playable in the dishes (8); the web page's 1D/2D/3D toggle (10).
Still to do: row 9 above; row 11 is the owner's.

10 December 2026: the owner decided to publish 1.22.0 with row 9 (agnosiophobia) still open; the release notes say so.
Added that day: the user manual with every screen (`docs/MANUAL_EN.pdf`), locating a species in the 3D view, in a dish
and for the pipette, a readable launcher, the example bank of the owner's species, `CITATION.cff` and `.zenodo.json`.
Then the kit's folder was cleaned for the public: one starter per system at the top (`Atelier primordial.cmd`,
`atelier-primordial.sh`), the shortcuts in `raccourcis/`, the notes in `docs/`, and the owner's icon.
