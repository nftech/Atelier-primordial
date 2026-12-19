# Table of meetings · Table des rencontres (dev kit 1.2.3, kit 1.25.7)

*English first, français ensuite.*

What happens when two gliders meet? Conway's Game of Life has its tables of collisions. This tool fills the first
such table for this family of models: **every pair of the gliders you tick, in the four meetings** (head-on, B behind
A, crossing at a right angle, born side by side), one run after the other, and **one word for what came out**.

It builds on the kit *Mirrors and mixes*: each glider is grown alone in its own world, then the two are placed in one
world. One world has one physics: the host's (A's; tick « In the world of each of the two » to run both). The guest
keeps its own rule when the engine allows it, so seeing what it does in the other's world is part of the question.

The words, each with the test a program applies (all of them proposals; the thresholds are at the top of the file):

| Word | Test |
|---|---|
| pass | two bodies, both travel, headings kept within 15°, each one's matter kept within 5 % |
| together | two bodies, something changed and the distance between them stopped changing: they go on as a pair |
| deflected | two bodies, both travel, a heading turned by more than 15° |
| exchange | two bodies, headings kept, a body's matter changed by more than 5 % |
| one stops · both still | two bodies, one or none of them travels |
| one left | one body with less than 75 % of the matter: the other went to haze |
| merged, travels · merged, still | one body with the matter of both |
| new kind | merged, travels, and its size and speed are both off by more than 20 % from both parents |
| split | more bodies than were placed |
| dissolved | no body left |

« Travels »: over the last 200 steps, at least 0.5 cell per 100 steps, and straight.

Click a word to see that meeting again. **Every number the word was decided from is in `table.csv`** (speeds, turns,
matter, the change of distance), so the words can be argued with and the table read again without running anything.
`table.html` is the table as a page. A « new kind » or a « merged, travels » keeps its final world
(`etat_final.npz`). The time the table asks is said before starting; « Time not to pass » stops it there and keeps
what is done.

First table, 19 December 2026 (cube of 48, 300 steps, exploratory): Y015 × Y140 in Y015's world gave together
(head-on), one left (B behind A), deflected (crossing, side by side); the guest turned by about 150 to 170° in the
host's world in three of the four, while Y140 with itself in its own world kept its heading within 20°. One run each:
leads, not results. Before an outcome is called anything, run it again at dt/2 and on a finer grid (Robustness tab).
Nothing here is declared alive.

**FR.** Que se passe-t-il quand deux planeurs se rencontrent ? Chaque paire des planeurs cochés, dans les quatre
rencontres (de face, B derrière A, en croix, nés côte à côte), une course après l'autre, et **un mot** pour ce qui en
sort : se croisent, ensemble, déviés, échange, un s'arrête, immobiles, un seul reste, fusion (voyage ou immobile),
nouvelle sorte, division, dissous. Chaque mot a son test (des propositions, seuils en tête du fichier) et **tous les
nombres sont dans `table.csv`** : on peut discuter les mots et relire la table sans rien relancer. Un monde a une
seule physique : celle de l'hôte (A ; cochez « Dans le monde de chacun des deux » pour les deux). Cliquez un mot pour
revoir la rencontre. Une issue vue une fois est une piste : refaites-la à dt/2 et sur une grille plus fine avant de
lui donner un nom.
