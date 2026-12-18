# Study 10: bodies that travel on their own in 3D, with one channel and with three; two confirmations; a catalogue

Sébastien Rouxel · written on 14 December 2026, before any world of this study was run.
Sealed privately: the fingerprints of this text, the script `etude10.py`, the data file `etude10_donnees.npz`, the
script that built it, the engine and the key are written in `SCEAU.txt` before the first world. The worlds run on
the owner's computer. Nothing here is declared alive.

## Why this study

**Study 9** (pre-registration doi:10.5281/zenodo.25151557, results doi:10.5281/zenodo.25181084) found that in this
3D, mass-conserving world (the Rouxel Lenia+ model, of the Flow-Lenia family), travelling belonged to the shape of a
body more than to its rule: new bodies of the two species tested stayed still. But one control rule, Riliara
chlorensis, travelled from every new start (10 of 10, 30 to 68 cells). That was not a question of Study 9.

**An exploration on 14 December 2026** (not sealed, its plan written before it ran) asked whether travellers exist
with **one channel** (all 9 kernels reading and pushing a single substance), the setting of classic Lenia gliders:

- 120 random one-channel worlds, each started from a smooth ball, 1,000 steps: **0 travelled**.
- 40 random three-channel worlds, same start: **5 travelled** (8.5 to 64 cells, straightness 0.96 to 1.00).
- Two one-channel near misses, run 4,000 steps, **did travel**, slowly: world A001, 33.7 cells (straightness
  0.93), and world A016, 34.1 cells (0.96). In a cube of 48 they kept moving (11.8 and 16.0 cells in 2,300 steps).
- Riliara chlorensis travelled with its three channels (23 cells in 800 steps) and not at all when its 9 kernels were
  rewired to one channel (0.03 cells).

An exploration finds things; it proves nothing. This study tests them on **new** worlds and **new** starts, and it
keeps a catalogue of every traveller it finds. No world of the exploration is reused as evidence.

## The engine and the data

