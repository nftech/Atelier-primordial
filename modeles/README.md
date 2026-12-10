# The models of other researchers

*Français plus bas.*

Five published models, ready to run in the Atelier: open the launcher and press **Models of other researchers**
(or `raccourcis/MODELES.cmd`, or `python -m primordial modeles`).

| File | Model | Paper |
|---|---|---|
| `lenia.py` | Lenia | B. W.-C. Chan, *Lenia: Biology of Artificial Life*, Complex Systems 28 (2019), arXiv:1812.05433 |
| `asymptotic_lenia.py` | Asymptotic Lenia | T. Kawaguchi, R. Suzuki, T. Arita, B. Chan, *Introducing asymptotics to the state-updating rule in Lenia*, ALIFE 2021, doi:10.1162/isal_a_00425 |
| `flow_lenia.py` | Flow-Lenia | E. Plantec, G. Hamon, M. Etcheverry, P.-Y. Oudeyer, C. Moulin-Frier, B. W.-C. Chan, *Flow-Lenia*, ALIFE 2023, arXiv:2212.07906 |
| `mace.py` | MaCE | V. Papadopoulos, E. Guichard, *MaCE: General Mass Conserving Dynamics for Cellular Automata*, arXiv:2507.12306 (2025) |
| `gray_scott.py` | Gray-Scott | J. E. Pearson, *Complex Patterns in a Simple System*, Science 261 (1993) |
| `rouxel_lenia.py` | Rouxel Lenia+ at one rule | S. Rouxel, *A three-dimensional Flow-Lenia laboratory with sealed protocols*, Version 3, Zenodo (2026), doi:10.5281/zenodo.24926102: the Atelier's own engine at one rule and one channel, checked number for number against the sealed engine in 3D; without its smoothed slope it is Flow-Lenia, number for number |
| `metaordial.py` | **The metaordial model** | one rule holding the six: switch one operator on and it is that model, number for number; switch several on for mixtures nobody has published |
| `monde_partage.py` | **A shared world** (a tool, not a model) | several populations in one grid, each on its model; three meeting rules to try and compare (blind, seeing all the matter, sharing the room); the density of rules as a setting |

**These are our implementations of the published equations, not the authors' code. No author has reviewed them.**
Each file opens with its card: the paper, the equations it implements, what it leaves out, where it deviates, and
every setting with its source. Values marked OUR CHOICE or "check it" are the first places to look.

## In the window

- **Views, at the top left:** 1D, 2D and 3D, each **on**, **auto** or **off**. On: the view for every model, as a
  shadow when the model runs in a higher dimension (the Atelier runs in 3D only). Auto: only where the model really
  runs in that dimension. Off: hidden. Their models run natively in 1D, 2D and 3D from the same first world (same seed);
  a 3D world is drawn as its three shadows (from above, the front, the side); a 1D view is the line over time.
- **Rouxel Lenia+ beside them:** the Atelier's engine as published in the paper, unchanged, from one of the nine kept worlds at the same seed. It makes its
  own first world (genes, kingdoms, food, heat): it shares the seed and the size, not the starting matter.
- **One window or several:** the checkbox at the bottom opens each model in its own window; any model also opens in
  a new window, as many instances of the same original world as wanted, each with its own views.
