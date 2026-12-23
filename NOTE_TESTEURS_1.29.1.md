# Atelier primordial 1.29.1 — for testers / pour les testeurs

**1.29.1, 23 December 2026, published / publiée.** New: save the live world or a Petri dish as a `.atelier` file (« ● Record a world that runs » in the tab **Player**, or the menu of its chip), then open it in the Player or on the website. Tell us whether the 3D views are smooth on your graphics card, and send a screenshot if one is black. / Nouveau : enregistrez le monde vivant ou une boîte de Petri en `.atelier` (« ● Enregistrer un monde qui tourne » dans l’onglet **Lecteur**, ou le menu de sa pastille), puis ouvrez-le dans le Lecteur ou sur le site. Dites-nous si les vues 3D sont fluides sur votre carte graphique, et envoyez une capture si l’une est noire.

*English first, français ensuite. 1.26.0, 20 December 2026, published (cite it with the DOI of all versions, doi:10.5281/zenodo.25046240). New in 1.26.0: **your profile is kept** from one version to the next (settings outside the kit's folder, taken over from your last kit the first time; the tab Profile, with export and import); a kit **Music** to listen to a body vibrate (each matter a voice, loud when its shape changes; `musique.wav` kept); the questline (chapters that open one after the other) and achievements; the manuals redone; the dev kit 1.3. New in 1.25.12: the tab Quests (the kits one by one, with a random draw, a log and XP); every view has ⏸ Pause / ▶ Resume, a speed and ▶ Replay; the body measures work without scipy; the pipette can put a sample in a new dish. New in 1.25.11: `PUBLIER.md` and the release tools in `outils/`; a kit asked from the Gliders tab takes a lead or one of your mined worlds too. Nothing opens in a window of its own any more: it comes onto the desk; the + says where (the whole desk, beside at half, beside small). A crash is fixed: clicking quickly through the gliders while the live world ran could make the Atelier quit. New: the tab **Kits** (the second tab) lists every kit by what it plugs into (a glider, a world that runs, a recipe, another kit's run) with its rules; in the Gliders tab, « Ask a kit… » opens a kit with the chosen glider in it; the menu of a running world's chip (at the top) lists the kits that plug into it; a finished kit run offers « Confirm this lead ». Nineteen kits, fifteen of them new since 1.25.7: Vesicle to dish, Scale ladder, The drawing, Table of meetings, Blend to a ball, Birth clock, Guest alone, Noise baseline, Heartbeat, Steer the birth, Wound and heal, Mass limits, Family tree, Gas of gliders, Confirm this lead. Each has its note in `devkit/kits/<name>/`. Their words and thresholds are proposals. The manual (`docs/MANUAL_EN.pdf`, `docs/MANUEL_FR.pdf`) is redone on 1.29.1. One file to start: `Atelier primordial.cmd` on Windows, `./atelier-primordial.sh` elsewhere.*

**First, the walk.** Before anything else, let the kit check itself on your computer: double-click
`raccourcis/VERIFIER_CE_KIT.cmd` (Windows) or run `./atelier-primordial.sh parcours` (macOS, Linux). It opens every tool in turn with a
temporary data folder (nothing of yours is touched), then runs the window's own checks; a few minutes. It ends with
« The walk went well » or the list of what failed. Either way the text is in `parcours_dernier.txt`: if something
failed, send it to us and you have already helped. / **D'abord, le parcours** : double-cliquez
`raccourcis/VERIFIER_CE_KIT.cmd` (Windows) ou lancez `./atelier-primordial.sh parcours` ; le kit vérifie sa fenêtre outil par outil, sans toucher à vos données, et
garde le texte dans `parcours_dernier.txt`. Si quelque chose échoue, envoyez-le-nous.

