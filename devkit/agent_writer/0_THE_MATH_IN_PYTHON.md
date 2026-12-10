# The math of a model, in Python

Part 1 of the writer kit: the classic developer's guide. No AI is involved. It shows how each piece of a model's
math becomes a line of NumPy, with the math written next to the code. Every piece is a function in
`math_recipes.py`, checked against a value worked by hand:

    python math_recipes.py          23 checks, each printing what was expected and what was found

Read this, then open `example_gray_scott.py`: a whole model, commented line by line against its paper.

## 1. Three conventions

- **A world is one array.** One number per cell, floats. It has 1, 2 or 3 axes. A model with several substances
  holds several arrays of the same shape.
- **The world wraps around.** The cell after the last is the first. Every recipe below wraps without extra code.
- **A step reads the old world and builds a new one.** It never changes an array it is reading. This is the most
  common mistake; recipe 12 shows it.

## 2. From the math to a line of code

| The math says | Write | Recipe |
|---|---|---|
| the neighbour before, a(x − 1) | `np.roll(a, 1, axis)` | 1 |
| the neighbour after, a(x + 1) | `np.roll(a, -1, axis)` | 1 |
| the slope, ∂a/∂x | `(after - before) / (2 * dx)` | 2 |
| the Laplacian, ∇²a | `sum(before + after - 2 * a over the axes) / dx**2` | 3 |
| ∂a/∂t = f(a) | `a = a + dt * f(a)` | 4 |
| a sum over a neighbourhood, (K ∗ a)(x) | `irfftn(rfftn(a) * khat, s=a.shape)` | 6 |
| a function of each cell, G(u) | the formula itself, on the whole array | 7 |
| "values stay between 0 and 1" as a rule | `np.clip(a, 0, 1)` | 8 |
| matter moves from cell to cell | `a - leaving + np.roll(leaving, 1)` | 9 |
| matter is shared in proportion to w | weights divided by their sum, per sender | 10 |
| a random term | `np.random.default_rng(seed)` | 11 |

**`np.roll` is the one function to learn.** `np.roll(a, 1)` moves every value one place forward, so what arrives at
place i is what was at i − 1. The sign is the opposite of what most people expect: check it once on a small array
(recipe 1 does).

**No loops over cells.** NumPy applies a formula to the whole array at once. `u * v ** 2` is the product for every
cell. A Python loop over cells is a hundred times slower and invites the in-place mistake.

**One loop over axes.** `for ax in range(a.ndim)` is what makes one line work on a line, a plane and a cube. Write
every spatial operation this way and your model runs in all three.

![A row of five cells, rolled forward and backward](figures/recipe_roll.png)

*Recipe 1. `np.roll` on five cells: which value arrives where.*

## 3. Time: the step and its limit

`a + dt * f(a)` is forward Euler. It is what most papers use, and it is the scheme to use unless the paper names
another. Two things to know:

- **Its error shrinks with the step.** Halve `dt` and the error after a fixed time halves (recipe 4 measures a
  ratio of 2.004). A good check for any model: run with `dt` and `dt / 2` and see that the results come closer.
- **Diffusion has a hard limit.** With a Laplacian, the step is stable only if `D * dt / dx**2 <= 1 / (2 * dim)`:
  1/2 on a line, 1/4 on a plane, 1/6 in a cube (recipe 5). Above it the numbers double at each step until they
  overflow. This is why the Gray-Scott example runs in 1D and 2D and declares that it does not run in 3D.

When numbers leave their range or become `nan`, the cause is almost always the step, not a missing cut-off. Lower
`dt`, or check the limit. Do not add `np.clip`: a cut-off the math does not have is a different model (recipe 8).

![The Laplacian on a line and on a plane, and a step that is stable or not](figures/recipe_laplacian_stability.png)

*Recipes 3 and 5. The weights of the Laplacian, and what happens above the limit of the step.*

## 4. Sums over a neighbourhood

Lenia-like models need, for each cell, a weighted sum of the cells around it. Looping over neighbours costs the
number of cells times the size of the neighbourhood. The Fourier transform does it in about N log N, whatever the
radius (recipe 6):

    khat = np.fft.rfftn(kernel)                 once, when the model is made
    seen = np.fft.irfftn(np.fft.rfftn(a) * khat, s=a.shape, axes=tuple(range(a.ndim)))     at every step

Three things go wrong here:

- **The kernel must be centred on index 0**, wrapping round the corners, not in the middle of the array. A kernel
  drawn in the middle gives a result shifted by half the world. Distances along an axis of n cells are
  `min(i, n - i)`.
