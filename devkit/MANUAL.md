# Atelier primordial — open dev kit (beta)

Manual of the dev kit 1.4 (beta), 23 December 2026, for the Atelier 1.29.1. MIT licence. A beta: shared to be corrected, and it may change.

# Part 1 — For everyone

## What this is, and what it is not

This kit is a set of tools to build small simulated worlds, run them, and compare them fairly.

We are not looking for the meaning of life. We are not even looking for life. Nothing here is declared alive.

What we look for are analogues: behaviours in simple rules that resemble principles of living things, and that
can be measured. For example: matter that holds together as a body, rules that pass on and change, variety that
survives competition. When we find one, we say exactly how far the resemblance goes, and where it stops.

![Two worlds of the Atelier seen from above at nine moments](figures/two_sealed_worlds.png)

*The Atelier itself: two sealed demonstration worlds seen from above, one drawn at random (Lagune), one picked (Sphères). An illustration: no question is tested.*

## Who we are

For now, "we" is one person: an independent researcher who started this alone. Not as a trailblazer: almost
everything here stands on other people's work, and the point of the kit is that it doesn't stay one person's.
Anyone can use it, change it, add their model, and correct it.

## The words we use

We don't invent our own vocabulary. Where the field already has a term, we use it as listed in the AI & ALife
Glossary that Bert Chan, the creator of Lenia, shares on his website. We follow his choice of terms; he has not
reviewed or endorsed this kit. Where we need a word of our own, we say so, and we define it as something you can
measure in the simulation. A word like "body" or "species" is a likeness chosen to tell you what to look at, never
a claim.

## How we work

Everything is open: the code, every formula, every setting, every seed. Anyone can run the same world again, with the same
version and the same libraries, and get the same result. Before any study, we write down the question, the measure and the threshold, and we seal them. We
run the worlds without knowing which is which. Then we publish what we find, including what failed.

What this kit stands on: Lenia (Bert Chan), Flow-Lenia (Plantec and colleagues), MaCE (Papadopoulos and Guichard),
and the methods of the field. We name them every time.

![Five steps: plan, seal, run, measure, open](figures/sealed_method.png)

*The order of a sealed study. Each step is closed before the next begins.*

## The simplest path

1. Read this part (five minutes).
2. Run `python replicate.py`: each model shows it does what its authors published.
3. Run `python compare.py --space 2d --size 64 --steps 200` and open the chart in `results/`.
4. Copy `example_study.py` and `example_protocol.md` to ask your own question, sealed.

## What we can say with confidence today

Ranked from the strongest to the weakest. Only the first two levels are results; the others are leads.

| Level | What | Why we trust it, or not yet |
|---|---|---|
| Built in | Matter is conserved to about one part in 10¹⁴, in every world | By construction of the engine, checked in every run |
| **Sealed, blind, replicated** | **In the Atelier's engine, the simulated CRISPR raised the effective number of rules: 16 of 18 paired worlds in Study 4 (5.6 against 9.1, p = 0.002), and again 16 of 18 on new seeds in Study 5 (6.3 against 10.6, corrected p = 0.0005).** | Two blind studies, the second on new seeds. This is the strongest result we can confidently not attribute to luck. |
| Sealed, not confirmed | Study 6 asked whether CRISPR does this beyond the new rules it creates. Not confirmed: higher in 12 of 18 starts, corrected p = 0.31. | A registered test that failed. It points to the births of new rules, not the targeting, as the likely cause (a secondary measure, p = 0.04 uncorrected: a lead, not a result). |
| Pilots, not sealed | Mutations keep several rules sharing a world where travelling rules alone let one win; variety rises with the mutation rate; the Atelier keeps reorganising without any feeding | Small worlds, a few seeds, chosen after looking. They decide nothing. Study 7 is designed to test them. |
| Not found | A body that travels on its own (a glider), in 27 worlds | A negative result, reported as such |

When we write about the Atelier, we never go above the level a claim has reached.

![A ladder of five levels of confidence](figures/confidence_ladder.png)

*The same ladder as the table, strongest at the top.*

## Open questions, easy to reach

Four questions that the tools here can already measure. None is tested yet. Each human word comes with the measure
that stands behind it; if a word has no measure, we don't use it.

