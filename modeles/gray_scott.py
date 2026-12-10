"""Gray-Scott reaction and diffusion, as simulated by Pearson (1993): two substances, U feeds V, V decays.

Our implementation of the published equations. Not reviewed by the author. A mistake? CONTRIBUTING.md, "Correct a model".

A worked example of the writer kit: a model that is NOT a Lenia, with two substances, brought into the Atelier's
comparison tool from its paper's math. Every line of the math has its line of code, with a comment that says which.

    python check_model.py gray_scott.py

The math (Pearson 1993, equation 2):

    dU/dt = Du lap(U)  -  U V^2  +  F (1 - U)
    dV/dt = Dv lap(V)  +  U V^2  -  (F + k) V

In words: both substances spread. Where one U meets two V, the U becomes a third V. U is fed in from outside,
towards the value 1. V is removed at a steady rate.
"""
import numpy as np

import compare as C

# ----------------------------------------------------------------------------- the card: plain data, read before anything runs
CARD = dict(
    paper='J. E. Pearson, Complex Patterns in a Simple System, Science 261 (1993) 189; arXiv:patt-sol/9304003',
    link='https://arxiv.org/abs/patt-sol/9304003',
    implements=[                                 # one entry per line of the math that the code computes
        'eq. 2, first line:  dU/dt = Du lap(U) - U V^2 + F (1 - U)',
        'eq. 2, second line: dV/dt = Dv lap(V) + U V^2 - (F + k) V',
        'forward Euler in time, finite differences in space, a world that wraps around (as the paper says)',
        'start: U = 1, V = 0 everywhere, except a region set to U = 1/2, V = 1/4',
    ],
    left_out=[                                   # in the paper, not in the code
        'the +-1 % random noise added to the start',
        'the map of patterns over F and k (figure 3): one point only is run here',
    ],
    deviations=[                                 # in the code, not in the paper: each one said in plain words
        'the world is smaller than the paper\'s 256 x 256 mesh; the size of a cell (2.5 / 256) is kept',
        'the region set to (1/2, 1/4) is where the shared first world holds matter, not a 20 x 20 square in the centre',
        '1D is the same equations on a line; the paper shows 2D only',
        '3D is not offered: with these settings forward Euler is unstable there (Du dt / dx^2 = 0.21 > 1/6)',
    ],
    start='cells where the shared first world is above 0 get U = 1/2, V = 1/4; all others get U = 1, V = 0',
    settings=dict(                               # each value with the words it comes from
        du=(2e-5, 'paper: "Du = 2 x 10^-5"'),
        dv=(1e-5, 'paper: "Dv = 10^-5"'),
        length=(2.5, 'paper: the system size is 2.5 x 2.5'),
        mesh=(256, 'paper: 256 x 256 grid points'),
        dt=(1.0, 'paper: the time step used is 1'),
        feed=(0.04, 'OUR CHOICE of one point; check it against the paper\'s figure 3'),
        kill=(0.06, 'OUR CHOICE of one point; check it against the paper\'s figure 3'),
    ),
    spaces=(1, 2),                               # see the last deviation: no 3D
    written_by='Claude (Anthropic), with the writer kit 1.0, checked by hand by the author of the kit',
)


