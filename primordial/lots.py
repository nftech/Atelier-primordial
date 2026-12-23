"""The four batches (1.29): Lily, Toad, Hoper, Peter. Every world of the lab, computed once and recorded as run files
(runs.py) that the players show, on this computer or another.

  python -m primordial lots                      the list: how many runs, how many are made, the time left
  python -m primordial lots lily toad            record these batches (tous: the four)
  python -m primordial lots tous --part 1/2      half of the list; the other computer does --part 2/2
  python -m primordial lots tous --page          then pages with everything, to open or to share (lecteur.py)

  lily    by dominant kingdom   the nine worlds, plain, then with each set of kingdoms allowed (regnes.SETS)
  toad    by channels           the fifteen public gliders and the leads, each alone
  hoper   by kernel             the worlds you mined and the ones everybody registered
  peter   by action             meetings (two gliders in one world, four ways) and wounds
Which batch does what is a PROPOSAL; every run also says its kingdom, channels, kernel and action, so the player
sorts any of them by any of the four.

Options: --coeurs N (runs at once; default: the cores less one) · --pas N (steps, default 1000) · --tous-les N (a
picture every N steps, default 5; half as many for whole worlds) · --tout (peter: every pair of gliders, 480 meetings and more; hoper: also the
mined worlds whose body does not travel) · --dossier D · --refaire (again, even when the file is there).
A run already there is skipped: stop with Ctrl+C whenever you like and start again.

An address says a run in one line, the same on every computer; the player opens it (« Aller à une adresse »):
  planeur/Y015 · piste/P020 · jour/2026-12-22/u7/w123 · monde/Lagune · monde/Lagune/plante+champignon
  rencontre/Y015/Y234/face · blessure/Y015/avant/30
The website's own addresses of a glider are read too: gliders.html#riliome-thalassensis, joueur/?scene=riliome.
The engine is the sealed one, used as it is. Recordings are for the eyes. Nothing here is declared alive."""
import datetime
import json
import os
import re
import sys
import time
import unicodedata
from pathlib import Path

NAMES = ('lily', 'toad', 'hoper', 'peter')
KIT = Path(__file__).resolve().parent.parent
STEPS, EVERY, CUBE, WORLD, ARENA, GAP = 1000, 5, 32, 48, 64, 28
MEETINGS = ('face', 'poursuite', 'croix', 'voisins')
WHERE = ('avant', 'arriere', 'cote')
DISK_LEFT = 3 << 30                                            # recording stops before the disk is full
WORLDS = ('univers3d.json', 'univers3d_divisions.json')


def about():
    from .i18n import tr
    return {'lily': tr('lab.lots.lily', 'par règne dominant'), 'toad': tr('lab.lots.toad', 'par canaux'),
            'hoper': tr('lab.lots.hoper', 'par noyau'), 'peter': tr('lab.lots.peter', 'par action')}


def folder():
    """<data folder>/runs"""
    from .app.vivant import default_folder
    return default_folder().parent / 'runs'


def slug(text):
    t = unicodedata.normalize('NFKD', str(text)).encode('ascii', 'ignore').decode()
    return re.sub(r'[^A-Za-z0-9-]+', '_', t).strip('_')[:90] or 'run'


# ---------- addresses
SITE = 'https://nftech.github.io/Atelier-primordial/'
SCENES = {'Y015': 'voyage', 'Y140': 'riliome', 'Y077': 'thaloina', 'Y263': 'moriix', 'Y234': 'itheoma', 'Y173': 'ulaodon', 'Y212': 'quoroome',
          'Y071': 'pelaix', 'Y062': 'verioma', 'Y116': 'heleites', 'Y168': 'veseoma', 'Y230': 'saboia', 'Y022': 'xanites', 'Y048': 'tarooma'}


def on_site(address):
    """The website's page of a run, when it has one (a glider's scene in its player, a lead's part of the gliders page)."""
    kind, *rest = str(address).split('/')
    if kind == 'planeur' and rest and rest[0] in SCENES:
        return f'{SITE}joueur/?scene={SCENES[rest[0]]}'
    if kind == 'piste' and rest:
        return f'{SITE}gliders.html#{rest[0].lower()}'
    return None


class Address(ValueError):
    pass


