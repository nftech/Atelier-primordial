"""Five ways to make matter behave, side by side, over time.

    python compare.py --space 2d --size 64 --steps 200 --seed 1
    python compare.py --space 3d --size 16 --steps 100 --kit PATH_TO_THE_ATELIER_KIT

All five models start the same way: every cell looks at a ring of cells around it and gets one number,
"how much do I like it here" (the affinity). They differ only in what they do with that number.

    lenia        add it to the cell, cut off below 0 and above 1            (Chan 2019)
    asymptotic   drift towards a target given by it, nothing is cut off     (Kawaguchi et al. 2021)
    flow         slide the matter up its slope, nothing is created or lost  (Plantec et al. 2023)
    mace         share the matter among neighbours in proportion to it      (Papadopoulos & Guichard 2025)
    atelier      Flow-Lenia in 3D where rules are genes, with an ecosystem  (the Atelier primordial kit, 3D only)
    atelier_crispr, atelier_crispr_no_births, atelier_random_births
                 the same world and seed in the three other versions of the lab's Study 6

The first four are written here from the published equations, in their simplest form: one kind of matter, one
ring, one rule for the whole world. They are teaching versions, not the authors' code. The fifth is the kit's own
engine, used as it is.

Space is 1D, 2D or 3D. Time is the fourth dimension: each run keeps its film (the world at every sampled step)
and the same three measures, so the models can be compared step by step.

TO ADD YOUR MODEL: write a class with the three methods of `Model` below and add it to MODELS. That is the whole
contract: given the world now, make the world one step later.

NumPy only. Matplotlib is used for the chart if it is installed. MIT licence.
"""
import argparse
import csv
import itertools
import json
import sys
from pathlib import Path

import numpy as np

# ----------------------------------------------------------------------------- what all the models share
RING = dict(radius=8, peak=0.5, width=0.15)      # the ring a cell looks at: its radius in cells, where it peaks, how wide
LIKES = dict(mu=0.15, sigma=0.03)                # the amount of matter in the ring that a cell likes best, and how picky it is


def ring_hat(shape, radius, peak, width):
    """The ring, ready for a fast sum over every cell at once (Fourier transform). Works in any dimension."""
    axes = [np.minimum(np.arange(n), n - np.arange(n)) for n in shape]              # distance along each axis, world wraps around
    r = np.sqrt(sum(g.astype(float) ** 2 for g in np.meshgrid(*axes, indexing='ij'))) / radius
    k = np.exp(-((r - peak) ** 2) / (2 * width ** 2)) * (r <= 1)
    return np.fft.rfftn(k / k.sum())


def affinity(a, khat, mu, sigma):
    """For every cell: how much it likes what it sees in its ring, from -1 (not at all) to +1 (just right)."""
    seen = np.fft.irfftn(np.fft.rfftn(a) * khat, s=a.shape, axes=tuple(range(a.ndim)))
    return 2 * np.exp(-((seen - mu) ** 2) / (2 * sigma ** 2)) - 1


def offsets(dim):
    """A cell and its direct neighbours: 3 in 1D, 9 in 2D, 27 in 3D."""
    return list(itertools.product((-1, 0, 1), repeat=dim))


def shift(a, o):
    return np.roll(a, o, axis=tuple(range(a.ndim)))


class Model:
    """The contract. A model holds a world and knows how to move it one step."""
    name, conserves = 'model', False

    def __init__(self, start, ring=None, likes=None, **settings):
        """start: the first world, an array of matter per cell (1D, 2D or 3D), the same for every model.
        ring and likes replace the shared defaults; any other setting (dt, beta...) replaces the model's own."""
        self.a = start.copy()
        self.ring, self.likes = dict(RING, **(ring or {})), dict(LIKES, **(likes or {}))
        self.khat = ring_hat(start.shape, **self.ring)
        for k, v in settings.items():
            setattr(self, k, v)

    def step(self):
        """Make the world one step later."""
        raise NotImplementedError

    def field(self):
        """The matter in every cell, as one array."""
        return self.a


# ----------------------------------------------------------------------------- the four published models
class Lenia(Model):
    name, dt = 'lenia', 0.1

    def step(self):
        self.a = np.clip(self.a + self.dt * affinity(self.a, self.khat, **self.likes), 0, 1)


class Asymptotic(Model):
    name, dt = 'asymptotic', 0.1

    def step(self):
        target = (affinity(self.a, self.khat, **self.likes) + 1) / 2                     # between 0 and 1, so nothing needs cutting
        self.a = self.a + self.dt * (target - self.a)


