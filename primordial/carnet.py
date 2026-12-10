"""The notebook of a live world: one new folder per run, holding what is needed to see it again
and to redo it. Nothing is ever written over: every file is created, never replaced.

  reglages.json     the settings at the start (and the size, the date, the version)
  journal.csv       measures, every few steps
  evenements.csv    what the person changed while it ran, and when
  images/           pictures of the screen
  regles.json       at the end: every rule that appeared, its parent, its share of the matter
  etat_final.npz    at the end: the whole state (a point de reprise, see etats.py; keys A, G, pas as before)
  etats/            points de reprise while it runs: the exact state, to restart the world from that step
"""
import csv
import json
import time
from pathlib import Path

import numpy as np

from . import VERSION
from .univers3d import to_json

COLUMNS = ('pas', 'secondes', 'pas_par_seconde', 'regles_apparues', 'regles_presentes', 'part_de_la_premiere',
           'matiere', 'ecart_de_matiere', 'nourriture', 'chaleur', 'reserves_du_terrain', 'corps', 'divisions', 'fusions')
MAX_IMAGES = 500


def libraries():
    """The versions this PC runs: Python, NumPy, PySide6, SciPy (absent: None)."""
    import platform
    import sys
    out = dict(python=sys.version.split()[0], systeme=platform.platform(), numpy=np.__version__)
    for key, module in (('pyside6', 'PySide6'), ('scipy', 'scipy')):
        try:
            out[key] = __import__(module).__version__
        except Exception:
            out[key] = None
    return out


def _safe(name):
    return ''.join(c if c.isalnum() else '_' for c in name).strip('_') or 'monde'


