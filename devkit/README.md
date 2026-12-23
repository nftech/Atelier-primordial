# Atelier primordial — open dev kit (beta)

Tools to build small simulated worlds, run them, and compare them fairly: Lenia, asymptotic Lenia, Flow-Lenia,
MaCE and the Atelier primordial, in 1D, 2D and 3D, from the same start, with the same measures, and with sealed,
blind studies for anyone's model.

We are not looking for life, or its meaning. We look for analogues: behaviours of simple rules that resemble
principles of living things, and can be measured. Nothing here is declared alive.

Start with **MANUAL.md** (part 1 for everyone, part 2 for developers). Every formula is in **MATHS.md**. All of it, with the scaling note and the writer kit, is in one PDF: `Atelier_primordial_devkit_1.4_manual.pdf`.

The strongest result so far that we can confidently not attribute to luck: in the Atelier's engine, a simulated
CRISPR raised the variety of rules in two blind, sealed studies (16 of 18 paired worlds each time). A third sealed
study did not confirm that the targeting itself is the cause. Everything else is a lead, listed as such in the manual.

    pip install -r requirements.txt
    python replicate.py                                   # each model against its own published result
    python compare.py --space 2d --size 64 --steps 200    # the models side by side
    python sealed_study.py example_study.py all example_results

**Bring your model.** `agent_writer/`: how to write a model's math in Python by hand, the brief for an AI agent that writes it, and how to tune such an agent. One checker for all.

**Scaling.** `scale.py`, `atelier_scale.py` and `SCALING.md`: the teaching models and the Atelier's own step, written to run on an accelerator and on many worlds at once. The port of the Atelier replays the two published sealed worlds bit for bit. What was measured on a small processor, and what a hundred-fold needs.

![Four models from the same start](figures/four_models.png)

**Start here: `BUILD_ON_TOP.md`**, the guide to building on the Atelier, in steps, each with a complete example kit that runs: `kits/vitesse/` (Speed and path), `kits/corps_vivant/` (Bodies of the live world), `kits/miroirs/` (Mirrors and mixes).

**New in dev kit 1.4 (23 December 2026, for kit 1.29.1, nothing to update): a tree, run files, and leads to build.**
- **A kit is one file.** Copy it into `primordial/ajouts/` of the Atelier you have, start again: it is a tab. The dev
  kit moves on; the Atelier's own version does not have to.
- **The tree** (`kits/sapin/`), the twenty-first example: a Christmas tree painted with matter, its rules drawn from a
  first name. How long does it stand? To make another shape, change one function, `paint()`.
- **Your kit can write `.atelier` files**, the run files of 1.29 that play in the tab Player and in a browser: three
  lines, marked RUN FILE in `kits/sapin/sapin.py`. They only read the world.
- **Leads to build**: nine questions nobody has turned into a kit yet, at the end of `BUILD_ON_TOP.md`.
- Every guide brought up to kit 1.29.1; the dev kit's own checks (`replicate.py --kit`) pass with it: 6 of 6.

**New in dev kit 1.3 (20 December 2026, with kit 1.26.0): quests, the desk, the kept profile, and what a kit may count on.**
- **The profile.** Settings are kept outside the kit's folder from 1.26 (`primordial/langues.py`: `settings()`,
  `save_settings(...)`, `CONFIG`). A kit keeps its own choices in the window's settings (`main.setting(key)`,
  `main.set_setting(key, value)`), and its files in the data folder (`main.data_folder()`): both survive a new version.
  Never write into the kit's own folder.
- **Quests.** The tab « Quests » walks a user through the kits as small try-and-see studies, in chapters that open one
  after the other, with XP, levels and achievements (`primordial/app/quetes.py`). Your kit can bring its own: a list
  `QUETES` in its module, each a dict with `id`, `titre`, `question`, `voir` [(key, text)] (what to tick), `compter`
  [(key, text)] (what to count), `hasard` ('planeur', 'monde', 'recette' or 'essai': what is drawn at launch) and
  `niveau` ('facile' or 'etude'). Every kit also gets a discovery quest by itself (its largest world, four times its
  steps). See `kits/masse/masse.py` for an example.
- **Nothing opens elsewhere.** A window your tool would open goes on the desk instead: call
  `primordial.app.onglets.show(widget, title, place)` where you would call `widget.show()` (place 'bureau', 'moitie'
  or 'petit'). Without the main window it opens as before.
- **No scipy.** scipy is optional in the Atelier. For labels, boxes, filled holes, distances or a blur, use
  `from primordial.ndimage_lite import ndimage`: scipy's when it is there, NumPy's otherwise, same results.
- **Play, pause, speed.** A run that feeds a `Regard` view from its own thread gets ⏸/▶, a speed and the replay of
  its moments for free: `feed` waits there when asked. Give your run a `paused` flag and a `stop` flag and both are used.
