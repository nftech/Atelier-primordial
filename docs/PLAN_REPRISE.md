# Handover plan: Atelier primordial 1.2.0

For the model taking over the implementation. Read this first, then `LISEZ_MOI.md` (the full history, in French, newest first).

## 1. What this is

A standalone side piece for Baloo (the owner's family home system): a 3D voxel artificial-life lab.
The owner runs it on Windows (Python 3.15, numpy 2.5.5, PySide6 6.12.1, **no SciPy**, Intel i7-11 with Intel Xe).
He works from his phone, sends back zipped world folders and screenshots, and wants results he can see.
He is not a programmer. He will not open a terminal: everything starts from a double-click.

## 2. Rules that bind every change

1. **Nothing is written over.** Every file is created, never replaced (`open(..., 'x')`, new folder per world, new zip per version).
2. **Nothing is written without the owner's gesture**, with one exception he asked for: each live world records itself (a box turns it off).
3. **No family names or private material** in anything produced.
4. **The machine proposes, the human chooses.** Every convention you pick is marked PROPOSAL in code and in `LISEZ_MOI.md`.
5. **Beside the core, never in Baloo.** `primordial/baloo_parts/matrice4d.py` is an unchanged copy (hash checked by a test).
6. **No network, no model inside the lab.** NumPy and PySide6 only; SciPy is optional and every SciPy path needs a NumPy fallback with a test.
7. **Nothing is declared alive.** "Species", "body", "division" are the lab's words for measured things.
8. **Keep failures and say what was not tested.** Nothing has ever been run on Windows from the build side.
9. **Downloaded code is read, not executed.**
10. Conservation is a test, not a hope: bodies + food + heat + terrain stores must stay equal to ~1e-13.

## 3. How to work

- Tree: `/home/claude/atelier` (package `primordial`). Scratch scripts: `/home/claude/shots`. Deliverables: `/home/claude/out`.
- Tests (130 pass at 1.2.0): `cd /home/claude/atelier && xvfb-run -a -s "-screen 0 1920x1080x24" python3 -m unittest discover -s tests -t .`
- Package: copy the tree to `/tmp/pk/Atelier_primordial_X.Y.Z`, drop `__pycache__` and `.venv`, zip to `/home/claude/out/Baloo_Atelier_Primordial_X.Y.Z.zip` (refuse if it exists).
- Each delivery: bump `primordial/__init__.py` VERSION, add a section at the top of `LISEZ_MOI.md` (French), run all tests, look at a screenshot, send the zip.
- Replies to the owner: short, phone-sized, plain words, lead with the result, state what was not tested. English when he types English, French when he speaks French.
- He interrupts often and stacks requests. Finish and package small increments rather than long builds.

## 4. Map of the code

| File | Role |
|---|---|
| `app/film.py` | The film of the 3D view (mp4 through Qt) and the 3D arrows (1.8.0) |
| `lumiere.py` | Light through windows, roles written in the gene (plant, fungus), fungi that eat what breaks down (1.10.0) |
| `boite.py` | Petri dishes: cut a body out, substrate and medium, follow it step by step (1.6.0) |
| `app/paillasse.py` | The bench: up to six dishes running beside the live world (1.6.0) |
| `vite.py` | Speed helpers: threads, fast transform lengths, the deposit (1.5.0) |
| `immunite.py` | CRISPR-Cas9 inside the live cells: genes, guides, cuts, repairs (1.5.0) |
| `pile.py` | Rooms stacked into one tall world, each with its own physics, and the barriers between them (1.4.0) |
| `univers3d.py` | The live engine: 3D Flow-Lenia, 3 channels, rules travelling with matter, negotiation, mutations; closed walls per axis (`murs`); food/heat exchanges (`echanges`); terrain (`terrain`); `plant`, `retune`, `pursuit`, `spin`, `rgba(show=…)` |
| `univers.py`, `flowlenia.py`, `explore.py`, `grand.py` | The 2D engines and the guided search (paper arXiv 2505.15998v4) |
| `especes.py` | Species: names, lineage, `Tracker`, portraits, `load_world`, the bank (`keep`, `load_bank`) |
| `corps.py` | Bodies followed over time: divisions (confirmed after 3 looks), fusions |
| `carnet.py` | One folder per world: settings, journal, events, images, species, bodies, final state |
| `voxels.py`, `surfaces.py` | Shaded voxel pixels; cutting surfaces (planes, tilted, sphere, cylinder) |
| `arnm.py`, `crispr.py` | mRNA matching a chain; CRISPR-Cas9 on sequences (letters only) |
| `eco.py`, `amino.py`, `bays.py`, `lenia.py`, `tesseract.py`, `world.py` | The older engines: mixed ecosystem, amino-acid soup, Bays life, Chan's creatures, tesseract world, terrain |
| `app/vivant.py` | The live window (`Live`), its worker thread (`Stepper`), the parameters window (`Parametres`) |
| `app/bibliotheque.py`, `app/coupes.py`, `app/volume.py`, `app/voxels.py` | Species library, cut panels, GPU volume view, voxel painter |
| `ATELIER.cmd`, `MONDE_VIVANT.cmd`, `BIBLIOTHEQUE.cmd`, `outils/verifier.py` | One-click launchers and the version checker |

## 5. What the owner has found (measured, on few runs)

- Small dense cubes (32, 48): each world ends as **one tissue**, a mosaic of 4 to 10 species, no shell, no nesting.
- A 72 cube at 18 % fill: **separate bodies with a skin, a core and enclosed pockets**, built by one species from the three channels.
- **Closed walls give the same structure**; a closed box keeps bodies smaller and more numerous (fewer fusions).
- **Divisions happen but early** (first ~160 steps); afterwards fusions win. Feeding gives growth, not repeated division.
- One-sided chase between channels (red toward green +0.35, green toward red +0.05) is the measured reason bodies do not settle.

## 5b. Done since the handover (1.2.1 to 1.18.0)

- Item 1 (division alarm): `corps.Bodies` pictures every division (before, apart, settled) in the plane through
  both daughters; `carnet.divisions` writes them to `divisions/` (cancelled ones to `divisions/annulees/`); the
  window adds a 3D view. 
- Item 2 (search): `PROTOCOLE_RECHERCHE_3.md`, `primordial/cherche_divisions.py`, results in
  `resultats/recherche_3/`. Three physics retained as presets 7-9 (`data/univers3d_divisions.json`). Most splits
  are unequal (budding). Next step for it: several seeds per setting, and a score that rewards even splits.
- Item 3 (coupling): `corps.Bodies.couples()`, shown in the parameters window. Weak point: a pair with one large
  body shows inflated rotation (its centre moves as it deforms).
- 1.3.1/1.3.2: confirmed and cancelled divisions numbered apart; no empty Bays population when the cube is full.
- 1.4.0 (owner's request, not in the backlog): **stacked rooms**. `pile.py` stacks rooms on the third array
  axis (`Pile`, `make(settings)` returns a `Pile` when the settings have `pieces`). Each room keeps its own
  physics, exchanges and terrain; outer walls closed; one barrier kind between rooms: `fermee`, `permeable`
  (food/heat only), `sensible` (fields cross, nothing moves), `ouverte` (all crosses; what crosses lives under the
  other room's physics). Barrier changes live (`Live.set_barrier`). The parameters window edits one room at a time
  ("Pièce réglée"). Vertical layout for a tall window (key D). Tests: `tests/test_pile.py` and the stack test in
  `tests/test_vivant.py`. Cube-only assumptions removed from `corps`, `voxels`, `surfaces`, `especes`, `coupes`.
  Not done: other populations in a stack (`eco.py` would need per-room physics), more than two rooms from the
  window, different barriers between several rooms. The 3D view takes the stack through
  `np.moveaxis(frame, 2, 0)` so it stands upright; cuts use `CutPanel.upright`.
- 1.4.1: confirmed divisions are followed (`corps.Bodies._follow`): rejoined (with steps apart), lasting
  (`DURABLE` = 200 steps), daughter lost; `beats()` lists bodies whose daughters keep coming back; `replay(rows)`
  does the same from a saved `corps.csv`. In the Sphères world (56, 1.3.2) 6 of 8 confirmed divisions rejoined
  within 15 to 90 steps. Next for item 2: score the search on lasting divisions, not confirmed ones.
- 1.5.0 (owner's request): **speed** in `vite.py` (threads over kernels and over three fixed groups of the
  deposit, one-sided fast-length padding for closed walls, display fields computed on demand; 1.6 to 1.9 times
  faster on 2 cores, same world: `tests/test_vite.py`). **CRISPR-Cas9 in the live cells** in `immunite.py`:
  gene = P and Q in letters (4 per number), carriers acquire 20-letter spacers from touched species, a matching
  guide cuts touched cells, the repair decides (perte / ajout / modele). World-level setting `crispr` (a dict of
  rates or None), attached by `immunite.attach` in `Universe` and `Pile`. Not done: a view of carriers, genes in
  the library, hand-aimed cuts, tying genes to amino-acid chains and `arnm.py`. Further speed options not taken:
  single-precision fields (about 1.8 times on the transforms, changes every trajectory), a sparse active box.
- 1.6.0 (owner's request): **Petri dishes**. `boite.cut_out` copies a body (key E in the live window),
  `boite.make_world` builds its small closed world with a substrate and a medium, `boite.Suivi` follows it each
  step (state, partners' share and depth, rhythm), `app/paillasse.py` runs up to six beside the live world and
  records each in `boites/`. "Copie sans…" is the ablation: the same dish without one partner. Next: the lichen
  test (do daughters carry all partners?), CRISPR in dishes, joining two dishes, reopening a saved dish.
- 1.7.0 (owner's request): **the workshop**. In `boite.py`: temperature in kelvin (`set_temperature` scales
  beta as 1/kT, `bath` is a counted heat reservoir), `compose` (the structure printer: organisms and printed
  substrate at named places), `take`/`drop` (the pipette, by hand only), `compare` (partners alone, paired,
  tripled at several temperatures). In `app/paillasse.py`: a temperature box on each dish, `Printer`, the
  pipette button, `Comparison`. Dishes never exchange anything on their own: the owner said so. Tests:
  `tests/test_boite.py`, `tests/test_paillasse.py`.
- 1.8.0 (owner's request): **film**. `app/film.py`: `Film` writes an mp4 through QtMultimedia
  (QVideoFrameInput + QMediaRecorder, frame times set by hand so the rate is fixed), numbered PNGs if the recorder
  fails; `project`/`arrows`/`draw_arrows` put the flow's arrows over the 3D view with the shader's own camera
  (tested against a rendered landmark). The stepper waits for each film picture (`film_every`, `film_hold`).
  Keys T (3D arrows) and K (film). Not tried on Windows: which codec Qt picks there is unknown.
- 1.9.0 (section 6a, item 1 done): **points de reprise**. `etats.py`: `state`/`write`/`save` (exact float64
  arrays + JSON meta with the live settings, both random generators' states, CRISPR state, origins), `restore`
  (refuses pre-1.9.0 files with a French message), `info`, `new_path` (create-only names). `Carnet.checkpoint`
  writes into `etats/`; `etat_final.npz` is now a full point (keys A, G, pas kept for the old readers).
  `Stepper._checkpoints`: start, lasting divisions (`corps.Bodies.lasting`, one a minute at most), on demand,
  regular (`checkpoint_interval`: automatic = about 60 MB per hour of running, never under 10 min), end.
  `Live.resume(path)` starts a new world from a point (new folder, `repris_de` in `reglages.json`). Tests:
  `tests/test_etats.py` (exact restart of a cube and a stack after mutations and CRISPR) and the live test.
  Measured per point: 2.5-4.7 MB at 48, 8.6-16 at 72, 20-38 at 96, 44-84 at 128; sparse storage and byte
  shuffling were measured and rejected (matter fills ~99 % of cells; shuffling gained 10 %).
- 1.9.1: **study 4**, blinded and pre-registered (`PROTOCOLE_RECHERCHE_4.md`, `primordial/etude_crispr.py`,
  `resultats/recherche_4/`). 18 paired worlds with and without CRISPR. Primary (founding lineages >1 %) NOT
  supported (2.72 vs 2.48, p = 0.24). Diversity within lineages up (rules >1 % 7.8 -> 10.4, effective diversity
  5.6 -> 9.1, both p = 0.002, Holm-corrected). Half the repairs are takeovers ("modele"), half new variants
  ("ajout"). Unplanned lead: more lasting divisions with CRISPR in closed boxes (p = 0.19 overall): needs a new
  pre-registered study (more seeds, the three closed physics) before it is called anything. The owner then said
  he wants to write to the Flowers team at Inria himself; help him check for overclaims only, his words stay his.
- 1.10.0: **study 5** (replication, `PROTOCOLE_RECHERCHE_5.md`, `primordial/etude_crispr5.py`, 60 worlds, new
  seeds): diversity up replicated (Holm p = 0.0005); founding lineages down (p = 0.002, secondary); the
  lasting-divisions lead rejected (p = 0.79). Study 4 was also recounted with fresh code and 3 worlds replayed
  identically. **Light, roles, fungi** in `lumiere.py` (owner's choices: windows he places; light -> food on
  plants, heat elsewhere; fungi species): traits read from P and Q by a fixed recipe; `shine` (Beer-Lambert
  along the window's axis, rocks reflect, counted in `light_in`; faces radiate `heat_out` outside dishes);
  `feed_fungi` (symmetric neighbourhood share of the matter breaking down). Off unless settings carry `lumiere` or
  `champignons`: bit-identical to 1.9.1 otherwise (checked against a saved reference). Printer: window item and a
  fungi box; dishes: roles, light received, bath shown. **Fixes**: divisions counted once in the summary
  (lasting-then-rejoined was double counted; `Bodies.lasting` itself unchanged, it is the studies' measure);
  dish partners counted with their mutants (`boite.founders`); the 1.7.0 heat bath filled the whole box with heat
  even at 20 °C (level HEAT_REF x K / T_REF): now neutral at 20 °C (level = the medium's own heat, `u.heat0`,
  plus HEAT_REF per 293 K above). The owner's swollen dishes ("gonfle 1045 %") most likely came from that bath.
  Not done: light and fungi in the big world and in stacks, a roles view, fungi for dishes cut from the world.
- 1.11.0: light and fungi in the live world and stacks. `lumiere.side_of` (explicit `axe`/`cote` or a dish face),
  `window_mask(shape2, size)` with 'tout' = whole face; `Pile.light_stops` (closed walls stop light); Pile's
  `_exchange` split in two loops so fungi can take from the whole stack (bit-identical when off: checked).
  `WORLD_FACES` / `PILE_FACES` in `app/vivant.py` map names to axes by the 3D view (top = axis 0; stack: axis 2).
  Colour mode `roles`. Drift in the live window counts light_in and heat_out.
- 1.12.0: `tourbillons.py`: per body, around its own axis, `spiral` (tour, radial, pitch, word, rayon) and `skin`
  (plis, film, glissement); `corps.Bodies.motion` keeps 4 readings of the 8 largest bodies, `motions()` averages
  them (`tourbillons.average`, with `taille` from `rayon` and `pas_monde`). A body touching every layer along an open
  axis is `réseau` (no centre). Measured: arrows point inwards by 1.4 to 7.8 cells/100 steps while real size changes
  by under 0.3: the flow holds bodies against the transport's spreading, so the radial flow is NOT a size change.
  Colour mode `rotation` (|curl|). Film: the owner's PySide6 had no QtMultimedia (Essentials only);
  `outils/verifier.py --film` installs PySide6_Addons once (marker `.film_essaye`), never blocking the lab.
  Not tested on Windows.
- 1.13.0: `motifs.py` (motif = group of another rule inside a host, >= 6 cells, <= 1/4 host, >= 3/4 faces on the host;
  tracked with a trend-based guess, ambiguous matches end the track, 25-step gap). Measures use the STRAIGHT line
  (ends averaged), never the summed path (shaking made 330 false organites at every-step looks); `a_travers` = move
  minus integrated flow (independent of the host centre); passages count only between bodies present before and
  after. Bank window `app/banque_motifs.py` (key O), colour mode `motifs`, `carnet.motifs` writes motifs/.
- 1.14.0: `situations.py` (shapes: waves with integer wavenumbers, Lorenz tube, logistic map, Bezier tubes and holed
  sheets; uses: walls S <= 20 %, starting matter, Tf/Th stores + a window; events trou, barriere, vague_nourriture,
  lumiere; conservation tested with all events). `serie.py` runs a series headless (one Carnet folder per world +
  recette.json, debut/fin.png, serie.csv). `app/situations.py` + SITUATIONS.cmd. One cube only, not stacks.
- 1.15.0: `gravite.py` (pull along axis 0 down, axis 2 in stacks; no inertia; weights by rule; `prepare` closes
  axis 0; boiling: random push over a heat threshold + vapour field `u.vap` counted in total()), `moteur.py` (solid
  rotating blade kept in `u.S`, terrain rock in `u.S_terrain`, nearby matter carried), `temoins.py` (8 known-answer
  checks; two are far on purpose: no Stokes law, rules are not conserved so no oil/water sorting). Hooks: `moves()`
  and `step()` of Universe and Pile; `boite.FORCES` for dishes; etats keeps vap, S_terrain, motor angle.
- NEXT asked (2026-12-03 17:53-17:55): « a higher construction 16x16x16, optimized » (meaning to confirm); in the
  classic window four hunt modes (fungi, amoebae, green chlorophyll eaters with light, all together or apart);
  ecosystems where only some kingdoms are allowed, compared.
- Research notebook (Docs artifact, owner's): tested hypotheses, observations, constructions to spot, proposed
  « amibe » hypotheses A1-A4 (waiting for the owner's thresholds), errors kept.
- NEXT asked by the owner (2026-12-03): a motif bank: small structures that cross bodies "like organelles"
  (detect, follow, keep patch + species + path, browse). Molecular automata: reported (Hutton's Squirm3,
  Stringmol, Benenson-Shapiro DNA automaton, BZ spirals), nothing built.

## 6a. NEXT, asked by the owner on 2026-12-03: handle the data better, use less disk, keep everything

His words: "we just improve what we have by allowing better handling of the data and less storage space on the
computer, we have simulations so we need to keep it all but in a way that will stay smart." No new science
features until this is done. He also pointed at survivorship bias: we only record what thrived.

**Measured on the folders he sent** (do not guess, re-measure on new ones):
- Hasard_915181387 (cube 72, 3,900 steps): 82 MB, of which pictures 69 MB (186 PNG of the whole window, about
  370 kB each), division pictures 7 MB, species portraits 4 MB, the final state 2.5 MB, every table under 0.4 MB.
- Sphères (56, 1,590 steps): 18 MB, pictures 15.7 MB. His 42 early worlds: 290 MB.
- So about 85 to 90 % of the disk is pictures that can be drawn again from the state; the data itself is small.

**Principle to hold:** the state and the tables are the record; pictures and films are views of it. Keep the
record whole and exact; make views cheap, and redrawable when a state is kept.

**Work, in this order** (each one small, tested, delivered alone):
1. **DONE in 1.9.0. Checkpoints.** Save the state (A, G, F, H, Tf, Th, S, P, Q, parent, tick, the random generator's state)
   every N steps and at each confirmed or lasting division, as compressed npz, create-only, in `etats/`.
   Store only the cells with matter (index + values) when that is smaller. Exact (float64): a checkpoint must
   restart the same world. Test: save, load, step both, same arrays. Measure the size before choosing N.
2. **Views on demand.** A function that redraws any picture (window, cut, division, portrait) from a
   checkpoint. Then the live world can keep fewer and smaller pictures: say so in the window, with a choice
   (all pictures as today / light). Try WebP through QImage.save (check the plugin exists on his PC; PNG stays
   the fallback). Never delete existing pictures.
3. **A register of every rule,** not only species above 1 %: first step seen, last step seen, peak share and
   when, parent, room, gene and guides when CRISPR is on, what held its cells afterwards. One CSV per world
   (`regles.csv`). This is the answer to the survivorship bias; it is cheap (one line a rule).
4. **One index across worlds.** `index.sqlite` beside `mondes/` (sqlite3 is in Python's standard library: no new
   package), rebuilt from the folders at any time, never the only copy of anything: worlds, species, rules,
   divisions (with their fate), dishes, comparisons, films. The library window and the bank read it. Test:
   delete the index, rebuild, same answers.
5. **Putting a finished world away.** A button, his gesture only: pack a world's folder into one zip beside
   it (create-only), check the zip by reading it back, and only then offer to remove the loose files, as a
   second explicit gesture. The library must open a packed world as it opens a folder.
6. **A disk meter** in the parameters window: size of this world, of all worlds, of dishes and films, and what
   packing would save. Warn before a film or a long run fills the disk.
7. **Random sampling:** a button that dishes a body chosen by chance, and a portrait of each rule at its peak
   even under 1 % (small, from the checkpoint).

**Cautions:**
- Rule 1 and 2 stand: create, never replace; nothing leaves the disk without his gesture. Compacting means
  writing a new file and checking it, then asking.
- Do not rely on replaying a world from its seed instead of keeping states: results are the same for any
  number of threads on one PC and one version, but not guaranteed bit for bit across versions or machines
  (the Fourier transform library differs). Checkpoints are the safe record.
- `etude.csv` of a dish is one line a step and small: keep it. Dish pictures every 25 steps are small too.
- Films are large by nature (about 0.4 MB a second here): show their size, never shrink them silently.
- Old worlds (before checkpoints) only have their final state and pictures: index them as they are.

## 6. Backlog, in the order I would take it

Each item: what to build, and how to know it is done.

1. **Division alarm.** On a confirmed division, save a picture pair (look before, look after) and the cut through both daughters into `divisions/` of the world folder. Done when a test world with a forced split writes them, never over an existing file.
2. **Search for dividing physics.** Many small closed boxes (32, ~600 steps), kernels varied by `univers.mutate`-style nudges, score = confirmed divisions after step 300 (not the early ones). Pre-register the protocol in a new `PROTOCOLE_RECHERCHE_3.md` before running; keep every trial; add the best settings as presets. This is the owner's main open goal ("still to find a division in closed space").
3. **Coupling between bodies.** Track pair distances of nearby bodies over time (`corps.Bodies` already gives stable numbers): do they approach, orbit, repel? Show it in the parameters window. He asked "why they rotate and couple"; rotation is answered, coupling is not.
4. **mRNA that acts.** Today `arnm.py` only describes chains. Next: RNA strands as a population in the amino soup that template chain assembly (a chain grows along a strand, codon by codon). Keep E·S = 0 and the water = bonds invariant. Then wire `crispr.py` to it: an edit to a gene changes the chains made from it. Ask the owner first what a strand is made of and where strands come from.
5. **Wire CRISPR and mRNA into the windows.** A small panel: pick a chain, see gene, sites, apply an edit, see the new chain. Letters only; keep the "not a laboratory protocol" note.
6. **Tesseract doors that transform what crosses** ("later 3" from the owner). The live engine has no tesseract yet; `tesseract.py` has the 8-territory topology for the older engines. Open questions for him are listed in section 7.
7. **Speed.** He runs at 0.5 to 2 steps per minute on big cubes. Options, cheapest first: float32 arrays; fewer FFTs by grouping kernels that share a source channel; a GPU compute path (his Intel Xe supports OpenGL 4.x compute shaders; PySide6 only, no new dependency). Measure before choosing; conservation tests must still pass.
8. **Phone version.** He has a Nokia G67. A WebGL2 page like the existing mixed-ecosystem artifact, for the Flow-Lenia universe at small size. He said "later, this version requires special work".
9. **Gates like active sites** (his idea): a place on a body where negotiation is relaxed for some species. Needs his picture of what a gate lets in before any code.
10. **Housekeeping.** Run on real Windows through the owner (ask for `installation.log` and a screenshot after each version); `LISEZ_MOI.md` is long, consider a short `DEMARRER.md`; the 2D search tools still read `reglages.json` from one run only.

## 6b. After the data work, offered and not yet answered
- A dish with a heat source on one side and a sink on the other (energy flowing through, counted): the owner's
  idea that forms are waves of radiated energy. He has not said go.
- The lichen test: for each lasting division, which partners each daughter carries.
- The Rythme view; CRISPR in dishes; joining two dishes; a film of a dish; hiding the cube's frame in films.

## 7. Questions only the owner can answer (ask one at a time, with choices)

- What terrain density should do to a species' rule (today: nothing; terrain is walls and food).
- What destroys a structure, beyond "it becomes matter or heat" (today: slow breakdown, faster where the species does badly).
- The nature of each of the eight tesseract territories, whether a door transforms what crosses, and whether "the tesseract itself" is a 4D volume or the eight cubes.
- Whether prompts from Baloo should be reused in the lab (`ETUDE_PROMPTS.md`; today: none).
- For mRNA: what a strand is made of, and whether strands are given or must emerge.

## 8. Known weak points

- Other populations (Bays, Chan, amino) with any closed wall get dead walls on all three axes: `eco.py` cannot close one axis.
- Bays cells settle as a thin layer on bodies' surfaces: a side effect of the coupling, not a design.
- `rgba` views `nourriture` and `chaleur` do not show bodies.
- Species founders present in two saved worlds share a name by design; mutations renumber every rule in the mutated cube, so raw rule counts overstate novelty.
- A hard power cut loses a world's end-of-run files (`regles.json`, `etat_final.npz`, `especes.json`); the rest is written as it goes.
- Stacks: the 3D view's wall ring is drawn in the shader on the side faces only; a stack's memory estimate is
  measured at 32 only (`PILE_MEMORY`, `PILE_TIME` in `app/vivant.py`).
- Exchange rates, coupling strengths, shape thresholds, naming recipe, picture schedule: all PROPOSALS awaiting his word.

## 6c. 1.17.0 (2026-12-03 night)
- `planeurs.py`: criterion A1 (1 radius in 1000 steps, straightness >= .7, mass within 20 %), taxis words from food/heat
  slopes and the light way; networks (wraps) not followed. Hooked in `corps.Bodies` (`b.planeurs`).
- Sealed hunt `resultats/chasse_planeurs/`: Chan control passed (2 movers seen, no still one); 9 worlds x 3 seeds:
  0 movers.
- `cherche_planeurs.py` + `app/planeurs.py`: guided search (now 2 worlds per trial), confirm = A1 on 3 seeds.
  180 trials: 2 physics meet A1 on 1 seed of 3 (Essaim and Lagune variations), 9 of 11 candidates failed.
- `regnes.py`: kingdoms plante/champignon/mangeur from light traits; conform at start, police after births, planted
  rules untouched; per room in stacks and grids. Hunt modes in the parameters window (HUNT_MODES).
- Kingdom comparison, sealed (`resultats/regnes/PROTOCOLE_REGNES.md`): see RESULTATS there.
- Open question to the owner: « sauf les briques » (what are bricks?).

## 6d. 1.18.0 (2026-12-04 morning)
- Scenarios `primordial/data/scenarios/` (the two glider candidates), `settings['depart'] = 'taches'` (Universe starts
  from cherche_planeurs.blobs), listed in the live world after the nine (`vivant.scenarios`).
- `replication.py` + REPLICATION.cmd (ATELIER.cmd runs `replication` in its console): sealed protocol
  `resultats/replication_planeurs/`, batches of 2 seeds, lot_NNN.json never over, drift witness (circular centre of
  all matter), verdict >= 5/10 seeds per candidate.
- Heat loss: EXCHANGES['perte'] (default 0), counted in heat_out, in cube/stack/grid; spin box in the window;
  regnes.compare(perte=...). Kingdom comparison with heat loss NOT yet run (needs its own sealed protocol).
- The owner can not link his PC to this conversation (no desktop-app folder); his PC runs by double-click only.

## 7. DONE in 1.16.0 (kept as the design record): the 4 x 4 grid of 16 cubes of 48 (asked 2026-12-03 18:27)

Built as designed in `grille.py` (class Grille, subclass of Pile), except: deposit room by room when walls hold
matter (exact), `cuts(ax, passes)` used by immunite and links, `room_at`, `settings['ensemencees']`. Measured here:
2.7 s/step for 16 full rooms of 48, 1.1 s with 4 of 16, 1.9 GB peak. Not done: sensing walls, walls drawn in the
view, float32 (owner's decision; test proposed: same seeds, float64 vs float64 + 1e-12 vs float32, compare measures).
Next asks in the owner's order: four hunt modes, kingdom-restricted ecosystems, « amibe » protocol.

### Original plan

The owner wants "a gigantic version compared to ours, still small next to research computers", on HIS PC
(i7-11, Intel Xe, **8 GB of RAM**, no SciPy). After seeing the numbers he chose **16 cubes of 48 in a 4 x 4 grid**
(1.8 million cells, 16 times a cube of 48). He laughed "or more": keep the side a choice (48 default, 64 allowed,
refuse what the memory ceiling refuses, as `start_pile` does). 16 x 128 does NOT fit in 8 GB: say so, do not try.
He answers in French; deliver small, packaged, double-click increments; he interrupts often, so run long things
with nohup and write files early.

### What exists to build on
- `primordial/pile.py` (`Pile`): rooms stacked along axis 2 only, each with its own physics (`self.us[r]`, a
  `U.Universe` kept for its kernels and numbers), ONE set of global arrays (A, G, F, H, Tf, Th, S), a global rule
  table (P, Q, parent, row_room), barriers `fermee / permeable / sensible / ouverte`. Read it whole first.
- `vite.deposit(A, G, ws, V, luck, beta, S)`: moves matter and settles rules; beta may be an array that broadcasts.
- `U.slope(x, closed)`, `U._weights`, `vite.convolve(fK, A, c0)`, `vite.padded`.
- Hooks every engine must keep: `gravite.add_to_moves`, `moteur.add_to_moves`, `moteur.turn`, `gravite.vapour`,
  `lumiere.shine` / `feed_fungi`, `immunite.attach` + `crispr.step`, `total()` counting vapour.
- The live window (`app/vivant.py`) branches on `PL.is_pile(settings)` in about 25 places (world_shape, show_walls,
  room_pick, set_barrier, start_pile, pile_memory, light faces PILE_FACES, upright view). `etats.py` restores with
  `PL.make`. `corps.Bodies`, `motifs`, `carnet` only need `u.A, u.G, u.closed, u.tick, u.P, u.Q, u.parent`.

### Proposed design (PROPOSAL, the owner has not seen it)
New `primordial/grille.py`, class `Grille`, settings `dict(pieces=[16 room settings], grille=(4, 4),
murs=dict(...)|'kind', seed)`. `PL.make` returns it when `'grille' in settings`; `PL.is_pile` stays true for it.
1. Shape `(n, 4n, 4n)`: the grid lies flat (axes 1 and 2), the vertical of the 3D view (axis 0) is the height, so
   gravity (axis 0, not axis 2 as in a stack: `gravite.down_axis` must return 0 for a grid) works as in a cube.
   Outer faces closed. Room r = (i, j), `slab(r)` = two slices; replace every `self.A[..., sl]` of Pile.
2. Walls between neighbours: one kind for all at first (as `set_barrier` does), stored per wall so a later version
   can open single doors. v1 kinds: `fermee`, `permeable`, `ouverte`. Do NOT do `sensible` in v1: in Pile it merges
   rooms for the convolution (`_reach`), and in 2D the merged sets are not boxes. Say so in LISEZ_MOI.
3. One step: (a) fields room by room, exactly as `Universe.fields` on the room's slice with the room's padded
   kernels (every room is closed for sensing); **skip the convolution of a room that holds no matter** (U = V = 0
   there: exact, nothing moves where nothing is); (b) moves room by room (`slope` with closed=(1,1,1), the room's
   theta and dt), written into one global `d`; then the gravity and motor hooks; (c) weights folded back at the
   outer faces and at every wall that is not `ouverte` (as Pile.step does for layers, here along axes 1 and 2);
   (d) ONE global `vite.deposit` with beta as a (1, 4n, 4n) array (`np.kron`); (e) exchanges room by room as
   `Pile._exchange`, diffusion with `link` cut at walls that do not feed; (f) vapour, tick, mutation per room,
   CRISPR.
4. Memory, 16 x 48 in float64: A 42 MB, d 127 MB, the nine weight arrays 382 MB, deposit temporaries about as
   much: under 1.5 GB, fine. 16 x 64: about 3.5 GB, tight on 8 GB: measure with `budget` before allowing it.
   If needed: deposit room by room on a block with a one-cell halo (needs only the global `d`).
5. Speed. Nothing measured yet. From his screenshots a stack of 2 cubes of 48 ran at 0.4 steps/s on his PC, so
   expect about 20 s per step for 16 full rooms before tuning. Levers, in order: skip empty rooms (most rooms are
   empty at the start if only some are seeded: offer "seed N rooms out of 16"); rooms are independent in (a) and (b),
   so run them through `vite.each` (check it does not oversubscribe the FFT threads); look only every 20 steps.
   **Single precision is the owner's decision**, never a default: it takes conservation from 1e-13 to about 1e-6
   and breaks rule 10 as written. Offer it as a box, off, labelled with that cost, only if he asks for speed.
6. Tests to write first: a grid of 1 x 1 gives exactly the steps of a closed `Universe` with the same settings and
   seed; a 1 x k grid with the same wall kind matches `Pile` up to the axis swap if feasible, else conservation
   only; nothing crosses a `fermee` wall (per-room total constant with exchanges off); food crosses `permeable`;
   matter crosses `ouverte` and lives under the other room's physics; total() constant to 1e-12 over 50 steps with
   light, gravity, boiling and the motor on; a point de reprise resumes bit for bit; empty-room skipping changes
   nothing (same arrays with the skip forced off).
7. Window, second increment: in the stack box of the parameters window add "Grille 4 x 4 (16 cubes)"; one physics
   pick for all rooms plus "chaque pièce tire la sienne parmi les neuf mondes"; side 48 by default; `world_shape`,
   `show_walls` (draw the 3 + 3 inner walls), `room_pick` with 16 entries named "rangée i, colonne j", light faces
   as for a cube (WORLD_FACES). The 3D view must not stand the grid upright (that is for stacks).
8. Deliver as 1.16.0 with a French LISEZ_MOI section, the measured steps per second here, and "pas essayé sous
   Windows". Then the owner's other open asks, in his order: four hunt modes in the classic world (fungi, amoebae,
   green chlorophyll eaters with light, all together or apart); ecosystems where only some kingdoms are allowed,
   compared; the « amibe » protocol (his thresholds are still waited for in the notebook).

### State of the tree when this was written
- VERSION 1.15.0 delivered (gravity, boiling, paddle motor, témoins). 239 tests passed at delivery.
- Written AFTER that delivery, in `app/vivant.py` and `tests/test_forces.py`: stacks of 2 to 4 cubes
  (`PILE_HEIGHTS`, `pile_height`, `_pile_rows`, `pile_k`) and small stack cubes (`PILE_SIZES` = 16, 24 + SIZES). It
  came from a misreading of « 16 x 4 »; it is harmless and useful. Packaged as 1.15.1: the full suite ran (240
  tests, one failure fixed: two tests picked the stack size by position), then the window and forces tests passed
  again (18); the full suite was not rerun after that last fix.
- Research notebook (the owner's Docs artifact): hypotheses tested, observations, constructions, « amibe » A1-A4
  proposed, errors kept. The waves check failed its sealed criterion (4 of 23 worlds): kept in
  `resultats/verification_ondes/`. Two comment threads there wait for the owner.
- LinkedIn video `carnet_linkedin_4x5_v2.mp4` and three email drafts were given; he sends them himself.
