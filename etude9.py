"""Study 9: bodies that move on their own in 3D, and two behaviours seen in the pre-study. Sealed and blind.

Put this file, etude9_donnees.npz and PROTOCOLE_RECHERCHE_9.md in the kit's folder (next to verifier.py).
The kit's engine is used unchanged.

  python etude9.py plan    FOLDER   draw the seeds and the codes, write the sealed key
  python etude9.py sceau   FOLDER   SCEAU.txt: SHA-256 of the protocol, this script, the data, the engine and the key
  python etude9.py run     FOLDER   every world not yet done; resumes after a stop
  python etude9.py measure FOLDER   the measures from runs/ only, frozen, their SHA-256 noted
  python etude9.py ouvrir  FOLDER   check both seals, open the key, the tests, the verdict
  python etude9.py tout    FOLDER   all of it in order
  python etude9.py essai            a miniature (small worlds, few steps, few worlds) in a temporary folder

The questions, measures and thresholds are in PROTOCOLE_RECHERCHE_9.md, sealed with this script.
No SciPy: every test below is written out in NumPy and the standard library.
"""
import hashlib
import itertools
import json
import math
import secrets
import sys
import tempfile
import time
import traceback
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

MASTER_SEED = 20261213
EARLIER = {1, 2, 3, 5, 7, 11, 23}                     # seeds used in the pre-study (plus the worlds' own seeds, added in plan)

# The settings of the study (PROTOCOLE_RECHERCHE_9.md). `essai` shrinks them; the real study never does.
REAL = dict(
    n_move=40, settle=200, end=1700, look=20,         # movement worlds: cube of 40, no walls, mutations off
    travel=8.0, straight=0.5, min_piece=50,           # "travels": at least 8 cells, straightness 0.5, a piece of 50 cells
    balls=20, controls=5, control_balls=10,           # H1, H2: 20 planted bodies of the species; 5 other rules x 10
    originals=20, noise=0.02,                         # secondary: the pre-study body itself, 20 times, 2 % noise
    pulse_seeds=10, pulse_steps=1200, pulse_every=5,  # H3
    dip=40.0, dips_needed=3, seeds_needed=7,
    evo_worlds=8, evo_steps=5000, evo_n=None, same_way=5,  # H4 (evo_n None: the size of the original world, 32)
)
ESSAI = dict(REAL, n_move=24, settle=20, end=140, balls=3, controls=2, control_balls=2, originals=2,
             pulse_seeds=2, pulse_steps=60, evo_worlds=2, evo_steps=200, evo_n=16)

DATA = 'etude9_donnees.npz'
SCRIPTS = ('PROTOCOLE_RECHERCHE_9.md', 'etude9.py', DATA, 'preparer_etude9.py',
           'primordial/univers3d.py', 'primordial/vite.py', 'primordial/corps.py', 'primordial/bases.py')


# ---------------------------------------------------------------- files and seals
def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_new(path, text):
    """Create, never overwrite."""
    with open(path, 'x', encoding='utf-8') as f:
        f.write(text)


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


# ---------------------------------------------------------------- plan
def plan(folder, cfg=REAL):
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=False)
    meta, _ = data()
    rng = np.random.default_rng(MASTER_SEED)
    old = set(EARLIER) | {int(meta[h]['physique']['seed']) for h in ('H1', 'H2', 'H3')} | {int(meta['H4']['reglages']['seed'])}
    used = set()

    def seed():
        g = int(rng.integers(1, 2 ** 31))
        while g in old or g in used:
            g = int(rng.integers(1, 2 ** 31))
        used.add(g)
        return g

    runs, chosen = [], {}
    for h in ('H1', 'H2'):
        m = meta[h]
        pool = [g for g in m['temoins_possibles'] if g != m['parent']]
        k = min(cfg['controls'], len(m['temoins_possibles']))
        pick = list(rng.choice(pool, size=k - (m['parent'] is not None), replace=False))
        if m['parent'] is not None:
            pick = [m['parent']] + pick
        chosen[h] = [int(g) for g in pick]
        runs += [dict(genre='deplacement', test=h, regle=m['regle'], role='espece', depart='boule', graine=seed())
                 for _ in range(cfg['balls'])]
        runs += [dict(genre='deplacement', test=h, regle=int(g), role='temoin', depart='boule', graine=seed())
                 for g in chosen[h] for _ in range(cfg['control_balls'])]
        runs += [dict(genre='deplacement', test=h, regle=m['regle'], role='original', depart='corps', graine=seed())
                 for _ in range(cfg['originals'])]
    runs += [dict(genre='acoups', test='H3', bras=b, graine=seed()) for b in ('sans_verts', 'tous') for _ in range(cfg['pulse_seeds'])]
    runs += [dict(genre='evolution', test='H4', graine=seed()) for _ in range(cfg['evo_worlds'])]
    codes = [f'Z{i:03d}' for i in np.random.default_rng(secrets.randbits(128)).permutation(len(runs))]  # secret: the key cannot be rebuilt
    key = dict(sorted(zip(codes, runs)))
    text = json.dumps(dict(format='etude9-cle/1', reglages=cfg, temoins=chosen, cle=key), indent=1)
    (folder / 'sealed').mkdir()
    write_new(folder / 'sealed' / 'cle.json', text)
    write_new(folder / 'codes.txt', '\n'.join(key) + '\n')
    print(f'Plan: {len(key)} worlds. Key fingerprint: {hashlib.sha256(text.encode()).hexdigest()}', flush=True)


