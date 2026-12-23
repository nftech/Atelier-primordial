# Building on top of the Atelier · Construire sur l'Atelier

*Dev kit 1.4, kit 1.29.1, 23 December 2026. English first, français ensuite.*

The Atelier primordial is meant to be built on. You can add a **tool**, which becomes a tab of the window, and hand
other people a **kit**: the Atelier plus your tools, in one zip. This guide goes up in steps, each with a
complete example that comes with the kit and runs:

| Step | Example | What it teaches | Size |
|---|---|---|---|
| 0 | `devkit/nouvel_outil/exemple_outil.py` | the contract: a tab, a thread, the strip at the top | 80 lines |
| 1 | `devkit/kits/vitesse/` · Speed and path | run a world of your own from a glider; measure it; show it with Regard; save | 150 lines |
| 2 | `devkit/kits/corps_vivant/` · Bodies of the live world | watch a world that is already running, without stepping it; spot events | 230 lines |
| 3 | `devkit/kits/miroirs/` · Mirrors and mixes | two gliders in one world, each body grown in its own; a guest rule planted; past runs; videos | 700 lines |

Six more kits (dev kit 1.2.3) show what a question looks like once it is a tool: `vesicule` (a body cut out of a
running world), `echelle` (a ladder of sizes, with its control), `dessin` (a painted start), `rencontres` (a batch
with one word a run, built on `miroirs`), `fondu` and `naissance` (sweeps on one glider). Each has its note and its
test.

**Your first kit, whole**: `devkit/nouvel_outil/premier_kit.py`, under 40 lines: which of these gliders goes the fastest?
Copy it into `primordial/ajouts/`, start again, then change what it changes and what it measures.

**The next step (dev kit 1.2.4)** is the kit bench, `primordial/app/banc_kit.py`: read
`devkit/kits/masse/masse.py`, 60 lines, whole. It gives `TOOL` (with `prise`, what it plugs into), `jobs(how, mode)`
(one job a line of results), `VERDICT` (its yes-or-no, so « Confirm this lead » can run it again at dt/2 and on the
finer grid) and a `Panel` that names its controls and writes its report. Nine kits are built that way.

## The rules that never bend

1. **The engine is sealed.** `primordial/univers3d.py` is the engine Study 6 ran (its SHA-256 is checked by
   `verifier.py`, and `make_kit.py` refuses to pack a kit if it changed). A tool **uses** the engine and never edits
   it. A new physics is a new model with its own name, beside the engine (see the models of other researchers).
2. **Nothing is declared alive.** Words like body, species, vesicle or cell are names for numbers.
3. **A threshold is a proposal.** Say so in your tool, next to the number, as the examples do.
4. **A finding made on your computer is a preview.** The lab's own checks (the daily run, the robustness test, a
   sealed study) are the ones that count.

## Step 0 · A tab, a thread, the strip

Copy `devkit/nouvel_outil/exemple_outil.py` into `primordial/ajouts/` under a name of your own (letters, digits,
`_`). Start the Atelier: your tool is in the **+** menu. The whole contract is in that file's first lines:

```python
TOOL = dict(key='mytool', nom='My tool', quoi='One line for the + menu')

def make(main):                  # main is the window
    return Panel(main)           # any QWidget

class Panel(QWidget):
    def running(self):           # what runs, for the strip at the top (optional)
        return [(label, step, ms_per_step, paused, toggle, view, dict(progress=..., state=..., actions=[...]))]
    def stop_all(self): ...      # stop your threads before the tab or the window closes
```

