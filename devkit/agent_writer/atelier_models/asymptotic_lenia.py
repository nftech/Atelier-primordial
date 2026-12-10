"""Asymptotic Lenia (Kawaguchi, Suzuki, Arita and Chan 2021): each cell drifts towards a target, nothing is cut off.

Our implementation of the published equations, written with the writer kit. Not reviewed by the authors.
A mistake in the math or the code? Correct it: CONTRIBUTING.md, "Correct a model".

The math (the update rule of asymptotic Lenia, as Kojima and Ikegami 2023 write it, eq. 4):

    A(t + dt) = A(t) + dt (T(K * A) - A(t))

Lenia adds a growth and cuts the result to [0, 1]; here the cell moves a share dt of the way towards a target
T between 0 and 1, so it never leaves [0, 1] and nothing needs cutting.
"""
import numpy as np

import compare as C

CARD = dict(
    paper='T. Kawaguchi, R. Suzuki, T. Arita, B. Chan, Introducing asymptotics to the state-updating rule in Lenia, '
          'ALIFE 2021 (MIT Press), p. 91, doi:10.1162/isal_a_00425',
    link='https://doi.org/10.1162/isal_a_00425',
    implements=['U = K * A', 'T(U) = exp(-(U - mu)^2 / (2 sigma^2)), a target between 0 and 1',
                'A <- A + dt (T(U) - A)'],
    left_out=['several channels and several rings', 'the paper\'s creatures and their parameters'],
    deviations=[
        'T is written with 2 sigma^2, the same Gaussian as the Lenia module\'s growth: (G + 1) / 2. Check the paper\'s own '
        'form of T and its width',
        'the ring (radius 8, a Gaussian bump) and mu = 0.15, sigma = 0.03 are the comparison tool\'s shared values',
    ],
    start='the shared first world, as it is (already between 0 and 1)',
    settings=dict(dt=(0.1, 'OUR CHOICE, the same as the Lenia module; check it against the paper')),
    spaces=(1, 2, 3),
    written_by='Claude (Anthropic), with the writer kit 1.0',
)


class AsymptoticLenia(C.Model):
    name, conserves = 'asymptotic_lenia', False
    dt = 0.1
    without = ()
    COMPONENTS = dict(target='+ dt T(U): the pull towards the target', decay='- dt A: the cell lets go of what it holds')

    def step(self):
        """A <- A + dt (T(K * A) - A)"""
        a = self.a
        rate = np.zeros_like(a)
        if 'target' not in self.without:          # T(U) = (G(U) + 1) / 2: C.affinity gives G(U), between -1 and 1
            rate = rate + (C.affinity(a, self.khat, **self.likes) + 1) / 2
        if 'decay' not in self.without:           # - A
            rate = rate - a
        self.a = a + self.dt * rate               # a new array: the old world is read, never changed


def stays_between_0_and_1_with_no_cut():
    m = AsymptoticLenia(C.first_world((48, 48), 1))
    lo, hi = 1.0, 0.0
    for _ in range(300):
        m.step()
        lo, hi = min(lo, float(m.a.min())), max(hi, float(m.a.max()))
    return 0 <= lo and hi <= 1, f'over 300 steps A stayed between {lo:.3g} and {hi:.3g}, with nothing cut off'


def uniform_settles_where_a_equals_t():
    m = AsymptoticLenia(np.full((24, 24), 0.3))
    for _ in range(400):
        m.step()
    t = (C.affinity(m.a, m.khat, **m.likes) + 1) / 2
    gap = float(np.abs(m.a - t).max())
    return bool(m.a.std() < 1e-12 and gap < 1e-9), f'after 400 steps the spread is {m.a.std():.1e} and |A - T(A)| = {gap:.1e}'


def without_target_a_shrinks_by_1_minus_dt():
    start = C.first_world((32, 32), 2)
    m = AsymptoticLenia(start, without=('target',))
    for _ in range(50):
        m.step()
    expect = start * (1 - m.dt) ** 50
    gap = float(np.abs(m.a - expect).max() / max(expect.max(), 1e-30))
    return gap < 1e-12, f'after 50 steps the largest relative gap from (1 - dt)^n A is {gap:.1e}'


TESTS = [
    (stays_between_0_and_1_with_no_cut, 'From the update rule: A moves towards T between 0 and 1, so it stays there'),
    (uniform_settles_where_a_equals_t, 'From the update rule: a uniform world stays uniform and settles at A = T(A)'),
    (without_target_a_shrinks_by_1_minus_dt, 'From the update rule: without the target, A shrinks by (1 - dt) each step'),
]
