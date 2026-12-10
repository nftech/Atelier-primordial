"""Gliders and taxis (1.17.0): bodies that move, and whether they move on their own or toward something.

The owner: "I need to find Bays and Chan creatures, in my own place" ; "smaller, as they live in very tough
worlds" ; "my creatures react to their environments".
Criterion A1 of the research notebook, with the owner's threshold (3 December 2026), for a body followed at least
WINDOW steps (`corps.Bodies` names and follows the bodies; a body that divides or fuses is no longer the same):
  avance   over WINDOW steps its centre goes at least RADII times its radius (the radius of a ball of its volume),
           its path is straight enough (straight line / path walked >= STRAIGHT; the path is summed over the looks,
           so a body that only trembles walks a long path for no straight line), and its matter stays within
           MASS of what it was.
For every body that « avance », the module also says why it might move:
  taxie    at each look, the direction it went is compared with the slope of food (F), of heat (H) and with the
           way the light comes from (a window), at its cells. The mean cosine with each: > TAXIS toward it,
           < -TAXIS away from it. « planeur » when no cosine reaches TAXIS: it does not follow what is around.
A taxis seen here is a lead, not a proof: a body moving into food also changes the food. The proof is a controlled
test on the bench: the same creature with and without the gradient (A1b in the notebook).
A body that goes all the way round the world through an open wall (« réseau », tourbillons.wraps) has no centre:
it is not followed (1.17.0, found while looking at the first search: such a body seemed to move 1.2 radii).
Forces: gravity and the paddle motor push bodies; a world with either is marked « forces » and its movers are not
counted as gliders. PROPOSALS: WINDOW, RADII, STRAIGHT, MASS (A1, the owner chose RADII = 1), TAXIS.
"""
import numpy as np

from .corps import separation

WINDOW = 1000            # steps
RADII = 1.               # the owner's threshold: one radius in WINDOW steps (3 December 2026)
STRAIGHT = .7
MASS = .2
TAXIS = .3
KEEP = 400               # looks kept per body


def radius(cells):
    return (3 * float(cells) / (4 * np.pi)) ** (1 / 3)


def _grad(X, c, closed):
    """The slope of a field at a point (centred differences, walls closed or wrapping)."""
    n = X.shape
    i = [int(round(c[a])) % n[a] for a in range(3)]
    g = np.zeros(3)
    for a in range(3):
        up, dn = list(i), list(i)
        up[a], dn[a] = i[a] + 1, i[a] - 1
        if closed[a]:
            up[a], dn[a] = min(up[a], n[a] - 1), max(dn[a], 0)
        else:
            up[a], dn[a] = up[a] % n[a], dn[a] % n[a]
        g[a] = (X[tuple(up)] - X[tuple(dn)]) / max(up[a] - dn[a], 1)
    return g


def light_way(u):
    """The way light travels, one unit vector, or None (lumiere.py windows: light goes in from the face)."""
    lt = (u.settings or {}).get('lumiere') if hasattr(u, 'settings') else None
    if not lt or not lt.get('fenetres'):
        return None
    from . import lumiere
    v = np.zeros(3)
    for w in lt['fenetres']:
        ax, high = lumiere.side_of(w)
        v[ax] += -1. if high else 1.
    return v / np.linalg.norm(v) if v.any() else None


