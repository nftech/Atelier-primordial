"""Study 10: bodies that travel on their own in 3D, with one channel and with three; two confirmations; a catalogue.
Sealed and blind.

Put this file, etude10_donnees.npz and PROTOCOLE_RECHERCHE_10.md in the kit's folder (next to verifier.py).
The kit's engine is used unchanged.

  python etude10.py plan    FOLDER   draw the worlds, the seeds and the codes, write the sealed key
  python etude10.py sceau   FOLDER   SCEAU.txt: SHA-256 of the protocol, this script, the data, the engine and the key
  python etude10.py run     FOLDER   every world not yet done, several at once (one per processor core but one);
                                     resumes after a stop
  python etude10.py measure FOLDER   the measures from runs/ only, frozen, their SHA-256 noted
  python etude10.py ouvrir  FOLDER   check both seals, open the key, the tests, the verdict, the catalogue
  python etude10.py tout    FOLDER   all of it in order
  python etude10.py essai            a miniature (small worlds, few steps, few worlds) in a temporary folder

The questions, measures, thresholds and the catalogue's rules are in PROTOCOLE_RECHERCHE_10.md, sealed with this
script. No SciPy: the one test is written out below.
"""
import hashlib
import json
import math
import os
import secrets
import sys
import tempfile
import time
import traceback
from multiprocessing import Pool
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

MASTER_SEED = 20261216
EARLIER = {1, 2, 3, 5, 7, 11, 23, 20261213, 20261214, 20261215}

REAL = dict(
    n_rand=32, settle=200, end=3000, look=20,           # random worlds: cube of 32, no walls, mutations off
    travel=15.0, straight=0.5, min_piece=50,            # travels: 15 cells from step 200 to 3,000, straightness 0.5
    one=160, three=80,                                  # H1: random worlds with one channel, with three
    ball_cells=900, ball_matter=700.0,                  # the start of a random world: a ball of 900 cells, 700 matter
    ril_n=40, ril_end=1700, ril_travel=8.0,             # H2: Riliara chlorensis exactly as in Study 9
    ril_balls=20, ril_need=16, ril_one=10,              # 20 new bodies, yes at 16; secondary: 10 rewired to one channel
    near_n=40, near_balls=8, near_need=6,               # H3: A001 and A016, cube of 40, 8 new bodies each, yes at 6
)
ESSAI = dict(REAL, n_rand=16, end=260, settle=60, one=4, three=4, ball_cells=200, ball_matter=150.0,
             ril_n=24, ril_end=260, ril_balls=2, ril_one=1, near_n=16, near_balls=1)

DATA = 'etude10_donnees.npz'
SCRIPTS = ('PROTOCOLE_RECHERCHE_10.md', 'etude10.py', DATA, 'preparer_etude10.py',
           'primordial/univers3d.py', 'primordial/vite.py', 'primordial/corps.py', 'primordial/bases.py')


# ---------------------------------------------------------------- shared with Study 9, unchanged
def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_new(path, text):
    """Create, never overwrite."""
    with open(path, 'x', encoding='utf-8') as f:
        f.write(text)


def smooth(a, sigma=1.5):
    """Gaussian smoothing on the wrapped grid, by Fourier transform (NumPy only)."""
    n = a.shape[-1]
    f = np.fft.fftfreq(n)
    k2 = f[:, None, None] ** 2 + f[None, :, None] ** 2 + f[None, None, :] ** 2
    g = np.exp(-2 * (np.pi * sigma) ** 2 * k2)
    return np.real(np.fft.ifftn(np.fft.fftn(a, axes=(-3, -2, -1)) * g, axes=(-3, -2, -1)))


def ball(body, n, rng):
    """A new body: a ball with as many cells as the pre-study body, filled with smoothed noise from its own seed,
    carrying the same matter in each channel."""
    cells = int((body.sum(0) > .1).sum())
    r = (3 * cells / (4 * np.pi)) ** (1 / 3)
    x = np.arange(n) - (n - 1) / 2
    inside = (x[:, None, None] ** 2 + x[None, :, None] ** 2 + x[None, None, :] ** 2) <= r * r
    a = smooth(rng.uniform(0, 1, (body.shape[0], n, n, n))) * inside
    target = body.sum(axis=(1, 2, 3))
    return a * (target / a.sum(axis=(1, 2, 3)))[:, None, None, None]


