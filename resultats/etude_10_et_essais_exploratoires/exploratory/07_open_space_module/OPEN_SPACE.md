# Open space (draft for Atelier primordial 1.23)

Exploratory, 17 December 2026. Nothing here is a sealed result. Module: `open_space.py`, version 2.

## What it is

A world with no walls, computed only around one body. The sealed engine (`primordial/univers3d.py`) runs unchanged inside a box of side B. After every step:

1. **The edge is reset to the medium.** The outer 2 cells of the box are set to the medium. Whatever was there, minus the medium, is counted per channel as matter exchanged with the outside.
2. **The box follows the body.** It shifts by whole cells so that the largest body sits in the middle. A whole-cell shift of a wrapped grid is exact, so the engine never notices. The shift is added to the box's position in an unbounded virtual world, and the body's path is read there. The cells that wrap round to the front are given the medium found at their new place in that world.
3. **The box grows if it must** (optional). When the room left around the body falls below a set value, the box is rebuilt wider, with the old box in its middle and the medium all round it.

## The medium

Three choices, one per run:

| Medium | What it means |
|---|---|
| Empty (default) | Nothing outside the body. Matter that leaves is gone. |
| Uniform | An endless bath, a fixed density per channel (Thalia indigans' blue fog is about 0.0071 per cell). |
| Map | A density per channel at every point of the virtual world, prepared in advance: a band, a slope, patches. The map is fixed in the world and the body moves through it. Ahead of the body it is the map; where the body has been, it is whatever the engine made of it. |

## What it guarantees

| Property | How it was checked |
|---|---|
| The engine is not changed | `open_space.py` only moves arrays, resets the edge and rebuilds the box; `univers3d.py` is untouched |
| Version 2 = version 1 with an empty medium | 60 steps of Thalia from the same state: every cell, the box position and the exchanged matter identical |
| Matter is accounted for | box matter + matter exchanged = start, to 10⁻¹⁰, with an empty medium, with a map, and across a growth |
| Growing the box changes nothing for the body | Thalia, box 48 grown to 64 mid-run: same position as without growth, to 0.01 cell, 60 steps later |
| The body never senses itself across the box | clearance = B − body extent − 2 × kernel reach, recorded at every step; must stay above 0 |
| Branching is exact | save and restore of every per-cell array, the box position and the random state; restored state is bit-identical |

## What it changes compared with a wrapped cube

- **Nothing comes back.** A fog, a bud or a daughter that leaves the box is gone. In a wrapped cube it returns and can meet the body again.
- **The medium is a choice**, and now a landscape: empty, a bath, or a map.
- **The cost depends on the body, not the world.** A 48³ box is about 4 times faster per step than a 64³ cube, and the gain grows with the world it replaces.

## Validation against a full cube (exploratory, one run each)

| Traveller | Open space, box 48 | Wrapped cube of 64 | Sealed run, cube of 32 |
|---|---|---|---|
| Thalia indigans var. cyanescens | 192.2 | 186.6 | 191.9 |
| Itheoma chlorula | 97.1 | 100.7 | 72.9 (bent by the small cube) |
| Moriix roseina | 79.5 | 79.4 | 77.8 |
| Tarooma flavella | 18.4 | 18.3 | 18.4 |

Distances in cells over 3,000 steps.

## Used so far for

- Channel removal (17 Dec): nine Study 10 travellers, one channel emptied after 600 steps. Every one needs at least two channels to keep travelling.
- Medium maps (17 Dec, running): Thalia and Moriix meeting a band of one channel across their path, or a slope of one channel beside it.

## Limits

- One body is followed. A second body far away is not computed.
- Growth is one way: the box never shrinks back.
- The edge absorbs: anything that would have come back in a larger world is lost, unless the medium supplies it.
- Results match the full cube to the precision of the runs above, not bit for bit, because the world's shape differs.
- A medium above a channel's clumping density does not stay a medium: it condenses on its own (09_baths: green from about 0.03, red from 0.02 to 0.08 depending on the physics, blue never up to 0.2 in the two physics tested). The pattern it forms then has its spacing and alignment set by the box (3 lumps across a box of 48, 4 across a box of 60), so results in such a medium depend on the box side. Check the bath on its own first (`bath_test.py`).

## For the 1.23 interface (proposal)

- "Open space" option in the live world: pick a body (the point of the cuts), choose the box side and the medium.
- Medium: empty, uniform per channel, or a map (a few ready shapes — band, slope, patches — or a file prepared in advance).
- Perspective view: floor grid, start ghost, path, shadow, ruler, close-up that follows the body; the medium drawn as a faint tint.
- Readout: distance from the start, room left around the body, matter exchanged with the outside per channel.
