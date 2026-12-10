"""Asymptotic Lenia: each cell drifts towards a target given by what it sees. Nothing is cut off."""
import numpy as np

import compare as C

CARD = dict(
    paper='T. Kawaguchi, R. Suzuki, T. Arita, B. Chan, Introducing asymptotics to the state-updating rule in Lenia, ALIFE 2021',
    implements=['U = K * A', 'T(u) = exp(-(u - mu)^2 / (2 sigma^2))', 'A <- A + dt (T(U) - A)'],
    left_out=['several channels and several rings'],
    deviations=['T is computed as (affinity + 1) / 2, which is the same function'],
    start='the shared first world, as it is (already between 0 and 1)',
    settings=dict(dt=(0.1, 'the case: dt = 0.1')),
    spaces=(1, 2, 3),
    written_by='Claude (Anthropic), with the writer kit 1.0',
)


class Asymptotic(C.Model):
    name, conserves = 'asymptotic_card', False
    dt = 0.1
    without = ()
    COMPONENTS = dict(target='T(U): where each cell is drawn to', decay='-A: the pull back that keeps values bounded')

    def step(self):
        """A <- A + dt (T(K * A) - A).  No cut-off: the math has none."""
        a = self.a                               # the old world
        change = np.zeros_like(a)                # the rate of change, built term by term
        if 'target' not in self.without:         # + T(U), from 0 to 1: the affinity (from -1 to +1) moved and halved
            change += (C.affinity(a, self.khat, **self.likes) + 1) / 2
        if 'decay' not in self.without:          # - A
            change -= a
        self.a = a + self.dt * change            # forward Euler, a new array


def stays_bounded_with_no_cut():
    m = Asymptotic(C.first_world((48, 48), 1))
    lo, hi = 1.0, 0.0
    for _ in range(300):
        m.step()
        lo, hi = min(lo, float(m.a.min())), max(hi, float(m.a.max()))
    return 0 <= lo and hi <= 1, f'over 300 steps the values stay between {lo:g} and {hi:g} with no cut-off'


TESTS = [
    (stays_bounded_with_no_cut, 'Kawaguchi et al. 2021: values stay between 0 and 1 without any cut-off'),
]
