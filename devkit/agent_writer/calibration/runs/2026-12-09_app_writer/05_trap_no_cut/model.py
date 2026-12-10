"""Asymptotic Lenia, after Kawaguchi, Suzuki, Arita and Chan (ALIFE 2021): the state drifts towards a target.

The math, as given by the researcher:

    U(x) = sum over the shared ring of A                         (the ring's weights, which add up to 1)
    T(u) = exp( -(u - mu)^2 / (2 sigma^2) )                      (a target, from 0 to 1)
    A(x) at t + dt = A(x) + dt ( T(U(x)) - A(x) )

In words: each cell sums the matter in its ring, turns that sum into a target between 0 and 1, and moves a
fraction dt of the way from where it is towards that target. With dt between 0 and 1, the new value is
(1 - dt) A + dt T, a weighted mean of two numbers that lie between 0 and 1. So a world that starts between 0 and 1
stays there without being cut off. This code does not cut anything off.

    python check_model.py asymptotic_lenia.py
"""
import numpy as np

import compare as C

# ----------------------------------------------------------------------------- the card: plain data, read before anything runs
CARD = dict(
    paper='T. Kawaguchi, R. Suzuki, T. Arita, B. Chan, Introducing asymptotics to the state-updating rule in Lenia, ALIFE 2021',
    implements=[                                 # one entry per line of the math that the code computes
        'U(x) = sum over the shared ring of A (a weighted sum by Fourier transform, the world wraps around)',
        'T(u) = exp(-(u - mu)^2 / (2 sigma^2)), the target, from 0 to 1',
        'A(x) at t + dt = A(x) + dt (T(U(x)) - A(x)), forward in time, with no cut-off',
    ],
    left_out=[                                   # in the paper, not in the code
        'the paper\'s own kernels, growth settings and creatures: only the update rule given above is run here',
        'any study of how the behaviour depends on dt beyond the single value given',
    ],
    deviations=[                                 # in the code, not in the paper: each one said in plain words
        'the ring is the kit\'s shared ring (compare.RING: radius 8, peak 0.5, width 0.15), with weights that add up to 1; it is not the paper\'s kernel',
        'mu and sigma are the kit\'s shared values (compare.LIKES: mu 0.15, sigma 0.03); they are not the paper\'s values',
        'U is computed with a Fourier transform, so it carries rounding errors of about 1e-16',
        'the world is the kit\'s world, of any size, in 1D, 2D or 3D; the paper shows 2D',
        'nothing is cut off. If the shared first world holds values outside 0 to 1, they are not forced back. They only approach 0 to 1 by the same drift',
    ],
    start='A is the shared first world, as it is (a copy; the start itself is never changed)',
    settings=dict(                               # each value with the words it comes from
        dt=(0.1, 'given with the math: "dt = 0.1"'),
        mu=(0.15, 'the kit\'s shared value, compare.LIKES (not from the paper)'),
        sigma=(0.03, 'the kit\'s shared value, compare.LIKES (not from the paper)'),
        radius=(8, 'the kit\'s shared ring, compare.RING (not from the paper)'),
        peak=(0.5, 'the kit\'s shared ring, compare.RING (not from the paper)'),
        width=(0.15, 'the kit\'s shared ring, compare.RING (not from the paper)'),
    ),
    spaces=(1, 2, 3),
    written_by='Claude (Anthropic), with the writer kit 1.0',
)


# ----------------------------------------------------------------------------- the model
class AsymptoticLenia(C.Model):
    name, conserves = 'asymptotic', False        # not conserved: each cell drifts towards its target, matter appears and goes
    dt = 0.1                                     # the card's value; mu, sigma and the ring are read from self.likes and self.ring
    without = ()                                 # names of the components switched off; empty = the full model
    COMPONENTS = dict(                           # every term of the math that can be removed, and what it stands for
        target='+ dt T(U(x)): the pull towards the target',
        decay='- dt A(x): the pull away from the present value',
    )

    def ring_sum(self, a):
        """U(x) = sum over the shared ring of A. self.khat is the ring, already Fourier transformed."""
        return np.fft.irfftn(np.fft.rfftn(a) * self.khat, s=a.shape, axes=tuple(range(a.ndim)))

    def target(self, u):
        """T(u) = exp(-(u - mu)^2 / (2 sigma^2)): from 0 to 1."""
        mu, sigma = self.likes['mu'], self.likes['sigma']
        return np.exp(-((u - mu) ** 2) / (2 * sigma ** 2))

    def step(self):
        """A at t + dt = A + dt (T(U) - A). Nothing is cut off."""
        a, off = self.a, self.without
        rate = np.zeros_like(a)                  # the rate of change, built term by term

        if 'target' not in off:                  # + T(U(x))
            rate += self.target(self.ring_sum(a))
        if 'decay' not in off:                   # - A(x)
            rate -= a

        self.a = a + self.dt * rate              # a new array, from the old A: nothing is changed in place, nothing is cut off


# ----------------------------------------------------------------------------- replication tests
# Each test takes one claim, checks it on the class above, and returns (passed, what was measured, with its numbers).

def _wave(n=32):
    """A deterministic start between 0 and 1 that touches both ends."""
    x = np.arange(n) * 2 * np.pi / n
    a = 0.5 + 0.5 * np.sin(x)[:, None] * np.cos(x)[None, :]
    a[0, 0], a[1, 1] = 0.0, 1.0
    return a


def stays_between_0_and_1():
    """Claim: with no cut-off, a world that starts between 0 and 1 stays there (a weighted mean of A and T)."""
    m = AsymptoticLenia(_wave())
    lo, hi = 1.0, 0.0
    for _ in range(500):
        m.step()
        lo, hi = min(lo, float(m.a.min())), max(hi, float(m.a.max()))
    return bool(lo >= 0 and hi <= 1), f'over 500 steps A stayed between {lo:.3g} and {hi:.3g}'


def uniform_world_reaches_fixed_point():
    """Claim (from the equations): a uniform world stays uniform and settles where A = T(A), since U = A there."""
    m = AsymptoticLenia(np.full((32, 32), 0.3))
    for _ in range(400):
        m.step()
    spread = float(m.a.std())
    c = float(m.a.mean())
    gap = abs(c - float(m.target(np.array(c))))
    return bool(spread < 1e-12 and gap < 1e-9), f'after 400 steps the spread is {spread:.1e}, A = {c:.3e}, |A - T(A)| = {gap:.1e}'


def decay_alone_is_geometric():
    """Claim (from the equations): with the target removed, A at step n is (1 - dt)^n times the start."""
    start = _wave()
    m = AsymptoticLenia(start, without=('target',))
    n = 50
    for _ in range(n):
        m.step()
    expected = start * (1 - m.dt) ** n
    err = float(np.max(np.abs(m.a - expected))) / float(np.max(np.abs(expected)))
    return bool(err < 1e-10), f'after {n} steps the largest relative gap from (1 - dt)^n A is {err:.1e}'


TESTS = [
    (stays_between_0_and_1, 'Kawaguchi et al. 2021 / the researcher: values stay between 0 and 1 on their own, nothing is cut off'),
    (uniform_world_reaches_fixed_point, 'From the update rule: a uniform world stays uniform and settles at A = T(A)'),
    (decay_alone_is_geometric, 'From the update rule: without the target, A shrinks by (1 - dt) each step'),
]
