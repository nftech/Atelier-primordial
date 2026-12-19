# The drawing · Le dessin (dev kit 1.2.3, kit 1.25.8)

*English first, français ensuite.*

Seb's drawing of 19 December 2026: a yellow outline, a purple lattice inside it, a small green piece; beside it the
words lipid vesicle, liposome, polymersome, phospholipids, bacterium. This tool paints that body in 3D as a starting
world, then the engine alone decides what becomes of it. Nothing holds the drawing in place.

- **The shape**: a ball (a vesicle) or a capsule (a rod with round ends, as a bacterium is drawn). The outline is a
  closed shell; the lattice is rods along the three axes; the piece is a small ball in a hole of the lattice.
- **What each part is made of**: one channel of matter each (three different ones by default), and its own rule
  when the rules chosen have several strains.
- **The world is cut for the drawing**: a cube twice the drawing across, and what a step of it costs here when this
  computer has been measured. « See the drawing » shows it before any step; « Cut-open view » hides the front half
  so the inside shows. The colours are the drawing's: yellow, purple, green.
- **Every look**: the bodies, whether a membrane is still there (one channel on the skin, another in the depth),
  the organelles, and how much of the matter is still inside the outline that was drawn.
- **Rules to try**: one set of rules says little. Give a number and the same drawing is run under that many random
  draws of rules, one after the other, then ranked: those that keep a membrane first, then by the matter kept inside.

How to read it: the painted drawing has a membrane and organelles by the kit's own measures at step 0 (it is their
test). The question is how long that lasts under a given physics. A set of rules that keeps it is a lead to look at
closely (longer, larger, at a finer grid, with « Vesicle to dish »), not a finding. First run, 19 December 2026:
under the random draws 1 to 3, 150 steps, the membrane was gone in each and 85 to 96 % of the matter was still
inside the outline; three draws say very little.

Saved in `dessin/` of your data folder: `reglages.json`, `essai_K.csv`, `resultats.csv`, the moments.
Words and thresholds are proposals; nothing here is declared alive.

**FR.** Le dessin de Seb du 19 décembre 2026 : un contour jaune, un treillis violet dedans, une petite pièce verte.
Cet outil le peint en 3D comme point de départ (une boule, ou une capsule comme on dessine une bactérie), chaque
partie dans son canal et, s'il y a plusieurs souches, avec sa règle. Le monde est taillé pour le dessin. Ensuite le
moteur seul décide : rien ne tient le dessin en place. À chaque regard : les corps, s'il reste une membrane, les
organites, la part de la matière restée dans le contour dessiné. **Règles à essayer** : le même dessin sous plusieurs
tirages de règles, classés à la fin (ceux qui gardent une membrane d'abord). Des règles qui gardent le dessin sont
une piste à regarder de près, pas un résultat. Premier essai : sous les tirages 1 à 3, en 150 pas, plus de membrane,
85 à 96 % de la matière encore dans le contour ; trois tirages ne disent presque rien.
