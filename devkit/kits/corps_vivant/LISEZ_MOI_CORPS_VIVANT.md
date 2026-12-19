# Bodies of the live world · Corps du monde vivant (dev kit 1.2.2)

*English first, français ensuite.*

A tool that watches a world already running, without stepping it. Open the live world, then **Watch**: every few
seconds the tool asks the world, between two of its steps, for its bodies (the connected pieces of matter, walls
wrapping) and draws them. For each body it asks whether it is **hollow**: a closed shell with a cavity inside, found
by filling the body's holes and comparing. A hollow body is a candidate **vesicle**: a proposal of a word, not a
finding. The thresholds are proposals too (a body has at least 30 cells; hollow when its cavities add 15 % to it).
A change in the number of bodies or of hollow ones that holds for three looks is marked in purple: a split, a
merger, a vesicle that forms or bursts. « Only the hollow ones » fades the rest of the world.

**Since 1.25.7** it also looks inside the bodies (`primordial/organites.py`; proposals of words and thresholds):
a **membrane** (one channel dominates a body's surface, another its inside), **organelles** (enclosed pieces where
another channel dominates, of 8 cells or more and at most 40 % of their host), and the **turns** of the curves (a rise
that starts to fall, a fall that starts to rise), in purple. It watches a cloud of the Clouds tab as well as the live
world. Under the numbers it says the size the content needs: a cube that holds these bodies with room to move, and what
a step of it costs on this computer once measured (Clouds tab, « Measure this computer »).

Saved in `corps_vivant/` of your data folder: `serie.csv`, `evenements.txt`, the kept moments. It is step 2 of the
guide `devkit/BUILD_ON_TOP.md`, and a first step towards finding cells in large vesicles. Nothing here is declared alive.

**FR.** Un outil qui regarde un monde qui tourne déjà, sans le faire tourner : ses corps, les creux (une coque fermée
avec une cavité : des vésicules ? une proposition de mot, pas une trouvaille), les divisions et les fusions, en violet
quand un changement tient trois regards. Les seuils sont des propositions. C'est l'étape 2 du guide
`devkit/BUILD_ON_TOP.md`. Rien ici n'est déclaré vivant.
