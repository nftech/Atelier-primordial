# Atelier primordial — the Mirrors kit / le kit Miroirs

*Made with the dev kit's kit maker (devkit/make_kit.py) from devkit/kits/miroirs/. The kit is Atelier primordial,
with one tool added: Mirrors, the second tab.*

**English.** A glider and its exact mirror image, sent at each other. The engine treats a world and its reflection
alike (its kernels have no left or right), so the two stay each other's reflection to the last digit: where they meet,
each behaves as if it met a perfect mirror wall. Shift one sideways for a glancing meeting; put a slab of matter in
the mirror for both to cross. The cube's faces join, so they meet again across them.

1. Choose a glider (the catalogue, or a lead), the size of the world, the gap at the start.
2. Leave the shift at 0 for a perfect mirror, or shift the reflection by a few cells.
3. Optional: a slab of matter in the mirror plane (its thickness, its matter a cell).
4. Start. The glider first runs alone 300 steps to find its heading; the mirror is set across it.

**Mixing two different gliders (1.25.4).** « It meets »: choose another glider B instead of the reflection. Each body
first grows alone for 300 steps in its own world, then is picked up whole and put in one world. A world has one
physics: choose whose (« In the world of »). The other is the guest: it keeps its own rule (its weights) but lives
under the host's kernels and laws, so it is not at home; what it does there is the comparison. Meetings: head-on,
B behind A, crossing at a right angle, born side by side. Green: matter under the host's rule; orange: under the
guest's. The curves follow each share; purple marks a change in the number of bodies that holds for 30 steps, the
guest's rule passing half the matter, or running out. Your own mined worlds that travel are in both lists.
Run the pair both ways (in A's world, then in B's) before saying anything about it.

How to see it:
- the 3D view follows the two bodies and frames them; the mirror is the yellow plane. Drag to turn it, the wheel to
  come closer, a double click to frame again. The colours (channels, energy, rotation, movement) can be changed while
  it runs;
- the three flat views show the whole cube seen through, from above, the front and the side: the yellow line is the
  mirror, the blue frame the part the 3D view shows;
- the curves: the bodies, the largest, how far the world is from its own reflection (0 for a perfect mirror, as long as
  nothing breaks it), the matter (it stays the same). A purple line where the number of bodies changes (they meet,
  merge, split), and the strip's chip turns purple;
- a small picture is kept every 50 steps: the slider goes back to one, « Live » comes back to now, and « Look at a
  past run… » opens an earlier run again. « Picture » saves what is shown.
Saved in your data folder, under miroirs/: the start, the settings, the series, the moments, what happened
(evenements.txt), the video if asked (its size: Discord, Nitro, HD or 4K). Exploratory: nothing here is a result, and nothing is declared alive.

**Français.** Un planeur et son image exacte dans un miroir, lancés l’un vers l’autre. Le moteur traite un monde et
son reflet de la même façon : les deux restent le reflet l’un de l’autre au dernier chiffre près, et à la rencontre
chacun se comporte comme devant un mur-miroir parfait. Décalez le reflet pour une rencontre en biais ; mettez une
couche de matière dans le miroir pour que les deux la traversent. Les faces du cube se rejoignent : ils se
rencontrent encore de l’autre côté. La vue 3D suit les deux corps et les cadre (glisser pour tourner, molette pour
s’approcher, double clic pour recadrer) ; les trois vues plates montrent tout le cube vu à travers, le miroir en
jaune ; les courbes marquent en violet le moment où le nombre de corps change ; une petite image est gardée tous les
50 pas, et le curseur y revient, même après la course. Exploratoire : rien ici n’est un résultat, et rien n’est déclaré vivant.

Lenia: Bert Chan. Flow-Lenia: Plantec et al. Rouxel Lenia+ is a model of the Flow-Lenia family.
