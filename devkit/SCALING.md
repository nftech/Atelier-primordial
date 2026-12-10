# Scaling up

What it takes to run these models a hundred times larger, a hundred worlds at once, or both, and what has been
measured so far. Written for a team that has accelerators and wants to know where to start.

**Level of confidence.** The scalable code is checked against the kit's models and against the Atelier's engine,
and timed on one small processor. Nothing here has been run on a GPU or a TPU by the author. Every figure for a
larger machine is marked as an estimate. The Atelier's plain world is ported and replays the published sealed
worlds bit for bit; its simulated CRISPR is not ported (section 6).

## 1. Three ways to scale

| Direction | What grows | What it needs |
|---|---|---|
| Bigger worlds | cells per world | time and memory in proportion to the cells; an accelerator |
| More worlds | seeds, settings, versions, at once | the worlds stacked in one array; a compiled step |
| Longer runs | steps | the whole run compiled as one loop, not a Python loop |

A hundred-fold can be any of them: one cube 4.6 times wider, or a hundred seeds of today's world, or runs a
hundred times longer. For a sealed study the second is the useful one: more pairs, more power.

## 2. What is in the kit now

`scale.py` holds the four teaching models written to scale. Nothing in the math changes. Three things in the code do:

1. **A step is a pure function**: `new_world = step(xp, world, ring, settings)`. No object, nothing changed in place.
2. **The array library is a parameter**, `xp`: NumPy on a processor, JAX on an accelerator. The same lines run on both.
3. **Many worlds are one array** with a leading axis, and a whole run is one compiled loop.

    python scale.py check          the scalable versions against compare.py
    python scale.py bench          time for a step against the size of the world
    python scale.py bench --model flow --dim 3 --sizes 16 32 64 128 --batch 16

## 3. Checked

`python scale.py check`, on 1D, 2D and 3D worlds, four models:

- **With NumPy, exactly the same worlds as `compare.py`**: the largest difference in any cell is 0, after 1 step
  and after 50.
- **With JAX, the same to rounding after one step** (below 1e-12 in every case), alone or as one of two worlds
  run at once.
- **After 50 steps the last digits drift**, from 1e-15 (Flow) to 3e-9 (MaCE in 2D). The two libraries add numbers
  in a different order, and a model that amplifies small differences amplifies that one. This is expected, and it
  matters for sealing: see section 5.

## 4. Measured

One processor, 2 cores, 7 GB, no accelerator. 64-bit floats. Time for one step of one world, Flow model
(`scaling_measured.csv`; redo it with `python scale.py bench`).

![Time for one step against the number of cells, for compare.py, NumPy and JAX, in 2D and 3D](figures/scaling.png)

| World | Cells | `compare.py` | `scale.py`, NumPy | `scale.py`, JAX compiled |
|---|---|---|---|---|
| 256 × 256 | 65,536 | 11.7 ms | 13.3 ms | 2.8 ms |
| 1024 × 1024 | 1,048,576 | 313 ms | 307 ms | 60 ms |
| 64 × 64 × 64 | 262,144 | 215 ms | 218 ms | 40 ms |
| 128 × 128 × 128 | 2,097,152 | 2.73 s | 2.62 s | 0.49 s |

What these numbers say:

- **Time grows in proportion to the cells**: as cells to the power 1.02 in 2D and 1.10 in 3D. There is no hidden
  wall: the cost of a step is the Fourier transform and a fixed number of passes over the world.
- **Compiling alone gives about 5 times**, on the same processor, with the same 64-bit numbers.
- **Stacking worlds gives nothing on this machine.** A hundred 64 × 64 worlds at once cost 0.23 ms each per step,
  the same as one alone (0.22 ms). Two cores have no spare capacity. Stacking pays where the hardware is wide: this
  is the measurement an accelerator team should repeat first.

