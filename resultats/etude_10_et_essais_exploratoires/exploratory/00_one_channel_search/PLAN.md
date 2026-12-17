# Exploratory: is there a single-channel 3D traveller in Rouxel Lenia+?

Written 2026-12-14, before any world of this search ran. Exploratory, not sealed: it can find a lead or report "none
in N tries"; it cannot prove that none exist.

**Engine.** The kit 1.22.0 engine, unchanged. Single channel = all 9 kernels read channel 0 and push channel 0
(c0 = c1 = 0), matter only in channel 0 (the two other channels start empty and stay empty: matter is conserved per
channel). One rule, mutations off, cube of 32, no walls.

**Worlds.**
- A: 120 random single-channel worlds, drawn with the kit's own `univers3d.draw(rng, channels=1, genomes=1)`,
  generator seed 20261214.
- B (positive control: can this pipeline find travellers at all?): 40 random three-channel worlds, same draw with
  channels=3, genomes=1, generator seed 20261215.
- C: Riliara chlorensis as found (three channels), and the same rule with all kernels rewired to one channel.

**Start.** A smooth random ball of 900 cells (radius about 6) carrying 700 of matter, as Study 9 builds its balls
(Gaussian smoothing 1.5 cells), seeded by the world's number; three-channel balls share the matter equally.

**Measure.** Study 9's tracker: largest piece at step 200, followed by overlap every 20 steps until step 1,000.
Travels = track not lost, at least 50 cells at the end, at least 5 cells from where it stood at step 200 (Study 9's
8 cells over 1,500 steps, scaled to 800), straightness at least 0.5.

**Report.** How many travel in A, in B, and C's two runs, whatever they show.
