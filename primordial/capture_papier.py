"""Pictures for the papers, from worlds that can be replayed: one command, no window, NumPy only.

    python -m primordial.capture_papier [folder] [--cote 40] [--pas 800] [--scenes a,b] [--essai]

The owner: "I prefer a demo run that captures all you need so I can make the paper fitting".
For each scene (a kept world, with or without CRISPR, or a garden of kingdoms): the world is built from its settings
and its seed, run for `pas` steps, and looked at through the jar (bocal.py) at a quarter, half and the end:
  - at each look: the jar by species, smooth with clear borders (the strip that shows time);
  - at the end: by species as cubes, by kingdom, by CRISPR (when it has one), by matter, from above, and opened in half.
Beside the pictures, `fiche.json` holds everything needed to draw them again (settings, side, seed, steps, version)
and what the world held at each look; `serie.csv` holds the diversity, the kingdoms and the matter every 20 steps.
Nothing is written over: a new folder each time. These are observations of single worlds, not results.
"""
import argparse
import csv
import json
import sys
import time
from pathlib import Path

import numpy as np

from . import VERSION, bocal, immunite, reglages, regnes
from . import univers3d as U
from .especes import png_bytes

EVERY = 20                                                        # steps between two lines of serie.csv


def kept_worlds():
    out = {}
    for name in ('univers3d.json', 'univers3d_divisions.json'):
        path = Path(__file__).resolve().parent / 'data' / name
        if path.exists():
            with open(path, encoding='utf-8') as f:
                out.update({p['name']: U.from_json(p['settings']) for p in json.load(f)})
    return out


def scenes(n):
    """[(key, what it shows, settings)]: one thing to see each."""
    by = kept_worlds()
    lagune = by[reglages.KEPT['lagune']]
    return [
        ('spheres', 'calm bodies, one world of the start', by[reglages.KEPT['spheres']]),
        ('mosaique', 'several parameter sets sharing the mass', by[reglages.KEPT['mosaique']]),
        ('crispr', 'simulated CRISPR at its default rates', dict(lagune, crispr=dict(immunite.DEFAULTS))),
        ('jardin', 'plants, fungi and eaters under light from the top', regnes.ecosystem(lagune, regnes.KINGDOMS, n, int(lagune.get('seed', 1)))),
        ('reseau', 'plants and fungi only: the fungal direction', regnes.ecosystem(lagune, ('plante', 'champignon'), n, int(lagune.get('seed', 1)))),
    ]


def _plain(x):
    """Settings as JSON can hold them."""
    if isinstance(x, dict):
        return {str(k): _plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple, set)):
        return [_plain(v) for v in x]
    if isinstance(x, np.ndarray):
        return x.tolist()
    if isinstance(x, (np.integer, np.floating, np.bool_)):
        return x.item()
    return x


def glass(jar, img):
    """The jar's edges, faint, added to a picture (where nothing is drawn in front for the back ones)."""
    back, front = jar.corners()
    h, w = img.shape[:2]
    for lines, tone, behind in ((back, 62, True), (front, 96, False)):
        for (u0, v0), (u1, v1) in lines:
            k = int(max(abs(u1 - u0), abs(v1 - v0))) + 1
            us = np.clip(np.round(np.linspace(u0, u1, k)).astype(int), 0, w - 1)
            vs = np.clip(np.round(np.linspace(v0, v1, k)).astype(int), 0, h - 1)
            ok = (jar.depth[vs, us] < 0) if behind else np.ones(k, bool)
            img[vs[ok], us[ok]] = np.maximum(img[vs[ok], us[ok]], tone)
    return img


def picture(snap, mode='especes', smooth=True, quality='minutieux', view='biais', open_to=(1., 1., 1.)):
    cells = bocal.matter_colours(snap) if mode == 'matiere' else None
    jar = bocal.Jar(snap['total'], snap['G'], bocal.palette(snap, mode), quality=quality, view=view, open_to=open_to,
                    cells=cells, smooth=smooth)
    for _ in jar.draw():
        pass
    return glass(jar, jar.smoothed() if smooth else jar.rgb.copy())


def save(folder, name, img):
    with open(folder / name, 'xb') as f:
        f.write(png_bytes(np.ascontiguousarray(img)))
    return name


