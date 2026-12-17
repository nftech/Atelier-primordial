# Rouxel Lenia+ · Study 10 opened, and the exploratory runs after it

**Data, seeds, method and videos.** Sébastien Rouxel, independent researcher (ORCID 0009-0001-4877-6225). Archived 17 December 2026.

This archive holds everything behind the glider page of the website (https://nftech.github.io/Atelier-primordial/gliders.html) and every exploratory run made after Study 10, from 14 to 17 December 2026:

- the settings and seed of every world,
- the scripts exactly as they were run,
- the raw results,
- the arrays the videos were drawn from,
- and the videos.

It holds data and method only. Interpretation is left to later publications.

## Status

**Study 10** was pre-registered (DOI 10.5281/zenodo.25197973). Its key is opened here.
- `study10/sealed/cle.json` matches the SHA-256 sealed before the first world ran (`study10/SCEAU.txt`, 14 Dec 2026 16:03:59).
- `study10/mesures.json` matches the SHA-256 frozen before the key was opened (`study10/SCEAU_MESURES.txt`, 15 Dec 2026 01:51:28).
- The kit files used match the sealed hashes too.

**Everything in `exploratory/` is exploratory**: unplanned, mostly one run per condition, not sealed.

## Model and engine

- **Model:** Rouxel Lenia+, a 3D mass-conserving model of the Flow-Lenia family. It builds on Lenia (Bert Wang-Chak Chan) and Flow-Lenia (Erwan Plantec et al.).
- **Engine:** Atelier primordial kit 1.22.0 (DOI 10.5281/zenodo.25046241; GitHub `nftech/Atelier-primordial`, tag `v1.22.0`). It is unchanged in every run here.

| File | SHA-256 |
|---|---|
| primordial/univers3d.py | 286c84e6f444d9f42d0dd2628f9b40ebafc67df948b32caf10704f0a6475cd67 |
| primordial/bases.py | b5270a978e473d000736f4a82c63b25fcf6c844a4a715e1de2edb10f05a6da91 |
| primordial/corps.py | 0e4fff77c64eef52bf4c780b889c539daab94062a0101a4e835f886e33433746 |
| primordial/vite.py | 5c96347e9125a4c358beebccec049f590e3503cd8e1babb1b82eef287dec06be |

Software: Python 3.13.18, NumPy 2.5.5, SciPy 1.18.1. OpenCV, Pillow, Matplotlib and ffmpeg were used for pictures and videos only.

## What is where

| Path | What it holds |
|---|---|
| `study10/sealed/cle.json` | The opened key: settings (`reglages`), seed (`graine`), arm (`bras`) and number of channels (`voies`) of all 286 worlds. Arms: 160 one-channel, 80 three-channel, 20 + 10 Riliara, 8 + 8 A001/A016. Study-wide settings are under `reglages` at the top. |
| `study10/mesures.json`, `resultats.json`, `codes.txt` | The measures of every world, the results and catalogue, and the world codes. |
| `study10/runs/<code>/serie.npz` | Per world: `lignes`, one row every 20 steps (t, x, y, z, cells, pieces). |
| `study10/kit_files_as_sealed/` | `etude10.py`, `etude10_donnees.npz`, `preparer_etude10.py`, `PROTOCOLE_RECHERCHE_10.md`, as sealed. |
| `gliders/gliders_with_seeds.json` | 15 travellers: the 14 of the glider page, plus Y027 (found 17 Dec in the two-channel batch). For each: settings, seed, start, and the numbers shown on the page. |
| `gliders/website_gliders_folder/` | The glider page's videos, posters and `gliders.json`, byte for byte as on the website. |
| `gliders/build_glider_page.py` | The script that built the page. |
| `exploratory/00` to `11` | One folder per experiment, described below. |
| `DATA_TABLES.md` | The numbers of experiments 08 to 11 as tables. |
| `rebuild_layout.py` | Rebuilds the folder layout the scripts expect (see "Running the scripts again"). |
| `MANIFEST.sha256` | SHA-256 of every file. |

## The experiments

Every run starts from the Study 10 settings and seed of its world, and the Study 10 starting ball (`etude10.synthetic_body` + `etude10.ball`: 900 cells, 700 units of matter), unless stated otherwise. Time step 0.2, cube of 32, faces joined, no walls.

**00 · One-channel search** (14 Dec, before Study 10). Random single-channel worlds and rewired variants. A001 and A016 come from here; both are arms of Study 10.
- `PLAN.md` was written before the runs.
- Code: `search.py`. Results: `results.jsonl` (162 runs).
- Longer and larger runs: `long.*`, `big.*`.
- Time-step and grid checks on A016: `check/`.

**01 · Catalogue replays and checks** (15 Dec, after opening).
- Each Study 10 traveller was replayed from its seed. Then the same start was run with the time step halved, and on a grid 1.5 times finer with kernels 1.5 times wider, over the same physical time: `checks/robust.py`, `robust.jsonl`, `robust_table.json`.
- Checks on Riliara and A016: `checks/check_*.py`, `*.jsonl`. These need `00` for `search.py`.
- Final states: `end_states/`.
- Capture scripts (`scripts/`) and the 14 catalogue videos (`clips/`).

**02 · Cube of 64.** Each traveller from the same ball and seed in a cube of 64 instead of 32, for 3,000 steps.
- Code: `big.py`. Results: `big.jsonl`.
- Tracks for Y015 and Y048: `big_*.npy`.

**03 · Refinement, time step and grid** (16 Dec). Ten travellers, three runs each over the same physical time:
- reference;
- time step 0.1;
- grid of 48 with kernels 1.5 times wider.

`out/<code>_<mode>/info.json` holds two flicker measures: matter moving per step, and the two-step ratio. `window.npz` records every step over 40 reference steps. Code: `cmp.py`, `compose.py`, `runqueue.py`. Three-panel videos: `clips/`.

**04 · Grain** (16 Dec, paused, partial). Grid and kernels scaled together, time step 0.2, steps × scale².
- Scales 0.75 and 1.0 for 11 travellers, 1.25 for two.
- Tracks: `rows/`. Code: `grain.py`. Results: `grain.jsonl`.

**05 · Start sensitivity** (Y015). The base run is stepped beside copies nudged by one part in a million and one part in a billion, for 1,200 steps.
- Code: `nudge.py`. Results: `nudge_Y015.json`.

**06 · Open box** (16 Dec), the first open-space version.
- The engine runs in a box of 48. After each step the box is re-centred on the body by whole cells, which is exact on a wrapped grid. Matter in the outer 2 cells is removed and counted.
- 3,000 steps for Y015, Y234, Y263 and Y048.
- Y015 was also run in a uniform blue medium of 0.0071 (tag `m`).
- Code: `openbox.py`, renderers `persp.py` / `persp2.py`. Results: `openbox.jsonl`.
- Arrays: `data/` (`box_*` tracks every step, `vox_*` voxels every 20 steps). Videos: `clips/`.

**07 · Open space module** (17 Dec).
- `open_space.py` version 2 adds medium maps and box growth; version 1 is kept as `open_space_v1.py`.
- Checks: `test_v2.py`. Description and validation: `OPEN_SPACE.md`.

**08 · Channel removal** (17 Dec). Nine travellers in open space, box 48.
- 600 steps from the Study 10 ball, then 1,400 steps with nothing removed or one channel emptied at step 600: 36 branches.
- Code: `knockout.py`. Results: `knockout.jsonl`.
- `data/ko_<code>_<branch>.npz`: path and voxels every 20 steps.
- `data/settled_<code>.npz` + `_state.json`: the step-600 states.
- Video: `clips/`.

**09 · Baths** (17 Dec).
- A uniform bath of one channel, with no body, in a wrapped box of 24. Densities 0.01 to 0.2, noise of 1 part in 1,000, 400 steps.
- Code: `bath_test.py`. Results: `bath.jsonl`.
- The red band of experiment 10 was also run without any body, in boxes of 48 and 60, for 200 steps: `band_alone.py`, `data/`, image.

**10 · Medium maps** (17 Dec). Y015 and Y263 from their step-600 states (08), 1,400 steps, in open space version 2. Conditions:
- **band:** one channel at 0.02, 12 to 28 cells ahead, across the path;
- **slope:** one channel rising sideways from 0 to 0.04 over 40 cells, flat beyond;
- for Y015 only, blue slopes rising the other way and the third way.

A run stops if the body outgrows the box.
- Code: `medium_runs.py`. Results: `medium.jsonl`. Arrays: `data/med_*.npz`.
- `medium_superseded.jsonl` holds a first Y015 green-slope run made before the stop rule existed.
- The videos were re-rendered on 17 Dec with the blur matched to each cell's distance from the camera. `clips/dots_were_the_grid_of_cells.jpg` shows the earlier render artefact.

**11 · Two channels** (17 Dec). The 80 three-channel worlds of Study 10, with the same physics, ball seed, cube, 3,000 steps and travel rule. One channel of the ball was emptied (chosen at random per world, seed 20261217) and its matter shared by the other two.
- Code: `twoch.py`. Results: `twoch.jsonl`.
- Y027 was run again in open space: `new_glider_run.py`, `new_glider.jsonl`, `data/`, `clips/`.

## Running the scripts again

The scripts read absolute paths:
- `/tmp/kitfull`: the kit plus the Study 10 files;
- `/tmp/e10open/res`: Study 10, opened;
- `/home/claude/<folder>`: the runs.

`rebuild_layout.py` copies this archive into that layout under a folder you choose. It gives you copies of the scripts whose paths point inside that folder, and leaves the archived originals unchanged. It first checks that your kit's engine matches the sealed hashes.

```
git clone https://github.com/nftech/Atelier-primordial && cd Atelier-primordial && git checkout v1.22.0 && cd ..
python rebuild_layout.py Atelier-primordial ROOT
cd ROOT/home/claude/openspace
python twoch.py 0 1            # experiment 11, all 80 worlds
python knockout.py             # experiment 08 (rebuilds the step-600 states, needed by 10)
python medium_runs.py          # experiment 10
python bath_test.py Y015 Y263  # experiment 09
```

Each script's first lines say how to call it. Check performed on this archive: the layout was rebuilt from this archive and the tagged kit alone, and world Y027 of experiment 11 was replayed.

Result: identical to the archived line in `twoch.jsonl` (24.3 cells, straightness 0.997, 788 cells; 0.47 cells with three channels). With other versions of Python, NumPy or SciPy, numbers may differ in the last digits.

## Not included

- The frame sequences (jpg) the videos were assembled from. The videos themselves are included.
- The step-600 states as Python pickles. They are kept as `.npz` + `.json`; `knockout.py` rebuilds the pickles it needs.
- Tracks of the cube-of-64 runs other than Y015 and Y048. Their summary lines are in `big.jsonl`.

## Licences

Text, data, images and videos: CC BY 4.0. Code: MIT.

## Related records

- Paper: 10.5281/zenodo.24926102
- Kit 1.22.0: 10.5281/zenodo.25046241
- Study 9 pre-registration: 10.5281/zenodo.25151557
- Study 9 results: 10.5281/zenodo.25181084
- Study 10 pre-registration: 10.5281/zenodo.25197973
