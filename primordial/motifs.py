"""Motifs (1.13.0): small groups that travel through bodies, "like organelles".

The owner: "une banque de motif, je peux en voir traverser les structures, comme des organelles".
Colour in the 3D view is the rule the matter carries, so what is seen crossing a body is a small patch of another
colour inside it. Here a motif is:
  a group of touching cells whose matter carries another rule than the main rule of the body it is in (its host),
  of at least MIN_CELLS cells and at most MAX_SHARE of its host, and mostly surrounded by its host (at least INSIDE
  of its faces touch the host).
At each look of `corps.Bodies` the motifs are found again and recognised: same rule (or a rule just born from it)
and close to where the motif was going, and no other motif of that rule nearly as close (when two could be it, the
motif is not guessed: it ends). A motif not found at one look is kept for GAP steps. Each followed motif keeps its
path, both where it is in the world and where it is in its host. Measures:
  parcours   how far it went inside its host, in a straight line (cells): from where it entered its host (or was
             first seen) to where it is, each end averaged over a quarter of its looks; the longest such line if it
             changed host. The host's centre moves when a large host changes shape, and this number with it.
  a_travers  how far it went through the matter it sits in: its move minus the move of that matter (the flow at
             its cells). Near 0 when it is carried; large when it passes through. It does not depend on the host's
             centre. Small groups flicker: a cell
             takes the rule of the matter that wins it, with some luck (vite.deposit), so a motif's centre shakes
             by about a cell from step to step. Added up step by step, that shaking would look like a long journey:
             so the straight line is used, not the sum (checked in 1.13.0 by looking at every step).
  traverse   (an organite only) it went through its matter at least the radius of its host, or passed from one body to another (a body that is
             still there, to a body that was already there: a host renamed by a fusion or a division is not a passage)
  vitesse    its straight move in the world over the time it was followed, cells per 100 steps
  courant    how it moves against the matter it sits in (the flow at its cells, averaged over its looks):
             « porté par le courant » (it goes where its matter flows, about as fast), « onde » (much faster than its
             matter, or elsewhere: the rule passes from cell to cell, the matter stays), « entre les deux »,
             « immobile ». A patch of rule can move without its matter moving, for the reason above.
A motif followed for at least LASTS steps that went at least TRAVELS cells in its host or through its matter is an
« organite ».
When it ends (it is no longer found, or the world stops), it goes to `done`: the notebook writes it to the world's
folder (motifs/), with its picture and the numbers of its rule, and the bank window lists them all.
PROPOSALS: every threshold below; the words of `courant`.
"""
import numpy as np

from .corps import THR, label, separation

MIN_CELLS = 6               # a motif has at least this many cells
MAX_SHARE = .25             # and at most this share of its host's cells
INSIDE = .75                # at least this share of its faces touch its host (a patch on the skin: about .6 to .7)
MATCH = 4.                  # cells beyond the expected move within which a motif is recognised at the next look
CLEAR = 2.                  # the next candidate of the same rule must be this many cells further, or the motif ends
GAP = 25                    # steps a motif may go unseen before it ends
TREND = 40                  # steps over which its way is read, to guess where it will be
LASTS = 60                  # steps followed to be an organite
TRAVELS = 4.                # cells gone inside its host, in a straight line, to be an organite
STILL = .002                # cells per step under which a motif is « immobile »
CROP = 12                   # cells each side of the motif kept for its picture
RECENT = 6                  # ended organites shown in the window


