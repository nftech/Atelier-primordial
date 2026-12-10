"""The metaordial model: one update rule holding the five published models of this folder, every parameter of each.

Not a new physics: a frame. Each step applies, in this order, the operators that are switched on:

    1. Lenia (Chan 2019)                    A <- clip(A + dt_lenia G(K * A), 0, 1)
    2. asymptotic Lenia (Kawaguchi et al.)  A <- A + dt_asymptotic (T(K * A) - A),  T = (G + 1) / 2
    3. Gray-Scott (Pearson 1993)            U = A and a second substance V: dU/dt = Du lap U - U V^2 + F (1 - U),
                                            dV/dt = Dv lap V + U V^2 - (F + k) V
    4. Flow-Lenia (Plantec et al. 2023)     reintegration of A along F = (1 - alpha) grad U - alpha grad A
    5. Rouxel Lenia+ (Rouxel 2026)          the Atelier's own step at one rule and one channel: Flow-Lenia's
                                            reintegration along the engine's smoothed slope (rouxel_lenia.py)
    6. MaCE (Papadopoulos and Guichard)     A shared among each cell's neighbours, by exp(beta U)

The local operators come first (they create, cut or turn matter where it is), the three that move matter come last.
In this order the reaction meets values that Lenia's cut has just brought back between 0 and 1, which keeps the five
together finite; any order can be tried by changing step() below.

Switch one operator on and the others off, with the same settings, and the step is, number for number, the module
of that model in this folder (tests/test_modeles.py checks it for each of the six, in 1D, 2D and 3D; Rouxel Lenia+'s
module is itself checked against the sealed engine in 3D). Switch several
on and you get the mixtures nobody has published: Lenia's growth carried by Flow-Lenia's flow, asymptotic Lenia
spread by MaCE, a Gray-Scott reaction in a world that flows. Their models are what keeps this rule precise: each
of them is a limit it must reproduce exactly.

Written with the writer kit, from the five papers, without their authors' explicit permission and not reviewed by
them (README.md of this folder, "Why these models are here"). Corrections: CONTRIBUTING.md, "Correct a model".
"""
import math

import numpy as np

import compare as C

