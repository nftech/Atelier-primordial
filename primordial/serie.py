"""A series of situations, run one after another on the owner's PC (1.14.0), without a window of their own.

Each world gets its own folder, as a recorded live world does (carnet.Carnet: settings, measures, events, bodies,
divisions, motifs, the final point de reprise), plus recette.json (the situation: it rebuilds the same world) and
two pictures, debut.png and fin.png (situations.picture). The series writes serie.csv, one line per world, as each
one ends, and serie.json at the end. A new folder for every series: nothing is ever written over.
"""
import csv
import json
import time
from pathlib import Path

import numpy as np

from . import VERSION, corps, situations
from .carnet import Carnet

COLUMNS = ('situation', 'monde', 'cote', 'pas', 'murs', 'matiere', 'nourriture', 'chaleur', 'fenetre', 'evenements',
           'secondes', 'corps', 'divisions', 'durables', 'fusions', 'motifs_vus', 'organites', 'traversent',
           'regles_plus_1pc', 'matiere_dans_les_corps', 'ecart_conservation')
LOG_EVERY = 10


def new_folder(base):
    stem = time.strftime('%Y-%m-%d_%Hh%Mm%S') + '_serie'
    i = 1
    while True:
        folder = Path(base) / (stem if i == 1 else f'{stem}_{i}')
        try:
            folder.mkdir(parents=True, exist_ok=False)
            return folder
        except FileExistsError:
            i += 1


def write_png(path, img):
    from .especes import png_bytes
    with open(path, 'xb') as f:
        f.write(png_bytes(img))


def run_one(recipe, base, folder, name, look_every=20, stop=None):
    """One situation, to its end (or until stop() is true). Returns its line for serie.csv."""
    t0 = time.time()
    u = situations.build(recipe, base)
    events = situations.Events(recipe)
    carnet = Carnet(folder, name, u.n, u.settings)
    with open(carnet.folder / 'recette.json', 'x', encoding='utf-8') as f:
        json.dump(recipe, f, ensure_ascii=False, indent=1)
    write_png(carnet.folder / 'debut.png', situations.picture(u))
    carnet.event(0, 'situation : ' + situations.describe(recipe))
    m0 = u.total()
    bodies = corps.Bodies(every=look_every)
    seen = 0
    try:
        for _ in range(int(recipe['pas'])):
            if stop is not None and stop():
                carnet.event(u.tick, 'série arrêtée par la personne')
                break
            events.before(u)
            for ev in events.done[seen:]:
                carnet.event(u.tick, f"{ev['quoi']} : {ev['fait']}")
            seen = len(events.done)
            u.step()
            if u.tick % look_every == 0:
                carnet.bodies(bodies.look(u))
                carnet.divisions(bodies.take_pictures())
                carnet.motifs(bodies.motifs.take())
            if u.tick % LOG_EVERY == 0:
                shares = u.shares()
                drift = abs(u.total() - u.light_in + u.heat_out - m0) / m0
                carnet.row(u.tick, 0., len(u.P), int((shares >= .01).sum()), float(shares.max()), u.mass(), drift,
                           float(u.F.sum()), float(u.H.sum()), float(u.Tf.sum() + u.Th.sum()),
                           bodies.count, bodies.divisions, bodies.fusions)
        carnet.motifs(bodies.motifs.finish(u, u.G.shape, u.closed))
        write_png(carnet.folder / 'fin.png', situations.picture(u))
    finally:
        carnet.close(u)
    shares = u.shares()
    sm = bodies.motifs.summary()
    ch = recipe.get('champs') or {}
    return dict(situation=name, monde=recipe.get('nom_du_monde', recipe['monde']), cote=u.n, pas=u.tick,
                murs=(recipe.get('murs') or {}).get('forme', ''), matiere=(recipe.get('matiere') or {}).get('forme', ''),
                nourriture=(ch.get('nourriture') or {}).get('forme', ''), chaleur=(ch.get('chaleur') or {}).get('forme', ''),
                fenetre='oui' if ch.get('fenetre') else '', evenements=' ; '.join(f"{e['quoi']} au pas {e['pas']} : {e['fait']}" for e in events.done),
                secondes=round(time.time() - t0, 1), corps=bodies.count, divisions=bodies.divisions, durables=bodies.lasting,
                fusions=bodies.fusions, motifs_vus=sm['vus'], organites=sm['organites'], traversent=sm['traversent'],
                regles_plus_1pc=int((shares >= .01).sum()), matiere_dans_les_corps=round(float(u.A.sum() / u.total()), 4),
                ecart_conservation=f'{abs(u.total() - u.light_in + u.heat_out - m0) / m0:.2e}')


def run(base_folder, count, steps, n, seed, presets, uses=situations.USES, forms=situations.FORMS, events=True,
        look_every=20, stop=None, progress=None):
    """count situations drawn from `seed`, each run for `steps` steps in a cube of side n. presets: [(name, settings)],
    the physics to draw from. progress(k, count, line or None, folder) after each world. Returns the series folder."""
    folder = new_folder(base_folder)
    rng = np.random.default_rng(seed)
    meta = dict(format='primordial-serie/1', version=VERSION, graine=int(seed), mondes=int(count), pas=int(steps), cote=int(n),
                usages=list(uses), formes=list(forms), evenements=bool(events), debut=time.strftime('%Y-%m-%d %H:%M:%S'))
    with open(folder / 'serie.csv', 'x', newline='', encoding='utf-8') as f:
        csv.writer(f).writerow(COLUMNS)
    lines = []
    for k in range(count):
        if stop is not None and stop():
            break
        recipe = situations.draw(rng, n, steps, len(presets), uses, forms, events)
        name, base = presets[recipe['monde']]
        recipe['nom_du_monde'] = name
        if progress:
            progress(k, count, None, folder)
        line = run_one(recipe, base, folder, f'situation_{k + 1:03d}_{name}', look_every, stop)
        lines.append(line)
        with open(folder / 'serie.csv', 'a', newline='', encoding='utf-8') as f:
            csv.writer(f).writerow([line[c] for c in COLUMNS])
        if progress:
            progress(k + 1, count, line, folder)
    meta.update(fin=time.strftime('%Y-%m-%d %H:%M:%S'), faits=len(lines))
    with open(folder / 'serie.json', 'x', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    return folder
