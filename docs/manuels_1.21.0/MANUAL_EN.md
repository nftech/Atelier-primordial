# Atelier primordial, open kit 1.21.0: manual

*What every button does, where every file goes, and how to share what you find.* Nothing in the lab is declared alive.

## 1. What you need

- **A computer** with Windows 10 or 11, macOS, or Linux, 64-bit.
- **Python 3.12 or later, 64-bit,** from python.org. On Windows, tick "Add python.exe to PATH" while installing.
- **An internet connection the first time,** to download NumPy and PySide6, about 100 MB. After that the kit works offline.
- **Disk space:** the kit is under 1 MB. A study writes a few megabytes, and a film capture about 800 MB. Memory use has not been measured; a recent laptop is enough for the window.

Do not install SciPy in the kit's Python if you want to reproduce Study 6 exactly. When SciPy is present, the engine uses SciPy's Fourier transform instead of NumPy's, and the last digits of the results change. Study 6 was run with NumPy's.

## 2. Start

- **Windows:** double-click `LANCER.cmd`. The first time, it prepares Python and its libraries in a `.venv` folder beside it, which takes a few minutes.
- **macOS and Linux:** open a terminal in the kit's folder and run `./kit.sh`.

The launcher opens. Every command of the kit is one button.

## 3. The launcher

**Menus**

- **File:** opens the data folder, or chooses another one. Everything the kit writes goes there; by default it is `Documents/Atelier primordial`.
- **Settings:** the look of the pictures, which applies to the window, the pictures you keep and the web pages.
    - **Background:** light, or dark.
    - **Lines between colours:** from none to black.
    - **Colour strength.**
    - **Shading of kept pictures:** finer is slower.
    - A preview shows the result before you save.
- **Language:** English, Français, Deutsch, Español, 日本語 or 中文. Only the interface changes; files and results stay as they are, so everyone can read each other's. The change applies when the window opens again.
- **Help:** this manual, the paper, the Discord, the licence.

**Buttons**

| Button | What it does | Time |
|---|---|---|
| Look and play | Opens the window (section 4). | live |
| Check the kit | Study 6 in miniature, compared with the result recorded when the kit was made. | a few minutes |
| Study 6, exactly | The registered study again: 72 worlds, blind, to the verdict. If stopped, it resumes where it was. | about 2 to 3 hours |
| Study 6 on new seeds | The same study on seeds drawn from your master seed. Exploratory. | about 2 to 3 hours for 2 seeds per physics |
| Film frames | Four worlds filmed: the run, the same instant through every view, the cut plane, the turns. | about 1 hour |
| Pictures of the paper | The capture run of the paper. | a few minutes |
| Web page to host yourself | Turns a film capture into a web page (section 7). | a few minutes |
| Export a study to CSV | Every number of a finished study, for any spreadsheet. | seconds |
| Check a game | Replays a game file and checks its score and fingerprint. | about a minute |

Long tasks show their lines in the panel at the bottom. Only one runs at a time, and **Stop** ends it.

## 4. The window: look and play

**Choose a world** in the list at the top:

- the nine kept physics;
- the worlds of the capture run: the simulated CRISPR, and plants and fungi under light;
- the 18 starts of Study 6, each in three conditions: without CRISPR, with it, and with CRISPR but no insertions.

Every world is rebuilt from its settings and its seed, so everyone sees the same world.

**The mouse**

- **Drag sideways:** turn the world a quarter.
- **Wheel:** slide the cut plane through it.
- **Double-click:** pause or go on. Paused, the picture is drawn more finely.
- **Colours button:** rule, kingdom, CRISPR, or matter.

The line under the picture gives the step, the number of rules present and the **effective number of rules**, exp(−Σ p ln p) where p is each rule's share of the matter. It counts how many rules really share the world, and it is the measure of the paper.

**The game.** Press **Play**. The world starts again at step 0 and runs for 600 steps. You have 30 clicks:

- **Left click on matter:** adds matter in a ball around that cell. Each cell keeps its rule.
- **Right click:** removes all the matter in the ball.
- **+ and −:** the size of the ball, from 1 to 6.

The score is the effective number of rules at step 600. Each game is saved with its clicks and a SHA-256 fingerprint. **Best scores** lists your ten best.