**1. Aversion to the unknown.** Do bodies move away from a zone where they sense nothing? Cool, Hartl, Levin and
Petti (2026) call this "agnosiophobia" in Lenia; here we measure *aversion*: in a zone, cells receive no input from
their ring (the affinity reads zero there). Measure: how far a body's centre moves away from the zone, against the
same body with no zone (paired). Simplest test: one body, the zone on one side, then the mirror image.

**2. Two models in one world.** When rules from two models share one world, does one take over (competitive
exclusion), or do they coexist? The Atelier's engine can already hold other populations in the same cube. Measure:
the share of matter each side holds over time, and how long both stay above 1 %. Simplest test: two equal halves,
many seeds, each pairing in both orders.

**3. Two models in separate boxes, with walls and holes.** The engine already has walls, closed sides and solid
shells. When two worlds are separated by a wall, does matter or a rule cross through a hole, and how does that
depend on the hole's size? Measure: matter and rules found on the other side over time, against a wall with no hole.
This is where the walls studied in our earlier notes can be measured, not only described.

**4. Human words for nature, kept honest.** We speak of aversion, of species, of bodies. Each such word must point to
a measure, and the measure must be able to fail. One example ready to test: in the Atelier, species that carry the
simulated CRISPR keep a memory of the genes they have met. Do they come to keep *away* from those remembered rules,
and not only cut them on contact? (In biology, disgust is described as a behavioural immune system.) Measure: the
contact surface between a species and the rules it remembers, against rules it has never met. Note that crowded
matter is already pushed apart by the engine, so only an avoidance specific to remembered rules would count.

For each, the path is the same: a small pilot to see if the measure works, then a sealed study (part 2, section 3).

## What is in the kit

| File | What it does |
|---|---|
| `compare.py` | Runs several models from the same start, in 1D, 2D or 3D, and records the same measures for each |
| `replicate.py` | Checks each model against something its authors published, before any comparison |
| `views.py` | Pictures: 1D as space-time, 2D over time, 3D seen from above, and a short film |
| `tune.py` | Tries 25 settings per model and keeps the one that makes separate bodies |
| `project.py` | Shows every 3D world flattened to 2D and to 1D (a shadow, not a 2D run) |
| `reassess.py` | Repeats the checks on many seeds, to see what holds and what was luck |
| `sealed_study.py` | Runs a sealed, blind, paired study for any model |
| `example_study.py`, `example_protocol.md` | A small example study to copy |
| `pilot.py`, `mutation_law.py`, `ingredients.py`, `ingredients_lags.py` | The pilots run on the Atelier's engine (they need the Atelier kit) |
| `two_worlds.py` | Plans, seals, runs and replays Atelier worlds: the script of the open dataset "Two sealed worlds" |
| `agent_writer/` | The writer kit: bring a model from a paper's math, by hand or with an AI agent, and check it |
| `atelier_scale.py` | The Atelier's own step, ported for NumPy and JAX. With NumPy it replays the engine, and the two published sealed worlds, bit for bit |
| `scale.py`, `SCALING.md` | The four teaching models written to run on an accelerator and on many worlds at once, checked against `compare.py`; what was measured, and what a hundred-fold needs |
| `make_figures.py`, `figures/` | Every picture of the guides, and the script that draws them from the kit's own code (needs Matplotlib) |
| `MATHS.md` | Every formula, linked to the code that computes it |
| `BUILD_ON_TOP.md` | The guide to building your own tools and kits on the Atelier, in steps |
| `kits/` | Twenty-one example kits, each a question put to the engine, with its note and its test: twenty run in the Atelier's all-in-one download, as tabs and as quests; the newest, the tree, is one file to add |
| `nouvel_outil/`, `make_kit.py`, `kit.json` | The template of a tool of the window, and the maker of a kit as one zip |

The Atelier's own engine is a separate download: the Atelier primordial kit (https://github.com/nftech/Atelier-primordial; the version to use is 1.29.1, doi:10.5281/zenodo.25557382; all versions, doi:10.5281/zenodo.25046240; 1.22.0, the version of the paper's studies, doi:10.5281/zenodo.25046241), in which every model of the writer kit also runs in its window *Models of other researchers*. Study 7 (protocol,
script and math sheet) is a separate package that goes into that kit's folder.

## Quick start

You need Python 3.12 or later. Then, in the kit's folder:

    pip install -r requirements.txt

**See the models side by side** (a few seconds):

    python compare.py --space 2d --size 64 --steps 200

This writes a folder in `results/` with a chart, the numbers (`series.csv`), the settings, and every recorded world
(`film_*.npz`: the world at each sampled step).

