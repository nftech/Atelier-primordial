"""Clouds (1.25.0 pre-release): huge worlds that start as a diffuse cloud of matter, for computers bigger than the lab's.

A cloud is a field of noise drawn from a seed, smoothed over `grain` cells, made positive and scaled so that the mean
matter per cell is exactly `density`. Each channel has its own field; a channel can be left empty. With several rules
(a random draw has four genomes), each rule takes the patches where its own smoothed noise is the highest, so strains
start side by side and the last one standing can be watched. The physics is the sealed engine's (univers3d.py), in a
cube whose faces join, as in Study 10: nothing here changes it.

The rules come from a glider of the catalogue (its world's settings, mutation off, as in the tournament) or from a
random draw (univers3d.draw, the lab's own recipe) with its own seed.

What a run keeps, in <folder>/nuage_<side>_<seed>_NNN/:
  nuage.json   everything needed to make the same cloud again: side, density, grain, seeds, rules, engine, kit
  serie.csv    every `every` steps: the step, the matter (it stays the same, to rounding), the bodies (pieces of at
               least 20 cells above 0.1), the largest body's cells, the rules still carrying 1 % of the matter, ms/step
  vues/        the three channels seen from above, from the front and from the side, every `every` steps (PNG)
  reprise_*.npz  the world at that step, every `keep` steps (0: only at the end), to go on with --reprendre
Memory: about 790 bytes a cell (measured, 18 Dec 2026): a cube of 128 needs about 1.7 GB, 192 about 5.6 GB, 256
about 13 GB, 384 about 44 GB. PROPOSALS: the density 0.05, the grain 6, the view every 50 steps. Nothing here is
declared alive.
"""
import csv
import datetime
import hashlib
import json
import math
import time
from pathlib import Path

import numpy as np

from . import corps
from . import univers3d as U

BYTES_PER_CELL = 790
REF_STEP_S, REF_N = 2.32, 96          # seconds a step at 96, on the 2-core computer the kit was made on (18 Dec 2026)


def estimate(n):
    """(bytes, seconds a step on the lab's small computer) for a cube of side n."""
    return BYTES_PER_CELL * n ** 3, REF_STEP_S * (n / REF_N) ** 3 * math.log(n) / math.log(REF_N)


def field(n, seed, grain, rng=None):
    """Smoothed noise on the n-cube (faces join), mean 0, deviation 1."""
    rng = rng or np.random.default_rng(seed)
    x = rng.standard_normal((n, n, n))
    k = np.fft.fftfreq(n)
    k2 = k[:, None, None] ** 2 + k[None, :, None] ** 2 + k[None, None, :] ** 2
    f = np.fft.ifftn(np.fft.fftn(x) * np.exp(-2 * (math.pi * grain) ** 2 * k2)).real
    f -= f.mean()
    return f / max(float(f.std()), 1e-12)


def cloud(n, channels=3, density=.05, grain=6., seed=1, emptied=(), contrast=1.):
    """(channels, n, n, n) float64: the diffuse cloud. Each filled channel holds density/filled per cell on average,
    exactly; `contrast` sets how lumpy it is (0: even haze)."""
    rng = np.random.default_rng(seed)
    filled = [c for c in range(channels) if c not in emptied]
    A = np.zeros((channels, n, n, n))
    for c in filled:
        f = np.exp(contrast * field(n, None, grain, rng))
        A[c] = f * (density / len(filled) / f.mean())
    return A


def patches(n, rules, grain, seed):
    """Which rule each cell starts with: the rule whose own smoothed noise is highest there (int32)."""
    if rules <= 1:
        return np.zeros((n, n, n), np.int32)
    rng = np.random.default_rng([seed, 7])
    best = np.full((n, n, n), -np.inf)
    G = np.zeros((n, n, n), np.int32)
    for r in range(rules):
        f = field(n, None, grain * 3, rng)
        G[f > best] = r
        best = np.maximum(best, f)
    return G