def circ_com(w):
    """Centre of a wrapped distribution, axis by axis (circular mean)."""
    n = w.shape[0]
    ang = 2 * np.pi * np.arange(n) / n
    out = []
    for ax in range(3):
        p = w.sum(axis=tuple(i for i in range(3) if i != ax))
        out.append(np.angle((p * np.exp(1j * ang)).sum()) * n / (2 * np.pi))
    return np.array(out)


def track(u, cfg, corps):
    """The largest piece at the end of settling, then the piece that overlaps it most, every `look` steps."""
    n = u.n
    rows, mask, pos, last, lost = [], None, np.zeros(3), None, False
    for t in range(cfg['end'] + 1):
        if t >= cfg['settle'] and t % cfg['look'] == 0 and not lost:
            tot = u.A.sum(0)
            lab = corps.label(tot > corps.THR, (False, False, False))
            sizes = np.bincount(lab.ravel())
            sizes[0] = 0
            if mask is None:
                k = int(np.argmax(sizes))
            else:
                over = np.bincount(lab[mask].ravel(), minlength=len(sizes)); over[0] = 0
                k = int(np.argmax(over)) if over.max() > 0 else 0
            if k == 0 or sizes[k] == 0:
                lost = True
                rows.append([t, *pos, 0, int((sizes >= corps.MIN_CELLS).sum())])
            else:
                mask = lab == k
                c = circ_com(tot * mask)
                if last is not None:
                    pos = pos + (c - last + n / 2) % n - n / 2
                last = c
                rows.append([t, *pos, int(sizes[k]), int((sizes >= corps.MIN_CELLS).sum())])
        if t < cfg['end']:
            u.step()
    return np.array(rows, float), lost


def fisher_greater(a, n1, b, n2):
    """One-sided Fisher exact test: the chance of a or more successes in group 1, given the totals."""
    tot, k = n1 + n2, a + b
    den = math.comb(tot, k)
    return float(sum(math.comb(n1, i) * math.comb(n2, k - i) for i in range(a, min(n1, k) + 1)) / den)


def data():
    z = np.load(ROOT / DATA)
    return json.loads(str(z['meta'])), z


def seal_of(folder, name):
    sealfile = 'SCEAU_MESURES.txt' if name == 'mesures.json' else 'SCEAU.txt'
    for line in (Path(folder) / sealfile).read_text(encoding='utf-8').splitlines():
        p = line.split('  ', 1)
        if len(p) == 2 and p[1] == name:
            return p[0]
    raise SystemExit(f'{name} is not in the seal')


def synthetic_body(cells, matter, channels):
    """A body of `cells` cells carrying `matter`, all in channel 0 (one channel) or shared equally (three): the
    shape ball() copies (cells above 0.1, matter per channel)."""
    side = int(math.ceil(cells ** (1 / 3)))
    b = np.zeros((3, side, side, side))
    flat = b.reshape(3, -1)
    share = np.array([1., 0, 0]) if channels == 1 else np.full(3, 1 / 3)
    flat[:, :cells] = (matter * share / cells)[:, None]
    return b


# ---------------------------------------------------------------- plan
def plan(folder, cfg=REAL):
    from primordial import univers3d as U
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=False)
    meta, _ = data()
    rng = np.random.default_rng(MASTER_SEED)
    old = set(EARLIER) | {int(meta['riliara']['seed'])} | {int(v['seed']) for v in meta['voisins'].values()}
    used = set()

    def seed():
        g = int(rng.integers(1, 2 ** 31))
        while g in old or g in used:
            g = int(rng.integers(1, 2 ** 31))
        used.add(g)
        return g

    runs = []
    for arm, ch, count in (('une_voie', 1, cfg['one']), ('trois_voies', 3, cfg['three'])):
        for _ in range(count):
            s = U.to_json(U.draw(rng, k=9, channels=ch, genomes=1))
            s['seed'] = seed()
            runs.append(dict(test='H1', bras=arm, voies=ch, reglages=s, graine=seed()))
    runs += [dict(test='H2', bras='riliara', voies=3, graine=seed()) for _ in range(cfg['ril_balls'])]
    runs += [dict(test='H2b', bras='riliara_une_voie', voies=1, graine=seed()) for _ in range(cfg['ril_one'])]
    for name in sorted(meta['voisins']):
        runs += [dict(test='H3', bras=name, voies=1, graine=seed()) for _ in range(cfg['near_balls'])]
    codes = [f'Y{i:03d}' for i in np.random.default_rng(secrets.randbits(128)).permutation(len(runs))]
    key = dict(sorted(zip(codes, runs)))
    text = json.dumps(dict(format='etude10-cle/1', reglages=cfg, cle=key), indent=1)
    (folder / 'sealed').mkdir()
    write_new(folder / 'sealed' / 'cle.json', text)
    write_new(folder / 'codes.txt', '\n'.join(key) + '\n')
    print(f'Plan: {len(key)} worlds. Key fingerprint: {hashlib.sha256(text.encode()).hexdigest()}', flush=True)


