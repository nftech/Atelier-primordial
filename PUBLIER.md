# Publishing a version · Publier une version

*How a version of the Atelier is made, checked and published, step by step, and who does what (19 December 2026,
1.25.11). Every command runs from the kit's folder. English first, français ensuite.*

## The rules that hold at every step

- **The engine is sealed.** `primordial/univers3d.py` never changes (SHA-256 `286c84e6…cd67`); every tool below
  refuses to go on if it did.
- **A test build is not published.** It goes to Seb; nothing goes to GitHub `main`, the website or Zenodo until Seb
  says, in words, that it works and can go.
- **Nothing is declared alive.** A first run of a kit is a lead, not a result. The words for the gliders stay as
  written: « to our knowledge … may be the first documented gliders that hold under refinement in a 3D
  mass-conserving model of the Flow-Lenia family ».
- Lenia is Bert Chan's; Flow-Lenia is by Plantec et al. No family names, nothing private. Seb posts on social media
  himself.

## A test build

1. Change the code. Write what is new: the newest « New in … » section of `README.md` (English, then French) and a
   section of `LISEZ_MOI.md`. Say « a test build » in that heading.
2. `python outils/version.py 1.25.12 --ecrire` — the version everywhere it is written (code, titles, the testers'
   note renamed, `devkit/kit.json`).
3. `python outils/tests.py` — every test, on every core (about 4 minutes on a 2-core computer).
4. `python outils/devkit_manifeste.py`, then `python outils/empreintes.py` — the dev kit's list and the list of every
   file's SHA-256, written again. Commit.
5. `python outils/tout_en_un.py dist/` — the all-in-one zip (kits from `devkit/kits/tout_en_un.json`).
6. `python outils/avant_publication.py --zip dist/Atelier_primordial_1.25.12.zip` — must end with « ready ».
7. The walk from a fresh unpack: unzip it elsewhere, then `./atelier-primordial.sh parcours` (Windows:
   `raccourcis/VERIFIER_CE_KIT.cmd`). It must end with « The walk went well ».
8. The zip goes to Seb, to test on his computer. **Wait for his words.**

## Publishing it, once Seb says it works

9. `python outils/version.py 1.25.12 --ecrire --publiee` — the Zenodo and citation files too. Take « a test build »
   out of the « New in » heading. Add to `.zenodo.json` « related_identifiers » the previous version's own DOI
   (`isNewVersionOf`) when Zenodo has given it.
10. `python outils/empreintes.py`, commit, `python outils/tests.py`, then the zip again: `python outils/tout_en_un.py dist/`.
11. `python outils/avant_publication.py --publiee --zip dist/Atelier_primordial_1.25.12.zip` — must end with
    « ready to publish ». It prints nothing about the SHA-256: `python outils/notes_de_version.py dist/Atelier_primordial_1.25.12.zip`
    writes the release notes with it.
12. Push `main` to GitHub.
13. The website (branch `gh-pages`): the new zip at the top, the previous one into `archive/`; the news line on the
    main page in each language, the download page (`prerelease.html`), the gliders and tournament pages.
14. **Seb**: on GitHub, « Draft a new release »: the tag `v1.25.12` (with the v, like the others), the title
    « Atelier primordial 1.25.12 », the notes from step 11, and **exactly the zip checked in step 11** (its
    SHA-256 is in the notes; the test zip is not it). Publish.
15. Zenodo archives the release by itself, from `.zenodo.json`, usually within minutes. Check that
    https://doi.org/10.5281/zenodo.25046240 opens the new version. If not after an hour: on zenodo.org, the GitHub
    page under your account says what happened to each release.

---

**FR.** Comment une version est faite, vérifiée et publiée, et qui fait quoi. **Les règles** : le moteur est scellé ;
une version d'essai n'est pas publiée tant que Seb n'a pas dit, en mots, qu'elle marche ; rien n'est déclaré vivant ;
Lenia est de Bert Chan, Flow-Lenia de Plantec et al. ; pas de noms de famille ; Seb publie lui-même sur les réseaux.
**Une version d'essai** : changer le code et écrire ce qui est nouveau (README, LISEZ_MOI) ;
`python outils/version.py X --ecrire` ; `python outils/tests.py` ; `python outils/empreintes.py` puis commit ;
`python outils/tout_en_un.py dist/` ; `python outils/avant_publication.py --zip …` (« ready ») ; le parcours depuis
une copie fraîche ; le zip va à Seb. **La publier, une fois que Seb a dit oui** : `version.py X --ecrire --publiee`,
retirer « version d'essai » du titre, empreintes, commit, tests, le zip de nouveau, `avant_publication.py --publiee
--zip …` (« ready to publish »), `notes_de_version.py` ; pousser `main` ; le site (le nouveau zip, l'ancien dans
`archive/`, les pages) ; **Seb** crée la version GitHub (étiquette `vX`, le zip vérifié et pas celui d'essai, les
notes) ; Zenodo l'archive tout seul : vérifier que le DOI « toutes versions » ouvre la nouvelle.