# ----------------------------------------------------------------------------- the model
class GrayScott(C.Model):
    name, conserves = 'gray_scott', False        # not conserved: matter is fed in and removed
    du, dv, length, mesh, dt, feed, kill = 2e-5, 1e-5, 2.5, 256, 1.0, 0.04, 0.06     # the card's values, same order
    without = ()                                 # names of the components switched off; empty = the full model
    COMPONENTS = dict(                           # every term of the math that can be removed, and what it stands for
        diffusion='Du lap(U) and Dv lap(V): both substances spread',
        reaction='U V^2: one U and two V make three V',
        feed='F (1 - U): U is fed in, towards 1',
        kill='(F + k) V: V is removed',
    )

    def __init__(self, start, **settings):
        """Turn the shared first world into this model's two substances (the card's `start`)."""
        super().__init__(start, **settings)      # keeps a copy of the start in self.a, and stores any setting given
        seeded = start > 0                       # True where the shared world holds matter
        self.u = np.where(seeded, 0.5, 1.0)      # U = 1/2 there, 1 elsewhere    (new arrays: `start` is never changed)
        self.v = np.where(seeded, 0.25, 0.0)     # V = 1/4 there, 0 elsewhere

    def lap(self, x):
        """lap(x) ~ sum over the axes of (x[i - 1] + x[i + 1] - 2 x[i]) / dx^2      (recipe 3 of math_recipes.py)

        np.roll(x, 1, ax) is the neighbour before, np.roll(x, -1, ax) the neighbour after; the world wraps around.
        The loop over the axes makes the same line work on a line and on a plane.
        """
        dx = self.length / self.mesh             # the size of one cell: 2.5 / 256
        return sum(np.roll(x, 1, ax) + np.roll(x, -1, ax) - 2 * x for ax in range(x.ndim)) / dx ** 2

    def step(self):
        """One step of forward Euler: new = old + dt * (rate of change).      (recipe 4)"""
        u, v, off = self.u, self.v, self.without
        du_dt, dv_dt = np.zeros_like(u), np.zeros_like(v)        # the rates of change, built term by term

        if 'diffusion' not in off:               # Du lap(U)   and   Dv lap(V)
            du_dt += self.du * self.lap(u)
            dv_dt += self.dv * self.lap(v)
        if 'reaction' not in off:                # - U V^2  for U,   + U V^2  for V: what U loses, V gains
            du_dt -= u * v ** 2
            dv_dt += u * v ** 2
        if 'feed' not in off:                    # + F (1 - U)
            du_dt += self.feed * (1 - u)
        if 'kill' not in off:                    # - (F + k) V
            dv_dt -= (self.feed + self.kill) * v

        # both updates use the OLD u and v (read above), and make new arrays: nothing is changed in place  (recipe 12)
        self.u, self.v = u + self.dt * du_dt, v + self.dt * dv_dt

    def field(self):
        """What the measures look at: V, the substance that makes the patterns."""
        return self.v

    def everything(self):
        """All the matter there is: U and V together. Used to report how much the total changes."""
        return (self.u + self.v).sum()


# ----------------------------------------------------------------------------- replication tests
# Each test takes one claim, checks it on the class above, and returns (passed, what was measured, with its numbers).

def trivial_state_stays():
    """Claim: U = 1, V = 0 is a steady state. An empty shared world gives exactly that start."""
    m = GrayScott(np.zeros((32, 32)))
    for _ in range(500):
        m.step()
    return bool((m.u == 1).all() and (m.v == 0).all()), f'after 500 steps U is between {m.u.min():g} and {m.u.max():g}, V between {m.v.min():g} and {m.v.max():g}'


def reaction_only_moves_matter():
    """Claim: add the two equations with F = k = 0 and the reaction terms cancel, so U + V only spreads."""
    start = np.zeros((48, 48)); start[14:34, 14:34] = 1
    m = GrayScott(start, without=('feed', 'kill'))
    before = m.everything()
    for _ in range(500):
        m.step()
    change = abs(m.everything() / before - 1)
    return change < 1e-12, f'U + V changed by {change:.0e} in 500 steps'


def a_pattern_forms():
    """Claim: a finite perturbation makes a pattern. We check only that V neither vanishes nor fills the world."""
    start = np.zeros((64, 64)); start[22:42, 22:42] = 1                              # the paper's 20 x 20 square, on a smaller world
    m = GrayScott(start)
    for _ in range(4000):
        m.step()
    v = m.v
    share = float((v > 0.1).mean())                                                  # the share of cells where V is present
    return bool(0.02 < share < 0.9 and v.std() > 0.05), f'after 4000 steps V is above 0.1 in {100 * share:.0f} % of the cells (neither gone nor everywhere)'


TESTS = [
    (trivial_state_stays, 'Pearson 1993: the state U = 1, V = 0 is a steady state'),
    (reaction_only_moves_matter, 'From eq. 2: with no feed and no removal, U + V is conserved'),
    (a_pattern_forms, 'Pearson 1993: a finite perturbation makes a pattern that neither dies nor fills the world (we check only that)'),
]