**Check that each model does what its authors published:**

    python replicate.py

Each line says PASS or FAIL, and what was measured. A model without a test is listed as such.

**Draw the pictures:**

    python views.py

**Run a whole sealed study in miniature** (about two seconds):

    python sealed_study.py example_study.py all example_results

It draws the starts, seals the plan, runs the worlds under codes, freezes the measures, then opens the key and
prints the verdict.

**With the Atelier kit** (add `--kit` and the path to its folder):

    python compare.py --space 3d --size 16 --steps 60 --kit PATH_TO_THE_ATELIER_KIT
    python replicate.py --kit PATH_TO_THE_ATELIER_KIT      (about a minute: it runs the kit's own check)

## How to read what you see

- **Each model is first judged against its own published result.** A comparison between models only means something
  once each one has passed its own test.
- **The first four models are teaching versions,** written here from the published equations in their simplest form
  (one kind of matter, one ring, one rule). They are not the authors' code and do not reproduce their figures.
- **More change is not better.** A model that settles into stable bodies and one that keeps reorganising answer
  different questions. Say which question you are asking.
- **One seed is an anecdote.** Look at many seeds before you say anything.
- **Small worlds are for looking.** Claims need sealed studies at full size.

# Part 2 — For developers

![Four models from the same start at steps 0, 100 and 300](figures/four_models.png)

*What `compare.py` does: one first world, each rule applied to it. Made by `make_figures.py`.*

## 1. Add your model

A model is a class with three methods: `__init__`, `step` and `field`. You inherit two of them, so you only write
`step`. That is the whole contract:

    import compare as C

    class Mine(C.Model):
        name, conserves = 'mine', True          # conserves: does your model keep the total matter constant?

        def step(self):
            ...                                 # given the world now (self.a), make the world one step later

`__init__(start, ring=None, likes=None, **settings)` receives the first world, the same array for every model, in
any number of dimensions. `self.khat` is the ring, ready for a fast sum (`C.affinity(self.a, self.khat, **self.likes)`
gives every cell's affinity from −1 to +1). Any keyword setting becomes an attribute. `field()` returns the matter per
cell; override it if your state has several channels.

Add your class to `MODELS` in `compare.py`. It then runs in 1D, 2D and 3D, appears in every chart and view, and is
measured like the others.

**Then bring a replication test.** Before your model is compared with anything, it must reproduce one thing your
own paper reports: a creature that travels, a conserved quantity, a known limit. In `replicate.py`, write a function
that returns `(passed, what was measured)` and add it to `TESTS` with its source. `lenia_orbium` is a full example: it
checks that Orbium keeps one body, steady mass, a straight path and a constant speed.

**The writer kit.** The folder `agent_writer/` is the ramp for this section. It has three parts. For classic
development: how each piece of math becomes a line of NumPy (`0_THE_MATH_IN_PYTHON.md`, with `math_recipes.py`, twelve
commented recipes checked by hand). For the AI handoff: a guide that is also the brief
of an AI agent (`1_WRITE_YOUR_MODEL.md`), a template, a finished example that is not a Lenia (Gray-Scott), a checker
that reads a module before it runs it and then compares it with and without each of its components
(`check_model.py`), the same checks described for a person with a pencil (`2_CHECK_BY_HAND.md`), a guide for engineers
who tune an agent in a private fork (`3_CALIBRATE_THE_WRITER.md`), and the page of an app that does it all in a browser. The app carries Python and NumPy with it and runs the same checker in the browser.
Its one rule: the module does what the math says, and nothing else.

**Seven finished models to learn from.** `agent_writer/atelier_models/` holds the models of the Atelier 1.22.0, each written with this kit and each passing `check_model.py`: Lenia, asymptotic Lenia, Flow-Lenia, MaCE, Gray-Scott, Rouxel Lenia+ at one rule, and the metaordial model that combines them. A file that passes here can be dropped into the Atelier's `modeles/` folder, where it appears beside the others. These are our implementations of the published equations; no author has reviewed them.

**Settings.** `tune.py` tries a grid of the two shared settings (mu, sigma) and keeps one by a simple stated rule.
That rule is ours, not yours: if your paper gives settings, use them, and say so.

## 2. The measures

All measures are computed the same way for every model, from the matter per cell. They have no units: they are
ratios inside each world, so they mean the same thing whether matter is a stock (Flow-Lenia, MaCE, the Atelier) or a
value from 0 to 1 (Lenia).

| Measure | What it is | Speaks to (term from the glossary) |
|---|---|---|
| `matter` | total matter, first step = 1 | conservation (a property of the model, checked) |
| `contrast` | standard deviation of the matter divided by its mean | Self-Organization |
| `bodies` | pieces holding at least twice the world's average matter | Self-Organization; a rising count is only a hint of Self-Replication |
| `biggest_share` | share of the matter in the biggest body | Homeostasis (how steady it stays) |
| `drift` | movement of the centre of all the matter | a hint of a travelling Virtual Creature, not a proof |
| `rules_effective` | effective number of rules (Atelier only) | Open-Ended Evolution, Mutation, Selection |

**Change and flicker.** Change in matter between two moments counts both real reorganisation and back-and-forth
flicker. To tell them apart, compare the change after 1 step, after 2 steps and after 50 steps
(`ingredients_lags.py`, which needs the Atelier kit). Less change after 2 steps than after 1 means flicker.

Time is still counted in each model's own steps, so curves from different models are not aligned in time. This is a
known limit.

![A world, its bodies, and the share of matter in the fullest cells](figures/measures.png)

*The measures on one world: contrast, bodies, and the share of the biggest body.*

## 3. Run your own sealed study

`sealed_study.py` is the method of the Atelier's sealed studies (4 to 6, and the design of 7), made independent of
any model. Write a study file
with:

| Name | What it is |
|---|---|
| `NAME`, `PROTOCOL` | a short name, and the file name of your protocol |
| `MASTER_SEED`, `STARTS` | the seed that draws everything, and how many paired starts |
| `ARMS` | the versions compared, each run on every start |
| `simulate(arm, seed)` | runs one world, returns its raw record as NumPy arrays |
| `measures(record)` | computes numbers from one record alone, without knowing its arm |
| `CONFIRM` | the confirmatory tests: (question, measure, arm X, arm Y, 'higher' or 'lower') |
| `FILES` | other files to seal (your model) |

Then, in order:

    python sealed_study.py my_study.py plan    FOLDER
    python sealed_study.py my_study.py seal    FOLDER
    python sealed_study.py my_study.py run     FOLDER
    python sealed_study.py my_study.py measure FOLDER
    python sealed_study.py my_study.py open    FOLDER

**What each step guarantees**

- `plan` draws the starts and gives every world a code. The key linking codes to arms is written once.
- `seal` writes `SEAL.txt`: the SHA-256 fingerprint of your protocol, your study file, the files you listed, this
  script and the key. Run it before the first world. To give it a witness without publishing, e-mail its text to
  yourself.
- `run` refuses to start before the seal. It resumes after a stop.
- `measure` refuses to start until every world is done. It computes the measures from the records alone, freezes
  them, and writes their fingerprint in `SEAL_MEASURES.txt`.
- `open` refuses if the key or the measures changed since their seal, and warns if any sealed file changed. Then it
  opens the key, runs the tests and writes `results.json`. It never rewrites results.

**The test.** For each question, the paired differences between the two arms are tested with the exact two-sided
sign-flip test (exact up to 20 pairs, 200,000 random flips beyond). The p-values of all confirmatory tests are
corrected together with Holm's method. A question is answered yes when its corrected p-value is below 0.05 and the
difference goes the stated way.

**Good practice, learned the hard way**

- Run a small pilot first, unsealed, to choose the measures and the number of starts. The pilot decides nothing.
- Check that each measure cannot be true by construction. (In the Atelier pilot, "new rules" was always zero for
  models that cannot make new rules: not a fair test.)
- Test your study in miniature before sealing. Study 7's miniature caught a measure that was wrong.
- Write in the protocol what each answer would mean, before you know the answer.
- Publish the whole folder at the end, whatever the verdict: protocol, seals, measures, results.

## 4. Change the Atelier engine

The engine is the `primordial` folder of the Atelier kit. Six files of the kit are sealed by Study 6: its protocol,
`etude_crispr.py`, `etude_crispr6.py`, `temoin_ajouts.py`, `immunite.py` and `univers3d.py`. `verifier.py` checks them
against that seal. **Never edit a sealed file in place.** Copy the kit, give your copy a new
version number, and say what you changed.

**The files that make one step**

| File | Role |
|---|---|
| `univers3d.py` | The 3D world: kernels, growth, where matter moves, laying it down, rules per cell, mutation |
| `vite.py` | The same step on several processor cores; the deposit and the choice of rule |
| `kernels.py` | Shell kernels for the older modules. Everywhere, the Fourier transform is NumPy's, or SciPy's when SciPy is installed, which changes the last digits (Study 6 ran with NumPy's) |
| `immunite.py` | The simulated CRISPR inside the cells (a model on letters) |
| `lumiere.py` | Light, roles (plants, fungi) and recycling |
| `gravite.py`, `moteur.py` | Gravity and boiling; a paddle motor. Both off unless asked |
| `regnes.py` | Worlds where only some kingdoms are allowed |

**The files that watch and measure**

| File | Role |
|---|---|
| `corps.py` | Bodies followed over time: divisions, fusions, the glider tracker |
| `planeurs.py` | Criterion A1 for gliders, and taxis |
| `motifs.py`, `tourbillons.py` | Small groups crossing bodies; rotation and spirals |
| `especes.py` | Species names, lineage, portraits |

**The studies**: `etude_crispr.py` (studies 4 and 5), `etude_crispr6.py` and `temoin_ajouts.py` (Study 6),
`relance6.py` (Study 6 on new seeds), `essai.py` (Study 6 in miniature, with a fingerprint).

**The rest** is the interface (`accueil.py`, `regarder.py`, `bocal.py`, `rendu.py`, `langues.py`), the game
(`jeu.py`), pictures and films (`capture_papier.py`, `capture_film.py`, `web.py`), and earlier experiments
(`univers.py` in 2D, `flowlenia.py`, a NumPy rewrite of the authors' Flow-Lenia, `world.py`, `chemistry.py`,
`amino.py`, `arnm.py`, `crispr.py`).

**How to test a change**

1. **Conservation.** Run a world and check that the total (`Universe.total()`) stays the same to about 10⁻¹⁴.
2. **Replication.** `python replicate.py --kit YOUR_COPY`: the Atelier's own check is Study 6 in miniature. If your
   change is meant to alter the dynamics, its fingerprint will differ: that is expected, and you must say so.
3. **Known behaviour.** If your change should not alter anything when switched off, run the miniature with it off
   and check that the fingerprint is unchanged.
4. **Seeds.** Look at many seeds (`reassess.py`), not one.
5. **Then seal** before claiming anything (part 3).

## 5. Read and check the math

`MATHS.md` writes out every formula used: the Atelier's step, the four teaching models, the measures and the tests.
Each formula names the file and the function that computes it, so you can read the two side by side. The full
derivations of the engine are in the technical addendum of the Atelier paper (Zenodo, doi:10.5281/zenodo.24926102).

If a formula and the code disagree, the code is what ran. Please report it.

## 6. Credits and contributing

- Lenia and the AI & ALife Glossary: Bert Wang-Chak Chan.
- Asymptotic Lenia: Kawaguchi, Suzuki, Arita and Chan.
- Flow-Lenia: Erwan Plantec, Gautier Hamon, Mayalen Etcheverry, Pierre-Yves Oudeyer, Clément Moulin-Frier and Bert
  Wang-Chak Chan.
- MaCE: Vassilis Papadopoulos and Etienne Guichard.
- Orbium's cells: four of its twenty rows were checked against CAX (Faldor and Cully).
- Agnosiophobia: Jesse Cool, Benedikt Hartl, Michael Levin and Samantha Petti, ALIFE 2026, doi:10.1162/ISAL.a.1012.
- Gray-Scott: John E. Pearson, Science 1993.

**Where this kit stands among existing tools.** It is not the fastest nor the broadest. For speed and breadth, use
the established libraries on accelerators: CAX (Faldor and Cully, ICLR 2025) runs many kinds of cellular automata
in JAX, Lenia among them; Leniax (Morgan Giraud) simulates Lenia in JAX and searches for creatures by
quality-diversity or gradients. The Flow-Lenia and MaCE authors publish their own code. What this kit adds is
method: sealed, blind studies; one comparison with the same starts and measures for every model; a way to bring a
model from its paper's math with a declared scope; and a port checked against sealed fingerprints.
- Atelier primordial: Sébastien Rouxel. The code was written with Claude, under rules the author set.

To contribute a model, a test or a correction: bring a replication test from your own paper, name your sources,
and keep every result replayable. Corrections of this manual are as welcome as code.
