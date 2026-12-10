"""Bodies followed over time: each separate piece of matter gets a number that it keeps from one look to the
next; when one body becomes two that last, it is a division; when two become one, a fusion.

  look every `every` steps; a body is a connected piece (cells touching by a face, more than 0.1 of matter,
  at least `min_cells` cells; across a Pac-Man wall two touching pieces are one, across a closed wall not).
  Between two looks, bodies are matched by the cells they share. The larger daughter keeps the mother's
  number, the smaller gets a new one. A division is CONFIRMED only if, `confirm` looks later, both daughters
  still exist apart; if they fused back, it is written as « annulée ». All thresholds are PROPOSALS.
  Each division is also pictured, in the plane that goes through both daughters (crisp pixels, colour = the
  species, outline = the bodies concerned): 1 the mother at the look before, 2 the first look apart, 3 the look
  that confirms or cancels it. `take_pictures` hands them over once the division is settled.
  A confirmed division is then followed: « rejointe » when its two daughters are in one body again (directly, or
  each through the bodies that swallowed it), with how many steps they stayed apart; « durable » once they have
  been apart `durable` steps; « une fille a disparu » when one of them falls apart below the size of a body.
  A body whose daughters keep coming back to it « bat » (see `beats`).
Pure NumPy (SciPy used when present: same answer, faster).
"""
import numpy as np

THR, MIN_CELLS = .1, 20
MOVING, READINGS = 8, 4                                   # bodies whose spirals are read; readings averaged (PROPOSALS)
DURABLE = 200                                           # steps apart after which a division counts as lasting (PROPOSAL)
BG = np.array([12., 14., 21.])
PICTURE = 384                                           # about this many pixels a side, by a whole number per cell


def centre(mask):
    """Centre of a piece, walls wrapping (circular mean on each axis), in cell coordinates."""
    n = np.array(mask.shape, float)
    pts = np.argwhere(mask).astype(float)
    ang = pts / n * 2 * np.pi
    return (np.arctan2(np.sin(ang).mean(axis=0), np.cos(ang).mean(axis=0)) % (2 * np.pi)) / (2 * np.pi) * n


def centre_walls(mask, closed=(0, 0, 0)):
    """Centre of a piece: circular mean across an open (Pac-Man) wall, plain mean across a closed one."""
    c = centre(mask)
    if any(closed):
        plain = np.argwhere(mask).mean(axis=0)
        c = np.where(np.asarray(closed, bool), plain, c)
    return c


def separation(c0, c1, n, closed=(0, 0, 0)):
    """The vector from c0 to c1: the shortest way round across open walls, straight across closed ones.
    n: the side, or the three sides."""
    n = np.broadcast_to(np.asarray(n, float), (3,))
    d = np.asarray(c1, float) - np.asarray(c0, float)
    wrap = (d + n / 2) % n - n / 2
    return np.where(np.asarray(closed, bool), d, wrap)


def plane_through(c0, c1, n):
    """The axis-aligned plane that best holds two centres: (axis, position). n: the side, or the three sides."""
    n = np.broadcast_to(np.asarray(n, float), (3,))
    d = (np.asarray(c1) - np.asarray(c0) + n / 2) % n - n / 2      # shortest way round
    ax = int(np.argmin(np.abs(d)))
    return ax, int(round(c0[ax] + d[ax] / 2)) % int(n[ax])


