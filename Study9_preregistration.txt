# Study 9: bodies that move on their own in 3D, and two behaviours seen in the pre-study

Sébastien Rouxel · written on 13 December 2026, before any world of this study was run.
Sealed privately: the fingerprints of this text, the script `etude9.py`, the data file `etude9_donnees.npz`, the
script that built it, the engine and the key are written in `SCEAU.txt` before the first world. The worlds run on
the owner's computer. Nothing here is declared alive.

## Why this study (the pre-study)

On 13 December 2026, an exploration of the owner's saved worlds (2 December 2026) found the behaviours below. An
exploration finds things; it proves nothing. This study tests them on **new** bodies, new seeds or new worlds.
No world of the pre-study is reused as evidence.

- **Helus violacula** (world Sphères, rule 3): alone, in a world with no walls (opposite faces wrap around) and no
  mutations, its saved body moved 14.3 cells in 1,600 steps, almost in a straight line (straightness 0.88). Rotated or
  mirrored, its direction followed; with 1 % noise it did the same. Another body of the same rule did not move.
- **Zelaix violacifera** (world Hasard 891851100, rule 1060), found by screening 97 species the same way: a body of
  156 cells moved 8 cells in its first 300 steps and 19.8 cells in 1,600.
- **Pulses**: the world Hasard 889083785, restarted from its final state with mutations off and the other green
  rules removed, showed repeated dips in the matter of Feniix chlorella (12 in 2,000 steps). With every rule present,
  none were seen.
- **Directional evolution**: in that same world, the rules left at the end were further from their founder than
  unbiased mutation predicts. But that was one world, with lineages sharing ancestors.

What did not hold in the pre-study, and is not tested: other "travellers" needed walls (Riliara chloroides,
Ostaodon indigans) or moved thanks to mutants born during the test.

Context: moving bodies are known in 3D Lenia (Chan, 2020, found with GPU search after earlier attempts failed).
We found no published report of bodies moving on their own in mass-conserving 3D worlds like this one (the
Flow-Lenia family; Plantec et al., 2025).

## The engine and the data

- The Atelier primordial kit 1.22.0 (doi:10.5281/zenodo.25046241), engine files unchanged (checked by `verifier.py`;
  their fingerprints are written again in this study's seal).
- `etude9_donnees.npz` holds everything the study takes from the saved worlds: each world's physics, every rule's
  numbers (P and Q), the two pre-study bodies, the final state of world Hasard 889083785 and its start settings.
  It was built by `preparer_etude9.py`, which only reads the saved worlds.

## Questions

**H1 (main).** Do new bodies of Helus violacula travel on their own more often than new bodies of the other rules
of its world?
**H2 (main).** The same question for Zelaix violacifera.
**H3.** Do the pulses between Feniix chlorella and the blue group come back with new seeds, and are they more frequent
than with every rule present?
**H4.** In new worlds of the same physics, is the most abundant rule further from its founder than unbiased mutation
alone predicts?

## Worlds and measures

**Movement worlds (H1, H2).** A cube of 40, no walls, mutations off, the physics of the species' own world, one rule.
- *A new body*: a ball with as many cells as the pre-study body (954 for Helus, radius 6.1; 156 for Zelaix,
  radius 3.3), filled with smoothed random matter drawn from its own seed (Gaussian smoothing, width 1.5 cells),
  carrying the same matter in each of the 3 channels as the pre-study body (713.9 and 140.6 in all), placed at the
  centre. It settles for 200 steps; it is measured from step 200 to step 1,700.
- *The tracked piece*: at step 200, the largest piece (connected cells with matter above the kit's body threshold,
  0.1). Then every 20 steps, the piece that overlaps the previous one most. Its position is the centre of its matter,
  followed across the edges. If no piece overlaps, the track is lost.
- *Distance*: from the position at step 200 to the position at step 1,700. *Path*: the sum of the 75 moves between
  positions 20 steps apart. *Straightness*: distance divided by path.
- *Travels*: the track is not lost, the piece still has at least 50 cells at step 1,700, its distance is at least
  **8 cells**, and its straightness is at least **0.5**. These thresholds are above what a body that did not travel
  did in the pre-study (Feniix viridans: about 5 cells, straightness 0.25).

**Pulse worlds (H3).** The final state of world Hasard 889083785 (cube of 32), mutations off, 1,200 steps. Two arms:
*without the other greens* (the matter of the 9 other green rules removed, as in the pre-study) and *everyone*.
- *A pulse*: a dip in Feniix chlorella's total matter, sampled every 5 steps, at least **40** deep (topographic
  prominence: the dip measured against the lower of the two highest points on either side before the curve goes
  lower again).

