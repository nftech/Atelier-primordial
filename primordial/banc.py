"""The bench (1.19.0): the bodies that moved, each taken out of its world into a Petri dish (boite.py), alone in a
closed 3D box, with and without its partners, with and without resources. The owner: « Cet objet qui bouge en boîte
de Petri, avec et sans partenaire et ressources, ainsi que toutes les autres. Toujours 3D. »

Why a dish: in a world, a body that moves may be carried, pushed or pulled by the rest of the matter. Alone in an
empty closed box there is no rest of the matter: if it still moves, it moves by itself.

  a body       its world (physics, side, seed), its name in corps.Bodies, and the step where its moving window
               began. The world is replayed to that step and the body is cut out there (boite.cut_out).
  conditions   partners: « avec » (all the rules its matter carries) or « sans » (only its main rule);
               resources: « sans » (matter only) or « riche » (exchanges on, food everywhere: boite.MILIEUX).
  a run        STEPS steps in the dish, a look every LOOK steps; criterion A1 (planeurs.py) on the bodies of the
               dish, walls closed. Also: the best mover's measures, how far the centre of all the dish's matter
               went, the bodies at the end, the matter at the start and the end.

Double blind (the owner's PC): `plan` gives every run a code; `run_code` runs one code from the plan without saying
what it is; the key (code -> body, condition) stays apart and is sealed by its SHA-256 before the runs.
PROPOSALS: STEPS, LOOK, the conditions. Nothing here is declared alive.
"""
import json
import random
import time
from pathlib import Path

import numpy as np

from . import boite, cherche_planeurs as CP, corps, univers3d as U

STEPS, LOOK = 1020, 20
CONDITIONS = (('avec', 'sans'), ('sans', 'sans'), ('avec', 'riche'), ('sans', 'riche'))   # (partners, resources)


def body_dish(settings, n, seed, name, tick, every=20):
    """Replay the search world (cherche_planeurs.world) to `tick` and cut out the body called `name` there."""
    u = CP.world(settings, n, seed)
    b = corps.Bodies(every=every)
    while u.tick < tick:
        u.step()
        if u.tick % every == 0:
            b.look(u)
    byname = {v: k for k, v in b.ids.items()}
    if name not in byname:
        return None
    mask = b.prev == byname[name]
    dish = boite.cut_out(u, point=corps.centre_walls(mask, u.closed))
    if dish is not None:
        dish['source'].update(corps=int(name), pas=int(u.tick))
    return dish


def main_rule(dish):
    return int(np.argmax([dish['A'][:, dish['G'] == i].sum() for i in range(len(dish['P']))]))


