"""Petri dishes (1.6.0): one body taken out of a world, grown alone in a small closed box of its own.

A DISH is a body as it was found: its matter, the rules that matter carries (its partner species), and the
physics of the world it came from. From a dish, `make_world` builds a small closed cube with
  a SUBSTRATE  what the box is made of: nothing, rocks (walls), food deposits, hot springs, or all three;
  a MEDIUM     what the box is filled with: nothing (matter only), exchanges with no food at the start,
               food everywhere, or heat everywhere;
  `without`    partner species left out, to see what the body does without them.
`Suivi` then follows the body step by step: its size, its partners and how deep each one sits (0 the centre,
1 the average edge), whether it holds, splits, swells or falls apart, and its rhythm when it beats.
1.7.0 adds
  TEMPERATURE  in kelvin (and degrees Celsius), one number doing two things. Agitation: the chance in which
               species takes a cell grows with T (beta = beta0 x 293.15 / T, as 1 / kT). Heat bath: an outside
               reservoir brings the dish's heat towards a level that grows with T; what the reservoir gives or
               takes is counted, so nothing is made or lost. The bath only acts where there are exchanges.
  the PRINTER  `compose` lays chosen organisms (banked species, bodies of other dishes) at chosen places, alone,
               in pairs or in threes; printed substrate items (rock, food deposit, hot spring) go where chosen.
  the PIPETTE  `take` lifts a small ball of matter out of a dish, `drop` puts it down in another: by hand only.
  COMPARING    `compare` runs a dish's partners alone, paired and tripled at several temperatures.
PROPOSALS, all of them: 20 degrees C as the temperature that changes nothing, the bath's level and speed, the
places and sizes the printer knows, the pipette's size, the temperatures and length of a comparison, what counts as the body's halo, the densities tried when thin matter joins everything, the substrates and media and their amounts, the
thresholds of the four states, the sides a dish may take. Nothing here is declared alive.
"""
import json
import time
from pathlib import Path

import numpy as np

from . import corps, especes, lumiere, univers3d as U
from .univers import colours

SIDES = (24, 32, 40, 48, 56, 64)
CHOSEN_SIDE = None    # the bench's dish size for the dishes made next (1.22.0): None is automatic; never smaller than the body needs
CHOICES = (32, 48, 64, 80, 96)   # sides that can be chosen; a large one is the room a future jar will need
SUBSTRATS = {'nu': ('Nu : rien que la boîte', None),
             'imprime': ("Imprimé : ce que l'imprimante a posé (sinon nu)", None),
             'roches': ('Roches : des murs', dict(murs=1, gisements=0, sources=0)),
             'gisements': ('Gisements de nourriture', dict(murs=0, gisements=1, sources=0)),
             'sources': ('Sources de chaleur', dict(murs=0, gisements=0, sources=1)),
             'complet': ('Complet : roches, gisements, sources', dict(murs=1, gisements=1, sources=1))}
MILIEUX = {'sans': ('Sans milieu : la matière seule', None, 0., 0.),
           'pauvre': ('Pauvre : échanges, rien à manger au départ', {}, 0., 0.),
           'riche': ('Riche : de la nourriture partout', {}, .15, 0.),
           'chaud': ('Chaud : de la chaleur partout', {}, 0., .15)}
DENSITIES, LONGEST = (corps.THR, .2, .3, .5), 36      # how dense matter must be to count; the longest body a dish takes whole
T_REF, HEAT_REF, BATH_RATE = 293.15, .1, .05          # 20 °C changes nothing; heat a cell gains per 293 K above 20 °C; speed
PLACES = {'centre': (0, 0, 0), 'gauche': (0, 0, -1), 'droite': (0, 0, 1), 'haut': (0, -1, 0), 'bas': (0, 1, 0),
          'avant': (-1, 0, 0), 'arrière': (1, 0, 0)}  # as seen in the dish's picture (its plane is the first axis)
GAPS = {'collés': 0, 'proches': 3, 'loin': 8}
ITEMS = {'roche': 'Roche', 'gisement': 'Gisement de nourriture', 'source': 'Source de chaleur', 'fenetre': 'Fenêtre de lumière (sur une face)'}
SIZES = {'petit': 2, 'moyen': 3, 'grand': 5}
PARTNER = .05                      # a species is a partner of the body when it carries this share of its matter
STATES = {'tient': 'tient', 'divise': 'se divise', 'defait': 'se défait', 'gonfle': 'gonfle'}


