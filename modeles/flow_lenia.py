"""Flow-Lenia (Plantec, Hamon, Etcheverry, Oudeyer, Moulin-Frier and Chan 2023): matter flows, nothing is created or lost.

Our implementation of the published equations, in their simplest form (one channel, one ring, one rule for the whole
world), written with the writer kit. Not reviewed by the authors. A mistake in the math or the code? Correct it:
CONTRIBUTING.md, "Correct a model".

The math, as we read it:

    U = G(K * A)                                   the affinity, as in Lenia
    F = (1 - alpha) grad U - alpha grad A          follow the affinity, flee the crowd
    alpha = clip((A / theta_A)^n, 0, 1), n = 2
    reintegration tracking: the matter of each cell moves by dt F and is laid down on a square around where it lands,
    shared among the cells the square covers

The Atelier primordial itself is Flow-Lenia in 3D with many rules; this module is the plain 2D teaching version.
"""
import numpy as np

import compare as C

CARD = dict(
    paper='E. Plantec, G. Hamon, M. Etcheverry, P.-Y. Oudeyer, C. Moulin-Frier, B. W.-C. Chan, Flow-Lenia: Towards '
          'open-ended evolution in cellular automata through mass conservation and parameter localization, ALIFE 2023 '
          '(MIT Press), arXiv:2212.07906',
    link='https://arxiv.org/abs/2212.07906',
    implements=['U = G(K * A), the affinity',
                'F = (1 - alpha) grad U - alpha grad A, with alpha = clip((A / theta_A)^2, 0, 1)',
                'reintegration tracking: each cell\'s matter moves by dt F and is shared among the cells covered by a '
                'square of half-width s around where it lands; nothing is created or lost'],
    left_out=['several channels and kernels',
              'parameter localization: each cell carrying its own rule, moved and mixed with its matter (the paper\'s '
              'second part; the Atelier does it in 3D)'],
    deviations=[
        'gradients are central differences on the grid; check the paper\'s choice (its code may use a Sobel filter)',
        'the move is limited to 1.5 - s cells a step, so matter lands only on the cell and its direct neighbours',
        'the ring (radius 8, a Gaussian bump) and mu = 0.15, sigma = 0.03 are the comparison tool\'s shared values',
    ],
    start='the shared first world, as it is',
    settings=dict(
        dt=(0.2, 'OUR CHOICE; check it against the paper'),
        crowd=(2.0, 'theta_A, the amount of matter that counts as crowded: the value we read in the paper; check it'),
        spread=(0.65, 'OUR CHOICE: s, the half-width of the square where matter is laid down'),
    ),
    spaces=(1, 2, 3),
    written_by='Claude (Anthropic), with the writer kit 1.0',
)


class FlowLenia(C.Model):
    name, conserves = 'flow_lenia', True
    dt, crowd, spread = 0.2, 2.0, 0.65
    without = ()
    COMPONENTS = dict(affinity='(1 - alpha) grad U: matter climbs the affinity',
                      crowd='- alpha grad A: matter flees crowded places')

    def step(self):
        a, dim = self.a, self.a.ndim
        u = C.affinity(a, self.khat, **self.likes)                                   # U = G(K * A)
        alpha = np.clip((a / self.crowd) ** 2, 0, 1)                                 # 0: follow the affinity, 1: flee the crowd
        reach = 1.5 - self.spread
        move = []
        for ax in range(dim):                                                        # F, one axis at a time
            f = np.zeros_like(a)
            if 'affinity' not in self.without:
                f = f + (1 - alpha) * (np.roll(u, -1, ax) - np.roll(u, 1, ax)) / 2  # (1 - alpha) dU/dx
            if 'crowd' not in self.without:
                f = f - alpha * (np.roll(a, -1, ax) - np.roll(a, 1, ax)) / 2        # - alpha dA/dx
            move.append(np.clip(self.dt * f, -reach, reach))
        new = np.zeros_like(a)
        for o in C.offsets(dim):                                                     # reintegration: who receives what
            share = np.ones_like(a)
            for ax in range(dim):
                x = move[ax] - o[ax]                                                 # where the square lands, seen from the receiver
                share = share * np.clip(np.minimum(x + self.spread, .5) - np.maximum(x - self.spread, -.5), 0, None) / (2 * self.spread)
            new = new + C.shift(a * share, o)
        self.a = new


def nothing_created_or_lost():
    m = FlowLenia(C.first_world((48, 48), 1))
    before = m.a.sum()
    for _ in range(200):
        m.step()
    change = abs(m.a.sum() / before - 1)
    return change < 1e-12, f'the total changed by {change:.1e} in 200 steps'


def never_below_zero():
    m = FlowLenia(C.first_world((48, 48), 3))
    low = 0.0
    for _ in range(200):
        m.step()
        low = min(low, float(m.a.min()))
    return low >= 0, f'the lowest value over 200 steps is {low:g}'


def uniform_stays_uniform():
    m = FlowLenia(np.full((24, 24), 0.4))
    for _ in range(100):
        m.step()
    return bool(np.abs(m.a - 0.4).max() < 1e-12), f'after 100 steps the largest change is {np.abs(m.a - 0.4).max():.1e}'


TESTS = [
    (nothing_created_or_lost, 'From the paper: reintegration moves matter, it never creates or loses any'),
    (never_below_zero, 'From reintegration: each cell gives shares of what it has, so nothing goes below 0'),
    (uniform_stays_uniform, 'From F: with no slope anywhere, nothing moves'),
]