def find(total, G, lab, closed=(0, 0, 0)):
    """The motifs in the world now: [dict(rule, host, size, mass, centre, inside, cells, host_rule)], host = the
    body's label in `lab`, cells = flat indices. lab: the bodies (0 = none), as corps.Bodies labels them."""
    occ = lab > 0
    if not occ.any():
        return []
    shape = np.array(lab.shape)
    R = int(G.max()) + 1
    key = lab[occ].astype(np.int64) * R + G[occ]
    uk, inv = np.unique(key, return_inverse=True)
    sums = np.bincount(inv.ravel(), weights=total[occ])
    body, rule = uk // R, uk % R
    order = np.lexsort((-sums, body))                            # by body, the heaviest rule first
    first = np.r_[True, body[order][1:] != body[order][:-1]]
    main = np.full(int(lab.max()) + 1, -1, np.int64)
    main[body[order][first]] = rule[order][first]
    foreign = occ & (G != main[lab])
    if not foreign.any():
        return []
    raw = label(foreign, closed)
    ids, piece = np.unique(raw, return_inverse=True)            # 0 first: not foreign
    piece = piece.reshape(raw.shape)
    k = len(ids)
    f_idx = np.flatnonzero(foreign)
    pid = piece.ravel()[f_idx]
    size = np.bincount(pid, minlength=k)
    hosts = np.zeros(k, np.int64)
    hosts[pid] = lab.ravel()[f_idx]
    host_size = np.bincount(lab.ravel(), minlength=int(lab.max()) + 1)
    faces = np.zeros(k)
    inside = np.zeros(k)
    for ax in range(3):                                          # each face of the motif: does it touch its host?
        for step in (1, -1):
            nb_p = np.roll(piece, -step, axis=ax)
            nb_l = np.roll(lab, -step, axis=ax)
            if closed[ax]:                                       # beyond a closed wall is outside
                edge = [slice(None)] * 3
                edge[ax] = -1 if step == 1 else 0
                nb_p[tuple(edge)] = 0
                nb_l[tuple(edge)] = 0
            own = nb_p.ravel()[f_idx] != pid
            faces += np.bincount(pid[own], minlength=k)
            touch = own & (nb_l.ravel()[f_idx] == hosts[pid])
            inside += np.bincount(pid[touch], minlength=k)
    coords = np.stack(np.unravel_index(f_idx, lab.shape), axis=1).astype(float)
    centre = np.zeros((k, 3))
    for ax in range(3):
        if closed[ax]:
            centre[:, ax] = np.bincount(pid, coords[:, ax], minlength=k) / np.maximum(size, 1)
        else:
            a = coords[:, ax] / shape[ax] * 2 * np.pi
            centre[:, ax] = (np.arctan2(np.bincount(pid, np.sin(a), minlength=k), np.bincount(pid, np.cos(a), minlength=k))
                             % (2 * np.pi)) / (2 * np.pi) * shape[ax]
    w = total.ravel()[f_idx]
    mass = np.bincount(pid, w, minlength=k)
    out = []
    for j in range(1, k):
        if size[j] < MIN_CELLS or size[j] > MAX_SHARE * host_size[hosts[j]] or faces[j] <= 0 or inside[j] / faces[j] < INSIDE:
            continue
        cells = f_idx[pid == j]
        g = G.ravel()[cells]
        rw = np.bincount(g, weights=total.ravel()[cells])
        out.append(dict(rule=int(rw.argmax()), host=int(hosts[j]), size=int(size[j]), mass=float(mass[j]),
                        centre=centre[j], inside=float(inside[j] / faces[j]), cells=cells, host_rule=int(main[hosts[j]])))
    return out


def _crop(arr, c, n, r=CROP):
    """The cube of side 2r+1 around c, walls wrapping (a closed wall wraps too here: the picture only)."""
    idx = [np.arange(int(round(c[ax])) - r, int(round(c[ax])) + r + 1) % n[ax] for ax in range(3)]
    return arr[np.ix_(*idx)]


