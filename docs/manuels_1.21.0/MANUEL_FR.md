# Atelier primordial, kit ouvert 1.21.0 : manuel

*Ce que fait chaque bouton, où va chaque fichier, et comment partager ce que vous trouvez.* Rien dans le laboratoire n'est déclaré vivant.

## 1. Ce qu'il faut

- **Un ordinateur** sous Windows 10 ou 11, macOS ou Linux, en 64 bits.
- **Python 3.12 ou plus récent, en 64 bits,** depuis python.org. Sous Windows, cochez « Add python.exe to PATH » pendant l'installation.
- **Une connexion internet la première fois,** pour télécharger NumPy et PySide6, environ 100 Mo. Ensuite, le kit marche hors ligne.
- **De la place sur le disque :** le kit pèse moins de 1 Mo. Une étude écrit quelques mégaoctets, et une capture de film environ 800 Mo. La mémoire utilisée n'a pas été mesurée ; un portable récent suffit pour la fenêtre.

N'installez pas SciPy dans le Python du kit si vous voulez refaire l'étude 6 à l'identique. Quand SciPy est présent, le moteur utilise sa transformée de Fourier au lieu de celle de NumPy, et les derniers chiffres des résultats changent. L'étude 6 a été faite avec celle de NumPy.

## 2. Lancer

- **Windows :** double-cliquez sur `LANCER.cmd`. La première fois, il prépare Python et ses bibliothèques dans un dossier `.venv`, à côté de lui, ce qui prend quelques minutes.
- **macOS et Linux :** ouvrez un terminal dans le dossier du kit et lancez `./kit.sh`.

Le lanceur s'ouvre. Chaque commande du kit y est un bouton.

## 3. Le lanceur

**Menus**

- **Fichier :** ouvre le dossier des données, ou en choisit un autre. Tout ce que le kit écrit y va ; par défaut, c'est `Documents/Atelier primordial`.
- **Réglages :** l'aspect des images, qui s'applique à la fenêtre, aux images gardées et aux pages web.
    - **Fond :** clair, ou sombre.
    - **Traits entre les couleurs :** d'aucun trait à un trait noir.
    - **Force des couleurs.**
    - **Ombrage des images gardées :** plus il est fin, plus c'est lent.
    - Un aperçu montre le résultat avant d'enregistrer.
- **Langue :** English, Français, Deutsch, Español, 日本語 ou 中文. Seule l'interface change ; les fichiers et les résultats restent identiques, pour que chacun puisse lire ceux des autres. Le changement s'applique à la prochaine ouverture de la fenêtre.
- **Aide :** ce manuel, l'article, le Discord, la licence.

**Boutons**

| Bouton | Ce qu'il fait | Durée |
|---|---|---|
| Regarder et jouer | Ouvre la fenêtre (section 4). | en direct |
| Vérifier le kit | L'étude 6 en miniature, comparée au résultat enregistré quand le kit a été fait. | quelques minutes |
| Étude 6 à l'identique | L'étude enregistrée, refaite : 72 mondes, à l'aveugle, jusqu'au verdict. Si on l'arrête, elle reprend où elle en était. | environ 2 à 3 heures |
| Étude 6 sur de nouvelles graines | La même étude sur des graines tirées de votre graine maîtresse. Exploratoire. | environ 2 à 3 heures pour 2 graines par physique |
| Images pour un film | Quatre mondes filmés : le déroulé, le même instant dans chaque vue, le plan de coupe, les quarts de tour. | environ 1 heure |
| Images de l'article | La capture de l'article. | quelques minutes |
| Page web à héberger vous-même | Transforme une capture de film en page web (section 7). | quelques minutes |
| Exporter une étude en CSV | Chaque nombre d'une étude finie, pour tout tableur. | quelques secondes |
| Vérifier une partie | Rejoue un fichier de partie et vérifie son score et son empreinte. | environ une minute |

Les tâches longues affichent leurs lignes dans le panneau du bas. Une seule tourne à la fois, et **Arrêter** la termine.

## 4. La fenêtre : regarder et jouer

**Choisissez un monde** dans la liste du haut :

- les neuf physiques gardées ;
- les mondes de la capture : le CRISPR simulé, et les plantes et champignons sous la lumière ;
- les 18 départs de l'étude 6, chacun dans trois conditions : sans CRISPR, avec, et avec CRISPR mais sans insertions.

Chaque monde est reconstruit à partir de ses réglages et de sa graine : tout le monde voit le même monde.

**La souris**

- **Glisser sur le côté :** tourner le monde d'un quart.
- **Molette :** faire glisser le plan de coupe.
- **Double-clic :** pause, ou reprise. En pause, l'image est dessinée plus finement.
- **Bouton Couleurs :** par règle, par règne, par CRISPR, ou par matière.

La ligne sous l'image donne le pas, le nombre de règles présentes et le **nombre effectif de règles**, exp(−Σ p ln p) où p est la part de matière de chaque règle. Il compte combien de règles se partagent vraiment le monde ; c'est la mesure de l'article.

**Le jeu.** Appuyez sur **Jouer**. Le monde repart du pas 0 et tourne 600 pas. Vous avez 30 clics :

- **Clic gauche sur de la matière :** ajoute de la matière dans une boule autour de cette case. Chaque case garde sa règle.
- **Clic droit :** enlève toute la matière de la boule.
- **+ et − :** la taille de la boule, de 1 à 6.

Le score est le nombre effectif de règles au pas 600. Chaque partie est gardée avec ses clics et une empreinte SHA-256. **Meilleurs scores** affiche vos dix meilleures.

