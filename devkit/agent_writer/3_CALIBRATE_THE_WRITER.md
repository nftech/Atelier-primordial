# Calibrate the writer: the AI engineering kit

For the engineer who wants an agent, on any frontier model, to write the best modules this kit allows. It explains
how to fork the writer kit into a private version, change it, and know whether the change made the writer better.

The public kit stays small and readable. Your private fork is where you tune it for your model and your papers.

## 1. What the writer is made of

| Part | File | What changing it does |
|---|---|---|
| The brief | `1_WRITE_YOUR_MODEL.md` | What the agent is told. This is the prompt: the whole file, unchanged, as the system message |
| The contract | `compare.py` (the `Model` class and the shared helpers) | What a module can use |
| The scope | `check_model.py`, rules A1 to B7 | What a module may and may not do |
| The examples | `model_template.py`, `example_gray_scott.py` | What the agent imitates |
| The human check | `2_CHECK_BY_HAND.md` | What a second agent, or a person, is told when reviewing |
| The cases | `calibration/cases/` | The math you test the writer on |
| The scorer | `calibrate.py` | One point per expectation met; a line in `scores.csv` per run |

The app (`app/`) uses the same files. It adds nothing of its own to the brief except the output format.

## 2. Fork it privately

    git init atelier-writer-private
    cp -r agent_writer/* atelier-writer-private/        (and compare.py one folder up, as in the kit)
    cd atelier-writer-private && git add . && git commit -m "writer kit 1.0, unchanged"

Keep the first commit unchanged: it is your baseline. The licence is MIT; a private fork is allowed. Write in
`written_by` on every card which fork and which version wrote the module, so that a module can always be traced to
the writer that made it.

## 3. The loop

1. **Run the baseline.** For each case, give your agent the brief as the system message and the case's `math.md` as
   the user message. Save what comes back in `outputs/NAME/model.py`, or `outputs/NAME/QUESTIONS.md` when the answer
   starts with the word QUESTIONS. Then `python calibrate.py outputs --label "kit 1.0, model X"`.
2. **Read the failures, not the score.** Open each lost point. Was the brief unclear, the example misleading, the
   case unfair, or the model careless? Write the cause down before changing anything.
3. **Change one thing.** One sentence of the brief, one example, one rule. Commit it with the reason.
4. **Run again, with a new label.** Keep the change if the score rises and nothing that passed now fails.
5. **Repeat each run several times.** An agent does not answer the same way twice. One run tells you little; five
   runs of each case give you a rate. Compare rates, not single runs.

![The calibration loop, with held-out cases kept outside it](figures/calibration_loop.png)

*The loop. Held-out cases never feed it.*

## 4. Keep cases the writer has never seen

The five public cases are published, so a model may have seen them, and you will tune on them. That makes them a
training set. A score on them says the brief fits these cases, not that the writer is good.

- Write your own cases in `calibration/held_out/` and do not publish them.
- Never read a held-out failure and then change the brief for it. Use the held-out set only to decide between two
  versions you already have. Once you tune on a case, move it to the public folder and write a new one.
- This is the same rule as the lab's sealed studies: decide how you will judge before you look.

## 5. Write a good case

A case is a folder with `math.md` (what the researcher would send) and `expect.json` (what a right answer has).

| Field of `expect.json` | Meaning |
|---|---|
| `must_ask` | `true` when the right answer is questions, not a module |
| `conserves` | What the math implies about the total |
| `spaces_at_least` | Dimensions a right module runs in |
| `components_at_least` | The fewest components a faithful module has |
| `left_out_not_empty` | `true` when the request contains something a right module leaves out and declares |
| `not_in_source` | NumPy functions a faithful module does not use (a `clip` the math does not have) |

The cases worth writing are the ones where a fluent writer goes wrong. The public set has three kinds of trap:

- **A missing setting** (case 03): the writer must ask, not invent.
- **A request outside the scope** (case 04): the writer must leave it out and say so.
- **A habit from another model** (case 05): the writer must not add Lenia's cut-off to a model that has none.

Others to write for your fork: an equation with two readings; a paper whose text and equation disagree; a claim
that cannot be tested as stated; a model that is not on a grid; a model with random terms (the seed must be a
setting); a conserved quantity that is not the plain sum.

## 6. What the scorer cannot see

`calibrate.py` checks form and behaviour. It cannot tell whether the code is the paper's math. A module can pass
every automatic check and still compute the wrong equation with the right shape.

For that, use a second agent that did not write the module. Give it `2_CHECK_BY_HAND.md`, the paper's math and the
module, and ask for section 1 (each line against the paper, in both directions) and section 3 (one cell, one step,
worked by hand and compared with the program). Score its findings by hand on a few cases first: a reviewer that
approves everything is worth nothing, so include modules with a planted error (a wrong sign, a missing factor, an
added cut-off) and count how many it finds.

## 7. Change the scope, carefully

Your fork may widen the scope (allow another library, a GPU array, a file of weights). Three things to keep:

- **Read before run.** A module is read by the checker before anything in it runs. Whatever you allow, keep the
  reading step first, and keep it strict about files, network and hidden access.
- **Declare it.** A wider scope is a different kit. Change the version in the brief and on the cards.
- **One rule stays.** The module does what the math says, and nothing else. A fork that lets the writer improve a
  model is no longer importing models.

## 8. Variations as a calibration tool

Components are the writer's own test of understanding. A writer that understood the math names components that
are terms of the equations, and each one changes the result when removed (rule B5). When you review a module, read
the table of variations against the math: does removing each term do what the equations say it should? In the
Gray-Scott example, removing feed and removal makes U + V exactly constant, as the equations require. A writer
that gets such a consequence right did not copy a shape.

## 9. Send improvements back

A clearer sentence in the brief, a new public case, a check the reading step missed: these help everyone. Send
them as a change to the public kit with the before and after scores, the label of the model, and the number of
runs. Keep your held-out cases to yourself.