**Evolution worlds (H4).** The start settings of world Hasard 889083785 (same physics, same four founders, its
mutation rate), a new seed, cube of 32, 5,000 steps.
- At the last step: the rule carrying the most matter, and its line of parents back to its founder. *k* = the number
  of mutations on that line. *D²* = the sum of the squared differences between its 18 numbers (P and Q) and its
  founder's.
- The engine's mutation is unbiased: each mutation adds a Gaussian nudge of σ = 0.15 to each number, with no limit
  (read in `univers3d.py`). By chance alone, D²/σ² follows a chi-square law with 18·k degrees of freedom. The test
  asks whether D² is larger than that. *Further than chance*: D²/σ² above 18·k (its expected value). If the founder
  itself carries the most matter (k = 0), the world counts as p = 1 and not further.

## Plan

| Test | Worlds |
|---|---|
| H1 | Helus violacula: 20 new bodies. Controls: 5 of the 6 other rules present at the end of its world, drawn by the plan, 10 new bodies each. Secondary: the pre-study body itself, 20 times (below). 90 worlds |
| H2 | Zelaix violacifera: the same. Its parent (rule 894, Zelaix violacescens II) is always one of the 5 controls; the 4 others are drawn from the 31 other rules present at the end. 90 worlds |
| H3 | 10 new seeds without the other greens, 10 new seeds with everyone. 20 worlds |
| H4 | 8 new worlds. 8 worlds |

**208 worlds**, about 6 to 8 hours on an ordinary computer. If the run stops, starting it again resumes it.

**Secondary (reported, decides nothing).** For each species, its pre-study body itself, 20 times: in one of the 48
orientations of the cube, with 2 % random noise on every cell (matter kept), measured exactly like the new bodies.
This asks whether the body seen in the pre-study travels again, not whether the species makes travellers.

- The controls are drawn by the plan from master seed 20261213, so anyone can check them: rules 5, 0, 6, 1, 2 for
  H1; rules 894, 1001, 1045, 708, 1008 for H2.
- Seeds come from master seed 20261213. The plan refuses any seed used in the pre-study (1, 2, 3, 5, 7, 11, 23) and
  the seeds of the saved worlds.
- No world is excluded, except one that crashes: it is reported and removed from its test.

## Blind

- Each world gets a code (Z000 to Z207). The key linking codes to tests, rules and arms is drawn with a secret random
  number, sealed in `sealed/cle.json`, and cannot be rebuilt from the script. The worlds run in code order (a random
  order). The console prints only "World k of 208".
- The measures are computed from the runs alone, without the key, frozen in `mesures.json`, and their fingerprint is
  written in `SCEAU_MESURES.txt` **before** the key is opened. Then both seals are checked, the key is opened, and the
  script runs the tests and prints the verdict. No human step between the measures and the key.

## Decision rules (written before any world)

- **H1, H2**: one-sided Fisher exact test: is the share of new bodies that travel higher for the species than for its
  controls pooled? Reported too, for every rule: how many travel, median distance, median straightness.