def seal(folder):
    folder = Path(folder)
    lines = [f'{sha256(ROOT / s)}  {s}' for s in SCRIPTS] + [f'{sha256(folder / "sealed" / "cle.json")}  sealed/cle.json']
    write_new(folder / 'SCEAU.txt', f'Study 9, sealed on {time.strftime("%Y-%m-%d %H:%M:%S")}, before the first world.\n'
              + '\n'.join(lines) + '\n')
    print('Seal written:', folder / 'SCEAU.txt', flush=True)


# ---------------------------------------------------------------- worlds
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


def original(body, n, rng, noise):
    """The pre-study body, in one of the 48 orientations of the cube, with multiplicative noise, matter kept per channel."""
    b = np.transpose(body, (0, *(1 + rng.permutation(3))))
    for ax in range(3):
        if rng.random() < .5:
            b = np.flip(b, axis=1 + ax)
    b = np.clip(b * (1 + noise * rng.standard_normal(b.shape)), 0, None)
    b = b * (body.sum(axis=(1, 2, 3)) / np.maximum(b.sum(axis=(1, 2, 3)), 1e-12))[:, None, None, None]
    a = np.zeros((b.shape[0], n, n, n))
    box = tuple(slice((n - k) // 2, (n - k) // 2 + k) for k in b.shape[1:])
    a[(slice(None),) + box] = b
    return a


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


def run_one(r, meta, z, cfg):
    from primordial import univers3d as U, corps
    from primordial.bases import universe
    rng = np.random.default_rng(r['graine'])
    if r['genre'] == 'deplacement':
        h, m, g = r['test'], meta[r['test']], r['regle']
        s = U.from_json(dict(m['physique'], P=[z[h + '_P'][g].tolist()], Q=[z[h + '_Q'][g].tolist()], rate=0., seed=r['graine']))
        s['murs'] = [0, 0, 0]
        u = universe(s, n=cfg['n_move'])
        body = z[h + '_corps']
        u.A[:] = ball(body, u.n, rng) if r['depart'] == 'boule' else original(body, u.n, rng, cfg['noise'])
        u.G[:] = 0
        m0 = u.A.sum()
        rows, lost = track(u, cfg, corps)
        return dict(genre=np.array('deplacement'), lignes=rows, perdu=np.bool_(lost), derive=np.float64(abs(u.A.sum() / m0 - 1)))
    if r['genre'] == 'acoups':
        m = meta['H3']
        s = U.from_json(dict(m['physique'], P=z['H3_P'].tolist(), Q=z['H3_Q'].tolist(), rate=0., seed=r['graine']))
        u = universe(s, n=z['H3_A'].shape[1])
        A, G = z['H3_A'].copy(), z['H3_G'].astype(np.int32)
        if r['bras'] == 'sans_verts':
            A[:, np.isin(G, m['autres_verts'])] = 0
        u.A[:] = A; u.G[:] = G; u.parent = z['H3_parent'].copy()
        ch = []
        for t in range(cfg['pulse_steps'] + 1):
            if t % cfg['pulse_every'] == 0:
                ch.append(float(u.A.sum(0)[u.G == m['chlorella']].sum()))
            if t < cfg['pulse_steps']:
                u.step()
        return dict(genre=np.array('acoups'), chlorella=np.array(ch))
    m = meta['H4']
    s = U.from_json(dict(m['reglages'], seed=r['graine']))
    u = universe(s, n=cfg['evo_n'] or m['cote'])
    founders = len(u.P)
    for _ in range(cfg['evo_steps']):
        u.step()
    return dict(genre=np.array('evolution'), P=np.asarray(u.P), Q=np.asarray(u.Q), parent=np.asarray(u.parent),
                parts=np.asarray(u.shares(), float), fondatrices=np.int64(founders), sigma=np.float64(u.mut_sigma))


def run(folder, cfg=None):
    folder = Path(folder)
    if not (folder / 'SCEAU.txt').exists():
        raise SystemExit('No SCEAU.txt: seal the study before the first world (sceau).')
    k = json.loads((folder / 'sealed' / 'cle.json').read_text(encoding='utf-8'))
    key, cfg = k['cle'], cfg or k['reglages']
    meta, z = data()
    for i, code in enumerate(key):
        out = folder / 'runs' / code
        if (out / 'serie.npz').exists() or (folder / 'sealed' / f'{code}_plante.txt').exists():
            continue
        t0 = time.time()
        try:
            res = run_one(key[code], meta, z, cfg)
        except Exception:
            write_new(folder / 'sealed' / f'{code}_plante.txt', traceback.format_exc())
            print(f'World {i + 1} of {len(key)} crashed (details in sealed/). Going on.', flush=True)
            continue
        out.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(out / 'serie.part.npz', **res)
        (out / 'serie.part.npz').replace(out / 'serie.npz')
        print(f'World {i + 1} of {len(key)}  {time.time() - t0:.0f} s', flush=True)


# ---------------------------------------------------------------- measures (from one run alone, never the key)
def dips(x, prominence):
    """Number of dips at least `prominence` deep: minima of x, each measured against the lower of the two highest
    points reached on either side before x goes lower than the dip again (the usual topographic prominence)."""
    y = -np.asarray(x, float)
    count = 0
    for i in range(1, len(y) - 1):
        if not (y[i] > y[i - 1] and y[i] >= y[i + 1]):
            continue
        j = i - 1
        left = y[i]
        while j >= 0 and y[j] <= y[i]:
            left = min(left, y[j]); j -= 1
        j = i + 1
        right = y[i]
        while j < len(y) and y[j] <= y[i]:
            right = min(right, y[j]); j += 1
        if y[i] - max(left, right) >= prominence:
            count += 1
    return count


def measures_of(zr, cfg):
    g = str(zr['genre'])
    if g == 'deplacement':
        rows, lost = zr['lignes'], bool(zr['perdu'])
        p = rows[:, 1:4]
        net = float(np.linalg.norm(p[-1] - p[0])) if len(p) else 0.0
        path = float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum()) if len(p) > 1 else 0.0
        straight = net / path if path > 0 else 0.0
        cells = int(rows[-1, 4]) if len(rows) else 0
        voyage = (not lost) and cells >= cfg['min_piece'] and net >= cfg['travel'] and straight >= cfg['straight']
        return dict(genre=g, distance=net, chemin=path, rectitude=straight, cases_fin=cells, perdu=lost,
                    voyage=bool(voyage), derive=float(zr['derive']))
    if g == 'acoups':
        x = zr['chlorella']
        return dict(genre=g, acoups=dips(x, cfg['dip']), chlorella_min=float(x.min()), chlorella_max=float(x.max()))
    P, Q, parent, parts = zr['P'], zr['Q'], zr['parent'], zr['parts']
    top = int(np.argmax(parts))
    chain = [top]
    while parent[chain[-1]] >= 0:
        chain.append(int(parent[chain[-1]]))
    f, k, sigma = chain[-1], len(chain) - 1, float(zr['sigma'])
    d2 = float(((P[top] - P[f]) ** 2).sum() + ((Q[top] - Q[f]) ** 2).sum())
    df = P.shape[1] * 2 * k
    x = d2 / sigma ** 2
    return dict(genre=g, regle=top, part=float(parts[top]), mutations=k, d2=d2, attendu=float(df * sigma ** 2),
                p=chi2_sf(x, df) if k > 0 else 1.0, plus_loin=bool(k > 0 and x > df), regles_nees=int(len(P) - int(zr['fondatrices'])))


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
    write_new(folder / 'SCEAU_MESURES.txt', f'Study 9, measures frozen on {time.strftime("%Y-%m-%d %H:%M:%S")}, '
              f'before opening the key.\n{sha256(folder / "mesures.json")}  mesures.json\n')
    print(f'Measures of {len(m)} worlds frozen ({len(crashed)} crashed). Fingerprint: {sha256(folder / "mesures.json")}', flush=True)


# ---------------------------------------------------------------- tests (written out, no SciPy)
def fisher_greater(a, n1, b, n2):
    """One-sided Fisher exact test: the chance of a or more successes in group 1, given the totals."""
    tot, k = n1 + n2, a + b
    den = math.comb(tot, k)
    return float(sum(math.comb(n1, i) * math.comb(n2, k - i) for i in range(a, min(n1, k) + 1)) / den)


def permutation_greater(x, y):
    """One-sided exact permutation test on the difference of means (every split of the pooled values)."""
    x, y = list(map(float, x)), list(map(float, y))
    pool, n = np.array(x + y), len(x)
    obs = np.mean(x) - np.mean(y)
    tot, hits, s = pool.sum(), 0, 0
    for idx in itertools.combinations(range(len(pool)), n):
        sx = pool[list(idx)].sum()
        d = sx / n - (tot - sx) / (len(pool) - n)
        hits += d >= obs - 1e-12
        s += 1
    return hits / s


def chi2_sf(x, df):
    """Survival function of the chi-square law: the regularised upper incomplete gamma Q(df/2, x/2)."""
    a, x = df / 2, x / 2
    if x <= 0:
        return 1.0
    if x < a + 1:                                   # series for P, then Q = 1 - P
        term = s = 1 / a
        ap = a
        for _ in range(10000):
            ap += 1; term *= x / ap; s += term
            if abs(term) < abs(s) * 1e-15:
                break
        return max(0.0, 1 - s * math.exp(-x + a * math.log(x) - math.lgamma(a)))
    b, c, d = x + 1 - a, 1 / 1e-300, 1 / (x + 1 - a)  # continued fraction for Q (Lentz)
    h = d
    for i in range(1, 10000):
        an = -i * (i - a); b += 2
        d = an * d + b; d = 1 / (d if abs(d) > 1e-300 else 1e-300)
        c = b + an / c; c = c if abs(c) > 1e-300 else 1e-300
        h *= d * c
        if abs(d * c - 1) < 1e-15:
            break
    return h * math.exp(-x + a * math.log(x) - math.lgamma(a))


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    out, running = [0.0] * len(ps), 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(ps) - rank) * ps[i]))
        out[i] = running
    return out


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
    meta, _ = data()
    crashed = sorted(c for c in key if c not in m)
    res, ps = {}, {}
    for h in ('H1', 'H2'):
        runs = [(key[c], m[c]) for c in key if c in m and key[c]['test'] == h]
        sp = [x for r, x in runs if r['role'] == 'espece']
        ct = [x for r, x in runs if r['role'] == 'temoin']
        og = [x for r, x in runs if r['role'] == 'original']
        a, b = sum(x['voyage'] for x in sp), sum(x['voyage'] for x in ct)
        ps[h] = fisher_greater(a, len(sp), b, len(ct))
        per_rule = {}
        for r, x in runs:
            if r['role'] != 'original':
                per_rule.setdefault(r['regle'], []).append(x)
        o = sum(x['voyage'] for x in og)
        res[h] = dict(espece=meta[h]['espece'], regle=meta[h]['regle'], temoins=k['temoins'][h],
                      voyagent_espece=f'{a}/{len(sp)}', voyagent_temoins=f'{b}/{len(ct)}', p=ps[h],
                      plus_haut=bool(len(sp) and len(ct) and a / len(sp) > b / len(ct)),
                      par_regle={str(g): dict(voyagent=f'{sum(x["voyage"] for x in xs)}/{len(xs)}',
                                              distance_mediane=float(np.median([x['distance'] for x in xs])),
                                              rectitude_mediane=float(np.median([x['rectitude'] for x in xs])))
                                 for g, xs in per_rule.items()},
                      secondaire_corps_de_la_pre_etude=dict(voyagent=f'{o}/{len(og)}',
                                                            p_contre_temoins=fisher_greater(o, len(og), b, len(ct)),
                                                            distance_mediane=float(np.median([x['distance'] for x in og])) if og else None),
                      derive_max=max(x['derive'] for _, x in runs))
    sv = [m[c]['acoups'] for c in key if c in m and key[c]['test'] == 'H3' and key[c]['bras'] == 'sans_verts']
    to = [m[c]['acoups'] for c in key if c in m and key[c]['test'] == 'H3' and key[c]['bras'] == 'tous']
    ps['H3'] = permutation_greater(sv, to)
    enough = sum(v >= cfg['dips_needed'] for v in sv)
    res['H3'] = dict(acoups_sans_verts=sv, acoups_tous=to, graines_avec_assez=f'{enough}/{len(sv)}', p=ps['H3'])
    ev = [m[c] for c in key if c in m and key[c]['test'] == 'H4']
    pw = [max(x['p'], 1e-300) for x in ev]
    stat = -2 * sum(math.log(p) for p in pw)
    ps['H4'] = chi2_sf(stat, 2 * len(pw)) if pw else 1.0
    same = sum(x['plus_loin'] for x in ev)
    res['H4'] = dict(mondes=ev, plus_loin=f'{same}/{len(ev)}', p_combine=ps['H4'], p=ps['H4'])
    for h, p in zip(ps, holm(list(ps.values()))):
        res[h]['p_holm'] = p
    v = {}
    for h in ('H1', 'H2'):
        ok = res[h]['p_holm'] < .05 and res[h]['plus_haut']
        v[h] = (f"Yes: new bodies of {res[h]['espece']} travel on their own more often than bodies of the other rules "
                f"of its world ({res[h]['voyagent_espece']} vs {res[h]['voyagent_temoins']})." if ok else
                f"No: new bodies of {res[h]['espece']} did not travel more often than the other rules' "
                f"({res[h]['voyagent_espece']} vs {res[h]['voyagent_temoins']}), by the thresholds fixed in advance.")
    ok = res['H3']['p_holm'] < .05 and enough >= cfg['seeds_needed']
    v['H3'] = ('Yes: the pulses come back with new seeds, and more than with everyone present.' if ok else
               'No: the pulses did not come back as stated (enough seeds and more than with everyone present).')
    ok = res['H4']['p_holm'] < .05 and same >= cfg['same_way']
    v['H4'] = ('Yes: in new worlds, the most abundant rule is further from its founder than unbiased mutation alone gives.'
               if ok else 'No: chance alone (unbiased mutation) is enough to explain how far the most abundant rules went.')
    out = dict(resultats=res, verdict=v, mondes_plantes=crashed, mondes=len(m))
    write_new(folder / 'resultats.json', json.dumps(out, indent=1, ensure_ascii=False))
    print()
    for h in ('H1', 'H2', 'H3', 'H4'):
        print(f"{h}  p = {res[h]['p']:.4g}, Holm p = {res[h]['p_holm']:.4g}\n    {v[h]}")
    for h in ('H1', 'H2'):
        s = res[h]['secondaire_corps_de_la_pre_etude']
        print(f"{h} secondary: the pre-study body travelled {s['voyagent']} times (p against controls {s['p_contre_temoins']:.4g}).")
    print(f"H3: pulses per seed without the other greens {sv}, with everyone {to}.")
    print(f"H4: further than chance in {same} of {len(ev)} worlds.")
    if crashed:
        print('Crashed worlds (removed from their test):', ', '.join(crashed))
    print('\nEverything is in', folder / 'resultats.json')


def tout(folder, cfg=REAL):
    plan(folder, cfg); seal(folder); run(folder, cfg); measure(folder); ouvrir(folder)


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'essai':
        tmp = Path(tempfile.mkdtemp(prefix='etude9_essai_')) / 'essai'
        tout(tmp, ESSAI)
        print('Miniature done in', tmp, '(NOT a result: small worlds, few steps, few worlds)')
    else:
        {'plan': plan, 'sceau': seal, 'run': run, 'measure': measure, 'ouvrir': ouvrir, 'tout': tout}[cmd](sys.argv[2])