- The Atelier primordial kit 1.22.0 (doi:10.5281/zenodo.25046241), engine files unchanged (checked by `verifier.py`;
  their fingerprints are written again in this study's seal).
- `etude10_donnees.npz` holds: the physics of world Sphères and the numbers of rule 5 (Riliara chlorensis), taken
  from Study 9's sealed data file; the same rule with its kernels rewired to one channel; the body whose size and
  matter Study 9's balls copied; the settings of the one-channel worlds A001 and A016, re-drawn with the kit's own
  generator and the exploration's seed (20261214). It was built by `preparer_etude10.py`.
- **One channel** means: all 9 kernels read channel 0 and push channel 0, and all the matter starts in channel 0. The
  two other channels start empty and stay empty (matter is conserved per channel; this is checked in every world).

## Questions

**H1 (main).** In random worlds of this model, are bodies that travel on their own more common with three channels
than with one?
**H2.** Do new bodies of Riliara chlorensis travel (confirming the exploratory finding of Study 9)?
**H3.** Do new one-channel bodies of worlds A001 and A016 travel, in a cube larger than the one they were found in?

**Secondary (reported, decides nothing).** New bodies of Riliara chlorensis with its kernels rewired to one channel.

**Catalogue (descriptive, decides nothing).** Every random world of H1 whose body travels.

## Worlds and measures

**Common to all.** Mutations off, no walls (opposite faces join), one rule. A new body is a smooth ball, built as in
Study 9: random matter from the world's own seed, Gaussian smoothing of 1.5 cells, inside a ball with a set number of
cells, scaled to a set matter per channel, at the centre. It settles until step 200, then Study 9's tracker follows
it: the largest piece at step 200, then every 20 steps the piece overlapping it most, its centre followed across the
edges; if no piece overlaps, the track is lost.

**Travels** = the track is not lost, the piece has at least 50 cells at the end, its straightness (distance divided
by path, positions 20 steps apart) is at least 0.5, and its distance from step 200 to the end is at least the
world's bar below. Every bar is Study 9's speed: 8 cells per 1,500 steps.

| Worlds | Cube | Steps | Bar | Start |
|---|---|---|---|---|
| H1, random | 32 | 3,000 | 15 cells | ball of 900 cells, 700 matter (one channel: all in channel 0; three: a third in each) |
| H2, Riliara chlorensis | 40 | 1,700 | 8 cells | Study 9's ball: 954 cells, 713.9 matter, Study 9's share per channel |
| H2 secondary, rewired | 40 | 1,700 | 8 cells | the same cells and matter, all in channel 0 |
| H3, A001 and A016 | 40 | 3,000 | 15 cells | ball of 900 cells, 700 matter in channel 0 |

H1 runs 3,000 steps (not 1,000 as in the exploration) so that slow one-channel travellers, like A001 and A016, are
not missed.

**Speed** = distance from step 200 to the end, per 1,000 steps.

## Plan

| Test | Worlds |
|---|---|
| H1 | 160 random one-channel worlds and 80 random three-channel worlds, drawn with the kit's own generator (`univers3d.draw`, 9 kernels, one rule), one new ball each. 240 worlds |
| H2 | Riliara chlorensis: 20 new balls. Secondary: 10 new balls of the rewired rule. 30 worlds |
| H3 | A001: 8 new balls; A016: 8 new balls. 16 worlds |

**286 worlds.** The script runs several at once, one per processor core but one: about 4 to 8 hours on an ordinary
computer. If the run stops, starting it again resumes it.

- Worlds and seeds come from master seed 20261216. The plan refuses the seeds of the exploration (20261214,
  20261215), of Study 9's pre-study, and of world Sphères and worlds A001 and A016.
- No world is excluded, except one that crashes: it is reported and removed from its test.

## Blind

- Each world gets a code (Y000 to Y285). The key linking codes to tests, arms and settings is shuffled with a secret
  random number, sealed in `sealed/cle.json`, and cannot be rebuilt from the script. The console prints only
  "World k of 286".
- The measures are computed from the runs alone, without the key, frozen in `mesures.json`, and their fingerprint is
  written in `SCEAU_MESURES.txt` **before** the key is opened. Then both seals are checked, the key is opened, and the
  script runs the test, prints the verdict and writes the catalogue. No human step between the measures and the key.

## Decision rules (written before any world)

- **H1**: one-sided Fisher exact test: is the share of travelling worlds higher with three channels than with one?
  Yes if p < 0.05. (The only p-value of the study; no correction is needed.)
- **H2**: yes if at least **16 of 20** new bodies of Riliara chlorensis travel.
- **H3**: decided for each world: yes if at least **6 of 8** of its new bodies travel.
- No measure, threshold or test is changed after the seal. Any analysis not listed here is exploratory, and will be
  called that.
- Whatever the result, everything is published: the numbers, the failures, the catalogue and this protocol as sealed.

## The catalogue (rules fixed now)

- **Who enters:** every H1 world whose body travels, one channel or three. H2 and H3 bodies are confirmations, and are
  reported with their tests.
- **Each entry:** a name, the world's code, its number of channels, its speed, its straightness, its size at the end
  (cells), its full settings and its ball's seed, so that anyone can replay it with the kit.
- **The name:** the kit's own naming of species (`especes.names`), from the rule's numbers, followed by the world's
  code, for example *Verus cyanata (Y042)*: two worlds can give the same name, the code keeps them apart.
- **Clips:** made after the key is opened, by replaying each traveller from its seed with the Atelier's own 3D view.
  A replay is shown only if its distance matches the sealed measure within 0.5 cell. One clip per traveller, up to
  30; beyond that, every one-channel traveller and the fastest three-channel ones up to 30 clips. Clips illustrate;
  the measures are the data.

## What each answer would mean, written in advance

- **H1 yes**: in this model, three channels make travellers clearly more common than one; with the catalogue, how
  much more, and how much faster. **H1 no**: the number of channels does not change how often bodies travel, by
  these thresholds; the exploration's difference was partly due to its short runs.
- **H2 yes**: Riliara chlorensis is a species whose new bodies travel: the property Study 9 looked for in Helus and
  did not find. **No**: its 10 of 10 in Study 9 does not hold on new starts.
- **H3 yes** (for a world): single-channel travellers exist in this model, from new starts and with more room.
  **No**: that world's travel depended on its first start or on the small cube.

## Limits known in advance

- One engine, one kind of start (smooth balls), one duration per arm, no walls.
- Random worlds are drawn from the kit's own ranges; other ranges could give other rates.
- With one channel, the model keeps its 9 shell kernels: it is not classic single-kernel Lenia.
- The catalogue is what this search found, not every traveller the model can make.
- H3 tests two worlds only: it cannot say how common one-channel travellers are (H1 does).
- A body that travels is a pattern moving in a given physics. It is not declared alive.
- The seal is private: to give it a witness without publishing it, send the text of `SCEAU.txt` by e-mail to
  yourself or to a trusted person before the first world.

## Order of work

1. Publish this protocol, the script and the data on Zenodo. 2. `plan`: the worlds, seeds and codes; the key sealed.
3. `sceau`: SCEAU.txt, before the first world. 4. `run`: the 286 worlds. 5. `measure`: frozen and fingerprinted.
6. `ouvrir`: both seals checked, the key opened, the test, the verdict, the catalogue. 7. Clips, then the results.

## References

- Chan, B. W.-C. (2019). Lenia: Biology of Artificial Life. *Complex Systems* 28(3), 251–286.
- Chan, B. W.-C. (2020). Lenia and Expanded Universe. *ALIFE 2020*, 221–229. doi:10.1162/isal_a_00297
- Plantec, E., Hamon, G., Etcheverry, M., Chan, B. W.-C., Oudeyer, P.-Y., Moulin-Frier, C. (2025). Flow-Lenia:
  Emergent Evolutionary Dynamics in Mass Conservative Continuous Cellular Automata. *Artificial Life* 31(2), 228–248.
- Rouxel, S. (2026). Study 9, pre-registration and results. doi:10.5281/zenodo.25151557, doi:10.5281/zenodo.25181084
- Rouxel, S. (2026). The Atelier primordial kit 1.22.0. doi:10.5281/zenodo.25046241