class Flow(Model):
    """Matter slides up the slope of the affinity, and away from crowded places. Then it is laid down again."""
    name, conserves = 'flow', True
    dt, crowd, spread = 0.2, 2.0, 0.65           # time step, the amount of matter that counts as crowded, half-width of the deposit

    def step(self):
        a, dim = self.a, self.a.ndim
        u = affinity(a, self.khat, **self.likes)
        push = np.clip((a / self.crowd) ** 2, 0, 1)                                 # 0: follow the affinity, 1: flee the crowd
        move = []
        for ax in range(dim):
            slope_u = (np.roll(u, -1, ax) - np.roll(u, 1, ax)) / 2
            slope_a = (np.roll(a, -1, ax) - np.roll(a, 1, ax)) / 2
            move.append(np.clip(self.dt * ((1 - push) * slope_u - push * slope_a), -(1.5 - self.spread), 1.5 - self.spread))
        new = np.zeros_like(a)
        for o in offsets(dim):                                                      # each cell lays its matter on a small box around where it lands
            share = np.ones_like(a)
            for ax in range(dim):
                x = move[ax] - o[ax]                                                # centre of the box, seen from the receiving cell
                share = share * np.clip(np.minimum(x + self.spread, .5) - np.maximum(x - self.spread, -.5), 0, None) / (2 * self.spread)
            new += shift(a * share, o)
        self.a = new


class MaCE(Model):
    """Each cell splits its matter among itself and its neighbours, more to those with the higher affinity."""
    name, conserves = 'mace', True
    beta = 8.0                                   # 0: matter only spreads. Large: all of it goes to the best neighbour.

    def step(self):
        a, off = self.a, offsets(self.a.ndim)
        u = affinity(a, self.khat, **self.likes)
        e = np.exp(self.beta * (u - u.max()))                                       # the appeal of each cell (a common factor cancels out)
        z = sum(shift(e, o) for o in off)                                           # for each sender: the appeal of all its receivers
        self.a = e * sum(shift(a / z, o) for o in off)                              # each receiver collects its share from every sender


# ----------------------------------------------------------------------------- the fifth: the Atelier's own engine, untouched
ARMS = dict(S=('atelier', 'no CRISPR'),
            C=('atelier_crispr', 'the simulated CRISPR'),
            M=('atelier_crispr_no_births', 'the same CRISPR, but its repair cannot create a new rule'),
            T=('atelier_random_births', 'no CRISPR, but as many new rules born at random, at the same steps as in C'))
_SCHEDULE = {}                                   # what C did, kept for T (T must run after C, as in the lab's Study 6)


def atelier(kit, seed, arm='S', world=0):
    """The kit's engine, in one of the four versions of the lab's Study 6. Same world and same seed for all four,
    so they start identical and differ by one thing."""
    if str(Path(kit).resolve()) not in sys.path:
        sys.path.insert(0, str(Path(kit).resolve()))
    from primordial import univers3d, temoin_ajouts
    from primordial.app import vivant
    crispr = {'S': None, 'C': {}, 'M': {'ajout': 0.}, 'T': None}[arm]
    settings = dict(vivant.presets()[world][1], seed=seed, crispr=crispr)

    class Atelier(Model):
        name, conserves = ARMS[arm][0], True

        def __init__(self, start):
            self.u = univers3d.Universe(settings, n=start.shape[0])                 # it makes its own start: genes, kingdoms, food, heat
            if arm == 'T':
                self.u.crispr = temoin_ajouts.Insertions(_SCHEDULE[(seed, world, start.shape[0])], seed=seed)
            self.key = (seed, world, start.shape[0])

        def step(self):
            self.u.step()

        def field(self):
            return self.u.A.sum(axis=0)

        def everything(self):
            return self.u.total()                                                   # matter + food + heat: this is what is conserved

        def rules(self):
            """The lab's measure of variety: the effective number of rules, exp(-sum p ln p), p = each rule's share of the matter."""
            p = np.asarray(self.u.shares(), float)
            p = p[p > 0]
            return float(np.exp(-(p * np.log(p)).sum())) if p.size else 0.0

        def finish(self):
            if arm == 'C':
                _SCHEDULE[self.key] = temoin_ajouts.schedule_of(self.u.crispr.events)
    return Atelier


MODELS = [Lenia, Asymptotic, Flow, MaCE]


