"""Robustness presets (1.25.0 pre-release): the lab's refinement test, for any glider, lead or mined world.

The same start in three settings, over the same physical time, as the glider page's tests and the lab's
refine_lead.py did (exploratory, one run per setting):
  ref    the wrapped cube of Study 10 (32 cells, faces joined), the world's own time step: 3,000 steps
  half   the time step halved: 6,000 steps
  fine   a grid 1.5 times finer (48 cells), the kernels 1.5 times wider, the ball zoomed 1.5 times: 6,750 steps
The body is followed as the largest piece above 5 % of the densest cell, every 5 reference steps; a jump of more than
4 reference cells between two looks is a hop to another piece and is left out of the path. Distances are in
reference cells. A setting is passed when its body travels by the tournament's rule (tournoi.TRAVEL cells or more,
straightness tournoi.STRAIGHT or more).
Verdicts: 'holds' (both refinements pass), 'space' (the finer grid only), 'time' (the half time step only),
'artefact' (it travels at the reference only), 'still' (it does not travel at the reference). The sealed engine
is used as it is; nothing here changes it. Nothing here is declared alive.
"""
import json
import math
import time
from pathlib import Path

import numpy as np

from . import corps
from . import tournoi as T
from . import univers3d as U

MODES = {           # physical-time factor (steps per reference step), space scale
    'ref': (1., 1.),
    'half': (2., 1.),
    'fine': (2.25, 1.5),
}
REF_STEPS, LOOK, HOP = 3000, 5, 4.


def zoom15(a):
    """A periodic 3D field zoomed 1.5 times by linear interpolation, each output cell at its own centre (as
    scipy.ndimage.zoom(a, 1.5, order=1, mode='grid-wrap', grid_mode=True), which the lab used)."""
    n = a.shape[0]
    m = int(round(n * 1.5))
    x = (np.arange(m) + .5) * n / m - .5
    i0 = np.floor(x).astype(int)
    f = x - i0
    i0 %= n
    i1 = (i0 + 1) % n
    out = a
    for ax in range(3):
        a0 = np.take(out, i0, axis=ax)
        a1 = np.take(out, i1, axis=ax)
        shape = [1, 1, 1]
        shape[ax] = m
        w = f.reshape(shape)
        out = a0 * (1 - w) + a1 * w
    return out


def circ_com(w):
    """Centre of a wrapped distribution, axis by axis (circular mean), as Study 10's (etude10.circ_com, sealed)."""
    n = w.shape[0]
    ang = 2 * np.pi * np.arange(n) / n
    out = []
    for ax in range(3):
        p = w.sum(axis=tuple(i for i in range(3) if i != ax))
        out.append(np.angle((p * np.exp(1j * ang)).sum()) * n / (2 * np.pi))
    return np.array(out)


def parts(entry):
    """(settings, seed, channels, emptied) of a tournament entry (tournoi.entry_of, day_entry, entry_from)."""
    d = entry['depart']
    cv = d.get('canal_vide', -1)
    emptied = () if cv is None or int(cv) < 0 else (int(cv),)
    return entry['monde'], int(d['graine']), int(d['canaux']), emptied


class Setting:
    """One of the three settings, stepped by the caller: advance(to_ref_time) steps it until its own clock reaches
    that physical time (in reference steps)."""

    def __init__(self, entry, mode):
        from .bases import universe
        from .espace_ouvert import _ball
        self.mode = mode
        self.F, self.scale = MODES[mode]
        settings, seed, channels, emptied = parts(entry)
        s = U.from_json(dict(settings, rate=0.))
        s['murs'] = [0, 0, 0]
        if mode == 'half':
            s['dt'] = float(s.get('dt', U.DT)) / 2
        if mode == 'fine':
            s['R'] = float(s['R']) * 1.5
        cfg = T.BALL
        n0 = int(cfg['n_rand'])
        self.n = int(round(n0 * self.scale))
        A = _ball(int(cfg['ball_cells']), float(cfg['ball_matter']), channels, n0, seed, emptied)
        if mode == 'fine':
            A = np.stack([zoom15(a) for a in A])
            A *= float(cfg['ball_matter']) / A.sum()
        self.R = float(s['R'])
        self.u = universe(s, n=self.n, channels=A.shape[0])
        self.u.A[:] = A
        self.u.G[:] = 0
        self.A0 = float(self.u.A.sum())
        self.end, self.every = int(round(REF_STEPS * self.F)), int(round(LOOK * self.F))
        self.t, self.pos, self.prev, self.hops, self.rows = 0, np.zeros(3), None, 0, []
        self.look()

    def look(self):
        u, n = self.u, self.n
        Tm = u.A.sum(0)
        lab = corps.label(Tm > max(.05 * float(Tm.max()), 1e-12))
        w = np.bincount(lab.ravel(), weights=Tm.ravel())
        w[0] = 0
        big = int(w.argmax())
        c = circ_com(np.where(lab == big, Tm, 0.))
        if self.prev is not None:
            d = (c - self.prev + n / 2) % n - n / 2
            if np.linalg.norm(d) / self.scale > HOP:
                self.hops += 1
            else:
                self.pos = self.pos + d / self.scale
        self.prev = c
        self.rows.append([self.t / self.F, *self.pos.round(3)])

    def done(self):
        return self.t >= self.end

    def advance(self, ref_time):
        """Step until this setting's own clock reaches ref_time reference steps (or its end)."""
        goal = min(int(round(ref_time * self.F)), self.end)
        while self.t < goal:
            self.u.step()
            self.t += 1
            if self.t % self.every == 0 or self.t == self.end:
                self.look()

    def result(self):
        P = np.array([r[1:4] for r in self.rows])
        seg = float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum()) if len(P) > 1 else 0.
        net = float(np.linalg.norm(P[-1] - P[0])) if len(P) else 0.
        st = net / max(seg, 1e-9)
        return dict(mode=self.mode, n=self.n, dt=float(self.u.dt), R=self.R,
                    pas=self.t, temps_ref=round(self.t / self.F, 1), distance=round(net, 2), chemin=round(seg, 2),
                    rectitude=round(st, 3), sauts=self.hops, voyage=bool(net >= T.TRAVEL and st >= T.STRAIGHT),
                    derive_matiere=round(float(self.u.A.sum() / self.A0 - 1), 12))


