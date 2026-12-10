"""Rouxel Lenia+ at one rule (Rouxel 2026): the Atelier primordial's own engine, at one rule and one channel.

Written with the writer kit, by the Atelier, from its own engine (primordial/univers3d.py, sealed), so that it can
sit beside the published models and inside the metaordial model. A mistake? Correct it: CONTRIBUTING.md.

The math, as the engine does it, with one rule and one channel:

    U = G(K * A)                                   the affinity, as in Lenia
    F = (1 - alpha) S(U) - alpha S(A)              follow the affinity, flee the crowd, as in Flow-Lenia
    alpha = clip((A / theta)^2, 0, 1)
    S = the slope summed over the neighbouring rows (the 3D Sobel filter / 4 of the engine: on a ramp it is eight
        times the plain central difference); in 1D and 2D the same filter, scaled so that a ramp gives the same slope
    reintegration: the matter of each cell moves by dt F (at most 1.5 - s cells) and is laid down on a square of
    half-width s around where it lands

At one rule and one channel, this is the engine's step exactly (checked number for number in 3D against the sealed
engine: tests/test_modeles.py). Without its smoothed slope (component `sobel`), it is the Flow-Lenia card of this
folder, number for number. What makes Rouxel Lenia+ itself is left out here, because it needs many rules: each cell
carries a rule (its genes P and Q), matter that meets competes for the cell (beta x sent x defence + chance), rules
mutate, and the world has CRISPR, food, heat, light, terrain and kingdoms. Those run in the live world, where every
law of this folder can now run beside it (the base of the world, the laws per spot: primordial/bases.py).
"""
import numpy as np

import compare as C

CARD = dict(
    paper='S. Rouxel, A three-dimensional Flow-Lenia laboratory with sealed protocols: an effect found twice and not '
          'confirmed by a third pre-registered test, several negative results, and open observations, Version 3, '
          'Zenodo (2026), doi:10.5281/zenodo.24926102',
    link='https://doi.org/10.5281/zenodo.24926102',
    implements=['U = G(K * A), the affinity',
                'F = (1 - alpha) S(U) - alpha S(A), with alpha = clip((A / theta)^2, 0, 1) and S the engine\'s smoothed slope',
                'reintegration: each cell\'s matter moves by dt F and is shared among the cells covered by a square of '
                'half-width s around where it lands; nothing is created or lost'],
    left_out=['several rules carried by the cells (genes P and Q), their competition for a cell (beta x sent x defence '
              '+ Gumbel chance) and their mutations: they need many rules, and run in the live world',
              'three channels, several shell kernels per world',
              'CRISPR, food, heat, light, terrain, kingdoms, gravity, the paddle'],
    deviations=[
        'the ring (radius 8, a Gaussian bump) and mu = 0.15, sigma = 0.03 are the comparison tool\'s shared values; '
        'the engine uses its own shell kernels, read from each world',
        'theta = 2: the value shared with the Flow-Lenia card here; each world of the engine has its own',
        'in 1D and 2D the engine\'s 3D filter is used along the axes there are, scaled to give the same slope on a ramp',
    ],
    start='the shared first world, as it is',
    settings=dict(
        dt=(0.2, 'the engine\'s time step (flowlenia.DT)'),
        theta=(2.0, 'the amount of matter that counts as crowded; each world of the engine has its own'),
        spread=(0.65, 'the engine\'s half-width of the square where matter is laid down (flowlenia.SIGMA)'),
    ),
    spaces=(1, 2, 3),
    written_by='Claude (Anthropic), with the writer kit 1.0, for the owner of the Atelier primordial',
)


def smoothed_slope(x, ax):
    """The engine's slope along ax: the central difference, summed over the neighbouring rows (weights 1, 2, 1 along
    every other axis), times 0.25 in 3D; in fewer dimensions scaled so that a ramp gives the same slope."""
    d = np.roll(x, -1, ax) - np.roll(x, 1, ax)
    for other in range(x.ndim):
        if other != ax:
            d = np.roll(d, 1, other) + 2 * d + np.roll(d, -1, other)
    return d * (.25 * 4.0 ** (3 - x.ndim))


class RouxelLenia(C.Model):
    name, conserves = 'rouxel_lenia', True
    dt, theta, spread = 0.2, 2.0, 0.65
    without = ()
    COMPONENTS = dict(sobel='the slope summed over the neighbouring rows, as in the engine (without it: Flow-Lenia, '
                            'number for number)')

    def slope(self, x, ax):
        if 'sobel' in self.without:
            return (np.roll(x, -1, ax) - np.roll(x, 1, ax)) / 2
        return smoothed_slope(x, ax)

    def step(self):
        a, dim = self.a, self.a.ndim
        u = C.affinity(a, self.khat, **self.likes)                                   # U = G(K * A)
        alpha = np.clip((a / self.theta) ** 2, 0, 1)
        reach = 1.5 - self.spread
        move = [np.clip(self.dt * (self.slope(u, ax) * (1 - alpha) - self.slope(a, ax) * alpha), -reach, reach)
                for ax in range(dim)]
        new = np.zeros_like(a)
        for o in C.offsets(dim):                                                     # reintegration: who receives what
            share = np.ones_like(a)
            for ax in range(dim):
                x = move[ax] - o[ax]
                share = share * np.clip(np.minimum(x + self.spread, .5) - np.maximum(x - self.spread, -.5), 0, None) / (2 * self.spread)
            new = new + C.shift(a * share, o)
        self.a = new


def nothing_created_or_lost():
    m = RouxelLenia(C.first_world((48, 48), 1))
    before = m.a.sum()
    for _ in range(200):
        m.step()
    change = abs(m.a.sum() / before - 1)
    return change < 1e-12, f'the total changed by {change:.1e} in 200 steps'


def without_its_slope_it_is_flow_lenia():
    start = C.first_world((40, 40), 2)
    a, b = RouxelLenia(start, without=('sobel',)), C.Flow(start)                  # the comparison tool's Flow-Lenia
    for _ in range(50):
        a.step(), b.step()
    gap = float(np.abs(a.a - b.a).max())
    return gap < 1e-12, f'largest difference with Flow-Lenia after 50 steps: {gap:.1e}'


def ramp_gives_the_same_slope_in_every_dimension():
    out = []
    for shape in ((32,), (32, 8), (32, 8, 8)):
        x = np.zeros(shape) + np.arange(32).reshape((32,) + (1,) * (len(shape) - 1)) * .01
        out.append(float(smoothed_slope(x, 0)[16].mean()))
    same = max(out) - min(out) < 1e-12
    return same, f'slope of a ramp of 0.01 per cell in 1D, 2D, 3D: {", ".join(f"{v:.4f}" for v in out)}'


TESTS = [
    (nothing_created_or_lost, 'From reintegration: matter moves, it is never created or lost'),
    (without_its_slope_it_is_flow_lenia, 'From the math above: the only difference with Flow-Lenia here is the slope'),
    (ramp_gives_the_same_slope_in_every_dimension, 'From the scaling of the filter: one slope, whatever the dimension'),
]