def seal(folder):
    folder = Path(folder)
    lines = [f'{sha256(ROOT / s)}  {s}' for s in SCRIPTS] + [f'{sha256(folder / "sealed" / "cle.json")}  sealed/cle.json']
    write_new(folder / 'SCEAU.txt', f'Study 10, sealed on {time.strftime("%Y-%m-%d %H:%M:%S")}, before the first world.\n'
              + '\n'.join(lines) + '\n')
    print('Seal written:', folder / 'SCEAU.txt', flush=True)


# ---------------------------------------------------------------- one world
def run_one(r, cfg):
    from primordial import univers3d as U, corps
    from primordial.bases import universe
    meta, z = data()
    rng = np.random.default_rng(r['graine'])
    if r['test'] == 'H1':
        settings, n, end, travel = r['reglages'], cfg['n_rand'], cfg['end'], cfg['travel']
        body = synthetic_body(cfg['ball_cells'], cfg['ball_matter'], r['voies'])
    elif r['test'] in ('H2', 'H2b'):
        settings = meta['riliara'] if r['test'] == 'H2' else meta['riliara_une_voie']
        n, end, travel = cfg['ril_n'], cfg['ril_end'], cfg['ril_travel']
        body = z['corps_boule'] if r['test'] == 'H2' else synthetic_body(int((z['corps_boule'].sum(0) > .1).sum()),
                                                                          float(z['corps_boule'].sum()), 1)
    else:
        settings, n, end, travel = meta['voisins'][r['bras']], cfg['near_n'], cfg['end'], cfg['travel']
        body = synthetic_body(cfg['ball_cells'], cfg['ball_matter'], 1)
    s = U.from_json(dict(settings, rate=0.))
    s['murs'] = [0, 0, 0]
    u = universe(s, n=n)
    u.A[:] = ball(body, u.n, rng)
    u.G[:] = 0
    m0 = u.A.sum(axis=(1, 2, 3))
    c = dict(cfg, end=end, travel=travel)
    rows, lost = track(u, c, corps)
    m1 = u.A.sum(axis=(1, 2, 3))
    return dict(lignes=rows, perdu=np.bool_(lost), derive=np.float64(abs(m1.sum() / m0.sum() - 1)),
                voies_vides=np.float64(m1[1:].sum() if r['voies'] == 1 else 0.0),
                fin=np.int64(end), seuil=np.float64(travel))


def _work(item):
    code, r, cfg = item
    t0 = time.time()
    try:
        return code, run_one(r, cfg), None, time.time() - t0
    except Exception:
        return code, None, traceback.format_exc(), time.time() - t0


def run(folder, cfg=None, workers=None):
    folder = Path(folder)
    if not (folder / 'SCEAU.txt').exists():
        raise SystemExit('No SCEAU.txt: seal the study before the first world (sceau).')
    k = json.loads((folder / 'sealed' / 'cle.json').read_text(encoding='utf-8'))
    key, cfg = k['cle'], cfg or k['reglages']
    todo = [c for c in key if not (folder / 'runs' / c / 'serie.npz').exists()
            and not (folder / 'sealed' / f'{c}_plante.txt').exists()]
    workers = workers or max(1, (os.cpu_count() or 2) - 1)
    done = len(key) - len(todo)
    print(f'{len(todo)} worlds to run, {workers} at a time.', flush=True)
    with Pool(workers) as p:
        for code, res, err, dt in p.imap_unordered(_work, [(c, key[c], cfg) for c in todo]):
            done += 1
            if err:
                write_new(folder / 'sealed' / f'{code}_plante.txt', err)
                print(f'World {done} of {len(key)} crashed (details in sealed/). Going on.', flush=True)
                continue
            out = folder / 'runs' / code
            out.mkdir(parents=True, exist_ok=True)
            np.savez_compressed(out / 'serie.part.npz', **res)
            (out / 'serie.part.npz').replace(out / 'serie.npz')
            print(f'World {done} of {len(key)}  {dt:.0f} s', flush=True)


