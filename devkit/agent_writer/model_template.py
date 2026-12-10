"""ONE LINE: what the model is, in plain words.

Copy this file, rename it, fill in every part marked FILL. Then:  python check_model.py your_file.py
Guides: 0_THE_MATH_IN_PYTHON.md (how to write each piece of math), 1_WRITE_YOUR_MODEL.md (what the file must hold).
A finished example: example_gray_scott.py.

The math, written here first so that the code below can be read against it:

    FILL: your equations, numbered as in the paper
"""
import numpy as np

import compare as C

# ----------------------------------------------------------------------------- the card: plain data, read before anything runs
CARD = dict(
    paper='FILL: authors, title, year, DOI or link',
    implements=[
        'FILL: eq. 1: ...',                      # one entry per line of the math that the code computes
    ],
    left_out=[],                                 # in the paper, not in the code
    deviations=[],                               # in the code, not in the paper (a cut-off, a smaller world, a missing noise)
    start='FILL: how the shared first world becomes this model\'s state',
    settings=dict(
        dt=(0.1, 'FILL: the paper\'s words, or OUR CHOICE'),      # (value, where it comes from)
    ),
    spaces=(1, 2, 3),                            # the dimensions it runs in
    written_by='FILL: your name, or the AI model and the version of the writer kit',
)


# ----------------------------------------------------------------------------- the model
class Mine(C.Model):
    name, conserves = 'mine', False              # conserves: True only if the math keeps the total constant (it is checked)
    dt = 0.1                                     # the settings, with the card's values
    without = ()                                 # names of the components switched off; empty = the full model
    COMPONENTS = dict(                           # every term of the math that can be removed
        growth='FILL: the term of the math this stands for',
    )

    # You inherit __init__ : self.a is a copy of the shared first world, self.khat the shared ring, self.likes the
    # shared preference. Write your own __init__ only if your state is more than one array (see the example).

    def step(self):
        """Given the world now (self.a), make the world one step later. Nothing else."""
        a = self.a                               # the OLD world: read from it, never write into it
        change = np.zeros_like(a)                # the rate of change, built term by term

        if 'growth' not in self.without:         # FILL: which term of which equation
            change += C.affinity(a, self.khat, **self.likes)        # FILL: your math

        self.a = a + self.dt * change            # forward Euler: a NEW array


# ----------------------------------------------------------------------------- replication tests
def my_first_test():
    """FILL: one thing the paper reports, or that follows from the equations."""
    m = Mine(np.zeros((32, 32)))
    for _ in range(100):
        m.step()
    return bool(np.isfinite(m.field()).all()), 'FILL: what was measured, with its number'


TESTS = [
    (my_first_test, 'FILL: the claim, and where it comes from'),
]
