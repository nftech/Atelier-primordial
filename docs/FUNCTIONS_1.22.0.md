# Atelier primordial 1.22.0 — what it can do

Everything the lab gained from version 0.4 (1 December 2026) to 1.22.0, grouped by use. The number after each item
is the version that brought it; the details, in French, are in `LISEZ_MOI.md` under that version.

## Worlds and models

- The models of other researchers, preloaded: Lenia, asymptotic Lenia, Flow-Lenia, MaCE and Gray-Scott, each with its
  card and code side by side, its components to switch off, all five side by side, the checker, and a button to
  correct it on GitHub; corrections are checked by a workflow before review (1.22.0)
- Views 1D, 2D and 3D (each on, auto or off) for every model at once, the Atelier's engine beside them in 3D and as
  its shadows; one window or several, instances of one world, dishes for a single body (1.22.0)
- Parameters of all models in one tab: scale, size, density of the start equal across dimensions, cuts or shadows,
  the shared ring and every model's settings; the metaordial model, one rule of which each published model is an
  exact setting (1.22.0)
- The 3D Flow-Lenia universe and the live world, with every parameter changeable while it runs (0.9, 0.9.1)
- Five engines in the editor, including Bays' 3D life, rules 5766 and 4555, with gliders and soups (0.4)
- Chan's reference: Lenia as published, his 548 creatures in 2D and 36 in 3D, a guided tour with pictures and a catalogue (0.4 to 0.6)
- The mixed ecosystem: all the models in one world, up to 128³, with one rule of encounter (0.7)
- Amino acids that bind into chains, and their messenger RNA (0.7, 1.2.0)
- The tesseract: eight cubic territories, one at each end of the four axes, whose walls are doors (0.8)
- CRISPR-Cas9, in the world and then in the cells (1.2.0, 1.5.0)

## The voxel editor (the lab's window)

- Tools on a cut: pipette, brush and eraser, by layer; inject a seed at the cursor (0.4)
- Cuts XY, XZ, YZ and oblique, with the voxel under the cursor (1.0.4)
- Bays: show the next step on the cuts, and erosion of the terrain (0.5)
- The plan: steps to compute, checkpoints, history, resume here as a new branch, undo and redo (0.4 onwards, 1.9.0)
- Save and open projects; export the trajectory (CSV) and points (JSON)

- **Base of the world** (live world, `primordial/bases.py`): Rouxel Lenia+ (default, unchanged), Lenia, asymptotic
  Lenia, MaCE, Gray-Scott, metaordial, or the laws per spot (each rule's own heritable mixture of the five; "Laws"
  view; law shares in the status line). **Shared test base**: one fixed world for everyone (`vivant --essai`).
- **Air and wet soil** (`primordial/air.py`): room per cell, matter pushes matter, eaten soil opens; "Medium" view.
- **A mushroom** (`primordial/champignon.py`, `vivant --champignon`): mycelium, stipe, cap, spores blown from above
  with a normal spread, landing, new colonies, rot into food; `outils/film_champignon.py` films it.

## Walls, space and size

- Pac-Man walls: leave by one face, come back by the opposite one (0.7); bodies cut by them, and walls placed in the voids of the view (1.0.2, 1.0.3)
- Closed walls, direction by direction, live (1.1.0)
- Terrain: shells, plates and masses (0.4, 1.1.0)
- Stacks of 2 to 4 cubes, with the wall between them: open, permeable, sensitive or closed (1.4.0, 1.15.1)
- The giant world: a grid of 4 × 4 cubes (1.16.0)

## Physics added to the world

- Food and heat, exchanges and terrain; other populations (1.1.0)
- Light, plants and fungi, in the large world and in stacks (1.10.0, 1.11.0)
- Gravity, boiling and a paddle motor (1.15.0)
- Heat that leaves the world (1.18.0)
- Fungi that pass food along their body, for Study 8 (1.22.0)

## Seeing

- The Surfaces view; sharp saved pictures at no extra cost (1.0.2)
- The four-pane window: the 3D view and three cuts (1.0.4); cuts in crisp pixels, and what the colour shows (key M) (1.0.6)
- Arrows of the motion on the cuts (key A) and in the 3D view (key T) (1.2.0, 1.8.0)
- The roles view: plant, fungus, both, none (1.11.0)
- Rotations, spirals and the skin of bodies (1.12.0)
- Films in mp4 of the 3D view alone (1.8.0, 1.12.0); pictures on a schedule, for fast and slow worlds (0.9.3, 1.2.0)

## Species, banks and libraries

