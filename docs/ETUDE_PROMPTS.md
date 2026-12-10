# Étude · quels prompts de Baloo pour l'atelier ?

*1er décembre 2026 · pour décision du propriétaire. Rien de ceci n'est construit. Les avis sont ceux de l'assistant et sont marqués comme tels.*

« Les prompts » désigne cinq choses différentes dans ce que j'ai lu (Baloo 8.17.0.0 et le dossier de transmission). Elles n'ont ni le même coût ni le même risque.

| | Ce que c'est | Ce que l'atelier en ferait | Ce que ça demande | Risque |
|---|---|---|---|---|
| **A** | Le journal de tes prompts P01–P35 et les décisions U01–U16 (transmission) | Les afficher dans l'atelier, chaque décision reliée à la règle et à l'essai qui la tient | Un fichier texte et un panneau. Aucun modèle | Faible. Le journal est privé : il ne doit pas partir dans une archive publiée |
| **B** | L'atelier de prompts (`baloo/atelier_prompts.py`, 5.46) : dossiers, étapes, fil, réactions, cahier des charges. Baloo prépare, n'envoie rien | Préparer le brief aveugle (U15) et ses suites pour une autre IA, en gardant le fil et la lignée | Il vit dans le coffre (`perso.read/write`) et importe `baloo.pictos` : il ne se copie pas tel quel. Soit l'atelier exporte une pièce de texte que tu poses dans un dossier de Baloo, soit on en recopie les fonctions pures | Faible si l'atelier exporte ; une copie divergerait de Baloo |
| **C** | La fiche d'agent du graphe (`graphe_canal.SPEC` : rôle, méthode, ce qu'il rend, ce qu'il ne fait jamais) et les boîtes sans moteur (garde des chiffres, garder une partie, relire et décider) | Le jalon P5 : `world.step`, `slice.extract`, `observe.detect` deviennent des boîtes sans moteur ; un agent ne lit que les points que tu as posés | Le registre des blocs et les ordres signés de Baloo ; ton handoff du 30 novembre dit de ne pas les contourner | Moyen : c'est entrer dans Baloo, donc après ta décision sur les plafonds et la création de blocs |
| **D** | Le moteur de prompt des gabarits (`gabarits_composes.consigne` / `lire_reponse`) : une consigne avec grammaire et exemple JSON, une réponse collée ou locale, relue par la machine, rien d'exécuté | Un modèle propose un territoire ou un plan d'expériences en JSON ; l'atelier le borne et le montre ; tu l'appliques ou non | Une grammaire de monde et sa normalisation (les bornes existent déjà dans `storage` et `budget`) | Élevé pour la méthode : c'est laisser un modèle choisir les expériences avant les points, l'erreur que P09 a corrigée |
| **E** | Le modèle local (`baloo/machine.py`, Ollama) | Décrire un point ou une coupe en mots | Ollama sur le PC ; rien ne sort | Élevé pour la méthode : nommer ce qui bouge (U09), remplir les pôles sans mesure. Les pôles doivent rester « inconnu » sans provenance |

## Ce que je n'ai pas pu établir

1. **Ce que tu entends par « les prompts »** : A (tes paroles comme cahier des charges), B (ton outil pour travailler avec une IA prestataire), ou C–E (des modèles dans la boucle). Ta phrase tient avec les trois.
2. **Si l'atelier doit rester sans modèle jusqu'à l'étude aveugle** (U15). Le brief aveugle demande de ne pas montrer nos résultats à l'autre IA ; brancher un modèle sur nos points avant cela mélange les deux.
3. **Où vivent les prompts** : dans Baloo (coffre, trois boîtes, ordres signés) ou dans l'atelier (fichiers, aucun coffre).

## Ce qui trancherait

- Pour B : exporter d'un run inventé une pièce de texte (points, provenance, paramètres), la poser dans un dossier de l'atelier de prompts, et voir si le cahier des charges qui en sort te sert tel quel.
- Pour C : écrire la déclaration d'une seule boîte (`observe.detect` : ce qu'elle lit, ce qu'elle rend, son coût maximal, « ne sort rien ») et la faire relire par le garde du registre, sans la brancher.
- Pour D et E : fixer d'abord les trois métriques du programme aveugle ; ensuite comparer, sur les mêmes points, ce qu'un modèle propose à ce qu'un tirage au hasard borné propose.

## Avis de l'assistant (non contraignant)

A tout de suite : pas de modèle, et c'est ce qui garde tes corrections (P09, P27, P33–P34) sous les yeux de qui reprend. B par export, pour ne pas dupliquer du code qui vit dans ton coffre. C quand tu ouvres le registre. D et E après l'étude aveugle, pas avant. Je peux me tromper sur l'ordre : je ne connais pas ton usage réel de l'atelier de prompts.