def cut_picture(total, G, colours, ax, pos, outlines=()):
    """One plane of the world as crisp pixels: colour of the species, brightness of the matter, the given
    pieces outlined in white. Returns (h, w, 3) uint8, each cell a square of whole pixels."""
    t = np.take(total, pos, axis=ax)
    g = np.take(G, pos, axis=ax)
    light = np.clip(t, 0, 1)[..., None] ** .6
    col = colours[np.clip(g, 0, len(colours) - 1)] * 255 if colours is not None else np.full(g.shape + (3,), 200.)
    rgb = col * light + BG * (1 - light)
    for m in outlines:
        m = np.take(m, pos, axis=ax)
        edge = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
        rgb[edge] = .45 * rgb[edge] + .55 * 255
    k = max(1, PICTURE // max(rgb.shape[:2]))
    return np.kron(np.clip(rgb, 0, 255).astype(np.uint8), np.ones((k, k, 1), np.uint8))


def label(occ, closed=(0, 0, 0)):
    """Connected pieces of `occ` (face neighbours), walls wrapping where they are open. Returns int labels (0 = empty)."""
    try:
        from scipy import ndimage
        lab, n = ndimage.label(occ)
        parent = np.arange(n + 1)

        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a
        for ax in range(3):
            if closed[ax]:
                continue
            a, b = np.take(lab, 0, axis=ax), np.take(lab, occ.shape[ax] - 1, axis=ax)
            m = (a > 0) & (b > 0)
            for x, y in zip(a[m], b[m]):
                rx, ry = find(x), find(y)
                if rx != ry:
                    parent[rx] = ry
        return np.array([find(i) for i in range(n + 1)])[lab]
    except ImportError:
        lab = np.where(occ, np.arange(1, occ.size + 1).reshape(occ.shape), 0)
        while True:
            before = lab
            for ax in range(3):
                for s in (1, -1):
                    r = np.roll(lab, s, axis=ax)
                    if closed[ax]:                         # nothing comes round a closed wall
                        edge = [slice(None)] * 3
                        edge[ax] = 0 if s == 1 else -1
                        r[tuple(edge)] = 0
                    lab = np.where(occ, np.maximum(lab, r), 0)
            if np.array_equal(lab, before):
                return lab


class Bodies:
    def __init__(self, every=20, min_cells=MIN_CELLS, confirm=3, durable=DURABLE):
        self.every, self.min_cells, self.confirm, self.durable = every, min_cells, confirm, durable
        self.prev, self.ids, self.next_id = None, {}, 1
        self.events, self.pending = [], []
        self.count, self.divisions, self.fusions = 0, 0, 0
        self.looks = 0
        self.snaps, self.ready, self.numbered = {}, [], 0       # pictures of divisions, until they are settled
        self.cancelled = 0
        self.track = {}                                          # body -> [(step, centre, cells)], the last `memory` looks
        self.memory = 8
        self.motion = {}                                         # body -> its last spiral readings (tourbillons.py)
        from .motifs import Motifs
        self.motifs = Motifs()                                   # small groups of another rule crossing bodies (motifs.py)
        from .planeurs import Planeurs
        self.planeurs = Planeurs()                               # bodies that move, and why (planeurs.py)
        self.open = []                                           # confirmed divisions whose daughters are still apart
        self.rejoined, self.lasting, self.lost = 0, 0, 0
        self.lasting_rejoined, self.lasting_lost = 0, 0          # of the lasting ones: rejoined later, a daughter lost later
        self.apart = []                                          # steps apart, for each division that rejoined
        self.returns = {}                                        # mother -> steps apart, each time a daughter came back

    def look(self, u):
        """Look at the world now. Returns the events written at this look (divisions, fusions, confirmations)."""
        total = u.A.sum(axis=0)
        P = getattr(u, 'P', None)
        colours = None
        if P is not None:
            from .univers import colours as palette
            colours = palette(np.asarray(P, float))
        lab = label(total > THR, getattr(u, 'closed', (0, 0, 0)))
        ids, cnt = np.unique(lab[lab > 0], return_counts=True)
        small = ids[cnt < self.min_cells]
        if len(small):
            lab = np.where(np.isin(lab, small), 0, lab)
            ids, cnt = ids[cnt >= self.min_cells], cnt[cnt >= self.min_cells]
        size = dict(zip(ids.tolist(), cnt.tolist()))
        names, new_events = {}, []
        if self.prev is None:
            for k in ids.tolist():
                names[k] = self._new()
        else:
            both = (self.prev > 0) & (lab > 0)
            pairs, shared = np.unique(np.stack([self.prev[both], lab[both]]), axis=1, return_counts=True)
            old_to, new_from = {}, {}
            for (a, b), c in zip(pairs.T.tolist(), shared.tolist()):
                old_to.setdefault(a, []).append((c, b))
                new_from.setdefault(b, []).append((c, a))
            claimed = {}
            for a, outs in old_to.items():                 # each old body goes on in the new piece it shares most with
                outs.sort(reverse=True)
                claimed.setdefault(outs[0][1], []).append((outs[0][0], a))
            for b in ids.tolist():
                if b in claimed:
                    claimed[b].sort(reverse=True)
                    names[b] = self.ids[claimed[b][0][1]]
                    if len(claimed[b]) > 1:                # two or more bodies became this one
                        self.fusions += 1
                        new_events.append(dict(pas=u.tick, quoi='fusion', corps=names[b],
                                               avec=[self.ids[a] for _, a in claimed[b][1:]], cases=size[b]))
                else:
                    names[b] = None
            for a, outs in old_to.items():                 # one old body spread over two or more new ones
                daughters = [b for c, b in outs if names.get(b) is None and c >= .1 * self.prev_size[a] and size[b] >= self.min_cells]
                for b in daughters:
                    names[b] = self._new()
                    ev = dict(pas=u.tick, quoi='division', mere=self.ids[a], filles=[self.ids[a], names[b]],
                              cases=[size[outs[0][1]], size[b]], especes=[_main_rule(u, lab == outs[0][1]), _main_rule(u, lab == b)],
                              espece_mere=_main_rule(u, self.prev == a, prev=self.prev_G), statut='à confirmer')
                    self.numbered += 1
                    ev['numero'] = self.numbered
                    big, small_ = lab == outs[0][1], lab == b
                    ax, pos = plane_through(centre(big), centre(small_), lab.shape)
                    self.snaps[ev['numero']] = dict(
                        plan=(ax, pos), pas_avant=self.prev_tick, pas_separation=u.tick,
                        avant=cut_picture(self.prev_total, self.prev_G, colours, ax, pos, [self.prev == a]),
                        separation=cut_picture(total, u.G, colours, ax, pos, [big, small_]))
                    self.events.append(ev)
                    self.pending.append((self.looks + self.confirm, ev))
                    new_events.append(ev)
            for b in ids.tolist():                         # a body that appeared from nothing big enough before
                if names[b] is None:
                    names[b] = self._new()
        alive = set(names.values())
        for due, ev in list(self.pending):
            if self.looks + 1 >= due:
                self.pending.remove((due, ev))
                ok = all(f in alive for f in ev['filles'])
                ev['statut'] = 'confirmée' if ok else 'annulée'
                if ok:                                     # confirmed and cancelled ones are counted apart: the n-th confirmed is n
                    self.divisions += 1
                    ev['rang'] = self.divisions
                    self.open.append(dict(rang=ev['rang'], pas=ev['pas'], mere=ev['mere'], filles=list(ev['filles']),
                                          now=list(ev['filles']), durable=False))
                else:
                    self.cancelled += 1
                    ev['rang'] = self.cancelled
                snap = self.snaps.pop(ev.get('numero'), None)
                if snap is not None:
                    ax, pos = snap['plan']
                    mine = [lab == k for k, name in names.items() if name in ev['filles']]
                    snap['fin'] = cut_picture(total, u.G, colours, ax, pos, mine)
                    snap['pas_fin'] = u.tick
                    self.ready.append((ev['rang'], ev['statut'], snap))
                new_events.append(dict(pas=u.tick, quoi='division ' + ev['statut'], filles=ev['filles'], numero=ev.get('numero'), rang=ev['rang']))
        new_events += self._follow(u.tick, new_events, alive)
        closed = getattr(u, 'closed', (0, 0, 0))
        for k, name in names.items():                            # where each body is, for couples()
            self.track.setdefault(name, []).append((u.tick, centre_walls(lab == k, closed), size[k]))
            del self.track[name][:-self.memory]
        for name in [x for x in self.track if x not in set(names.values())]:
            del self.track[name]
        flow = getattr(u, 'last_flow', None)                     # how the largest bodies turn: rotation, spirals
        if flow is not None and flow.shape[:3] == total.shape:
            from .tourbillons import skin, spiral
            for k in sorted(names, key=lambda k: -size[k])[:MOVING]:
                body = lab == k
                reading = spiral(flow, total, body, closed)
                if reading:
                    reading['peau'] = skin(flow, total, body, closed)
                    reading['pas_monde'] = u.tick
                    self.motion.setdefault(names[k], []).append(reading)
                    del self.motion[names[k]][:-READINGS]
        for name in [x for x in self.motion if x not in set(names.values())]:
            del self.motion[name]
        here = {name: self.track[name][-1][1] for name in names.values()}
        self.motifs.look(u, lab, names, total, here, closed)
        self.planeurs.look(u, lab, names, total, here, closed)
        self.closed, self.side = closed, lab.shape
        self.prev, self.prev_size, self.prev_G = lab, size, u.G.copy()
        self.prev_total, self.prev_tick = total.astype(np.float32), u.tick
        self.ids = names
        self.count = len(ids)
        self.looks += 1
        self.events += [e for e in new_events if e['quoi'] == 'fusion']
        return new_events

    def _follow(self, tick, events, alive):
        """What became of the confirmed divisions at this look: rejoined, lasting, or a daughter gone."""
        out = []
        for ev in events:
            if ev['quoi'] == 'fusion':                     # a swallowed daughter goes on inside the body that took it
                for d in self.open:
                    d['now'] = [ev['corps'] if x in ev['avec'] else x for x in d['now']]
        for d in list(self.open):
            gap = tick - d['pas']
            if d['now'][0] == d['now'][1]:
                self.open.remove(d)
                self.rejoined += 1
                self.lasting_rejoined += d['durable']
                self.apart.append(gap)
                self.returns.setdefault(d['mere'], []).append(gap)
                out.append(dict(pas=tick, quoi='division rejointe', mere=d['mere'], filles=d['filles'], rang=d['rang'],
                                dans=d['now'][0], separees=gap))
            elif not all(x in alive for x in d['now']):
                self.open.remove(d)
                self.lost += 1
                self.lasting_lost += d['durable']
                out.append(dict(pas=tick, quoi='division : une fille a disparu', mere=d['mere'], filles=d['filles'],
                                rang=d['rang'], separees=gap))
            elif not d['durable'] and gap >= self.durable:
                d['durable'] = True
                self.lasting += 1
                out.append(dict(pas=tick, quoi='division durable', mere=d['mere'], filles=d['filles'], rang=d['rang'],
                                separees=gap))
        return out

    def beats(self, least=2):
        """Bodies whose daughters came back to them at least `least` times: [(body, [steps apart, ...])], the most
        returns first. They pull apart and join again, over and over."""
        out = [(m, gaps) for m, gaps in self.returns.items() if len(gaps) >= least]
        return sorted(out, key=lambda x: -len(x[1]))

    def summary(self):
        """The divisions in one line: confirmed, and what became of them."""
        if not self.divisions:
            return f'{self.divisions} divisions confirmées'
        # each confirmed division is counted once: rejoined before `durable` steps, lost before, lasting, or still open
        early = self.rejoined - self.lasting_rejoined
        still = self.lasting - self.lasting_rejoined - self.lasting_lost
        waiting = self.divisions - early - (self.lost - self.lasting_lost) - self.lasting
        parts = [f'{early} rejointes avant {self.durable} pas']
        quick = [a for a in self.apart if a < self.durable]
        if quick:
            parts[0] += f' (médiane {int(np.median(quick))} pas)'
        text = f'{self.lasting} séparées {self.durable} pas ou plus'
        if self.lasting:
            text += f' (dont {self.lasting_rejoined} rejointes plus tard, {still} encore séparées)'
        parts.append(text)
        if self.lost:
            parts.append(f'{self.lost} avec une fille disparue')
        if waiting:
            parts.append(f'{waiting} trop récentes pour juger')
        return f'{self.divisions} divisions confirmées : ' + ' · '.join(parts)

    def motions(self, least=2):
        """How the largest bodies move around their own centre, averaged over their last readings, largest first:
        [dict(corps, cases, tour, tangentiel, radial, pas, mot, respire, taille, grandeur, regards, peau, reseau)]
        (tourbillons.average)."""
        from .tourbillons import average
        out = []
        for name, readings in self.motion.items():
            if len(readings) >= least and name in self.track:
                out.append(dict(average(readings), corps=name, cases=self.track[name][-1][2]))
        return sorted(out, key=lambda x: -x['cases'])

    def couples(self, near=None, looks=4):
        """Pairs of bodies close to each other, followed over their last `looks` looks: how their distance
        changes and how the line between them turns. A list of dicts, closest first. near: largest distance
        between centres (default a third of the cube). PROPOSAL: a pair « s'approche » or « s'éloigne » when its
        distance changes by more than one cell per 100 steps, « tourne » when the line between them turns by more
        than 10 degrees per 100 steps; else « immobile »."""
        n = getattr(self, 'side', None)
        if n is None:
            return []
        near = near or min(n) / 3
        names = [k for k, h in self.track.items() if len(h) >= looks]
        out = []
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                ha, hb = self.track[a][-looks:], self.track[b][-looks:]
                if [t for t, _, _ in ha] != [t for t, _, _ in hb]:
                    continue
                vecs = [separation(ca, cb, n, self.closed) for (_, ca, _), (_, cb, _) in zip(ha, hb)]
                dist = [float(np.linalg.norm(v)) for v in vecs]
                if dist[-1] > near:
                    continue
                span = max(ha[-1][0] - ha[0][0], 1)
                rate = (dist[-1] - dist[0]) / span * 100
                turns = []
                for v0, v1 in zip(vecs, vecs[1:]):
                    c = np.dot(v0, v1) / max(np.linalg.norm(v0) * np.linalg.norm(v1), 1e-9)
                    turns.append(np.degrees(np.arccos(np.clip(c, -1, 1))))
                turn = float(sum(turns)) / span * 100
                kind = ('s\'approche' if rate < -1 else 's\'éloigne' if rate > 1 else 'tourne' if turn > 10 else 'immobile')
                out.append(dict(corps=(a, b), distance=round(dist[-1], 1), vitesse=round(rate, 2), rotation=round(turn, 1),
                                genre=kind, cases=(ha[-1][2], hb[-1][2])))
        return sorted(out, key=lambda c: c['distance'])

    def take_pictures(self):
        """The pictures of the divisions settled since the last call: [(number, status, pictures)]."""
        out, self.ready = self.ready, []
        return out

    def _new(self):
        self.next_id += 1
        return self.next_id - 1


def _main_rule(u, mask, prev=None):
    """The rule carrying most of the matter in `mask`."""
    G = u.G if prev is None else prev
    if not mask.any():
        return -1
    total = u.A.sum(axis=0) if prev is None else np.ones(G.shape)
    w = np.bincount(G[mask].ravel(), weights=total[mask].ravel())
    return int(np.argmax(w))


def replay(rows):
    """For a saved world: follow its confirmed divisions through the fusions written in corps.csv (rows as read
    by csv.DictReader, details as JSON). Returns one dict per confirmed division: rang, pas, mere, filles,
    rejointe (step or None), separees (steps apart if it rejoined). Daughters that dissolved cannot be seen here."""
    import json
    started, out, opened = {}, [], []
    for r in rows:
        d = json.loads(r['details']) if r.get('details') else {}
        t, what = int(r['pas']), r['evenement']
        if what == 'division':
            started[d['numero']] = dict(pas=t, mere=int(r['corps']), filles=d['filles'])
        elif what == 'division confirmée':
            s0 = started.get(d['numero'], dict(pas=t, mere=d['filles'][0], filles=d['filles']))
            item = dict(rang=d['rang'], pas=s0['pas'], mere=s0['mere'], filles=s0['filles'], now=list(s0['filles']),
                        rejointe=None, separees=None)
            out.append(item)
            opened.append(item)
        elif what == 'fusion':
            for item in list(opened):
                item['now'] = [int(r['corps']) if x in d['avec'] else x for x in item['now']]
                if item['now'][0] == item['now'][1]:
                    item.update(rejointe=t, separees=t - item['pas'])
                    opened.remove(item)
    for item in out:
        item.pop('now')
    return out