def _worlds():
    return {slug(p['name']).lower(): p for f in WORLDS for p in json.loads((KIT / 'primordial' / 'data' / f).read_text(encoding='utf-8'))}


def read_address(text):
    """A job from an address (or from a page of the site that names a glider). Raises Address, saying what is wrong."""
    from . import regnes
    t = str(text).strip().strip('<>"').rstrip('/')
    for p in (r'^atelier:/*', r'^https?://nftech\.github\.io/Atelier-primordial/gliders\.html(\?[^#]*)?#'):
        m = re.match(p, t, re.I)
        if m and p.startswith('^http'):                        # gliders.html#thalia-indigans
            want = t[m.end():].lower()
            from .espace_ouvert import gliders
            code = next((c for c, name in gliders() if slug(name.split(' var.')[0]).lower().replace('_', '-') == want), None)
            t = f'planeur/{code}' if code else f'piste/{want.upper()}'
        elif m:
            t = t[m.end():]
    m = re.match(r'^https?://nftech\.github\.io/Atelier-primordial/joueur/[^#]*[?&]scene=(\w+)', t, re.I)
    if m:                                                      # joueur/?scene=riliome
        want = {'naissance': 'voyage'}.get(m[1].lower(), m[1].lower())
        t = next((f'planeur/{c}' for c, s in SCENES.items() if s == want), t)
    q = [x for x in t.split('/') if x]
    kind = q[0].lower() if q else ''
    code = lambda s: s.upper() if re.fullmatch(r'[A-Za-z]\d{3}', s) else None               # noqa: E731
    if kind == 'planeur' and len(q) == 2 and code(q[1]):
        return dict(lot='toad', genre='planeur', code=code(q[1]), adresse=f'planeur/{code(q[1])}')
    if kind == 'piste' and len(q) == 2 and code(q[1]):
        if not (KIT / 'pistes' / code(q[1]) / 'reglages.json').exists():
            raise Address(f'{q[1]} : ?')
        return dict(lot='toad', genre='piste', code=code(q[1]), adresse=f'piste/{code(q[1])}')
    if kind == 'jour' and len(q) == 4 and re.fullmatch(r'u?\d{1,3}', q[2], re.I) and re.fullmatch(r'w?\d{1,3}', q[3], re.I):
        from . import tournoi as T
        try:
            d = datetime.date.fromisoformat(q[1]).isoformat()
        except ValueError:
            raise Address(q[1]) from None
        u, w = int(q[2].lstrip('uU')), int(q[3].lstrip('wW'))
        if not (1 <= u <= T.DAY_UNIVERSES and 0 <= w < T.DAY_WORLDS):
            raise Address(f'u{u}/w{w}')
        return dict(lot='hoper', genre='jour', date=d, univers=u, numero=w, adresse=f'jour/{d}/u{u}/w{w}')
    if kind == 'monde' and len(q) in (2, 3):
        p = _worlds().get(slug(q[1]).lower())
        k = tuple(x for x in q[2].lower().split('+') if x) if len(q) == 3 else ()
        if p and set(k) <= set(regnes.KINGDOMS):
            k = tuple(x for x in regnes.KINGDOMS if x in k)
            return dict(lot='lily', genre='monde', monde=slug(p['name']).lower(), regnes=list(k), adresse='monde/' + slug(p['name']) + ('/' + '+'.join(k) if k else ''))
    if kind == 'rencontre' and len(q) == 4 and code(q[1]) and code(q[2]) and q[3].lower() in MEETINGS:
        a, b, m = code(q[1]), code(q[2]), q[3].lower()
        return dict(lot='peter', genre='rencontre', a=a, b=b, comment=m, adresse=f'rencontre/{a}/{b}/{m}')
    if kind == 'blessure' and len(q) == 4 and code(q[1]) and q[2].lower() in WHERE and q[3].isdigit() and 0 < int(q[3]) < 100:
        return dict(lot='peter', genre='blessure', code=code(q[1]), ou=q[2].lower(), part=int(q[3]), adresse=f'blessure/{code(q[1])}/{q[2].lower()}/{int(q[3])}')
    raise Address(str(text)[:120])


def file_of(job, root):
    return Path(root) / job['lot'] / (slug(job['adresse']) + '.atelier')