**An invitation to bigger machines.** This version was made on a small computer. Long runs, many dishes at once
and 4K films want more cores and memory than it has: if you have a strong rig, this is for you to push. It should
work; tell us how far it goes (the cores setting, a 4K film of the day's best, several miners at once).

## What to try

1. Unzip, then open `Atelier primordial.cmd` (Windows) or `./atelier-primordial.sh` (macOS, Linux). The first start
   installs what Python needs.
2. The window opens with four tabs: **Gliders**, **Classic launcher**, **Petri dish**, **Live world**. Everything that is running is listed
   at the top, with a pause button for each.
3. **+** (top right) opens any other tool: Studies, Films, Researchers' models, Library, Situations, Voxel workshop,
   Watch and play, the classic launcher. **⧉** pulls a tab out into its own window; closing that window puts it back.
4. **Settings**: drawing on the graphics card or the processor, cores per simulation, the tools open at start, and
   what a trial keeps (Light, Normal, Full).
5. **Gliders → Mine**: choose a universe (1 to 100) and let it run. When a body travels, open it in open space, or
   send it to the tournament.
6. **Films**: check one glider (or press "The day's best"), choose Discord, HD or 4K, press Film. The MP4 lands in
   `<your data folder>/films/`.
7. **Studies**: a miniature trial of Study 9 or 10 takes a few minutes.
8. **Clouds** (for big machines): a huge cube filled with a diffuse cloud of matter. The tab gives the memory and the
   time before you start; try the biggest side your computer holds and tell us what condenses.

## What to tell us

On Discord (https://discord.gg/6xhWtqsrdd) or as a GitHub issue: your system, what you clicked, what you expected,
what happened, and a screenshot if something looks wrong. A film that is too big for Discord, a tab that does not come
back, a pause that does not pause: all of it helps.

## What this is not

It can still change. The engine (`primordial/univers3d.py`) is the sealed one,
unchanged since 1.22.0. The version to cite is this one, 1.29.1, with the DOI of all versions (doi:10.5281/zenodo.25046240); to reproduce the paper and Studies 6 to 10 exactly, use 1.22.0 (doi:10.5281/zenodo.25046241). A world mined or filmed on
your computer is a preview: the lab's daily check is the one that counts. Nothing here is declared alive.

Lenia is Bert Chan's work; Flow-Lenia is Plantec et al.'s. Rouxel Lenia+ is a model of the Flow-Lenia family.

---

**Une invitation aux grosses machines.** Cette version a été faite sur un petit ordinateur. Les longues séries,
plusieurs boîtes à la fois et les films en 4K demandent plus de cœurs et de mémoire : si vous avez une machine
puissante, c'est pour vous. Ça devrait marcher ; dites-nous jusqu'où ça va.

## Quoi essayer

1. Dézippez, puis ouvrez `Atelier primordial.cmd` (Windows) ou `./atelier-primordial.sh` (macOS, Linux). Le premier
   lancement installe ce qu'il faut à Python.
2. La fenêtre s'ouvre sur quatre onglets : **Planeurs**, **Lanceur classique**, **Boîte de Petri**, **Monde vivant**. Tout ce qui tourne est
   en haut, avec un bouton pause pour chacun.
3. **+** (en haut à droite) ouvre les autres outils : Études, Films, Modèles des chercheurs, Bibliothèque, Situations,
   Atelier des voxels, Regarder et jouer, le lanceur classique. **⧉** sort un onglet dans sa propre fenêtre ; fermer
   cette fenêtre le remet en place.
4. **Réglages** : dessin sur la carte graphique ou le processeur, cœurs par simulation, outils ouverts au départ, et ce
   qu'un essai garde (Léger, Normal, Complet).
5. **Planeurs → Miner** : choisissez un univers (1 à 100) et laissez tourner. Quand un corps voyage, ouvrez-le en
   espace ouvert, ou envoyez-le au tournoi.
6. **Films** : cochez un planeur (ou « Les meilleurs du jour »), choisissez Discord, HD ou 4K, puis Filmer. Le MP4 va
   dans `<votre dossier de données>/films/`.
7. **Études** : un essai en miniature de l'étude 9 ou 10 prend quelques minutes.
8. **Nuages** (pour les grosses machines) : un cube immense rempli d'un nuage diffus de matière. L'onglet dit la mémoire
   et le temps avant de lancer ; essayez le plus grand côté que votre ordinateur tient.

## Quoi nous dire

Sur Discord (https://discord.gg/6xhWtqsrdd) ou dans un ticket GitHub : votre système, ce que vous avez cliqué, ce que
vous attendiez, ce qui s'est passé, et une capture si quelque chose cloche.

## Ce que ce n'est pas

Elle peut encore changer. Le moteur est celui qui est scellé, inchangé depuis
1.22.0 ; la version à citer est celle-ci, 1.29.1, avec le DOI de toutes les versions (doi:10.5281/zenodo.25046240) ; pour refaire l’article et les études 6 à 10, prenez 1.22.0. Un monde miné ou filmé sur votre ordinateur est un aperçu : seule la
vérification quotidienne du labo compte. Rien ici n'est déclaré vivant.