- Every world saved in a folder of its own: settings, journal every 10 steps, events (0.9.1)
- Species: a rule that carried at least 1 % of its world, named; the library of species, with family trees (key B) (1.0.4)
- The species bank: keep a species, plant it in another world, start a new world from a selection (1.0.5)
- Species shown in shaded pixels (1.0.7)
- The motif bank: what passes through bodies (1.13.0)
- Checkpoints: the exact state of a world, to keep everything and start again from any point (1.9.0)
- Kept worlds and scenarios: the nine physics, then the glider candidates (1.18.0)
- The example bank: a sample of the author's species, read-only, in the live world's bank, with a catalogue of what
  each does alone in a dish (1.22.0)
- Locate a species: in the live world (only it stands out, the cuts follow its densest cell) and in a dish (its plane,
  a ring, only it in 3D); the pipette then takes that species (1.22.0)

## The Petri bench

- Put a body in a dish (key E): substrate, medium, partners left out, followed step by step (1.6.0)
- Temperature in kelvin and degrees; the structure printer; the pipette; compare a body's partners alone, by two, by three (1.7.0)
- The large bench: 48 dishes, a 3D view and a copy for each, and the chambers (1.20.0)
- The bench in double blind, with twelve blind dishes (1.19.0)

## Searches and studies

- The division search and its alarm; couples of bodies (1.2.1 to 1.4.1)
- The glider detector (criterion A1) and the sealed hunt: 0 gliders in 27 worlds (1.17.0)
- The guided search against drift; poles of the motion (1.19.0)
- Automatic situations in series: walls, holes, waves, chaos, Bézier curves, events on the way (1.14.0)
- Witnesses (controls) (1.15.0)
- Studies 3 to 6, written and sealed before they ran; the replication by double-click (1.3.0 to 1.21.0)
- Study 8, fungal transit: a draft, not sealed (1.22.0)

## Speed, memory and safety

- A budget for the 3D picture, and the memory a cube needs checked before it starts (0.9.2)
- The versions of Python and the libraries recorded with every world (1.0, 1.0.1)
- Slow worlds watched at every step (1.2.0)
- A faster step, NumPy only (`vite.py`) (1.5.0)
- Checkpoints sized from measurement: pictures were 85 to 90 % of the space (1.9.0)
- The memory of the last 5 minutes (1.20.0)
- A full disk said clearly (1.18.2)

## Languages and sharing (1.22.0)

- Every interface text by its ID, with its source text in the code; language variants with fallback (`langs/`)
- The first launch: a welcome window for the language and an optional name (kept on the computer, signs the scores)
- English and French as the base, complete for all 985 IDs, the labels of the engine's tables included; the kit's
  texts in German, Spanish, Japanese and Chinese (AI, unchecked); every other language from its speakers
- Open variants for native speakers using Bert Chan's glossary terms; your own variants, public or private
- The project's glossary: its words, its definitions, and Chan's terms in Chinese, Japanese and Korean
- Every window, dialog and menu opens in English (checked offscreen, no error, no French left but names); the
  engine's sentences (divisions, CRISPR) are rebuilt for the screen, word for word the same in French; files keep French
- Ctrl+C on anything: its ID, the world on screen and the details; Ctrl+Shift+C: the ID; Ctrl+V: open a copied world
- The words page and the approval workflow: proposals become commits once approved
- Tools: the catalogue rebuilt from the code, the texts still without an ID listed, the words page rebuilt

## The manual and the launcher (1.22.0)

- `docs/MANUAL_EN.pdf`: the user manual, with every window and every group of settings, remade by
  `outils/captures_manuel.py` and `outils/manuel/build_manual.py`
- The launcher: every line readable at any size, the live world one click away, the seeds of a rerun behind a small
  button (⚙ Seeds…)
- `CITATION.cff` and `.zenodo.json`: how to cite the software, and its Zenodo record
- One file to start, at the top of the kit: `Atelier primordial.cmd` (Windows: Python found or installed, the
  libraries prepared once, the launcher opened without a console) and `atelier-primordial.sh` (macOS, Linux); the
  shortcuts to each window or task in `raccourcis/`; the notes in `docs/`
- The Atelier's icon on every window and in the taskbar; File → Shortcut on the desktop puts it on the desktop
  (Windows, Linux)

## The open kit (1.21.0)

- The launcher in six languages, the window to watch and the game, Study 6 exactly or on your own seeds, the
  miniature check, film frames, the paper's pictures, CSV export, a web page to host yourself
- The seal check (`verifier.py`), which since 1.22.0 also checks the two lines added to the engine

Nothing here is declared alive.
