"""Two Atelier worlds, sealed before they run: one drawn at random, one picked.

    python two_worlds.py plan   KIT FOLDER     draw the random world, write the picked one, write plan.json
    python two_worlds.py seal   KIT FOLDER     SEAL.txt: SHA-256 of the kit release, the engine files, this script, the plan
    python two_worlds.py run    KIT FOLDER     run both worlds (cube of 40, 800 steps), record everything
    python two_worlds.py replay KIT FOLDER     run each world again from the plan and compare with the record

KIT is the folder of the Atelier primordial kit 1.21.0 (unzipped, unchanged). The engine's Fourier transform is
forced to NumPy's, as in Study 6 (SciPy's would change the last digits).
This is a demonstration of the method: two worlds, no question tested. MIT licence.
"""
import hashlib
import json
import platform
import secrets
import sys
import time
from pathlib import Path

import numpy as np

SIZE, STEPS, SAMPLE, LOOK, PICTURE = 40, 800, 10, 20, 100
PICKED = dict(name='picked', world=0, seed=20261209,
              why='Sphères, the first kept world, used in every comparison of December 2026; the seed is the date of the demonstration')
ENGINE = ('primordial/univers3d.py', 'primordial/vite.py', 'primordial/univers.py', 'primordial/flowlenia.py',
          'primordial/kernels.py', 'primordial/corps.py', 'primordial/app/vivant.py', 'primordial/data/univers3d.json',
          'primordial/data/univers3d_divisions.json')


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def engine(kit):
    sys.modules['scipy'] = None                         # force NumPy's Fourier transform, as in Study 6
    sys.path.insert(0, str(Path(kit).resolve()))
    from primordial import univers3d as U, corps
    from primordial.app import vivant
    return U, corps, vivant


def plan(kit, folder):
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=False)
    _, _, vivant = engine(kit)
    names = [n for n, _ in vivant.presets()]
    w = secrets.randbelow(len(names)); s = secrets.randbelow(2 ** 31)          # drawn by the operating system, not chosen
    worlds = [dict(name='random', world=w, seed=s, why='world and seed drawn by Python secrets (operating-system randomness) when the plan was written'),
              dict(PICKED)]
    for x in worlds:
        x['world_name'] = names[x['world']]
    text = json.dumps(dict(format='two-worlds/1', kit='Atelier primordial 1.21.0', size=SIZE, steps=STEPS, sample=SAMPLE,
                           fft='numpy', crispr=None, worlds=worlds, written=time.strftime('%Y-%m-%d %H:%M:%S %Z')), indent=1, ensure_ascii=False)
    (folder / 'plan.json').open('x', encoding='utf-8').write(text)
    print(text)


def seal(kit, folder, release_zip=None):
    folder = Path(folder); kit = Path(kit)
    lines = []
    if release_zip:
        lines.append(f'{sha256(release_zip)}  {Path(release_zip).name}  (the kit release as downloaded)')
    lines += [f'{sha256(kit / f)}  {f}' for f in ENGINE]
    lines += [f'{sha256(Path(__file__).resolve())}  two_worlds.py', f'{sha256(folder / "plan.json")}  plan.json']
    env = f'Python {sys.version.split()[0]}, NumPy {np.__version__}, Fourier transform: NumPy, {platform.platform()}'
    (folder / 'SEAL.txt').open('x', encoding='utf-8').write(
        f'Two worlds, sealed on {time.strftime("%Y-%m-%d %H:%M:%S %Z")}, before either world ran.\n{env}\n' + '\n'.join(lines) + '\n')
    print((folder / 'SEAL.txt').read_text(encoding='utf-8'))


def state_sha(u):
    return hashlib.sha256(np.ascontiguousarray(u.A).tobytes() + np.ascontiguousarray(u.G).tobytes()).hexdigest()