# ---------- the lists
def jobs(names, data=None, everything=False):
    """Every run of the batches, in order. data: the data folder, for the worlds mined on this computer."""
    from . import regnes
    from .espace_ouvert import gliders
    codes = [c for c, _ in gliders()]
    out, seen = [], set()

    def add(address, **more):
        j = dict(read_address(address), **more)
        if j['adresse'] not in seen:
            seen.add(j['adresse'])
            out.append(j)
    for name in names:
        if name == 'lily':
            for w in _worlds():
                add(f'monde/{w}')
                for k in regnes.SETS:
                    add(f"monde/{w}/{'+'.join(k)}")
        elif name == 'toad':
            for c in codes:
                add(f'planeur/{c}')
            for L in json.loads((KIT / 'pistes' / 'pistes.json').read_text(encoding='utf-8'))['pistes']:
                if 'rencontre' not in L:
                    add(f"piste/{L['id']}")
        elif name == 'hoper':
            rows = json.loads((KIT / 'planeurs' / 'registre.json').read_text(encoding='utf-8')).get('lignes', [])
            for r in rows:
                d = (r.get('entree') or {}).get('jour') or {}
                if d.get('date'):
                    add(f"jour/{d['date']}/u{d.get('univers', 1)}/w{d['numero']}", par=r.get('pseudo') or r.get('par'), nom=r.get('nom'))
            for f in sorted((Path(data) / 'tournoi').glob('jour_*/u*_w*/resultat.json')) if data else []:
                try:
                    r = json.loads(f.read_text(encoding='utf-8'))
                    if everything or r.get('voyage'):
                        add(f"jour/{r['date']}/u{r.get('univers', 1)}/w{r['numero']}", ici=True, nom=r.get('nom'))
                except (OSError, ValueError, KeyError):
                    continue
        elif name == 'peter':
            pairs = [(a, b) for i, a in enumerate(codes) for b in codes[i:]] if everything else [(c, c) for c in codes] + [('Y015', c) for c in codes[1:]]
            for a, b in pairs:
                for m in MEETINGS if everything or a == b else ('face', 'croix'):
                    add(f'rencontre/{a}/{b}/{m}')
            for c in codes:
                for w in WHERE:
                    add(f'blessure/{c}/{w}/30')
        else:
            raise ValueError(name)
    return out


# ---------- one run
def _kit(name):
    """A kit's module: installed beside the window (the all-in-one) or in the dev kit."""
    import importlib
    import importlib.util
    try:
        return importlib.import_module(f'primordial.ajouts.{name}')
    except ImportError:
        p = KIT / 'devkit' / 'kits' / name / f'{name}.py'
        spec = importlib.util.spec_from_file_location(f'_kit_{name}', p)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return m


def entry_of(job):
    """(entry, name) of a run of one glider."""
    from . import films as F, tournoi as T
    if job['genre'] == 'jour':
        e = T.day_entry(job['date'], job['numero'], univers=job['univers'])
        return e, job.get('nom') or T.auto_name(e)
    s = F.source_lead(KIT / 'pistes' / job['code']) if job['genre'] == 'piste' else F.source_code(job['code'])
    return s['entree'], s['nom']


