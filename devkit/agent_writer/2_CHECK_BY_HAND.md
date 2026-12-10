# Check a model by hand

How a person checks a module with the paper, the file, a pencil and a calculator. `check_model.py` does most of this
automatically; this text shows what it does and why, so that a person can redo any check, and so that an agent
learns what a careful human looks for. The numbers (A1, B4...) are the same as in the checker's report.

The automatic checker cannot do section 1. A person, or a second agent that did not write the module, must.

## 1. Read the code against the paper

Put the paper and the file side by side. The example is `example_gray_scott.py`.

1. **Each line of the card's `implements` has its lines in `step`.** Tick each term of each equation as you find it
   in the code. Pearson's first equation has three terms; `step` has three lines that add to `du_dt`.
2. **Each line of `step` has its term in the paper.** This is the other direction, and the one that finds problems.
   Any line you cannot tick against the math must be on the card under `deviations`. Look for the usual additions:
   a `clip`, a small number added to a division, a `maximum(x, 0)`, a rescaling, a rounding, a random number.
3. **Signs and factors.** Read each sign aloud: U loses `u v²`, V gains it. Check each constant against the
   paper's text: the card gives the sentence it comes from.
4. **The start.** Does the code turn the shared first world into the paper's starting state as the card says?
5. **The left-out list is honest.** Is anything in the paper's method missing from both the code and `left_out`?

## 2. Check the scope by reading (A1 to A7)

| | By hand |
|---|---|
| A2 | Read the `import` lines at the top. Only `numpy`, `compare`, `math`, `itertools` |
| A3 | Search the file for `open`, `save`, `load`, `exec`, `eval`, `time`, `os`, `sys`, `random.`. The only random source allowed is `np.random.default_rng(seed)` |
| A4 | Read the card. Every setting has a source in words you can find in the paper, or says "our choice" |
| A5 | One class, with `name`, `conserves`, `COMPONENTS`, `step` |
| A6 | `TESTS` exists, and each test names its claim and its source |
| A7 | Search for alive, living, wants, feels. Each must point to a measure, or go |

## 3. Work one cell by hand (the data)

The strongest hand check: compute one step of one cell yourself and compare with the program.

Take a line of 8 cells, with matter in cells 3 and 4 (counting from 0). For Gray-Scott the start is

    U = 1    1    1    0.5   0.5   1    1    1
    V = 0    0    0    0.25  0.25  0    0    0

The cell size is 2.5 / 256, so its square is 0.0000953674. For cell 3:

| Term | By hand | Value |
|---|---|---|
| spread of U | 0.00002 × (1 + 0.5 − 2 × 0.5) / 0.0000953674 | +0.104858 |
| reaction | 0.5 × 0.25² | −0.031250 |
| feed | 0.04 × (1 − 0.5) | +0.020000 |
| **new U** | 0.5 + 0.104858 − 0.031250 + 0.020000 | **0.593608** |
| spread of V | 0.00001 × (0 + 0.25 − 2 × 0.25) / 0.0000953674 | −0.026214 |
| reaction | 0.5 × 0.25² | +0.031250 |
| removal | (0.04 + 0.06) × 0.25 | −0.025000 |
| **new V** | 0.25 − 0.026214 + 0.031250 − 0.025000 | **0.230036** |

Then ask the program:

    import numpy as np, example_gray_scott as G
    m = G.GrayScott(np.array([0, 0, 0, 1, 1, 0, 0, 0.]))
    m.step()
    print(m.u[3], m.v[3])            # 0.5936076  0.2300356

The two agree to the sixth decimal. Do this for your own model: one cell, one step, every term. It takes ten
minutes and catches a wrong sign, a wrong factor and a wrong neighbour.

![Eight cells before and after one step, with cell 3 worked by hand](figures/one_cell_by_hand.png)

*The worked cell, in the world it belongs to.*

## 4. Check the data of a run (B1 to B7)

| | By hand |
|---|---|
| B1 | Print the smallest and largest value of the world after a run. No `nan`, no `inf`. The shape is the start's |
| B2 | Keep a copy of the start before the run, compare after: `(start == copy).all()` |
| B3 | Run twice from the same start; subtract the two final worlds; the largest difference must be exactly 0 |
| B4 | Add up everything before and after. If the model says it conserves, the two sums agree to about 12 digits and no cell is negative. If it does not, write down by how much the total moved |
| B5 | Run with one component off. The final world must differ from the full model's. If it does not, the switch is not connected |
| B6 | Compare each setting on the card with the class attribute of the same name |
| B7 | Read each test: is the claim really in the paper, and does the test really check it? Then run it |

## 5. Read the variations

`check_model.py` ends with a table: the full model, the model without each component, and with `--compare` the four
teaching models, all from the same starts, with the same measures. For the example:

    version                   total change  contrast  bodies  biggest  steady
    full                          -1.2e-01      1.11     1.0     0.73    0.98
    without diffusion              5.6e-02      1.90     1.0     1.00    1.00
    without reaction               5.7e-02      0.90     1.0     0.46    0.90
    without feed                  -1.6e-01      0.87     1.0     0.44    0.88
    without kill              the numbers stop being finite: this version blows up
    without all                    0.0e+00      1.90     1.0     1.00    1.00

How to read it by hand:

- **Does each line make sense from the math?** Without everything, nothing moves: the total change is exactly 0.
  Without removal, V only grows, and the numbers blow up: the removal term is what holds this model.
- **Is a difference bigger than chance?** This table cannot tell you. It shows a few seeds and medians. To claim
  that a component matters for a measure, write a sealed study (MANUAL.md, part 2, section 3).
- **Open the films.** `films_seed1.npz` holds every version's film. Look before you trust a number.

![Gray-Scott with and without each component at four moments](figures/gray_scott_variations.png)

*The films behind the table (64 x 64, a longer run). Only the full model keeps a pattern; without removal the numbers blow up.*

## 6. What to write down

A hand check is handed over like a result: the date, who checked, the version of the file (its SHA-256), which of
the sections above were done, and what was found. A check that found nothing still says what it looked at.