# ---------------------------------------------------------------- measures (from one run alone, never the key)
def measures_of(zr, cfg):
    rows, lost = zr['lignes'], bool(zr['perdu'])
    p = rows[:, 1:4]
    net = float(np.linalg.norm(p[-1] - p[0])) if len(p) else 0.0
    path = float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum()) if len(p) > 1 else 0.0
    straight = net / path if path > 0 else 0.0
    cells = int(rows[-1, 4]) if len(rows) else 0
    span = float(rows[-1, 0] - rows[0, 0]) if len(rows) else 0.0
    voyage = (not lost) and cells >= cfg['min_piece'] and net >= float(zr['seuil']) and straight >= cfg['straight']
    return dict(distance=net, chemin=path, rectitude=straight, cases_fin=cells, perdu=lost, voyage=bool(voyage),
                vitesse=1000 * net / span if span else 0.0, derive=float(zr['derive']),
                voies_vides=float(zr['voies_vides']))


def measure(folder):
    folder = Path(folder)
    k = json.loads((folder / 'sealed' / 'cle.json').read_text(encoding='utf-8'))
    codes = list(k['cle'])
    crashed = {c for c in codes if (folder / 'sealed' / f'{c}_plante.txt').exists()}
    done = {c for c in codes if (folder / 'runs' / c / 'serie.npz').exists()}
    if len(done | crashed) < len(codes):
        raise SystemExit(f'Only {len(done | crashed)} of {len(codes)} worlds are done: run them all before measuring.')
    m = {c: measures_of(np.load(folder / 'runs' / c / 'serie.npz'), k['reglages']) for c in sorted(done)}
    write_new(folder / 'mesures.json', json.dumps(m, indent=1, sort_keys=True))
    write_new(folder / 'SCEAU_MESURES.txt', f'Study 10, measures frozen on {time.strftime("%Y-%m-%d %H:%M:%S")}, '
              f'before opening the key.\n{sha256(folder / "mesures.json")}  mesures.json\n')
    print(f'Measures of {len(m)} worlds frozen ({len(crashed)} crashed). Fingerprint: {sha256(folder / "mesures.json")}', flush=True)


# ---------------------------------------------------------------- opening
def name_of(settings):
    from primordial import especes
    P = np.asarray(settings['P'], float).reshape(1, -1)
    return especes.names(P, np.array([-1]), [0])[0][2]