class Planeurs:
    """Follows the bodies' centres and the slopes around them, look after look (called by corps.Bodies.look)."""

    def __init__(self, window=WINDOW):
        self.window = window
        self.paths = {}                                    # body -> [(step, centre, cells, mass, gF, gH)]
        self.found = []                                    # bodies that met A1 (their measures), once each
        self._seen = set()

    def look(self, u, lab, names, total, centres, closed=(0, 0, 0)):
        mass = np.bincount(lab.ravel(), weights=total.ravel())
        size = np.bincount(lab.ravel())
        F = getattr(u, 'F', None)
        H = getattr(u, 'H', None)
        alive = set()
        from .tourbillons import wraps
        for k, name in names.items():
            if wraps(lab == k, closed):                           # a body round the world has no centre (« réseau »)
                continue
            c = np.asarray(centres[name], float)
            gF = _grad(F, c, closed) if F is not None and F.shape == lab.shape else np.zeros(3)
            gH = _grad(H, c, closed) if H is not None and H.shape == lab.shape else np.zeros(3)
            p = self.paths.setdefault(name, [])
            p.append((int(u.tick), c, int(size[k]), float(mass[k]), gF, gH))
            del p[:-KEEP]
            alive.add(name)
        for name in [x for x in self.paths if x not in alive]:
            del self.paths[name]
        forces = bool(getattr(u, 'settings', {}).get('gravite') or getattr(u, 'settings', {}).get('moteur'))
        way = light_way(u)
        for name, p in self.paths.items():
            if name in self._seen or p[-1][0] - p[0][0] < self.window:
                continue
            m = measure(p, lab.shape, closed, self.window, way)
            if m and m['avance']:
                m.update(corps=name, forces=forces)
                self.found.append(m)
                self._seen.add(name)

    def movers(self, shape, closed=(0, 0, 0), least=None):
        """Every followed body with at least `least` steps (default: half the window), measured on what is there."""
        least = self.window // 2 if least is None else least
        out = []
        for name, p in self.paths.items():
            if p[-1][0] - p[0][0] >= least:
                m = measure(p, shape, closed, None, None)
                if m:
                    m['corps'] = name
                    out.append(m)
        return sorted(out, key=lambda x: -x['rayons_par_fenetre'])


def measure(p, shape, closed=(0, 0, 0), window=WINDOW, way=None):
    """A1 on one path [(step, centre, cells, mass, gF, gH)]: over the last `window` steps (or all of it when None)."""
    if window is not None:
        end = p[-1][0]
        p = [x for x in p if x[0] >= end - window]
    if len(p) < 3:
        return None
    steps = p[-1][0] - p[0][0]
    if steps <= 0:
        return None
    moves = [separation(a[1], b[1], shape, closed) for a, b in zip(p, p[1:])]
    walked = float(sum(np.linalg.norm(m) for m in moves))
    net_v = np.sum(moves, axis=0)
    net = float(np.linalg.norm(net_v))
    r = radius(np.median([x[2] for x in p]))
    masses = np.array([x[3] for x in p])
    steady = bool(np.all(np.abs(masses / masses[0] - 1) <= MASS))
    straight = net / walked if walked > 0 else 0.
    scale = (window or steps) / steps
    out = dict(debut=p[0][0], fin=p[-1][0], pas=steps, net=net, chemin=walked, droit=straight, rayon=r,
               rayons_par_fenetre=net / r * scale, matiere_stable=steady,
               avance=bool(window is not None and net >= RADII * r and straight >= STRAIGHT and steady),
               vitesse=net / steps * 100)
    cosF, cosH, cosL = [], [], []
    for m, a, b in zip(moves, p, p[1:]):
        nm = np.linalg.norm(m)
        if nm < 1e-9:
            continue
        d = m / nm
        for g, acc in (((a[4] + b[4]) / 2, cosF), ((a[5] + b[5]) / 2, cosH)):
            ng = np.linalg.norm(g)
            if ng > 1e-12:
                acc.append(float(d @ g / ng))
        if way is not None:
            cosL.append(float(d @ way))
    mean = lambda x: float(np.mean(x)) if x else None
    out.update(vers_nourriture=mean(cosF), vers_chaleur=mean(cosH), avec_la_lumiere=mean(cosL))
    out['pourquoi'] = why(out)
    return out


def why(m):
    """« planeur », or which way it follows: the strongest mean cosine beyond TAXIS."""
    best, word = TAXIS, 'planeur'
    for key, toward, away in (('vers_nourriture', 'vers la nourriture', 'fuit la nourriture'),
                              ('vers_chaleur', 'vers la chaleur', 'fuit la chaleur'),
                              ('avec_la_lumiere', 'vers où va la lumière', 'vers la fenêtre')):
        v = m.get(key)
        if v is not None and abs(v) > best:
            best, word = abs(v), toward if v > 0 else away
    return word
