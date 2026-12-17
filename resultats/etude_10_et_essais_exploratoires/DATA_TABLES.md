# Data tables, experiments 08 to 11 (exploratory, 17 December 2026)

Numbers only, copied from the `.jsonl` files of each folder, which are the source. One run per condition. Distances are in cells, measured on the path of the largest body.

## 08 · Channel removal

Open space, box 48. Distance over the 1,400 steps after step 600.

| Code | Nothing removed | Red removed | Green removed | Blue removed |
|---|---|---|---|---|
| Y015 | 95.7 | 0.6 | 0.5 | 95.7 |
| Y234 | 50.6 | 9.5 | 5.4 | 14.0 |
| Y263 | 46.4 | 1.9 | 49.5 | 0.2 |
| Y212 | 32.9 | 2.0 | 1.7 | 7.3 |
| Y062 | 19.9 | 19.3 | 1.3 | 0.8 |
| Y048 | 9.0 | 3.2 | 0.3 | 1.2 |
| Y077 | 50.4 | 0.6 | 30.9 | 0.3 |
| Y116 | 21.9 | 0.2 | 0.2 | 0.1 |
| Y140 | 7.7 | 2.0 | 0.9 | 0.8 |

Matter of the body in each channel at step 600 (red, green, blue):
- Y015: 229, 229, 0.1
- Y234: 114, 231, 131
- Y263: 231, 200, 229
- Y077: 126, 14, 123

Smallest room left around the body over all 36 runs: 5.3 cells.

## Channel roles in the settings (`study10/sealed/cle.json`)

A channel is *read* if a kernel takes it as input (`c0`). It is *pushed* if a kernel's growth acts on it (`to`).

Over the 80 three-channel worlds × 3 channels:
- 221 channels are both read and pushed;
- 8 are read only;
- 11 are pushed only;
- 0 are neither.

| Code | Red | Green | Blue |
|---|---|---|---|
| Y015 | both | both | read only |
| Y022 | both | read only | both |
| Y062 | pushed only | both | both |
| Y212 | both | both | pushed only |
| Y263 | both | both | pushed only |
| Y048, Y071, Y077, Y116, Y140, Y168, Y234 | both | both | both |

## 09 · Baths

No body, wrapped box of 24, 400 steps. "Clumps" means the noise grew by more than 5 % per 100 steps between steps 100 and 400, or had already grown past 1 % of the density. "≈ flat" is a factor of 0.99.

| Settings of | Channel | 0.01 | 0.02 | 0.03 | 0.04 | 0.08 | 0.2 |
|---|---|---|---|---|---|---|---|
| Y015 | red | decays | decays | decays | decays | clumps | clumps |
| Y015 | green | decays | ≈ flat | clumps | clumps | clumps | clumps |
| Y015 | blue | decays | decays | decays | decays | decays | decays |
| Y263 | red | decays | clumps | clumps | clumps | clumps | clumps |
| Y263 | green | decays | decays | clumps | clumps | clumps | clumps |
| Y263 | blue | decays | decays | decays | decays | decays | decays |

Exact growth factors per 100 steps are in `bath.jsonl`.

**Red band of experiment 10, with no body.** It condenses by step 200: the red maximum reaches 1.81 in a box of 48 and 1.90 in a box of 60. With Y263 present, it reaches 1.83 at the same step. The lumps form 3 across in the box of 48 and 4 across in the box of 60.

## 10 · Medium maps

From the step-600 states. Band: one channel at 0.02, 12 to 28 cells ahead. Slope: one channel rising sideways from 0 to 0.04 over 40 cells, flat beyond.

| Code | Condition | Distance | Towards richer side | Body matter at the end (r, g, b) | Stopped (body outgrew the box) |
|---|---|---|---|---|---|
| Y015 | none | 95.7 | — | 229, 229, 0 | |
| Y015 | band red | 87.1 | — | 166, 229, 0 | |
| Y015 | band green | 30.1 | — | 231, 585, 0 | |
| Y015 | band blue | 96.0 | — | 228, 229, 0 | |
| Y015 | slope red | 103.3 | −3.5 | 498, 229, 0 | |
| Y015 | slope green | 24.8 | +23.5 | 0, 1,761, 0 | after 260 steps |
| Y015 | slope blue | 98.3 | +30.2 | 228, 229, 0.6 | |
| Y015 | slope blue, other side | 94.9 | +68.3 | 228, 230, 0.8 | |
| Y015 | slope blue, third way | 98.1 | +36.5 | 228, 229, 0.7 | |
| Y263 | none | 46.4 | — | 231, 200, 229 | |
| Y263 | band red | 22.4 | — | 1,270, 0.1, 224 | after 1,200 steps |
| Y263 | band green | 21.0 | — | 229, 600, 217 | |
| Y263 | band blue | 49.4 | — | 232, 229, 464 | |
| Y263 | slope red | 32.2 | +12.1 | 1,997, 0, 0 | after 1,020 steps |
| Y263 | slope green | 25.1 | +16.0 | 0, 1,907, 0 | |
| Y263 | slope blue | 49.7 | −0.8 | 233, 230, 1,142 | |

Distances and turns of stopped runs are measured up to the stop. For slopes, "towards richer side" is the displacement along the direction in which the slope rises.

Heading change against the empty-space run:
- Y015: band red 1°, band green 3°, band blue 0°; slope red 2°, slope blue 18°, other side 46°, third way 23°; slope green 72° (stopped).
- Y263: band red 16° (stopped), band green 2°, band blue 14°; slope red 29° (stopped), slope green 76°, slope blue 35°.

## 11 · Two channels

Same 80 worlds, same travel rule (≥ 15 cells, straightness ≥ 0.5, ≥ 50 cells, not lost).

| Start | Worlds | Travel |
|---|---|---|
| One channel (Study 10) | 160 | 2 |
| Two channels (one emptied) | 80 | 1 (Y027, red emptied) |
| Three channels (Study 10) | 80 | 12 |

- Emptied channel: red in 27 worlds, green in 28, blue in 25.
- None of the 12 three-channel travellers travels with two channels.
- Y027 in two channels: 24.3 cells, straightness 0.997, 788 cells (cube of 32).
- Y027 in open space (box 48, 3,000 steps): 23.4 cells, straightness 0.90. Body matter: 0 red, 348 green, 346 blue.