def ouvrir(folder):
    folder = Path(folder)
    for name in ('sealed/cle.json', 'mesures.json'):
        if sha256(folder / name) != seal_of(folder, name):
            raise SystemExit(f'{name} differs from its seal: the study cannot be opened')
    for s in SCRIPTS:
        if sha256(ROOT / s) != seal_of(folder, s):
            print(f'WARNING: {s} differs from the seal')
    k = json.loads((folder / 'sealed' / 'cle.json').read_text(encoding='utf-8'))
    key, cfg = k['cle'], k['reglages']
    m = json.loads((folder / 'mesures.json').read_text(encoding='utf-8'))
    crashed = sorted(c for c in key if c not in m)
    meta, _ = data()
    sel = lambda test, arm=None: [c for c in key if c in m and key[c]['test'] == test and (arm is None or key[c]['bras'] == arm)]
    one, three = sel('H1', 'une_voie'), sel('H1', 'trois_voies')
    a, b = sum(m[c]['voyage'] for c in three), sum(m[c]['voyage'] for c in one)
    p1 = fisher_greater(a, len(three), b, len(one))
    ril, ril1 = sel('H2'), sel('H2b')
    r_ok = sum(m[c]['voyage'] for c in ril)
    near = {nm: sel('H3', nm) for nm in sorted(meta['voisins'])}
    res = dict(
        H1=dict(trois_voies=f'{a}/{len(three)}', une_voie=f'{b}/{len(one)}', p=p1),
        H2=dict(voyagent=f'{r_ok}/{len(ril)}', seuil=cfg['ril_need'],
                distance_mediane=float(np.median([m[c]['distance'] for c in ril])) if ril else None),
        H2b_secondaire=dict(voyagent=f'{sum(m[c]["voyage"] for c in ril1)}/{len(ril1)}',
                            distance_mediane=float(np.median([m[c]['distance'] for c in ril1])) if ril1 else None),
        H3={nm: dict(voyagent=f'{sum(m[c]["voyage"] for c in cs)}/{len(cs)}', seuil=cfg['near_need'],
                     distance_mediane=float(np.median([m[c]['distance'] for c in cs])) if cs else None)
            for nm, cs in near.items()},
        voies_vides_max=max([m[c]['voies_vides'] for c in key if c in m and key[c]['voies'] == 1] or [0.0]),
        derive_max=max([m[c]['derive'] for c in m] or [0.0]))
    v = dict(
        H1=(f'Yes: travellers are more common with three channels ({a}/{len(three)}) than with one ({b}/{len(one)}).'
            if p1 < .05 else f'No: with three channels {a}/{len(three)}, with one {b}/{len(one)}: not more common, '
            'by the test fixed in advance.'),
        H2=(f'Yes: new bodies of Riliara chlorensis travel ({r_ok}/{len(ril)}).' if r_ok >= cfg['ril_need'] else
            f'No: {r_ok}/{len(ril)} new bodies of Riliara chlorensis travelled, below {cfg["ril_need"]}.'))
    for nm, cs in near.items():
        ok = sum(m[c]['voyage'] for c in cs)
        v[f'H3 {nm}'] = (f'Yes: new one-channel bodies of world {nm} travel in a cube of {cfg["near_n"]} ({ok}/{len(cs)}).'
                         if ok >= cfg['near_need'] else
                         f'No: {ok}/{len(cs)} new bodies of world {nm} travelled, below {cfg["near_need"]}.')
    cat = []
    for c in one + three:
        if m[c]['voyage']:
            r = key[c]
            cat.append(dict(code=c, nom=f'{name_of(r["reglages"])} ({c})', voies=r['voies'],
                            vitesse=round(m[c]['vitesse'], 2), distance=round(m[c]['distance'], 1),
                            rectitude=round(m[c]['rectitude'], 3), cases=m[c]['cases_fin'],
                            graine_boule=r['graine'], reglages=r['reglages']))
    cat.sort(key=lambda e: -e['vitesse'])
    out = dict(resultats=res, verdict=v, catalogue=cat, mondes_plantes=crashed, mondes=len(m))
    write_new(folder / 'resultats.json', json.dumps(out, indent=1, ensure_ascii=False))
    print()
    for h, t in v.items():
        print(f'{h}: {t}')
    print(f"H1 one-sided Fisher p = {p1:.4g}")
    print(f"H2b secondary: Riliara chlorensis rewired to one channel travelled {res['H2b_secondaire']['voyagent']}.")
    print(f'\nCatalogue: {len(cat)} travellers.')
    for e in cat:
        print(f"  {e['nom']:<40} {e['voies']} channel(s)  {e['vitesse']:>6.2f} cells per 1,000 steps  {e['cases']} cells")
    if crashed:
        print('Crashed worlds (removed from their test):', ', '.join(crashed))
    print('\nEverything is in', folder / 'resultats.json')


def tout(folder, cfg=REAL, workers=None):
    plan(folder, cfg); seal(folder); run(folder, cfg, workers); measure(folder); ouvrir(folder)


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'essai':
        tmp = Path(tempfile.mkdtemp(prefix='etude10_essai_')) / 'essai'
        tout(tmp, ESSAI)
        print('Miniature done in', tmp, '(NOT a result: small worlds, few steps, few worlds)')
    else:
        {'plan': plan, 'sceau': seal, 'run': run, 'measure': measure, 'ouvrir': ouvrir, 'tout': tout}[cmd](sys.argv[2])