def rules_of(source):
    """(settings, channels, emptied, name) for 'Y015' (a glider's world, mutation off) or 'tirage:7' (a random draw)."""
    if str(source).startswith('tirage:'):
        k = int(str(source).split(':', 1)[1])
        s = U.draw(np.random.default_rng(k))
        return U.to_json(s), 3, (), f'tirage {k}'
    from .espace_ouvert import _entry
    settings, _seed, channels, emptied, name, _cfg = _entry(source)
    return dict(settings, rate=0.), (3 if emptied else channels), tuple(emptied), name


def _engine_sha():
    return hashlib.sha256((Path(U.__file__)).read_bytes().replace(b'\r\n', b'\n')).hexdigest()


def views(A, side=192):
    """The channels seen along each axis (largest value down each line), side by side: (side, 3*side, 3) uint8."""
    out = []
    top = max(float(A.max()), 1e-12)
    for ax in (1, 2, 3):
        m = A[:3].max(axis=ax)                                  # (3, a, b)
        if m.shape[0] < 3:
            m = np.concatenate([m, np.zeros((3 - m.shape[0],) + m.shape[1:])])
        rgb = np.clip((m / top) ** .6 * 255, 0, 255).astype(np.uint8).transpose(1, 2, 0)
        idx = (np.arange(side) * rgb.shape[0] / side).astype(int)
        out.append(rgb[idx][:, idx])
    return np.ascontiguousarray(np.concatenate(out, axis=1))


def free_folder(base, stem):
    base = Path(base)
    base.mkdir(parents=True, exist_ok=True)
    k = 1
    while (base / f'{stem}_{k:03d}').exists():
        k += 1
    d = base / f'{stem}_{k:03d}'
    (d / 'vues').mkdir(parents=True)
    return d