- **Petri dishes:** "Extract a body into a dish", then a click on a body. A body of Rouxel Lenia+ goes to its own
  bench (the live world's, 3D dishes); a body of their models goes to their dish bench, in 2D or 3D. That bench also
  holds Bert Chan's creatures (548 in 2D, 36 in 3D, from his own files, MIT), grown in his Lenia as published or in
  any other model with the creature's own settings. Each dish says how much of its matter remains.
- **Parameters of all models** (a tab): the scale (the ring's radius), the size in each dimension, the density of
  matter at the start (the same share of full cells in 1D, 2D and 3D), cuts or shadows, the ring and mu, sigma shared
  by all, and every setting of every model with its source. A change restarts every model from the same seed.
- **A shared world** (a tab): tick the populations, choose what happens when they meet and the density of rules
  (how many pieces the first world is cut into), and watch their shares and how mixed they are. Each rule's defining
  property is checked (`tests/test_monde_partage.py`); which rule is right is not decided here.
- **Playing with a dish:** on the dish bench, a click feeds (adds matter to a ball around the point), a right click
  destroys (empties the ball), as in the game; the ball's radius is set at the top.
- **The math and the card**, **the code** (with line numbers), **the checker** (`check_model.py`).
- **Correct this model on GitHub**: opens the file in GitHub's editor.

## Why these models are here

I did not ask the authors for explicit permission before writing these models. Each one is written from the equations
published in its paper, cited with all its authors; no line of their code is copied, and their own code keeps its
licence. If an author wants a change, or their model removed, we will do it.

Our legacy is open science: our code is under the MIT licence, our texts under CC BY 4.0; everything can be read, run
again and corrected, and every result keeps what it needs to be replayed.

The aim: a real community of researchers comparing their models by running them together, from the same seeds, with
the same measures and the same views in 1D, 2D and 3D; collective intelligence, where everyone corrects the others'
code in the open; and shared words, following the glossaries: the project's own (`langs/glossaire.json`, the words page
of the website) and Bert Chan's AI & ALife Glossary, which we follow without claiming that he endorses this project.
This describes a practice, not a legal opinion.

## Correct a model

1. On GitHub, open the file in `modeles/` and press the pencil (or use the button in the window).
2. Change the math in the card, the code, or both; say why in the description, with the page or equation of the paper.
3. GitHub turns your change into a pull request. The workflow `.github/workflows/modeles.yml` runs the checker on it,
   with the checker of the main branch, so a change cannot loosen the checks it is judged by.
4. The maintainer reads it and merges it. Your name stays in the history of the file.

If you are an author of one of these papers and the module misreads your work, a pull request or an issue that says
so is the most useful thing the project can receive.

## Add your model

Write it with the writer kit (`../devkit/agent_writer/`, the dev kit, beta): a card, one class with `name`, `conserves`,
`COMPONENTS` and `step`, and its replication tests (`TESTS`). Put the file here and run:

    python check_model.py your_model.py --compare

The window lists every file of this folder. A file is **read before it is run**: one that imports anything but
NumPy, opens files, reaches the network or has no card is listed as refused and never imported.

## On the website

The same files run in the browser (Pyodide): `python outils/page_modeles.py . SITE_FOLDER` writes `models.html`
and its files into the website's folder, beside the Pyodide files that `play.html` already uses. Run it again after
a correction is merged.

`compare.py` (the shared first world, the ring, the four teaching models) and `check_model.py` come from the dev kit,
MIT licence. Nothing here is declared alive.

---

## En français

Cinq modèles publiés, prêts à tourner dans l'atelier : bouton **Les modèles des chercheurs** du lanceur (ou
`raccourcis/MODELES.cmd`). **Ce sont nos écritures des équations publiées, pas le code des auteurs ; aucun auteur ne les a
relues.** Chaque fichier commence par sa fiche : l'article, les équations reprises, ce qui est laissé, les écarts, et
chaque réglage avec sa source.

**Pourquoi ils sont ici.** Je n'ai pas demandé la permission explicite des auteurs avant d'écrire ces modèles. Chacun
est écrit d'après les équations publiées, cité avec tous ses auteurs ; aucune ligne de leur code n'est copiée, et leur
code garde sa licence. Si un auteur souhaite un changement ou le retrait de son modèle, nous le ferons. Notre héritage
est la science ouverte (code MIT, textes CC BY 4.0). Le but : une vraie communauté de chercheurs qui comparent leurs
modèles en les faisant tourner ensemble, des mêmes graines, en 1D, 2D et 3D ; une intelligence collective où chacun
corrige le code des autres en public ; des mots partagés, en suivant les glossaires (celui du projet, et l'AI & ALife
Glossary de Bert Chan, suivi sans prétendre à son approbation). Une pratique, pas un avis juridique.

En haut à gauche de la fenêtre : 1D, 2D, 3D, chacun allumé, auto ou éteint ; votre moteur tourne à côté, en 3D, vu
en ombre en 1D et 2D. Une case en bas ouvre chaque modèle dans sa fenêtre ; « Extraire un corps dans une boîte » met
un corps seul dans un nouveau monde du même modèle.

Pour corriger un modèle : sur GitHub, le crayon sur le fichier de `modeles/` (ou le bouton de la fenêtre), votre
changement devient une demande de fusion, le vérificateur la contrôle, le mainteneur la relit et la fusionne. Pour
ajouter le vôtre : le kit d'écriture du kit de développement (dossier `devkit/agent_writer/`, bêta), puis `python check_model.py votre_modele.py --compare`.