# ----------------------------------------------------------------------------- the same start and the same measures for everyone
def first_world(shape, seed):
    """A few random blobs of matter. Every model gets exactly this."""
    rng = np.random.default_rng(seed)
    grid = np.meshgrid(*[np.arange(n) for n in shape], indexing='ij')
    a = np.zeros(shape)
    for _ in range(3):
        centre = [rng.integers(0, n) for n in shape]
        d = [np.minimum(abs(g - c), n - abs(g - c)) for g, c, n in zip(grid, centre, shape)]
        a = np.maximum(a, (np.sqrt(sum(x.astype(float) ** 2 for x in d)) <= RING['radius']) * rng.random(shape))
    return a


def bodies(a, times=2.0):
    """Pieces of matter that hold together: how many, and the share of the matter in the biggest one.
    A cell belongs to a body when it holds at least twice the world's own average. The cut follows each world,
    so it means the same thing in a model where matter is a stock and in one where it is a value from 0 to 1."""
    solid = a > times * a.mean()
    if not solid.any():
        return 0, 0.0
    lab = np.where(solid, np.arange(a.size).reshape(a.shape) + 1, 0)
    while True:                                                                     # neighbours pass each other the largest label until all agree
        new = lab
        for ax in range(a.ndim):
            for s in (1, -1):
                new = np.maximum(new, np.where(solid, np.roll(new, s, ax), 0))
        if (new == lab).all():
            break
        lab = new
    names, inv = np.unique(lab[solid], return_inverse=True)
    weight = np.bincount(inv, weights=a[solid])
    return len(names), float(weight.max() / a.sum())


def centre(a):
    """Where the matter is, on a world that wraps around (one angle per axis)."""
    out = []
    for ax, n in enumerate(a.shape):
        w = a.sum(axis=tuple(i for i in range(a.ndim) if i != ax))
        ang = 2 * np.pi * np.arange(n) / n
        out.append(np.arctan2((w * np.sin(ang)).sum(), (w * np.cos(ang)).sum()) * n / (2 * np.pi))
    return np.array(out)


def run(model, steps, every):
    """Play one model and keep its film and its measures."""
    rows, film, before = [], [], None
    for t in range(steps + 1):
        if t % every == 0:
            a = model.field()
            n, biggest = bodies(a)
            c = centre(a) if a.sum() > 0 else None
            speed = 0.0
            if before is not None and c is not None:
                d = (c - before + np.array(a.shape) / 2) % np.array(a.shape) - np.array(a.shape) / 2
                speed = float(np.sqrt((d ** 2).sum()) / every)
            before = c
            rows.append(dict(model=model.name, step=t, matter=float(a.sum()),
                             everything=float(model.everything()) if hasattr(model, 'everything') else float(a.sum()),
                             bodies=n, biggest_share=round(biggest, 4), drift=round(speed, 5),
                             contrast=round(float(a.std() / a.mean()), 4) if a.mean() > 0 else 0.0,
                             rules_effective=round(model.rules(), 4) if hasattr(model, 'rules') else ''))
            film.append(a.astype(np.float32))
        model.step()
    return rows, np.stack(film)