def measure(track, shape, closed=(0, 0, 0)):
    """The numbers of one followed motif (see the module's text)."""
    pts = track['points']
    hosts, stretches = 0, [[pts[0]]]
    disp, through = np.zeros(3), np.zeros(3)
    for i in range(1, len(pts)):
        a, b = pts[i - 1], pts[i]
        move = separation(a['c'], b['c'], shape, closed)
        disp += move
        through += move - (np.asarray(a['flux']) + np.asarray(b['flux'])) / 2 * (b['pas'] - a['pas'])
        if b['hote'] != a['hote']:                                 # its host's centre changes: a new stretch
            hosts += bool(b.get('passage'))
            stretches.append([])
        stretches[-1].append(b)
    net = 0.                                                       # in each host: from where it was to where it is,
    for part in stretches:                                         # each end averaged over a quarter of its looks
        if len(part) >= 2:
            k = max(1, len(part) // 4)
            ends = [np.mean([p['rel'] for p in part[:k]], axis=0), np.mean([p['rel'] for p in part[-k:]], axis=0)]
            net = max(net, float(np.linalg.norm(ends[1] - ends[0])))
    last = pts[-1]
    duration = last['pas'] - pts[0]['pas']
    radius = (3 * last['hote_cases'] / (4 * np.pi)) ** (1 / 3)
    word, ratio, speed = 'immobile', None, 0.
    if duration > 0:
        vm = disp / duration
        vf = np.mean([p['flux'] for p in pts], axis=0)
        speed, flow = float(np.linalg.norm(vm)), float(np.linalg.norm(vf))
        cos = float(vm @ vf) / max(speed * flow, 1e-12)
        ratio = float(vm @ vf) / flow ** 2 if flow > 1e-9 else None
        if speed < STILL:
            word = 'immobile'
        elif flow < .25 * speed or cos < 0 or (ratio is not None and ratio > 2):
            word = 'onde'
        elif ratio is not None and .5 <= ratio <= 1.5 and cos >= .7:
            word = 'porté par le courant'
        else:
            word = 'entre les deux'
    across = float(np.linalg.norm(through))
    organite = bool(duration >= LASTS and max(net, across) >= TRAVELS)
    return dict(numero=track['id'], regle=track['rule'], regle_hote=last['regle_hote'], regards=len(pts),
                debut=pts[0]['pas'], fin=last['pas'], duree=duration, cases=last['cases'],
                hote=last['hote'], hote_cases=last['hote_cases'], parcours=net, a_travers=across, changements_hote=hosts,
                traverse=bool(organite and (across >= radius or hosts > 0)), vitesse=speed * 100, courant=word,
                rapport_au_courant=ratio, organite=organite)


class Motifs:
    """The motifs followed from look to look (called by corps.Bodies.look)."""

    def __init__(self):
        self.live, self.next, self.done, self.recent = {}, 1, [], []
        self.seen = self.organites = self.crossed = self.changed = 0
        self.marks = []                                          # (rule, centre, radius) of the followed motifs, for the view
        self.names, self.prev_names = set(), set()               # the bodies at this look and at the one before

    def look(self, u, lab, names, total, centres, closed=(0, 0, 0)):
        """Find the motifs, recognise the followed ones, end the lost ones. names: label -> body name;
        centres: body name -> its centre now."""
        shape = lab.shape
        self.prev_names, self.names = self.names, set(names.values())
        found = find(total, u.G, lab, closed)
        flow = getattr(u, 'last_flow', None)
        parent = getattr(u, 'parent', None)
        size = np.bincount(lab.ravel())
        pairs = []
        for t, tr in self.live.items():
            last = tr['points'][-1]
            pred = np.asarray(last['c'], float)
            back = [p for p in tr['points'][:-1] if p['pas'] >= last['pas'] - TREND]
            if back:                                               # where it was going, over its last TREND steps (not one
                prev = back[0]                                     # step: a small group shakes)
                v = separation(prev['c'], last['c'], shape, closed) / max(last['pas'] - prev['pas'], 1)
                pred = pred + v * (u.tick - last['pas'])
                reach = MATCH + .5 * float(np.linalg.norm(v)) * (u.tick - last['pas'])
            else:
                reach = MATCH
            for j, m in enumerate(found):
                same = m['rule'] == tr['rule'] or (parent is not None and m['rule'] < len(parent) and parent[m['rule']] == tr['rule'])
                if not same:
                    continue
                d = float(np.linalg.norm(separation(pred, m['centre'], shape, closed)))
                if d <= reach:
                    pairs.append((d, t, j))
        near = {}
        for d, t, j in pairs:                                      # the two closest candidates of each motif
            near.setdefault(t, []).append(d)
        unclear = {t for t, ds in near.items() if len(ds) > 1 and sorted(ds)[1] < sorted(ds)[0] + CLEAR}
        taken_t, taken_j = set(), set()
        for d, t, j in sorted(pairs):
            if t in taken_t or j in taken_j or t in unclear:
                continue
            taken_t.add(t)
            taken_j.add(j)
            self._add(self.live[t], found[j], u, lab, names, total, centres, flow, size, closed)
        for t in [t for t in self.live if t not in taken_t]:
            if t in unclear or u.tick - self.live[t]['points'][-1]['pas'] > GAP:
                self._end(self.live.pop(t), u, shape, closed)
        for j, m in enumerate(found):
            if j not in taken_j:
                tr = dict(id=self.next, rule=m['rule'], points=[])
                self.next += 1
                self.seen += 1
                self.live[tr['id']] = tr
                self._add(tr, m, u, lab, names, total, centres, flow, size, closed)
        self.marks = [(tr['rule'], np.asarray(tr['points'][-1]['c']), 1 + (3 * tr['points'][-1]['cases'] / (4 * np.pi)) ** (1 / 3))
                      for tr in self.live.values()]

    def _add(self, tr, m, u, lab, names, total, centres, flow, size, closed):
        name = names.get(m['host'], m['host'])
        hc = centres.get(name)
        if hc is None:
            hc = m['centre']
        f = (0., 0., 0.)
        if flow is not None and flow.shape[:3] == lab.shape:
            w = total.ravel()[m['cells']]
            f = tuple((flow.reshape(-1, 3)[m['cells']] * w[:, None]).sum(axis=0) / max(w.sum(), 1e-12))
        tr['rule'] = m['rule']
        before = tr['points'][-1]['hote'] if tr['points'] else name
        # a true passage: it left a body that is still there for a body that was already there (not a body renamed
        # by a fusion, nor a daughter just born around it)
        passage = bool(before != name and before in self.names and name in self.prev_names)
        tr['points'].append(dict(pas=int(u.tick), c=tuple(float(x) for x in m['centre']), hote=name,
                                 rel=tuple(float(x) for x in separation(hc, m['centre'], lab.shape, closed)),
                                 hc=tuple(float(x) for x in hc), cases=m['size'], hote_cases=int(size[m['host']]),
                                 regle_hote=m['host_rule'], flux=f, dedans=m['inside'], passage=passage))
        if len(tr['points']) >= 2:                                 # what its picture needs, kept at its last look
            mine = np.zeros(lab.size, bool)
            mine[m['cells']] = True
            n = lab.shape
            tr['crop'] = dict(total=_crop(total, m['centre'], n).astype(np.float32), G=_crop(u.G, m['centre'], n),
                              hote=_crop(lab == m['host'], m['centre'], n), motif=_crop(mine.reshape(n), m['centre'], n))

    def _end(self, tr, u, shape, closed):
        if len(tr['points']) < 2:
            return
        mes = measure(tr, shape, closed)
        if not mes['organite']:
            return
        self.organites += 1
        self.crossed += mes['traverse']
        self.changed += mes['changements_hote'] > 0
        P, Q = getattr(u, 'P', None), getattr(u, 'Q', None)
        tr['mesures'] = mes
        tr['P'] = None if P is None else np.asarray(P[tr['rule']], float).tolist()
        tr['Q'] = None if Q is None else np.asarray(Q[tr['rule']], float).tolist()
        tr['colour'] = None
        if P is not None:
            from .univers import colours
            tr['colour'] = tuple(float(x) for x in colours(np.asarray(P, float)[[tr['rule']]])[0])
            tr['palette'] = colours(np.asarray(P, float))
        tr['shape'] = tuple(int(x) for x in shape)
        tr['closed'] = tuple(int(x) for x in closed)
        self.done.append(tr)
        self.recent = (self.recent + [mes])[-RECENT:]

    def finish(self, u, shape, closed=(0, 0, 0)):
        """The world stops: every followed motif ends. Returns and empties `done`."""
        for t in list(self.live):
            self._end(self.live.pop(t), u, shape, closed)
        return self.take()

    def take(self):
        out, self.done = self.done, []
        return out

    def followed(self, shape, closed=(0, 0, 0), least=2):
        """The motifs followed now, longest followed first: [measure(...)]."""
        out = [measure(tr, shape, closed) for tr in self.live.values() if len(tr['points']) >= least]
        return sorted(out, key=lambda x: (-x['organite'], -x['parcours']))

    def summary(self):
        return dict(suivis=len(self.live), vus=self.seen, organites=self.organites, traversent=self.crossed,
                    changent=self.changed)


def mask(G, total, marks, closed=(0, 0, 0)):
    """The cells of the followed motifs now, for the colour mode « motifs »: around each motif's last centre, the
    cells of its rule that hold matter. Between two looks a motif moves a little: the box is a few cells wider."""
    out = np.zeros(G.shape, bool)
    n = G.shape
    for rule, c, radius in marks:
        r = int(np.ceil(radius)) + 1
        idx = []
        for ax in range(3):
            i = np.arange(int(round(c[ax])) - r, int(round(c[ax])) + r + 1)
            idx.append(i[(i >= 0) & (i < n[ax])] if closed[ax] else i % n[ax])
        box = np.ix_(*idx)
        out[box] |= (G[box] == rule) & (total[box] > THR)
    return out


def picture(tr):
    """The picture of an ended motif: the plane of its last look that best holds its path, its host outlined,
    the motif outlined, and its path inside its host (yellow dots, the last one white). (h, w, 3) uint8."""
    from .corps import cut_picture
    crop, pts = tr['crop'], tr['points']
    r = crop['total'].shape[0] // 2
    rel = np.array([p['rel'] for p in pts], float)
    ax = int(np.argmin(rel.std(axis=0))) if len(rel) > 1 else 0
    img = cut_picture(crop['total'], crop['G'], tr.get('palette'), ax, r, outlines=(crop['hote'], crop['motif']))
    k = img.shape[0] // crop['total'].shape[[a for a in range(3) if a != ax][0]]
    last = pts[-1]
    shape = tr.get('shape', crop['total'].shape)
    host = r + separation(last['c'], last['hc'], shape, tr.get('closed', (0, 0, 0)))       # the host's centre in the crop
    keep = [a for a in range(3) if a != ax]
    xy = [(host[keep] + p[keep]) for p in rel]
    img = img.copy()
    h, w = img.shape[:2]

    def dot(p, size, colour):
        y, x = (p[0] + .5) * k, (p[1] + .5) * k
        y0, y1, x0, x1 = int(y - size), int(y + size) + 1, int(x - size), int(x + size) + 1
        if y1 <= 0 or x1 <= 0 or y0 >= h or x0 >= w:
            return
        img[max(y0, 0):min(y1, h), max(x0, 0):min(x1, w)] = colour
    for a, b in zip(xy, xy[1:]):
        for s in np.linspace(0, 1, 12):
            dot(a + (b - a) * s, max(1, k // 6), (230, 190, 60))
    for p in xy:
        dot(p, max(2, k // 4), (255, 215, 70))
    if xy:
        dot(xy[-1], max(3, k // 3), (255, 255, 255))
    return img
