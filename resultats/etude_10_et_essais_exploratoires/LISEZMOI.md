# Rouxel Lenia+ · Étude 10 ouverte, et les essais exploratoires qui ont suivi

**Données, graines, méthode et vidéos.** Sébastien Rouxel, chercheur indépendant (ORCID 0009-0001-4877-6225). Archivé le 17 décembre 2026.

Cette archive contient tout ce qui se trouve derrière la page des gliders du site, ainsi que tous les essais exploratoires faits après l'étude 10, du 14 au 17 décembre 2026 :

- les réglages et la graine de chaque monde,
- les scripts tels qu'ils ont tourné,
- les résultats bruts,
- les tableaux dont les vidéos sont tirées,
- et les vidéos.

Elle ne contient que des données et la méthode. L'interprétation viendra dans des publications ultérieures.

- **Étude 10** (pré-enregistrée, DOI 10.5281/zenodo.25197973) : la clé est ouverte (`study10/sealed/cle.json`, 286 mondes). Son empreinte correspond à celle scellée avant le premier monde (`study10/SCEAU.txt`). Les mesures correspondent à celles figées avant l'ouverture (`study10/SCEAU_MESURES.txt`).
- **Gliders** : `gliders/gliders_with_seeds.json` donne les réglages et la graine des 14 gliders de la page, plus Y027, trouvé le 17 décembre avec deux canaux. `gliders/website_gliders_folder/` contient les vidéos de la page, à l'identique.
- **Essais exploratoires** (`exploratory/00` à `11`) : non scellés, le plus souvent un essai par condition. Le `README.md` décrit chaque dossier, et `DATA_TABLES.md` donne les chiffres des essais 08 à 11.
- **Moteur** : kit Atelier primordial 1.22.0 (DOI 10.5281/zenodo.25046241, étiquette GitHub `v1.22.0`), inchangé partout.
- **Rejouer** : `python rebuild_layout.py KIT DOSSIER` reconstruit l'arborescence attendue par les scripts (voir `README.md`). Vérifié : le monde Y027 rejoué depuis cette seule archive donne exactement les mêmes chiffres.
- **Licences** : textes, données, images et vidéos sous CC BY 4.0 ; code sous MIT.
- **Remerciements** : Lenia (Bert Wang-Chak Chan) et Flow-Lenia (Erwan Plantec et al.).
