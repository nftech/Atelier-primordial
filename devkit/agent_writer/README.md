# The writer kit

Bring a model from a paper's math into the Atelier's comparison tool, by hand or with an AI agent, and check it the
same way in both cases. Part of the Atelier primordial dev kit (1.4, beta). MIT licence. Nothing here is declared alive.

## Three parts

| Part | For | Open |
|---|---|---|
| **1. Classic development** | A developer or researcher writing the Python by hand, no AI | `0_THE_MATH_IN_PYTHON.md` and `math_recipes.py` (how each piece of math becomes a line of NumPy), then `example_gray_scott.py` and `model_template.py` (commented line by line), then `2_CHECK_BY_HAND.md` |
| **2. The AI handoff** | An agent asked to write a module, or a researcher using the app | `1_WRITE_YOUR_MODEL.md`: the whole brief, short on purpose. The app in `app/` |
| **3. AI engineering** | An engineer tuning an agent on any frontier model | `3_CALIBRATE_THE_WRITER.md`, `calibrate.py`, `calibration/` |

All three end the same way: `python check_model.py your_file.py`.

![Three ways in, one checker](figures/three_parts.png)

*Three parts, one check.*

## The one rule

The module does what the math says, and nothing else. A model is limited by its own rules and by no other.

## Try it

    python math_recipes.py
    python check_model.py example_gray_scott.py --compare
    python calibrate.py calibration/reference

The first checks the twelve recipes (23 values). The second reads the example, runs it, and compares it with and without each of its four components, next to the
four teaching models. The third scores the kit's own answers to the five calibration cases (28 points of 28).

## What is here

| File | What it is |
|---|---|
| `0_THE_MATH_IN_PYTHON.md` | Part 1. From the math to NumPy: neighbours, slopes, diffusion, time steps and their limit, neighbourhood sums, conservation, randomness, the usual mistakes |
| `math_recipes.py` | Part 1. Twelve commented recipes, each checked against a value worked by hand |
| `1_WRITE_YOUR_MODEL.md` | The guide and the agent's brief: the card, the class, the components, the tests, the scope |
| `2_CHECK_BY_HAND.md` | The same checks for a person: the code against the paper, one cell worked by hand, the data of a run |
| `3_CALIBRATE_THE_WRITER.md` | For engineers: fork the kit privately and measure whether a change makes the writer better |
| `model_template.py` | A module to fill in |
| `example_gray_scott.py` | A finished module: Gray-Scott reaction and diffusion (Pearson 1993), which is not a Lenia |
| `atelier_models/` | The seven models of the Atelier 1.22.0, written with this kit, each passing the checker |
| `check_model.py` | Reads a module, then runs it, then compares its variations |
| `calibrate.py` | Scores a writer on the calibration cases |
| `calibration/cases/` | Five cases: two plain, three traps |
| `calibration/reference/` | The kit's own answer to each case |
| `calibration/runs/` | Real runs of a writer, kept as they came back, with what each changed in the kit |
| `figures/` | The pictures of these guides, drawn by `make_figures.py` one folder up |
| `app/` | The page of the app, with the files it loads (Python and NumPy included, in `app/pyodide/`), to publish your own copy |

## Level of confidence

The checker and the scorer are tested on the files in this folder only. The five cases are few. No study has
measured how well any agent writes modules with this kit: section 3 of the calibration guide says how to find out.