## 5. Le carnet de recherche

Tout va dans `<dossier des données>/carnet`, avec l'heure en UTC.

| Bouton | Ce qu'il garde |
|---|---|
| Image | `image_<heure>.png` et sa fiche `.json` : monde, graine, pas, vue, ce que contient le monde. |
| Note | `note_<heure>.md` : votre texte, lié au monde et au pas. `CARNET.md` liste toutes les notes et créatures. |
| Garder la créature | Un dossier `creature_<heure>/` avec `creature.json` (la recette : réglages, graine, pas exact, vue), `etat.npz` (la matière et les règles en tableaux NumPy) et `image.png`, chacun avec son SHA-256. |
| Ouvrir | Un `creature.json` partagé. Le monde est reconstruit à partir de sa recette, puis rejoué jusqu'à son pas. Sur un même ordinateur, la reprise est exacte ; d'un ordinateur à l'autre, les derniers chiffres peuvent différer. |
| Partager | `partage_carnet_<heure>.zip` : tout le carnet, avec `MANIFEST.json` qui liste chaque fichier, sa taille et son empreinte. Postez-le sur le Discord, ou envoyez-le. |

Les parties sont rangées dans le même dossier : `partie_<heure>.json` et `meilleurs_scores.json`.

## 6. Refaire les études soi-même

1. Commencez par **Vérifier le kit**. Une empreinte identique veut dire que votre ordinateur calcule comme celui du kit. Si elle diffère, le panneau affiche les nombres à comparer.
2. **Étude 6 à l'identique** retire les mêmes graines et la même clé que l'étude enregistrée. Les fichiers `SCEAU.txt` et `RESULTATS_ETUDE_6.md` apparaissent dans `<dossier des données>/etude6_refaite`.
3. **Étude 6 sur de nouvelles graines :** choisissez une graine maîtresse (n'importe quel entier sauf 20261207) et le nombre de graines par physique. Les graines déjà utilisées par les études 4, 5 et 6 ne sont jamais retirées. Le dossier `relance6_graine<graine>` indique qu'il s'agit d'une relance exploratoire.
4. **Exportez l'étude en CSV,** puis zippez le dossier tel quel et partagez-le, avec votre graine maîtresse, votre ordinateur et votre version de Python.

Le résultat enregistré de l'étude 6 est celui de l'article. Les relances sur de nouvelles graines décrivent ; elles ne tranchent pas.

## 7. Votre vue en ligne, hébergée par vous

1. Faites une capture de film : bouton **Images pour un film**.
2. Appuyez sur **Page web à héberger vous-même** et choisissez le dossier de la capture. Un dossier `site_web_<heure>` apparaît à l'intérieur, avec une page complète : `index.html`, `donnees.json` et les images, dans vos réglages d'aspect.
3. Regardez-la sur votre ordinateur : `python -m primordial servir "<ce dossier>"`, puis ouvrez http://localhost:8000/ .
4. Mettez-la en ligne chez n'importe quel hébergeur statique. Le fichier `HEBERGER.md` du dossier explique GitHub Pages, Netlify, Cloudflare Pages et votre propre serveur. Pas de programme serveur, pas de base de données, pas de compte. C'est vous qui hébergez, pas l'auteur.

## 8. Les fichiers, pour qui veut les lire

| Fichier | Ce que c'est |
|---|---|
| `images.csv` (capture de film) | Une ligne par image : fichier, pas, vue, règles présentes, nombre effectif, coupes CRISPR, insertions, copies. |
| `fiche.json` | Les réglages du monde, sa taille, sa graine, ses pas, la version du kit. |
| `mesures.json`, `resultats.json` (études) | Les mesures figées, puis les tests et le verdict. |
| `partie_*.json` | Une partie : réglages du monde, taille, durée, clics, score, `empreinte` (SHA-256). |
| `creature.json` + `etat.npz` | Une créature : sa recette et son état. Les tableaux sont indexés [z, y, x]. |
| `SCEAU_ETUDE_6.txt`, `verifier.py` | Les empreintes scellées par l'étude 6, et la vérification que les fichiers du moteur de ce kit sont bien ceux-là. |
| `EMPREINTES.txt` | Le SHA-256 de chaque fichier du kit. |

## 9. En cas de problème

| Ce que vous voyez | Que faire |
|---|---|
| « Python 3.12 or later was not found » | Installez Python depuis python.org, cochez « Add python.exe to PATH », relancez. |
| « The libraries could not be installed » | Vérifiez la connexion, supprimez le dossier `.venv`, relancez. |
| La vérification donne une autre empreinte | En général, un autre processeur ou une autre bibliothèque. Comparez les nombres affichés, et vérifiez que SciPy n'est pas installé. |
| Une étude s'est arrêtée en route | Relancez-la : elle reprend où elle en était. |

## 10. Licence et crédits

Le code est sous licence MIT. L'article, les images et les données sont sous CC BY 4.0.

Bâti sur Lenia de Bert Wang-Chak Chan, et sur Flow-Lenia d'Erwan Plantec, Gautier Hamon, Mayalen Etcheverry, Pierre-Yves Oudeyer, Clément Moulin-Frier et Bert Wang-Chak Chan. Le code a été écrit avec Claude (Anthropic), un assistant de programmation par IA, selon des règles fixées par l'auteur.

Article : [doi:10.5281/zenodo.24926102](https://doi.org/10.5281/zenodo.24926102) · Discord : https://discord.gg/QUNqCvDHzJ