def verdict(res):
    """'holds', 'space', 'time', 'artefact' or 'still' from the three results (by mode)."""
    if not res['ref']['voyage']:
        return 'still'
    h, f = res['half']['voyage'], res['fine']['voyage']
    return 'holds' if h and f else 'space' if f else 'time' if h else 'artefact'


class Test:
    """The three settings stepped together, in step with physical time: tick() moves them by `chunk` reference
    steps. Saved in folder/robustesse_<code>_NNN/ : resultat.json and one path CSV per setting."""

    def __init__(self, source, folder=None, modes=('ref', 'half', 'fine')):
        self.source, self.modes = source, tuple(modes)
        self.settings = {m: Setting(source['entree'], m) for m in self.modes}
        self.ref_time, self.folder, self.t0 = 0., None, time.time()
        if folder is not None:
            base = Path(folder)
            base.mkdir(parents=True, exist_ok=True)
            k = 1
            stem = ''.join(ch if ch.isalnum() or ch in '-_' else '_' for ch in str(source.get('code', 'monde')))
            while (base / f'robustesse_{stem}_{k:03d}').exists():
                k += 1
            self.folder = base / f'robustesse_{stem}_{k:03d}'
            self.folder.mkdir()

    def done(self):
        return all(s.done() for s in self.settings.values())

    def progress(self):
        return min(self.ref_time / REF_STEPS, 1.)

    def tick(self, chunk=5.):
        self.ref_time = min(self.ref_time + chunk, REF_STEPS)
        for s in self.settings.values():
            s.advance(self.ref_time)

    def results(self):
        res = {m: s.result() for m, s in self.settings.items()}
        out = dict(format='robustesse/1', nom=self.source.get('nom'), code=self.source.get('code'), entree=self.source['entree'],
                   reglages=res, secondes=round(time.time() - self.t0))
        if set(self.modes) == set(MODES):
            out['verdict'] = verdict(res)
        return out

    def save(self):
        if self.folder is None:
            return None
        r = self.results()
        (self.folder / 'resultat.json').write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding='utf-8')
        for m, s in self.settings.items():
            with open(self.folder / f'chemin_{m}.csv', 'w', encoding='utf-8') as f:
                f.write('temps_ref,x,y,z\n')
                for row in s.rows:
                    f.write('%.1f,%.3f,%.3f,%.3f\n' % tuple(row))
        return self.folder

    def run(self, chunk=25., progress=None, stop=None):
        while not self.done():
            if stop and stop():
                break
            self.tick(chunk)
            if progress:
                progress(self)
        self.save()
        return self.results()


def main(argv=None):
    """python -m primordial robustesse CODE [dossier]   CODE: a glider or Study 10 world (Y015), a lead (P020), or a
    world of a day's seed space (J2026-12-18-202, J2026-12-19-740-u11)."""
    import sys
    argv = sys.argv[2:] if argv is None else argv
    if not argv:
        print(main.__doc__)
        return 2
    code = argv[0]
    from . import films as F
    kit = Path(__file__).resolve().parent.parent
    if code.startswith('P'):
        src = F.source_lead(kit / 'pistes' / code)
    elif code.startswith('J'):
        bits = code[1:].split('-')
        date, num = '-'.join(bits[:3]), int(bits[3])
        uni = int(bits[4][1:]) if len(bits) > 4 else 1
        src = F.source_day(date, num, uni)
    else:
        src = F.source_code(code)
    folder = Path(argv[1]) if len(argv) > 1 else Path.home() / 'Atelier primordial' / 'robustesse'
    last = [0.]

    def say(t):
        if time.time() - last[0] > 10:
            last[0] = time.time()
            print(f'  {int(t.progress() * 100)} % · ' + ' · '.join(f"{m} {s.t}/{s.end}" for m, s in t.settings.items()), flush=True)
    r = Test(src, folder).run(progress=say)
    print(json.dumps({k: v for k, v in r.items() if k != 'entree'}, ensure_ascii=False))
    return 0