def play(U, corps, settings, steps, pictures=True):
    u = U.Universe(settings, n=SIZE)
    b = corps.Bodies(every=LOOK)
    m0 = u.total()
    rec = dict(ticks=[], total=[], contrast=[], shares=[], known=[], bodies=[], divisions=[], fusions=[])
    pics, shas = {}, {}
    for t in range(steps + 1):
        if t % SAMPLE == 0:
            T = u.A.sum(axis=0)
            rec['ticks'].append(t); rec['total'].append(u.total()); rec['contrast'].append(float(T.std() / T.mean()))
            rec['shares'].append(np.asarray(u.shares(), float).copy()); rec['known'].append(len(u.P))
        if t % LOOK == 0:
            b.look(u)
            rec['bodies'].append(b.count); rec['divisions'].append(b.divisions); rec['fusions'].append(b.fusions)
        if t in (0, 100, steps):
            shas[t] = state_sha(u)
        if pictures and t % PICTURE == 0:
            pics[t] = u.A.sum(axis=0).sum(axis=2).astype(np.float32)               # seen from above
        if t < steps:
            u.step()
    S = np.zeros((len(rec['shares']), max(len(x) for x in rec['shares'])))
    for i, x in enumerate(rec['shares']):
        S[i, :len(x)] = x
    out = {k: np.array(v) for k, v in rec.items() if k != 'shares'}
    out.update(shares=S, A_final=u.A.astype(np.float64), G_final=u.G, P_final=np.asarray(u.P), Q_final=np.asarray(u.Q),
               parent_final=np.asarray(u.parent), drift=np.float64(abs(u.total() / m0 - 1)))
    for t, p in pics.items():
        out[f'above_{t:04d}'] = p
    return out, shas, b


def run(kit, folder):
    folder = Path(folder)
    if not (folder / 'SEAL.txt').exists():
        raise SystemExit('Seal before running.')
    U, corps, vivant = engine(kit)
    p = json.loads((folder / 'plan.json').read_text(encoding='utf-8'))
    presets = vivant.presets()
    log = []
    (folder / 'data').mkdir(exist_ok=True)
    for w in p['worlds']:
        t0 = time.time(); start = time.strftime('%Y-%m-%d %H:%M:%S %Z')
        rec, shas, b = play(U, corps, dict(presets[w['world']][1], seed=w['seed'], crispr=None), STEPS)
        np.savez_compressed(folder / 'data' / f"world_{w['name']}.npz", **rec)
        sh = rec['shares'][-1]; q = sh[sh > 0]
        log.append(dict(name=w['name'], world=w['world_name'], seed=w['seed'], started=start, seconds=round(time.time() - t0, 1),
                        state_sha256=shas, drift=float(rec['drift']), rules_known=int(rec['known'][-1]),
                        rules_effective_final=float(np.exp(-(q * np.log(q)).sum())), bodies_final=int(rec['bodies'][-1]),
                        divisions=int(rec['divisions'][-1]), fusions=int(rec['fusions'][-1])))
        print(json.dumps(log[-1], indent=1, ensure_ascii=False), flush=True)
    (folder / 'run_log.json').open('x', encoding='utf-8').write(json.dumps(log, indent=1, ensure_ascii=False))


def replay(kit, folder, steps=100):
    """Run each world again for `steps` steps and compare the state fingerprint with the record."""
    steps = min(steps, STEPS)
    U, corps, vivant = engine(kit)
    folder = Path(folder)
    p = json.loads((folder / 'plan.json').read_text(encoding='utf-8'))
    log = {x['name']: x for x in json.loads((folder / 'run_log.json').read_text(encoding='utf-8'))}
    presets = vivant.presets()
    for w in p['worlds']:
        _, shas, _ = play(U, corps, dict(presets[w['world']][1], seed=w['seed'], crispr=None), steps, pictures=False)
        for t in (0, steps):
            want = log[w['name']]['state_sha256'][str(t)]
            print(f"{w['name']:7s} step {t:4d}: {'same state' if shas[t] == want else 'DIFFERENT (last digits can differ on another processor or library)'}")


if __name__ == '__main__':
    cmd, kit, folder = sys.argv[1], sys.argv[2], sys.argv[3]
    if cmd == 'seal':
        seal(kit, folder, sys.argv[4] if len(sys.argv) > 4 else None)
    else:
        {'plan': plan, 'run': run, 'replay': replay}[cmd](kit, folder)
