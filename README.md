<img src="primordial/data/icone/atelier_primordial.png" width="112" align="right" alt="">

# Atelier primordial 1.29.1: the lab and the open kit in one

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25046240.svg)](https://doi.org/10.5281/zenodo.25046240)

*Français plus bas.*

**To start:** on Windows, double-click `Atelier primordial.cmd`; on macOS and Linux, run `./atelier-primordial.sh`. Either one opens the launcher, and everything else opens from there. The first time, it prepares Python and its libraries in a `.venv` folder inside the kit (a few minutes). The manual: `docs/MANUAL_EN.pdf`.

A three-dimensional Flow-Lenia world in Python (NumPy, PySide6), **preloaded with the models of other researchers** (Lenia, asymptotic Lenia, Flow-Lenia, MaCE, Gray-Scott) to run, compare and correct, the simulated CRISPR, and everything needed to watch the worlds of the paper and run its studies again.

What the Atelier primordial is, with its dated record and fingerprints: `docs/ATELIER_PRIMORDIAL.md`.

[![Atelier primordial in 3 minutes (video)](docs/video_tour_thumbnail.jpg)](https://youtu.be/NkbumUMeLKE)

The 3-minute tour, filmed in the app: [youtu.be/NkbumUMeLKE](https://youtu.be/NkbumUMeLKE).

Paper: S. Rouxel (2026), *A three-dimensional Flow-Lenia laboratory with sealed protocols*, version 3, [doi:10.5281/zenodo.24926102](https://doi.org/10.5281/zenodo.24926102). Discussion: [discord.gg/6xhWtqsrdd](https://discord.gg/6xhWtqsrdd).
Website, with the models and a small lab in the browser: [nftech.github.io/Atelier-primordial](https://nftech.github.io/Atelier-primordial/).

Nothing here is declared alive.

## Start here: the models of other researchers

Open the launcher and press **Models of other researchers** (`raccourcis/MODELES.cmd`, or `python -m primordial modeles`).
Five published models are in it, each written from its paper's equations with the writer kit: **Lenia** (Chan 2019),
**asymptotic Lenia** (Kawaguchi, Suzuki, Arita and Chan 2021), **Flow-Lenia** (Plantec, Hamon, Etcheverry, Oudeyer,
Moulin-Frier and Chan 2023), **MaCE** (Papadopoulos and Guichard 2025) and **Gray-Scott** (Pearson 1993).

- **Views at the top left: 1D, 2D, 3D**, each on, auto or off, for every model at once and the same seed. Their
  models run natively in each dimension; **Rouxel Lenia+**, the Atelier's own engine as published in the paper, runs
  beside them in 3D, seen through cuts in 1D and 2D.
- **Petri dishes:** Rouxel Lenia+ has its own bench, the same as in the live world (3D dishes, printer, chambers);
  their models have a dish bench in 2D and 3D, with Bert Chan's 548 2D and 36 3D creatures from his own files, grown
  in his Lenia as published or in any other model. Click a body in any view to put it in a dish. The size of a dish can be
  chosen on both benches (never smaller than what the body needs): the room a future jar will need.
- **Settings beside the model**, each with its name and what it does, changed while the world runs (as in the live
  world's settings window); for the metaordial model, tick the models that act.
- **Night mode**, on by default (launcher, Settings menu).
- One window or several (a checkbox at the bottom), as many instances of one world as you want, and **dishes**: click a
  body and it goes alone into a new world of the same model. The Atelier opens in the live world, with its bench.
- Untick a component to remove it. **Parameters of all models** sets the scale, the size, the density of the start and
  every setting of every model in one tab.
- **The metaordial model** (`modeles/metaordial.py`): one rule holding the five published models and Rouxel Lenia+
  at one rule (`modeles/rouxel_lenia.py`, equal to the sealed engine to rounding). Switch one operator on and it is
  that model, number for number, in 1D, 2D and 3D (tested); switch several on for mixtures nobody has published.
- **A shared world** (a tab; `modeles/monde_partage.py`): several populations, each on its model, three meeting rules
  to compare (blind, seeing all the matter, sharing the room), the density of rules as a setting. None is chosen.
- **Play with a dish:** click to feed, right click to destroy, as in the game, Chan's creatures included.
- **Before any public release:** `docs/AVANT_LA_SORTIE.md` lists what must run first.
- Read its card beside its code: the equations it implements, what it leaves out, where it deviates, every setting
  with its source. Run the checker on it.
- **Correct it**: the window opens the file on GitHub; the change becomes a pull request, checked by `check_model.py`
  before anyone reads it (`modeles/README.md`, `CONTRIBUTING.md`).

These are our implementations, not the authors' code, written without their explicit permission and not reviewed
by them: corrections are welcome, from the authors first, and any author can ask for a change or a removal. The aim
is a community of researchers comparing models by running them together, correcting each other in the open, and
following shared glossaries (`modeles/README.md`, "Why these models are here"). Your own model goes in the same
folder, written with the dev kit's writer kit (in `devkit/`, beta).

## The manual

**`docs/MANUAL_EN.pdf`** (also Help → Manual in the launcher): the user manual in English, with a picture of every window and every group of
settings: installing, the launcher, the live world (choosing or creating a world, every setting, the keyboard),
locating a spot or a species in the 3D view and in a dish, the bench and the pipette, chambers, other bases and the
mushroom, the example bank, the voxel lab (building a world cell by cell with the brush, the eraser and the pipette), look and play,
the library, situations, the models of other researchers, the studies, the files. To remake it after a change:
`outils/captures_manuel.py` (the pictures) then `outils/manuel/build_manual.py` (the PDF).

## The example bank

`primordial/data/banque_exemple/`: a sample of species found by the author in his own worlds (December 2026), each
with its rule, the physics of its world and its body, read-only. They appear in the live world's species bank marked
"Example", to plant at the point of the cuts or to start a world. `catalogue.csv` says what each one did alone in a
closed dish of its own physics (holds, divides, comes apart, swells; bodies; how far it moved; its kingdom): one run,
one seed, descriptive. Rules that work together in their world, not organisms. Made by `outils/banque_exemple.py`.

## The live world on any base, the laws per spot, air, and a first mushroom

In the live world's settings window, **Base of the world** runs the whole Atelier (walls, terrain, food, heat, light,
CRISPR, kingdoms, mutations) on the law of any model: Rouxel Lenia+ (the default, unchanged to the last digit),
Lenia, asymptotic Lenia, MaCE, Gray-Scott, the metaordial model, or **the laws per spot**: each rule carries a mixture
of the five laws, its descendants inherit it with small changes, and the **Laws** view shows which law holds which
spot (`primordial/bases.py`).

- **Shared test base** (a button, or `python -m primordial vivant --essai`): the same world for everyone, run first
  as it is: the physics of the kept world "Lagune" (a name given by eye at the start; nothing in it is a lagoon), the
  three kingdoms under light, food, heat, terrain, CRISPR, closed walls, seed 2026, a cube of 48, the laws per spot.
  First runs: the densest mixtures take over fast (MaCE, as published, has no limit on crowding). One run, not a result.
- **Air and wet soil** (`primordial/air.py`): every cell is full, air or soil whose pores hold water; matter makes
  its own room and pushes matter, the same limit for every law. Eaten soil opens room.
- **A mushroom** (a button, or `python -m primordial vivant --champignon`; `primordial/champignon.py`): a closed jar,
  wet rich soil, air, one colony of fungi, no plants, no light. The mycelium eats the soil; a large enough colony
  builds a stipe and a cap; the cap lets spores go, which the air, blown from above, scatters with a normal spread;
  they land and can start new colonies; the mushroom rots back into food. Nothing is lost (drift about 1e-16).
  Generations are counted by lineage: a mature mushroom's spores carry a copy of its rule, recorded as its child, so
  a colony or a mushroom grown from spores is generation 2 wherever it stands.
  `outils/film_champignon.py` films it. Every number and step is a proposal; nothing here is declared alive.

## New in 1.29.1 (23 December 2026): save any world as a .atelier file, the manuals

The first published version of 1.29: everything of 1.29.0 below, and:

**Save a world or a dish as `.atelier`.** In 1.29.0 only mined worlds and the batches were recorded. Now the live world and
any Petri dish can be: « ● Record a world that runs » in the Player, or « Record as .atelier » in the menu of its chip. The
state is copied between two steps, so nothing in the world changes (`tests/test_travaux.py` checks it to the last bit). It
stops at 301 pictures or 60 MB; if the world stops, or you quit, what was recorded is kept. The file plays in the Player and
in the website's library (https://nftech.github.io/Atelier-primordial/lecteur/), where nothing is uploaded.

**The tab « See everything » is now « All simulations ».** In French a run is a « simulation », the word of Flow-Lenia.

**The manuals** (English and French) are redone on this version: the Player, .atelier files, addresses, the batches, the
light. The engine is the sealed one, unchanged. Not tested: Windows. Nothing here is declared alive.

## New in 1.29.0 (22 December 2026, a test build, published inside 1.29.1): the light, recorded runs, four batches, the hunt

**The graphics card draws every 3D view, with light.** Until now the OpenGL view (`app/volume.py`) served the live world
only; the gliders, the kits, the miner, the 3D windows and « See everything » were computed on the processor at 200 to
320 pixels, flat, a few times a second. They now go through one shader (`data/eclat.glsl`, `app/eclat.py`): soft shadows,
dark corners, a glow for faint matter, a floor that carries the shadow and passes under a body that travels. The light
shades the measured colour and never turns one hue into another. The live world's surfaces have shadows too. OpenGL 3.3
is enough (Intel Iris Xe); without a graphics card, or with « Processor » in the settings, the old drawing is used. The
engine is untouched: same numbers, same seeds, same seals. Settings: « Fineness of the 3D views ».

**A run is recorded once and seen as often as you like** (`primordial/runs.py`). A `.atelier` file holds the matter of
every kept step and what each view measures: channels, one channel alone, energy, rotation, movement, rule. Every world
mined is recorded as it is computed (the tab Player says all, travellers only, or none).

**The tab Player.** « Mine a world » draws a world of the day and shows it live, with its distance against the 15 cells of
the tournament's rule; a find is replayed from its first step. The library sorts every run by batch, kingdom, channels,
kernel or action. **An address** says a world in one line (`jour/2026-12-22/u7/w123`, `planeur/Y015`, `monde/Lagune/plante`,
`rencontre/Y015/Y234/face`): « Go » opens it, or computes it when it is not here. The website's addresses of a glider work too.

**Four batches** (`python -m primordial lots`, or `raccourcis/LOT_*.cmd`): **Lily** by dominant kingdom, **Toad** by
channels, **Hoper** by kernel, **Peter** by action. They skip what is made, so they can be stopped and started again;
`--part 1/2` and `--part 2/2` share them between two computers.

**The universal player** (`python -m primordial lecteur`): one HTML page, no installation, no network, for any computer or
phone: drop runs on it, or make a page with runs inside to share. It uses the same shader. The website is unchanged.

**Fixed:** a tab pulled out with ⧉ opened an empty window.

**Not tested:** Windows, and a real graphics card (here, OpenGL imitated by the processor). The batches' division is a
proposal. Nothing here is declared alive.

## New in 1.26.0 (20 December 2026): a kept profile, the questline and achievements, the manuals, the dev kit 1.3

**Your profile is kept.** Until 1.25 the settings (language, nickname, data folder, the desk, the quests' options)
were in `config.json` inside the kit's folder, so every new download started blank. From 1.26 they are a profile kept
on your computer, outside the kit: `%APPDATA%\Atelier primordial\profil.json` (Windows),
`~/Library/Application Support/Atelier primordial/profil.json` (macOS), `~/.config/atelier-primordial/profil.json`
(Linux). The first time, 1.26 takes the settings of the newest kit unpacked next to it (copied; the old folder is left
as it is). Your quests' journal, favourites and notes were already in your data folder, which it finds again. The new
tab **Profile** shows it all (nickname, level, XP, achievements, favourites and notes, where it is kept) and carries it
to another computer: « Export my profile » (one zip), « Import a profile » (adds, never removes). For a USB key, a file
named `PORTABLE` in the kit's folder keeps the settings beside the kit as before.


**A music kit.** « Music » (`devkit/kits/musique/`) lets you listen to a body vibrate: each matter (red, green, blue)
is a voice of a chord, loud when the shape of that matter changes during the step and silent when it glides without
changing, so a body that pulses beats; the chord rises with the speed, the sound goes left or right with the
direction, a bell rings at a split. Nothing is composed: these are the world's numbers, step by step. It listens to a
glider alone, or to the live world or a dish that runs; each run keeps `musique.wav` and `pas.csv`. Live sound needs a
sound output and PySide6_Addons. A way to listen, not a measure.

**The questline.** The quests are grouped in six chapters that open one after the other: *First steps* (a glider,
its speed, its birth, its heartbeat), *Meetings*, *Bodies and vesicles*, *Put to the test*, *Scales*, *Confirm*; then
*Other kits*. A chapter opens once one quest of the chapter before it is logged; a kit's discovery opens once another
quest of that kit is. « Free mode » opens everything. A kit can bring its own quests (a list `QUETES` in its module).

**Achievements**, read from your journal, each worth XP once: First step, Jack of all kits (5 kits), The whole
workshop (every kit), Discoverer (3 discoveries) and Explorer (10), The notebook (10 notes), Counter (25 numbers),
Sower (10 different draws), Lagune, Eyes open (« something unexpected » 3 times), From discovery to proof (a lead
noted, then a « Confirm » quest), Faithful (3 days), Crowd point (your log sent once), and one per chapter finished.
A new one is said when you log the quest that brings it, and so is a new level.

**The manuals** (`docs/MANUAL_EN.pdf`, `docs/MANUEL_FR.pdf`) are redone on this version: the desk and its +, the
tab Kits and where kits plug in, Quests and achievements, pause and speed in every view, the pipette into a new dish,
notes and favourites on gliders, the twenty kits. **The dev kit 1.3**: quests for your kit, the desk, scipy
optional, play and pause, threads (`devkit/README.md`, `devkit/BUILD_ON_TOP.md` steps 4 and 5).

## New in 1.25.12 (20 December 2026, a test build, published inside 1.26.0): Quests, play and pause in every view, and fixes

**Quests** (a tab of its own, second in the all-in-one). Seb: « launch all the kits one by one as quests with xp ».
Small try-and-see studies, up to three per kit: ★ easy (try it), ★★ study (one question asked more closely) and
★★★ discovery (experimental: the kit as it is, but larger — a bigger world, four times the steps, more draws — no fixed
question, note anything strange). « Launch » opens the kit on the desk with something drawn at random (a glider, a seed,
a set of rules, the live world, or Lagune for the quests on its vesicles). Afterwards, the log: ticks for what you saw,
counters with **+1** for how many, the step it happened at and how long it lasted, a note. Each logged quest gives XP
(10, 15 or 20, more the first time) on an easy log scale: level 2 at 10 XP, then 25, 48, 81, 132… and no last level.
It goes to `quetes/journal.jsonl` in your data folder. **Making room**: asked once, at the first launch, then kept (the
box « ⚡ Make room » changes it): each launch pauses the live world (unless the quest needs it), the dishes and the
other kits, and closes the tabs of the kits that are not running.
« Send my log to the lab… » opens GitHub with the log written out; you read it, then send it, or not. Each line is a
crowd point: one person's look at one run. Many of them together may say something; one alone is an observation.

**Fixes.**
- **No scipy, no problem.** scipy is optional in the Atelier (the engine and the sealed studies use NumPy's
  Fourier transform), but the body measures (membranes, enclosed pieces) and two kits needed it: « Bodies of the live
  world » failed with « No module named scipy » on a computer without it. They now use `primordial/ndimage_lite.py`,
  NumPy versions of the few tools they need, which give the same results (tests/test_ndimage_lite.py). « Measure this
  computer » and a click on a model's body work without scipy too.
- **The pipette needs no dish first.** After choosing where to take from, « → New dish » puts the sample alone in a
  new dish, under the physics it came from. And a Petri dish opened before the live world (as at every start) now
  reaches it: its « Live world » button for the pipette is there.

**Play, pause and speed in every view**

Seb: « there is no play button, speed, nothing ». The view every kit shows (the 3D picture, the curves, the
moments) now has, under its curves: **⏸ Pause / ▶ Resume** for the run that feeds it (the space bar too; for a run
that has its own pause, the chip at the top pauses with it), a **speed** (full, fast, medium, slow, very slow: a
wait at each picture, to watch it happen) and **▶ Replay**, which plays the kept moments from the first (or from
where you are) to the last at that speed. ● Live comes back to now. Mirrors and mixes and all the other kits get it
at once (`primordial/app/regard.py`: `toggle_run`, `_wait_here`, `_replay`).

## New in 1.25.11 (19 December 2026, a pre-release: on the website to try; 1.25.7 stays the version to use and cite): nothing opens elsewhere, the release workflow in the repo, and details

**How a version is made, checked and published** is now written down and carried by tools in the repository, so
anyone can do it the same way: `PUBLIER.md` (the steps, and who does what), `outils/version.py` (the version set
everywhere it is written), `outils/tests.py` (every test in one command, on every core: about 4 minutes instead of 8
on a 2-core computer), `outils/tout_en_un.py` (the all-in-one zip; its kits are listed in
`devkit/kits/tout_en_un.json`), `outils/avant_publication.py` (every check that a version is whole and says the same
thing everywhere, including the zip you are about to hand out) and `outils/notes_de_version.py` (the release notes).
The zip attached to the GitHub release of 1.25.7 was the test build: the check now catches that.

**Nothing opens elsewhere; the + puts tools and kits on the desk.** The windows older tools still opened on their
own (a model's window and the dishes of the models, the printer, a comparison, the chambers, the map of paths, the
glider search, the bank of organelles, the library from the live world, the voxel workshop's views, the 3D views)
now come onto the desk as tabs, and leave it when closed (`primordial/app/onglets.py`). The classic launcher opens its
tools on the desk too, instead of starting other programs, and the models send a world to this window's live world.
The **+** of the desk says where what you add lands: on the whole desk, beside at half, or beside in small (kept for
next time); then the tools, then the kits by what they plug into. A tool already open is moved there. A 3D view
lands beside, in small. The strip at the top now shows what every tool runs, the older ones included (a thread or a
process, with its Stop), not only five of them.

**A crash found and fixed.** Running the tests two at a time showed a way for the Atelier to die: the glider
preview asked its thread to stop, waited 5 seconds (the window frozen), then let go of it; on a busy computer (the
live world running, the preview at idle priority) the thread could still be finishing its step, and Qt ends the
whole program when a running thread is let go (« QThread: Destroyed while thread is still running »). Now every
thread started in the Atelier is kept until it has finished, and the threads still running when the program ends are
asked to stop and waited for (`primordial/app/fils.py`). The preview no longer freezes the window for 5 seconds.

**Details.**
- A kit asked from the Gliders tab now takes a **lead** (P021…) or **one of your mined worlds** as well as a glider of
  the catalogue (`tournoi.entry_of` reads them). A code a kit's own list lacks is added and chosen: before, it fell
  silently on the first glider of the list, and so did *Mirrors and mixes* for every glider.
- The tab Kits opens each kit's **note**.
- The walk counts Qt's repeated « QOpenGLWidget: Failed to create context » (a computer without OpenGL, the views
  drawn on the processor) into one line, and runs the kits' own tests too.
- The chip of a kit says « Mass limits: … » in English, not « Mass limits : … ».

## New in 1.25.9 and 1.25.10 (19 December 2026, test builds, not on the website): where the kits plug in, and nine more

**Where the kits plug in.** There are many kits now, each with its own rules. A kit says what it plugs into
(`prise` in its `TOOL`): a glider, a world that runs, a recipe, or another kit's run. The new tab **Kits**
(`primordial/app/prises.py`) lists every kit of the download under its socket, with its question, **its rules** (the
numbers it decides with, read from the kit itself; each is a proposal) and a button to open it. In the Gliders tab,
**« Ask a kit… »** opens a kit with the chosen glider already in it. Since 1.25.10 the other sockets are in the window
too: the menu of a running world's chip (the strip at the top) has a line « Kit: … » for each kit that plugs into a
world, and a kit run that is done offers **« Confirm this lead »**, which opens that kit on this very run.

**The kit bench** (`primordial/app/banc_kit.py`): what the small kits share (grow a glider at the reference, at dt/2
or on the finer grid; follow a body; a batch of jobs in a thread; the tab around it), so that a kit is its question
and little else: the nine below are 60 to 150 lines each.

- **Guest alone** (`invite`): each glider alone in every other's world: the control for the table of meetings.
- **Noise baseline** (`temoin`): a world's membranes and organelles counted against noise copies of itself.
- **Heartbeat** (`pouls`): the period of a travelling body's changes of shape.
- **Steer the birth** (`coup_de_pouce`): the smallest nudge that makes a round ball take off, and where it goes.
- **Wound and heal** (`blessure`): cut a share off the front, the back or the side.
- **Mass limits** (`masse`): the same glider with less or more matter.
- **Family tree** (`lignee`): follow a dish; when it splits, a dish a daughter, and who came from whom.
- **Gas of gliders** (`gaz`): many copies in one world, and the crowding at which they merge.
- **Confirm this lead** (`confirmer`): run a kit's result again at dt/2 and on the finer grid: holds, time, space,
  artefact.

First runs, all exploratory (one glider, one short run each): a nudge of 1 % made Y015's round ball take off exactly
away from its heavier side; with 30 % cut off, Y015 kept 84 % of its speed cut at the back and 27 % cut at the front;
it travels at half its matter and not at twice; Y140 alone in Y015's world turned by only 28°.

## New in 1.25.8 (19 December 2026, a test build that was not published): six kits to ask questions with

Each is a tab of the all-in-one, lives in `devkit/kits/<name>/` with its note, and saves what it does in your data
folder. The words they use and their thresholds are proposals; what a first run gave is a lead, not a result.

- **Vesicle to dish** (`vesicule`): look at the live world or a dish, see its bodies listed with the candidate
  vesicles first (a membrane, organelles, a hollow), choose one, and send it alone to a dish cut for it. The vesicles
  sent are followed: bodies, membrane, organelles, matter.
- **Scale ladder** (`echelle`): the same cloud recipe at 32, 48, 64, 96 and more, the rungs sized from the measure of
  your computer. At equal volume several small worlds stand for one large, so what the large one has more is an
  effect of size. The starting cloud is the control, and a change of scale is said only past counting noise.
- **The drawing** (`dessin`): a yellow outline, a purple lattice, a small green piece, painted in 3D (a ball or a
  capsule) as a starting world, then run under one set of rules or many, ranked by what they keep of it.
- **Table of meetings** (`rencontres`): every pair of the gliders ticked, in the four meetings, one word for each
  outcome (pass, together, deflected, merged, new kind…), every number kept in `table.csv`.
- **Blend to a ball** (`fondu`): a travelling body mixed step by step with a round ball of the same matter; where it
  stops travelling, and whether suddenly.
- **Birth clock** (`naissance`): from the starting ball to the travelling body: the calm, take-off, settled speed.

The measure of a **membrane** changed (`primordial/organites.py`): one channel holds the skin (the two layers
nearest the outside, holes filled) and another the core (the inner half by depth), judged by matter. The painted
drawing is its test. *Mirrors and mixes* now tells the headings the two bodies start with.

## New in 1.25.7 (19 December 2026): the fix for 1.25.6, scaling up, and looking inside the bodies

**1.25.7 replaces 1.25.6**, where closing a 3D window then opening it again could make the Atelier quit. Tested on
the computer where it happened before it was published. The user manual is still the one of 1.25.6: what is below is
not in it yet.

- **More stable.** A 3D window that is closed is now only hidden and shown again when asked: nothing is torn down and
  built again (closing one then opening it again made the Atelier die on a tester's computer). If something does go
  wrong, `atelier_journal.log` in your data folder keeps the error, and where each thread was if the program dies.
- **See everything** (the tool « Tout voir »): everything that runs on one screen, each in a small 3D view with its
  time-lapse (a slider, ▶ to play it again); ⤢ puts one in big. One thread draws them all: the views are centralised.
- **The keys 1 to 9** show the first to ninth tab (each tab says its number); Ctrl+1 to Ctrl+9 do it from anywhere (in the live world the plain keys choose its worlds, as before). **★** keeps the layout: the tools open,
  their order and the ones beside come back at the next start.
- **Favourites and notes on gliders** (Gliders tab): ★ keeps a glider, a lead or one of your mined worlds among your
  favourites, and « Note… » attaches a private note to it (a remark, a small problem). Both stay on your computer
  (`planeurs_marques.json` in your data folder). « Keep and send to the lab » also opens GitHub with the note written:
  a note on the body's page when the lab has registered it, a plain issue otherwise. It is never a tournament entry.
- **Noise and speed** (`devkit/kits/bruit/`, a tab of the all-in-one): does a shaken glider travel faster? The same
  body without noise, then with it, several draws; in all the channels or one.
- **Measure this computer** (`raccourcis/MESURER_CET_ORDINATEUR.cmd`, `python -m primordial machine`, or the button of
  the Clouds tab): the time of a step on YOUR machine for bigger and bigger cubes and several numbers of cores. It says
  the fastest number of cores here, the biggest cube comfortable to watch, the biggest for a long run. The Clouds tab
  then gives its estimates from your own numbers instead of the lab's small computer.
- **The content first.** The Bodies kit says the size the content needs: a cube that holds the bodies it sees with
  room to move (`machine.side_for`), and what a step of it costs on this computer. The world is fitted to the content.
- **Inside the bodies** (`primordial/organites.py`, proposals of words and thresholds): a **membrane** (one channel
  dominates the surface, another the inside), **organelles** (enclosed pieces where another channel dominates, smaller
  than their host), hollow bodies, and the **turns** of the curves (a rise that starts to fall, a fall that starts to
  rise), marked in purple as a run goes. The kit *Bodies of the live world* shows them, for the live world and for a
  cloud of the Clouds tab.

## New in 1.25.6 (19 December 2026): the publishable version, archived on Zenodo

**Archived on Zenodo** as a new version of the 1.22.0 record, with the whole kit and dev kit 1.2.2: the glider register
(`planeurs/`) and the leads P001 to P021 (`pistes/`), each with its seed, are dated there. See « How to cite ».
- **The user manual, redone** (`docs/MANUAL_EN.pdf`, `docs/MANUEL_FR.pdf`): new chapters on the window, the strip at the
  top and the 3D windows, gliders and open space, the robustness test, Mirrors and mixes, films and videos, clouds,
  the walk; every screen captured again on this version, in English and in French.
- **Build on top** (`devkit/BUILD_ON_TOP.md`): a guide in steps, each with a complete example kit that runs:
  *Speed and path* (`devkit/kits/vitesse/`: a world of your own, measured), *Bodies of the live world*
  (`devkit/kits/corps_vivant/`: watch a running world without stepping it; hollow bodies, splits, mergers) and
  *Mirrors and mixes*. The all-in-one download installs all three as tabs.
- **The window fits the screen**: a long row of buttons on the bench and a long line on the Films tab no longer force
  it wider than the screen (it stayed 1662 pixels wide at least, 3170 with a few tools beside); rows now wrap.
- `outils/empreintes.py` writes and checks `EMPREINTES.txt`, the SHA-256 of every file of the deposit.

## New in 1.25.5 (19 December 2026): every 3D button opens a 3D view, drawn faster


A fix of 1.25.4. Pressing 👁 3D, or « Its 3D view » on a dish, did not show the 3D for most things: a dish's view
needed a graphics card and could open behind the window, and the live world, the robustness test and the clouds had
no 3D view at all (their button only showed their tab).
- **One 3D window for anything that runs** (`regard.Window3D`): a dish, the live world, the robustness test, a cloud.
  It is drawn on the processor (no graphics card needed), it stays above the Atelier's window, pressing the button
  again brings the same window back, and it holds the Regard view: follow and frame, drag to turn, the wheel to come
  closer, three flat views, and the moments seen since it opened.
- **Faster 3D pictures** (`regard.picture`): the same picture as before (at most one shade in 255 apart, checked by a
  test), 3 to 5 times faster: only rays that cross the matter are followed, only samples near matter computed.
  Cubes bigger than 128 are shrunk before they are drawn, without losing a thin body.
- **Lighter on the processor**: a view hidden behind another tab, or a folded window, draws nothing; turning by
  itself, a view rests three times as long as a picture took (a quarter of a core at most). The simulations come first.

## New in 1.25.4 (19 December 2026): mixing gliders, a strip that shows everything, a library that sorts

- **Mirrors and mixes.** The Mirrors tab now also sends a glider A at **another glider B**: head-on, B behind A,
  crossing at a right angle, or born side by side. Each body first grows alone in its own world, then is picked up
  whole (a smart pipette) and put in the host's world, A's or B's as you choose: a world has one physics, the host's;
  the guest keeps its own rule (its weights). Green is the matter under the host's rule, orange under the guest's;
  the curves follow each share; purple marks a change that holds. Your own mined worlds that travel are in the lists.
  Exploratory: nothing here is a result yet.
- **The strip at the top shows every process.** Chips wrap over lines (three in sight, then it scrolls), shorten when
  many run (the whole text on hover), and the label counts what needs a look: errors, things spotted, slow, paused.
- **One 3D button, and it works.** A dish's `👁 3D` opens its 3D view (before, it only chose the dish and a second
  menu line opened the view).
- **The library sorts.** A card shows ★ on green when the species is already in your bank, and in purple when its
  « mixing potential » is high: a proposal, from what it did in its own world (its biggest share of matter, how many
  species it faced, whether it was still there at the end). Filters: not yet in my bank, already in my bank, still
  there at the end, high potential not kept yet; and an order by potential.

## New in 1.25.4, from its test builds 1.25.2 and 1.25.3 (not published): seeing well, and a kit that checks itself

1.25.3 is 1.25.2 as one all-in-one download: the kit, the dev kit 1.2.2 and the Mirrors tab, one file to start.

- **The walk.** `raccourcis/VERIFIER_CE_KIT.cmd` on Windows, `./atelier-primordial.sh parcours` elsewhere: the kit checks its own window on
  your computer. It opens every tool in turn with a temporary data folder, catches any error, then runs the window's
  own checks (a glider previewed, a lead in open space, a dish past its first save, the live world closed with dishes
  running, an export, a video, the robustness test). It ends with « The walk went well » or the list of what failed,
  kept in `parcours_dernier.txt` to send us. This is the answer to 1.25.0: a download you can check before trusting it.
- **Seeing well.** The 3D views follow the matter and frame it: a small body fills the view. Drag to turn, the wheel
  to come closer, a double click to frame again, also while paused. A thin haze of matter no longer fogs the picture.
- **Regard** (`primordial/app/regard.py`): one panel for tools and kits: the 3D view, three flat views of the whole
  cube seen through, curves of the measures with what happened in purple, and kept moments with a slider.
- **Videos with their options**: from a dish's chip, « A video… » asks first: a 3D tour of the dish as it runs or what
  it recorded, the size (Discord, Nitro, HD, 4K), the colours, the length, the title, and the name of who made it.
- **The Mirrors kit** (its own download, made with the dev kit): a glider and its exact mirror image sent at each
  other; shift one or put a slab of matter between them.
The engine is unchanged (the same SHA-256 as in 1.22.0); 1.22.0 stays the version to cite.

## New in 1.25.1 (19 December 2026): the 1.25 window, fixed and finished

1.25.0, the pre-release of 18 December, did not work properly and is kept on the website as an example of what not to
push: opening a lead or a mined world in open space did nothing, a glider in open space stopped on its first saved
path point, closing the live world stopped every Petri dish, and the top strip flickered. 1.25.1 fixes them all, and
finishes what 1.25 began. The engine is unchanged (the same SHA-256 as in 1.22.0); 1.22.0 stays the version to cite.

- **See the gliders.** A 3D viewer under the glider list: click a glider, a lead or one of your mined worlds and it
  travels, replayed as the tournament's check replays it. It uses only the computer's free time.
- **Open space beside the list**, in a second pane, not a tab behind it (⫼ moves any tab beside, or back).
- **My mined worlds**: every world this computer has mined, every day, kept to try again.
- **The top strip in colours**: green running, pastel blue paused, orange a warning, red an error (a dish stopped on an
  error stays there), purple something to look at (a world that travels); a pastel yellow 👁 3D button on each. A click
  on a chip opens its menu: show, 3D view, pause, save point, its data, export as a zip, a video, stop. Long work fills
  its chip as it goes. The strip keeps its buttons: it no longer flickers.
- **Robustness presets** (`primordial/robustesse.py`, the Robustness tab, `python -m primordial robustesse CODE`): the
  lab's refinement test for any glider, lead or mined world, the reference, half the time step and a grid 1.5 times
  finer side by side in the same physical time, with the verdict in colour. It gives the lab's numbers to the last
  digit (Heloara aurantalis, reference: 63.87 cells, straightness 0.978).
- **Background jobs**: a run's data exported as one zip; a video of any dish from the pictures it recorded; films asked
  from anywhere wait their turn in the strip. Simulations and their saves come first.
- Start tabs: Gliders, the classic launcher, Petri dish, live world. Closing a tab with work running asks first.

## New in 1.25.0 pre-release: one window, every tool in a tab (18 December 2026, the 18:00 France time update)

A pre-release for testers: not archived. The engine (`primordial/univers3d.py`) is unchanged: the same SHA-256 as in
1.22.0. The version that can be cited is still 1.22.0 (`CITATION.cff`, doi:10.5281/zenodo.25046241).

- **One window** (`primordial/app/poste.py`). `Atelier primordial.cmd`, `./atelier-primordial.sh` and
  `python -m primordial` now open it. Every tool is a tab; it starts with **Gliders**, the **Petri dish** and the
  **live world**, in that order. The **+** button opens any other tool, so nothing is open that you did not ask for.
  A tab can be pulled out into its own window (⧉) and goes back when that window closes.
- **Everything that runs, at the top.** A strip lists every simulation running in any tab (live world, each Petri
  dish, a miner, a study) with its step and its time per step, and a pause button for each.
- **Settings**: drawing of the 3D views on the graphics card or the processor; how many cores the engine may use per
  simulation (one or several give the same numbers, bit for bit: checked); the tools open at start and their order;
  and what a trial keeps (Light, Normal, Full; Normal by default).
- **Gliders tab** (`primordial/app/onglet_planeurs.py`): the Study 10 catalogue, the leads (latest found first) and the
  leads set aside, each one click from open space; and a miner for the day's seed space: choose a universe (1 to 100),
  it tries untried worlds and stops at a body that travels, which you can open, send to the tournament, or send in
  your results. A world mined here is a preview: only the lab's daily check counts.
- **Studies tab** (`primordial/app/onglet_etudes.py`): Studies 1 to 10, their questions, protocols, seals, DOIs and
  results, and every one the kit can run again (6, 8, 9, 10), from a miniature trial to the whole study. Study 7 is
  not disclosed. The Study 9 and Study 10 programs and data are now in the kit, byte for byte as sealed.
- **Films tab** (`primordial/films.py`, `primordial/app/onglet_films.py`, or `python -m primordial films`): one glider
  or the day's best checked movers in one MP4, each replayed as the tournament's check replays it. The views side by
  side, each in its own box, the first one big: channels, energy, rotation, movement, the rule, the path from above;
  the camera can turn. Qualities: Discord (720p, 20 MB at most), Discord Nitro Basic (1080p, 50 MB), HD, 4K. With
  ffmpeg the size is aimed at and checked; without it, Qt's own recorder aims at it.
- **Clouds tab** (`primordial/nuages.py`, or `python -m primordial nuage`): a huge world that starts as a diffuse cloud
  of matter, drawn from a seed, where bodies can condense. The rules of a catalogue glider's world, or a random draw
  with several strains side by side. About 790 bytes a cell: a cube of 128 needs about 1.7 GB, 256 about 13 GB; the
  memory and the time are given before it starts (`--estimer`). Views, a series and save points are written as it goes.
  Made for computers bigger than the lab's.
- The 1.24 launcher stays: `python -m primordial accueil`, or **+ → Classic launcher**.

## New in 1.24.0 beta: open space, leads and the glider tournament (18 December 2026)

A beta to test: not archived yet. The engine (`primordial/univers3d.py`) is unchanged: the same SHA-256 as in 1.22.0.
The version that can be cited is still 1.22.0 (`CITATION.cff`, doi:10.5281/zenodo.25046241).

- **1.23: dishes with no walls** (`primordial/espace_ouvert.py`). A dish in open space is computed only around its
  body: the box follows it, so it can travel for ever, and a box of 48 costs about a quarter of a cube of 64.
  `raccourcis/ESPACE_OUVERT.cmd` (or « Les planeurs en espace ouvert » in the launcher, or `python -m primordial espace`)
  opens the Petri bench with the gliders whose settings and seeds are public (doi:10.5281/zenodo.25317469), or any
  Study 10 world by its code, each starting as in the study. All the boxes have the same side: the same zoom. Before a
  body leaves the zone around the middle of its box, a save point is written (`reprises/`), then the box re-centres;
  « Rouvrir… » takes a save point back to the bench, still in open space.
- **1.24: boxes and maps.** « En espace ouvert » copies any dish's body into a box with no walls; « Une boîte par
  morceau » copies each piece of a body that has split into a box of its own; « Dessiner une boîte » copies what lies
  under a rectangle drawn on the picture. « Carte des chemins » draws the path of every open dish from one start point,
  at one scale, with rings, seen from above and from the side; each path is also kept as `chemin.csv`.
- Checked: each glider starts from its Study 10 ball, cell for cell; over 3,000 steps the distances are those of the
  archived open-space runs (Thalia 196.9 and 196.9, Itheoma 97.5 and 97.5); matter is accounted for to 1e-8. A box
  that re-centres changes nothing in the physics to rounding (1e-15); with several species, the chance that decides
  which species takes a cell falls differently after a shift (the same law, another draw). `tests/test_espace_ouvert.py`.
- Limits (PROPOSALS): open space carries matter and its rules only (no rock, food, heat or light); side 48, zone 6
  cells, edge 2 cells; one physics per box, so two gliders from different worlds cannot meet as themselves.
- **The leads register** (`pistes/`): every possible glider, behaviour and meeting seen in the exploratory runs since
  Study 10, with its settings and seeds (`reglages.json`), its numbers at each stage and its video. A lead goes through
  four stages: 1 seen once, 2 holds in open space, 3 holds under refinement (half the time step, a grid 1.5 times
  finer), 4 named in the catalogue. Names come from the rule by the kit's fixed recipe (`especes.py`); the finder may
  add a variety name in `pistes/noms_var.json`. The glider page of the website shows the register.
- **The glider tournament** (`primordial/tournoi.py`, PROPOSAL). A glider is shared as an entry of about 3 KB: its
  world's settings and its ball's seed (`python -m primordial tournoi fiche CODE`). `CHERCHER_DES_PLANEURS.cmd` (or
  `tournoi chercher N`) draws N new worlds as Study 10 did, from a master seed of your own, skips every seed already
  tried, and writes an entry for each world whose body travels. Entries are sent from the website (`tournoi.html`) as
  GitHub issues. Once a day the lab's computer checks every new one the same way (`TOURNOI_DU_JOUR.cmd`, or
  `tournoi jour`): open space, box 48, 3,000 steps; a glider that travels by Study 10's rule is registered
  (`planeurs/registre.json`) with its finder's GitHub name and the date it was sent; every check is kept in
  `planeurs/verifications.jsonl`, with the kit version and the engine's fingerprint. Rankings: the farthest and the
  biggest, all time and by week. `tests/test_tournoi.py`.
- **The parameters of the day: code is law.** Each UTC day has one set of global parameters, computed by the code from
  the date and the model's generation (`python -m primordial tournoi parametres`): the generation and its engine's
  fingerprint, the day's master seed (SHA-256 of the date, the generation and the engine), its seed space (worlds 0
  to 999) and the check's numbers. `tournoi chercher` mines the day's space; an entry of the day is just its date and
  world number, and only those entries count in that day's ranking. Each generation of the Rouxel Lenia models has
  its own engine, hence its own seed spaces and rankings; generation 1 is the sealed engine of Study 10.
- **100 universes a day** (from 18 December 2026): each day's space holds 100 universes of 1,000 worlds. Universe 1
  is the day's first space, unchanged; universes 11, 22, 33 ... 99 are two-channel universes (one channel of the ball
  emptied at the start: red, green, blue in turn). `tournoi chercher 10 u37` mines universe 37; the miner has a menu.
- **In the browser** (`miner.html` on the website): the same Python, the sealed engine unchanged, runs on the visitor's
  computer with Pyodide and mines the day's space, showing the body in 3D, channel by channel, with its path. A
  browser run is a preview: the lab's daily run is the only check that counts.
- **Every body has its page** (`corps.html`), named by the first 12 characters of its fingerprint, with its seeds,
  checks, videos and the notes people add when they run it (`.github/ISSUE_TEMPLATE/note.yml`; kept by the daily run
  in `planeurs/notes.jsonl`). A world the lab has already published is not registered for anyone else.

## New in 1.22.0: the whole lab

Kit 1.21.0 carried the engine, the studies and a window to watch. 1.22.0 adds the lab itself, as it stood on
7 December 2026, with everything it needs. Each window or task opens from the launcher, from its shortcut in `raccourcis/` (Windows), or with its word after `./atelier-primordial.sh` or `python -m primordial`:

- **The lab's window** (`ATELIER.cmd`, or `atelier`): worlds to create and edit, the cuts (XY, XZ, YZ and oblique),
  the voxel under the cursor, layers, the plan and its checkpoints, history and branches, exports; from its toolbar,
  the Chan reference, the mixed ecosystem and the tesseract.
- **The live world** (`MONDE_VIVANT.cmd`, or `vivant`) with its parameters, four views and the body tracker.
- **The library of species** (`BIBLIOTHEQUE.cmd`, or `bibliotheque`): every species of every saved world, as cards
  with portraits, numbers, share over time and family tree.
- **Situations** (`SITUATIONS.cmd`, or `situations`): situations drawn and run in series (walls, food, heat, light,
  waves, chaos, events on the way), and the glider search.
- **The Petri bench** (`BANC_AVEUGLE.cmd`, `BANC_VUES.cmd`, or `banc`): a body grown alone in a closed dish, in
  double blind, with the twelve blind dishes; the chambers, the pile, the grid, folds and pockets, voxels and films.
- **The searches and the replication** (`REPLICATION.cmd`, or `replication`): gliders, divisions, relative motion.
- **Study 8, fungal transit** (`ETUDE_8.cmd`, or `etude8`): a DRAFT protocol open for comment, **not sealed, not run
  on a real world**. Its protocol file is not in the kit yet.
- **The lab's own tests** (`tests/`, 380 tests: `python -m pytest tests`), the research protocols 1 to 6, the results
  of Studies 0 to 4 (`docs/RESULTATS_0_4.md`) and the lab's result folders (`resultats/`: the Petri bench, the glider hunt,
  bodies in layers, folds and poles, research 1 to 4, Chan's Lenia references).
- **The 4D matrix used by the tesseract** (`primordial/baloo_parts/`).
- **The lab's notes**, as written while it was built (in French): `LISEZ_MOI.md` (the full history), and in `docs/`:
  `PLAN_REPRISE.md`, `CONCEPT_TESSERACT.md`, `ETUDE_PROMPTS.md`.

**Languages, copy and paste, and the words page.**

- Every text of the interface has an ID (`lab.window.lancer_le_plan`), its source text written beside it in the code.
  **English and French are the base: both are complete, 1,197 IDs**, including the labels of the engine's tables
  (views, walls, kingdoms, surfaces, the dishes' media and places, the words given to movements and repairs). Every other language is built by its speakers
  from that base, on the words page or by pull request. Variants live in `langs/<tag>/strings.json`: `fr` and `en`,
  `de-x-auto`, `es-x-auto`, `ja-x-auto`, `zh-Hans-x-auto` (the kit's texts, AI translations not yet checked), and
  four open variants for native speakers using the terms of Bert Chan's glossary (`ja-x-chan-native`,
  `ko-x-chan-native`, `zh-Hans-x-chan-native`, `zh-Hant-x-chan-native`). A missing text falls back along the
  variant's parents, then English, then the source.
- **The first launch asks two things:** the language (English, French, and every variant that already has texts,
  with its share of the interface) and a name or nickname, optional, that stays on the computer and signs the game's
  scores. Everything opens in that language from then on; the Language menu changes it.
- On screen, everything is in the chosen language. Names stay as they are (worlds, species, the kept physics,
  scenarios, folders), and the saved files keep one language (French): the journal, the notebooks, the CSV files.
- **Ctrl+C** after clicking anything copies its ID, its text and source, the file and function that show it, the
  version, the variant and the world on screen (settings, seed, step, fingerprints). **Ctrl+Shift+C** copies the ID
  alone. **Ctrl+V** in the live world or the viewer opens a copied world, same settings and seed.
- The **words page** (`wiki.html` on the website) lists every ID with the definitions of its words, and turns a
  proposal into a GitHub issue; a maintainer's label `approved` commits it (`CONTRIBUTING.md`).
- Your own variant, public or private: `modeles_langue/`. About 280 texts still have no ID (mostly style sheets,
  number formats, file lines and rare messages): `python outils/langues_reste.py` lists them.

The full list of what the lab can do, version by version: `docs/FUNCTIONS_1.22.0.md`.

The kit's launcher opens all of it: `Atelier primordial.cmd` (Windows) or `./atelier-primordial.sh` (macOS, Linux), or
`python -m primordial` with no command. `raccourcis/ATELIER.cmd` (or `atelier`) opens the lab's window.

**The engine and Study 6.** The engine gained two lines for Study 8: fungi pass food along their body, only in a world
that switches `champignons.transit` on, which no world of Study 6 does. The engine as Study 6 sealed it is kept
unchanged in `sceaux/etude6/univers3d.py`. `python verifier.py` checks that copy against the seal, then checks that the
engine in use is that file plus exactly those two lines. Studies and replays are unchanged: the miniature check gives
the same fingerprint as kit 1.21.0, and the two sealed worlds of 9 December 2026 replay to the same state.

## What is in it

In it:

- **The engine that ran Study 6.** The six files Study 6 sealed before its first world are here unchanged. `python verifier.py` checks them against the seal (`SCEAU_ETUDE_6.txt`).
- **A window to watch the worlds, with the mouse only:** the nine kept physics, the 18 starts of Study 6 (without CRISPR, with it, and with CRISPR but no insertions), and the worlds of the capture run. Every world is rebuilt from its settings and seed, so everyone sees the same world.
- **Study 6, exactly:** the same plan, seeds and key, from the first world to the verdict.
- **Study 6 on new seeds,** drawn from your own master seed.
- **Pictures and film frames,** made the same way as in the paper.
- **A check that takes a few minutes,** and an export of every number to CSV.

Since 1.22.0, the lab's editing tools are in it too (see above). Many of them are still changing: their tests pass, but no study has been sealed on them.

## Start: one click

**Windows:** double-click `Atelier primordial.cmd`. **macOS and Linux:** run `./atelier-primordial.sh`. The launcher opens:

- **Menus:** File (the data folder), Settings (background, lines between colours, colour strength, shading of kept pictures), Language (English, Français, Deutsch, Español, 日本語, 中文), Help.
- **Buttons:** every command below, one click each. Long tasks show their lines in the panel at the bottom and can be stopped.

The full manual is `docs/MANUAL_EN.pdf` (1.25.6, English) and `docs/MANUEL_FR.pdf` (1.25.6, French; with the launcher in French, Help → Manual opens it). The shorter manuals of 1.21.0, in English and French, are kept in `docs/manuels_1.21.0/`.

## Install

You need Python 3.12 or later, 64-bit.

- **Windows:** double-click `Atelier primordial.cmd`. The first time, it finds Python (and offers to install it with winget if it is missing), then prepares the libraries in a `.venv` folder inside the kit, which takes a few minutes. Nothing is installed outside the kit's folder, except Python itself if you say yes.
- **macOS and Linux:** run `./atelier-primordial.sh`, or follow it with a command name to open one window or task directly, for example `./atelier-primordial.sh regarder`.
- **A shortcut with the icon:** in the launcher, File, Shortcut on the desktop (Windows and Linux).

**The folder.**

- `Atelier primordial.cmd`, `atelier-primordial.sh`: start here.
- `raccourcis/`: Windows shortcuts that open one window or task directly (the table below).
- `docs/`: the manual, the dated record, the release notes and the lab's notes.
- `devkit/`: the open dev kit 1.4 (beta), to make your own kit (a question of yours as a tab, in one Python file) or to write your own math model by hand or with an AI agent and check it, with its manual (`devkit/Atelier_primordial_devkit_1.4_manual.pdf`) and seven finished models to learn from. Also on the website: https://nftech.github.io/Atelier-primordial/devkit.html
- `PROTOCOLE_RECHERCHE*.md` and `SCEAU_ETUDE_6.txt`: the research protocols and Study 6's seal. They stay at the top because the sealed code and `verifier.py` read them there.
- `primordial/` (the lab), `modeles/` (the models of other researchers), `tests/`, `langs/` and `modeles_langue/` (languages), `outils/` (tools), `resultats/` (results), `sceaux/` (the sealed engine).

## Commands

| Windows file (`raccourcis/`) | Command | What it does | Time |
|---|---|---|---|
| `Atelier primordial.cmd` (top folder) | none, or `accueil` | The launcher: every command one click away. | live |
| `MODELES.cmd` | `modeles` | The models of other researchers: run, compare, check, correct on GitHub. | live |
| `ATELIER.cmd` | `atelier` | The lab's window. `MONDE_VIVANT.cmd`, `BIBLIOTHEQUE.cmd`, `SITUATIONS.cmd`: its other windows. | live |
| `BANC_AVEUGLE.cmd` | `banc` | The Petri bench in double blind, in the console (`BANC_VUES.cmd`: `banc points`). | minutes to hours |
| `REPLICATION.cmd` | `replication` | One batch of the sealed replication, in the console. | hours |
| `ETUDE_8.cmd` | `etude8` | Study 8, a draft not sealed. | several hours |
| `REGARDER.cmd` | `regarder` | The window. Drag to turn, use the wheel to cut, right-click to change the colours, double-click to pause. Its research notebook is described below. | live |
| `JOUER.cmd` | `regarder` | The same window; press Play for a game. | 2 to 3 minutes a game |
| `ESSAI.cmd` | `essai` | Study 6 in miniature (cubes of 16, 40 steps), compared with the result obtained when the kit was made. | a few minutes |
| `ETUDE_6.cmd` | `etude6` | Study 6 again, exactly: 72 worlds of 40³ for 800 steps, blind, then the verdict. It resumes if stopped. | about 2 to 3 hours |
| `RELANCE_6.cmd` | `relance6 SEED [--par-physique N]` | Study 6 on new seeds drawn from your master seed: N seeds per physics (2 by default), none used by Studies 4, 5 or 6. | about 2 to 3 hours for N = 2 |
| | `web FOLDER` | A film capture as a web page you host yourself (GitHub Pages, Netlify, your own server). `servir FOLDER` shows it on your computer. | a few minutes |
| `FILM.cmd` | `film` | Frames for a film: worlds that move, and the views of the jar on the same instant. | about an hour |
| | `images` | The pictures of the paper's capture run. | a few minutes |
| | `csv FOLDER` | Every number of a finished study as CSV files. | seconds |

Everything is written to `Documents/Atelier primordial`, in a new folder each time. Nothing is written over.

## The game: feed or destroy

In the window, press **Play**. The chosen world starts again from step 0 and runs for 600 steps. You have 30 clicks:

- **Left click on matter** adds matter in a ball around that cell. **Right click** removes all the matter in the ball.
- **+ and -** change the size of the ball.
- **Score:** the effective number of rules at the end, which counts how many rules really share the world. It is the measure of the paper.

Every game is kept in the notebook (`partie_….json`). The file holds the clicks, each with its step, cell and size, plus the score and a SHA-256 fingerprint of all of it. `meilleurs_scores.json` lists your best games.

A world is a deterministic function of its settings, its seed and the clicks, so anyone can replay a game and check its score: `python -m primordial verifier_partie partie_….json`. A changed score, or a changed click, no longer matches its fingerprint. On another computer the last digits of the score can differ, and the check says by how much.

To post a score, share the game file on the Discord: the fingerprint lets anyone check it.

## The research notebook: keep and share what you see

The window writes everything to `Documents/Atelier primordial/carnet`, with times in UTC:

- **Picture:** the picture and a sheet giving the world, seed, step, view and what the world holds.
- **Note:** a dated note about what you see, tied to the world and the step. `CARNET.md` lists every note and creature.
- **Keep creature:** a folder with everything needed to see this world again. It holds the recipe (settings, seed, step), the state (the matter and the rules, as NumPy arrays), the picture, and their SHA-256 fingerprints.
- **Open:** a creature someone shared. The world is rebuilt from its recipe and played to its step, so you see what they saw. On one computer the replay gives exactly the same matter; across computers the last digits can differ.
- **Share:** the whole notebook as one zip, with a manifest listing every file, its fingerprint and the time. Post it on the Discord or send it.

## Running Study 6 on your own seeds

This part is **exploratory**. The registered result of Study 6 is the one in the paper. Replays on new seeds describe; they do not decide.

1. Run `raccourcis/ESSAI.cmd` first (or `essai` after `./atelier-primordial.sh`). If the fingerprint differs from the kit's, compare the numbers it prints: the last digits of the FFT can differ between processors. Do not install SciPy in the kit's Python: when present, the engine uses SciPy's FFT instead of NumPy's, and the last digits change.
2. Run `raccourcis/RELANCE_6.cmd` (or `relance6 SEED`) and pick any whole number as your master seed (not 20261207, which is Study 6's own). Each master seed gives other worlds.
3. When it is done, run `python -m primordial csv` on the study folder (the `etude` folder inside your `relance6_graine…` folder).
4. To share your result, zip the whole `relance6_graine…` folder as it is and post it on the Discord, or send it. Please say your master seed, your computer and your Python version.

All results will be put side by side, including the ones that disagree.

## How to cite

The software: S. Rouxel (2026). *Atelier primordial* (version 1.29.1). Zenodo. [doi:10.5281/zenodo.25046240](https://doi.org/10.5281/zenodo.25046240)
(this DOI covers every version; it opens the newest). It carries the glider register and the leads with their seeds.
To reproduce the paper and the sealed Studies 6 to 10 exactly, cite and use version 1.22.0:
[doi:10.5281/zenodo.25046241](https://doi.org/10.5281/zenodo.25046241). The engine is the same in both (`verifier.py`).

The paper: S. Rouxel (2026). *A three-dimensional Flow-Lenia laboratory with sealed protocols: an effect found twice and not confirmed by a third pre-registered test, several negative results, and open observations* (version 3). Zenodo. doi:10.5281/zenodo.24926102

## Credits and licence

This kit builds on Lenia by Bert Wang-Chak Chan, and on Flow-Lenia by Erwan Plantec, Gautier Hamon, Mayalen Etcheverry, Pierre-Yves Oudeyer, Clément Moulin-Frier and Bert Wang-Chak Chan. The models folder also writes, from their papers, asymptotic Lenia (Takako Kawaguchi, Reiji Suzuki, Takaya Arita, Bert Chan), MaCE (Vassilis Papadopoulos, Etienne Guichard) and Gray-Scott as simulated by John E. Pearson; these are our implementations, not the authors' code, and no author has reviewed them (`modeles/README.md`). The code was written with Claude (Anthropic), an AI coding assistant, under rules set by the author.

To cite the software itself: `CITATION.cff` (GitHub shows it as "Cite this repository"); `.zenodo.json` gives Zenodo the same record when a GitHub release is archived.

Bert Chan's Lenia creatures (`primordial/data/chan/`) are unchanged copies from his repository, under his MIT licence (`primordial/data/chan/LICENSE.md`).

MIT licence (`LICENSE`) for the code; the texts, the manual and the example bank's data under CC BY 4.0.

---

# Atelier primordial 1.29.1 : l'atelier et le kit ouvert réunis

**Logiciel :** [doi:10.5281/zenodo.25046241](https://doi.org/10.5281/zenodo.25046241). **Pour commencer :** sous Windows, double-cliquez `Atelier primordial.cmd` ; sous macOS et Linux, lancez `./atelier-primordial.sh`. Les deux ouvrent la fenêtre de 1.25, d'où tout s'ouvre. Le dossier `raccourcis` ouvre directement une fenêtre ou une tâche ; `docs` garde le manuel et les notes.

**Nouveau en 1.29.1 (23 décembre 2026) : enregistrer n'importe quel monde en .atelier, les manuels.**
La première version publiée de la 1.29. **Enregistrer un monde ou une boîte en `.atelier`** : « ● Enregistrer un monde qui
tourne » dans le Lecteur, ou « Enregistrer en .atelier » dans le menu de sa pastille. L'état est copié entre deux pas : rien ne
change dans le monde (un test le vérifie au bit près). Si le monde s'arrête, ou si vous quittez, ce qui était enregistré est
gardé. Le fichier se lit dans le Lecteur et dans la bibliothèque du site, où rien n'est envoyé. L'onglet « Tout voir »
s'appelle maintenant **Toutes les simulations**, et un « run » se dit **simulation**, le mot de Flow-Lenia. Les **manuels** sont
refaits sur cette version. **De la 1.29.0** : la carte graphique dessine chaque vue 3D, avec de la lumière ; l'onglet
**Lecteur** mine un monde en direct et rejoue chaque simulation dans la vue de votre choix ; une **adresse** dit un monde en
une ligne ; quatre **lots** (Lily, Toad, Hoper, Peter) enregistrent tout ce que le labo connaît ; une page HTML les partage,
sans installation ni réseau. Le moteur est celui qui est scellé, inchangé. Pas essayé : Windows.

**Nouveau en 1.26.0 (20 décembre 2026) : un profil gardé, la quête et les succès, les manuels, le kit de développement 1.3.**
Vos réglages (langue, pseudo, dossier de données, bureau, options des quêtes) ne sont plus dans le dossier du kit mais
dans un profil gardé sur l'ordinateur (`%APPDATA%\Atelier primordial\profil.json` sous Windows) : une nouvelle version
les retrouve, et la première fois 1.26 reprend ceux du dernier kit décompressé à côté (copiés, l'ancien dossier reste
tel quel). L'onglet **Profil** montre tout (pseudo, niveau, succès, favoris et notes) et l'emporte sur un autre
ordinateur (exporter, importer : on ajoute, on ne retire rien). Un fichier `PORTABLE` dans le dossier du kit garde les
réglages à côté du kit, comme avant (clé USB).
Un kit **Musique** fait entendre un corps qui vibre : chaque matière est une voix, forte quand sa forme change,
l'accord monte avec la vitesse ; rien n'est composé, et chaque essai garde `musique.wav` et `pas.csv`.
Les quêtes sont rangées en six chapitres qui s'ouvrent l'un après l'autre (*Premiers pas*, *Rencontres*, *Corps et
vésicules*, *À l'épreuve*, *Échelles*, *Confirmer*) ; « Mode libre » ouvre tout. Des **succès** lus dans votre journal
(Premier pas, Touche-à-tout, Tout l'atelier, Découvreur, Explorateur, Le carnet, Semeur, La Lagune, L'œil ouvert, De
la découverte à la preuve, Fidèle, Point de foule, un par chapitre), chacun avec son XP. Les **manuels** sont refaits
sur cette version ; le **kit de développement 1.3** explique les quêtes d'un kit, le bureau, scipy facultatif.

**Nouveau en 1.25.12 (20 décembre 2026, version d'essai, publiée dans 1.26.0) : les Quêtes, lecture et pause dans chaque vue, des corrections.**
**Quêtes** : 23 petites études, une ou deux par kit ; « Lancer » ouvre le kit avec un tirage au hasard ; ensuite, ce que
vous avez vu (cases à cocher, compteurs **+1**, le pas, la durée, une note), de l'XP, et votre journal
(`quetes/journal.jsonl`), que vous pouvez envoyer au labo si vous le voulez. **Sans scipy** : les mesures des corps
marchent maintenant sans (`primordial/ndimage_lite.py`). **La pipette** dépose aussi dans une boîte neuve, et la
boîte de Petri ouverte avant le monde vivant l'atteint.
Sous les courbes de la vue de chaque kit : **⏸ Pause / ▶ Reprendre** (aussi la barre d'espace), une **vitesse** (pleine,
rapide, moyenne, lente, très lente) et **▶ Rejouer**, qui rejoue les moments gardés à cette vitesse.

**Nouveau en 1.25.11 (19 décembre 2026, pré-version : sur le site pour l'essayer ; la 1.25.7 reste celle à utiliser et à citer) : rien ne s'ouvre ailleurs, publier une version écrit et outillé.**
`PUBLIER.md` dit les étapes et qui fait quoi ; `outils/version.py` met la version partout où elle est écrite ;
`outils/tests.py` lance tous les tests sur tous les cœurs ; `outils/tout_en_un.py` fait le zip tout en un ;
`outils/avant_publication.py` vérifie que tout dit la même chose, zip compris ; `outils/notes_de_version.py` prépare
les notes. **Rien ne s'ouvre ailleurs ; le + pose outils et kits sur le bureau** : les fenêtres que les anciens outils
ouvraient seules (modèles, imprimante, comparaison, chambres, carte des chemins, vues 3D…) arrivent en onglets sur le
bureau ; le lanceur classique ouvre ses outils sur le bureau ; le + dit où poser ce qu'on ajoute (tout le bureau, à
côté la moitié, à côté en petit) ; la bande du haut montre ce que fait tourner chaque outil, anciens compris. **Un plantage trouvé et corrigé** : l'aperçu des planeurs lâchait son fil de calcul au bout de 5 secondes même
s'il tournait encore, ce qui pouvait faire quitter l'Atelier sur un ordinateur occupé ; chaque fil est maintenant
gardé jusqu'à sa fin (`primordial/app/fils.py`), et l'aperçu ne fige plus la fenêtre 5 secondes. Un kit demandé depuis l'onglet Planeurs prend aussi une piste ou un de vos mondes minés, sans plus jamais
retomber en silence sur le premier planeur de sa liste.

**Nouveau en 1.25.9 et 1.25.10 (19 décembre 2026, versions d'essai, pas sur le site) : où se branchent les kits, et
neuf de plus.** Depuis 1.25.10, le menu d'un monde qui tourne (la bande du haut) propose les kits qui s'y branchent, et
un essai fini propose « Confirmer cette piste ». Chaque kit dit sur quoi il se branche (un planeur, un monde qui tourne, une recette, l'essai d'un autre kit).
Le nouvel onglet **Kits** les liste par prise, avec leur question et **leurs règles** (les nombres avec lesquels ils
décident : des propositions). Dans l'onglet Planeurs, **« Demander à un kit… »** ouvre un kit avec le planeur choisi.
Neuf kits bâtis sur l'établi des kits (`primordial/app/banc_kit.py`) : *Invité seul*, *Témoin de bruit*, *Pouls*,
*Coup de pouce*, *Blessure*, *Limites de masse*, *Lignée*, *Gaz de planeurs*, *Confirmer cette piste*.

**Nouveau en 1.25.8 (19 décembre 2026, version d'essai, pas sur le site) : six kits pour poser des questions.**
*Vésicule en boîte* (trouver un corps à membrane dans un monde qui tourne, l'envoyer seul dans une boîte taillée pour
lui, le suivre), *Échelle des tailles* (la même recette à 32, 48, 64, 96… à volume égal, le nuage de départ comme
témoin), *Le dessin* (le contour jaune, le treillis violet, la pièce verte, peints en 3D puis laissés au moteur),
*Table des rencontres* (chaque paire de planeurs, quatre rencontres, un mot par issue, tous les nombres gardés),
*Fondu vers la boule* (où un corps voyageur cesse de voyager quand on le mélange à une boule) et *Horloge des
naissances* (accalmie, décollage, vitesse établie). Les mots et les seuils sont des propositions.

**Nouveau en 1.25.7 (19 décembre 2026) : le correctif de 1.25.6, passer à l'échelle, et regarder dans les corps.**
Fermer une fenêtre 3D puis la rouvrir pouvait faire quitter l'Atelier en 1.25.6 : c'est corrigé (la fenêtre est
seulement cachée), et testé sur l'ordinateur où cela arrivait. Le manuel est encore celui de 1.25.6. « Mesurer cet ordinateur » (`raccourcis/MESURER_CET_ORDINATEUR.cmd`, ou le bouton de l'onglet Nuages) : le
temps d'un pas sur VOTRE machine, pour des cubes de plus en plus grands et plusieurs nombres de cœurs. Le contenu
d'abord : le kit Corps dit la taille de cube qu'il faut aux corps qu'il voit, et ce qu'elle coûte ici. Dans les corps
(`primordial/organites.py`, des propositions) : membrane, organites, corps creux, et les tournants des courbes.

**Nouveau en 1.25.6 (19 décembre 2026) : la version publiable, archivée sur Zenodo.** Le manuel refait
(`docs/MANUEL_FR.pdf`, `docs/MANUAL_EN.pdf`), avec les chapitres de la fenêtre, de la bande du haut, des fenêtres 3D,
des planeurs, du test de robustesse, de Miroirs et mélanges, des films, des nuages et du parcours, chaque écran repris
sur cette version. Le guide `devkit/BUILD_ON_TOP.md` (construire sur l'Atelier) avec trois kits d'exemple complets :
Vitesse et chemin, Corps du monde vivant (les corps creux, les divisions, les fusions), Miroirs et mélanges. La fenêtre
tient dans l'écran : les rangées de boutons passent à la ligne.

**Nouveau en 1.25.5 (19 décembre 2026) : chaque bouton 3D ouvre une vue 3D, dessinée plus vite.** Une correction de
1.25.4 : la vue 3D d'une boîte demandait une carte graphique et pouvait s'ouvrir derrière la fenêtre ; le monde vivant,
le test de robustesse et les nuages n'avaient pas de vue 3D. Maintenant une seule fenêtre 3D pour tout ce qui tourne,
dessinée sur le processeur, toujours au-dessus de l'Atelier, avec la vue Regard. Les images 3D sont les mêmes, 3 à 5
fois plus vite ; une vue cachée ne dessine rien, et une vue qui tourne seule se repose entre deux images.

**Nouveau en 1.25.4 (19 décembre 2026) : mélanger des planeurs, une bande qui montre tout, une
bibliothèque qui trie.** L'onglet Miroirs envoie aussi un planeur A vers un autre planeur B (de face, par derrière, en
croix, côte à côte) : chaque corps grandit seul dans son monde, puis il est prélevé entier et posé dans le monde de
l'hôte ; l'invité garde sa règle ; vert pour la règle de l'hôte, orange pour celle de l'invité. La bande du haut passe à
la ligne (trois lignes visibles, puis elle défile) et compte ce qui demande un regard. Le bouton 3D d'une boîte ouvre sa
vue 3D. La bibliothèque marque d'une ★ ce qui est déjà dans votre banque et en violet les espèces à fort potentiel de
mélange (une proposition), avec des filtres et un tri.

**Nouveau en 1.25.4, venu de ses versions d'essai 1.25.2 et 1.25.3 (non publiées) : bien voir, et un kit qui se vérifie lui-même.** 1.25.3 est 1.25.2 en un seul téléchargement tout-en-un : le kit, le kit de développement 1.2.2 et l'onglet Miroirs. Le parcours
(`raccourcis/VERIFIER_CE_KIT.cmd` sous Windows, `./atelier-primordial.sh parcours` ailleurs) : le kit vérifie sa propre fenêtre sur votre
ordinateur, outil par outil, avec un dossier de données temporaire, et dit « Le parcours s'est bien passé » ou ce qui a
échoué (`parcours_dernier.txt`, à nous envoyer). Les vues 3D suivent la matière et la cadrent (glisser pour tourner,
molette pour s'approcher, double clic pour recadrer). Regard : la vue 3D, trois vues plates de tout le cube, les
courbes et les moments gardés, pour les outils et les kits. Les vidéos demandent leurs options (visite 3D ou images
enregistrées, taille, couleurs, durée, titre, nom). Le kit Miroirs : un planeur et son reflet lancés l'un vers l'autre.
Le moteur n'a pas changé.

**Nouveau en 1.25.1 (19 décembre 2026) : la fenêtre de 1.25, corrigée et terminée.** 1.25.0, la pré-version du
18 décembre, ne fonctionnait pas correctement ; elle reste sur le site comme exemple de ce qu'il ne faut pas publier.
1.25.1 corrige tout : l'espace ouvert pour les pistes et les mondes minés, les boîtes qui s'arrêtaient, les boîtes
arrêtées en fermant le monde vivant, le scintillement de la barre. En plus : un aperçu 3D sous la liste des planeurs,
l'espace ouvert à côté de la liste, « Mes mondes minés », la barre du haut en couleurs avec un menu sur chaque pastille,
les préréglages de robustesse (le test du labo, côte à côte), l'export en zip et les vidéos de boîtes. Le moteur n'a pas
changé ; la version à citer reste 1.22.0.

**Nouveau en 1.25.0 pré-version : une seule fenêtre, chaque outil dans un onglet (18 décembre 2026).** Pour les
testeurs, pas archivée ; le moteur n'a pas changé. `Atelier primordial.cmd` ouvre maintenant cette fenêtre : les
**Planeurs**, la **Boîte de Petri** et le **Monde vivant** d'abord ; le bouton **+** ouvre les autres outils ; un onglet
peut sortir dans sa propre fenêtre. En haut, tout ce qui tourne, avec un bouton pause. Les **Réglages** : dessin sur
la carte graphique ou le processeur, nombre de cœurs (mêmes nombres au bit près), outils de départ, et ce qu'un essai
garde (Léger, Normal, Complet). L'onglet **Études** rassemble les études 1 à 10 (la 7 n'est pas divulguée) et relance
celles que le kit peut refaire. L'onglet **Films** filme un planeur ou les meilleurs du jour, toutes les vues côte à
côte (canaux, énergie, rotation, chemin…), pour Discord (20 Mo), en HD ou en 4K. Le lanceur de 1.24 reste :
`python -m primordial accueil`.

**Nouveau en 1.24.0 bêta : l'espace ouvert, les pistes et le tournoi des planeurs (18 décembre 2026).** Une bêta à essayer, pas encore archivée ; le moteur n'a
pas changé. **1.23 :** des boîtes sans murs, calculées seulement autour du corps : la boîte le suit. `raccourcis/ESPACE_OUVERT.cmd`
ouvre la paillasse avec les planeurs dont les réglages et les graines sont publics (doi:10.5281/zenodo.25317469), ou tout
monde de l'étude 10, tous au même zoom ; avant que le corps ne quitte la zone du milieu, un point de reprise est écrit,
puis la boîte se recentre. **1.24 :** « En espace ouvert » sur n'importe quelle boîte, « Une boîte par morceau »,
« Dessiner une boîte », et la « Carte des chemins » : le chemin de chaque boîte depuis un même départ, à la même échelle.
**Les pistes** (`pistes/`) : chaque planeur possible, comportement ou rencontre vu depuis l'étude 10, avec ses réglages, ses
graines, ses étapes (piste, espace ouvert, raffinement, catalogue) et sa vidéo. **Le tournoi des planeurs** : une fiche de
3 Ko par planeur ; `CHERCHER_DES_PLANEURS.cmd` cherche dans des mondes neufs, depuis votre propre graine maîtresse ; les
fiches s'envoient depuis le site (`tournoi.html`) et l'ordinateur du labo les vérifie toutes de la même façon, une fois par
jour (`TOURNOI_DU_JOUR.cmd`). **Le code fait loi** : chaque jour UTC a ses paramètres globaux, calculés par le code à
partir de la date et de la génération du modèle (graine maîtresse du jour, 1 000 mondes, nombres de la vérification) ;
seules les fiches minées dans l'espace de graines du jour comptent au classement du jour. On peut miner dans le
navigateur (`miner.html`, le même moteur, inchangé) et chaque corps a sa page (`corps.html`), où chacun peut ajouter
une note quand il le fait tourner. La version à citer reste 1.22.0. Détails en anglais plus haut.

**Nouveau en 1.22.0 : tout l'atelier.** La fenêtre de l'atelier (`ATELIER.cmd`), le monde vivant (`MONDE_VIVANT.cmd`),
la bibliothèque des espèces (`BIBLIOTHEQUE.cmd`), les situations (`SITUATIONS.cmd`), le banc de Petri en double aveugle
(`BANC_AVEUGLE.cmd`, `BANC_VUES.cmd`), la réplication (`REPLICATION.cmd`), l'étude 8 (`ETUDE_8.cmd`, un brouillon non
scellé), les tests de l'atelier (`tests/`), les protocoles 1 à 6, les résultats et les notes de l'atelier. Le lanceur
(`Atelier primordial.cmd`) ouvre tout ; les raccourcis de chaque fenêtre sont dans `raccourcis/`. Le moteur a deux lignes de plus pour l'étude 8 ; le moteur scellé par l'étude 6 est gardé
tel quel dans `sceaux/etude6/univers3d.py`, et `python verifier.py` contrôle les deux. Détails en anglais plus haut.

**Les modèles des chercheurs.** Le bouton du haut du lanceur (`raccourcis/MODELES.cmd`) ouvre cinq modèles publiés : Lenia, Lenia asymptotique, Flow-Lenia, MaCE et Gray-Scott, écrits d'après leurs équations. On les lance du même départ, on enlève un composant, on les voit côte à côte, on lit la fiche à côté du code, et on corrige sur GitHub : la correction devient une demande de fusion contrôlée par le vérificateur. Ce sont nos écritures, pas le code des auteurs ; aucun auteur ne les a relues.

**Langues.** Chaque texte de l'interface a un identifiant. Le français et l'anglais sont la base, complets tous les
deux (1 197 identifiants) ; les autres langues se construisent à partir d'eux, par leurs locuteurs, sur la page des mots
du site ou par pull request (`CONTRIBUTING.md`). Au premier lancement, on choisit sa langue et, si on veut, un nom pour les scores (il reste sur l'ordinateur).
Ctrl+C sur n'importe quoi copie son identifiant et le monde à l'écran ; Ctrl+V rouvre un monde copié.

## Le kit ouvert 1.21.0, tel qu'il était

Un monde Flow-Lenia en trois dimensions, écrit en Python (NumPy, PySide6), avec le CRISPR simulé et tout ce qu'il faut pour **regarder les mondes de l'article et refaire l'étude 6**, sur ses graines ou sur les vôtres. Rien ici n'est déclaré vivant.

**Ce qu'il contient**

- **Le moteur qui a fait tourner l'étude 6.** Les six fichiers qu'elle a scellés avant son premier monde sont là, inchangés. `python verifier.py` les compare au sceau.
- **Un carnet de recherche** dans la fenêtre : Image, Note, Garder la créature (sa recette, son état, son image, avec leurs empreintes), Ouvrir une créature partagée (rejouée jusqu'à son pas), Partager (tout le carnet en un zip avec un manifeste). Le tout est rangé dans `Documents/Atelier primordial/carnet`, avec l'heure en UTC.
- **Un jeu :** bouton Jouer. Le monde repart de zéro pour 600 pas, avec 30 clics : clic gauche pour nourrir, clic droit pour détruire une boule de matière, + et − pour sa taille. Le score est le nombre effectif de règles à la fin. Chaque partie est gardée avec ses clics et son empreinte SHA-256, les meilleurs scores sont listés, et `python -m primordial verifier_partie` rejoue une partie pour vérifier son score.
- **Une fenêtre pour regarder, à la souris seulement.** Glisser pour tourner, la molette pour couper, le clic droit pour changer les couleurs, le double-clic pour mettre en pause. On y trouve les neuf physiques gardées, les 18 départs de l'étude 6 et les mondes de la capture.
- **L'étude 6 à l'identique,** et l'étude 6 sur de nouvelles graines tirées de votre propre graine maîtresse.
- **Les images et le film,** faits comme dans l'article. Un essai de quelques minutes vérifie le kit, et chaque nombre peut s'exporter en CSV.

Les outils d'édition du laboratoire n'y sont pas : ils changent encore et seront publiés plus tard.

**Installer**

Il faut Python 3.12 ou plus récent, en 64 bits. Sous Windows, double-cliquez sur `Atelier primordial.cmd` : la première fois, il prépare Python et ses bibliothèques dans un dossier `.venv`, dans le dossier du kit. Sous macOS et Linux, lancez `./atelier-primordial.sh` (ou `./atelier-primordial.sh regarder`).

**Relancer l'étude 6 sur vos graines (exploratoire)**

1. Lancez d'abord `raccourcis/ESSAI.cmd`.
2. Lancez `raccourcis/RELANCE_6.cmd` et choisissez un nombre entier comme graine maîtresse, autre que 20261207. Chaque graine donne d'autres mondes.
3. Quand c'est fini, lancez `python -m primordial csv` sur le dossier de l'étude.
4. Pour partager, zippez le dossier `relance6_graine…` tel quel. Postez-le sur le Discord ou envoyez-le, avec votre graine, votre ordinateur et votre version de Python.

Tous les résultats seront mis côte à côte, y compris ceux qui contredisent l'article. Le résultat enregistré de l'étude 6 reste celui de l'article : ces relances décrivent, elles ne tranchent pas.

Pour citer : voir plus haut. Licence MIT.
