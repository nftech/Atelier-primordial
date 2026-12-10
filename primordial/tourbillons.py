"""Rotation and spirals (1.12.0): how the matter of a body moves around its own centre.

The owner: "I think we have to analyse movements as rotation, I wasn't drawing circles, I was drawing spirals".
A circle is matter turning around a centre at a constant distance; a spiral is matter turning AND moving towards
the centre or away from it. So each body's movement on a step is split, around its own turning axis, into
  tour      how fast it turns (degrees per step)
  radial    how fast its matter goes towards the centre (negative) or towards its edge (positive), cells per 100 steps
  pas       the spiral's pitch: the angle between those two (0: a circle; 90: straight in or out; negative: inwards)
and named: tourne (|pas| < 15), spirale vers le centre / vers le bord (15 to 75), tire vers le centre / pousse vers
le bord (over 75), immobile (when it barely moves). The flow of one step is noisy: `corps.Bodies` keeps the last
readings of each body and gives their average, and whether the radial movement keeps changing sign (the body breathes).
`curl` gives the rotation of the flow at every cell, for the colour mode 'rotation'.

The flow is not the change of size (checked on the kept worlds, 1.12.0): each step moves the matter along the flow
and then spreads it a little, so a body that keeps its size shows arrows pointing inwards, by about one cell per 100
steps: the flow holds the matter together against that spreading, as a surface tension would. So each reading also
gives `rayon`, how far the body's matter lies from its centre, and the average gives `taille`, how fast that really
changes (grandit / stable / rétrécit). A body that goes all the way round the world along an open wall has no
centre: it is called « réseau » and only its skin is read.

The skin (the owner: "the arrows follow the contours, like cells wriggling"; "it looks like folds, watery films"):
  plis       the body's surface (faces touching the outside, or a hollow inside) against that of a smooth ball of
             the same volume: about 1 for a ball, more when the skin is folded or the body hollow
  film       the share of the body's cells that touch the outside: 1 when the whole body is a sheet one or two
             cells thick, about 0.3 to 0.5 for a solid ball of 10 to 20 cells across
  glissement at the skin, the share of the movement that runs along it rather than across it (0.5 when the
             movement has no preferred direction; near 1 when matter slides along the skin like a film)
PROPOSALS: the angles that separate the names, the threshold of « immobile », four readings for the average, a
size that changes by less than STEADY cells per 100 steps is « stable ».
"""
import numpy as np

STILL = 1e-4                          # cells per step under which a body is « immobile »
STEADY = .3                           # cells per 100 steps under which a body's size is « stable »


def curl(flow):
    """The rotation of the flow at each cell: (X, Y, Z, 3), components along the array's three axes."""
    def d(i, ax):
        return (np.roll(flow[..., i], -1, axis=ax) - np.roll(flow[..., i], 1, axis=ax)) / 2
    return np.stack([d(2, 1) - d(1, 2), d(0, 2) - d(2, 0), d(1, 0) - d(0, 1)], axis=-1)


def name(pitch, speed):
    if speed < STILL:
        return 'immobile'
    a = abs(pitch)
    if a < 15:
        return 'tourne'
    if a <= 75:
        return 'spirale vers le centre' if pitch < 0 else 'spirale vers le bord'
    return 'tire vers le centre' if pitch < 0 else 'pousse vers le bord'


def wraps(mask, closed=(0, 0, 0)):
    """True when the body reaches every layer along an open wall: it goes round the world and has no centre."""
    for ax in range(3):
        if not closed[ax] and mask.any(axis=tuple(a for a in range(3) if a != ax)).all():
            return True
    return False


def spiral(flow, total, mask, closed=(0, 0, 0)):
    """How the matter of one body moves around its centre on the last step: dict(tour, axe, tangentiel, radial,
    pas, mot, rayon) or None when the body has no movement to read. Across an open wall the body is brought
    together; a body that goes round the world gives dict(mot='réseau', reseau=True) and nothing else."""
    if flow is None or not mask.any():
        return None
    m = total[mask]
    if m.sum() <= 0:
        return None
    if wraps(mask, closed):
        return dict(mot='réseau', reseau=True)
    from .corps import centre_walls
    shape = np.array(mask.shape, float)
    r = np.argwhere(mask).astype(float) - centre_walls(mask, closed)
    for ax in range(3):                                        # nearest image of each cell around the centre, across an open wall
        if not closed[ax]:
            r[:, ax] -= shape[ax] * np.round(r[:, ax] / shape[ax])
    r -= (r * m[:, None]).sum(axis=0) / m.sum()                # then the centre of its matter
    rayon = float(np.sqrt(((r * r).sum(axis=1) * m).sum() / m.sum()))
    v = flow[mask]
    v = v - (v * m[:, None]).sum(axis=0) / m.sum()             # the body's own drift is not a turn
    L = (np.cross(r, v) * m[:, None]).sum(axis=0)
    size = float(np.linalg.norm(L))
    if size < 1e-12:
        rho = np.linalg.norm(r, axis=1)
        out = np.where(rho > 0, (v * r).sum(axis=1) / np.maximum(rho, 1e-12), 0.)
        radial = float((out * m).sum() / m.sum())
        return dict(tour=0., axe=(0., 0., 0.), tangentiel=0., radial=radial * 100, pas=90. * np.sign(radial),
                    mot=name(90. * np.sign(radial), abs(radial)), rayon=rayon)
    a = L / size
    rp = r - np.outer(r @ a, a)                                # in the plane the body turns in
    rho = np.linalg.norm(rp, axis=1)
    keep = rho > .5
    if not keep.any():
        return None
    e_r = rp[keep] / rho[keep, None]
    e_t = np.cross(a, e_r)
    w = m[keep] / m[keep].sum()
    vt = float(((v[keep] * e_t).sum(axis=1) * w).sum())       # around the centre (positive: the turn of the axis)
    vr = float(((v[keep] * e_r).sum(axis=1) * w).sum())       # outwards (negative: inwards)
    turn = float(np.degrees(((v[keep] * e_t).sum(axis=1) / rho[keep] * w).sum()))
    pitch = float(np.degrees(np.arctan2(vr, abs(vt))))
    return dict(tour=turn, axe=tuple(a.round(2)), tangentiel=vt * 100, radial=vr * 100, pas=pitch,
                mot=name(pitch, float(np.hypot(vt, vr))), rayon=rayon)