class Run:
    """One cloud world, stepped in the caller's thread: start() then step_once() until done, or go()."""

    def __init__(self, folder, n=96, rules='Y015', density=.05, grain=6., seed=1, steps=5000, every=50, keep=0,
                 contrast=1., resume=None):
        from .bases import universe
        self.n, self.steps, self.every, self.keep = int(n), int(steps), int(every), int(keep)
        settings, channels, emptied, name = rules_of(rules)
        s = U.from_json(settings)
        s['murs'] = [0, 0, 0]
        self.u = universe(s, n=self.n, channels=channels)
        self.meta = dict(format='nuage/1', cote=self.n, densite=density, grain=grain, contraste=contrast, graine=int(seed),
                         regles=str(rules), nom=name, canaux=channels, canal_vide=list(emptied), pas=self.steps, vue_tous=self.every,
                         moteur=_engine_sha(), creee=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'))
        from . import VERSION
        self.meta['kit'] = VERSION
        if resume:
            z = np.load(resume)
            self.u.A[:] = z['A']
            self.u.G[:] = z['G']
            self.t = int(z['pas'])
            self.folder = Path(resume).parent
        else:
            self.u.A[:] = cloud(self.n, channels, density, grain, seed, emptied, contrast)
            self.u.G[:] = patches(self.n, len(self.u.P), grain, seed)
            self.t = 0
            self.folder = free_folder(folder, f'nuage_{self.n}_{seed}')
            (self.folder / 'nuage.json').write_text(json.dumps(self.meta, ensure_ascii=False, indent=1), encoding='utf-8')
        self.m0 = float(self.u.A.sum())
        self.ms, self.last, self.stop, self.paused = 0., {}, False, False
        self.csv = open(self.folder / 'serie.csv', 'a', newline='', encoding='utf-8')
        self.w = csv.writer(self.csv)
        if self.t == 0:
            self.w.writerow(['pas', 'matiere', 'corps', 'plus_grand_corps_cases', 'regles_vivantes', 'ms_par_pas'])
            self.look()

    def look(self):
        A = self.u.A
        T = A.sum(axis=0)
        lab = corps.label(T > corps.THR)
        cells = np.bincount(lab.ravel())
        cells[0] = 0
        bodies = int((cells >= corps.MIN_CELLS).sum())
        shares = np.bincount(self.u.G.ravel(), weights=T.ravel(), minlength=len(self.u.P)) / max(float(T.sum()), 1e-12)
        self.last = dict(pas=self.t, matiere=float(T.sum()), corps=bodies, plus_grand=int(cells.max()) if len(cells) else 0,
                         regles=int((shares >= .01).sum()))
        self.w.writerow([self.t, f"{self.last['matiere']:.12g}", bodies, self.last['plus_grand'], self.last['regles'], f'{self.ms:.0f}'])
        self.csv.flush()
        from .especes import png_bytes
        self.picture = views(A)
        with open(self.folder / 'vues' / f'pas_{self.t:06d}.png', 'xb') as f:
            f.write(png_bytes(self.picture))

    def save(self):
        p = self.folder / f'reprise_{self.t:06d}.npz'
        if not p.exists():
            np.savez_compressed(p, A=self.u.A, G=self.u.G, pas=self.t)
        return p

    def step_once(self):
        t0 = time.time()
        self.u.step()
        self.t += 1
        self.ms = (time.time() - t0) * 1000 if not self.ms else .9 * self.ms + 100 * (time.time() - t0)
        if self.t % self.every == 0 or self.t == self.steps:
            self.look()
        if self.keep and self.t % self.keep == 0:
            self.save()
        return self.t < self.steps

    def go(self, progress=None):
        while self.t < self.steps and not self.stop:
            if self.paused:
                time.sleep(.2)
                continue
            self.step_once()
            if progress and self.t % 10 == 0:
                progress(self)
        self.save()
        self.csv.close()
        return self.folder


def main(argv=None):
    """python -m primordial nuage [--cote 128] [--regles Y015|tirage:7] [--densite 0.05] [--grain 6] [--graine 1]
    [--pas 5000] [--vues 50] [--reprises 0] [--estimer] [--reprendre reprise.npz] [dossier]"""
    import argparse
    ap = argparse.ArgumentParser(prog='python -m primordial nuage')
    ap.add_argument('dossier', nargs='?')
    ap.add_argument('--cote', type=int, default=96)
    ap.add_argument('--regles', default='Y015')
    ap.add_argument('--densite', type=float, default=.05)
    ap.add_argument('--grain', type=float, default=6.)
    ap.add_argument('--contraste', type=float, default=1.)
    ap.add_argument('--graine', type=int, default=1)
    ap.add_argument('--pas', type=int, default=5000)
    ap.add_argument('--vues', type=int, default=50)
    ap.add_argument('--reprises', type=int, default=0)
    ap.add_argument('--coeurs', type=int, default=0)
    ap.add_argument('--estimer', action='store_true')
    ap.add_argument('--reprendre')
    a = ap.parse_args(argv)
    b, s = estimate(a.cote)
    print(f'cube de {a.cote} : environ {b / 1e9:.1f} Go de mémoire ; environ {s:.1f} s par pas sur le petit ordinateur du labo '
          f'(2 cœurs), soit {s * a.pas / 3600:.1f} h pour {a.pas} pas. Une machine plus grosse va plus vite.')
    if a.estimer:
        return 0
    folder = Path(a.dossier) if a.dossier else Path.home() / 'Atelier primordial' / 'nuages'
    run = Run(folder, a.cote, a.regles, a.densite, a.grain, a.graine, a.pas, a.vues, a.reprises, a.contraste, a.reprendre)
    print(f'dossier : {run.folder}', flush=True)
    last = [0.]

    def say(r):
        if time.time() - last[0] > 10:
            last[0] = time.time()
            print(f"  pas {r.t}/{r.steps} · {r.ms:.0f} ms/pas · {r.last.get('corps', 0)} corps · "
                  f"matière {r.last.get('matiere', 0):.6f} (départ {r.m0:.6f})", flush=True)

    def body():
        return run.go(say)
    if a.coeurs:
        try:
            from scipy import fft
            with fft.set_workers(a.coeurs):
                body()
        except ImportError:
            body()
    else:
        body()
    print(json.dumps(dict(dossier=str(run.folder), **run.last), ensure_ascii=False))
    return 0
