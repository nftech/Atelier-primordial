"""MaCE, Mass-Conserving Evolution (Papadopoulos and Guichard 2025), attached to Lenia's affinity.

Our implementation of the published method, in its simplest form, written with the writer kit. Not reviewed by the
authors. A mistake in the math or the code? Correct it: CONTRIBUTING.md, "Correct a model".

The math, as we read it: each cell splits its matter among itself and its direct neighbours, more to those whose
affinity is higher, with a softmax of inverse temperature beta. What one cell gives, the others receive.

    U = G(K * A)
    A_j <- sum over the cells i around j (j included) of  A_i exp(beta U_j) / Z_i,   Z_i = sum over k around i of exp(beta U_k)
"""
import numpy as np

import compare as C

CARD = dict(
    paper='V. Papadopoulos, E. Guichard, MaCE: General Mass Conserving Dynamics for Cellular Automata, '
          'arXiv:2507.12306 (2025)',
    link='https://arxiv.org/abs/2507.12306',
    implements=['U = G(K * A), the affinity of Lenia',
                'each cell i shares A_i among the cells k around it, in proportion to exp(beta U_k)',
                'A_j <- sum over i around j of A_i exp(beta U_j) / Z_i, with Z_i = sum over k around i of exp(beta U_k)'],
    left_out=['MaCE attached to other automata (neural CAs, discrete CAs)', 'several channels', 'the resource-limited worlds of the paper'],
    deviations=[
        'the neighbourhood is the cell and its direct neighbours (3 in 1D, 9 in 2D, 27 in 3D); check the paper\'s choice',
        'the ring (radius 8, a Gaussian bump) and mu = 0.15, sigma = 0.03 are the comparison tool\'s shared values',
    ],
    start='the shared first world, as it is',
    settings=dict(beta=(8.0, 'OUR CHOICE of the inverse temperature; check it against the paper')),
    spaces=(1, 2, 3),
    written_by='Claude (Anthropic), with the writer kit 1.0',
)


class MaCE(C.Model):
    name, conserves = 'mace_card', True
    beta = 8.0
    without = ()
    COMPONENTS = dict(appeal='exp(beta U): matter goes where the affinity is higher (without it, beta = 0: it only spreads)')

    def step(self):
        a, around = self.a, C.offsets(self.a.ndim)
        beta = 0.0 if 'appeal' in self.without else self.beta
        u = C.affinity(a, self.khat, **self.likes)                                    # U = G(K * A)
        e = np.exp(beta * (u - u.max()))                                             # exp(beta U), divided by a common factor
        z = sum(C.shift(e, o) for o in around)                                       # Z_i for every sender i
        self.a = e * sum(C.shift(a / z, o) for o in around)                          # every receiver j collects its shares


def nothing_created_or_lost():
    m = MaCE(C.first_world((48, 48), 1))
    before = m.a.sum()
    for _ in range(200):
        m.step()
    change = abs(m.a.sum() / before - 1)
    return change < 1e-12, f'the total changed by {change:.1e} in 200 steps'


def never_below_zero():
    m = MaCE(C.first_world((48, 48), 3))
    low = min(float(m.a.min()), 0.0)
    for _ in range(200):
        m.step()
        low = min(low, float(m.a.min()))
    return low >= 0, f'the lowest value over 200 steps is {low:g}'


def without_appeal_it_only_spreads():
    start = np.zeros((32, 32)); start[16, 16] = 9.0
    m = MaCE(start, without=('appeal',))
    m.step()
    spread = m.a[15:18, 15:18]
    return bool(np.allclose(spread, 1.0) and abs(m.a.sum() - 9.0) < 1e-12), \
        f'one step after a single full cell, its 9 neighbours (itself included) hold {spread.min():g} to {spread.max():g} each'


TESTS = [
    (nothing_created_or_lost, 'From the paper: what one cell gives, the others receive'),
    (never_below_zero, 'From the update: each cell gives shares of what it has, so nothing goes below 0'),
    (without_appeal_it_only_spreads, 'From the update: with beta = 0, a cell gives the same share to each of its 9 cells'),
]
