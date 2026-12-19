# Scale ladder · Échelle des tailles (dev kit 1.2.3, kit 1.25.8)

*English first, français ensuite.*

There is a point where we need to scale up, to find organelles and the places where a curve turns. This tool runs
**the same recipe at several sizes** and says where something changes.

- **The recipe** is a cloud of the Clouds tab: the rules (a random draw of several strains, or a glider's world), the
  matter per cell, the grain, a seed. They are the same at every rung, so each cell starts in the same conditions:
  only the room changes.
- **The rungs** are the sides you give: `32 48 64 96`, and `128 192` on a bigger machine. Before starting, the time
  each rung asks is said, from the measure of this computer when it has been made (Clouds tab, « Measure this
  computer »), and « Time not to pass » drops the rungs that would pass it. The ladder is sized for your computer.
- **At equal volume** (on by default): one world of 96 has the volume of 27 worlds of 32. A small rung is run as
  several worlds, each from its own seed, so every rung looks at about as many cells as the largest. What the large
  world has and the small ones together do not is then an effect of size, not of having looked at more cells.
- **Every look** (25 steps by default) counts the bodies, the hollow ones, those with a membrane, the organelles and
  the largest body, and marks the turns of each curve in time.

At the end, a line per rung and what the ladder says. Two guards keep it honest. **The starting cloud is the
control**: the measure calls « organelle » an enclosed piece where another channel dominates, and plain smoothed noise
has some, so the count at step 0 is shown beside the count at the end. And a **change of scale** is said only when a
number per cell moves by half or more between two rungs and by more than twice what counting so few things allows:
6 against 8 is not a change.

Saved in `echelle/` of your data folder: `reglages.json`, a csv per world, `echelle.csv`, `tournants.txt`, moments.
Words and thresholds are proposals; nothing here is declared alive.

**FR.** La même recette (un nuage de l'onglet Nuages : règles, matière par case, grain, graine) dans des cubes de
plus en plus grands : `32 48 64 96`, et `128 192` sur une plus grosse machine. Le temps de chaque échelon est dit
avant de lancer (mesuré sur cet ordinateur si la mesure a été faite) et « Temps à ne pas dépasser » écarte ceux qui
dépasseraient. **À volume égal** : plusieurs petits mondes valent un grand (27 cubes de 32 font un cube de 96) ; ce
que le grand a de plus est alors un effet de la taille. À chaque regard : corps, creux, membranes, organites, le plus
grand corps, et les tournants des courbes. Deux garde-fous : **le nuage de départ est le témoin** (la mesure voit des
« organites » dans du simple bruit : le compte au pas 0 est montré à côté du compte final), et un **changement
d'échelle** n'est dit que s'il dépasse deux fois le bruit de comptage. Les mots et les seuils sont des propositions.