def steadiness(rows):
    """Homeostasis, roughly: over the second half of the run, how steady the biggest body's share stays (1 = perfectly steady)."""
    y = np.array([r['biggest_share'] for r in rows[len(rows) // 2:]], float)
    return float(max(0.0, 1 - y.std() / y.mean())) if y.mean() > 0 else 0.0


# What each measure speaks to, in the words of the field (Bert Chan's AI & ALife Glossary: English / 中文 / 日本語).
FRAME = {
    'matter':          ('conservation (not in the glossary: a property of the model, checked here)', '', ''),
    'contrast':        ('Self-Organization', '自组织', '自己組織化'),
    'bodies':          ('Self-Organization, Self-Replication (a rising count is only a hint)', '自组织 / 自我复制', '自己組織化 / 自己複製'),
    'biggest_share':   ('Homeostasis', '稳态', '恒常性'),
    'drift':           ('movement of the whole (a hint of a travelling Virtual Creature, not a proof)', '虛擬生物', '仮想生物'),
    'rules_effective': ('Open-Ended Evolution, Mutation, Selection (Atelier only)', '开放式进化 / 突变 / 选择', 'オープン・エンドな進化 / 突然変異 / 選択'),
}


COLOURS = {'lenia': '#0072B2', 'asymptotic': '#E69F00', 'flow': '#009E73', 'mace': '#CC79A7', 'atelier': '#000000', 'atelier_crispr': '#D55E00',
           'atelier_crispr_no_births': '#56B4E9', 'atelier_random_births': '#8C6D1F'}


def chart(rows, path, title):
    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
    except ImportError:
        return False
    panels = [('matter', 'Matter in the world (first step = 1)'), ('contrast', 'Contrast: how uneven the matter is (self-organization)'),
              ('bodies', 'Number of bodies'), ('biggest_share', 'Share of the matter in the biggest body (homeostasis)')]
    if any(r['rules_effective'] != '' for r in rows):
        panels.append(('rules_effective', 'Effective number of rules (open-ended evolution, Atelier only)'))
    fig, axes = plt.subplots(1, len(panels), figsize=(5 * len(panels), 4.2))
    for ax, (key, label) in zip(axes, panels):
        for name in dict.fromkeys(r['model'] for r in rows):
            r = [x for x in rows if x['model'] == name and x[key] != '']
            if not r:
                continue
            y = np.array([x[key] for x in r], float)
            if key == 'matter':
                y = y / y[0] if y[0] else y
            ax.plot([x['step'] for x in r], y, color=COLOURS.get(name, '#666666'), lw=2, label=name)
        ax.set_title(label, loc='left', fontsize=11); ax.set_xlabel('step')
        lo, hi = ax.get_ylim()
        if key == 'matter' and hi - lo < 1e-6:                                       # conserved for all: show a flat line, not rounding noise
            ax.set_ylim(0.9, 1.1)
        ax.ticklabel_format(axis='y', useOffset=False)
        ax.spines[['top', 'right']].set_visible(False); ax.grid(alpha=.25)
    axes[0].legend(frameon=False, fontsize=9)
    fig.suptitle(title, x=0.01, ha='left', fontsize=12)
    fig.tight_layout(); fig.savefig(path, dpi=130); plt.close(fig)
    return True


def main():
    p = argparse.ArgumentParser(description='Five models of matter, side by side, over time.')
    p.add_argument('--space', choices=('1d', '2d', '3d'), default='2d')
    p.add_argument('--size', type=int, default=64, help='cells along each side')
    p.add_argument('--steps', type=int, default=200)
    p.add_argument('--every', type=int, default=5, help='measure and keep the world every so many steps')
    p.add_argument('--seed', type=int, default=1)
    p.add_argument('--kit', help='folder of the Atelier primordial kit, to add the Atelier in its four versions (3D only)')
    p.add_argument('--world', type=int, default=0, help='which of the kit\'s kept worlds to use (0 to 8)')
    p.add_argument('--only-atelier', action='store_true', help='run only the four Atelier versions')
    p.add_argument('--out', default='results')
    g = p.parse_args()
    dim = int(g.space[0])
    start = first_world((g.size,) * dim, g.seed)
    models = [] if g.only_atelier else list(MODELS)
    if g.kit and dim == 3:
        models += [atelier(g.kit, g.seed, arm, g.world) for arm in ('S', 'C', 'M', 'T')]
    if not models:
        sys.exit('Nothing to run: the Atelier needs --space 3d and --kit.')
    out = Path(g.out) / f'{g.space}_size{g.size}_seed{g.seed}'
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for cls in models:
        m = cls(start)
        r, film = run(m, g.steps, g.every)
        if hasattr(m, 'finish'):
            m.finish()
        rows += r
        np.savez_compressed(out / f'film_{cls.name}.npz', film=film, every=g.every)   # time first, then space: the 4D record
        first, last = r[0], r[-1]
        kept = abs(last['everything'] - first['everything']) / max(first['everything'], 1e-12)
        print(f"{cls.name:25s} matter {first['matter']:9.2f} -> {last['matter']:9.2f}   bodies {first['bodies']} -> {last['bodies']}"
              f"   drift {last['drift']:.4f}   " + (f'conserved to {kept:.1e}' if cls.conserves else 'not conserved by design')
              + f"   steadiness {steadiness(r):.2f}"
              + (f"   rules {first['rules_effective']} -> {last['rules_effective']}" if last['rules_effective'] != '' else ''))
    with open(out / 'series.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    (out / 'settings.json').write_text(json.dumps(dict(space=g.space, size=g.size, steps=g.steps, every=g.every, seed=g.seed,
                                                       ring=RING, likes=LIKES, models=[c.name for c in models], frame=FRAME),
                                                  indent=1, ensure_ascii=False), encoding='utf-8')
    done = chart(rows, out / 'chart.png', f'{g.space.upper()}, side {g.size}, seed {g.seed}: the same start, {len(models)} models')
    print('written:', out, '(series.csv, film_*.npz, settings.json' + (', chart.png)' if done else '; no chart: matplotlib is not installed)'))


if __name__ == '__main__':
    main()
