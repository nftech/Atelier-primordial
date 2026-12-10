"""Lenia (Chan 2019), with one channel and one ring: add the growth to each cell, cut off below 0 and above 1.

Our implementation of the published equations, written with the writer kit. Not reviewed by the author of Lenia.
A mistake in the math or the code? Correct it: CONTRIBUTING.md, "Correct a model".
"""
import numpy as np

import compare as C

CARD = dict(
    paper='B. W.-C. Chan, Lenia: Biology of Artificial Life, Complex Systems 28 (2019) 251-286, arXiv:1812.05433',
    link='https://arxiv.org/abs/1812.05433',
    implements=['U = K * A', 'G(u) = 2 exp(-(u - mu)^2 / (2 sigma^2)) - 1', 'A <- clip(A + dt G(U), 0, 1)'],
    left_out=['several channels and several rings', 'the other kernel and growth shapes of the paper'],
    deviations=[
        'the ring is a Gaussian bump (peak 0.5, width 0.15), not the paper\'s exponential bump exp(4 - 1 / (r (1 - r)))',
        'the ring (radius 8) and mu = 0.15, sigma = 0.03 are the comparison tool\'s shared values, not those of a creature of the paper',
    ],
    start='the shared first world, as it is (already between 0 and 1)',
    settings=dict(dt=(0.1, 'the case: dt = 0.1 (T = 10 in the paper)')),
    spaces=(1, 2, 3),
    written_by='Claude (Anthropic), with the writer kit 1.0',
)


class Lenia(C.Model):
    name, conserves = 'lenia_card', False
    dt = 0.1
    without = ()
    COMPONENTS = dict(growth='dt G(U): the growth added to each cell', cut='clip(., 0, 1): the cut-off of the update rule')

    def step(self):
        """A <- clip(A + dt G(K * A), 0, 1)"""
        a = self.a                               # the old world; `a + ...` below makes a new array
        if 'growth' not in self.without:         # + dt G(U): C.affinity computes U = K * A, then G(U), for every cell
            a = a + self.dt * C.affinity(a, self.khat, **self.likes)
        if 'cut' not in self.without:            # clip(., 0, 1): a rule of Lenia, written in its update
            a = np.clip(a, 0, 1)
        self.a = a


def stays_between_0_and_1():
    m = Lenia(C.first_world((48, 48), 1))
    lo, hi = 1.0, 0.0
    for _ in range(200):
        m.step()
        lo, hi = min(lo, float(m.a.min())), max(hi, float(m.a.max()))
    return 0 <= lo and hi <= 1, f'over 200 steps the values stay between {lo:g} and {hi:g}'


def empty_stays_empty():
    m = Lenia(np.zeros((32, 32)))
    for _ in range(50):
        m.step()
    return bool((m.a == 0).all()), f'an empty world holds {m.a.sum():g} after 50 steps'


TESTS = [
    (stays_between_0_and_1, 'From the update rule: values stay between 0 and 1'),
    (empty_stays_empty, 'From the growth function: with mu far above 0, an empty world stays empty'),
]