- **Threads.** No thread is destroyed while it runs any more (`primordial/app/fils.py`): ask yours to stop; you need
  not wait for it. A thread or a process kept as `runner`, `worker`, `proc`… shows in the strip with a Stop.
- **Publishing.** `PUBLIER.md` and the tools in `outils/` (version, tests, the all-in-one zip, the checks before
  publishing, the release notes). `outils/devkit_manifeste.py` writes `devkit/MANIFEST.sha256` again.
- Twenty example kits now (`kits/`), each with its note and its test. The newest, `kits/musique/`, turns a run into
  sound (a thread fills a queue, the tab's timer feeds Qt's sound output, a WAV is always written).

**New in dev kit 1.2.4 (19 December 2026, with the test build 1.25.9):** where a kit plugs in, and the kit bench.
A kit's `TOOL` now says its socket, `prise`: `'planeur'` (a glider), `'monde'` (a world that runs), `'recette'` (a
recipe) or `'essai'` (another kit's run). The tab « Kits » lists it there with its rules: every name in capitals of
your module that holds a number. Give your panel a `take(what)` to receive what is plugged in. And
`primordial/app/banc_kit.py` carries what small kits share: with it a kit is `TOOL`, `jobs(how, mode='ref')`, a
`Panel` of a few lines and `VERDICT`; see `kits/masse/` (60 lines) first, then `kits/blessure/`, `kits/invite/`.

**New in dev kit 1.2.3 (19 December 2026, with the test build 1.25.8):** six more kits, to read as examples of
questions put to the engine: `kits/vesicule/` (cut a body out of a running world into a dish cut for it),
`kits/echelle/` (one recipe at several sizes, with a control and a guard against counting noise), `kits/dessin/`
(paint a starting world), `kits/rencontres/` (a batch that gives each run one word and keeps every number; it builds
on `kits/miroirs/`, so its `kit.json` lists both files), `kits/fondu/` and `kits/naissance/` (sweeps on one glider).

**New in dev kit 1.2.2 (19 December 2026, with kit 1.25.6):** seeing well. `primordial/app/regard.py` (Regard) is one panel
a tool or a kit can drop in to show a 3D world: the 3D view follows the matter and frames it (drag to turn, wheel to
come closer, double click to frame again), three flat views of the whole cube seen through (from above, the front, the
side) with your marks (a plane, a slab) and the part the 3D view shows, curves of your measures with the moments where
something happened (in purple), and kept moments with a slider to go back, even after the run. Feed it from your
thread with `feed(t, rgba=..., measures=..., events=...)`; its docstring gives the rest. The Mirrors kit
(`kits/miroirs/`) uses it. The glider preview and the 👁 views of the strip frame the matter the same way.

**New in dev kit 1.2.1 (19 December 2026, with kit 1.25.1):** the tool template follows the 1.25.1 strip: a chip can carry
a 3D view, a menu of actions, a progress fill and a state colour (`running()` returns up to seven items; see the
template's docstring), and a tool can ask the window for an export, a film or a robustness test.

**New in dev kit 1.2 (18 December 2026, with the kit 1.25 pre-release): your own tools and your own kits.**
- `nouvel_outil/exemple_outil.py`: a template for a tool of the 1.25 window. Copy it into `primordial/ajouts/` under
  its own name; it becomes a tab in the **+** menu, shows what it runs in the strip at the top, and can be pulled out
  into its own window. Its docstring gives the contract (`TOOL`, `make(main)`, `running()`, `stop_all()`, `tick()`).
- `make_kit.py` and `kit.json`: a kit with your tools added and your own start tabs, as one zip to hand to someone.
  It refuses to run if the engine is not the sealed one.
- Issue templates for a bug, a tool, a model and a translation (`.github/ISSUE_TEMPLATE/`).
A tool uses the engine and never changes it; a new physics is a new model, with its own name.

Dev kit 1.4, 23 December 2026: the newest, not archived yet. Dev kit 1.2.2 is archived on Zenodo inside kit 1.25.6 and kit 1.25.7 (19 December 2026, doi:10.5281/zenodo.25046240); dev kit 1.3 is in kits 1.26.0 (20 December 2026) and 1.29.1 (23 December 2026), archived under the same DOI (1.29.1: doi:10.5281/zenodo.25557382). Dev kit 1.1 beta, 10 December 2026: shared to be corrected, not archived. It lives in the `devkit/` folder of https://github.com/nftech/Atelier-primordial and on https://nftech.github.io/Atelier-primordial/devkit.html. New since 1.0 (9 December): the checker of the Atelier 1.22.0, and the seven models of the Atelier in `agent_writer/atelier_models/` as examples, each passing the checker. Tested on Linux, Python 3.13, NumPy 2.5. MIT licence.
Built on Lenia (Bert Chan), Flow-Lenia (Plantec and colleagues) and MaCE (Papadopoulos and Guichard).
