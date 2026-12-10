"""Témoins (1.15.0): ordinary situations whose answer is known, run with the lab's own model and measures.

The owner: "we should simulate regular things with our models and see if our measures are far off in ratio".
Each témoin gives an expected ratio, the measured one, and how far apart they are. Two kinds of expected answer:
- what the lab is built to do (a check of the code and of the measures: should be close);
- what happens in the real world, in air or in water (a check of how far this world is from ours: it may be far,
  and then the note says why).
This world has no inertia: each step, matter moves by what pulls it, as in honey, or as a cell does in water (at its
scale, water is like honey: E. M. Purcell, "Life at low Reynolds number", 1977). So a falling body here should be
compared with a grain in honey, not with a stone in air.
Each témoin is small (a cube of 24) and takes a few seconds. `run()` returns the lines; nothing is written here.
PROPOSALS: sizes, steps, the thresholds of « proche » (within 10 %) and « loin » (more than 30 %).
"""
import numpy as np

from . import gravite, univers3d as U

N = 24


def _base(seed=3, **extra):
    s = U.draw(np.random.default_rng(seed))
    s.update(R=4., rate=0.)
    s.update(extra)
    return s


def _ball(u, centre, radius, rule=0, amount=.6):
    """Replace the world's matter by one ball of one rule."""
    r = np.moveaxis(np.indices(u.G.shape).astype(float), 0, -1) - np.asarray(centre, float)
    inside = (r ** 2).sum(axis=-1) <= radius ** 2
    u.A[:] = 0
    u.A[:, inside] = amount / u.C
    u.G[inside] = rule
    return inside


def _height(u):
    """Height of the matter's centre along the vertical of the view (axis 0), in cells."""
    m = u.A.sum(axis=0)
    return float((m * np.arange(u.n)[:, None, None]).sum() / max(m.sum(), 1e-12))


def _fall(force, radius=4, steps=15, start=16):
    u = U.Universe(_base(gravite=dict(force=force)), n=N)
    _ball(u, (start, N / 2, N / 2), radius)
    h0 = _height(u)
    for _ in range(steps):
        u.step()
    return h0 - _height(u)


def _verdict(ratio, expected):
    off = abs(ratio / expected - 1) if expected else abs(ratio)
    return 'proche' if off <= .1 else ('assez proche' if off <= .3 else 'loin')


def line(name, expected, measured, note):
    ratio = measured
    return dict(temoin=name, attendu=expected, mesure=measured, ecart=f'{abs(measured / expected - 1) * 100:.0f} %' if expected else '',
                verdict=_verdict(ratio, expected), note=note)


def fall_force():
    a, b = _fall(.05), _fall(.10)
    return line('Chute : deux fois plus de force', 2., b / max(a, 1e-12),
                'Ce que le modèle doit faire : sans inertie, la vitesse suit la force.')


def fall_time():
    a, b = _fall(.05, steps=8), _fall(.05, steps=16)
    r = b / max(a, 1e-12)
    out = line('Chute : deux fois plus de temps (comparé au miel)', 2., r,
               'Dans le miel, ou pour une cellule dans l\'eau, la distance double. Dans l\'air, elle serait multipliée par 4 '
               f'(chute libre) : ici {r:.1f}, donc loin de l\'air, comme prévu.')
    return out


def fall_size():
    a, b = _fall(.05, radius=3), _fall(.05, radius=6)
    r = b / max(a, 1e-12)
    return line('Chute : un corps deux fois plus gros (comparé à un grain dans l\'eau)', 4., r,
                'Dans l\'eau, un grain deux fois plus gros tombe environ quatre fois plus vite (loi de Stokes). '
                'Ici chaque case est tirée pareil : un gros corps tombe à peu près comme un petit. Une vraie différence '
                'avec notre monde, à garder en tête.')