**Estimate, not measured.** A hundred times the cells of the 64-cube is a cube of about 300. By the growth above,
one step would take roughly 30 seconds with NumPy and 10 seconds compiled, on this processor: too slow to study
anything. That size needs an accelerator. How fast it runs there is not known to us.

## 5. What changes at scale

**Replay is no longer bit for bit.** Today a seal carries the SHA-256 of the world at given steps, and a replay
must match it exactly. That holds on one library and one kind of machine. Across libraries or hardware it cannot:
the last digits differ after one step and the difference grows. At scale, a seal must name the library, its
version, the precision and the hardware, and a replay is judged in two ways: the same world to rounding after one
step, and the same measures within a stated tolerance at the end. Bit-for-bit replay remains possible on the same
stack.

**Precision.** Accelerators favour 32-bit floats. Conservation then holds to about 1e-6, not 1e-13, and a run of
many steps drifts further from its 64-bit twin. Decide the precision before sealing, and write it in the plan.

**Memory.** A cube of 300 is 27 million cells: 216 MB per array in 64-bit, 108 MB in 32-bit. A step of Flow in 3D
keeps a few dozen arrays alive at once (the 27 deposits), so several gigabytes for one world. The deposit loop can
be rewritten to keep fewer; it has not been.

**Measures.** `compare.bodies` labels bodies by passing labels between neighbours until they agree, on the
processor. On a large world it will cost more than the step. Either measure every so many steps on a copy brought
back to the processor, or rewrite the labelling for the accelerator. Films cannot be kept whole: keep projections
and the measures, as the two sealed worlds do.

**Randomness.** JAX has no hidden generator: every draw takes an explicit key. This fits the kit's rule (the seed
is a setting), but the numbers drawn differ from NumPy's for the same seed. A random model sealed on one library
cannot be replayed on the other.

## 6. The Atelier's own engine

`atelier_scale.py` ports the engine's step: the plain world of the nine kept universes, with its mutations. The
kit's engine (release 1.21.0) stays the reference; nothing in it is changed, and every sealed study was run on it.

    python atelier_scale.py check  --kit PATH_TO_THE_ATELIER_KIT     the port next to the engine, step by step
    python atelier_scale.py sealed --kit PATH_TO_THE_ATELIER_KIT     the port alone replays the two published sealed worlds
    python atelier_scale.py bench  --kit PATH_TO_THE_ATELIER_KIT
    python atelier_scale.py many   --kit PATH_TO_THE_ATELIER_KIT     eight seeds as one compiled computation

**Checked.**

- **With NumPy the port gives the engine's worlds exactly.** Two worlds (Sphères, Lagune), a cube of 24, 60 steps
  with their mutations: no difference in any cell, the same rule in every cell, the same rules born with the same
  weights.
- **The port alone replays the two sealed worlds of 9 December 2026, bit for bit.** The engine only builds the
  start; the port plays the 800 steps (about 160 new rules in each world). The SHA-256 of the world at steps 0, 100
  and 800 is the published one, for both worlds. This is the strongest check we have: the fingerprints were sealed
  before the port existed.
- **With JAX the port gives the engine's world to rounding**: 1e-15 after one step, 3e-13 after 60 steps with the
  same rule in every cell, when it is given the engine's own random draws.

**Measured**, same small processor (2 cores, no accelerator), world Sphères, one step:

| Cube | Cells | Engine | Port, NumPy | Port, JAX compiled |
|---|---|---|---|---|
| 16 | 4,096 | 18.8 ms | 7.2 ms | 3.3 ms |
| 32 | 32,768 | 62.0 ms | 71.4 ms | 20.3 ms |
| 48 | 110,592 | 171 ms | 193 ms | 89 ms |

The engine already uses both cores; compiled, the port is 2 to 3 times faster on the same processor. On an
accelerator: not measured.

**Many worlds at once.** Eight seeds of Sphères (cube of 24, 200 steps) ran as one compiled computation, each world
drawing its own chance. Compared with the engine on the same starts:

