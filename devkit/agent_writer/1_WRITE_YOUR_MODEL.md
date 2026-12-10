# Write your model for the Atelier

Writer kit 1.1 (beta). This text is for two readers at once: a researcher who writes the module by hand, and an AI agent
that writes it for them. It says the same thing to both. If you are an agent, this is your whole brief: follow it
and nothing else.

## The ramp, in five steps

1. **Bring the math.** The equations of your paper, the settings, and one thing the paper reports that can be
   checked (a conserved quantity, a known limit, a pattern that survives).
2. **Write one file.** Copy `model_template.py`, fill in the card and the `step` method. `0_THE_MATH_IN_PYTHON.md` shows how
   each piece of math becomes a line of NumPy. `example_gray_scott.py` is a
   finished one. Or paste your math in the app and let the writer do it.
3. **Check it.** `python check_model.py my_model.py` reads the file, then runs it, then compares it with and without
   each of its components. `2_CHECK_BY_HAND.md` describes the same checks for a person with a pencil.
4. **Look at it.** The checker writes the films; the app shows them side by side.
5. **Add it.** Put your class in `MODELS` in `compare.py` and your tests in `replicate.py`. Your model is then
   measured like every other one.

## The one rule

**The module does what the math says, and nothing else.**

A model is limited by its own rules and by no other. Nothing is added to make it look better, run more smoothly or
resemble another model. If the code must do something the math does not say (a cut-off to avoid dividing by zero, a
smaller world, a missing noise term), that thing is written on the card under `deviations`, in plain words.

## What you write

One Python file with four parts.

**1. The card.** Plain data, read before any code runs.

| Field | What it says |
|---|---|
| `paper` | The reference: authors, title, year, DOI or link |
| `implements` | Each line of the math that the code computes, with its equation number |
| `left_out` | Parts of the paper that are not in the code |
| `deviations` | Everything the code does that the math does not say. An empty list is a claim: check it |
| `start` | How the shared first world becomes your model's state |
| `settings` | Each setting, its value, and where the value comes from (the paper's words, or "our choice") |
| `spaces` | The dimensions it runs in: 1, 2, 3 |
| `written_by` | A person, or the AI model and the version of this kit |

**2. One class** that inherits `compare.Model`, with:

- `name`: one word, lower case.
- `conserves`: `True` only if the math keeps the total constant. It is checked.
- the settings, as class attributes with the card's values.
- `COMPONENTS`: every part of the math that can be removed, by name, with the term it stands for.
- `without = ()`: the components switched off. `Model(start, without=('feed',))` runs the model without its feed.
- `step()`: given the world now, make the world one step later. One term of the math per line, with the term in a
  comment next to it; the equations are written at the top of the file.
- `field()`: the one array the measures look at. Override it if your state has several substances.
- `everything()`: optional. All the matter there is, when it is more than `field()`.

**3. The components.** A component is a term of the math, not a trick of the code. In `step`, each one sits behind
`if 'its_name' not in self.without:`. This is what makes variations possible: the same model with and without any
one part, on the same start, measured the same way. If removing a part makes no sense in the math, it is not a
component.

**4. The tests.** `TESTS = [(function, 'the claim and its source'), ...]`. Each function returns
`(passed, what was measured)`. A test takes one thing the paper reports, or one thing that follows from the
equations, and checks it on your code. A model with no test is not compared with anything.

![The four parts of a module file](figures/module_anatomy.png)

*The file, top to bottom, with the checks that look at each part.*

## What you receive

`compare.py` gives every model the same things:

- `start`: the first world, an array of matter per cell, in 1D, 2D or 3D. The same for every model. Never change it.
- `self.a`: a copy of it. `self.khat`, `self.ring`, `self.likes`: the shared ring and preference, for models of the
  Lenia family (`C.affinity(self.a, self.khat, **self.likes)` gives each cell's affinity, from −1 to +1). A model
  that is not of that family ignores them. If you use them, list their values on the card's `settings` with the
  source "the kit's shared value" (radius, peak, width, mu, sigma): the checker finds them there, not on your class.
- `C.offsets(dim)`, `C.shift(a, o)`: a cell's direct neighbours.
- The world wraps around on every side.

## The scope

These rules are checked by reading the file (A) and by running it (B). The numbers are the same in the checker and
in the hand check.

| | Rule |
|---|---|
| A1 | The file is valid Python |
| A2 | It imports only `numpy`, `compare`, `math`, `itertools` |
| A3 | It touches no file, no network, no clock, no shared random generator, no hidden attribute. Randomness, if the math has any, comes from `np.random.default_rng(seed)` with a seed given as a setting |
| A4 | The card is complete, and every setting says where its value comes from |
| A5 | There is exactly one model class, with `name`, `conserves`, `COMPONENTS` and `step` |
| A6 | The module brings its own tests |
| A7 | Human words (alive, wants, feels) point to a measure, or they are not used. Nothing is declared alive |
| B1 | It runs in each space it declares, keeps the shape of the world, and its numbers stay finite |
| B2 | It leaves the shared first world untouched |
| B3 | The same start gives exactly the same world twice |
| B4 | It conserves if, and only if, it says so |
| B5 | Each component changes the result when switched off |
| B6 | The settings on the card are the ones the code uses |
| B7 | Its own tests pass |

## When to stop and ask

Do not guess. Stop and write your questions (an agent writes them instead of the module, under the word
`QUESTIONS`) when:

- a setting needed to run is not given (a time step, a rate, a size);
- the math can be read in two ways that give different code;
- the math asks for something outside the scope (reading a file, calling a service). Write the module without it,
  list it under `left_out`, and say so;
- you are asked to tune the model until it "looks right". Settings come from the paper or are marked "our choice";
  searching for good-looking settings is a separate, declared step (`tune.py`), not part of writing the module.

## Before you hand it over

Read your own module once against the paper, line by line, as section 1 of `2_CHECK_BY_HAND.md` describes. Then run
the checker. A module is handed over with its report.

## Credits

Cite the paper on the card. If you publish a comparison, credit Lenia (Bert Chan) and Flow-Lenia (Plantec and
colleagues) for the teaching models, and the authors of every model you compare with.