CARD = dict(
    paper='The six papers of this folder, combined: S. Rouxel, Zenodo (2026), doi:10.5281/zenodo.24926102; B. W.-C. Chan, Complex Systems 28 (2019); T. Kawaguchi, R. Suzuki, '
          'T. Arita, B. Chan, ALIFE 2021; E. Plantec, G. Hamon, M. Etcheverry, P.-Y. Oudeyer, C. Moulin-Frier, '
          'B. W.-C. Chan, ALIFE 2023; V. Papadopoulos, E. Guichard, arXiv:2507.12306 (2025); J. E. Pearson, Science 261 (1993)',
    link='https://arxiv.org/abs/1812.05433',
    implements=['each step applies, in order, the operators switched on: Lenia, asymptotic Lenia, Gray-Scott, Flow-Lenia, '
                'Rouxel Lenia+, MaCE',
                'Rouxel Lenia+: as Flow-Lenia, with the engine\'s smoothed slope, alpha = clip((A / theta)^2, 0, 1), '
                'each cell\'s matter moving by dt_rouxel F',
                'Lenia: A <- clip(A + dt_lenia G(K * A), 0, 1), G(u) = 2 exp(-(u - mu)^2 / (2 sigma^2)) - 1',
                'asymptotic Lenia: A <- A + dt_asymptotic ((G(K * A) + 1) / 2 - A)',
                'Flow-Lenia: F = (1 - alpha) grad U - alpha grad A, alpha = clip((A / crowd)^2, 0, 1); each cell\'s matter '
                'moves by dt_flow F and is laid on a square of half-width spread',
                'MaCE: A_j <- sum over i around j of A_i exp(beta U_j) / Z_i',
                'Gray-Scott: U = A, dU/dt = du lap U - U V^2 + feed (1 - U), dV/dt = dv lap V + U V^2 - (feed + kill) V'],
    left_out=['everything each model\'s own module leaves out (see its card)', 'the Atelier\'s many rules carried as genes, '
              'their competition and mutations: they run in the live world, on any base (primordial/bases.py)'],
    deviations=['the operators are applied one after the other in a fixed order (operator splitting); the order is a choice',
                'when Gray-Scott runs with another operator, A is its substance U and V starts at 1/4 where A > 0; alone, '
                'it starts as its own module does',
                'in 3D the Gray-Scott step is cut into equal sub-steps so that forward Euler stays stable (its module '
                'does not offer 3D); in 1D and 2D there is one sub-step, as in its module',
                'every model shares the ring and mu, sigma of the comparison tool, as their modules do'],
    start='the shared first world, as it is (Gray-Scott alone: as its module)',
    settings=dict(
        lenia=(1, 'switch: 1 applies Lenia\'s operator, 0 skips it'),
        asymptotic=(1, 'switch: asymptotic Lenia\'s operator'),
        flow=(1, 'switch: Flow-Lenia\'s operator'),
        rouxel=(1, 'switch: Rouxel Lenia+\'s operator (the Atelier\'s engine at one rule and one channel)'),
        mace=(1, 'switch: MaCE\'s operator'),
        gray_scott=(0, 'switch: Gray-Scott\'s operator (off by default: with Lenia\'s growth refilling U, nothing holds V '
                       'back and the numbers can blow up; its own module runs it alone)'),
        dt_lenia=(0.1, 'the Lenia module\'s dt'),
        dt_asymptotic=(0.1, 'the asymptotic Lenia module\'s dt'),
        dt_flow=(0.2, 'the Flow-Lenia module\'s dt'),
        crowd=(2.0, 'the Flow-Lenia module\'s theta_A'),
        spread=(0.65, 'the Flow-Lenia module\'s s, also Rouxel Lenia+\'s (the engine\'s SIGMA)'),
        dt_rouxel=(0.2, 'the Rouxel Lenia+ module\'s dt (the engine\'s)'),
        theta=(2.0, 'the Rouxel Lenia+ module\'s theta'),
        beta=(8.0, 'the MaCE module\'s inverse temperature'),
        du=(2e-5, 'the Gray-Scott module: paper, Du = 2 x 10^-5'),
        dv=(1e-5, 'the Gray-Scott module: paper, Dv = 10^-5'),
        length=(2.5, 'the Gray-Scott module: paper, a system of size 2.5'),
        mesh=(256, 'the Gray-Scott module: paper, 256 grid points'),
        dt_gs=(1.0, 'the Gray-Scott module: paper, time step 1'),
        feed=(0.04, 'the Gray-Scott module\'s choice of one point (F)'),
        kill=(0.06, 'the Gray-Scott module\'s choice of one point (k)'),
    ),
    spaces=(1, 2, 3),
    written_by='Claude (Anthropic), with the writer kit 1.0, for the Atelier primordial',
)