def _outside(mask, closed):
    """For each of the 6 directions, the cells of the body whose neighbour that way is not in the body (beyond a
    closed wall counts as outside)."""
    out = []
    for ax in range(3):
        for step in (1, -1):
            nb = np.roll(mask, -step, axis=ax)
            if closed[ax]:
                edge = [slice(None)] * 3
                edge[ax] = -1 if step == 1 else 0
                nb[tuple(edge)] = False
            out.append(mask & ~nb)
    return out


def skin(flow, total, mask, closed=(0, 0, 0)):
    """The skin of one body: dict(plis, film, glissement, cases) (glissement None without a flow)."""
    if not mask.any():
        return None
    faces = _outside(mask, closed)
    surface = float(sum(f.sum() for f in faces))
    V = float(mask.sum())
    r = (3 * V / (4 * np.pi)) ** (1 / 3)
    shell = np.zeros_like(mask)
    for f in faces:
        shell |= f
    out = dict(plis=surface / (6 * np.pi * r * r), film=float(shell.sum()) / V, glissement=None, cases=int(V))
    if flow is not None:
        soft = mask.astype(float)
        for ax in range(3):                                    # a softened body: its slope points across the skin
            soft = soft + np.roll(mask, 1, axis=ax) + np.roll(mask, -1, axis=ax)
        grad = np.stack([(np.roll(soft, -1, axis=ax) - np.roll(soft, 1, axis=ax)) / 2 for ax in range(3)], axis=-1)
        n = grad[shell]
        n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        v = flow[shell]
        across = np.abs((v * n).sum(axis=1))
        along = np.linalg.norm(v - (v * n).sum(axis=1, keepdims=True) * n, axis=1)
        m = total[shell]
        moving = (m * (along + across)).sum()
        if moving > 1e-12:
            out['glissement'] = float((m * along).sum() / moving)
    return out


def average(readings):
    """The average of a body's last readings: its movement, whether its radial movement changes sign (it breathes),
    how fast its size really changes (`taille`, cells per 100 steps, from readings that carry the world's step in
    `pas_monde`) and its skin. A body read as « réseau » on its last reading has no movement, only a skin."""
    if not readings:
        return None
    skins = [x['peau'] for x in readings if x.get('peau')]
    peau = None
    if skins:
        slide = [x['glissement'] for x in skins if x['glissement'] is not None]
        peau = dict(plis=float(np.mean([x['plis'] for x in skins])), film=float(np.mean([x['film'] for x in skins])),
                    glissement=float(np.mean(slide)) if slide else None)
    if readings[-1].get('reseau'):
        return dict(mot='réseau', reseau=True, tour=None, tangentiel=None, radial=None, pas=None, respire=False,
                    taille=None, grandeur=None, regards=len(readings), peau=peau)
    readings = [x for x in readings if not x.get('reseau')]
    tour = float(np.mean([x['tour'] for x in readings]))
    vt = float(np.mean([x['tangentiel'] for x in readings]))
    vr = float(np.mean([x['radial'] for x in readings]))
    pitch = float(np.degrees(np.arctan2(vr, abs(vt))))
    signs = [np.sign(x['radial']) for x in readings if abs(x['radial']) > STILL * 100]
    breathes = len(signs) >= 3 and any(s != t for s, t in zip(signs, signs[1:]))
    sized = [x for x in readings if x.get('rayon') is not None and x.get('pas_monde') is not None]
    taille = grandeur = None
    if len(sized) >= 2 and sized[-1]['pas_monde'] > sized[0]['pas_monde']:
        taille = (sized[-1]['rayon'] - sized[0]['rayon']) / (sized[-1]['pas_monde'] - sized[0]['pas_monde']) * 100
        grandeur = 'stable' if abs(taille) < STEADY else 'grandit' if taille > 0 else 'rétrécit'
    return dict(tour=tour, tangentiel=vt, radial=vr, pas=pitch, mot=name(pitch, float(np.hypot(vt, vr)) / 100),
                respire=breathes, taille=taille, grandeur=grandeur, regards=len(readings), peau=peau, reseau=False)