| | Effective rules at the end | Rules born | Largest change of the total matter |
|---|---|---|---|
| Engine, one world at a time | 5.7 (3.7 to 7.7) | 47 (18 to 86) | 2e-14 |
| Port, all at once | 6.0 (4.0 to 9.5) | 35 (18 to 67) | 3e-14 |

These are other worlds of the same model, with different chance: they should look alike, not be equal. Eight seeds
show that nothing is grossly wrong, no more. A proper comparison is a sealed study, engine against port.

**What changed in form, not in math.**

| In the engine | In the port | Why |
|---|---|---|
| The random generator lives inside the world | Random numbers come in as arrays | a pure function can be compiled and stacked; with the engine's draws it gives the engine's worlds |
| The table of rules grows at each mutation | A table of fixed size, with a count of the rows in use | compiled code needs arrays of fixed size. A mutation that does not fit is counted, never half applied |
| A mutation picks the rules of a cube with `np.unique` | The same rules, found with a mask over the whole world | no array whose size depends on the data |
| The deposit updates arrays in place, on threads | The same 27 directions, same order, new arrays | the order is kept so that NumPy gives the same digits |

**What is not ported.** A world that uses any of these is refused by the port, not approximated.

| Part | State | A way to do it |
|---|---|---|
| The simulated CRISPR (Studies 4 to 7) | not ported | it works on genes written as letters, rule by rule, every 10 steps: keep it on the processor, between compiled runs of 10 steps |
| Body tracking (divisions, fusions) | not ported | sequential work: keep it on the processor, on samples |
| Closed walls, terrain, food and heat, light, gravity, the motor, kingdoms | not ported | each is a term added to the step; none of the kept worlds uses them |

Forward simulation does not need gradients, so none of the engine's choices has to be made smooth. That is only
needed to search for worlds by gradient descent, which is a different project.

**How a faster version is accepted.** By the same checks: `check` and `sealed` on the same library; to rounding
after one step on another; then the measures of a sealed study run on both, with the plan written before either
result is seen. Until then, results from a changed port are results about that port.

## 7. Write a model so that it can scale

The writer kit's rules are already most of what a compiled, stacked step requires:

| The kit's rule | What it gives at scale |
|---|---|
| A step reads the old world and builds a new one; nothing in place | arrays that cannot be changed, as JAX requires |
| No file, clock or hidden state in a step | a function that can be compiled |
| The seed is a setting; no shared generator | explicit keys |
| One loop over axes, none over cells | code that already works on whole arrays |
| The shape of the world never changes | fixed sizes |

To carry a module over: replace `np.` by `xp.` in `step`, write `x = x + y` in place of `x += y`, give the space
axes by their position from the end (`-1`, `-2`) so that a leading axis of worlds passes through, and take any
maximum or sum "of the world" over the space axes only. `scale.py` shows each of these on the four models. Then
check it as in section 3.

## 8. For a team with accelerators: the first hour

1. Install JAX for your hardware as its documentation says. Run `python scale.py check`, then
   `python atelier_scale.py check --kit ...` and `sealed --kit ...`: every line should end the same way as on a processor.
2. Run `python atelier_scale.py bench --kit ...` and `many --kit ...`, and
   `python scale.py bench --model flow --dim 3 --sizes 64 128 256 --batch 100`. The last column, the time per
   world when a hundred run at once, is the number we could not measure.
3. Try 32-bit (remove the `jax_enable_x64` line) and look at what `check` reports: that is the price of precision.
4. Tell us what you find. The figures in section 4 are one small machine; yours replace the estimate.

## Credits

Lenia (Bert Chan), Flow-Lenia (Plantec and colleagues), asymptotic Lenia (Kawaguchi and colleagues), MaCE
(Papadopoulos and Guichard): the teaching versions here are ours, not the authors' code. JAX is a library of
Google. Nothing here is declared alive.
