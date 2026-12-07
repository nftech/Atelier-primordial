"""The kit's engine in the browser (Pyodide): the same Python files as the desktop kit, NumPy only, no window library.
The page calls these functions; pictures come back as RGBA bytes."""
import hashlib, json, time
import numpy as np

from primordial import VERSION, bocal, immunite, jeu, regnes, reglages, rendu
from primordial import univers3d as U
from primordial.app import vivant
from primordial.capture_papier import _plain, glass

MODES = ('especes', 'regnes', 'crispr', 'matiere')
STATE = dict(u=None, label='', settings=None, n=32, turn=0, open_x=1.0, mode=0, look=True, cells=None, shape=None,
             game=None, queue=[], radius=3)


def worlds():
    pr = vivant.presets()
    out = [(f'Kept physics: {name}', s) for name, s in pr]
    lagune = dict(pr)[reglages.KEPT['lagune']]
    out.append(('Simulated CRISPR at its default rates (Lagune)', dict(lagune, crispr=dict(immunite.DEFAULTS))))
    out.append(('Plants and fungi under light', regnes.ecosystem(lagune, ('plante', 'champignon'), 40, int(lagune.get('seed', 1)))))
    out.append(('Plants, fungi and eaters under light', regnes.ecosystem(lagune, regnes.KINGDOMS, 40, int(lagune.get('seed', 1)))))
    return out


WORLDS = worlds()


def names():
    return json.dumps([w[0] for w in WORLDS])


def start(i, n, seed=None):
    label, s = WORLDS[int(i)]
    s = dict(s)
    if seed not in (None, '', 0):
        s['seed'] = int(seed)
    STATE.update(u=U.Universe(s, n=int(n)), label=label, settings=s, n=int(n), game=None, queue=[])
    return facts()


def start_from(recipe_json):
    d = json.loads(recipe_json)
    s = U.from_json(d['reglages'])
    STATE.update(u=U.Universe(s, n=int(d.get('cote', 32))), label=d.get('monde', 'shared'), settings=s, n=int(d.get('cote', 32)),
                 game=None, queue=[])
    return int(d.get('pas_exact', d.get('pas', 0)))


def step(k=1):
    u = STATE['u']
    for _ in range(int(k)):
        if STATE['queue']:
            for act in STATE['queue']:
                act = dict(act, pas=int(u.tick))
                jeu.apply(u, act)
                if STATE['game'] is not None:
                    STATE['game'].append(act)
            STATE['queue'] = []
        if STATE['game'] is not None and u.tick >= jeu.GAME_STEPS:
            return 'over'
        u.step()
    return 'ok'


def facts():
    u = STATE['u']
    s = np.asarray(u.shares(), float)
    return json.dumps(dict(pas=int(u.tick), regles=int((s > 0).sum()), score=jeu.score(u),
                           clics=None if STATE['game'] is None else len(STATE['game']) + len(STATE['queue']),
                           partie=STATE['game'] is not None))


def render(quality='vite'):
    """RGBA bytes of the jar picture, and its size, as the page draws it."""
    u = STATE['u']
    snap = bocal.snapshot(u)
    mode = MODES[STATE['mode']]
    if mode == 'crispr' and not snap.get('genes'):
        mode = 'especes'
    cells = bocal.matter_colours(snap) if mode == 'matiere' else None
    jar = bocal.Jar(snap['total'], snap['G'], bocal.palette(snap, mode), turn=STATE['turn'], quality=quality,
                    open_to=(STATE['open_x'], 1., 1.), cells=cells, smooth=True)
    for _ in jar.draw():
        pass
    img = glass(jar, jar.smoothed())
    if STATE['look']:
        img = rendu.apply(img, dict(rendu.DEFAULT))
    STATE['cells'], STATE['shape'] = jar.cells.copy(), jar.shape0
    h, w, _ = img.shape
    rgba = np.empty((h, w, 4), np.uint8)
    rgba[..., :3] = img
    rgba[..., 3] = 255
    return w, h, rgba.tobytes()


def set_view(turn=None, open_x=None, mode=None, look=None):
    if turn is not None:
        STATE['turn'] = int(turn) % 4
    if open_x is not None:
        STATE['open_x'] = float(min(1.0, max(0.1, open_x)))
    if mode is not None:
        STATE['mode'] = int(mode) % len(MODES)
    if look is not None:
        STATE['look'] = bool(look)


def new_game():
    s, n = STATE['settings'], STATE['n']
    STATE.update(u=U.Universe(s, n=n), game=[], queue=[])
    return facts()


def click(px, py, destroy, radius):
    """A click at pixel (px, py) of the last picture: feed or destroy a ball around the cell drawn there."""
    if STATE['game'] is None or STATE['cells'] is None:
        return 'no game'
    if len(STATE['game']) + len(STATE['queue']) >= jeu.ACTIONS:
        return 'no clicks left'
    cells, shape = STATE['cells'], STATE['shape']
    px, py = int(px), int(py)
    if not (0 <= py < cells.shape[0] and 0 <= px < cells.shape[1]) or cells[py, px] < 0:
        return 'air'
    x, y, z = (int(c) for c in np.unravel_index(int(cells[py, px]), shape))
    STATE['queue'].append(dict(quoi='detruire' if destroy else 'nourrir', x=x, y=y, z=z, r=int(radius)))
    return 'ok'


def game_sheet(player=''):
    u = STATE['u']
    iso = time.strftime('%Y-%m-%dT%H:%M:%S+00:00', time.gmtime())
    sheet = dict(format='primordial-partie/1', kit=VERSION, horodatage_utc=iso, joueur=player, monde=STATE['label'],
                 reglages=_plain(STATE['settings']), cote=STATE['n'], pas=jeu.GAME_STEPS, actions=STATE['game'] or [],
                 score=jeu.score(u), ou='navigateur (Pyodide, NumPy ' + np.__version__ + ')')
    sheet['empreinte'] = jeu.fingerprint(sheet)
    return json.dumps(sheet, ensure_ascii=False, indent=1)


def creature_sheet():
    u = STATE['u']
    iso = time.strftime('%Y-%m-%dT%H:%M:%S+00:00', time.gmtime())
    sheet = dict(format='primordial-regard/1', format_creature='primordial-creature/1', kit=VERSION, horodatage_utc=iso,
                 monde=STATE['label'], cote=STATE['n'], graine=STATE['settings'].get('seed'), pas_exact=int(u.tick),
                 tourne=STATE['turn'], coupe=STATE['open_x'], reglages=_plain(STATE['settings']),
                 ou='navigateur (Pyodide, NumPy ' + np.__version__ + ')',
                 note='Open it in the kit (Open) or in the browser version: the world is rebuilt from reglages and seed, '
                      'then played to pas_exact. One world, one seed: an observation. Nothing here is declared alive.')
    return json.dumps(sheet, ensure_ascii=False, indent=1, default=str)