def _grow(mask, times=2):
    for _ in range(times):
        m = mask.copy()
        for ax in range(3):
            m[tuple(slice(1, None) if a == ax else slice(None) for a in range(3))] |= mask[tuple(slice(None, -1) if a == ax else slice(None) for a in range(3))]
            m[tuple(slice(None, -1) if a == ax else slice(None) for a in range(3))] |= mask[tuple(slice(1, None) if a == ax else slice(None) for a in range(3))]
        mask = m
    return mask


def _length(mask, closed):
    """The longest side of the box around a piece (across an open wall: the cells it occupies along that axis)."""
    out = 0
    for ax in range(3):
        line = mask.any(axis=tuple(a for a in range(3) if a != ax))
        out = max(out, int(line.sum()) if not closed[ax] else int(np.ptp(np.flatnonzero(line))) + 1)
    return out


def cut_out(u, point=None):
    """The body at `point` (else the largest one) as a dish, or None when the world has no body.
    The world is left as it is: the dish is a copy."""
    total = u.A.sum(axis=0)
    found = None
    for thr in DENSITIES:                                   # thin matter can join everything into one body:
        occ = total > thr                                   # then look at denser and denser matter
        lab = corps.label(occ, u.closed)
        sizes = np.bincount(lab.ravel())
        sizes[0] = 0
        if sizes.max(initial=0) < corps.MIN_CELLS:
            break
        k = 0
        if point is not None:
            k = int(lab[tuple(int(p) % s for p, s in zip(point, lab.shape))])
            if sizes[k] < corps.MIN_CELLS:
                k = 0
        k = k or int(sizes.argmax())
        mask = lab == k
        found = found or (thr, occ, mask)                   # at worst, the first one
        if _length(mask, u.closed) <= LONGEST:
            found = (thr, occ, mask)
            break
    if found is None:
        return None
    thr, occ, mask = found
    c = corps.centre_walls(mask, u.closed)
    A, G = u.A, u.G
    for ax in range(3):                                     # a body lying across an open wall is brought together
        if not u.closed[ax]:
            shift = mask.shape[ax] // 2 - int(round(c[ax]))
            mask, occ = np.roll(mask, shift, ax), np.roll(occ, shift, ax)
            A, G = np.roll(A, shift, ax + 1), np.roll(G, shift, ax)
    halo = _grow(mask) & ~(occ & ~mask)                     # its thin edge too, not the neighbours' matter
    where = np.argwhere(halo)
    box = tuple(slice(int(a), int(b) + 1) for a, b in zip(where.min(axis=0), where.max(axis=0)))
    Ac = A[(slice(None),) + box] * halo[box]
    Gc = G[box]
    ids = np.unique(Gc[Ac.sum(axis=0) > 0])
    look = np.zeros(len(u.P), np.int32)
    look[ids] = np.arange(len(ids))
    room = (u.us[u.room_at(c)] if hasattr(u, 'room_at') else u.us[min(int(c[2] // u.n), u.k - 1)]).settings if hasattr(u, 'us') else u.settings
    physics = {key: v for key, v in U.to_json(room).items()
               if key not in ('P', 'Q', 'seed', 'terrain', 'murs', 'origines', 'echanges', 'crispr', 'boite')}
    names = especes.names(u.P, u.parent, ids, getattr(u, 'origins', None))
    matter = np.array([Ac[:, Gc == i].sum() for i in ids])
    main = int(ids[int(matter.argmax())])
    extra = dict(lois=u.L[ids].copy()) if getattr(u, 'L', None) is not None else {}    # its rules' laws (bases.py)
    return dict(nom=names[main][2], physique=physics, P=u.P[ids].copy(), Q=u.Q[ids].copy(), A=Ac, G=look[Gc], **extra,
                noms=[names[int(i)][2] for i in ids],
                source=dict(pas=int(u.tick), cases=int(mask.sum()), matiere=float(Ac.sum()), regles=[int(i) for i in ids], seuil=float(thr)))


def save(dish, path):
    """Write a dish (create only). Returns the path."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    meta = dict(format='primordial-boite/1', nom=dish['nom'], physique=dish['physique'], noms=dish['noms'], source=dish['source'])
    with open(path, 'xb') as f:
        np.savez_compressed(f, A=dish['A'], G=dish['G'], P=dish['P'], Q=dish['Q'], meta=json.dumps(meta, ensure_ascii=False))
    return path


def load(path):
    with np.load(path) as z:
        meta = json.loads(str(z['meta']))
        return dict(meta, A=z['A'], G=z['G'], P=z['P'], Q=z['Q'], fichier=str(path))


def side_for(dish):
    """The side of the closed cube this dish needs: the body, and around it twice the kernels' reach. When the bench
    has chosen a size (CHOSEN_SIDE), that size, unless the body needs more."""
    reach = int(np.ceil(float(dish['physique']['R']) * float(np.max(dish['physique']['r'])))) + 1
    need = max(dish['A'].shape[1:]) + 2 * reach
    auto = None
    for n in SIDES:
        if n >= need:
            auto = n
            break
    if auto is None:
        if max(dish['A'].shape[1:]) > SIDES[-1]:
            raise ValueError(f"ce corps est trop grand pour une boîte ({max(dish['A'].shape[1:])} cases de long)")
        auto = SIDES[-1]
    return max(auto, int(CHOSEN_SIDE)) if CHOSEN_SIDE else auto


def partners(dish):
    """[(rule in the dish, name, share of the body's matter)] for the species that count, the largest first."""
    total = float(dish['A'].sum())
    if total <= 0:                                           # a sterilized dish: no one left
        return []
    names = list(dish['noms']) + [f'règle {i}' for i in range(len(dish['noms']), len(dish['P']))]
    out = [(i, names[i], float(dish['A'][:, dish['G'] == i].sum()) / total) for i in range(len(dish['P']))]
    return sorted([p for p in out if p[2] >= PARTNER], key=lambda p: -p[2])


FORCES = {}          # {'gravite': ..., 'ebullition': ..., 'moteur': ...} for the dishes started next (1.15.0)


def make_world(dish, substrat='nu', milieu='sans', seed=1, without=()):
    """The dish as a small closed world with its substrate and its medium, the body in the middle."""
    n = side_for(dish)
    s = U.from_json(dict(dish['physique'], P=np.asarray(dish['P']).tolist(), Q=np.asarray(dish['Q']).tolist(), seed=int(seed)))
    if dish.get('lois') is not None:                               # the laws per spot of its rules (bases.py, 1.22.0)
        s['lois'] = np.asarray(dish['lois']).tolist()
    parts, (_, ex, food, heat) = SUBSTRATS[substrat][1], MILIEUX[milieu]
    s['murs'] = [1, 1, 1]
    printed = (dish.get('imprime') or []) if substrat == 'imprime' else []
    s['terrain'] = dict(U.TERRAIN, graine=int(seed), **parts) if parts else None
    s['echanges'] = {} if (ex is not None or parts or printed) else None   # a substrate feeds no one without exchanges
    windows = [dict(face=it['place'], taille=it['taille']) for it in printed if it['quoi'] == 'fenetre']
    # in a dish, the bench's heat bath takes back the heat the light brings: the faces do not radiate besides
    s['lumiere'] = dict(lumiere.LUMIERE, fenetres=windows, rayonnement=0.) if windows else None
    s['champignons'] = dict(lumiere.CHAMPIGNONS) if dish.get('champignons') else None
    for key, value in FORCES.items():                              # gravity, boiling, the paddle: as the live world's boxes say
        if value:
            s[key] = dict(value)
    from .bases import universe                                    # a dish on the base of its world (1.22.0)
    u = universe(s, n=n)
    u.A[:] = 0
    u.G[:] = 0
    A = dish['A'].copy()
    for r in without:
        A[:, dish['G'] == r] = 0
    box = tuple(slice((n - side) // 2, (n - side) // 2 + side) for side in A.shape[1:])
    u.A[(slice(None),) + box] = A
    u.G[box] = dish['G']
    if printed:
        body = float(u.A.sum())
        grid = np.stack(np.meshgrid(*[np.arange(n)] * 3, indexing='ij'), axis=-1)
        count = {k: sum(1 for it in printed if it['quoi'] == k) for k in ITEMS}
        for it in printed:
            if it['quoi'] == 'fenetre':                                 # a window is not a ball: lumiere.py lets light in there
                continue
            c = n // 2 + np.array(PLACES[it['place']]) * (n // 4 + (0 if it['place'] == 'centre' else 2))
            ball = ((grid - c) ** 2).sum(axis=-1) <= SIZES[it['taille']] ** 2
            if it['quoi'] == 'roche':
                u.S |= ball
            elif it['quoi'] == 'gisement':
                u.Tf += ball / ball.sum() * U.TERRAIN['nourriture'] * body / count['gisement']
            else:
                u.Th += ball / ball.sum() * U.TERRAIN['chaleur'] * body / count['source']
    u.S &= u.A.sum(axis=0) <= 0                                         # no rock where the body is put down
    u.Tf, u.Th = np.where(u.S, 0., u.Tf), np.where(u.S, 0., u.Th)
    u.F = np.where(u.S, 0., food)
    u.H = np.where(u.S, 0., heat)
    u.heat0 = float(heat)                                   # the bath's level at 20 °C: the medium's own heat
    u.beta0 = u.beta
    return u


# ---------- temperature
def celsius(K):
    return K - 273.15


def set_temperature(u, K):
    """Agitation: at 20 °C the world's own beta; hotter, more chance in who takes a cell; colder, less."""
    u.beta = getattr(u, 'beta0', u.beta) * T_REF / max(float(K), 1.)


def bath(u, K):
    """One step of the heat bath: the dish's heat goes a little towards the level of temperature K.
    At 20 °C the level is the dish's own heat when it was put down (its medium): the bath adds nothing, and takes
    back what the light or the matter add beyond it. Each degree above adds HEAT_REF / 293.15 per cell; below,
    the level drops, never under 0. Returns the heat the outside reservoir gave (negative: took). Only where
    there are exchanges. (Before 1.10.0 the level was HEAT_REF x K / 293.15: even at 20 °C it filled the whole
    box with heat, which then became food: dishes swelled into fog.)"""
    if not u.ex:
        return 0.
    level = max(0., getattr(u, 'heat0', 0.) + HEAT_REF * (float(K) - T_REF) / T_REF)
    d = BATH_RATE * (level - u.H) * ~u.S
    u.H = u.H + d
    return float(d.sum())


# ---------- the structure printer
def element_of_bank(entry, seed=1):
    """A banked species as something to print: its kept body, else a small cube of random matter."""
    body = especes.bank_body(entry)
    if body is None:
        body = np.random.default_rng(seed).uniform(0, 1, (3, 8, 8, 8))
    body = np.asarray(body, float)
    return dict(nom=entry['nom'], physique=entry['physique'], P=np.asarray([entry['P']], float), Q=np.asarray([entry['Q']], float),
                A=body, G=np.zeros(body.shape[1:], np.int32), noms=[entry['nom']])


def compose(elements, places, gap='proches', items=(), champignons=False):
    """Print a dish: each element (a dish, or `element_of_bank`) at its place, `gap` apart; `items` is the printed
    substrate, a list of dict(quoi, place, taille). The physics is the first element's: the others live under it.
    Where two elements would overlap, the first printed keeps the cell."""
    if not elements:
        raise ValueError("rien à imprimer : choisis au moins un organisme")
    if any(it['quoi'] == 'fenetre' and it['place'] not in lumiere.FACES for it in items):
        raise ValueError("une fenêtre de lumière se place sur une face (haut, bas, gauche, droite, avant, arrière), pas au centre")
    K = elements[0]['P'].shape[1]
    if any(e['P'].shape[1] != K for e in elements):
        raise ValueError("ces organismes n'ont pas le même nombre de noyaux : ils ne peuvent pas partager une boîte")
    side = 2 * (max(max(e['A'].shape[1:]) for e in elements) + GAPS[gap]) + max(max(e['A'].shape[1:]) for e in elements) + 4
    A, G = np.zeros((elements[0]['A'].shape[0],) + (side,) * 3), np.zeros((side,) * 3, np.int32)
    middle = next((e for e, p in zip(elements, places) if p == 'centre'), None)
    P, Q, names, rows = [], [], [], 0
    for e, place in zip(elements, places):
        v = np.array(PLACES[place])
        half = np.array(e['A'].shape[1:]) / 2
        mid = np.array(middle['A'].shape[1:]) / 2 if middle is not None and e is not middle else np.zeros(3)
        c = side // 2 + v * np.ceil(half + mid + (GAPS[gap] if middle is not None else GAPS[gap] / 2))
        lo = np.round(c - half).astype(int)
        box = tuple(slice(a, a + b) for a, b in zip(lo, e['A'].shape[1:]))
        free = (A[(slice(None),) + box].sum(axis=0) <= 0) & (e['A'].sum(axis=0) > 0)
        A[(slice(None),) + box] += e['A'] * free
        G[box] = np.where(free, e['G'] + rows, G[box])
        P.append(e['P'])
        Q.append(e['Q'])
        names += list(e['noms'])
        rows += len(e['P'])
    where = np.argwhere(A.sum(axis=0) > 0)
    box = tuple(slice(int(a), int(b) + 1) for a, b in zip(where.min(axis=0), where.max(axis=0)))
    firsts = [e['nom'] for e in elements]
    seen = {}
    for i, name in enumerate(names):                         # the same species printed twice: told apart
        seen[name] = seen.get(name, 0) + 1
        if seen[name] > 1:
            names[i] = f'{name} ({seen[name]})'
    return dict(nom=' + '.join(firsts), physique=elements[0]['physique'], P=np.vstack(P), Q=np.vstack(Q), A=A[(slice(None),) + box],
                G=G[box], noms=names, imprime=[dict(it) for it in items], champignons=bool(champignons),
                source=dict(imprime=True, organismes=firsts, places=list(places), ecart=gap, cases=int((A.sum(axis=0) > corps.THR).sum()),
                            matiere=float(A.sum())))


# ---------- locating a species (1.22.0)
def locate(u, rules):
    """Where the matter of these rules is: its densest cell (point), how many cells hold it, how much matter.
    None when none of it is left."""
    rules = [int(r) for r in (rules or ()) if 0 <= int(r) < len(u.P)]
    if not rules:
        return None
    total = u.A.sum(axis=0)
    mask = np.isin(u.G, rules) & (total > corps.THR)
    if not mask.any():
        return None
    here = np.where(mask, total, 0.)
    point = tuple(int(v) for v in np.unravel_index(int(here.argmax()), here.shape))
    return dict(point=point, cells=int(mask.sum()), matter=float(here.sum()), mask=mask)


def focus_rgba(rgba, mask, dim=.1):
    """A 3D picture where only the located species stands out: every other cell faded to `dim` of its opacity."""
    out = rgba.copy()
    out[~mask, 3] = (out[~mask, 3] * dim).astype(out.dtype)
    return out


# ---------- the pipette
def take(u, names, radius=2, rules=None):
    """Lift a small ball of matter out of the dish, where its matter is densest, or, with rules (a located species),
    where that species' matter is densest. Returns the sample (its matter, its rules, their names), or None when
    there is nothing to take. The matter leaves the dish."""
    total = u.A.sum(axis=0)
    if total.max() <= corps.THR:
        return None
    found = locate(u, rules) if rules else None
    if rules and found is None:
        return None
    c = np.array(found['point'] if found else np.unravel_index(int(total.argmax()), total.shape))
    lo, hi = np.maximum(c - radius, 0), np.minimum(c + radius + 1, u.n)
    box = tuple(slice(int(a), int(b)) for a, b in zip(lo, hi))
    grid = np.stack(np.meshgrid(*[np.arange(a, b) for a, b in zip(lo, hi)], indexing='ij'), axis=-1)
    ball = ((grid - c) ** 2).sum(axis=-1) <= radius ** 2
    A = u.A[(slice(None),) + box] * ball
    u.A[(slice(None),) + box] -= A
    Gc = u.G[box]
    ids = np.unique(Gc[A.sum(axis=0) > 0])
    look = np.zeros(len(u.P), np.int32)
    look[ids] = np.arange(len(ids))
    return dict(A=A, G=look[Gc], P=u.P[ids].copy(), Q=u.Q[ids].copy(), noms=[names[int(i)] if int(i) < len(names) else f'règle {int(i)}' for i in ids],
                matiere=float(A.sum()))


def drop(u, sample):
    """Put a sample down in the dish: next to its body where there is room, else in the middle. Its rules are
    new rows here. Returns (the new rules, matter added)."""
    if sample['P'].shape[1] != u.P.shape[1]:
        raise ValueError("ce prélèvement n'a pas le même nombre de noyaux que cette boîte")
    size = np.array(sample['A'].shape[1:])
    total = u.A.sum(axis=0)
    m = measure(u)
    spots = []
    if m['masque'] is not None:
        pts = np.argwhere(m['masque'])
        c, ext = pts.mean(axis=0), (pts.max(axis=0) - pts.min(axis=0)) / 2 + 1
        for v in (PLACES[k] for k in ('droite', 'gauche', 'bas', 'haut', 'arrière', 'avant')):
            spots.append(c + np.array(v) * (ext + size / 2 + 2))
    spots.append(np.array([u.n / 2] * 3))
    best = None
    for c in spots:
        lo = np.round(c - size / 2).astype(int)
        if (lo < 0).any() or (lo + size > u.n).any():
            continue
        box = tuple(slice(int(a), int(a + b)) for a, b in zip(lo, size))
        best = best or box
        if total[box].max() < .02 and not u.S[box].any():
            best = box
            break
    box = best or tuple(slice(int(u.n // 2 - b // 2), int(u.n // 2 - b // 2 + b)) for b in size)
    block = sample['A'] * ~u.S[box]                           # nothing goes into a rock
    first = len(u.P)
    u.P, u.Q = np.vstack([u.P, sample['P']]), np.vstack([u.Q, sample['Q']])
    u.parent = np.append(u.parent, [-1] * len(sample['P']))
    before = u.A[(slice(None),) + box].sum(axis=0)
    u.A[(slice(None),) + box] += block
    u.G[box] = np.where(block.sum(axis=0) > before, sample['G'] + first, u.G[box])
    return list(range(first, first + len(sample['P']))), float(block.sum())


# ---------- alone, paired, tripled
def subsets(dish, most=3):
    """The partners to try together: each alone, each pair, the three (the `most` largest partners)."""
    from itertools import combinations
    rules = [r for r, _, _ in partners(dish)][:most]
    return [list(c) for k in range(1, len(rules) + 1) for c in combinations(rules, k)]


def compare(dish, substrat='nu', milieu='sans', kelvins=(273.15, 293.15, 313.15), steps=200, seed=1, progress=None, stop=None):
    """The dish's partners alone, paired and tripled, at each temperature, `steps` steps each. Returns rows:
    dict(qui, nombre, kelvin, etat, corps, cases, pourcent, periode, partis, parts, profondeur, ecart)."""
    rows, combos = [], subsets(dish)
    everyone = [r for r in range(len(dish['P']))]
    k = 0
    for keep in combos:
        for K in kelvins:
            u = make_world(dish, substrat, milieu, seed, without=[r for r in everyone if r not in keep])
            set_temperature(u, K)
            t0, given = u.total(), 0.
            follow = Suivi(u, dish)
            for _ in range(steps):
                if stop and stop():
                    return rows
                u.step()
                given += bath(u, K)
                follow.add(u)
            m = follow.last
            rows.append(dict(qui=[dish['noms'][r] for r in keep], nombre=len(keep), kelvin=float(K), etat=follow.state(), corps=m['corps'],
                             cases=m['cases'], pourcent=100 * m['cases'] / max(follow.first['cases'], 1), periode=follow.period(),
                             partis=[dish['noms'][r] for r in follow.missing()],
                             parts={dish['noms'][r]: m['parts'].get(r, 0.) for r in keep},
                             profondeur={dish['noms'][r]: m['profondeur'].get(r) for r in keep},
                             ecart=abs((u.total() - given - u.light_in + u.heat_out) / t0 - 1)))
            k += 1
            if progress:
                progress(k, len(combos) * len(kelvins))
    return rows


def founders(parent):
    """The founder of each rule in a dish: itself, or the rule its mutations started from."""
    parent = np.asarray(parent)
    out = np.arange(len(parent))
    for i in range(len(parent)):
        j, seen = i, 0
        while parent[j] >= 0 and seen < len(parent):
            j, seen = int(parent[j]), seen + 1
        out[i] = j
    return out


def measure(u):
    """The body now: dict(corps, cases, part_corps, parts {rule: share of all matter}, profondeur {rule: depth},
    morceaux [cells of each body], centre, masque)."""
    total = u.A.sum(axis=0)
    occ = total > corps.THR
    lab = corps.label(occ, u.closed)
    sizes = np.bincount(lab.ravel())
    sizes[0] = 0
    bodies = sorted((int(x) for x in sizes if x >= corps.MIN_CELLS), reverse=True)
    all_matter = float(total.sum()) or 1.
    G = founders(u.parent)[u.G]                         # a partner counts with its own mutants (its lineage)
    rules = np.unique(G[total > 1e-9])
    shares = {int(r): float(total[G == r].sum()) / all_matter for r in rules}
    out = dict(corps=len(bodies), cases=bodies[0] if bodies else 0, morceaux=bodies, parts=shares, profondeur={},
               part_corps=0., centre=None, masque=None)
    if bodies:
        mask = lab == int(sizes.argmax())
        pts = np.argwhere(mask)
        c = pts.mean(axis=0)
        d = np.sqrt(((pts - c) ** 2).sum(axis=1))
        d = d / (np.sqrt((d ** 2).mean()) or 1.)
        w, g = total[mask], G[mask]
        out.update(part_corps=float(w.sum()) / all_matter, centre=c, masque=mask,
                   profondeur={int(r): float((d * w)[g == r].sum() / w[g == r].sum()) for r in np.unique(g)})
    return out


CYCLES = 3                          # a beat is seen at least this many times in the window (PROPOSAL)
SHORTEST = 8                        # a beat lasts at least this many steps: faster is the flicker of a measure (PROPOSAL)


def beat(x, least=64):
    """The period of a series in steps, or None: the highest peak of its spectrum among the periods of at least
    SHORTEST steps seen at least CYCLES times, if it stands above the spectrum of red noise with the same lag-1
    autocorrelation at the 95 % level for the whole window (Torrence and Compo 1998, with a correction for the
    number of peaks looked at)."""
    x = np.asarray(x, float)
    n = len(x)
    if n < least or x.std() < 1e-9:
        return None
    t = np.arange(n)
    x = x - np.polyval(np.polyfit(t, x, 1), t)
    a = float(np.corrcoef(x[:-1], x[1:])[0, 1]) if x[:-1].std() > 0 and x[1:].std() > 0 else 0.
    a = min(max(a, 0.), .99)
    p = np.abs(np.fft.rfft(x)) ** 2
    k = np.arange(len(p))
    red = (1 - a * a) / (1 + a * a - 2 * a * np.cos(2 * np.pi * k / n))
    ok = (k >= CYCLES) & (k <= n / SHORTEST)
    if not ok.any():
        return None
    red = red / red[1:].mean() * p[1:].mean()
    ratio = np.where(ok, p / red, 0.)
    best = int(ratio.argmax())
    # each ratio is about exponential (chi-square 2 halved) under red noise: 5 % for the whole window, not per peak
    return n / best if ratio[best] > np.log(ok.sum() / .05) else None


class Suivi:
    """A dish followed step by step."""
    def __init__(self, u, dish):
        self.dish, self.rows = dish, []
        self.first = measure(u)
        self.dish = dict(dish, noms=list(dish['noms']))      # its own list of names: arrivals are added to it
        self.partners = [r for r, _, _ in partners(dish) if float(u.A[:, u.G == r].sum()) > 0]
        self.add(u)

    def add(self, u):
        m = measure(u)
        self.last = m
        self.roles = lumiere.traits(u.P, u.Q) if lumiere.on(u.settings) else None
        self.energy = (u.light_in, u.heat_out) if u.settings.get('lumiere') else None
        self.rows.append((int(u.tick), m['corps'], m['cases'], m['part_corps']))
        return m

    def arrived(self, rules, names):
        """Species put down in the dish with the pipette: followed from now on."""
        self.dish['noms'] = self.dish['noms'] + [''] * (max(rules) + 1 - len(self.dish['noms']))
        for r, name in zip(rules, names):
            self.dish['noms'][r] = name
            self.partners.append(r)

    def state(self):
        """tient, divise, defait or gonfle, from the last look against the first."""
        m, c0 = self.last, max(self.first['cases'], 1)
        big = [x for x in m['morceaux'] if x >= .25 * c0]
        if len(big) > max(1, len([x for x in self.first['morceaux'] if x >= .25 * c0])):   # more big bodies than at the start
            return 'divise'
        if m['cases'] < .5 * c0:
            return 'defait'
        if m['cases'] > 2 * c0:
            return 'gonfle'
        return 'tient'

    def missing(self):
        """Partners that have left the dish (under 1 % of the matter)."""
        return [r for r in self.partners if self.last['parts'].get(r, 0.) < .01]

    def period(self, least=64):
        """The rhythm of the body's size over the last steps, in steps, or None when it does not beat.
        1.19.2: at least CYCLES cycles in the window, and the peak must stand above red noise (the same lag-1
        autocorrelation) at the 95 % level, and last at least SHORTEST steps. Before, a peak at 2 cycles was enough: one dip and one rise read as a
        beat of half the window (« bat tous les 128 pas », « tous les 32 pas » in the owner's dishes, 4 December)."""
        return beat(np.array([r[2] for r in self.rows[-256:]], float), least)

    def text(self):
        from .i18n import tr, label
        m = self.last
        names = self.dish['noms']
        def depth(r):
            d = m['profondeur'].get(r)
            return tr('lab.boite.prof', 'prof. {d:.2f}').format(d=d) if d is not None else tr('lab.boite.hors_du_corps', 'hors du corps')
        def role(r):
            if self.roles is None or r >= len(self.roles[0]):
                return ''
            words = [w for w, v in ((tr('lab.boite.plante', 'plante'), self.roles[0][r]), (tr('lab.boite.champignon', 'champignon'), self.roles[1][r])) if v >= .5]
            return f" ({', '.join(words)})" if words else ''
        who = ' · '.join(f"{names[r]}{role(r)} {m['parts'].get(r, 0) * 100:.0f} %, {depth(r)}" for r in self.partners)
        other = 1 - sum(m['parts'].get(r, 0.) for r in self.partners)
        if other >= .01:                                     # matter of species that were not partners when the body was put down
            who += tr('lab.boite.autres', ' · autres {p:.0f} %').format(p=other * 100)
        who += tr('lab.boite.chaque_partenaire', ' (chaque partenaire compte avec ses mutantes)')
        gone = self.missing()
        per = self.period()
        state = self.state()
        return (tr('lab.boite.etat_corps_cases', '{state} · {corps} corps · {cases} cases ({p:.0f} % du départ)').format(
                    state=label('etats', state, STATES[state]), corps=m['corps'], cases=m['cases'], p=m['cases'] / max(self.first['cases'], 1) * 100)
                + (tr('lab.boite.bat_tous_les', ' · bat tous les {per:.0f} pas').format(per=per) if per else '') + f'\n{who}'
                + ('\n' + tr('lab.boite.lumiere_recue', 'lumière reçue {v:.1f}').format(v=self.energy[0])
                   + (tr('lab.boite.chaleur_sortie', ' · chaleur sortie par les faces {v:.1f}').format(v=self.energy[1]) if self.energy[1] > 0 else '')
                   if self.energy else '')
                + ('\n' + tr('lab.boite.partie', 'partie : {names}').format(names=', '.join(names[r] for r in gone)) if gone else ''))


def picture(u, m=None, focus=None):
    """The dish as crisp pixels: the plane through the body's centre (or the middle), (h, w, 3) uint8. With focus
    (rules of a located species): the plane through that species' densest cell, every other cell faded, and a ring
    around the densest cell."""
    m = m or measure(u)
    pos = int(round(m['centre'][0])) if m['centre'] is not None else u.n // 2
    found = locate(u, focus) if focus else None
    if found:
        pos = found['point'][0]
    rgb = corps.cut_picture(u.A.sum(axis=0), u.G, colours(u.P), 0, pos)
    k = rgb.shape[0] // u.n
    if found:
        keep = np.kron(found['mask'][pos], np.ones((k, k), bool))
        rgb[~keep] = (rgb[~keep] * .22).astype(np.uint8)
        y, z = found['point'][1] * k + k // 2, found['point'][2] * k + k // 2
        rr, cc = np.ogrid[:rgb.shape[0], :rgb.shape[1]]
        d = np.sqrt((rr - y) ** 2 + (cc - z) ** 2)
        rgb[(d >= 3 * k) & (d < 3 * k + max(1, k // 2))] = (255, 255, 255)
    for name, col in (('S', (70, 74, 86)),):                 # rocks in grey
        solid = np.kron(np.take(u.S, pos, axis=0), np.ones((k, k), bool))
        rgb[solid] = col
    food = np.kron(np.clip(np.take(u.F, pos, axis=0) * 3, 0, 1), np.ones((k, k)))[..., None]
    heat = np.kron(np.clip(np.take(u.H, pos, axis=0) * 3, 0, 1), np.ones((k, k)))[..., None]
    back = (rgb.astype(int).sum(axis=-1, keepdims=True) < 3 * 40)
    tint = np.clip(rgb + back * (food * np.array([10, 60, 25]) + heat * np.array([70, 25, 0])), 0, 255).astype(np.uint8)
    for w in (u.settings.get('lumiere') or {}).get('fenetres', []):       # windows on the picture's edges, in pale yellow
        ax, high = lumiere.side_of(w)
        if ax == 0:
            continue
        cells = np.flatnonzero(lumiere.window_mask((u.n, u.n), w.get('taille', 'moyen'))[pos])
        edge = (u.n - 1) * high
        for c in cells:
            r0, c0 = (edge, c) if ax == 1 else (c, edge)
            tint[r0 * k:(r0 + 1) * k, c0 * k:(c0 + 1) * k] = (255, 226, 120)
    return tint


def stamp():
    return time.strftime('%Y-%m-%d_%Hh%Mm%S')
