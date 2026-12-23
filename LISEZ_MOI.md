# Baloo · Atelier primordial 1.0

*2 décembre 2026 · application autonome à côté de Baloo. Ce n'est pas une release de Baloo et rien n'a été modifié dans Baloo.*

*Ce journal raconte la construction de l'atelier, version par version : les noms de fichiers sont ceux de chaque époque. **Pour commencer aujourd'hui (1.29.1)** : `Atelier primordial.cmd` sous Windows, `./atelier-primordial.sh` sous macOS et Linux ; les raccourcis de chaque fenêtre sont dans `raccourcis/` ; le manuel est `docs/MANUAL_EN.pdf`.*

## 1.0.0 — première version complète

Deux portes d'entrée, chacune un double-clic, après avoir extrait le zip :

| Fichier | Ce qui s'ouvre |
|---|---|
| `MONDE_VIVANT.cmd` | le monde Flow-Lenia en 3D, plein écran, et la fenêtre de tous ses paramètres |
| `ATELIER.cmd` | l'atelier : éditeur, Bays, référence Chan, écosystème mixte, acides aminés, tesseract |

La première fois, `ATELIER.cmd` trouve Python, prépare le dossier `.venv` et installe numpy et PySide6.
Chaque monde vivant est gardé dans `Documents/Atelier primordial/mondes/`, un dossier par monde.

Ce que contient 1.0 : tout ce qui est décrit plus bas, de 0.4 à 0.9.3. Rien de nouveau dans les règles
depuis 0.9.3 ; ce qui change :
- le numéro de version, dans les titres des fenêtres et dans chaque dossier enregistré ;
- chaque monde note aussi les versions de Python, numpy, PySide6 et SciPy qui l'ont fait tourner
  (`reglages.json`, rubrique `bibliotheques`), et la fenêtre des paramètres les affiche ;
- `ATELIER.cmd` écrit à chaque lancement ces mêmes versions dans `installation.log`.

Les formats ne changent pas : les projets `primordial-projet/1` et les dossiers `primordial-monde-vivant/1`
des versions 0.x s'ouvrent toujours.

### 1.0.1 — versions minimales relevées

D'après `installation.log` du PC du propriétaire (Python 3.15) :
- **numpy 2.5.5** et **PySide6 6.12.1** au minimum (`requirements.txt`) ;
- **Python 3.12** au minimum, parce que numpy 2.5.5 n'existe pas pour Python 3.11 sous Windows ;
- à chaque lancement, `ATELIER.cmd` vérifie aussi les versions : une bibliothèque trop ancienne
  dans `.venv` est mise à jour, comme une bibliothèque absente.

Les tests ont tourné ici avec exactement numpy 2.5.5 et PySide6 6.12.1, mais avec Python 3.13 :
Python 3.15 n'a pas été essayé d'ici.

### 1.0.2 — une image nette, sans calcul en plus

- **Vue Surfaces**, par défaut dans le monde vivant : la matière apparaît là où elle est assez dense, comme une
  surface éclairée, au lieu d'un brouillard. Pour la carte graphique, c'est aussi cher ou un peu moins cher
  (mesuré ici : 13 à 15 ms par image dans les deux vues). Touche **V** ou la fenêtre des paramètres pour revenir
  au brouillard. La glissière d'opacité règle alors à partir de quelle quantité la matière forme une surface.
- **Les images enregistrées sont nettes** : chacune est calculée une fois à la taille entière de l'écran,
  même quand la vue en direct est réduite pour rester fluide. Le monde lui-même n'est pas ralenti.
- Au tout premier pas, les corps sont bosselés : c'est la matière de départ, tirée au hasard. Ils s'arrondissent ensuite.

### 1.0.3 — les corps coupés par les murs Pac-Man

Les « symétries » vues dans le cube viennent surtout des murs Pac-Man : un corps qui passe un mur ressort
par le mur d'en face, et la vue le montrait coupé en deux moitiés, une sur chaque face, comme un reflet.
- **Murs dans les vides**, par défaut : la vue décale le cube, axe par axe, pour que ses murs tombent là où il
  y a le moins de matière. Un corps qui passe un mur reste alors entier à l'écran. Le décalage ne change que
  si un autre endroit est nettement plus vide, pour que la vue ne saute pas à chaque pas. Seule l'image est
  décalée : le monde, ses données et ses murs ne changent pas. Touche **C**, ou la case dans la fenêtre des
  paramètres, pour revenir au cube tel qu'il est rangé. (Essayé d'abord : centrer sur le centre de la matière.
  Avec plusieurs corps, ce centre tombe entre eux et coupait davantage ; abandonné.)
- Les petits corps en forme de diamant (octaèdres) sont un effet de la grille : la matière est déposée sur
  les 27 cases voisines, alignées sur les axes. Les alignements du début viennent du départ en grille.

### 1.0.4 — coupes, fenêtre, espèces et bibliothèque

- **Le monde vivant s'ouvre dans une fenêtre** (90 % de l'écran), plus en plein écran : F pour le plein écran.
  La fenêtre des paramètres va sur l'autre écran.
- **Coupes** : la fenêtre est une grille de quatre, la vue 3D et trois coupes. Chaque coupe a sa liste, en haut
  à droite : plan X, Y ou Z, rectangle incliné, sphère dépliée (comme une carte du monde : haut = pôle),
  cylindre déplié. Molette : déplacer (ou changer le rayon) ; Maj + molette : tourner ; Ctrl + molette :
  incliner ; clic : toutes les coupes passent par la case cliquée. Les murs Pac-Man s'y voient : une coupe qui
  sort par un mur continue par le mur d'en face. G : coupes ou vue 3D seule. Les images enregistrées montrent
  les quatre.
- **Espèces** : une règle qui a porté au moins 1 % de la matière de son monde. Chacune reçoit un nom, par une
  recette fixe (PROPOSITION) : le **genre** vient de la fondatrice de sa lignée, toutes ses descendantes le
  gardent ; l'**épithète** vient de sa couleur (rubr, aurant, flav, chlor, virid, thalass, cyan, caerul, indig,
  violac, purpur, rose) et de ses nombres. Exemple : *Riliara chloroides*. Une même règle a toujours le même nom :
  les fondatrices du monde « Sphères » s'appellent pareil dans tous les mondes « Sphères ».
- **Ce qui est enregistré en plus**, dans le dossier de chaque monde : `especes.csv` (une ligne par espèce à son
  apparition, écrite tout de suite), `especes/` (son portrait à l'apparition, et à son apogée quand le monde
  finit), `especes.json` (toutes les espèces, leur part au fil du temps, leur lignée).
- **Bibliothèque des espèces** (touche B, bouton dans les paramètres, ou double-clic sur `BIBLIOTHEQUE.cmd`) :
  toutes les espèces de tous les mondes enregistrés, en cartes ; pour chacune ses portraits (de face, de côté,
  de dessus, le reste du monde en gris), sa part au fil du temps, les poids de ses neuf noyaux, et l'arbre de sa
  lignée, où un clic mène à l'espèce. Les mondes enregistrés avant 1.0.4 sont lus aussi, par leurs règles
  (`regles.json`) : leurs fondatrices et les espèces présentes à la fin, avec un portrait tiré de l'état final.
  Ce qui manque pour eux (apparition, apogée, espèces disparues en route) est dit dans la fiche.
- Le texte en bas de la vue 3D tient sur une ligne ; H affiche l'aide complète.

Non testé : Windows, deux écrans réels. Avec beaucoup de mutations, les espèces sont nombreuses (127 en 700 pas
dans un cube de 32 avec 0,2 mutation par pas) : la bibliothèque les montre toutes.

### 1.0.5 — la banque d'espèces

Pour garder des espèces et les faire évoluer plus tard, dans d'autres mondes.
- **Garder** : dans la bibliothèque (B), sur la fiche d'une espèce, « Garder cette espèce dans la banque ». Elle va
  dans `Documents/Atelier primordial/banque/`, un fichier par espèce, jamais écrit par-dessus. Elle emporte :
  ses nombres, son nom, d'où elle vient, **la physique de son monde** (ses neuf noyaux et ses réglages), et, si
  elle était encore là à la fin de son monde, **un corps** : le morceau le plus dense de sa matière, 16 cases de côté.
- **Pourquoi la physique** : les nombres d'une espèce sont des poids sur les neuf noyaux de son monde. Dans un monde
  de même physique, elle retrouve sa façon d'être. Dans une autre physique, les mêmes poids agissent sur d'autres
  noyaux : c'est une autre créature. La banque dit pour chaque espèce « même physique » ou « autre physique ».