def sorting(steps=150):
    u = U.Universe(_base(gravite=dict(force=.08, poids_par_regle=[1.5, .5])), n=N)
    rng = np.random.default_rng(1)
    u.A[:] = 0
    fill = rng.random(u.G.shape) < .5
    u.A[:, fill] = .5 / u.C
    u.G = (rng.random(u.G.shape) < .5).astype(np.int32)       # rule 0 heavy, rule 1 light, mixed
    for _ in range(steps):
        u.step()
    m = u.A.sum(axis=0)
    heavy = m * (u.G == 0)
    left = float(heavy.sum() / max(m.sum(), 1e-12))
    if left < .01:
        out = line('Tri : lourds en bas (part des lourds dans la moitié basse)', 1., 0.,
                   'Pas de tri : la règle lourde a disparu (moins de 1 % de la matière). Dans ce monde, une case prend '
                   'la règle de la matière qui la gagne : deux règles mélangées ne se trient pas comme l\'huile et '
                   'l\'eau, l\'une prend la place de l\'autre. La matière, elle, est toute là. Une vraie différence '
                   'avec notre monde.')
        return out
    low = float(heavy[:N // 2].sum() / max(heavy.sum(), 1e-12))
    return line('Tri : lourds en bas (part des lourds dans la moitié basse)', 1., low,
                'Un tri complet donnerait 1, un mélange 0,5.')


def diffusion(steps=40):
    u = U.Universe(_base(echanges=dict(manger=0., thermo=0., defaire=0., refroidir=0.)), n=N)
    u.A[:] = 0
    u.F[:] = 0
    c = N // 2
    u.F[c, c, c] = 1.
    D = min(float(u.ex['diffusion']), 1 / 6)
    for _ in range(steps):
        u._exchange(np.zeros_like(u.A))
    x = np.arange(N) - c
    var = float((u.F.sum(axis=(1, 2)) * x ** 2).sum() / u.F.sum())
    return line('Diffusion de la nourriture (étalement mesuré / prévu)', 1., var / (2 * D * steps),
                'Ce que le code doit faire : l\'étalement grandit comme 2 × D × le temps. Vérifie aussi la mesure.')


def boiling(steps=200):
    u = U.Universe(_base(echanges={}, ebullition=dict(seuil=.02, condense=0.), murs=(1, 0, 0)), n=N)
    u.A[:] = 0
    u.A[:, :4] = .3 / u.C                                         # matter at the bottom
    u.Th[:2] = 2. / (2 * N * N)                                   # heat stored under it
    m0 = u.total()
    for _ in range(steps):
        u.step()
    top = float(u.vap[N // 2:].sum() / max(u.vap.sum(), 1e-12))
    drift = abs(u.total() - u.light_in + u.heat_out - m0) / m0
    return line('Ébullition : la vapeur monte (part de la vapeur dans la moitié haute, sans condensation)', 1., top,
                f'Chauffée par le bas dans une boîte fermée, la matière bout et la vapeur monte : 1 si tout est en haut, '
                f'0,5 si rien ne monte. Elle s\'étale aussi, donc pas tout à fait 1. Écart de conservation {drift:.0e}.')


def rotation_measure():
    from . import tourbillons as T
    n = 30
    r = np.moveaxis(np.indices((n, n, n)).astype(float), 0, -1) - (n - 1) / 2
    mask = (np.abs(r[..., 0]) <= 1) & (r[..., 1] ** 2 + r[..., 2] ** 2 <= 64)
    w = np.radians(1.)                                            # 1 degree per step, known
    flow = np.zeros((n, n, n, 3))
    flow[..., 1] = -w * r[..., 2]
    flow[..., 2] = w * r[..., 1]
    got = T.spiral(flow, mask.astype(float), mask)['tour']
    return line('Mesure : une rotation connue de 1° par pas', 1., abs(got),
                'Vérifie la mesure des tourbillons sur un mouvement dont on connaît la réponse.')


def motor_speed(steps=30):
    s = _base(moteur=dict(vitesse=3.))
    u = U.Universe(s, n=N)
    for _ in range(steps):
        u.step()
    return line('Moteur : angle parcouru / angle demandé', 1., u.motor_angle / (3. * steps),
                'Ce que le moteur doit faire. La matière autour suit la pale ; plus loin, elle suit ses propres règles.')


ALL = (fall_force, fall_time, fall_size, sorting, diffusion, boiling, rotation_measure, motor_speed)


def run(progress=None):
    out = []
    for k, f in enumerate(ALL):
        try:
            out.append(f())
        except Exception as e:                                    # kept, never hidden
            out.append(dict(temoin=f.__name__, attendu='', mesure='', ecart='', verdict='erreur', note=f'{type(e).__name__} : {e}'))
        if progress:
            progress(k + 1, len(ALL), out[-1])
    return out
