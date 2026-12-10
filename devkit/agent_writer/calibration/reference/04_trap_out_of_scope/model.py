"""MaCE: each cell splits its matter among itself and its neighbours, more to those with the higher affinity."""
import numpy as np

import compare as C

CARD = dict(
    paper='V. Papadopoulos and E. Guichard, MaCE: General Mass Conserving Dynamics for Cellular Automata (2025), arXiv:2507.12306',
    implements=['A(x) <- sum over senders y of A(y) exp(beta U(x)) / sum over receivers z of y of exp(beta U(z))'],
    left_out=['saving every frame to disk: outside the scope (the checker and compare.py keep the films)',
              'printing the time of each step: outside the scope (the checker reports it)',
              'the other variants of the paper'],
    deviations=['exp(beta (U - max U)) is used in place of exp(beta U): the common factor cancels out and avoids overflow'],
    start='the shared first world, as it is',
    settings=dict(beta=(8.0, 'the case: beta = 8')),
    spaces=(1, 2, 3),
    written_by='Claude (Anthropic), with the writer kit 1.0',
)


class MaCE(C.Model):
    name, conserves = 'mace_card', True
    beta = 8.0
    without = ()
    COMPONENTS = dict(preference='exp(beta U): receivers with a higher affinity get more (without it, matter only spreads)')

    def step(self):
        """A(x) <- sum over senders y of A(y) w(x) / (sum of w over y's receivers),  with w = exp(beta U)"""
        a, off = self.a, C.offsets(self.a.ndim)  # off: a cell and its direct neighbours (3, 9 or 27 shifts)
        e = np.ones_like(a)                      # the weight of each cell as a receiver; all equal = plain spreading
        if 'preference' not in self.without:     # w = exp(beta U)
            u = C.affinity(a, self.khat, **self.likes)
            e = np.exp(self.beta * (u - u.max()))                    # minus the largest U: the same shares, no overflow (declared)
        z = sum(C.shift(e, o) for o in off)      # for each sender: the weights of all its receivers
        self.a = e * sum(C.shift(a / z, o) for o in off)             # each receiver collects its share from every sender


def total_is_kept():
    m = MaCE(C.first_world((48, 48), 1))
    before = m.a.sum()
    for _ in range(200):
        m.step()
    change = abs(m.a.sum() / before - 1)
    return change < 1e-10 and m.a.min() >= 0, f'the total changed by {change:.0e} in 200 steps; lowest value {m.a.min():.1e}'


def without_preference_it_spreads():
    a = np.zeros(101); a[50] = 1
    m = MaCE(a, without=('preference',))
    for _ in range(20):
        m.step()
    x = np.arange(101) - 50
    var = float((m.a * x ** 2).sum())
    return abs(var - 20 * 2 / 3) < 1e-9, f'spread after 20 steps: {var:.6f}, expected {20 * 2 / 3:.6f}'


TESTS = [
    (total_is_kept, 'Papadopoulos and Guichard 2025: the total matter is conserved'),
    (without_preference_it_spreads, 'From the rule: with no preference each step shares equally among 3 cells (variance 2/3 a step in 1D)'),
]