What `main` gives you: `main.data_folder()` (where to write), `main.live()` (the live world, or None),
`main.bench()` (the Petri bench), `main.show_tool(key)`, `main.with_workers(thread)` (the cores the person chose),
`main.export(folder, name)` (a zip in the background), `main.robustness(source)` (the lab's test on a glider),
`main.window3d(key, title, grab)` (a 3D window above the Atelier's, for anything you can grab).

In `running()`: `view` gives your chip a 👁 3D button; `state` is `'error'`, `'warning'` or `'interesting'` (red,
orange, purple); `progress` fills the chip from 0 to 1; `actions` is the menu a click on the chip opens.

## Step 1 · A world of your own: *Speed and path*

`devkit/kits/vitesse/vitesse.py` runs one glider of the catalogue alone and measures its path. The heart of it:

```python
from primordial import robustesse as R, tournoi as T
from primordial.app.regard import level_of

s = R.Setting(T.entry_of('Y015'), 'ref')        # the lab's reference setting: a cube of 32
while not s.done():
    s.advance(s.t / s.F + 5)                     # five reference steps
    m = measures(s.rows, float(s.u.A.sum()))     # s.rows: the path, followed across the wrapped edges
    look.feed(s.t, rgba=s.u.rgba(level_of(s.u.A.sum(0)), show=look.view()), measures=m)
```

`T.entry_of(code)` gives a glider of the catalogue as an entry (its world, its seed, its start); the gliders tab's
leads and your mined worlds come as entries too (`films.source_code`, `films.source_lead`, `films.source_day`).
`s.u` is an engine universe: `u.step()`, `u.A` (the matter, channels × n × n × n), `u.G` (the rule each cell
carries), `u.rgba(level, show=...)` (its picture). The engine conserves matter: a test of your tool can check it.

**Seeing well: Regard.** `primordial/app/regard.py` is the panel the Atelier's own views use:

```python
look = Regard()                                   # in your panel
look.set_series([('distance', 'distance travelled', False), ('asym', 'asymmetry', True)])   # True: log scale
look.set_marks([dict(axis=1, at=47.5, width=4)])  # planes across the cube, drawn in 3D and on the flat views
look.start('A title', folder)                     # clears; kept moments go to folder/moments
look.feed(t, rgba=..., measures={...}, events=['two bodies meet'])   # from your thread, as often as you like
look.open(folder)                                 # look at a past run again (its moments and serie.csv)
```

It follows and frames the matter, shows the whole cube from three sides, your curves with the events in purple, and
kept moments with a slider. It draws on the processor, rests between pictures, and draws nothing while hidden.

## Step 2 · Watch a world that runs: *Bodies of the live world*

A tool must never step a world it did not make. To read the live world or a Petri dish, **ask** it: your function
runs in the world's own thread, between two of its steps (also while it is paused), and you collect the result:

```python
st = main.live().stepper                          # the live world; a dish: main.bench().panels[i].runner
job = st.ask(lambda u: dict(n=int(u.tick), matter=float(u.A.sum())), 'my look')
...                                               # later, in a QTimer of your panel:
if job.done:
    use(job.result) if not job.error else say(job.error)
```

`devkit/kits/corps_vivant/corps_vivant.py` asks every few seconds for the bodies (`primordial.corps.label`, walls
wrapping), tells which are **hollow** (a closed cavity: `ndimage.binary_fill_holes`), and marks in purple a
change in their number once it has held for three looks (`Held`): a split, a merger, a vesicle forming or bursting.
Since 1.25.7 it also looks inside each body (`primordial.organites.inside`: hollow, membrane, organelles), marks the
turns of its curves (`organites.Inflexions`), and says the cube size the content needs (`machine.side_for`, `machine.cost`).
For a 3D window of any running world, one line: `main.window3d('key', 'title', lambda: ask_picture(st.ask))`
(`regard.ask_picture`).

## Step 3 · The complete one: *Mirrors and mixes*

`devkit/kits/miroirs/miroirs.py` puts together everything above: two gliders, each grown alone in its own world
(`grown`), turned to face each other (`turned`), placed in one world whose physics is the host's, the guest's rule
planted where its body lies (`univers3d.plant`, through `build_mix`); measures per rule (`measure_mix`), events that
must hold (`Steady`), runs kept and opened again, and videos of the run in four sizes (`app/travaux.py`: `SIZES`,
`frame`). Read it last.

## Step 4 · A question in 60 lines: the kit bench

Most questions are « run this glider, changed this way, and say yes or no ». `primordial/app/banc_kit.py` holds what
such kits share: grow a glider at the reference, at dt/2 or on the finer grid (`setting`, `grown`, `run_on`), follow a
body (`speed`, `heading`, `travels`), run a list of jobs in a thread (`Batch`) and the tab around it (`Panel`). Read
`kits/masse/masse.py` whole: `TOOL` (with `prise`, what it plugs into), `jobs(how, mode)` (one job a line of
results), `VERDICT` (its yes-or-no, so that « Confirm this lead » can run it again at dt/2 and on the finer grid) and
a `Panel` that names its controls and writes its report.

## Step 5 · Quests for your kit

Give your module a list `QUETES` (see `devkit/README.md`, dev kit 1.3): each quest is one question, what to tick,
what to count, and what is drawn at random when it starts. The tab « Quests » puts them under « Other kits », with a
discovery quest of its own (your kit's largest world, four times its steps).

## Step 6 · Run files from your kit

A kit can write **run files** (`.atelier`), which play in the tab Player and in a browser, on any device. Three lines,
in the thread that steps the world, between two steps:

```python
from primordial.runs import Recorder
film = Recorder(dense=True)                # dense: a world full of matter; False for one body alone
film.keep(t, u)                            # at each picture wanted; it reads the world and changes nothing
film.fiche = dict(nom='My world', genre='world'); film.save(folder / 'my_world.atelier')
```

Keep 301 pictures and 60 MB at most (proposals), so that a phone still opens the file.

**Adding a kit to an Atelier you already have**: copy its `.py` file into `primordial/ajouts/` and start again. No new
version is needed. A kit is code, and it runs on your computer: read it before you add it, and add only what you trust.

## What a tool may count on, and what it must not do

- Nothing opens in a window of its own: `primordial.app.onglets.show(widget, title, place)` puts it on the desk.
- scipy may be missing: use `from primordial.ndimage_lite import ndimage`.
- Feed a `Regard` from your run's thread: the user can pause it, slow it and replay it from the view.
- Ask your thread to stop; never wait forever for it (the window keeps it until it ends).

## Making a kit

Write a `kit.json` (each example has one):

```json
{"nom": "mykit", "ajouts": ["devkit/kits/mykit/mykit.py"],
 "depart": ["planeurs", "mykit", "lanceur", "paillasse", "vivant"], "note": "devkit/kits/mykit/README.md"}
```

then `python devkit/make_kit.py devkit/kits/mykit/kit.json Atelier_primordial_mykit.zip`. The zip is the Atelier,
your tools installed in `primordial/ajouts/`, your tabs open at start, your note at the top. The script refuses to
pack a changed engine and never writes over a file.

## Checking it

1. A test beside the others: `tests/test_ajouts.py` loads each example and checks its measures and a short run.
   Copy that pattern: your measures on a made-up world first, then a few real steps (matter conserved).
2. **The walk**: `python -m primordial parcours` opens every tool of the kit, yours included, catches any error even
   inside a thread, and runs the window's own checks. Run it from a fresh unpack of your zip before handing it on.

## Sharing

Post your kit on the Discord (https://discord.gg/6xhWtqsrdd) or open a GitHub issue. Say what it measures and which
numbers are proposals. The Atelier is under the MIT licence; credit Lenia (Bert Chan) and Flow-Lenia (Plantec et
al.), as the kit does.

## Leads: kits nobody has built yet

Each one is a question the engine can answer. None is a result, and each needs its control. The word in brackets says
what it plugs into.

| The question | How to start | Its control |
|---|---|---|
| **Your own shape** (a recipe): how long does a snowman, a house or a letter stand? | change `paint()` in `kits/dessin/` | the same matter in a ball |
| **The shape that lasts** (a recipe): ball, cube, ring or tube, the same matter: which one holds the longest? | `kits/dessin/`, one run a shape | several draws of rules |
| **Melting snow** (a recipe): many small flakes: how many bodies are left after 100, 200, 400 steps? | `banc_kit.bodies` at each look | the same matter, spread evenly |
| **The reunion** (a glider): cut a body in two and move the halves apart: from what distance do they come back together? | `kits/blessure/`, `banc_kit.offsets` | each half alone |
| **Two clocks** (a glider): two gliders that beat, side by side: do they end up beating together? | `kits/pouls/` and `kits/rencontres/` | the same two, far apart |
| **The life of an enclosed space** (a world): how long does a cavity last, and how many times does it open? | `primordial.organites.inside`, `kits/corps_vivant/` | the same world on a finer grid |
| **The crowd effect** (a glider): does a glider travel faster behind another one? | `kits/gaz/`, two in a line | the same glider alone |
| **Family likeness** (another kit's run): sort the `.atelier` files by the shape of their bodies | `primordial.runs.Run`, `banc_kit.spectrum` | two runs of the same glider |
| **A kit in your language** (any): the words of one kit, by someone who speaks it | the `L(fr, en)` pairs of a kit | a reader who does not know the kit |

Took one? Say so on the Discord, so that two people do not build the same.

---

## Français

L'Atelier primordial est fait pour qu'on construise dessus : un **outil** devient un onglet de la fenêtre, un **kit**
est l'Atelier plus vos outils, dans un seul zip. Ce guide monte par marches, avec des exemples complets
fournis avec le kit :

| Marche | Exemple | Ce qu'il apprend |
|---|---|---|
| 0 | `devkit/nouvel_outil/exemple_outil.py` | le contrat : un onglet, un fil, la bande du haut |
| 1 | `devkit/kits/vitesse/` · Vitesse et chemin | faire tourner son propre monde à partir d'un planeur ; le mesurer ; le montrer avec Regard ; enregistrer |
| 2 | `devkit/kits/corps_vivant/` · Corps du monde vivant | regarder un monde qui tourne déjà, sans le faire tourner ; repérer des événements |
| 3 | `devkit/kits/miroirs/` · Miroirs et mélanges | deux planeurs dans un monde, chaque corps grandi dans le sien ; une règle invitée plantée ; courses passées ; vidéos |

**Les règles qui ne plient pas.** Le moteur est scellé (`primordial/univers3d.py`, vérifié par `verifier.py`) : un
outil l'utilise et ne le modifie jamais ; une nouvelle physique est un nouveau modèle avec son propre nom. Rien n'est
déclaré vivant. Un seuil est une proposition : dites-le à côté du nombre. Une trouvaille faite sur votre ordinateur
est un aperçu : les vérifications du labo sont celles qui comptent.

**Votre premier kit, en entier** : `devkit/nouvel_outil/premier_kit.py`, moins de 40 lignes : lequel de ces planeurs va le
plus vite ? Copiez-le dans `primordial/ajouts/`, relancez, puis changez ce qu'il change et ce qu'il mesure.

**Marche 0.** Copiez `exemple_outil.py` dans `primordial/ajouts/` sous un nom à vous ; votre outil est dans le menu
**+**. Le contrat (`TOOL`, `make(main)`, `running()`, `stop_all()`) et ce que donne `main` (`data_folder()`,
`live()`, `bench()`, `with_workers()`, `export()`, `robustness()`, `window3d()`) sont en tête du fichier.

**Marche 1 — Vitesse et chemin.** `robustesse.Setting(tournoi.entry_of(code), 'ref')` fait tourner un planeur du
catalogue dans le réglage de référence du labo ; `s.rows` est son chemin suivi à travers les bords ; `Regard.feed`
le montre (vue 3D qui suit la matière, trois vues plates, courbes, moments gardés).

**Marche 2 — Corps du monde vivant.** On ne fait jamais tourner un monde qu'on n'a pas fait : on lui **demande**.
`main.live().stepper.ask(fn)` (ou `main.bench().panels[i].runner.ask(fn)`) exécute `fn(u)` dans le fil du monde, entre
deux de ses pas, même en pause ; on lit `job.result` quand `job.done`. L'exemple compte les corps, repère les creux
(une cavité fermée : des vésicules ?, une proposition de mot) et marque en violet un changement qui tient trois
regards.

**Marche 3 — Miroirs et mélanges.** Tout ensemble : deux corps grandis chacun dans son monde, tournés l'un vers
l'autre, posés dans le monde de l'hôte avec la règle de l'invité plantée, mesures par règle, événements qui doivent
tenir, courses rouvertes, vidéos.

**Marche 6 — Les fichiers `.atelier`.** Un kit peut écrire un fichier `.atelier`, à revoir dans l'onglet Lecteur ou dans
un navigateur : `film = Recorder(dense=True)`, `film.keep(t, u)` entre deux pas, `film.save(chemin)`
(`primordial.runs.Recorder`). **Ajouter un kit à l'Atelier que vous avez déjà** : copiez son
fichier `.py` dans `primordial/ajouts/`, relancez. Pas besoin d'une nouvelle version. Un kit est du code qui tourne sur
votre ordinateur : lisez-le avant de l'ajouter, et n'ajoutez que ce en quoi vous avez confiance.

**Faire un kit.** Un `kit.json` (`nom`, `ajouts`, `depart`, `note`), puis
`python devkit/make_kit.py devkit/kits/monkit/kit.json Atelier_primordial_monkit.zip`. **Le vérifier** : un test comme
ceux de `tests/test_ajouts.py`, puis le parcours (`python -m primordial parcours`) depuis le zip fraîchement
décompressé. **Le partager** : sur le Discord ou dans un ticket GitHub, en disant quels nombres sont des propositions ;
licence MIT ; créditez Lenia (Bert Chan) et Flow-Lenia (Plantec et al.).

**Des pistes : les kits que personne n'a encore construits.** Aucune n'est un résultat, et chacune demande son témoin.

| La question | Pour commencer | Son témoin |
|---|---|---|
| **Votre forme** : combien de temps tient un bonhomme de neige, une maison, une lettre ? | `paint()` dans `kits/dessin/` | la même matière en boule |
| **La forme qui dure** : boule, cube, anneau ou tube, à matière égale : laquelle tient le plus longtemps ? | `kits/dessin/`, un essai par forme | plusieurs tirages de règles |
| **La neige qui fond** : beaucoup de petits flocons : combien de corps reste-t-il après 100, 200, 400 pas ? | `banc_kit.bodies` | la même matière, étalée |
| **Les retrouvailles** : on coupe un corps en deux et on écarte les moitiés : de quelle distance se rejoignent-elles ? | `kits/blessure/` | chaque moitié seule |
| **Deux horloges** : deux planeurs qui battent, côte à côte : finissent-ils par battre ensemble ? | `kits/pouls/`, `kits/rencontres/` | les deux mêmes, loin l'un de l'autre |
| **La vie d'un espace fermé** : combien de temps dure une cavité, combien de fois s'ouvre-t-elle ? | `organites.inside`, `kits/corps_vivant/` | le même monde sur une grille plus fine |
| **L'effet de groupe** : un planeur va-t-il plus vite derrière un autre ? | `kits/gaz/` | le même planeur seul |
| **L'air de famille** : classer les fichiers `.atelier` par la forme de leurs corps | `runs.Run`, `banc_kit.spectrum` | deux simulations du même planeur |
| **Un kit dans votre langue** : les mots d'un kit, par quelqu'un qui la parle | les paires `L(fr, en)` | un lecteur qui ne connaît pas le kit |

Vous en prenez une ? Dites-le sur le Discord, pour que deux personnes ne construisent pas la même.