def facts(snap):
    e = bocal.ecosystem(snap)
    return dict(pas=e['pas'], regles_presentes=e['regles_presentes'], diversite=round(e['diversite'], 4),
                regnes={k: round(v, 4) for k, v in e['regnes'].items()}, crispr=_plain(snap.get('comptes_crispr')))


def run_scene(folder, key, what, settings, n, steps, say=print):
    out = folder / key
    out.mkdir()
    u = U.Universe(settings, n=n)
    start = u.total()
    looks = sorted({max(1, steps // 4), max(1, steps // 2), steps})
    files, seen, t0 = [], [], time.time()
    with open(out / 'serie.csv', 'x', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['pas', 'diversite', 'regles_presentes', 'plante', 'champignon', 'mangeur', 'plante_et_champignon', 'variation_du_total'])
        for step in range(1, steps + 1):
            u.step()
            if step % EVERY == 0 or step in looks:
                snap = bocal.snapshot(u)
                e = bocal.ecosystem(snap)
                k = {kk: 0. for kk in ('plante', 'champignon', 'mangeur', 'plante et champignon')}
                for name, share in e['regnes'].items():
                    k[name] = k.get(name, 0.) + share
                w.writerow([step, round(e['diversite'], 4), e['regles_presentes'], round(k['plante'], 4), round(k['champignon'], 4),
                            round(k['mangeur'], 4), round(k['plante et champignon'], 4), f'{(u.total() - start) / max(start, 1e-9):.3e}'])
                if step in looks:
                    files.append(save(out, f'{key}_pas{step:05d}_especes_lisse.png', picture(snap)))
                    seen.append(facts(snap))
                    say(f'  {key}: step {step} of {steps} ({time.time() - t0:.0f} s)')
    last = [('especes_cubes', dict(smooth=False)), ('regnes_lisse', dict(mode='regnes')), ('matiere_lisse', dict(mode='matiere')),
            ('dessus', dict(view='dessus')), ('ouvert_lisse', dict(open_to=(.5, 1., 1.)))]
    if snap.get('genes'):
        last.insert(2, ('crispr_lisse', dict(mode='crispr')))
    for name, how in last:
        files.append(save(out, f'{key}_pas{steps:05d}_{name}.png', picture(snap, **how)))
    with open(out / 'fiche.json', 'x', encoding='utf-8') as f:
        json.dump(dict(format='primordial-capture/1', version=VERSION, scene=key, montre=what, cote=n, pas=steps,
                       graine=_plain(settings.get('seed')), reglages=_plain(settings), regards=seen, images=files,
                       variation_du_total=(u.total() - start) / max(start, 1e-9), secondes=round(time.time() - t0, 1),
                       note='One world, one seed: an observation, not a result. variation_du_total: change of everything the world holds since the start (with light or terrain the world is open, so it is not zero). Nothing here is declared alive.'),
                  f, ensure_ascii=False, indent=1)
    return out


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument('folder', nargs='?', default=None)
    a.add_argument('--cote', type=int, default=40)
    a.add_argument('--pas', type=int, default=800)
    a.add_argument('--scenes', default='')
    a.add_argument('--essai', action='store_true', help='a very small, very short run, to check that everything works')
    args = a.parse_args(argv)
    n, steps = (16, 40) if args.essai else (args.cote, args.pas)
    from .app.vivant import default_folder
    base = Path(args.folder) if args.folder else default_folder().parent
    folder = base / f'capture_papier_{time.strftime("%Y%m%d_%H%M%S")}'
    folder.mkdir(parents=True)
    wanted = [s for s in args.scenes.split(',') if s]
    todo = [s for s in scenes(n) if not wanted or s[0] in wanted]
    print(f'Capture for the papers: {len(todo)} scenes, cube of side {n}, {steps} steps. Folder: {folder}', flush=True)
    for i, (key, what, settings) in enumerate(todo, 1):
        print(f'Scene {i} of {len(todo)}: {key}', flush=True)
        run_scene(folder, key, what, settings, n, steps, say=lambda t: print(t, flush=True))
    print(f'\nDone. Everything is in {folder}\nSend this folder as a zip, as it is.', flush=True)
    return folder


if __name__ == '__main__':
    main(sys.argv[1:])
