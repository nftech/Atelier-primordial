"""Frames for a short film: worlds that move, and the lab's tools seen at work. One command, no window, NumPy only.

    python -m primordial.capture_film [folder] [--cote 40] [--pas 800] [--tous 4] [--qualite minutieux] [--scenes a,b] [--essai]

The owner: "the tools need to be self-explanatory and evident ... appetizing for nerds".
So every scene is filmed the same way, and the tools show themselves:
  - the run: the jar, by species, smooth, one picture every `tous` steps (the world moving);
  - every 40 steps, the same moment seen by the other tools: by kingdom, by CRISPR (when the world has it),
    by matter, from above, and opened in half (so the film can cut from one tool to the next on the same instant);
  - at the end: the jar opening, the cut plane sliding through the world in 24 pictures, and the four quarter turns.
Beside the pictures, `images.csv` gives for each picture its step, its tool, and what the world held then
(rules present, effective number of rules, CRISPR cuts and insertions so far), so the film can show live counters.
The two first scenes are the same world from the same seed, without and with the simulated CRISPR.
Nothing is written over: a new folder each time. These are observations of single worlds, not results.
"""
import argparse
import csv
import json
import sys
import time
from pathlib import Path

import numpy as np

from . import VERSION, bocal, immunite, regnes, reglages
from . import univers3d as U
from .capture_papier import kept_worlds, picture, save, glass, _plain

TOOLS_EVERY = 40                                                 # steps between two looks through every tool
QUALITE = 'minutieux'                                            # the jar's finest shading, as in the paper's pictures


def scenes(n):
    by = kept_worlds()
    lagune = by[reglages.KEPT['lagune']]
    return [
        ('sans_crispr', 'one world without the simulated CRISPR', dict(lagune)),
        ('avec_crispr', 'the same world, same seed, with the simulated CRISPR at its default rates', dict(lagune, crispr=dict(immunite.DEFAULTS))),
        ('reseau', 'plants and fungi under light: the fungal direction', regnes.ecosystem(lagune, ('plante', 'champignon'), n, int(lagune.get('seed', 1)))),
        ('spheres', 'calm bodies', by[reglages.KEPT['spheres']]),
    ]


def counts(u):
    im = getattr(u, 'crispr', None)
    c = getattr(im, 'counts', None) or {}
    return int(c.get('coupes', 0)), int(c.get('ajout', 0)), int(c.get('modele', 0))


def run_scene(folder, key, what, settings, n, steps, every, say=print):
    out = folder / key
    out.mkdir()
    u = U.Universe(settings, n=n)
    t0 = time.time()
    with open(out / 'images.csv', 'x', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['image', 'pas', 'outil', 'regles_presentes', 'diversite', 'coupes', 'insertions', 'copies'])

        def shoot(snap, name, tool, **how):
            e = bocal.ecosystem(snap)
            save(out, name, picture(snap, quality=QUALITE, **how))
            w.writerow([name, snap['pas'], tool, e['regles_presentes'], round(e['diversite'], 4), *counts(u)])

        snap = bocal.snapshot(u)
        shoot(snap, f'run_{0:05d}.png', 'especes')
        for step in range(1, steps + 1):
            u.step()
            if step % every and step % TOOLS_EVERY:
                continue
            snap = bocal.snapshot(u)
            if step % every == 0:
                shoot(snap, f'run_{step:05d}.png', 'especes')
            if step % TOOLS_EVERY == 0:
                tools = [('regnes', dict(mode='regnes')), ('matiere', dict(mode='matiere')), ('dessus', dict(view='dessus')),
                         ('ouvert', dict(open_to=(.5, 1., 1.)))]
                if snap.get('genes'):
                    tools.insert(1, ('crispr', dict(mode='crispr')))
                for tool, how in tools:
                    shoot(snap, f'outil_{tool}_{step:05d}.png', tool, **how)
                done = time.time() - t0
                say(f'  {key}: step {step} of {steps} ({done:.0f} s, about {done / step * (steps - step) / 60:.0f} min left for this world)')
        for k in range(24):                                       # the cut plane sliding through
            x = 1. - .5 * k / 23
            shoot(snap, f'fin_coupe_{k:02d}.png', 'coupe', open_to=(x, 1., 1.))
        for turn in range(4):                                     # the four quarter turns
            jar = bocal.Jar(snap['total'], snap['G'], bocal.palette(snap, 'especes'), turn=turn, quality=QUALITE, smooth=True)
            for _ in jar.draw():
                pass
            name = f'fin_tour_{turn}.png'
            save(out, name, glass(jar, jar.smoothed()))
            e = bocal.ecosystem(snap)
            w.writerow([name, snap['pas'], 'tour', e['regles_presentes'], round(e['diversite'], 4), *counts(u)])
    with open(out / 'fiche.json', 'x', encoding='utf-8') as f:
        json.dump(dict(format='primordial-film/1', version=VERSION, scene=key, montre=what, cote=n, pas=steps, tous=every,
                       graine=_plain(settings.get('seed')), reglages=_plain(settings), secondes=round(time.time() - t0, 1),
                       note='One world, one seed: an observation, not a result. Nothing here is declared alive.'),
                  f, ensure_ascii=False, indent=1)
    return out


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument('folder', nargs='?', default=None)
    a.add_argument('--cote', type=int, default=40)
    a.add_argument('--pas', type=int, default=800)
    a.add_argument('--tous', type=int, default=4, help='steps between two pictures of the run')
    a.add_argument('--qualite', default='minutieux', choices=sorted(bocal.QUALITY), help='how finely the jar shades each picture')
    a.add_argument('--scenes', default='')
    a.add_argument('--essai', action='store_true', help='a very small, very short run, to check that everything works')
    args = a.parse_args(argv)
    global QUALITE
    QUALITE = args.qualite
    n, steps, every = (16, 40, 4) if args.essai else (args.cote, args.pas, args.tous)
    from .app.vivant import default_folder
    base = Path(args.folder) if args.folder else default_folder().parent
    folder = base / f'capture_film_{time.strftime("%Y%m%d_%H%M%S")}'
    folder.mkdir(parents=True)
    wanted = [s for s in args.scenes.split(',') if s]
    todo = [s for s in scenes(n) if not wanted or s[0] in wanted]
    print(f'Capture for the film: {len(todo)} worlds, cube of side {n}, {steps} steps, a picture every {every} steps, shading {QUALITE}.', flush=True)
    print(f'Folder: {folder}\nIt runs alone; the computer can be left. Each world prints its progress.', flush=True)
    for i, (key, what, settings) in enumerate(todo, 1):
        print(f'World {i} of {len(todo)}: {key} ({what})', flush=True)
        run_scene(folder, key, what, settings, n, steps, every, say=lambda t: print(t, flush=True))
    print(f'\nDone. Everything is in {folder}\nSend this folder as a zip, as it is.', flush=True)
    return folder


if __name__ == '__main__':
    main(sys.argv[1:])