class Metaordial(C.Model):
    name, conserves = 'metaordial', False
    lenia, asymptotic, flow, rouxel, mace, gray_scott = 1, 1, 1, 1, 1, 0
    dt_lenia, dt_asymptotic, dt_flow, crowd, spread, beta = 0.1, 0.1, 0.2, 2.0, 0.65, 8.0
    dt_rouxel, theta = 0.2, 2.0
    du, dv, length, mesh, dt_gs, feed, kill = 2e-5, 1e-5, 2.5, 256, 1.0, 0.04, 0.06
    without = ()
    COMPONENTS = dict(growth='Lenia: dt G(U) added to each cell', cut='Lenia: clip(., 0, 1)',
                      target='asymptotic Lenia: + dt T(U)', decay='asymptotic Lenia: - dt A',
                      climb='Flow-Lenia: (1 - alpha) grad U, matter climbs the affinity',
                      crowd='Flow-Lenia: - alpha grad A, matter flees crowded places',
                      sobel='Rouxel Lenia+: the slope summed over the neighbouring rows, as in the engine',
                      appeal='MaCE: exp(beta U), matter goes where the affinity is higher')
    # Gray-Scott's four terms (diffusion, reaction, feed, kill) can be switched off too, by name in `without`; they are not
    # listed above because its operator is off by default, and a component listed must change the default run.

    def __init__(self, start, **settings):
        super().__init__(start, **settings)
        alone = self.gray_scott and not (self.lenia or self.asymptotic or self.flow or self.rouxel or self.mace)
        seeded = start > 0
        if alone:                                                    # as the Gray-Scott module: U = 1/2 there, 1 elsewhere
            self.a = np.where(seeded, 0.5, 1.0)
        self.v = np.where(seeded, 0.25, 0.0)                         # V = 1/4 where the world holds matter
        self.alone_gs = bool(alone)

    others = None                    # the matter of other populations this one sees (monde_partage.py); None: none

    def affinity(self, a):
        """U = G(K * A); in a shared world where populations see each other, K * (A + the others)."""
        return C.affinity(a if self.others is None else a + self.others, self.khat, **self.likes)

    # ---- 1. Lenia
    def lenia_op(self, a):
        if 'growth' not in self.without:
            a = a + self.dt_lenia * self.affinity(a)
        if 'cut' not in self.without:
            a = np.clip(a, 0, 1)
        return a

    # ---- 2. asymptotic Lenia
    def asymptotic_op(self, a):
        rate = np.zeros_like(a)
        if 'target' not in self.without:
            rate = rate + (self.affinity(a) + 1) / 2
        if 'decay' not in self.without:
            rate = rate - a
        return a + self.dt_asymptotic * rate

    # ---- 3. Flow-Lenia
    def flow_op(self, a):
        dim = a.ndim
        u = self.affinity(a)
        alpha = np.clip((a / self.crowd) ** 2, 0, 1)
        reach = 1.5 - self.spread
        move = []
        for ax in range(dim):
            f = np.zeros_like(a)
            if 'climb' not in self.without:
                f = f + (1 - alpha) * (np.roll(u, -1, ax) - np.roll(u, 1, ax)) / 2
            if 'crowd' not in self.without:
                f = f - alpha * (np.roll(a, -1, ax) - np.roll(a, 1, ax)) / 2
            move.append(np.clip(self.dt_flow * f, -reach, reach))
        new = np.zeros_like(a)
        for o in C.offsets(dim):
            share = np.ones_like(a)
            for ax in range(dim):
                x = move[ax] - o[ax]
                share = share * np.clip(np.minimum(x + self.spread, .5) - np.maximum(x - self.spread, -.5), 0, None) / (2 * self.spread)
            new = new + C.shift(a * share, o)
        return new

    # ---- 5. Rouxel Lenia+
    def slope(self, x, ax):
        if 'sobel' in self.without:
            return (np.roll(x, -1, ax) - np.roll(x, 1, ax)) / 2
        d = np.roll(x, -1, ax) - np.roll(x, 1, ax)
        for other in range(x.ndim):
            if other != ax:
                d = np.roll(d, 1, other) + 2 * d + np.roll(d, -1, other)
        return d * (.25 * 4.0 ** (3 - x.ndim))

    def rouxel_op(self, a):
        dim = a.ndim
        u = self.affinity(a)
        alpha = np.clip((a / self.theta) ** 2, 0, 1)
        reach = 1.5 - self.spread
        move = [np.clip(self.dt_rouxel * (self.slope(u, ax) * (1 - alpha) - self.slope(a, ax) * alpha), -reach, reach)
                for ax in range(dim)]
        new = np.zeros_like(a)
        for o in C.offsets(dim):
            share = np.ones_like(a)
            for ax in range(dim):
                x = move[ax] - o[ax]
                share = share * np.clip(np.minimum(x + self.spread, .5) - np.maximum(x - self.spread, -.5), 0, None) / (2 * self.spread)
            new = new + C.shift(a * share, o)
        return new

    # ---- 6. MaCE
    def mace_op(self, a):
        around = C.offsets(a.ndim)
        beta = 0.0 if 'appeal' in self.without else self.beta
        u = self.affinity(a)
        e = np.exp(beta * (u - u.max()))
        z = sum(C.shift(e, o) for o in around)
        return e * sum(C.shift(a / z, o) for o in around)

    # ---- 5. Gray-Scott
    def lap(self, x):
        dx = self.length / self.mesh
        return sum(np.roll(x, 1, ax) + np.roll(x, -1, ax) - 2 * x for ax in range(x.ndim)) / dx ** 2

    def substeps(self, ndim):
        """1 in 1D and 2D (as the Gray-Scott module); enough in 3D for forward Euler to stay stable."""
        if ndim <= 2:
            return 1
        r = max(self.du, self.dv) * self.dt_gs / (self.length / self.mesh) ** 2
        return max(1, math.ceil(r * 2 * ndim / 0.95))

    def gray_scott_op(self, u, v):
        k = self.substeps(u.ndim)
        dt, off = self.dt_gs / k, self.without
        for _ in range(k):
            du_dt, dv_dt = np.zeros_like(u), np.zeros_like(v)
            if 'diffusion' not in off:
                du_dt += self.du * self.lap(u)
                dv_dt += self.dv * self.lap(v)
            if 'reaction' not in off:
                du_dt -= u * v ** 2
                dv_dt += u * v ** 2
            if 'feed' not in off:
                du_dt += self.feed * (1 - u)
            if 'kill' not in off:
                dv_dt -= (self.feed + self.kill) * v
            u, v = u + dt * du_dt, v + dt * dv_dt
        return u, v

    def step(self):
        a = self.a
        if self.lenia:
            a = self.lenia_op(a)
        if self.asymptotic:
            a = self.asymptotic_op(a)
        if self.gray_scott:
            a, self.v = self.gray_scott_op(a, self.v)
        if self.flow:
            a = self.flow_op(a)
        if self.rouxel:
            a = self.rouxel_op(a)
        if self.mace:
            a = self.mace_op(a)
        self.a = a

    def field(self):
        """What the pictures show: V when Gray-Scott runs alone (as its module), the matter A otherwise."""
        return self.v if self.alone_gs else self.a

    def everything(self):
        return float(self.a.sum() + (self.v.sum() if self.gray_scott else 0.0))