def record(job, path, steps=STEPS, every=EVERY, tick=None, see=None):
    """Compute one run with the engine and write its file. tick(share): progress; returning True stops (no file).
    see(t, u, travel): the world at each kept step, to show it while it is computed (read only)."""
    import numpy as np
    from . import regnes, robustesse, runs, univers3d as U
    fiche = dict(adresse=job['adresse'], lot=job['lot'], action='seul', par=job.get('par'))
    origine, meeting = None, None
    follow = rules = None
    if job['genre'] == 'monde':
        p = _worlds()[job['monde']]
        base = U.from_json(p['settings'])
        s = regnes.ecosystem(base, job['regnes'], n=WORLD, seed=int(base['seed'])) if job['regnes'] else base
        from .bases import universe
        u = universe(s, n=WORLD)
        fiche.update(nom=p['name'], genre='world', regnes_permis=job['regnes'] or None, action='monde')
        origine = dict(monde=U.to_json(s), cote=WORLD)
        step = u.step
    elif job['genre'] == 'rencontre':
        from . import tournoi as T
        M = _kit('miroirs')
        ea, eb = T.entry_of(job['a']), T.entry_of(job['b'])
        u, _, info = M.build_mix(ea, eb, meeting=job['comment'], n=ARENA, gap=GAP, warm=300)
        names = [T.auto_name(e) for e in (ea, eb)]
        fiche.update(nom=' × '.join(names), genre='meeting', action=job['comment'], regle_invitee=info['regle_invitee'])
        origine = dict(a=ea, b=eb, comment=job['comment'], cote=ARENA, ecart=GAP, seuls=300)
        rules = [M.HOST_COLOUR] * info['regle'] + [M.GUEST_COLOUR]     # « the rule carried »: the host's green, the guest's orange
        step, meeting = u.step, info
    else:
        e, name = entry_of(job)
        origine = e
        follow = robustesse.Setting(e, 'ref')
        fiche.update(nom=name, genre='glider')
        if job['genre'] == 'blessure':
            follow.advance(300)
            B = _kit('blessure')
            way = np.array(follow.rows[-1][1:4]) - np.array(follow.rows[len(follow.rows) // 2][1:4])
            length = float(np.linalg.norm(way))
            way = way / length if length > .5 else np.array([1., 0., 0.])
            if job['ou'] == 'arriere':
                way = -way
            elif job['ou'] == 'cote':
                k = np.eye(3)[int(np.argmin(np.abs(way)))]
                way = np.cross(way, k) / np.linalg.norm(np.cross(way, k))
            fiche['action'] = 'blessure_' + job['ou']
            origine = dict(entree=e, seul=300, ou=job['ou'], part=job['part'])
        u = follow.u
        step = lambda: follow.advance(follow.t + 1)                                        # noqa: E731
    r = runs.Recorder(fiche, origine, dense=job['genre'] == 'monde', rules=rules)
    every = every * 2 if job['genre'] == 'monde' else every
    t, wound_at = 0, 100 if job['genre'] == 'blessure' else None
    while True:
        if t % every == 0 or t == steps:
            r.keep(t, u, travel=None if follow is None else follow.pos, centre=None if follow is None else follow.prev)
            if see:
                see(t, u, None if follow is None else follow.pos)
            if tick and tick(t / steps):
                return None
        if t >= steps:
            break
        if t == wound_at:                                      # seen whole for a while, then cut
            follow.u.A[:] = B.wounded(np.array(follow.u.A, float), job['part'] / 100., way)
            fiche['coupe_au_pas'] = t
        step()
        t += 1
    facts_of(u, r)
    r.fiche['tous_les'] = every
    return r.save(path)


def facts_of(u, r):
    """What the player sorts by, read from a world at the end of its run, added to the recorder's card."""
    from . import regnes, runs
    c = regnes.census(u)
    k, reach, size = runs.kernel_of(u.settings)
    r.fiche.update(regne=max(c, key=c.get), regnes={a: round(b, 4) for a, b in c.items()}, noyau=k, portee=reach, taille_noyau=size,
                   noyaux=int(u.K), vitesse=runs.speed_of(r.steps, r.travel), corps=_bodies(u), pas=r.steps[-1], moteur=_engine())
    r.fiche['canaux'], r.fiche['canal'] = runs.channels_of(u)


def _bodies(u):
    from . import corps
    import numpy as np
    w = np.bincount(corps.label(np.asarray(u.A).sum(axis=0) > corps.THR).ravel())
    return int((w[1:] >= corps.MIN_CELLS).sum())


def _engine():
    from .tournoi import _engine as e
    return e()


# ---------- many runs
def _quiet():
    """In each process: one thread (the processes are what fills the cores), and the computer stays usable."""
    os.environ.update(OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1', PRIMORDIAL_FILS='1')
    os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
    import signal
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    try:
        if os.name == 'nt':
            import ctypes
            ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
        else:
            os.nice(10)
    except Exception:
        pass


def _one(job, path, steps, every):
    t0 = time.time()
    record(job, path, steps, every)
    return time.time() - t0


def cost(job):
    """How long a run is, next to a lone glider's (cells of its cube)."""
    return {'monde': 1.2 * (WORLD / CUBE) ** 3, 'rencontre': (ARENA / CUBE) ** 3, 'blessure': 1.3}.get(job['genre'], 1.)


def make(todo, root, steps=STEPS, every=EVERY, cores=None, say=print):
    """Record the jobs in several processes. Returns (made, [(address, why)]). Ctrl+C: what is made stays."""
    import multiprocessing as mp
    import shutil
    from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
    cores = max(1, min(int(cores or max(1, (os.cpu_count() or 2) - 1)), 60, len(todo) or 1))
    Path(root).mkdir(parents=True, exist_ok=True)
    made, failed, t0, whole, done = 0, [], time.time(), sum(map(cost, todo)) or 1., 0.
    todo, running = list(todo), {}
    pool = ProcessPoolExecutor(cores, mp_context=mp.get_context('spawn'), initializer=_quiet)
    try:
        while todo or running:
            while todo and len(running) < cores:
                if shutil.disk_usage(root).free < DISK_LEFT:
                    say('Moins de 3 Go libres sur le disque : arrêt. / Less than 3 GB free on the disk: stopped.')
                    todo = []
                    break
                j = todo.pop(0)
                running[pool.submit(_one, j, file_of(j, root), steps, every)] = j
            if not running:
                break
            for f in wait(running, return_when=FIRST_COMPLETED)[0]:
                j = running.pop(f)
                done += cost(j)
                try:
                    f.result()
                    made += 1
                    left = (time.time() - t0) / done * (whole - done)
                    say(f"{made + len(failed):4d}  {j['lot']:6} {j['adresse']:44} {file_of(j, root).stat().st_size / 1e6:6.1f} Mo   reste ~ {left / 60:.0f} min")
                except Exception as e:                         # one that fails is said, the others go on
                    failed.append((j['adresse'], f'{type(e).__name__}: {e}'))
                    say(f"      {j['adresse']} : {failed[-1][1]}")
    except KeyboardInterrupt:
        say('\nArrêté. Relancez la même commande pour continuer. / Stopped. Run the same command to go on.')
        for p in list(getattr(pool, '_processes', {}).values()):
            p.terminate()
    pool.shutdown(wait=False, cancel_futures=True)
    return made, failed


def main(args):
    import argparse
    p = argparse.ArgumentParser(prog='lots', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('lots', nargs='*', help='lily toad hoper peter, tous')
    p.add_argument('--coeurs', type=int)
    p.add_argument('--part', default='1/1')
    p.add_argument('--pas', type=int, default=STEPS)
    p.add_argument('--tous-les', type=int, default=EVERY)
    p.add_argument('--tout', action='store_true')
    p.add_argument('--refaire', action='store_true')
    p.add_argument('--dossier')
    p.add_argument('--page', action='store_true')
    a = p.parse_args(args)
    root = Path(a.dossier) if a.dossier else folder()
    names = list(NAMES) if not a.lots or 'tous' in [x.lower() for x in a.lots] else [x.lower().replace('hopper', 'hoper') for x in a.lots]
    if set(names) - set(NAMES):
        print('?', ', '.join(sorted(set(names) - set(NAMES))), '·', ' '.join(NAMES))
        return 2
    m = re.fullmatch(r'(\d+)/(\d+)', a.part)
    if not m or not 1 <= int(m[1]) <= int(m[2]) or a.pas < 1 or a.tous_les < 1:
        print('--part 1/2, --part 2/2 …')
        return 2
    k, parts = int(m[1]) - 1, int(m[2])
    every = jobs(names, folder().parent, a.tout)
    shared = [j for j in every if not j.get('ici')]            # worlds mined here are this computer's own: never split
    mine = shared[k::parts] + [j for j in every if j.get('ici')]
    todo = [j for j in mine if a.refaire or not file_of(j, root).exists()]
    for n in names:
        of = [j for j in mine if j['lot'] == n]
        print(f"{n.capitalize():7} {about()[n]:24} {len(of):4} runs, {sum(file_of(j, root).exists() for j in of)} faits")
    if a.lots and todo:
        print(f'→ {root}')
        made, failed = make(todo, root, a.pas, a.tous_les, a.coeurs)
        print(f'{made} faits, {len(failed)} en échec.')
        for x, why in failed:
            print('  ', x, ':', why)
    if a.page:
        from .lecteur import pages
        for n in names:
            files = sorted((root / n).glob('*.atelier'))
            if files:
                for f in pages(files, root / f'{n}.html', title=n.capitalize()):
                    print('→', f)
    return 0