- **H3**: one-sided exact permutation test on the mean number of pulses, *without the other greens* versus
  *everyone*. Yes requires both: corrected p below 0.05, **and** at least 7 of the 10 seeds without the other greens
  showing at least 3 pulses.
- **H4**: one chi-square p per world, combined by Fisher's method (−2 Σ ln p, chi-square with 16 degrees of freedom).
  Yes requires both: corrected p below 0.05, **and** at least 5 of the 8 worlds further than chance.
- The four p-values are corrected together (Holm), threshold 0.05. H1 and H2 are the main questions; H3 and H4 are
  secondary and will be presented as such.
- Every test is written out in the script (NumPy and the standard library, no SciPy), and each was checked against
  SciPy before sealing.
- No measure, threshold or test is changed after the seal. Any analysis not listed here is exploratory, and will be
  called that.
- Whatever the result, everything is published: the numbers, the failures, and this protocol as sealed.

## What each answer would mean, written in advance

- **H1 or H2 yes**: this species makes bodies that travel on their own in these conditions, more often than its
  neighbours' rules. **No**: new bodies of this species do not travel more often, by these thresholds. A no does not
  erase the pre-study: its bodies stay what they were, observations of particular bodies.
- **Secondary yes, main no**: the pre-study body travels again, but the species does not easily make new ones. It
  would mean a moving shape, not a moving species.
- **H3 yes**: the pulses are a property of that state with the other greens removed, not a one-seed accident.
  **No**: they were not reproduced as stated.
- **H4 yes**: in this physics, the rules that end up dominant have drifted further than chance allows: a sign that
  mutation is filtered (selection), though this test cannot say what does the filtering. **No**: chance alone could
  explain the drift seen in the pre-study.

## Not tested, and why

- *Feniix chlorella needs matter around it* (pre-study: alone, its body spreads out and is gone by step 255). In a
  world of one rule with mutations off, the engine gives the same result whatever the seed, so new seeds cannot
  replicate it. And once its matter mixes with the matter around it, nothing tells them apart, so "keeping its body"
  has no clean measure. It stays an observation.

## Limits known in advance

- One engine, one size (40 for movement, 32 for the rest), one duration, no walls. In a closed box, walls change the
  physics near them.
- A planted ball is not a body born in a world. A no to H1 or H2 may mean that balls rarely settle into travellers,
  not that the species cannot travel. That is why the pre-study body is run again (secondary).
- The controls come from the same worlds as the species; they say what is ordinary there, not everywhere.
- H3 replays one single state with other seeds: a replication, not a generalisation.
- H4 shows whether chance is enough; it does not separate selection from other filters.
- A body that travels here is a pattern moving in a given physics. It is not declared alive.
- The seal is private: it proves the order of work to whoever holds the files and their fingerprints. To give it a
  witness without publishing it, send the text of `SCEAU.txt` by e-mail to yourself or to a trusted person before the
  first world.

## Order of work

1. `plan`: the seeds, the controls and the codes; the key sealed. 2. `sceau`: SCEAU.txt, before the first world.
3. `run`: the 208 worlds. 4. `measure`: the measures from the runs alone, frozen and fingerprinted. 5. `ouvrir`: both
seals checked, the key opened, the tests, the verdict.

## References

- Chan, B. W.-C. (2019). Lenia: Biology of Artificial Life. *Complex Systems* 28(3), 251–286.
- Chan, B. W.-C. (2020). Lenia and Expanded Universe. *ALIFE 2020*, 221–229. doi:10.1162/isal_a_00297
- Plantec, E., Hamon, G., Etcheverry, M., Chan, B. W.-C., Oudeyer, P.-Y., Moulin-Frier, C. (2025). Flow-Lenia:
  Emergent Evolutionary Dynamics in Mass Conservative Continuous Cellular Automata. *Artificial Life* 31(2), 228–248.
- Rouxel, S. (2026). The Atelier primordial kit 1.22.0. doi:10.5281/zenodo.25046241