- **The weights should add up to 1**, so that "what a cell sees" is an average, in the same units as the matter.
- **Pass `s=a.shape`**, or a world with an odd side comes back one cell short.

`compare.py` gives every model a ready ring (`self.khat`) and `C.affinity(a, self.khat, **self.likes)`. A model
with its own neighbourhood builds its own `khat` in `__init__`.

![A kernel centred on index 0 and one centred in the middle, with what each does to one cell](figures/recipe_kernel_centre.png)

*Recipe 6. The kernel must be centred on index 0. Centred in the middle, everything lands half a world away.*

## 5. Conservation

If your math conserves a quantity, write the code so that it cannot drift, and say so with `conserves = True`.

- **Write transport as what leaves and where it arrives** (recipe 9). Every amount subtracted from one cell is
  added to another by the same line. The total is then kept to the last digit, with no correction step.
- **Shares must add up to 1 per sender** (recipe 10). Divide each sender's weights by their sum before sending.
- **Never rescale the world to restore the total.** If the total drifts, the transport is written wrong. A
  rescaling hides it and moves matter across the whole world at once.
- **Check it.** Sum before, sum after: they agree to about 12 digits, and no cell is negative. `check_model.py`
  does this (rule B4) for every model that says it conserves.

## 6. Randomness

If the math has a random term, the seed is a setting of the model, and the generator is your own:

    rng = np.random.default_rng(self.seed)      once, in __init__
    noise = rng.random(a.shape)                 at each use

Never use `np.random.rand()` and its relatives: they share one hidden generator, and two runs from the same start
will differ. The checker runs every model twice and compares (rule B3).

## 7. Mistakes worth knowing

| Mistake | What you see | The fix |
|---|---|---|
| Updating in place | The result depends on the order of a loop; patterns lean one way | Build a new array from the old one (recipe 12) |
| The wrong sign of `np.roll` | Things drift backwards; a slope has the wrong sign | Check on five numbers (recipe 1) |
| Changing the start | The next model begins from a different world | `start.copy()`, or `np.where(...)` which makes new arrays |
| A kernel centred in the middle | Everything is shifted by half the world | Centre on index 0 (recipe 6) |
| A step above the limit | A checkerboard, then `inf`, then `nan` | Lower `dt` (recipe 5) |
| A cut-off added for safety | The total changes though the math conserves | Remove it; find why values leave their range |
| An integer array | Everything rounds to 0 | Start from floats: `np.zeros(shape)`, `a.astype(float)` |
| Mixing `float32` and `float64` | Conservation holds to 6 digits, not 12 | Keep `float64` for the state; convert only to save films |
| Dividing by something that can be 0 | `nan` in empty regions | Make the divisor positive by construction, as `exp` does; if you must add a small number, it is a deviation: declare it |

![Updating in place gives wrong numbers; transport written as leaving and arriving keeps the total](figures/recipe_in_place_and_transport.png)

*Recipes 12 and 9. Left: the same average, computed from the old world and computed in place. Right: transport that cannot lose matter.*

## 8. Comment the code against the math

A module is read against its paper, by you now and by someone else later. Three habits make that possible:

1. **Write the equations at the top of the file**, numbered as in the paper.
2. **Put the term next to the line that computes it.** One term, one line, one comment:

       if 'feed' not in off:                    # + F (1 - U)
           du_dt += self.feed * (1 - u)

3. **Say why, not what, for everything else.** "the OLD world: read from it, never write into it" helps.
   "add a and b" does not.

`example_gray_scott.py` and `model_template.py` are written this way.

## 9. Check one cell by hand

Before trusting a run, take a world of 8 cells, compute one step of one cell with a calculator, and compare with
the program. `2_CHECK_BY_HAND.md`, section 3, does it for Gray-Scott: 0.593608 and 0.230036 by hand, 0.5936076 and
0.2300356 from the code. Ten minutes, and it catches a wrong sign, a wrong factor and a wrong neighbour.

![Eight cells before and after one step, with cell 3 worked by hand](figures/one_cell_by_hand.png)

*One cell, one step, every term: the hand and the program agree.*

## 10. Write it so that it can scale

The habits above (a new array at each step, no hidden state, a seed as a setting, loops over axes only) are what a
compiled step on an accelerator requires. `SCALING.md`, one folder up, section 7, lists the four small changes that
carry a module from NumPy to JAX, and `scale.py` shows them on the four teaching models.

## 11. Then

The file's other parts (the card, the components, the tests) and the rules it must keep are in
`1_WRITE_YOUR_MODEL.md`. Check the result with `python check_model.py your_file.py`.