class Carnet:
    def __init__(self, base, name, n, settings, tick=0, origin=None):
        base = Path(base)
        stem = time.strftime('%Y-%m-%d_%Hh%Mm%S') + '_' + _safe(name)
        i = 1
        while True:                                   # a folder that does not exist yet
            self.folder = base / (stem if i == 1 else f'{stem}_{i}')
            try:
                self.folder.mkdir(parents=True, exist_ok=False)
                break
            except FileExistsError:
                i += 1
        (self.folder / 'images').mkdir()
        self.name = name
        self.t0, self.images, self.closed = time.time(), 0, False
        self.checkpoints, self.checkpoint_bytes = 0, 0
        with open(self.folder / 'reglages.json', 'x', encoding='utf-8') as f:
            json.dump(dict(format='primordial-monde-vivant/1', version=VERSION, nom=name, cote=n, commence_au_pas=tick,
                           date=time.strftime('%Y-%m-%d %H:%M:%S'), bibliotheques=libraries(), reglages=to_json(settings),
                           **({'repris_de': str(origin)} if origin else {})), f, indent=1, ensure_ascii=False)
        self._journal = open(self.folder / 'journal.csv', 'x', encoding='utf-8', newline='')
        self._rows = csv.writer(self._journal, delimiter=';')
        self._rows.writerow(COLUMNS)
        self._events_file = open(self.folder / 'evenements.csv', 'x', encoding='utf-8', newline='')
        self._events = csv.writer(self._events_file, delimiter=';')
        self._events.writerow(('pas', 'secondes', 'evenement'))
        self._journal.flush()
        self._events_file.flush()

    def row(self, tick, speed, rules, living, top, mass, drift, food=0., heat=0., stores=0., bodies='', divisions='', fusions=''):
        """One line of measures. `drift`: how far everything there is (bodies, food, heat, terrain) has moved from the start."""
        if not self.closed:
            self._rows.writerow((tick, round(time.time() - self.t0, 2), round(speed, 3), rules, living, round(top, 5), repr(mass), f'{drift:.3e}',
                                 round(food, 4), round(heat, 4), round(stores, 4), bodies, divisions, fusions))
            self._journal.flush()

    def event(self, tick, text):
        if not self.closed:
            self._events.writerow((tick, round(time.time() - self.t0, 2), text))
            self._events_file.flush()

    def bodies(self, events):
        """Divisions and fusions of bodies, as they happen (corps.csv)."""
        if self.closed or not events:
            return
        path = self.folder / 'corps.csv'
        fresh = not path.exists()
        with open(path, 'a', encoding='utf-8', newline='') as f:
            w = csv.writer(f, delimiter=';')
            if fresh:
                w.writerow(('pas', 'evenement', 'corps', 'details'))
            for e in events:
                who = e.get('mere', e.get('corps', ''))
                rest = {k: v for k, v in e.items() if k not in ('pas', 'quoi', 'mere', 'corps')}
                w.writerow((e['pas'], e['quoi'], who, json.dumps(rest, ensure_ascii=False)))

    def divisions(self, settled):
        """Pictures of each settled division (from corps.Bodies.take_pictures): divisions/ for the confirmed,
        divisions/annulees/ for the cancelled ones, which are kept too. Never written over."""
        from .especes import png_bytes
        if self.closed:
            return []
        written = []
        for number, status, snap in settled:
            folder = self.folder / 'divisions' / ('' if status == 'confirmée' else 'annulees')
            folder.mkdir(parents=True, exist_ok=True)
            for k, (name, when) in enumerate((('avant', 'pas_avant'), ('separation', 'pas_separation'), ('fin', 'pas_fin')), 1):
                path = folder / f"{number:04d}_{k}_{name}_pas{snap[when]:07d}.png"
                try:
                    with open(path, 'xb') as f:
                        f.write(png_bytes(snap[name]))
                    written.append(path)
                except FileExistsError:
                    pass
        return written

    def motifs(self, done):
        """The ended organites (from motifs.Motifs), in motifs/: motif_NNNN.json (its numbers, path and rule),
        motif_NNNN.png (its picture) and motif_NNNN.npz (the cells around it at its last look). Never written over."""
        if self.closed or not done:
            return []
        from .especes import png_bytes
        from .motifs import picture
        folder = self.folder / 'motifs'
        folder.mkdir(parents=True, exist_ok=True)
        written = []
        for tr in done:
            stem = folder / f"motif_{tr['id']:04d}"
            facts = dict(format='primordial-motif/1', monde=self.folder.name, mesures=tr['mesures'], regle=tr['rule'],
                         couleur=tr.get('colour'), P=tr.get('P'), Q=tr.get('Q'), chemin=tr['points'],
                         forme_du_monde=tr.get('shape'), murs_fermes=tr.get('closed'))
            try:
                with open(stem.with_suffix('.json'), 'x', encoding='utf-8') as f:
                    json.dump(facts, f, ensure_ascii=False, indent=1, default=float)
                written.append(stem.with_suffix('.json'))
            except FileExistsError:
                continue
            crop = tr.get('crop')
            if crop is not None:
                try:
                    with open(stem.with_suffix('.png'), 'xb') as f:
                        f.write(png_bytes(picture(tr)))
                    written.append(stem.with_suffix('.png'))
                except FileExistsError:
                    pass
                rules, local = np.unique(crop['G'], return_inverse=True)
                try:
                    with open(stem.with_suffix('.npz'), 'xb') as f:
                        np.savez_compressed(f, total=crop['total'], regle=local.reshape(crop['G'].shape).astype(np.int16),
                                            regles=rules, hote=crop['hote'], motif=crop['motif'])
                    written.append(stem.with_suffix('.npz'))
                except FileExistsError:
                    pass
            m = tr['mesures']
            self.event(m['fin'], f"organite {m['numero']} : règle {m['regle']} dans le corps {m['hote']}, "
                                  f"{m['parcours']:.1f} cases en ligne droite en {m['duree']} pas, {m['courant']}"
                                  + (', traverse son hôte' if m['traverse'] else '') + f" (motifs/{stem.name}.json)")
        return written

    def division_view_path(self, number):
        """A new file name for the 3D view of a confirmed division."""
        folder = self.folder / 'divisions'
        folder.mkdir(parents=True, exist_ok=True)
        path, i = folder / f'{number:04d}_4_vue3d.png', 1
        while path.exists():
            i += 1
            path = folder / f'{number:04d}_4_vue3d_{i}.png'
        return path

    def checkpoint(self, universe, why='', name=''):
        """A point de reprise in etats/: the exact state, to restart the world from this step. Returns (path, bytes)."""
        if self.closed:
            return None, 0
        from . import etats
        path, size = etats.save(universe, etats.new_path(self.folder / 'etats', universe.tick, why), why, name)
        self.checkpoints += 1
        self.checkpoint_bytes += size
        self.event(universe.tick, f'point de reprise : etats/{path.name} ({size / 1e6:.1f} Mo)' + (f', {why}' if why else ''))
        return path, size

    def image_path(self, tick, kind='pas'):
        """A new file name for a picture, or None once the run holds MAX_IMAGES pictures."""
        if self.closed or self.images >= MAX_IMAGES:
            return None
        i = 0
        while True:
            p = self.folder / 'images' / (f'{kind}_{tick:07d}.png' if i == 0 else f'{kind}_{tick:07d}_{i}.png')
            if not p.exists():
                self.images += 1
                return p
            i += 1

    def close(self, universe=None):
        """End of the run: the rules and the final state, then the files are closed."""
        if self.closed:
            return
        if universe is not None:
            if getattr(universe, 'crispr', None) is not None:      # each rule's gene and guides, the counts
                with open(self.folder / 'crispr.json', 'x', encoding='utf-8') as f:
                    json.dump(universe.crispr.record(universe), f, ensure_ascii=False)
            shares = universe.shares()
            with open(self.folder / 'regles.json', 'x', encoding='utf-8') as f:
                json.dump(dict(pas=universe.tick, reglages_a_la_fin=to_json(universe.settings),
                               regles=[dict(numero=i, parent=int(universe.parent[i]), part=float(shares[i]),
                                            P=universe.P[i].tolist(), Q=universe.Q[i].tolist(),
                                            **({'venue_de_la_banque': universe.origins[i]} if i in getattr(universe, 'origins', {}) else {}))
                                       for i in range(len(universe.P))]), f)
            from . import etats                                          # the end state: a whole point de reprise, keys A, G, pas as before
            etats.save(universe, self.folder / 'etat_final.npz', 'fin', self.name)
            self.event(universe.tick, 'fin du monde')
        self.closed = True
        self._journal.close()
        self._events_file.close()