- **Planter** (fenêtre des paramètres, « Banque d'espèces ») : l'espèce choisie est posée là où les coupes se
  croisent, avec son corps, ou un cube de matière au hasard si elle n'en a pas. Elle devient une fondatrice de ce
  monde. **Planter ajoute de la matière** : la quantité est écrite dans `evenements.csv`, et l'écart de matière
  affiché repart de là.
- **Nouveau monde avec la sélection** : un monde neuf avec la physique de la première espèce choisie, et toutes
  les espèces choisies comme fondatrices (départ en cubes de matière au hasard, comme les autres mondes).
- **Les noms voyagent** : une espèce plantée garde son nom, et ses descendantes gardent son genre. Le dossier du
  monde note quelles règles sont venues de la banque (`regles.json`, `especes.json`).
- La banque est aussi un rayon de la bibliothèque, avec le corps gardé de chaque espèce.

Non testé : Windows. Planter une espèce d'une autre physique est permis : c'est une expérience, pas une erreur.

### 1.0.6 — de beaux pixels, et ce que montre la couleur

- **Coupes en pixels nets** : chaque case a exactement le même nombre de pixels d'écran, avec un relief doux
  (la quantité de matière lue comme une hauteur, éclairée d'en haut à gauche) et, quand les cases sont grandes,
  une fine couture sombre entre elles. **L** ou la case « Coupes lissées » pour un rendu fondu à la place.
- **Ce que montre la couleur** (touche **M**, ou la liste « La couleur montre » dans les paramètres). L'opacité
  reste toujours la quantité de matière, donc les formes ne changent pas ; seule la couleur change :
  - **Espèces** : une couleur par règle (comme avant) ;
  - **Canaux** : les trois matières en rouge, vert, bleu ;
  - **Énergie** : orange là où la matière est attirée, bleu là où elle est chassée (l'affinité qui la pousse) ;
  - **Mouvement** : violet sombre pour la matière immobile, jusqu'au jaune pour la plus rapide.
  La vue 3D, les coupes et les images enregistrées suivent ce choix.
- Les espèces de même nom au-delà de dix sont maintenant numérotées XI, XII… (avant : toutes « X »).

### 1.0.7 — les espèces en pixels ombrés

- Dans la bibliothèque, chaque fiche montre la forme de l'espèce **en pixels ombrés** : sa plus grande pièce,
  case par case, chaque case un petit cube vu d'en haut et de biais, le dessus éclairé, les côtés plus sombres,
  les recoins assombris là où les cases se serrent, la couleur plus vive là où il y a plus de matière.
  De face et de l'autre côté.
- D'où vient la pièce : pour les mondes faits à partir de 1.0.7, le corps de l'espèce **à son apogée**
  (`especes/NNNN_corps.npz`, écrit à la fin du monde) ; sinon sa plus grande pièce à la fin de son monde ;
  pour la banque, le corps gardé avec elle. Une espèce disparue dans un monde plus ancien n'a pas de corps.
- Fonctionne sans SciPy (NumPy seul), comme sur ton PC.

### 1.0.8 — erreur corrigée

- Changer un réglage dans la fenêtre des paramètres réécrivait aussi les autres réglages en direct arrondis à
  l'affichage (vu dans le monde Hasard 896204251 : en changeant le côté d'une mutation, le rayon est passé de
  7,7059 à 7,7, la diffusion de 2,543 à 2,54 et les mutations de 0,0106 à 0,011). Seul le nombre changé est
  maintenant appliqué ; les autres gardent leur valeur exacte.

### 1.1.0 — murs fermés, nourriture et chaleur, terrain, autres populations, divisions

Demandé par le propriétaire : voir si un espace fermé donne la même structure ; relier le monde et la
population ; avoir des divisions et des échanges. Choix du propriétaire : la division doit venir d'elle-même
(rien ne la force) ; les échanges sont la nourriture et la chaleur ; le monde relie ses murs, ses sources de
nourriture et les autres populations.

- **Murs fermés, direction par direction** (fenêtre des paramètres, « Murs » : fermer X, Y, Z ; en direct).
  Une direction fermée : la matière ne la traverse plus et rien ne se sent à travers. Une : une tranche entre un
  sol et un plafond ; deux : un couloir ; trois : une boîte fermée. La vue ne déplace jamais un mur fermé.
- **Nourriture et chaleur** (« Échanges et terrain », case « Nourriture et chaleur », en direct). Là où une
  espèce se plaît et où sa matière est déjà, elle change la nourriture et la chaleur en sa matière ; partout sa
  matière se défait lentement, plus vite là où elle se déplaît : une part devient chaleur, le reste nourriture ;
  la chaleur refroidit en nourriture ; nourriture et chaleur se répandent. Six taux réglables (propositions).
- **Terrain** (« Recommencer ce monde avec ce terrain ») : les coques et plaques de l'atelier deviennent des
  murs de pierre (grise à l'écran) que matière, nourriture et chaleur ne traversent pas ; les masses deviennent
  des gisements de nourriture, les points chauds des sources de chaleur, qui donnent peu à peu ce qu'ils gardent.
- **Rien ne se crée, rien ne se perd** : corps + nourriture + chaleur + réserves du terrain restent égaux ;
  c'est cet écart qui est affiché (« tout conservé à … près ») et écrit dans `journal.csv`.
- **Autres populations dans le même cube** (boutons « Ajouter la vie de Bays », « … créatures de Chan »,
  « … acides aminés ») : elles vivent avec leurs propres règles, en leurs couleurs. Chacun sent l'autre (deux
  réglages : ce que les espèces sentent des autres, positif = attirées, négatif = repoussées ; ce que les autres
  sentent des espèces) ; aucune matière ne passe de l'un à l'autre. Avec un mur fermé, elles ont des murs morts
  sur les trois directions (leur moteur ne sait pas en fermer une seule).
- **Corps, divisions, fusions** : tous les 20 pas, chaque corps séparé (plus de 20 cases) est suivi et garde son
  numéro. Quand un corps devient deux qui durent encore trois regards plus tard, c'est une **division
  confirmée** ; s'ils se rejoignent avant, elle est « annulée ». Quand deux deviennent un : une fusion. Écrit
  dans `corps.csv` (avec l'espèce de la mère et des filles), compté à l'écran et dans `journal.csv`.
- Deux vues de plus (M) : **Nourriture** et **Chaleur** (le champ du monde ; les corps ne sont pas montrés).

Non testé : Windows. Les taux d'échange sont des propositions : avec eux, les corps perdent d'abord de la
matière jusqu'à ce que la nourriture s'accumule. Rien n'est déclaré vivant.

### 1.2.0 — images pour les mondes lents, flèches du mouvement, ARNm, CRISPR-Cas9

- **Images** : une à chacun des 20 premiers pas, puis une tous les 5 pas (deux réglages), jamais deux à moins de
  15 secondes, une à la fin. Fait pour des mondes à 0,5 à 2 pas par minute : une heure reste lisible.
- **Un monde lent est regardé à chaque pas** : corps, divisions, espèces et journal suivent la vitesse réelle
  (chaque pas au-delà de 2 s par pas ; avant, tous les 10 ou 20 pas, donc presque jamais sur un grand cube).
- **Pourquoi ils tournent et se couplent** : touche **A**, des flèches sur les coupes planes montrent où va la
  matière de chaque endroit (la plus longue = la plus rapide). Et la fenêtre des paramètres affiche « Qui
  poursuit qui » : pour chaque paire des trois matières, si l'une va vers l'autre ou la fuit, mesuré sur le
  dernier pas. Une matière qui en poursuit une autre qui ne la poursuit pas : le corps ne peut pas se poser.
- **ARNm** (`primordial/arnm.py`) : chaque chaîne d'acides aminés a son ARN messager, par le code génétique
  standard lu à l'envers (un codon par acide aminé ; choix du codon : le premier dans l'ordre alphabétique,
  PROPOSITION), le nombre d'ARNm possibles, et la lecture inverse. La fenêtre affiche la plus longue chaîne du
  monde et son ARNm quand des acides aminés sont dans le cube. L'ARNm décrit les chaînes ; il ne les fabrique
  pas encore : il n'y a pas d'ARN dans la soupe.
- **CRISPR-Cas9** (`primordial/crispr.py`) : un modèle sur des lettres, pas un protocole de laboratoire. Le gène
  d'une chaîne, les endroits où Cas9 peut couper (20 lettres du guide suivies de N-G-G, sur les deux brins,
  coupe 3 lettres avant), trois réparations (perte de lettres, ajout, réécriture d'après un modèle), et la
  chaîne qui en résulte. Pas encore relié à la soupe ni à la fenêtre : utilisable depuis Python.

### 1.2.1 — l'alarme des divisions

- Chaque division est photographiée, sans rien regarder : dans le dossier du monde, `divisions/` reçoit pour
  chaque division confirmée trois images en pixels nets, dans le plan qui passe par les deux filles (couleur =
  l'espèce, contour blanc = les corps concernés) : `NNNN_1_avant` (la mère, au regard d'avant),
  `NNNN_2_separation` (le premier regard où elles sont deux), `NNNN_3_fin` (le regard qui confirme), plus
  `NNNN_4_vue3d` (la fenêtre entière au moment de la confirmation).
- Les divisions annulées (les deux filles se sont rejointes) sont gardées aussi, dans `divisions/annulees/`.
- Rien n'est écrit par-dessus. Le texte en bas de l'écran dit quand une division est confirmée.
- `PLAN_REPRISE.md` : le plan de travail pour la suite (en anglais), avec ce qui reste à faire et les
  questions qui n'ont que toi pour réponse.

Non testé : Windows. Essayé ici sur une boîte fermée de 48 : deux divisions confirmées au pas 100, toutes
deux du tout début (le départ en cubes qui se réorganise).

### 1.3.0 — des mondes qui se divisent encore, et les couples de corps

**Recherche n° 3** (`PROTOCOLE_RECHERCHE_3.md`, écrit avant de lancer ; tous les essais dans
`resultats/recherche_3/`) : 103 boîtes fermées de 32, 600 pas, sans mutation ni nourriture.
- Phase A, 55 essais : 24 donnent au moins une division confirmée après le pas 300 ; 18 en gardent une
  jusqu'au pas 600 (les deux filles toujours séparées). Parmi les six mondes retenus de l'atelier, Sphères,
  Mosaïque, Coulée et Lagune en donnent aussi.
- Phase B, 48 voisins des meilleurs : jusqu'à 12 divisions après le pas 300.
- Phase C, validation dans une boîte fermée de 48 sur 1 200 pas : les trois meilleurs se divisent encore
  (63, 28 et 9 divisions confirmées après le pas 300). Les trois sont **retenus**, touches **7, 8, 9** :
  - **Essaim** (7) : beaucoup de petits corps (vers 940 cases) qui se divisent et se rejoignent sans cesse
    (63 divisions, 219 fusions, 45 corps à la fin) ;
  - **Bourgeons** (8) : de grands corps (vers 5 800 cases) qui détachent des corps plus petits (la fille fait
    en médiane 35 % de la mère) ;
  - **Scissions lentes** (9) : de très grands corps (vers 8 300 cases) qui se divisent rarement, jusqu'au pas 1 060.
- Ce que ça ne dit pas : la plupart des divisions sont **inégales** (bourgeonnement plutôt que deux moitiés) ;
  une seule taille et une seule graine par réglage ; les noms sont des propositions. Rien n'est déclaré vivant.

**Couples de corps** (fenêtre des paramètres, « Couples de corps ») : pour les corps proches, suivis sur
quatre regards, s'ils s'approchent, s'éloignent ou tournent l'un autour de l'autre, à quelle distance et à
quelle vitesse. Seuils (proposition) : un case par 100 pas, 10 degrés par 100 pas. Quand l'un des deux est
bien plus gros, son centre bouge quand il se déforme, et la rotation affichée en est gonflée.

### 1.3.1 — numéros des divisions

- Vu sur l'écran du monde Hasard 915181387 : « 9 divisions confirmées » à côté de « Division confirmée n° 32 ».
  Le 32 comptait toutes les séparations vues, y compris celles qui se sont rejointes. Maintenant la 9e
  division confirmée porte le numéro 9 (écran et fichiers de `divisions/`), et les annulées sont numérotées à
  part dans `divisions/annulees/`. Dans `corps.csv`, chaque séparation garde aussi son numéro d'origine.

### 1.3.2 — erreur corrigée

- Vu dans le monde Hasard 915181387 : quand le cube était plein, « Ajouter la vie de Bays » ajoutait quand même
  une population vide (« 0 planeur(s), 0 soupe(s) »), quatre fois. Maintenant rien n'est ajouté et la fenêtre
  des paramètres dit « pas de place ».

### 1.4.0 — deux cubes l'un sur l'autre, et le mur entre eux

Demande du propriétaire : élever des cellules dans des mondes fermés, puis ouvrir le mur entre deux cubes pour
en faire un écosystème, sur son écran vertical. Ses choix : deux cubes empilés ; chaque côté garde sa physique ;
quatre sortes de murs.

- **La pile** (`primordial/pile.py`) : deux cubes l'un sur l'autre forment un monde haut (côté × côté × 2 côtés).
  Chaque pièce a ses noyaux, sa croissance, son θ, son pas de temps, ses mutations, ses échanges et son terrain.
  Les murs du dehors sont fermés. La matière qui passe dans l'autre pièce y vit sous la physique de cette pièce.
- **Le mur entre les pièces**, changeable en direct :
  - **Fermé** : rien ne passe, rien ne se sent.
  - **Perméable** : la nourriture et la chaleur passent, pas la matière.
  - **Sensible** : chaque côté sent la matière de l'autre (ses noyaux portent à travers), rien ne passe.
  - **Ouvert** : tout passe.
- **Fenêtre des paramètres**, section « Pile de deux cubes » : pour chaque pièce, un monde de départ (un monde
  retenu, le hasard, ou une espèce de la banque), nourriture et chaleur, terrain ; le côté des cubes ; le mur ;
  « Commencer la pile ». La matière de chaque pièce est affichée. « Pièce réglée » choisit la pièce que les
  autres réglages modifient ; le carnet écrit « pièce 2 : theta … ».
- **Écran vertical** : quand la fenêtre est plus haute que large, la vue 3D prend le haut et les trois coupes se
  rangent dessous. Touche **D** : automatique, grille 2 × 2, verticale. La pile se tient debout dans la vue 3D et
  dans les coupes X et Y ; le mur y est dessiné selon sa sorte (blanc plein : fermé ; bleu tirets : perméable ;
  jaune pointillés : sensible ; gris : ouvert).
- **Espèces** : chacune garde la pièce où elle est née ; gardée dans la banque, elle emporte la physique de
  cette pièce, même si elle a ensuite vécu de l'autre côté.
- **Coût** (mesuré ici à 32) : une pile de deux cubes demande 2,5 fois la mémoire d'un cube derrière un mur fermé,
  3,6 fois derrière un mur sensible ou ouvert, et 2,5 à 3,4 fois le temps. La fenêtre compte le cas ouvert et
  refuse une pile qui ne tiendrait pas en mémoire.
- **Propositions** (à changer si tu veux) : les murs du dehors toujours fermés ; une seule sorte de mur pour
  toute la pile ; à travers un mur perméable, la diffusion de la nourriture prend le plus rapide des deux côtés ;
  la portée de « sensible » est celle des noyaux de la pièce qui sent ; les couleurs des murs.
- Essayé ici : Bourgeons en bas, Bulles en haut avec nourriture, cubes de 32, mur fermé 60 pas puis ouvert 80 pas.
  Après l'ouverture, une partie de la matière verte du haut est descendue et a pris une forme d'anneau dans la
  pièce du bas. Tout conservé à 1e-14 près. Une seule graine, un seul essai : ce n'est pas un résultat.
- **Pas encore** : les autres populations (Bays, chaînes) dans une pile ; plus de deux pièces depuis la fenêtre
  (le moteur sait en empiler plus) ; des murs différents entre plusieurs pièces ; une pile posée sur le côté.
  Pas essayé sous Windows ; pas essayé à 48 et plus.

### 1.4.1 — ce que deviennent les divisions

Vu dans le monde Sphères (cube de 56, 1 590 pas) renvoyé par le propriétaire : sur 8 divisions confirmées,
6 se sont rejointes ensuite, après 15 à 90 pas séparées (médiane 40). Le corps n° 149 (deux petites boules,
vers 290 et 150 cases) s'est séparé trois fois et rejoint deux fois en 80 pas : un fil entre les deux boules
casse et se refait. Les deux autres divisions : on ne sait pas, le fichier ne dit pas si la fille a disparu.

- Une division confirmée est maintenant **suivie** :
  - **rejointe** quand ses deux filles sont de nouveau dans un même corps (directement, ou chacune par les corps
    qui l'ont avalée), avec le nombre de pas passés séparées ;
  - **durable** quand elles sont restées séparées 200 pas (proposition) ;
  - **une fille a disparu** quand l'une se défait.
- Un corps **bat** quand ses filles lui reviennent au moins deux fois.
- La ligne du bas dit par exemple : « 8 divisions confirmées (6 rejointes après 40 pas en médiane, 0 durables) ».
  La fenêtre des paramètres, section « Couples de corps », ajoute « Divisions suivies » et les corps qui battent.
  `corps.csv` reçoit les lignes « division rejointe », « division durable », « division : une fille a disparu ».
- Pour un monde déjà enregistré : `corps.replay` relit `corps.csv` et retrouve les divisions rejointes.
- Rien ne change dans ce qu'on appelle « confirmée » (trois regards séparés) : c'est toujours une proposition.

### 1.5.0 — des mondes plus grands, et CRISPR-Cas9 dans les cellules

Demande du propriétaire : CRISPR et Cas9 pour que les cellules soient actives, et passer à l'échelle.
Ses choix : ce sont les cellules qui coupent ; ce que fait une coupe « dépend » ; d'abord des mondes plus grands.

**Plus vite** (`primordial/vite.py`, NumPy seul) :
- les neuf noyaux et les 27 directions du dépôt sont calculés sur plusieurs cœurs (jusqu'à 8 fils) ;
- derrière un mur fermé, le cube est allongé d'un seul côté, jusqu'à une longueur que la transformée traite vite ;
- ce qui ne sert qu'à l'affichage (énergie, vitesse, flèches) n'est calculé que quand une vue le demande.
- Mesuré ici, sur 2 cœurs, monde fermé, transformée de NumPy : cube de 48, 0,23 s → 0,12 s par pas ; 64,
  0,51 → 0,33 ; 96, 2,1 → 1,2. Sur 4 cœurs le gain devrait être plus grand : pas mesuré.
- Le monde est le même : le dépôt donne les mêmes règles case par case et la même matière à 1e-14 près, avec un
  fil ou plusieurs (`tests/test_vite.py`). Un monde relancé avec la même graine peut quand même différer de la
  1.4 après beaucoup de pas (les sommes ne se font plus dans le même ordre).
- Corrigé au passage : le centre des noyaux sur un côté de longueur impaire (jamais rencontré avant).

**CRISPR-Cas9 dans les cellules** (`primordial/immunite.py`) — modèle sur des lettres, pas un protocole :
- **Le gène** d'une espèce est sa règle écrite en lettres A, C, G, T : quatre lettres par nombre, 72 lettres.
- **Les guides** : une espèce porteuse de Cas9 qui touche une autre espèce copie parfois 20 lettres de son gène,
  à côté d'un N-G-G (un espaceur, comme les bactéries gardent des morceaux de leurs virus). Jamais des lettres
  de son propre gène. Quatre guides au plus ; les mutantes héritent des guides.
- **La coupe** : quand un guide correspond exactement au gène d'une voisine, une part des cellules touchées est
  coupée. **La réparation décide** :
  - **perte** : la règle est cassée, la matière de la cellule devient nourriture et chaleur. Seulement si
    « Nourriture et chaleur » est coché (sinon rien ne la remangerait et le monde se viderait) ;
  - **ajout** : une lettre en plus à la coupe ; le gène relu donne une nouvelle règle, donc une nouvelle espèce,
    fille de l'espèce coupée, que le guide ne reconnaît plus ;
  - **modèle** : la cellule prend la règle de celle qui coupe.
- **Échapper** : une mutation sous le guide, ou une réparation « ajout », et le guide ne voit plus rien.
- Pas de coupe à travers un mur fermé, ni à travers un mur de pile que la matière ne traverse pas.
- Fenêtre des paramètres, section « CRISPR-Cas9 dans les cellules » : une case (en direct, gardée pour les
  mondes suivants), les taux, les comptes, les dernières coupes. La ligne du bas donne les comptes.
  `evenements.csv` reçoit chaque espaceur gardé et chaque nouvelle sorte de coupe ; à la fin, `crispr.json` garde
  le gène et les guides de chaque règle, et `especes.json` ceux de chaque espèce.
- Essayé ici (Bourgeons, cube de 48, 600 pas, taux par défaut) : 5 espèces à plus de 1 % au lieu de 2 sans
  CRISPR ; les corps et les divisions restent ; 3 % de temps en plus ; tout conservé à 1e-13 près. Une graine.
- **Propositions**, toutes : l'écriture des nombres en lettres, la correspondance exacte, les taux (un regard
  tous les 10 pas, 1 % de chance d'espaceur, 5 % des cellules touchées coupées), les parts des réparations,
  moitié nourriture moitié chaleur, l'héritage des guides.
- **Pas encore** : une vue qui colore qui porte quoi ; les gènes dans la bibliothèque ; viser une coupe à la main ;
  le lien avec les chaînes d'acides aminés et l'ARNm (le gène vient de la règle, pas d'une chaîne).
  Pas essayé sous Windows ; pas essayé sur des heures.

### 1.6.0 — la paillasse : des boîtes de Petri à côté du grand monde

Demande du propriétaire : des lichens qui poussent chacun dans sa boîte, avec son substrat et son milieu,
pendant que la simulation tourne ; étudier les plus prometteurs à petits pas, et ce qui les fait tenir.

- **Mettre en boîte** : touche **E**, ou le bouton de la section « Boîtes de Petri » des paramètres. Le corps
  sous le point des coupes (sinon le plus grand) est **copié** dans une petite boîte fermée ; le grand monde
  continue sans rien perdre. Si une matière fine relie tout en un seul corps, on prend le corps dense
  (seuils 0,1 puis 0,2, 0,3, 0,5).
- **La paillasse** (`primordial/app/paillasse.py`) : jusqu'à six boîtes côte à côte, chacune un petit monde
  (côté 24 à 64) qui tourne tout seul. Une boîte ne prend pas plus de la moitié de son temps : le grand monde
  garde sa part.
- **Substrat** de chaque boîte : nu, roches, gisements de nourriture, sources de chaleur, ou complet.
  **Milieu** : sans (la matière seule), pauvre (échanges, rien à manger au départ), riche (nourriture partout),
  chaud (chaleur partout). Changer l'un ou l'autre recommence la boîte, dans un nouveau dossier.
- **Suivi pas à pas** (`primordial/boite.py`) : l'état (tient, se divise, gonfle, se défait), le nombre de corps,
  la taille, la part et la profondeur de chaque partenaire (0 : au centre ; 1 : au bord moyen), les partenaires
  partis, et le rythme quand le corps bat.
- **« Copie sans… »** : la même boîte sans un partenaire, à côté, pour voir ce qui la fait tenir.
- **Enregistré** (case à décocher) dans `boites/` : pour chaque essai un dossier avec `boite.npz` (le corps tel
  qu'il a été posé), `etude.csv` (une ligne par pas), `images/` (une tous les 25 pas), `bilan.txt` à la fin.
  Le carnet du grand monde note chaque mise en boîte.
- Essayé ici : un corps de Bourgeons (cube de 48, pas 500, environ 1 100 cases), dans cinq boîtes de 32. Il tient
  300 pas dans les quatre milieux essayés (90 à 97 % de sa taille). Une graine, un corps : pas un résultat.
- **Propositions**, toutes : les substrats, les milieux et leurs quantités, les seuils des quatre états, six
  boîtes au plus, le bord pris avec le corps, les réserves du terrain réglées comme pour un cube plein.
- **Pas encore** : CRISPR dans les boîtes ; ouvrir une boîte dans la vue 3D ; inoculer deux boîtes ensemble ;
  remettre un corps de boîte dans le grand monde ; rouvrir une boîte enregistrée depuis la fenêtre.
  Pas essayé sous Windows.

### 1.7.0 — l'atelier : températures, imprimante de structures, pipette, comparaison

Demande du propriétaire : des boîtes gardées à des températures différentes, une « imprimante de structures »,
et chaque élément essayé seul, par deux, par trois dans plusieurs environnements. Ses choix : la température
fait les deux (agitation et bain de chaleur), en kelvins et en degrés ; l'imprimante pose les organismes et le
substrat ; rien ne passe d'une boîte à l'autre sauf à la main, avec une pipette.

- **Température** de chaque boîte, en °C et en K, changeable pendant qu'elle tourne. Un seul nombre, deux effets :
  - **agitation** : plus il fait chaud, plus le hasard compte dans le choix de l'espèce qui prend une case
    (β = β₀ × 293,15 / T, comme 1 / kT) ; à 20 °C rien ne change ;
  - **bain de chaleur** : un réservoir extérieur amène la chaleur de la boîte vers un niveau qui monte avec T.
    Ce que le réservoir donne ou reprend est compté : rien n'est créé ni perdu. Le bain n'agit que s'il y a
    des échanges (milieu pauvre, riche ou chaud, ou un substrat).
- **Imprimante de structures** (bouton de la paillasse) : jusqu'à trois organismes (espèces de la banque, corps
  des boîtes déjà là), chacun à sa place (centre, gauche, droite, haut, bas, avant, arrière), collés, proches ou
  loin ; jusqu'à quatre pièces de substrat (roche, gisement de nourriture, source de chaleur), chacune à sa
  place et à sa taille. La boîte prend la physique du premier organisme.
- **Pipette** : bouton « Pipette », clic sur la boîte où prélever, clic sur la boîte où déposer. Une petite
  boule de matière (rayon 2) quitte la première, là où elle est la plus dense, et est posée à côté du corps de
  la seconde. Rien d'autre ne passe jamais d'une boîte à l'autre. Compté des deux côtés, écrit dans
  `evenements.txt` de chaque boîte.
- **Comparer** (bouton de chaque boîte) : ses partenaires seuls, par deux, par trois (les trois plus grands), à
  0, 20 et 40 °C et à la température de la boîte, 200 pas par essai. Un tableau : état, taille en % du départ,
  nombre de corps, rythme, partenaires partis. Gardé dans `boites/…comparaison…/comparaison.csv`.
- `etude.csv` gagne la température, la chaleur donnée par le bain, et les arrivées par pipette.
- **Propositions**, toutes : 20 °C comme température neutre, le niveau et la vitesse du bain, les places et les
  tailles de l'imprimante, la taille de la pipette, les températures et la durée d'une comparaison (une graine).
- **Pas encore** : dessiner le substrat à la souris ; choisir où la pipette prélève et dépose ; plusieurs graines
  par case du tableau ; la température dans le grand monde ; CRISPR dans les boîtes. Pas essayé sous Windows.

### 1.8.0 — le film : la vue 3D seule, avec ses flèches, en mp4

Demande du propriétaire : enregistrer sans texte ni détails, avec des flèches 3D comme dans les coupes, en
direct mais fluide, pour obtenir une vidéo mp4 régulière.

- **Flèches dans la vue 3D** (touche **T**, ou la case de la section « Film ») : le mouvement de la matière, en
  blanc, par-dessus la vue. Une flèche par petite zone de l'image, la plus proche de l'œil ; les plus rapides
  font presque un bloc de long, les autres en proportion.
- **Film** (touche **K**, ou le bouton) : la vue 3D seule, nette, sans texte, sans coupes, sans plan de coupe, sans
  curseur ; le cadre du cube reste. **Une image par pas** (ou tous les N pas), lue à 30 images par seconde : le
  film est fluide même si un pas met une minute à calculer. Le monde attend que chaque image soit prise : aucun
  pas n'est sauté. Pour un mouvement plus fin, baisse **dt** : plus d'images pour le même mouvement.
- Le mp4 est écrit par l'enregistreur de Qt (PySide6, rien d'autre à installer), dans `films/` du dossier du
  monde (`film_001.mp4`, puis 002… jamais écrasé). Si le PC ne peut pas l'écrire, les images sont gardées en
  fichiers numérotés dans `film_001_images/`.
- Changer de monde termine le film. Changer la taille de la fenêtre pendant le film garde la taille du début.
- Corrigé : dans une boîte, « se divise » ne se dit plus d'une paire imprimée qui commence à deux corps ; et
  plusieurs boîtes de même nom lancées dans la même seconde ont chacune leur dossier.
- Essayé ici : 180 images (6 s) d'un monde de 48 avec flèches, mp4 de 2 Mo, lisible. Ici le codeur est MPEG-4 ;
  sous Windows ce sera celui du système (H.264 demandé) : **pas essayé**.
- **Propositions** : 30 images par seconde, la qualité du codeur, l'espacement et la longueur des flèches.
- **Pas encore** : cacher le cadre du cube ; filmer une boîte de Petri ; filmer les coupes ; son.

### 1.29.1 — enregistrer un monde en .atelier, les manuels (23 décembre 2026)

- **Le monde vivant et les boîtes s'enregistrent en `.atelier`** (`app/travaux.Recording`) : bouton du Lecteur ou menu de la
  pastille. L'état est copié entre deux pas (`chambres.Job`), puis écrit à côté. 301 images ou 60 Mo au plus (PROPOSITION).
  Quitter, ou arrêter le monde, garde ce qui est enregistré (`Poste.keep_recordings`).
- **Mots** : l'onglet `mur` s'appelle « Toutes les simulations » ; en français, « run » devient « simulation » (Flow-Lenia).
- **Les manuels** refaits : chapitre 3l, le Lecteur. Le moteur n'est pas touché.

### 1.29.0 — la lumière, les runs enregistrés, quatre lots, la chasse (22 décembre 2026, version d'essai, publiée dans 1.29.1)

- **La carte graphique dessine toutes les vues 3D, avec de la lumière.** Ce que l'ancienne vue OpenGL avait de trop court :
  elle ne servait qu'au monde vivant ; les planeurs, les kits, le mineur, les fenêtres 3D et « Tout voir » étaient calculés
  sur le processeur, en 200 à 320 pixels, sans ombre. Tout passe maintenant par un seul shader (`data/eclat.glsl`) : ombres
  douces, recoins assombris, lueur de la matière diffuse, un sol qui porte l'ombre et défile sous le corps qui voyage. La
  lumière éclaircit ou assombrit la couleur mesurée, elle n'en change jamais la teinte. OpenGL 3.3 suffit (Iris Xe). Sans
  carte graphique, ou avec « Processeur » dans les réglages, l'ancien dessin sert. Le moteur n'est pas touché.
- **Un run s'enregistre une fois et se revoit autant qu'on veut** (`.atelier`, `primordial/runs.py`) : canaux, un canal seul,
  énergie, rotation, mouvement, règle, au choix pendant la lecture. Chaque monde miné est enregistré pendant son calcul.
- **L'onglet Lecteur** : miner un monde en direct avec sa distance, la bibliothèque triée par lot, règne, canaux, noyau ou
  action, et **une adresse par monde** (`jour/2026-12-22/u7/w123`…), qui l'ouvre ou le calcule.
- **Quatre lots** : Lily (règne dominant), Toad (canaux), Hoper (noyau), Peter (actions). Ils reprennent où ils en étaient ;
  `--part 1/2` et `--part 2/2` les partagent entre deux ordinateurs. Raccourcis `LOT_*.cmd` et `LOTS_ORDINATEUR_*.cmd`.
- **Le lecteur universel** : une page HTML, sans installation ni réseau, pour tout ordinateur ou téléphone. Le site ne change pas.
- **Corrigé** : un onglet sorti avec ⧉ s'ouvrait vide.

Non testé : Windows, une vraie carte graphique (ici, OpenGL imité par le processeur). Le partage entre les lots est une
PROPOSITION. Rien n'est déclaré vivant.

### 1.26.0 — un profil gardé, la quête, les succès, les manuels, le kit de développement 1.3 (20 décembre 2026)

Seb : « Make it 1.25.13 and update the manuals and all the devkit, make the questline with achievements », puis
« actually make a 1.26 with a kept profile », « the manual etc ». `langues.py` : `CONFIG` est le profil
(`profile_home()/profil.json`, `ATELIER_PROFIL` pour le déplacer, `PORTABLE` pour le garder à côté du kit),
`take_earlier()` reprend la première fois le `config.json` le plus récent de ce kit ou d'un kit voisin (copié),
écriture atomique. `app/profil.py` : l'onglet Profil, `summary`, `export_profile`, `import_profile` (ajoute, ne retire
rien ; le dossier de données n'est pas emporté). `outils/tests.py` donne aux tests un profil à eux.
Seb : « Can we have a music kit? To experience the vibration in audio » : `devkit/kits/musique/` (vingtième kit) :
`levels`, `Synth.grain`, `Ear`, `Player` (QAudioSink nourri par le minuteur de l'onglet), `musique.wav` et `pas.csv`.
`quetes.py` : `CHAPTERS`, `OTHERS`, `chapter_of`, `kit_quests` (la liste `QUETES` d'un kit), `opened` (ce qui est
ouvert et pourquoi le reste ne l'est pas), `achievements`, `total_xp` ; le tableau : en-têtes de chapitres, 🔒,
« Mode libre », le bouton 🏆 et sa page, les nouveaux succès et niveaux dits à l'enregistrement, `envois.jsonl`.
`kits/masse` apporte sa quête (`QUETES`), modèle pour les autres. `outils/devkit_manifeste.py` ; `avant_publication`
vérifie aussi le manifeste du kit de développement. Manuels refaits (captures et chapitres nouveaux).

### 1.25.12 — Quêtes, lecture et pause, corrections (20 décembre 2026, version d'essai)

Quêtes : `primordial/app/quetes.py` (`QUESTS`, `Board`, `xp_for`, `level_of`, `crowd_text`) ; l'onglet `quetes`
dans `poste.tools()` et dans `devkit/kits/tout_en_un.json` ; test `tests/test_quetes.py` (dans le parcours). Sans scipy :
`primordial/ndimage_lite.py` (`Lite` : `label`, `find_objects`, `binary_fill_holes`, `distance_transform_cdt`,
`binary_dilation`, `gaussian_filter` ; `ndimage` est celui de scipy s'il est là), utilisé par `organites`,
`corps_vivant`, `dessin`, `modeles.body_at` ; `machine.time_step` et `core_choices` sans scipy ; test
`tests/test_ndimage_lite.py` (avec scipy masqué). Pipette : `Paillasse.into_new_dish`, `NEW_DISH`, `physics_of`,
`set_live` (appelé par `Poste.live`).

Lecture, pause et vitesse :

Seb : « there is no play button, speed, nothing ». `Regard` : `play` (⏸/▶, `toggle_run`, barre d'espace), `speed`
(attente par image : 0, 60, 250, 800, 2000 ms), `replay` (`_replay`, `_replay_step`). `feed` appelle `_wait_here` :
dans le fil du calcul seulement (jamais dans celui de la fenêtre), il retient `runner` (le fil qui nourrit la vue),
attend avec sa pause (`paused`) s'il en a une, sinon avec celle de la vue, puis le temps de la vitesse ; il rend la
main dès que le calcul doit s'arrêter (`stop`, interruption, `Regard.stop`). Test : `test_regard.PlayPauseSpeed`.

### 1.25.11 — publier une version, écrit et outillé (19 décembre 2026, pré-version sur le site)

Seb : « improve all the atelier primordial workflow and details ». `PUBLIER.md` ; `outils/version.py` (`changes`,
`apply` ; `--ecrire`, `--publiee`) ; `outils/tests.py` (`share` : les fichiers de tests répartis par durée sur les
cœurs, durées dans `outils/tests_durees.json`, ignoré par git) ; `outils/tout_en_un.py` (remplace un script gardé hors
du dépôt ; `devkit/kits/tout_en_un.json`) ; `outils/avant_publication.py` (`checks`) ; `outils/notes_de_version.py`.
`tournoi.entry_of` lit aussi une piste (`pistes/Pnnn/reglages.json`) et un monde d'un jour (`jour:date:numero:univers`) ;
`banc_kit.choose`, `tick_only`, `code_of` ; `prises.plug` ajoute ce qui manque au lieu de prendre le premier ; Miroirs
a son `take`. `parcours.Quiet` ; `test_kits_banc` dans le parcours ; `prises.note_of`. Le zip joint à la version
GitHub 1.25.7 était celui d'essai : `avant_publication.py --zip` l'attrape désormais. Plantage trouvé en lançant les tests deux à
deux sous charge : `apercu.Preview.stop` lâchait au bout de 5 s un fil encore en marche (« QThread: Destroyed while
thread is still running », puis arrêt du programme). `primordial/app/fils.py` enveloppe `QThread.start` : chaque fil
est gardé jusqu'à sa fin, `end_all` (atexit) arrête et attend ceux qui tournent encore ; `Preview.stop` attend 300 ms. Seb : « nothing should open »,
« add a kit to a main window ». `primordial/app/onglets.py` (`HOST`, `show`) ; `Poste.dock`, `undock`, `put_on_desk`,
`_Undock`, `place`/`set_place`, `fill_menu` (où le poser, les outils, les kits par prise), `open_tool(key, place)` ;
`threads_of` (un fil ou un processus gardé sous un nom de `RUNNERS` apparaît dans la bande, avec Arrêter) ; les sites
convertis : `Window3D.bring`, la paillasse (imprimante, comparaison, chambres, planeurs, carte), `situations`,
`vivant` (recherche, banque, bibliothèque), `window` (base, hypercube, écosystème), `modeles` (`bench_here`, fenêtres,
boîtes, monde vivant dans cette fenêtre), `accueil` (`window`, `look`).

### 1.25.9 — où se branchent les kits, et neuf de plus (19 décembre 2026, version d'essai)

Seb : « All », puis « we need to figure out where the kit plug (multiple each time with its rules) ». Les prises :
`TOOL['prise']` vaut `planeur`, `monde`, `recette` ou `essai` ; `primordial/app/prises.py` (`kits_for`, `rules_of`,
`plug`, l'onglet `Hub`) ; bouton « Demander à un kit… » de l'onglet Planeurs (`ask_kit`). L'établi
`primordial/app/banc_kit.py` : `setting`, `grown`, `clone`, `run_on`, `run_world`, `Tracker`, `speed`, `heading`,
`travels`, `ball_like`, `spectrum`, `Batch`, `Panel`, `ends`. Un kit bâti dessus donne `TOOL`, `jobs(how, mode)` et
`VERDICT` : c'est ce qui permet à `confirmer` de refaire ses travaux à dt/2 et en grille fine. Kits : `invite`,
`temoin` (`surrogate` : mêmes corps, canaux retirés au hasard au même grain), `pouls` (`period_of`),
`coup_de_pouce` (`nudged`), `blessure` (`wounded`), `masse`, `lignee` (`Node`, passe par `Paillasse.open_from`),
`gaz` (`turned`, `places`, `gas`), `confirmer` (`verdict`). Tests : `tests/test_kits_banc.py`. 1.25.10 : les deux autres
prises dans la fenêtre (`Poste.kit_actions` : le menu d'un monde qui tourne ; `banc_kit.Panel.ask_confirm` : un essai fini).

### 1.25.8 — six kits pour poser des questions (19 décembre 2026, version d'essai)

Seb : « 4 is priority, 5 and 6. And all the others too. » Six kits, chacun dans `devkit/kits/<nom>/` avec sa note et
son test (`tests/test_ajouts.py`) : `vesicule` (`candidates`, `mask_of`, `cut`, `Sent` ; passe par
`espace_ouvert.open_start` et la paillasse), `echelle` (`draws_for`, `plan`, `within`, `rung_row`, `scale_changes`,
`tell` ; le nuage de départ comme témoin, le bruit de comptage comme garde-fou), `dessin` (`paint`, `start`,
`colours`, `cut_open`, `ranked`), `rencontres` (`bodies_of`, `path_back`, `motion`, `outcome`, `judge`, `page` ;
s'appuie sur `miroirs.build_mix`, qui accepte maintenant des corps déjà grandis et rend les caps de départ),
`fondu` (`ball_like`, `blend`, `tip`, `reading`) et `naissance` (`spectrum`, `shape_change`, `first_low`, `clocks`).
`organites.inside` : la membrane se juge sur la peau (deux couches, trous comblés) et le cœur (la moitié intérieure
en profondeur), en matière ; le dessin peint est son test. Premiers essais (exploratoires) : Y015 voyage encore avec
97,5 % de boule, seule la boule pure reste immobile (une symétrie, pas un seuil) ; décollage aux pas 60 et 65 pour
les deux planeurs les plus rapides ; Y140 fait demi-tour dans le monde de Y015 dans trois rencontres sur quatre.

### 1.25.7 — passer à l'échelle, regarder dans les corps (19 décembre 2026 ; publiée le soir même : elle corrige 1.25.6)

Seb : « il faut passer à l'échelle, pour trouver des organites et des points d'inflexion », et « ajuster à la taille du
contenu, pas l'inverse ». `primordial/machine.py` (mesure : `measure`, `advice`, `cost`, `side_for`), bouton de
l'onglet Nuages. `primordial/organites.py` : `inside` (creux, membrane, organites), `Inflexions`. Le kit
`corps_vivant` les montre, regarde aussi un nuage, et dit la taille que demande le contenu. `app/mur.py` : l'outil « Tout voir » (une cellule par simulation, un seul fil qui dessine, accéléré, ⤢) ; touches 1 à 9
et ★ (`poste.eventFilter`, `keep_layout`) ; `regard.Window3D` se cache au lieu de se détruire (`end()` pour de bon) ;
`poste.crash_log` (`atelier_journal.log`) ; kit `devkit/kits/bruit/` (bruit et vitesse). Dessin de Seb du 19
décembre : contour jaune, treillis violet, petite pièce verte. Le site reste à 1.25.6 : rien de plus récent n'y va.

### 1.25.6 — la version publiable, archivée sur Zenodo (19 décembre 2026)

**Archivée sur Zenodo**, nouvelle version de la fiche de 1.22.0, avec tout le kit et le kit de développement 1.2.2 : le
registre des planeurs (`planeurs/`) et les pistes P001 à P021 (`pistes/`), chacun avec sa graine, y sont datés.
Pour citer le logiciel : S. Rouxel (2026). *Atelier primordial* (version 1.25.6). Zenodo. doi:10.5281/zenodo.25046240
(ce DOI couvre toutes les versions). Pour reproduire exactement l'article et les études scellées 6 à 10 : la version
1.22.0, doi:10.5281/zenodo.25046241. Le moteur est le même dans les deux.
Le manuel refait en anglais et en français (`outils/captures_manuel.py` prend maintenant les écrans de la fenêtre de
1.25, de ses outils et du kit Miroirs, dans la langue choisie ; `outils/manuel/build_manual.py ... --fr`). Le guide
`devkit/BUILD_ON_TOP.md` et deux nouveaux kits d'exemple : `devkit/kits/vitesse/` et `devkit/kits/corps_vivant/`
(corps creux par `binary_fill_holes`, seuils proposés). `app/flow.py` : la mise en page qui passe à la ligne, pour la
bande du haut et la rangée d'outils de la paillasse. `outils/empreintes.py` : `EMPREINTES.txt`.

### 1.25.5 — chaque bouton 3D ouvre une vue 3D, dessinée plus vite (19 décembre 2026)


Retour de Seb sur 1.25.4 : appuyer sur 3D n'ouvrait pas de vue 3D. `app/regard.py` : `picture` (même image que
`films.volume_picture`, à un ton près sur 255, 3 à 5 fois plus vite : seuls les rayons qui traversent la matière et les
échantillons près d'elle sont calculés), `shrink_matter` et `shrink_rgba` (un cube de plus de 128 réduit avant d'être
dessiné), `ask_picture`, `Window3D`. Le Drawer ne dessine rien quand la vue est cachée et se repose trois fois le temps
d'une image quand elle tourne seule. `paillasse.view3d`, `poste.window3d`, `poste.see_live`, `onglet_robustesse.see`,
le nuage : tous passent par `Window3D`. Le moteur n'a pas changé.

### 1.25.4 — mélanger des planeurs, une bande qui montre tout, une bibliothèque qui trie (19 décembre 2026)

Retours de Seb sur 1.25.3 : on ne pouvait pas mélanger deux planeurs, la bande cachait les processus dès qu'il y en
avait plus de quelques-uns, deux boutons 3D dont un seul marchait, la bibliothèque ne distinguait pas le déjà-gardé du
prometteur. `devkit/kits/miroirs/miroirs.py` : `grown` (la pipette : le corps formé dans son monde), `turned`,
`build_mix` (monde de l'hôte, règle de l'invité plantée par `univers3d.plant`), `measure_mix`, `Steady`.
`app/poste.py` : `Flow` (les pastilles passent à la ligne), `see_dish`. `app/bibliotheque.py` : `potential` (une
proposition), filtres et tri. Le moteur n'a pas changé.

### 1.25.2 et 1.25.3, versions d'essai non publiées — bien voir, et un kit qui se vérifie lui-même (19 décembre 2026)

1.25.3 : la même chose en un seul téléchargement tout-en-un (kit, kit de développement 1.2.2, onglet Miroirs).

La leçon de 1.25.0 : une fenêtre peut passer ses tests chez celui qui la fait et échouer chez vous. Le kit porte donc
son parcours (`primordial/parcours.py`, `raccourcis/VERIFIER_CE_KIT.cmd`, `./atelier-primordial.sh parcours`) : le sceau du moteur, la
fenêtre, chaque outil ouvert tour à tour avec un dossier temporaire, puis les vérifications de la fenêtre ; le texte est
gardé dans `parcours_dernier.txt`. Les vues 3D suivent et cadrent la matière et se tournent à la main
(`app/regard.py` : vue 3D, trois vues plates, courbes, moments gardés). Les vidéos demandent leurs options. Le kit
Miroirs (`devkit/kits/miroirs/`) est le premier kit bâti sur Regard. Le moteur n'a pas changé.

### 1.25.1 — la fenêtre de 1.25, corrigée et terminée (19 décembre 2026)

1.25.0 ne fonctionnait pas correctement (l'espace ouvert ne s'ouvrait pas pour les pistes, une boîte en espace ouvert
s'arrêtait, fermer le monde vivant arrêtait les boîtes, la barre scintillait) : elle reste sur le site comme exemple de ce
qu'il ne faut pas publier. 1.25.1 corrige tout et ajoute l'aperçu 3D, l'espace ouvert à côté de la liste, « Mes mondes
minés », la barre en couleurs avec ses menus, les préréglages de robustesse (`primordial/robustesse.py`), l'export en zip
et les vidéos de boîtes. Le moteur n'a pas changé.

### 1.25.0 pré-version — une fenêtre, tous les outils en onglets (18 décembre 2026, mise à jour de 18 h, heure de France)

Pour les testeurs, pas archivée ; le moteur n'a pas changé (même empreinte qu'en 1.22.0).

- **Une fenêtre** (`primordial/app/poste.py`), ouverte par `Atelier primordial.cmd` sans argument. Planeurs, Boîte de
  Petri, Monde vivant d'abord, dans cet ordre ; **+** pour le reste ; ⧉ pour sortir un onglet.
- **En haut, tout ce qui tourne** : chaque simulation de chaque onglet, son pas, son temps par pas, une pause.
- **Réglages** : dessin GPU ou processeur ; cœurs (vérifié : 1 ou 2 cœurs, mêmes nombres au bit près) ; outils de
  départ ; stockage Léger, Normal (par défaut), Complet.
- **Onglet Planeurs** : catalogue, pistes, pistes écartées ; un mineur pour l'espace du jour (100 univers).
- **Onglet Études** : 1 à 10 (7 non divulguée), protocoles, sceaux, DOI ; relance des études 6, 8, 9, 10. Les programmes
  et données des études 9 et 10 sont dans le kit, à l'octet près comme scellés.
- **Onglet Films** (`primordial/films.py`) : un planeur ou les meilleurs du jour dans un seul MP4, rejoués comme le
  contrôle du tournoi ; les vues côte à côte, chacune dans sa boîte, la première en grand ; Discord (720p, 20 Mo),
  Discord Nitro Basic (1080p, 50 Mo), HD, 4K.
- **Onglet Nuages** (`primordial/nuages.py`, `python -m primordial nuage`) : un monde immense parti d'un nuage diffus
  de matière, tiré d'une graine ; environ 790 octets par case (128 : 1,7 Go ; 256 : 13 Go). Pour les grosses machines.

### 1.23.0 et 1.24.0 bêta — l'espace ouvert, les pistes, le tournoi (17-18 décembre 2026)

Une bêta à essayer, pas encore archivée ; le moteur n'a pas changé (même empreinte qu'en 1.22.0).

- **1.23 : des boîtes sans murs** (`primordial/espace_ouvert.py`). La boîte n'est calculée qu'autour du corps et le suit.
  `raccourcis/ESPACE_OUVERT.cmd` ouvre la paillasse avec les quinze planeurs dont les réglages et les graines sont publics
  (doi:10.5281/zenodo.25317469), ou tout monde de l'étude 10 par son code ; chacun part comme dans l'étude. Toutes les
  boîtes ont le même côté : le même zoom. Avant que le corps ne quitte la zone du milieu, un point de reprise est écrit
  (`reprises/`), puis la boîte se recentre ; « Rouvrir… » le reprend, toujours en espace ouvert.
- **1.24 : les boîtes et la carte.** « En espace ouvert » sur n'importe quelle boîte ; « Une boîte par morceau » quand
  un corps s'est séparé ; « Dessiner une boîte » sur l'image ; la « Carte des chemins », vue de dessus et de côté, avec
  des anneaux ; chaque chemin est aussi gardé dans `chemin.csv`.
- Vérifié : le départ de chaque planeur est la boule de l'étude 10, case pour case ; sur 3 000 pas, les distances sont
  celles des essais archivés (Thalia 196,9 et 196,9, Itheoma 97,5 et 97,5) ; la matière est comptée à 1e-8 près. Recentrer
  ne change rien à la physique, à l'arrondi près (1e-15) ; avec plusieurs espèces, le hasard qui choisit l'espèce d'une
  case retombe autrement (même loi, autre tirage). `tests/test_espace_ouvert.py`.
- Limites (PROPOSITIONS) : seules la matière et ses règles ; côté 48, zone de 6 cases, bord de 2 ; une seule physique
  par boîte. Rien ici n'est déclaré vivant.
- **Les pistes** (`pistes/`, 18 décembre 2026) : chaque planeur possible, comportement ou rencontre vu dans les essais
  exploratoires depuis l'étude 10, avec ses réglages et graines (`reglages.json`), ses chiffres à chaque étape et sa
  vidéo. Quatre étapes : 1 vue une fois, 2 tient en espace ouvert, 3 tient au raffinement, 4 nommée au catalogue. Le nom
  vient de la règle par la recette fixe du kit (`especes.py`) ; celui qui l'a trouvée peut ajouter un nom de variété dans
  `pistes/noms_var.json`.
- **Le tournoi des planeurs** (`primordial/tournoi.py`, PROPOSITION) : une fiche d'environ 3 Ko par planeur (réglages du
  monde, graine de la boule). `CHERCHER_DES_PLANEURS.cmd` tire de nouveaux mondes depuis votre propre graine maîtresse et
  écrit une fiche pour chaque corps qui voyage. Les fiches s'envoient depuis le site (`tournoi.html`), en tickets GitHub ;
  une fois par jour, l'ordinateur du labo les vérifie toutes de la même façon (`TOURNOI_DU_JOUR.cmd` : espace ouvert,
  boîte de 48, 3 000 pas) et inscrit au registre (`planeurs/registre.json`) celles qui voyagent, avec le nom GitHub de
  celui qui l'a trouvée et la date d'envoi. Classements : le plus loin, le plus gros, depuis le début et par semaine.
- **Les paramètres du jour : le code fait loi.** Chaque jour UTC a un seul jeu de paramètres globaux, calculé par le code
  à partir de la date et de la génération du modèle (`python -m primordial tournoi parametres`) : graine maîtresse du jour,
  espace de graines (mondes 0 à 999), nombres de la vérification. Une fiche du jour n'est que sa date et son numéro de
  monde ; seules ces fiches comptent au classement du jour. Chaque génération des modèles Rouxel Lenia a son moteur, donc
  ses espaces de graines et ses classements ; la génération 1 est le moteur scellé de l'étude 10.
- **Dans le navigateur** (`miner.html`) : le même Python, moteur scellé inchangé, tourne chez le visiteur (Pyodide) et mine
  l'espace du jour, avec le corps en 3D, canal par canal, et son chemin. C'est un aperçu : seul le passage du jour compte.
- **Chaque corps a sa page** (`corps.html`), nommée par les 12 premiers caractères de son empreinte, avec les notes de
  ceux qui l'ont fait tourner (`planeurs/notes.jsonl`). Un monde déjà publié par le labo n'est inscrit pour personne d'autre.

### 1.22.0 — un seul fichier pour commencer, une icône (10 décembre 2026)

- **Un seul fichier à double-cliquer en haut du dossier** : `Atelier primordial.cmd` sous Windows (il remplace `LANCER.cmd`,
  `KIT.cmd` et `ATELIER.cmd`, garde toute la préparation d'`ATELIER.cmd` : Python, winget, `.venv`, `installation.log`, et
  ouvre le lanceur sans console) ; `./atelier-primordial.sh` sous macOS et Linux (l'ancien `kit.sh`).
- **Les quinze raccourcis** (`MONDE_VIVANT.cmd`, `MODELES.cmd`, `ETUDE_6.cmd`…) sont dans `raccourcis/` et font la même chose
  qu'avant ; `raccourcis/ATELIER.cmd` ouvre la fenêtre de l'atelier. Les études et les tâches écrivent dans leur console et
  attendent une touche à la fin.
- **Les notes et le registre** sont dans `docs/` (`ATELIER_PRIMORDIAL.md`, `FUNCTIONS_1.22.0.md`, `AVANT_LA_SORTIE.md`,
  `PLAN_REPRISE.md`, `CONCEPT_TESSERACT.md`, `ETUDE_PROMPTS.md`, `RESULTATS_0_4.md`). Les protocoles de recherche et
  `SCEAU_ETUDE_6.txt` restent en haut : le code scellé et `verifier.py` les lisent là.
- **L'icône** (un monde en voxels dans son cube) : dans la barre de titre et la barre des tâches de chaque fenêtre, et un bouton
  du lanceur, Fichier, Raccourci sur le bureau, qui pose un raccourci avec l'icône (Windows et Linux).
- **Pas essayé sous Windows** : les fichiers `.cmd` (seule leur forme est vérifiée), l'icône dans la barre des tâches et le
  raccourci sur le bureau.

### 1.21.0 — l'étude n° 6 : CRISPR, CRISPR sans naissances, et un témoin qui fait naître autant de règles

Demande du propriétaire, après la prépublication (doi:10.5281/zenodo.24850515) : faire le test qu'un relecteur
demanderait d'abord. Quand CRISPR répare une coupe par un ajout, il fait naître une nouvelle règle : la hausse de
diversité des études n° 4 et 5 pourrait venir seulement de ces règles en plus. Protocole écrit avant toute graine :
`PROTOCOLE_RECHERCHE_6.md`.
- **Un double-clic sur `ETUDE_6.cmd`**, et c'est tout. 18 départs joués quatre fois : sans CRISPR, avec CRISPR,
  CRISPR sans ajout (aucune règle ne naît), et un témoin qui refait au même pas autant d'ajouts sur autant de cases,
  sans guides. 72 mondes de 40, 800 pas, en aveugle. Plusieurs heures : on peut fermer la fenêtre et relancer, ça
  reprend où ça s'est arrêté. À la fin, le verdict écrit d'avance est dans
  `Documents\Atelier primordial\etude6\RESULTATS_ETUDE_6.md`.
- Le sceau (empreintes du protocole, des scripts et de la clé) est écrit avant le premier monde ; les mesures sont
  figées et leur empreinte notée avant d'ouvrir la clé. La console dit « monde k sur 72 », jamais le code.
- Fichiers nouveaux : `primordial/etude_crispr6.py`, `primordial/temoin_ajouts.py`, `tests/test_etude_crispr6.py`,
  `ETUDE_6.cmd`. Les mesures sont celles des études n° 4 et 5, inchangées.
- **Essayé ici** : les tests sur de tout petits mondes (16, 40 pas), la chaîne entière de la clé au verdict, le
  témoin (la matière ne bouge pas, une lettre ajoutée à une place de Cas9, le bon parent), le bras sans ajout (zéro
  règle née par CRISPR), le refus sans sceau, le refus si une mesure change. Aucun vrai monde de l'étude n'a tourné
  ici. **Pas essayé sous Windows** : `ETUDE_6.cmd`, et la durée réelle sur ton PC (ici, un monde de 40 sur 800 pas
  prenait environ 70 s, donc 72 mondes autour d'1 h 30 ; ton PC peut être plus lent).

### 1.20.1 — les boîtes d'un monde à règnes choisis tournent

**Erreur corrigée.** Une boîte coupée dans un monde où seuls certains règnes sont permis (plantes, champignons,
mangeurs) s'arrêtait dès son premier pas : « ValueError : The truth value of an array with more than one element is
ambiguous ». C'est arrivé au propriétaire le 4 décembre (substrat complet, milieu pauvre). La liste des règnes,
relue depuis les réglages, devenait un tableau de mots, et le programme ne savait pas dire si ce tableau était vide.
Elle reste maintenant une liste. La même faute empêchait de **reprendre un monde à règnes choisis** depuis un point de
reprise : c'est corrigé aussi. Un test refait le cas : il échouait avant, il passe maintenant.
- Quand une boîte s'arrête sur une erreur, elle dit maintenant le fichier et la ligne, et son `evenements.txt` garde
  toute la trace : envoyez-le si cela arrive.
- **Essayé ici** : 301 tests passent.

### 1.20.0 — la grande paillasse, les chambres, la mémoire des 5 minutes

**La paillasse prend 48 boîtes** (au lieu de 6). Chaque boîte est une vignette dans une grille qui défile : son
image, son nom, son pas et son état. Un clic montre ses réglages à droite (substrat, milieu, température, copie sans
un partenaire, et les boutons). « Tout en pause » arrête toutes les boîtes d'un coup. **Proposition** : 48. Sur un PC
de 8 Go, beaucoup de grosses boîtes à la fois ralentissent chacune d'elles ; la mémoire utilisée par les 5 minutes est
affichée en haut.

**Pour chaque boîte** :
- **Vue 3D** : la boîte dans sa fenêtre, qui suit la boîte en marche ; la couleur se choisit (espèces, canaux…).
- **Copier** : une nouvelle boîte qui repart de celle-ci telle qu'elle est maintenant, avec un autre hasard.
  **Jumelle** : la même copie avec le même hasard ; c'est un témoin, elle doit faire exactement pareil.
- **Point de reprise** : l'état de la boîte maintenant, dans son dossier. **Rouvrir…** (en haut) remet n'importe
  quel point de reprise sur la paillasse, celui d'une boîte ou celui d'un monde en cube.
- **Contaminer…** et **Stériliser…** ouvrent les chambres sur cette boîte.

**La chambre de contamination** met quelque chose dans les mondes cochés (boîtes et monde vivant) : une **espèce de
la banque**, un **corps gardé** (une boîte ouverte ou un fichier `boite.npz`), un **motif gardé** (`motifs/` d'un
monde enregistré), une **structure cristallisée**, ou **un monde entier** (une boîte telle qu'elle est, le monde
vivant, ou un point de reprise). On choisit la dose et la place (près du corps, au centre, au hasard). La matière
ajoutée est comptée, comme avec la pipette, et les règles qui arrivent sont suivies. Un monde entier est mêlé case par
case, centre sur centre. Il faut le même nombre de noyaux et de canaux.
- Limite : un motif garde la matière totale de chaque case, pas ses trois canaux ; elle est partagée également entre
  eux.

**La chambre de stérilisation** arrête la vie dans les mondes cochés. Le **cœur des corps** (la matière dense
entourée de matière sur ses six faces) devient **roche** ; **tout le reste devient nourriture dure** dans le terrain,
à sa place. La matière devenue roche sort du compte, et c'est compté. Ce qui était sous la nouvelle roche (nourriture,
chaleur) part avec elle, compté aussi. Par défaut, l'état d'avant est gardé dans `sauvegardes/`, et la structure est
gardée comme **cristal** dans `cristaux/`.
- Un cristal sert de **terrain à un nouveau monde** (le menu « Terrain cristallisé des nouveaux mondes » dans les
  réglages du monde vivant, et « Terrain cristallisé » dans l'imprimante de structures), ou contamine un autre monde.
  Sa roche ne se pose jamais sur de la matière.

**La mémoire des 5 dernières minutes.** Chaque monde ouvert (le monde vivant et chaque boîte) garde en mémoire un état
par minute, les six derniers. Rien n'est écrit sans votre geste :
- **Garder les 5 dernières minutes** écrit, pour chaque monde ouvert, son état d'il y a environ 5 minutes et son état
  maintenant.
- **Tout sauvegarder** écrit tout ce qui est en mémoire : l'état maintenant, les six états gardés et, pour chaque
  boîte, ce qu'elle était au départ et son suivi.
- Les deux écrivent dans `Documents\Atelier primordial\sauvegardes\`, un nouveau dossier à chaque fois, avec
  `manifeste.json` (l'empreinte SHA-256 de chaque fichier). Les boutons sont dans la paillasse et dans les réglages
  du monde vivant (boîte « Mémoire, chambres, cristaux »).
- Juste après le lancement, la mémoire est plus courte que 5 minutes : le dossier dit de combien.

**Le monde vivant** passe aussi par la pipette (bouton « Monde vivant » de la paillasse : prélever au plus dense,
déposer au point des coupes), par les deux chambres, et « Copier une région vers la paillasse » met un cube autour du
point des coupes dans une nouvelle boîte. Limite : la pipette ne va pas encore dans une pile de pièces.

**Erreur corrigée.** Un monde vivant stérilisé, sans plus aucune matière, plantait (« IndexError »). Les parts des
espèces valent maintenant zéro dans un monde vide.

**Aussi dans cette version** (fait après la 1.19.1) : le détecteur de battement des boîtes demande au moins trois
cycles et un pic au-dessus du bruit rouge (« bat tous les 128 pas » était faux), et la mesure des poches fermées.

**Essayé ici** : 300 tests passent, dont 25 nouveaux (les chambres, la paillasse, le monde vivant). Sous Windows,
**pas essayé** : la vue 3D des boîtes avec la carte graphique (ici, la vue de secours), les fenêtres de choix de
fichier, et 48 boîtes à la fois sur 8 Go.

### 1.19.1 — la série de situations ne s'arrête plus sur deux vagues de nourriture

**Erreur corrigée.** Une série de situations s'arrêtait avec « ValueError : The truth value of an array with more than
one element is ambiguous ». C'est arrivé au propriétaire avec la graine 315360, situation 3, au pas 1 125. Deux
vagues de nourriture traversaient le cube en même temps. Pour retirer celle qui avait fini, le programme la comparait
aux autres vagues, et ces vagues contiennent des tableaux, que Python ne sait pas comparer ainsi. La vague finie est
maintenant retirée sans comparaison. Un test refait le cas : il échouait avant, il passe maintenant. La même faute
n'existe nulle part ailleurs dans l'atelier.
- Rien n'est perdu : les deux mondes faits sont dans leur dossier de série. La même graine refait exactement les
  mêmes 12 situations.
- La situation 3 de cette série a été rejouée ici jusqu'au pas 2 000, sans erreur.

**Banc de Petri, fait ici** (`resultats/banc_petri/RESULTATS_BANC.md`) : aucun des 12 corps ne bouge seul en boîte
(0 passage sur 48 ne remplit A1). Le double aveugle sur votre PC reste à faire (`BANC_AVEUGLE.cmd`).

### 1.19.0 — le banc de Petri en double aveugle, la recherche contre la dérive, films et pôles

**Le banc en double aveugle, chez vous.** Les 12 corps qui ont bougé dans les mondes ont été coupés au début de leur
fenêtre de mouvement. Chacun est posé seul dans une boîte de Petri 3D fermée, en 4 conditions : avec ou sans
partenaires (les règles que porte sa matière), avec ou sans ressources (nourriture partout). Cela fait 48 passages,
chacun sous un code (C123). La clé (code → corps, condition) reste chez Claude ; son empreinte SHA-256 est scellée
avec le protocole (`resultats/banc_petri/`).
- `BANC_AVEUGLE.cmd` : 8 passages par double-clic (environ 1 min chacun, plus pour les deux gros corps). Résultats
  dans `Documents\Atelier primordial\banc_aveugle\resultats` : un fichier par code, sans la condition. Envoyez le
  dossier zippé une fois les 48 faits.
- `BANC_VUES.cmd` : écrit les 48 boîtes codées comme points de reprise (environ 0,1 Go) dans
  `Documents\Atelier primordial\banc_aveugle\points`. Ouvrez-les dans le monde vivant avec « Reprendre depuis un
  point de reprise… » : toutes les vues, les coupes, les films. Éteignez la lumière et la gravité avant.
- Limite : à l'écran, la vue « nourriture » et les couleurs des espèces laissent deviner la condition. L'aveugle
  tient sur les étiquettes et sur la mesure (automatique, A1 dans la boîte).

**Ce que le banc a déjà dit ici.** Le corps qui allait contre la dérive (recherche relative, essai 3) ne bouge pas
seul en boîte : 0,26 rayon en 1 000 pas, droiture 0,44. Son mouvement venait du reste de la matière. Les autres :
voir `resultats/banc_petri/RESULTATS_BANC.md`.

**Recherche contre la dérive** (`cherche_relatif.py`). Le score se calcule sur le chemin du corps moins la dérive du
centre de toute la matière. Les essais ont la taille de la réplication (cube de 40, 1 200 pas), parce que les essais
courts de la première recherche cachaient la dérive. Pas encore dans la fenêtre « Chercher des planeurs… ».

**Second critère de réplication, R2** (`replication_relative.py`, scellé avant les données). A1 mesuré par rapport à
la matière et non plus à la grille : le témoin de dérive compare des longueurs sans regarder les directions. Le
critère d'origine reste le principal. Quel repère fait foi est à décider par le propriétaire.

**Réplications du 4 décembre** (dans `resultats/`) : les deux candidats de la recherche guidée, 0 sur 10 chacun ;
Lagune › 49, trouvé sur votre PC, 1 sur 10 (A1 seul : 4 sur 10). Le candidat a été reconstruit exactement depuis la
graine 361520. La recherche refaite ici a divergé à l'essai 32 : la droiture y valait 0,675, contre 0,72 sur votre PC.

**Films et pôles dans l'Écosystème mixte** (`plis.py`, scellé) : P1, P2a et P2b ne sont pas soutenues. Les petits
mouvements de 40 pas sont les planeurs de Bays posés au départ.

Pas essayé sous Windows : les deux nouveaux lanceurs et les points de reprise des boîtes.

### 1.18.2 — un disque plein, dit clairement

**Correction d'une erreur de la 1.18.1.** La 1.18.0 ne s'installait pas sur le PC du propriétaire. J'avais supposé un
PySide6 incomplet ailleurs sur le PC, sans avoir vu le journal. Le journal disait autre chose : « No space left on
device ». Le disque était plein, et pip n'avait pas la place de déballer PySide6. La 1.18.1 n'y changeait rien. Le
propriétaire l'avait vu avant moi.

- Avant de télécharger les bibliothèques, `ATELIER.cmd` vérifie maintenant la place libre (`outils/verifier.py --place`).
  S'il reste moins de 1,5 Go, il le dit et s'arrête : « Disque plein : il reste X Go… ».
- Ce qui prend souvent la place : chaque dossier de version a son propre `.venv` (numpy et PySide6, environ 0,5 Go). Les
  `.venv` des anciennes versions peuvent être supprimés sans rien perdre : ce ne sont que des bibliothèques
  téléchargées. Les mondes, eux, sont dans `Documents\Atelier primordial\mondes`.
- Gardé de la 1.18.1 : l'espace `.venv` ne voit plus les bibliothèques installées ailleurs sur le PC (plus sûr, sans
  changer la place prise). Si une installation échoue, la fenêtre montre les 25 dernières lignes du journal (par Python ; la 1.18.1 le faisait
  par PowerShell, ce que la règle d'origine du lanceur interdit).
- Proposé, pas fait : un seul espace de bibliothèques pour toutes les versions (environ 0,5 Go économisé par version),
  mais l'atelier installerait alors quelque chose hors de son dossier. À décider par le propriétaire.
**Pas essayé sous Windows.**

### 1.18.0 — les deux candidats en scénarios, la réplication par double-clic, la chaleur qui se perd

Demandes du propriétaire : « la dernière version en téléchargement avec les scénarios » ; « dans des petits batch » ;
« la chaleur se perd » ; « j'ai vu des mouvements, mais pas des mouvements visibles sur aussi longtemps ».

**Les scénarios.** Dans la liste des mondes du monde vivant, après les neuf : « Scénario : candidat planeur (variation
d'Essaim) » et « (variation de Lagune) ». Ils démarrent comme dans la recherche qui les a trouvés : murs ouverts, quatre
taches de matière au hasard, rien qui pousse (ni gravité, ni moteur, ni lumière, ni ébullition, ni nourriture, ni
terrain). Vérifié : pour une même graine, le monde est le même, case pour case, que dans la recherche.
**Pour voir le mouvement** : il est lent. Le grand corps de la variation d'Essaim fait environ 1,8 case par 100 pas,
les petits corps de la variation de Lagune 0,4. À l'écran, cela se voit sur des centaines de pas, pas d'un coup d'œil ;
un film accéléré le montre mieux. Et sur deux graines sur trois du premier contrôle, aucun corps n'avançait.

**La réplication** (`REPLICATION.cmd`, double-clic) : le protocole scellé du 4 décembre
(`resultats/replication_planeurs/PROTOCOLE_REPLICATION.md`, SHA-256 12084cec…). Chaque double-clic fait un lot de deux
graines (quelques minutes à quelques dizaines de minutes selon le PC), écrit un nouveau fichier dans
`Documents/Atelier primordial/replication/`, jamais par-dessus, et affiche le compte. Pour chaque candidat : 10 graines
nouvelles, gravité coupée ; un corps compte s'il remplit A1 et si toute la matière du monde a bougé de moins du tiers de
son déplacement ; le candidat se réplique s'il y a un tel corps dans au moins 5 graines sur 10. Envoyez le dossier
zippé pour le compte rendu. La même réplication tourne aussi de mon côté.

**La chaleur peut se perdre.** Nouveau réglage dans « Nourriture et chaleur » : « Chaleur perdue (part par pas) ». À 0,
rien ne change. Au-dessus, une part de la chaleur quitte le monde à chaque pas, comptée avec la chaleur rayonnée (le
total moins la lumière entrée plus la chaleur sortie reste le même). Ainsi la lumière n'est plus toute rendue en
nourriture : les plantes pourraient compter. Pas encore mesuré : il faudra refaire la comparaison des règnes avec de la
chaleur perdue, protocole écrit avant.

**Pas essayé sous Windows.**

### 1.17.0 — les corps qui avancent, la chasse par règnes, la recherche guidée

Demandes du propriétaire : « trouver des créatures de Bays et de Chan chez moi » ; « plus petit, ils vivent dans des
mondes très durs » ; « mes créatures réagissent à leur environnement » ; quatre modes de chasse (champignons, amibes,
plantes vertes avec lumière, ensemble ou séparés) ; « des écosystèmes où seuls certains règnes sont permis : qu'est-ce
qui change ? » ; « garde le but, résous les créatures qui bougent ».

**Le détecteur de planeurs** (`primordial/planeurs.py`, critère A1 du carnet, seuil choisi par le propriétaire). Un corps
suivi 1 000 pas « avance » si son centre va au moins à un rayon, assez droit (droiture ≥ 0,7), sa matière stable à
20 % près. Pour chaque corps qui avance : il suit la nourriture, la chaleur, la lumière, ou rien (« planeur »). Un
corps qui fait le tour du monde n'a pas de centre et n'est pas suivi. Il tourne dans tous les mondes, sans réglage.

**Ce qu'il a trouvé** (protocole scellé, `resultats/chasse_planeurs/`) :
- Témoin de Chan réussi : deux de ses créatures 3D qui avancent sont vues, aucune de celles qui restent sur place.
- **Les neuf mondes : aucun planeur (0 sur 27 mondes).** Leurs corps bougent en se déformant et en échangeant de la
  matière, jamais droit avec une matière stable.

**La recherche guidée** (`primordial/cherche_planeurs.py`, `resultats/recherche_planeurs/`) : 180 essais de physiques,
puis A1 sur les onze meilleures. Deux variations (d'Essaim et de Lagune) font avancer un corps droit avec une matière
stable, mais sur une graine sur trois seulement : c'est possible dans cette physique, pas encore fiable. Neuf
« candidats » sur onze n'ont pas tenu : un essai court sur un seul monde trompe. Chaque essai est maintenant noté sur
deux mondes.

**Sur votre PC** : dans la fenêtre des paramètres, section Chasse, « Chercher des physiques où les corps avancent », ou
« Chercher des planeurs… » dans la fenêtre des situations. Rien n'est écrit avant « Lancer la recherche » (dossier
`Documents/Atelier primordial/planeurs/`). « Vérifier A1 » teste une physique pour de bon ; « Garder ce monde » l'écrit
dans `mondes_trouves/`, et le monde vivant la montre après les neuf mondes au lancement suivant.

**Les règnes** (`primordial/regnes.py`). Le règne d'une règle vient de ses nombres : *plante* (chlorophylle), *champignon*,
ou *mangeur* (ni l'un ni l'autre). Dans un monde à règnes permis, les règles qui n'en sont pas sont redessinées au
départ, et toute règle née plus tard hors de ses règnes est refaite depuis son parent. Une espèce plantée à la main
n'est jamais changée. La matière n'est jamais touchée.

**Les modes de chasse** (fenêtre des paramètres, section Chasse) : Champignons, Amibes, Plantes vertes, Tous ensemble,
Séparés (une pile de trois cubes, un règne par cube, murs perméables, la lumière en haut). Chaque mode lance un nouveau
monde avec la physique actuelle, et la fenêtre montre la matière de chaque règne et les corps qui bougent.

**Ce qui change d'un écosystème à l'autre** (protocole scellé, `resultats/regnes/`) : neuf mondes × 2 graines, sept
ensembles de règnes avec la même physique et la même graine, lumière par le haut, champignons, terrain.
- Les plantes ne donnent **pas** plus de matière vivante (p = 0,88). Raison probable : dans ce monde, la chaleur
  refroidit en nourriture, donc toute la lumière finit en nourriture, avec ou sans chlorophylle.
- Les champignons laissent **moins** de nourriture libre (p = 0,013) : ils prennent la matière qui se défait.
- Pistes à tester : les mélanges de règnes semblent tenir plus de matière, et les trois règnes ensemble ont le plus de
  divisions durables.

**Propositions** : tous les seuils de `planeurs.py` (sauf le rayon, choisi par le propriétaire), de `cherche_planeurs.py`,
de `regnes.py` ; ce que chaque mode règle. **Pas essayé sous Windows.**

**Une question en attente** : « sauf les briques, contre les autres ». Qu'est-ce que les briques ?

### 1.16.0 — le monde géant : une grille de 4 × 4 cubes

Demande du propriétaire : « une version gigantesque comparée à la nôtre, mais encore petite par rapport aux
ordinateurs de recherche », sur son PC (8 Go de mémoire). Son choix : 16 cubes de 48 posés à plat en grille 4 × 4,
soit 1,8 million de cases, seize fois un cube de 48.

**Où** : fenêtre des paramètres, section de la pile, « Hauteur de la pile » → « Grille 4 × 4 : 16 cubes à plat ».
- La pièce du bas donne la physique de toutes les pièces, ou bien, case cochée, chaque pièce prend l'un des neuf
  mondes à tour de rôle.
- « Pièces qui commencent avec de la matière » : de 1 à 16, tirées au hasard ; les autres commencent vides, et la
  grille va plus vite tant qu'elles le restent.
- Le côté des cubes se choisit comme pour une pile ; l'atelier refuse ce que la mémoire du PC refuse. Seize cubes de
  128 ne tiennent pas dans 8 Go.
- « Commencer la pile (ou la grille) ».

**Comment c'est fait** (`primordial/grille.py`) : la grille est à plat, le haut de la vue 3D reste le haut (la
gravité tire vers le bas comme dans un cube). Les six faces extérieures sont fermées. Chaque pièce garde sa
physique, ses échanges, son terrain. Les murs entre pièces voisines sont tous du même genre : *fermé* (rien ne
passe), *perméable* (nourriture et chaleur passent), *ouvert* (la matière passe et vit ensuite selon la physique de
la pièce où elle entre). La lumière, la gravité, l'ébullition et le moteur marchent sur toute la grille ; le moteur
tourne au centre de la grille.

**Ce qui manque dans cette version** :
- pas de mur « sensible » (choisi, il devient fermé, et la fenêtre le dit) ;
- chaque pièce ne sent qu'elle-même, même à travers un mur ouvert : un corps à cheval sur un mur ouvert sent
  chacune de ses moitiés dans sa pièce. Proposition, à changer si cela compte ;
- les murs de la grille ne sont pas dessinés dans la vue 3D.

**Vitesse et mémoire, mesurées ici** (sans SciPy, 2 cœurs) : 16 pièces pleines, 2,7 s par pas ; 4 pièces pleines
sur 16, 1,1 s par pas ; 1,9 Go de mémoire au plus. Une pile de 2 cubes de 48 fait ici 0,36 s par pas. Sur votre PC,
d'après vos captures, comptez 4 à 7 fois plus, donc peut-être 10 à 20 s par pas avec 16 pièces pleines : à mesurer.
Les pièces vides ne sont pas calculées, et quand les murs retiennent la matière, elle est déplacée pièce par pièce :
c'est exact, un test vérifie les mêmes pas sans ces raccourcis.

**Vérifié** : une grille d'une seule pièce donne exactement les pas d'un cube fermé ; un mur fermé garde la matière
de chaque pièce ; la nourriture passe un mur perméable, la matière un mur ouvert ; rien n'est créé ni perdu avec
toutes les forces et la lumière (1e-11 au moins) ; un point de reprise reprend à l'identique ; mutations,
plantations et CRISPR restent dans leur pièce. 247 tests passent. Pas essayé sous Windows.

**Pas fait, proposé** : la simple précision. Avant d'en décider, un test peu coûteux : quelques mondes avec la même
graine, en double précision, en double précision poussée de 1e-12 (le hasard du chaos seul), et en simple
précision ; on compare les mesures, pas les cases.

### 1.15.1 — piles de 2 à 4 cubes, petits cubes, et le plan du monde géant

- Dans la fenêtre des paramètres, la pile se choisit maintenant de **2, 3 ou 4 cubes** (« Hauteur de la pile »), et
  le côté des cubes d'une pile peut descendre à **16 ou 24** cases. Quatre cubes de 16 font une tour de 16 × 16 × 64,
  très rapide.
- **Le monde géant n'est pas dans cette version.** Le propriétaire a choisi une grille de 4 × 4, soit 16 cubes de 48
  (1,8 million de cases, 16 fois un cube de 48), pour son PC de 8 Go. Le plan de construction est écrit pour la
  suite dans `PLAN_REPRISE.md`, section 7. Seize cubes de 128 ne tiennent pas dans 8 Go.
- Pas essayé sous Windows.

### 1.15.0 — gravité, ébullition, moteur à pale, et les témoins

Demandes du propriétaire : « la matière qui bout et la gravité ? » ; « au milieu, un moteur moléculaire qui tourne
sans fin, qu'on allume, qu'on éteint et qu'on dirige : une pale rectangulaire » ; « simuler des choses ordinaires
avec nos modèles et voir si nos mesures sont loin, en rapport ». Ses choix : l'ébullition agite la matière sur place
et fait une vapeur qui monte ; la gravité tire tout pareil, ou selon le poids de chaque règle ; dans le grand monde,
les piles et les boîtes de Petri, au choix.

**Dans la fenêtre des paramètres du monde vivant, sous la lumière : « Forces ».** Tout se règle en direct.
- **Gravité** (`primordial/gravite.py`) : une poussée vers le bas de la vue 3D, en cases par pas. Ce monde n'a pas
  d'inertie : un corps tombe à vitesse constante, comme un grain dans le miel, pas de plus en plus vite comme une
  pierre dans l'air. « Lourds et légers » donne à chaque règle un poids entre 0,25 et 1,75, lu dans ses nombres.
  Un monde lancé avec la gravité a un sol et un plafond ; allumée en cours de route dans un monde ouvert, la matière
  qui sort par le bas revient par le haut.
- **Ébullition** : là où la chaleur d'une case dépasse le seuil, la matière reçoit une poussée au hasard (elle
  s'agite), et une part devient vapeur en emportant de la chaleur (l'endroit refroidit). La vapeur monte, s'étale,
  et là où il fait frais elle retombe en nourriture en rendant sa chaleur. Elle est comptée dans le total.
- **Moteur à pale** (`primordial/moteur.py`) : une pale rectangulaire solide au milieu du monde. Case « En marche »,
  sens direct ou inverse, axe (vertical ou l'un des deux horizontaux), vitesse en degrés par pas. La matière à deux
  cases de la pale est entraînée à la vitesse de la pale à cet endroit. À l'arrêt, elle reste où elle est. Décochée,
  elle disparaît.
- Les boîtes de Petri lancées ensuite prennent les mêmes forces. Dans une pile, le bas est la pièce du bas.
- Les points de reprise gardent la vapeur et l'angle du moteur.

**Rien n'est créé ni perdu** : testé avec les trois forces ensemble, écart d'environ 1e-15 ; un monde sans force
donne exactement les mêmes pas qu'avant.

**Les témoins** (bouton dans la même section, `primordial/temoins.py`) : huit situations dont on connaît la
réponse, dans un cube de 24, une dizaine de secondes. Résultats ici :

| Témoin | Attendu | Mesuré | Verdict |
|---|---|---|---|
| Chute : deux fois plus de force | 2 | 1,98 | proche |
| Chute : deux fois plus de temps (comme dans le miel) | 2 | 2,35 | assez proche |
| Chute : un corps deux fois plus gros (grain dans l'eau) | 4 | 1,07 | **loin** |
| Tri : lourds en bas | 1 | 0 | **loin** |
| Diffusion de la nourriture | 1 | 1,00 | proche |
| Ébullition : la vapeur monte | 1 | 0,87 | assez proche |
| Mesure d'une rotation connue | 1 | 1,00 | proche |
| Moteur : angle parcouru | 1 | 1,00 | proche |

Ce que les deux « loin » apprennent :
- **Pas de loi de Stokes.** Dans l'eau, un grain deux fois plus gros tombe environ quatre fois plus vite. Ici chaque
  case est tirée pareil : un gros corps tombe comme un petit.
- **Pas de tri comme l'huile et l'eau.** Deux règles mélangées, l'une lourde et l'autre légère : en 50 pas, la lourde
  a disparu. Une case prend la règle de la matière qui la gagne ; les règles ne sont pas conservées, la matière oui.
  « Lourds et légers » change donc qui gagne, plus que qui est en bas.
Ces deux différences avec notre monde sont à garder en tête avant de comparer un résultat de l'atelier à de la
biologie.

**Propositions** : toutes les valeurs de `gravite.py`, `moteur.py` et `temoins.py`.

**Pas essayé sous Windows. Pas encore** : le moteur dans les séries de situations ; des témoins de plus (pression,
flottaison d'un corps entier) ; les quatre modes de chasse (champignons, amibes, plantes, ensemble ou séparés) et
les écosystèmes où seuls certains règnes sont permis ; la « construction 16 × 16 × 16 ».

### 1.14.0 — situations automatiques : murs, trous, vagues, chaos, Bézier, et des séries de mondes

Demande du propriétaire : « des situations automatiques, des barrières, des trous ; autre chose qu'une matrice
pour remplir une matrice, c'est trop homogène : des vagues, du chaos, des courbes de Bézier ». Ses choix : les
formes dessinent les murs et leurs trous, l'endroit où la matière commence, la nourriture, la chaleur et la lumière ;
et il veut à la fois une série de mondes lancés à la suite et des événements en cours de route. Les simulations
tournent sur son PC.

**`SITUATIONS.cmd`** (double-clic) ouvre la fenêtre des situations :
- le nombre de mondes, les pas par monde, le côté du cube, la graine de la série (la même graine refait les mêmes
  situations) ;
- ce que les formes dessinent (murs, matière, champs) et quelles formes (vagues, chaos, Bézier) ;
- les événements en cours de route, oui ou non ;
- **Aperçu d'une situation** : trois plans par le milieu du cube (murs en gris, matière dans la couleur de sa règle,
  nourriture en vert, chaleur en orange). Rien n'est écrit ;
- **Lancer la série**, **Arrêter** (le monde en cours s'arrête au pas suivant, ce qui est fait est gardé).

**Les formes** (`primordial/situations.py`), chacune tirée de sa propre graine :
- *vagues* : quelques ondes qui traversent le cube et se rejoignent par les murs ouverts. En murs : des nappes là
  où une onde passe par zéro, trouées là où une autre est haute ;
- *chaos* : l'attracteur de Lorenz dessiné comme un tube, ou la suite logistique (x devient r·x·(1 − x)) calculée dans
  chaque case avec r qui varie dans le cube : ordonnée par endroits, chaotique ailleurs ;
- *Bézier* : des courbes en tubes, et des nappes courbes (carreaux de Bézier) percées de trous ronds.

**Leurs usages** : les murs (au plus 20 % du cube ; rien n'y entre, la lumière s'y arrête) ; la matière de départ
(au lieu de la grille de cubes, même quantité ; les règles prennent des bandes à tour de rôle) ; les réserves de
nourriture et de chaleur du terrain, libérées lentement, et parfois une fenêtre de lumière.

**Les événements**, chacun à un pas : *trou* (une boule de mur devient vide), *barrière* (une nappe de Bézier monte ;
la matière déjà là n'est pas retirée, elle peut seulement partir), *vague de nourriture* (un front traverse le cube ;
là où il passe, les réserves se libèrent dix fois plus vite), *lumière* (la fenêtre s'éteint, ou se rallume).

**Rien n'est créé ni perdu** : les murs changent seulement où l'on peut aller, la vague ne libère que ce que les
réserves contiennent, la lumière entrée et la chaleur sortie sont comptées. Testé avec tous les événements à la
fois : écart d'environ 1e-12.

**Ce que la série écrit** dans `Documents/Atelier primordial/series/` : un nouveau dossier par série, jamais écrit
par-dessus. Dedans :
- un dossier par monde, comme un monde vivant enregistré (réglages, mesures, événements, corps, divisions, motifs,
  point de reprise final), plus `recette.json` (la situation : elle refait le même monde), `debut.png` et `fin.png` ;
- `serie.csv`, une ligne par monde dès qu'il se termine : formes, événements, corps, divisions (et durables),
  fusions, motifs, organites, règles à plus de 1 %, part de la matière dans les corps, écart de conservation ;
- `serie.json` à la fin.

**Durée** : ici, un cube de 40 fait environ 10 pas par seconde ; un monde de 2 000 pas, 3 à 4 minutes. Sur votre
PC, sans SciPy, comptez peut-être deux fois plus : à mesurer avec une petite série d'abord.

**Propositions** : toutes les valeurs de `situations.py` et tout ce que `draw` tire (20 % de murs au plus, 12 % du cube
pour la matière de départ, épaisseurs, rayons des trous, vitesse de la vague, un à trois événements entre 20 % et
80 % du monde).

**Pas encore** : les piles de pièces ; ouvrir un monde d'une série dans le monde vivant avec ses événements ; le
protocole « amibe » sur ces mondes (en attente de votre accord sur les seuils).

### 1.13.0 — la banque de motifs : ce qui traverse les corps

Demande du propriétaire : « une banque de motifs, je peux en voir traverser les structures, comme des organelles ».

**Un motif** (`primordial/motifs.py`) : un petit groupe de cases qui se touchent, dont la matière porte une autre
règle que la règle principale du corps où il se trouve (son hôte). Il fait au moins 6 cases, au plus le quart de
son hôte, et les trois quarts de ses faces touchent son hôte. À chaque regard, les motifs sont retrouvés. Pour
reconnaître un motif, il faut la même règle (ou une règle qui vient d'en naître), et il doit être près de l'endroit
où il allait. Quand deux motifs pourraient être le même, il n'est pas deviné : il se termine. Un motif qui n'est pas
retrouvé reste suivi 25 pas.

**Ses mesures** :
- *parcours* : la ligne droite qu'il a faite dans son hôte, chaque bout moyenné sur un quart de ses regards ;
- *à travers sa matière* : son déplacement moins celui de la matière où il est (le courant à ses cases) : près de 0
  s'il est porté, grand s'il passe à travers ;
- *courant* : « porté par le courant », « onde » (il va bien plus vite que sa matière, ou ailleurs : la règle passe
  d'une case à l'autre et la matière reste), « entre les deux », « immobile » ;
- *traverse* : il est allé à travers sa matière plus loin que le rayon de son hôte, ou il est passé d'un corps encore
  là à un corps qui était déjà là.
Un **organite** : un motif suivi au moins 60 pas qui a fait au moins 4 cases.

**Trois erreurs trouvées en construisant, gardées ici** :
1. Additionner le chemin pas à pas comptait les tremblements comme un voyage. Un petit groupe tremble d'environ une
   case à chaque pas, parce que chaque case prend la règle de la matière qui la gagne, avec un peu de hasard. Regardé
   à chaque pas, cela donnait 330 « organites » à 159 cases par 100 pas. La ligne droite remplace la somme, et la
   mesure a été refaite avec un regard tous les 1, 5 et 20 pas : les vitesses concordent (5 à 13 cases par 100 pas).
2. Un hôte renommé par une fusion ou une division comptait comme un passage d'un corps à un autre.
3. Le parcours mesuré depuis le centre de l'hôte bouge quand un grand hôte change de forme ; d'où la mesure « à
   travers sa matière », qui ne dépend pas de ce centre.

**Dans le monde vivant** : la section « Motifs (organites) » de la fenêtre des paramètres ; la couleur « motifs »
(touche M : les motifs suivis dans leur couleur, le reste en gris pâle) ; la **banque de motifs** (touche O, ou le
bouton) : chaque organite gardé par un monde enregistré, avec son image (le plan qui contient le mieux son chemin, son
hôte et lui cernés de blanc, son chemin en jaune) et ses nombres. Chaque monde enregistré écrit ses organites dans
`motifs/` (un .json, un .png, un .npz par organite), jamais par-dessus.

**Une piste qui n'a pas tenu.** Sur deux mondes (Essaim, Bourgeons), les organites semblaient surtout des ondes de
règle, environ dix fois plus rapides que leur matière. Vérification avec un critère écrit et scellé avant de lancer
(`resultats/verification_ondes/`, SHA-256 576005a3…) : les 9 mondes retenus, 3 graines chacun, cube de 40, 800 pas.
Il fallait un rapport médian (vitesse du motif / vitesse de sa matière) d'au moins 3 dans les deux tiers des mondes
qui ont au moins 3 organites. Résultat : **4 sur 23**. **Ça ne tient pas.** « Onde » reste le mot le plus fréquent
(225 sur 385), mais dans les six premiers mondes, les organites vont à peu près au pas de leur matière, ou moins vite.
Ce qu'on voit sans l'avoir prévu (à tester plus tard, pas un résultat) : dans les trois mondes en boîte fermée
(Essaim, Bourgeons, Scissions lentes), ils vont 1,6 à 5,3 fois plus vite que leur matière et traversent plus souvent
leur hôte. Les deux premiers mondes regardés étaient justement parmi ceux-là.

**Propositions** : tous les seuils de `motifs.py`.

### 1.12.0 — rotations, spirales et peau des corps ; le film en mp4 réparé (pas essayé sous Windows)

Demandes du propriétaire : « je ne dessinais pas des cercles, je dessinais des spirales » ; « les flèches suivent
les contours, comme des cellules qui se tortillent » ; « on dirait des plis, des films d'eau ».

**Dans la fenêtre des paramètres, « Rotations et spirales ».** Pour les 8 plus grands corps, la moyenne de leurs
4 derniers regards :
- **le mot** : *tourne* (un cercle), *spirale vers le centre* ou *vers le bord*, *tire vers le centre* ou
  *pousse vers le bord* (les flèches vont droit au centre ou au bord), *immobile*, ou *réseau* ;
- **tour** : de combien de degrés le corps tourne à chaque pas, autour de son propre axe ;
- **flèches** : de combien de cases par 100 pas les flèches vont vers le centre ou vers le bord ;
- **pas** : l'angle de la spirale (0° : un cercle ; 90° : droit vers le centre ou le bord) ;
- **respire** : quand les flèches changent sans cesse de sens, vers le centre puis vers le bord ;
- **taille** : si le corps grandit, reste stable ou rétrécit vraiment (de combien de cases par 100 pas) ;
- **la peau** : *plis* (la surface du corps comparée à celle d'une boule de même volume : 1 pour une boule lisse,
  plus quand la peau est plissée ou le corps creux), *film* (la part des cases du corps qui touchent l'extérieur :
  100 % pour une feuille d'une ou deux cases d'épaisseur), *glissement* (la part du mouvement qui longe la peau
  plutôt que de la traverser : 50 % sans direction préférée, près de 100 % quand la matière glisse comme un film).

**Couleur « rotation »** (touche M) : à quelle vitesse le mouvement tourne sur place, case par case.

**Ce que montrent cinq mondes** (cubes de 48, pas 200 à 400, une graine chacun : un premier regard, pas un résultat) :

| Monde | Ce qu'on lit le plus | Flèches vers le centre | Taille réelle | Tour | Plis | Film | Glissement |
|---|---|---|---|---|---|---|---|
| Bourgeons | tire vers le centre 95 % | 1,37 | −0,11 | 0,01°/pas | 2,05 | 49 % | 32 % |
| Essaim | spirale vers le centre 53 % | 1,40 | −0,26 | 0,08°/pas | 1,49 | 58 % | 40 % |
| Sphères | tire vers le centre 57 %, réseau 43 % | 7,75 | +0,21 | 0,14°/pas | 1,12 | 42 % | 23 % |
| Bulles | tire vers le centre 72 %, réseau 28 % | 5,34 | +0,02 | 0,03°/pas | 1,06 | 42 % | 16 % |
| Lagune | tire vers le centre 81 %, réseau 18 % | 4,60 | +0,07 | 0,03°/pas | 1,11 | 58 % | 18 % |

(médianes ; flèches et taille en cases par 100 pas)

- **Les flèches tiennent les corps.** Dans tous ces mondes, les flèches pointent vers le centre alors que les
  corps ne rétrécissent presque pas. À chaque pas, la matière suit les flèches puis s'étale un peu ; un corps qui
  garde sa taille doit donc tirer sa matière vers son centre, comme une tension de surface. C'est pourquoi le mot
  est *tire vers le centre* et non « se resserre », et pourquoi la taille réelle est lue à part.
- **Les corps tournent lentement** : un tour complet prend de 2 500 à 36 000 pas. Les vraies spirales sont surtout
  dans Essaim (murs fermés, une quinzaine de corps).
- **Réseau** : un corps qui fait le tour du monde par un mur ouvert n'a pas de centre ; on ne lit que sa peau.
  Dans des cubes de 32, le plus grand corps de presque tous les mondes est un tel réseau.
- **Les plis** : à peu près des boules dans Sphères, Bulles et Lagune ; des corps plissés dans Bourgeons et Essaim.

**Les parois scintillantes.** La vue Surfaces ne dessine la matière que là où elle dépasse un seuil. Un film très
fin, dont la densité est proche de ce seuil, paraît déchiré en rubans, et clignote quand sa densité bouge d'un pas à
l'autre (image d'essai faite ici). + et − changent ce qui passe le seuil ; les coupes montrent chaque case, sans
seuil. Les films sont réels ; leurs déchirures dans la vue 3D peuvent venir du dessin.

**Le film en mp4.** Sur le PC du propriétaire, le film disait « mp4 impossible (ModuleNotFoundError : No module named
'PySide6.QtMultimedia') ». L'atelier installait seulement `PySide6_Essentials`, et l'enregistreur vidéo est dans
l'autre partie de PySide6, `PySide6_Addons`. Maintenant :
- `ATELIER.cmd` ajoute `PySide6_Addons` **une seule fois** si cette partie manque, à la version de PySide6 déjà là
  (`outils/verifier.py --film`). Le fichier `.film_essaye` l'empêche de réessayer à chaque lancement : effacez-le
  pour réessayer.
- Si le téléchargement échoue, l'atelier s'ouvre quand même, et les films gardent leurs images comme avant.
- Le message du film dit maintenant quoi faire : relancer `ATELIER.cmd`.
- **Pas essayé sous Windows** : ici, cette partie était déjà installée. C'est un gros téléchargement.

**Propositions** : les angles qui séparent les mots, le seuil d'*immobile*, 4 regards par moyenne, une taille
*stable* sous 0,3 case par 100 pas, 8 corps lus.

**Pas encore** : la banque de motifs (les petites structures qui traversent les corps, « comme des organites ») ;
les spirales dans les boîtes de Petri.

### 1.11.0 — la lumière et les champignons dans le grand monde et les piles

Demande du propriétaire : la suite de la 1.10.0, dans le monde vivant.

- **Fenêtre des paramètres, section « Lumière, plantes et champignons »** : une case Lumière et une case
  Champignons, en direct et gardées pour les mondes suivants (comme CRISPR). Deux fenêtres au plus, chacune sur une
  face (haut et bas comme dans la vue 3D ; dans une pile, le haut de la pile) et d'une taille, jusqu'à **la face
  entière : le soleil**. On règle aussi la lumière par case et la part de chaleur qui sort par les faces.
- **Vue des rôles** (touche M, ou le bouton) : vert, plante ; orange, champignon ; jaune, les deux ; gris, aucun.
- **Dans une pile** : la lumière traverse les murs ouverts, perméables et sensibles ; un **mur fermé l'arrête**
  (proposition). Les champignons prennent leur part à travers les murs que la nourriture traverse. Les pièces sans
  échanges en reçoivent quand la lumière ou les champignons sont allumés.
- La ligne du bas dit la lumière entrée et la chaleur sortie ; l'écart de conservation les compte (le monde reste
  juste à 1e-12 près en les incluant). Les points de reprise les gardent.
- **Vérifié** : un cube et une pile sans lumière ni champignons restent identiques, au chiffre près, à la version
  d'avant (comparés à des références gardées avant le changement).
- **Pas encore** : une fenêtre ailleurs qu'au milieu d'une face ; dessiner la fenêtre dans la vue 3D. Pas essayé
  sous Windows.

### 1.10.0 — la lumière, les plantes et les champignons ; des comptes justes

**D'abord, l'étude n° 5 : la réplication** (`PROTOCOLE_RECHERCHE_5.md`, résultats dans
`resultats/recherche_5/RESULTATS_RECHERCHE_5.md`). Avant elle, l'étude n° 4 a été vérifiée : mesures recomptées
avec un code écrit à neuf (mêmes nombres), deux autres tests (mêmes conclusions), trois mondes rejoués (identiques).
Puis 60 mondes sur des graines nouvelles, en aveugle :
- **répliqué** : avec CRISPR, la diversité monte (16 paires sur 18, p corrigé = 0,0005) ;
- **net maintenant** : moins de familles fondatrices (2,8 → 2,3 ; p = 0,002, mesure secondaire) ;
- **écarté** : la piste des divisions durables en boîte fermée (plutôt moins avec CRISPR ; p = 0,79).
Notre CRISPR fait gagner des familles et les diversifie de l'intérieur ; il n'aide pas les corps à se diviser.

Demande du propriétaire : « les champignons, le troisième maillon du recyclage de la matière et de l'énergie ; on a
oublié la lumière du soleil ». Ses choix : la lumière entre par des fenêtres qu'il place ; elle devient
nourriture sur les espèces « plantes » et chaleur ailleurs ; des espèces « champignons ».

- **Des rôles écrits dans le gène** (`primordial/lumiere.py`) : chaque règle a deux traits entre 0 et 1,
  « chlorophylle » et « champignon », lus dans ses propres nombres par une recette fixe (comme sa couleur).
  Une mutante les hérite presque inchangés ; une coupe CRISPR qui change les nombres les change.
- **La lumière** : dans l'imprimante, choisis « Fenêtre de lumière » comme pièce de substrat, sur une face. La
  lumière entre là, traverse la boîte en ligne droite, et la matière l'absorbe en chemin : ce qui est près de la
  fenêtre fait de l'ombre à ce qui est derrière. Les roches l'arrêtent. Sur une plante, ce qui est absorbé
  devient nourriture ; ailleurs, chaleur. Dans une boîte, c'est le bain de la paillasse qui reprend la chaleur en
  trop (l'écran dit ce qu'il donne ou reprend) ; dans un monde sans bain, la chaleur sort par les six faces.
  **Lumière entrée et chaleur sortie sont comptées** : la conservation est vérifiée en les incluant (1e-12 près). La fenêtre est dessinée en jaune
  pâle sur le bord de l'image de la boîte.
- **Les champignons** (case dans l'imprimante, cochée par défaut) : de la matière qui se défait dans une case, une
  part va aux champignons voisins, partagée selon ce que chacun a ; le reste devient nourriture et chaleur comme
  avant. Rien n'est créé ni perdu.
- Le suivi de chaque boîte dit le rôle de chaque partenaire (« plante », « champignon ») et la lumière reçue.
- Essayé ici : un corps de Bourgeons, 300 pas, sans bain. Sans lumière, sa matière passe de 1 804 à 1 588 ; avec
  une grande fenêtre en haut, de 1 804 à 1 816. Une graine, un corps : pas un résultat.
- **Vérifié** : un monde sans lumière ni champignons reste identique, au chiffre près, à ce que calculait la
  version d'avant (comparé à une référence gardée avant le changement). Les points de reprise gardent les
  compteurs de lumière et de chaleur, et la reprise reste exacte.
- **Bain de chaleur corrigé** (défaut de la 1.7.0, trouvé en essayant la lumière) : même à 20 °C, le bain
  remplissait toute la boîte de chaleur (environ 16 000 en 200 pas, pour un corps de 1 800 de matière), et cette
  chaleur devenait nourriture : les boîtes « gonflaient » en brouillard. Maintenant, à 20 °C, le bain tient la
  boîte à la chaleur de son milieu de départ : il n'ajoute rien, et il reprend ce que la lumière ou la matière
  ajoutent en plus. Chaque degré au-dessus ajoute un peu de chaleur, chaque degré en dessous en retire, jamais
  sous zéro (proposition). Les boîtes enregistrées avant la 1.10.0 suivaient l'ancien bain : leurs « gonfle » en
  viennent sans doute.
- **Comptes corrigés** :
  - Les divisions : une division restée séparée 200 pas puis rejointe était comptée deux fois (vu sur la pile du
    propriétaire : 327 + 173 + 8 pour 374). Maintenant chaque division compte une fois : rejointes avant 200 pas ;
    séparées 200 pas ou plus (dont rejointes plus tard, encore séparées) ; fille disparue ; trop récentes.
    Le nombre « durables » lui-même (séparées au moins 200 pas) ne change pas : c'est celui des études 4 et 5.
  - Les boîtes : un partenaire était dit « parti » alors que ses mutantes tenaient la boîte. Chaque partenaire
    compte maintenant avec ses mutantes, et une ligne « autres % » dit ce qui n'est à aucun partenaire.
- **Propositions** : la recette des traits, le flux (0,01 par case de fenêtre et par pas), l'absorption (3 par
  unité de matière), le rayonnement (2 % de la chaleur des cases du bord par pas), l'efficacité des champignons
  (0,8) et leur demi-saturation (0,5), les fenêtres au milieu d'une face.
- **Pas encore** : la lumière et les champignons dans le grand monde et dans les piles ; une vue qui colore les
  rôles ; placer la fenêtre ailleurs qu'au milieu de la face ; les champignons pour un corps mis en boîte depuis
  le grand monde (seulement pour les boîtes imprimées). Pas essayé sous Windows.

### 1.9.1 — étude n° 4 : CRISPR-Cas9, en double aveugle

Demande du propriétaire : « traite-le comme de la recherche », « double aveugle ». Protocole écrit avant tout
monde (`PROTOCOLE_RECHERCHE_4.md`), clé scellée, mesures figées avant l'ouverture. Script :
`primordial/etude_crispr.py` ; tout est dans `resultats/recherche_4/` (lire `RESULTATS_RECHERCHE_4.md`).

- 18 paires de mondes (les 9 physiques retenues, 2 graines), chacune sans et avec CRISPR, cube de 40, 800 pas.
- **La prédiction principale n'est pas confirmée** : CRISPR ne garde pas plus de lignées fondatrices en vie
  (2,72 sans, 2,48 avec ; p = 0,24).
- **CRISPR diversifie à l'intérieur des lignées** : plus de règles qui comptent (7,8 → 10,4 ; p = 0,002) et
  une diversité plus haute (5,6 → 9,1 ; p = 0,002), deux fois plus de règles apparues.
- Piste non prévue, à vérifier par une nouvelle étude : plus de divisions durables avec CRISPR dans les boîtes
  fermées (non significatif sur l'ensemble).

### 1.9.0 — points de reprise : l'état exact du monde, pour tout garder et repartir de n'importe où

Demande du propriétaire : mieux tenir les données, prendre moins de place, mais tout garder, intelligemment.
Premier pas du plan (PLAN_REPRISE.md, section 6a, point 1).

- **Mesuré d'abord** sur les dossiers envoyés : 85 à 90 % de la place, ce sont les images (69 Mo sur 82 pour
  Hasard 915) ; les données elles-mêmes tiennent en quelques Mo. Les images peuvent être redessinées à partir de
  l'état : c'est le point suivant du plan. Ici on garde d'abord l'état, exactement.
- **Un point de reprise** (`primordial/etats.py`) garde tout ce dont le pas suivant dépend : la matière (tous les
  chiffres), les règles de chaque case, la nourriture, la chaleur, les réserves et les roches du terrain, toutes
  les règles apparues et leurs parents, les réglages tels qu'ils sont (y compris ceux changés en route), l'état
  du hasard, et pour CRISPR les porteurs, les guides et son hasard. Un seul fichier `.npz`, le format de NumPy :
  rien d'autre à installer pour le lire.
- **On repart de n'importe quel point** : bouton « Reprendre depuis un point de reprise… » (section
  Enregistrement). Un nouveau monde, dans un nouveau dossier, reprend au même pas et continue **exactement** comme
  l'ancien aurait continué (vérifié : mêmes tableaux, case par case, après des pas avec mutations et CRISPR, pour
  un cube et pour une pile). Son `reglages.json` dit d'où il vient.
- **Quand** (dans le dossier `etats/` du monde) : au début ; à chaque division devenue durable (au plus une par
  minute) ; sur demande (« Point de reprise maintenant ») ; régulièrement ; et à la fin. **`etat_final.npz` est
  désormais un point de reprise complet** : il garde les mêmes noms (A, G, pas), donc la bibliothèque le lit comme
  avant, et la fin du monde n'est pas écrite deux fois.
- **Régulièrement** : en automatique (proposition), environ 60 Mo de points par heure de calcul, jamais plus
  souvent que toutes les 10 minutes. Ça donne 10 minutes pour un cube de 48, environ 40 pour 96, 85 pour 128.
  On peut choisir 10, 30, 60 minutes, ou jamais.
- **Ce que pèse un point**, mesuré ici : 2,5 à 4,7 Mo pour 48 ; 8,6 à 16 Mo pour 72 ; 20 à 38 Mo pour 96 ; 44 à
  84 Mo pour 128 (le plus avec nourriture et terrain). Écrit en moins de 2 secondes, relu en 0,3 à 11 secondes.
  La matière remplit presque toutes les cases et ses derniers chiffres ne se compressent pas : garder l'état
  exact a ce prix. Les astuces de compression essayées ne gagnaient que 10 % ; on garde le format standard.
- **Pas gardé dans un point** (et dit dans le fichier) : les autres populations (Bays, Chan, acides aminés) ; le
  suivi des corps et des espèces, qui repart en regardant le monde repris.
- **Repartir de la graine ne remplace pas un point** : sur un autre PC ou une autre version, les derniers
  chiffres peuvent différer, et ces écarts grandissent.
- Les mondes d'avant la 1.9.0 n'ont que la matière et les règles : la reprise les refuse et le dit.
- **Propositions** : les 60 Mo par heure, les 10 minutes au moins, un point par minute au plus pour les
  divisions durables, un point au début de chaque monde (pour que son dossier se suffise à lui-même).
- **Pas encore** (suite du plan) : redessiner les images à partir des points et en garder moins ; le registre de
  toutes les règles ; l'index de tous les mondes ; ranger un monde fini ; le compteur de place ; reprendre un
  monde depuis la bibliothèque. Pas essayé sous Windows.

Toujours pas fait ou pas essayé : voir « Ce qui n'a pas été testé » de 0.9 et les sections suivantes.
En bref : jamais lancé sous Windows d'ici ; pas de tesseract dans le monde vivant ; pas d'autres populations
dans une pile ; aucun test d'hérédité des corps. Rien n'est déclaré vivant.

## Nouveau en 0.8 (1er décembre, 19 h 30) — le tesseract

- **Tesseract… (Ctrl+T)** : le monde est fait de **huit territoires cubiques**, un par bout de chacun des quatre axes de Baloo (arts : tradition / expérimentation ; sciences : théorique / empirique ; savoirs : tacite / explicite ; techniques : manuel / automatisé). **Les murs sont des portes**, façon Pac-Man : chaque cube en a six, chacune donne sur un cube d'un autre pôle, jamais sur son opposé. Tout droit, on traverse quatre cubes et on revient.
- **La vue** déplie les huit cubes en croix (le patron du tesseract) : celui du centre, ses six voisins autour, son opposé au bout. On choisit lequel est au centre. Le panneau donne, pour ce territoire, ses six portes avec **la primitive du mur et la dérivée qu'on accomplit en sortant** (des arts vers les sciences : formaliser → diagramme testable), prises telles quelles dans `baloo/matrice4d.py`.
- **Les territoires ne sont pas semblables** (ta réponse de 19 h 18) : chacun a son terrain (coques, plans, masses, ou rien), sa chaleur de fond (de 15 à 55 degrés) et son rythme humide/sec. **Quelle nature va avec quel bout d'axe est mon choix arbitraire**, écrit en un tableau (`NATURES` dans `primordial/tesseract.py`) : à toi de le refaire.
- **Ce qui passe les portes** : tout ce qu'une population ressent (les 26 voisins de Bays, les noyaux des créatures de Chan), donc la vie qui en naît. Un planeur passe une porte entier et continue dans le territoire voisin (essai). **Ce qui ne passe pas encore** : les acides aminés restent dans leur cube ; la matière conservative et la chimie ne sont pas dans le tesseract.
- **Aux arêtes**, trois cubes se touchent au lieu de quatre : une cellule y a moins de voisins. C'est la courbure de la peau du tesseract ; les voxels fantômes y sont vides, et c'est dit.
- **Pas construit** : « le tesseract lui-même » comme volume à quatre dimensions. Cette version est sa peau : les huit cubes.
- Mesuré ici : huit territoires de 48³, environ 0,35 s par pas ; de 32³, 0,04 s sans créature de Chan.

## Nouveau en 0.7 (1er décembre, 17 h 45)

- **Écosystème mixte… (Ctrl+E)** : une troisième fenêtre où **tous les modèles vivent dans un même monde**, jusqu'à 128³ : vie de Bays (5766, 4555), créatures 3D de Chan (chacune avec son noyau et son rythme), matière conservative, chimie A+2B→3B, acides aminés, sur un terrain de structures. « Écosystème type » en pose un d'un clic ; « Ajouter » en compose un à la main. Vue 3D colorée par population, deux projections, courbes de masse, « Image… », et une image tous les N pas dans un dossier que tu choisis.
- **Un seul moteur (`primordial/eco.py`)** et une seule règle de rencontre : chaque population lit, dans son propre voisinage, sa densité + *couplage* × (poids × densité des autres) + *poids du terrain* × terrain. Couplage 0 : les sortes se traversent ; 1 : la matière est la matière. Chaque modèle seul redonne exactement son moteur d'origine (essais à 1e-12).
- **Acides aminés (`primordial/amino.py`)** : une soupe des 20 acides aminés. Ils errent, se lient en chaînes là où il fait chaud et sec (une liaison libère une eau), sont coupés quand c'est humide (cycles humide/sec). Mouvements de polymère sur réseau, contacts de type HP avec charges. Formules réelles : chaque liaison peptidique des 400 paires est vérifiée sans atome perdu, et eau libérée = liaisons, à chaque pas. Ce n'est pas un simulateur de protéines.
- **Murs Pac-Man** : on sort par une face, on rentre par la face opposée, sur les trois axes. C'est le réglage d'office des écosystèmes, et une case à cocher pour les cinq moteurs de l'éditeur. Un planeur fait le tour du monde et revient exactement à sa place ; une membrane de Chan tient avec ces murs et disparaît sans.
- **Ce que j'ai mesuré et choisi, à revoir par toi** : à couplage 1, la vie de Bays cristallise sur les autres et envahit tout ; la soupe d'acides aminés, comptée comme voisine, noie tous les comptes. D'où un couplage d'office de 0,25 et un *poids* par population (la soupe à 0 : elle ressent les autres, ils ne la ressentent pas). Ce sont mes réglages, pas tes décisions.
- **Pas fait** : l'écosystème ne s'édite pas au pinceau et ne s'enregistre pas en projet (images seulement) ; les acides aminés ne sont pas gênés par la matière des autres populations ; le tesseract est venu en 0.8.
- Mesuré ici, processeur seul, avec SciPy : écosystème type à 64³ environ 0,14 s par pas, 96³ 0,5 s, 128³ 1,1 s. Sans SciPy (ton installation) ce sera plus lent ; je ne l'ai pas mesuré.

## Nouveau en 0.6 (1er décembre, 14 h 45) — dans la fenêtre « Référence Chan… »

- **Tournée de la liste, avec images…** : tu choisis un dossier ; l'atelier fait passer chaque créature de la liste, une par une, sous tes yeux, pendant le nombre de pas réglé, enregistre une image de chacune, puis écrit `catalogue.csv` (une ligne par créature : paramètres, état, masse au départ, la plus basse, la plus haute, à la fin, trajet) et **`catalogue.html`, qui montre tout d'un coup**. Tout va dans un sous-dossier neuf `tournee_2D_…` ou `tournee_3D_…` ; rien d'existant n'est touché. La liste suit la recherche : tape « Orbium » et la tournée ne fait que ceux-là. « Arrêter la tournée » garde ce qui est déjà fait. « Ouvrir le dossier » l'ouvre dans l'explorateur.
- **Suivre la créature** (coché d'office) : elle est recentrée et agrandie, à l'écran comme sur les images, même quand elle passe le bord du monde. C'est un cadrage ; les valeurs ne changent pas.
- **Exemplaires (écosystème)** : de 1 à 60 exemplaires de la même créature dans un même monde, posés et tournés au hasard (le même tirage à chaque fois pour une créature donnée) ; le monde s'agrandit pour leur faire place. Limite de Lenia tel que publié : un monde n'a qu'une règle, donc **un écosystème ne mélange pas des créatures de paramètres différents**. Les faire cohabiter demande des paramètres qui voyagent avec la matière (Flow-Lenia complet), qui n'est pas construit.
- Mesuré ici : la tournée 2D complète (548 créatures, 120 pas) prend environ 3 min 30 ; la 3D (36 créatures, 60 pas) environ 2 min, sur processeur seul.

## Nouveau en 0.5 (1er décembre, 14 h 30)

- **Référence Chan… (Ctrl+R)** : une seconde fenêtre joue ses créatures, les 548 en 2D et les 36 en 3D. En 3D : la vue sur la carte graphique et deux projections (somme le long de z et de y). Recherche par nom ou code, taille du monde, pas par image, et la courbe de la masse au fil des pas. C'est sa règle et ses fichiers ; cela ne touche pas au monde de l'atelier, et une créature de Chan ne peut pas encore être posée dans un de tes territoires.
- **Bays : montrer le pas suivant** (case sous les calques) : sur les coupes, vert = va naître, ambre = reste, rouge = va s'éteindre. Le panneau du curseur donne le nombre de voisins vivants et la règle qui s'applique.
- **Bays : érosion**, première proposition pour ta décision « ce qui est détruit devient matière ou chaleur » : à chaque pas, un voxel de terrain perd 0,5 × (voisins vivants / 26) de densité. Ce qu'il perd devient, au choix, de la chaleur sur place (40 degrés par unité de masse) ou du gaz sur place (terrain + gaz est alors conservé, vérifié à chaque pas). Sans vivant à côté, rien n'est entamé. Les deux nombres (0,5 et 40) sont de moi et se changent en une ligne. Ce n'est pas encore branché sur les autres moteurs.
- Le panneau de gauche défile au lieu de recouvrir celui du bas (0.4.2).

## Nouveau en 0.4 (1er décembre, après-midi)

- **Le jeu de la vie avec un terrain qui a une masse.** Territoire « Structures » : le volume est rempli de coques creuses, de plans, de masses dont la densité décroît du cœur vers le bord, et de points chauds (les mêmes pour un côté donné). Pour le moteur Bays, « Bays : terrain » dit comment le vivant rencontre le terrain : il l'ignore ; la roche pleine lui est fermée ; la masse du terrain compte dans la somme des voisins ; ou elle ne compte qu'au contact d'une cellule vivante. Ce sont des conventions proposées, pas des décisions : voir `RESULTATS_0_4.md`. **Le terrain lui-même ne change jamais** : rien ne le détruit ni ne le transforme encore.
- **Deux règles Bays** : 5766 (B6/S5–7) et 4555 (B5/S4–5). « Peupler » pose des planeurs (24 orientations) et des soupes au hasard ; c'est une intervention, elle s'annule.
- **La base de référence de Chan** (`primordial/lenia.py`) : Lenia comme publié, en 2D et en 3D, sur un monde qui se referme sur lui-même, avec ses 548 créatures 2D et ses 36 créatures 3D lues dans ses propres fichiers (`primordial/data/chan/`, copies non modifiées, licence MIT jointe, commit noté). Depuis la 0.5 elle se joue dans la fenêtre « Référence Chan… ».
- L'en-tête de la fenêtre affiche la masse du terrain à côté de la masse du vivant.

## Lancer : un double-clic

**Windows : extraire le zip, puis double-clic sur `ATELIER.cmd`.** C'est tout, et c'est le même fichier à chaque fois. Pas de PowerShell.

La première fois, il :
1. cherche un Python 3.12 ou plus en 64 bits (celui de Baloo convient) ; s'il n'y en a aucun, il propose de l'installer avec winget (une touche : O ou N) ;
2. prépare un dossier `.venv` à côté de lui, qui réutilise les bibliothèques déjà présentes dans ce Python ;
3. installe `numpy` et `PySide6` seulement s'ils manquent (quelques minutes, il faut alors une connexion) ;
4. ouvre la fenêtre, sans console.

Les fois suivantes il ouvre la fenêtre directement. Rien n'est installé hors du dossier de l'atelier (sauf Python lui-même, si tu as dit oui). Supprimer `.venv` remet l'installation à zéro. En cas d'échec, la fenêtre noire reste ouverte, dit quoi, et ouvre `installation.log` dans le Bloc-notes. Si la fenêtre de l'atelier se ferme sur une erreur, elle est écrite dans `atelier_erreurs.log`.

**`ATELIER.cmd` n'a jamais tourné sur Windows** : je n'ai pas de Windows ici. Seule sa forme est vérifiée (ASCII, fins de ligne, étiquettes), et le petit vérificateur Python qu'il appelle a tourné sous Linux.

Ailleurs : `python -m primordial` depuis ce dossier (`--cpu` force le rendu de secours), avec `numpy` et `PySide6` installés.

## Décisions du propriétaire (1er décembre)

- Les quatre pôles : observation seulement.
- **Une structure détruite devient matière ou chaleur.** Ce qui la détruit n'est pas décidé ; la 0.5 propose : le vivant qui la touche (réglage « Bays : érosion »).
- L'effet de la densité du terrain sur la règle n'est pas décidé ; les quatre réglages « Bays : terrain » restent des propositions.
- Les prompts : pas de décision avant étude (`ETUDE_PROMPTS.md`).
- Les murs sont des murs Pac-Man, en 3D ; le monde est un tesseract aux dimensions de Baloo (`CONCEPT_TESSERACT.md`).
- Les acides aminés sont les éléments de base ; le visuel d'abord.

## Ce que fait la fenêtre

- **Monde** : côté de 8 à 128 voxels, cinq moteurs (Bays 3D, Lenia, Flow-Lenia adapté, transport par faces, chimie A+2B→3B), quatre territoires (marais chaud, terres de failles, mer nourricière, volume ouvert).
- **Vue 3D** sur la carte graphique (une texture 3D, lancer de rayons dans un shader OpenGL 3.3) : glisser pour tourner, molette pour s'approcher. Le plan de la coupe oblique et le curseur y sont visibles. Sans OpenGL 3.3, une projection de face calculée sur le processeur prend la place et le dit.
- **Trois coupes liées** (XY, XZ, YZ) par le curseur, et **une coupe oblique** indépendante (azimut, inclinaison, rotation dans son plan, décalage). Voisin le plus proche, jamais d'interpolation : un pixel est un voxel source. La molette déplace la coupe.
- **Outils**, monde à l'arrêt : pipette (ou clic droit), pinceau, gomme, par calque, avec rayon ; injection d'une graine au curseur. Chaque geste s'annule et se rétablit (Ctrl+Z, Ctrl+Y). Une modification est une intervention extérieure : elle est écrite au journal avec la masse avant et après, et ouvre une nouvelle branche ; l'état d'avant reste dans l'histoire.
- **Le plan avant de lancer** : nombre de pas, un point de reprise tous les k pas. La mémoire prévue (état, pic d'un pas, histoire, observation, affichage) est comparée au plafond (la moitié de la mémoire libre) ; la durée est annoncée seulement quand ce PC a déjà calculé un pas. Un plan qui dépasse ne démarre pas, et dit pourquoi.
- **Le calcul tourne dans un fil à part** : la fenêtre reste utilisable, « Arrêter » agit entre deux pas. Si un invariant casse (masse ou gaz non conservés, valeur négative ou non finie), le nouvel état n'est pas gardé, le dernier état valide reste, le journal le dit.
- **Histoire** : curseur sur les points de reprise (lecture seule), « Reprendre ici » ouvre une branche. Rien n'est retiré de l'histoire tout seul.
- **Points** : « Observer » détecte les composantes connexes d'un champ à un seuil, sans toucher au monde. Chaque point a un pointeur (`run:tick:champ:seuil:numéro`), l'empreinte de son instantané, sa masse, son centre, sa boîte, ses faces exposées, et dit s'il est encore résolvable. Les liens avec l'observation précédente sont des candidats par recouvrement, pas une filiation.
- **Fichiers**, seulement sur un geste : projet (`.zip`), coupe oblique (CSV avec les voxels sources), trajectoire (CSV, une ligne par point de reprise), points (JSON). Un fichier existant n'est jamais écrasé. À l'ouverture, un projet est vérifié en mémoire (tailles, types, valeurs finies, empreintes) et rien n'est exécuté ; un projet douteux est refusé en entier.

Comparer deux mondes sans modèle : `python -m primordial.compare a.zip b.zip masse_du_plus_grand`.

## Ce qui vient de Baloo

- `primordial/baloo_parts/matrice4d.py` : copie non modifiée de `baloo/matrice4d.py` (8.17.0.0), empreinte dans `ORIGINE.json`, vérifiée par un test. L'atelier en prend `POLES` et `Measure`.
- **Les quatre pôles sont en observation seulement** (décision du 1er décembre) : chaque point porte Arts, Sciences, Savoirs, Techniques, tous « inconnu » tant que personne ne les évalue ; une mesure exige une provenance ; inconnu n'est jamais zéro. Aucun calcul ne les lit. La fenêtre n'offre pas encore de quoi saisir une mesure (la fonction existe : `observe.measure`).
- Les règles : rien ne s'efface sans un geste, la machine propose et la personne choisit, pas de réseau, l'état d'avant est gardé.
- **Les prompts ne sont pas repris** : la décision attend l'étude, voir `ETUDE_PROMPTS.md`.

## Le code

| Fichier | Rôle |
|---|---|
| `primordial/kernels.py` | Noyaux numériques, NumPy seul (convolution par FFT, transport par faces, réintégration) |
| `primordial/world.py` | Instantanés immuables, territoires, graines, `step(ancien) -> nouveau`, invariants |
| `primordial/budget.py` | Le plan et ses plafonds |
| `primordial/runner.py` | Un run : état courant, points de reprise, journal, mesure du temps |
| `primordial/chemistry.py` | Micro-chimie à bilan atomique exact (E·S = 0), nombres entiers, arbitrage par ordre déclaré |
| `primordial/bays.py` | Planeurs dans les 24 orientations, soupes, peuplement, recensement |
| `primordial/lenia.py`, `data/chan/` | Lenia de Chan (2D, 3D) et ses créatures |
| `primordial/catalogue.py` | Le CSV et la page d'une tournée |
| `primordial/eco.py` | Le moteur unique : toutes les populations dans un monde |
| `primordial/amino.py` | La soupe d'acides aminés |
| `primordial/tesseract.py` | Le monde tesseract : huit territoires, murs-portes, primitives et dérivées |
| `primordial/geometry.py`, `edit.py` | Plans de coupe ; modifications avec valeurs avant et après |
| `primordial/observe.py`, `compare.py` | Points, liens candidats, pôles ; trajectoires côte à côte |
| `primordial/storage.py` | Projet versionné (`primordial-projet/1`), lecture validée |
| `primordial/app/` | La fenêtre (le moteur ne l'importe jamais) |

## Vérifié ici

Linux, Python 3.13, NumPy 2.5, PySide6 6.12, OpenGL logiciel (Mesa llvmpipe), écran virtuel.

- `python -m unittest discover -s tests -t .` : **75 essais passent** (64 sans écran, 11 qui pilotent les fenêtres), avec la vue GPU et avec la vue de secours. Sans SciPy ni psutil, les 27 essais du moteur ont été rejoués en 0.3 : 26 passent et la parité est sautée (elle a besoin de SciPy pour faire tourner le noyau transmis).
- **Parité** avec le noyau Python transmis : les sept champs des cinq moteurs, sur failles et marais, après 35 pas (orage du pas 30 compris), à 1e-10 près.
- Le critère de première version utile est un essai : deux territoires, la même graine, deux runs, une coupe oblique, un point et sa provenance, les deux trajectoires exportées et une mesure comparée, sans modèle.
- Temps d'un pas mesuré ici, sur processeur seul : 64³ de 24 ms (Bays) à 140 ms (Flow-Lenia adapté) ; 128³ de 0,2 s à 1,5 s. À 128³ la fenêtre recompose les couleurs en 0,17 s par image.

## Pas essayé, pas fait

- **Windows, une vraie carte graphique, Python 3.15, une vraie souris** : rien de cela n'a tourné. Les essais de fenêtre appellent les mêmes fonctions que les clics, pas les clics eux-mêmes. C'est la première chose à faire sur ton PC.
- Le calcul reste sur le processeur ; seul l'affichage est sur la carte graphique.
- La micro-chimie atomique est vérifiée à part : elle n'est pas encore branchée sur les champs des moteurs. Pas de phases S/L/G couplées, pas de bilan de volume (comme le prototype 0.2).
- Pas de clic dans la vue 3D (on choisit un voxel sur une coupe), pas de calques verrouillables, pas de remplissage ni de sélection, pas de suivi durable d'un point au fil du temps.
- Les graines gardent leur taille quelle que soit la grille. La parité avec le JavaScript 0.2 n'a pas été refaite (elle passe par le noyau Python transmis).
- Rouvrir un projet reprend ses instantanés et son journal ; ses points restent dans le fichier et ne sont pas rechargés dans la liste.
- Aucun lien avec le graphe d'agents (jalon P5) : pas d'ordre signé, pas de coffre. L'atelier ne lit ni n'écrit rien de Baloo.

## 0.9 — Univers Flow-Lenia et monde vivant en 3D

**Pour le voir : double-clic sur `MONDE_VIVANT.cmd`.** Même préparation que `ATELIER.cmd`, faite une
seule fois. Le monde s'ouvre en plein écran et tourne tant que la fenêtre est ouverte.

| Touche | Effet |
|---|---|
| Échap | sortir |
| F | plein écran ou fenêtre |
| Espace | pause |
| N | nouveau monde tiré au hasard |
| 1 à 6 | les six mondes retenus |
| Flèches haut / bas | cube plus grand / plus petit |
| + / − | matière plus ou moins opaque |
| R | rotation |
| S | enregistrer une image (dossier Images, jamais par-dessus une autre) |
| H | cacher le texte |

Couleur = la règle que porte la matière. Opacité = la quantité de matière.

### Ce qui est nouveau
- `primordial/univers.py` : Flow-Lenia à 3 canaux, règles qui voyagent avec la matière, règle de
  négociation, mutations, mesures (activité évolutive, taille MP4, entropie à plusieurs échelles),
  d'après arXiv 2505.15998v4.
- `primordial/explore.py`, `grand.py` : la recherche guidée et le rejeu en grand.
  Protocole : `PROTOCOLE_RECHERCHE_2.md`. Résultats : `resultats/recherche_2/` (384 essais, tous gardés).
- `primordial/univers3d.py` : le même pas en trois dimensions, écrit pour tourner en direct.
- `primordial/app/vivant.py` : la fenêtre. Le calcul est sur son propre fil ; la vitesse du PC est
  mesurée au démarrage et la taille du cube en découle (but : 5 pas par seconde).

### Mes choix, à confirmer ou changer (PROPOSITIONS)
- En 3D : rayons des noyaux entre 4 et 10 cases, pente de Sobel divisée par 4, dépôt sur les 27 cases
  voisines, un seul tirage au hasard par case émettrice dans la négociation.
- Les six mondes retenus l'ont été à l'œil, sur 32 tirages de 300 pas en 32 × 32 × 32.
- Départ : des cubes de matière au hasard sur une grille.

### Ce qui n'a pas été testé ou fait
- Jamais lancé sur Windows d'ici. Testé sous Linux avec un écran virtuel et un OpenGL logiciel.
- Ce n'est pas un fond d'écran placé derrière les icônes : c'est une fenêtre plein écran.
- Pas de terrain, pas de tesseract, pas de mélange avec les autres populations dans ce monde-là.
- Aucun test de division ou d'hérédité des corps. Rien n'est déclaré vivant.
- La 3D n'a fait l'objet d'aucune recherche : on ne sait pas quels réglages y sont les plus riches.

## 0.9.1 — Fenêtre des paramètres, enregistrement de chaque monde

- **Fenêtre « Paramètres du monde vivant »** (touche P, ouverte au démarrage, sur l'autre écran s'il y en a un) :
  tous les nombres du monde, modifiables pendant qu'il tourne. La matière reste, seules les règles du jeu changent.
  Les valeurs hors bornes sont ramenées dans les bornes ; ce qui n'est pas un nombre est ignoré.
- **Chaque monde est enregistré dans un dossier à lui**, dans `Documents/Atelier primordial/mondes/` :
  `reglages.json` (le départ), `journal.csv` (mesures tous les 10 pas), `evenements.csv` (chaque réglage changé, et quand),
  `images/` (une image tous les 1 000 pas, réglable, 500 au plus par monde ; touche S pour une image tout de suite),
  puis à la fin `regles.json` (toutes les règles apparues, leur parent, leur part) et `etat_final.npz` (la matière).
  C'est une demande du propriétaire ; la case « Enregistrer chaque monde » l'arrête. Rien n'est jamais écrit par-dessus.
- Le cube est choisi pour tenir 2 pas par seconde (au lieu de 5) : plus grand, plus lent. Tailles jusqu'à 128.

Non testé : Windows ; deux écrans réels ; un monde laissé tourner des heures (taille du dossier : environ 1 Mo par image).
Si le PC s'éteint brutalement, `regles.json` et `etat_final.npz` de ce monde manquent ; le reste est écrit au fur et à mesure.

## 0.9.2 — Après l'arrêt brutal signalé avec le cube de 128

La cause n'est pas établie : je n'ai pas pu reproduire l'arrêt ici. Deux garde-fous manquaient et sont ajoutés.

- **Image** : la vue 3D ne prend plus que 220 échantillons au plus par rayon, et elle est calculée à une taille
  réduite (de 25 % à 100 % de l'écran) qui suit le temps réellement mis par la carte graphique. Avant, un cube de
  128 en plein écran demandait à la carte environ 440 échantillons par point de l'écran, 30 fois par seconde.
- **Mémoire** : avant de lancer un cube, la mémoire qu'il lui faut (environ 700 octets par case, soit 1,5 Go
  pour 128) est comparée à la moitié de la mémoire libre. Un cube trop grand est refusé, et c'est dit à l'écran.
- La fenêtre des paramètres affiche le coût de l'image et la mémoire du cube.

Mesuré ici : la mémoire ne grandit pas avec le temps (cube de 48, 240 pas, mutations forcées).
Pour savoir où un monde s'est arrêté : dernière ligne de `journal.csv` dans son dossier ; et `atelier_erreurs.log`
à côté de `ATELIER.cmd` s'il y a eu une erreur Python.

## 0.9.3 — D'après les trois mondes renvoyés par le propriétaire

Ce que disent ses dossiers : le cube de 128 a fait 38 pas en 5 min 22 s (8,5 s par pas sur son PC), puis s'est
terminé proprement : `regles.json` et `etat_final.npz` sont écrits. Un arrêt brutal ne les aurait pas écrits.
Aucun des trois mondes n'a atteint 1 000 pas (25, 97 et 38), donc aucune image automatique n'avait été prise.

- **Images** : une au premier pas, une tous les 100 pas (réglable), au moins une toutes les deux minutes,
  et une dernière quand le monde se termine.
- **Erreur corrigée** : changer un réglage réécrivait tous les nombres des noyaux arrondis à 4 chiffres, et le
  notait comme un changement. Les nombres non touchés gardent maintenant leur valeur exacte.
- **Fin d'un monde** : l'écran dit qu'il attend la fin du pas et écrit le dossier. L'état final des grands cubes
  n'est plus compressé (écriture bien plus rapide, fichier plus gros : environ 60 Mo pour 128).
- **Choix de la taille** : chaque taille affiche le temps prévu par pas et la mémoire qu'il lui faut.