def run(dish, partners='avec', resources='sans', steps=None, look=None, seed=1):
    """One run of a dish in one condition. Returns a dict of plain numbers."""
    steps, look = steps or STEPS, look or LOOK
    main = main_rule(dish)
    without = [] if partners == 'avec' else [r for r in range(len(dish['P'])) if r != main]
    u = boite.make_world(dish, 'nu', 'riche' if resources == 'riche' else 'sans', seed=seed, without=without)
    b = corps.Bodies(every=look)
    total0 = u.A.sum(axis=0)
    m0 = float(total0.sum())
    idx = np.indices(total0.shape).reshape(3, -1)                 # walls closed: a plain mean is the centre
    centre = lambda t: (idx * t.ravel()).sum(axis=1) / max(float(t.sum()), 1e-12)
    c0 = centre(total0)
    t0 = time.time()
    for _ in range(steps):
        u.step()
        if u.tick % look == 0:
            b.look(u)
    total = u.A.sum(axis=0)
    movers = b.planeurs.movers(total.shape, u.closed, least=steps // 2)
    best = movers[0] if movers else None
    keep = ('net', 'chemin', 'droit', 'rayon', 'rayons_par_fenetre', 'matiere_stable', 'debut', 'fin')
    return dict(cote=int(u.n), regles=len(dish['P']), regles_gardees=len(dish['P']) - len(without),
                a1=bool(b.planeurs.found), corps_a1=len(b.planeurs.found),
                meilleur={k: (float(best[k]) if isinstance(best[k], (float, np.floating)) else best[k]) for k in keep} if best else None,
                centre_matiere=float(np.linalg.norm(centre(total) - c0)),
                corps_fin=int(b.count), matiere_debut=m0, matiere_fin=float(total.sum()),
                secondes=round(time.time() - t0, 1))


def plan(bodies, seed):
    """Codes for every (body, condition), shuffled. bodies: [label]. Returns (plan rows without labels, key)."""
    rows = [(lab, p, r) for lab in bodies for p, r in CONDITIONS]
    rng = random.Random(seed)
    codes = rng.sample(range(100, 1000), len(rows))
    rng.shuffle(rows)
    key = {f'C{c}': dict(corps=lab, partenaires=p, ressources=r) for c, (lab, p, r) in zip(codes, rows)}
    return key


def run_code(code, key_hidden, dishes, folder):
    """The owner's PC: run one code. key_hidden: code -> (dish file, partners, resources), read by the program only.
    Writes resultat_<code>.json (create only) with the code and the numbers, nothing else."""
    folder = Path(folder)
    path = folder / f'resultat_{code}.json'
    if path.exists():
        return None
    f, p, r = key_hidden[code]
    out = dict(code=code, **run(boite.load(Path(dishes) / f), p, r))
    with open(path, 'x', encoding='utf-8') as g:
        json.dump(out, g, ensure_ascii=False, default=float)
    return out


# ---------- the owner's PC, double blind (1.19.0)
DATA = Path(__file__).resolve().parent / 'data' / 'banc_aveugle'
LOT = 8                                          # passages per double-click (the owner: « dans des petits batch »)


def read_plan(data=DATA):
    """{code: (dish file, partners, resources)}: the program reads it, the window never shows it."""
    import base64
    raw = json.loads(base64.b64decode((Path(data) / 'plan.txt').read_text(encoding='ascii')).decode('utf-8'))
    return {c: tuple(v) for c, v in raw.items()}


def write_plan(plan_rows, data):
    """plan_rows: {code: (dish file, partners, resources)} -> plan.txt (create only)."""
    import base64
    text = base64.b64encode(json.dumps(plan_rows, ensure_ascii=False, sort_keys=True).encode('utf-8')).decode('ascii')
    with open(Path(data) / 'plan.txt', 'x', encoding='ascii') as f:
        f.write(text)


def main(folder, mode='lot', data=DATA, size=LOT, say=print):
    """BANC_AVEUGLE.cmd (mode 'lot'): the next `size` coded passages, one result file each.
    BANC_VUES.cmd (mode 'points'): every coded dish as a point de reprise, to open in the live world with all its views."""
    from . import etats
    folder = Path(folder)
    plan_rows = read_plan(data)
    codes = sorted(plan_rows)
    if mode == 'points':
        import shutil
        out = folder / 'points'
        out.mkdir(parents=True, exist_ok=True)
        free = shutil.disk_usage(out).free
        if free < 300e6:
            say(f' Place libre : {free / 1e9:.2f} Go. Il faut environ 0,3 Go : libérez de la place, puis relancez.')
            return 0
        made = 0
        for code in codes:
            path = out / f'Aveugle_{code}.npz'
            if path.exists():
                continue
            f, p, r = plan_rows[code]
            dish = boite.load(Path(data) / f)
            keep = main_rule(dish)
            without = [] if p == 'avec' else [x for x in range(len(dish['P'])) if x != keep]
            u = boite.make_world(dish, 'nu', 'riche' if r == 'riche' else 'sans', seed=1, without=without)
            etats.save(u, path, why='banc en aveugle', name=f'Aveugle {code}')
            made += 1
        say(f' {made} points écrits dans {out}.')
        say(' Dans le monde vivant : « Reprendre depuis un point de reprise… », puis un fichier Aveugle_C….npz.')
        say(' Éteignez lumière et gravité avant. La vue « nourriture » et les couleurs des espèces peuvent trahir la condition.')
        return made
    out = folder / 'resultats'
    out.mkdir(parents=True, exist_ok=True)
    todo = [c for c in codes if not (out / f'resultat_{c}.json').exists()][:size]
    if not todo:
        say(' Tous les passages sont faits. Envoyez le dossier « resultats » zippé pour lever l\'aveugle.')
        return 0
    done = len(codes) - sum(1 for c in codes if not (out / f'resultat_{c}.json').exists())
    say(f' Banc en aveugle : {len(todo)} passages de 1 020 pas ({done + len(todo)} sur {len(codes)} après ce lot).')
    for code in todo:
        t = time.time()
        res = run_code(code, plan_rows, data, out)
        if res:
            say(f"  {code} : {'il bouge (A1)' if res['a1'] else 'pas de A1'} · {round(time.time() - t)} s")
    left = sum(1 for c in codes if not (out / f'resultat_{c}.json').exists())
    say(f' Reste {left} passages.' if left else ' Tous les passages sont faits. Envoyez le dossier « resultats » zippé.')
    return len(todo)