ONLY = dict(lenia=0, asymptotic=0, flow=0, rouxel=0, mace=0, gray_scott=0)


def all_off_changes_nothing():
    start = C.first_world((32, 32), 1)
    m = Metaordial(start, **ONLY)
    for _ in range(20):
        m.step()
    return bool(np.array_equal(m.a, start)), 'with every operator off, the world after 20 steps is the start, cell for cell'


def flow_alone_conserves():
    m = Metaordial(C.first_world((40, 40), 1), **dict(ONLY, flow=1))
    before = m.a.sum()
    for _ in range(150):
        m.step()
    change = abs(m.a.sum() / before - 1)
    return change < 1e-12, f'Flow-Lenia alone: the total changed by {change:.1e} in 150 steps'


def mace_alone_conserves():
    m = Metaordial(C.first_world((40, 40), 2), **dict(ONLY, mace=1))
    before = m.a.sum()
    for _ in range(150):
        m.step()
    change = abs(m.a.sum() / before - 1)
    return change < 1e-12, f'MaCE alone: the total changed by {change:.1e} in 150 steps'


def default_stays_between_0_and_its_share():
    for shape, steps in (((256,), 600), ((64, 64), 600), ((20, 20, 20), 200)):
        m = Metaordial(C.first_world(shape, 3))
        for _ in range(steps):
            m.step()
        if not (np.isfinite(m.a).all() and m.a.min() >= 0):
            return False, f'{len(shape)}D: the numbers stop being finite or go below 0'
    return True, ('Lenia, asymptotic Lenia, Flow-Lenia, Rouxel Lenia+ and MaCE together, in 1D, 2D and 3D: finite and '
                  'never below 0 over hundreds of steps')


TESTS = [
    (all_off_changes_nothing, 'From the frame: no operator, no change'),
    (flow_alone_conserves, 'From Flow-Lenia: its operator alone moves matter, never creates or loses any'),
    (mace_alone_conserves, 'From MaCE: its operator alone moves matter, never creates or loses any'),
    (default_stays_between_0_and_its_share, 'From the frame: the default mixture stays finite and never goes below 0'),
]