## 5. The research notebook

Everything goes to `<data folder>/carnet`, with times in UTC.

| Button | What it keeps |
|---|---|
| Picture | `image_<time>.png` and its sheet `.json`: world, seed, step, view, what the world holds. |
| Note | `note_<time>.md`: your text, tied to the world and the step. `CARNET.md` lists every note and creature. |
| Keep creature | A folder `creature_<time>/` with `creature.json` (the recipe: settings, seed, exact step, view), `etat.npz` (the matter and the rules as NumPy arrays) and `image.png`, each with its SHA-256. |
| Open | A shared `creature.json`. The world is rebuilt from its recipe and played to its step. On one computer the replay is exact; across computers the last digits can differ. |
| Share | `partage_carnet_<time>.zip`: the whole notebook, with `MANIFEST.json` listing every file, its size and its fingerprint. Post it on the Discord, or send it. |

Games are saved in the same folder: `partie_<time>.json` and `meilleurs_scores.json`.

## 6. Running the studies yourself

1. **Check the kit** first. The same fingerprint means your computer computes as the kit's did. If it differs, the panel shows the numbers to compare.
2. **Study 6, exactly** redraws the same seeds and key as the registered study. The study files `SCEAU.txt` and `RESULTATS_ETUDE_6.md` appear in `<data folder>/etude6_refaite`.
3. **Study 6 on new seeds:** choose a master seed (any whole number but 20261207) and how many seeds per physics. Seeds used by Studies 4, 5 and 6 are never drawn again. The folder `relance6_graine<seed>` says it is exploratory.
4. **Export a study to CSV**, then zip the folder as it is and share it with your master seed, your computer and your Python version.

The registered result of Study 6 is the one in the paper. Replays on new seeds describe; they do not decide.

## 7. Your view online, hosted by you

1. Make a film capture: the **Film frames** button.
2. Press **Web page to host yourself** and choose the capture folder. A folder `site_web_<time>` appears inside it, holding a complete page: `index.html`, `donnees.json` and the pictures, in your look settings.
3. Look at it on your computer: `python -m primordial servir "<that folder>"`, then open http://localhost:8000/ .
4. Put it online with any static host. The folder's `HEBERGER.md` explains GitHub Pages, Netlify, Cloudflare Pages and your own server. No server program, no database, no account. You host it; the author does not.

## 8. The files, for those who want to read them

| File | What it is |
|---|---|
| `images.csv` (film capture) | One line per picture: file, step, view, rules present, effective number, CRISPR cuts, insertions, copies. |
| `fiche.json` | The world's settings, side, seed, steps, kit version. |
| `mesures.json`, `resultats.json` (studies) | The frozen measures, then the tests and the verdict. |
| `partie_*.json` | A game: world settings, size, length, clicks, score, `empreinte` (SHA-256). |
| `creature.json` + `etat.npz` | A creature: its recipe and its state. Arrays are indexed [z, y, x]. |
| `SCEAU_ETUDE_6.txt`, `verifier.py` | The fingerprints Study 6 sealed, and the check that this kit's engine files are those. |
| `EMPREINTES.txt` | The SHA-256 of every file in the kit. |

## 9. If something goes wrong

| What you see | What to do |
|---|---|
| "Python 3.12 or later was not found" | Install Python from python.org, tick "Add python.exe to PATH", start again. |
| "The libraries could not be installed" | Check the connection, delete the `.venv` folder, start again. |
| The check gives another fingerprint | Usually another processor or library. Compare the numbers it prints, and make sure SciPy is not installed. |
| A study stopped half-way | Start it again: it resumes where it was. |

## 10. Licence and credits

The code is under the MIT licence. The paper, images and data are under CC BY 4.0.

Built on Lenia by Bert Wang-Chak Chan, and on Flow-Lenia by Erwan Plantec, Gautier Hamon, Mayalen Etcheverry, Pierre-Yves Oudeyer, Clément Moulin-Frier and Bert Wang-Chak Chan. The code was written with Claude (Anthropic), an AI coding assistant, under rules set by the author.

Paper: [doi:10.5281/zenodo.24926102](https://doi.org/10.5281/zenodo.24926102) · Discord: https://discord.gg/QUNqCvDHzJ
