"""Open space, computed only around the body (exploratory, 16 Dec 2026).
The sealed engine is used unchanged, in a small box of side B. After every step the box is re-centred on the body by a whole
number of cells (exact on a wrapped grid), and the shift is added to the box's position in an unbounded virtual world.
As long as the body is narrower than B - R (R = kernel reach), it never senses its own image: this is open space.
Matter reaching the outer 2 cells of the box is removed and counted (reported as 'lost').
  python openbox.py CODE B STEPS        box run
  python openbox.py CODE full N STEPS   control: the plain engine in a wrapped cube of side N, same start"""
import json, sys, time
import numpy as np
sys.path.insert(0, '/tmp/kitfull')
import etude10 as E
KEY = json.load(open('/tmp/e10open/res/sealed/cle.json')); CFG = KEY['reglages']

def start(code, n):
    from primordial import univers3d as U
    from primordial.bases import universe
    r = KEY['cle'][code]
    s = U.from_json(dict(r['reglages'], rate=0.)); s['murs'] = [0, 0, 0]
    u = universe(s, n=n)
    A = E.ball(E.synthetic_body(CFG['ball_cells'], CFG['ball_matter'], r['voies']), 32, np.random.default_rng(r['graine']))
    c = np.round(E.circ_com(A.sum(0))).astype(int)
    A = np.roll(A, tuple(16 - c), axis=(1, 2, 3))                      # ball in the middle of its 32-cube
    big = np.zeros((A.shape[0], n, n, n)); o = (n - 32) // 2
    big[:, o:o + 32, o:o + 32, o:o + 32] = A
    u.A[:] = big; u.G[:] = 0
    return u, float(s['R'])

def extent(a, thr):
    m = a > thr
    return max(int(m.any(axis=tuple(i for i in range(3) if i != ax)).sum()) for ax in range(3))

def run_box(code, B, steps, medium=None):
    u, R = start(code, B);
    med = np.zeros(3) if medium is None else np.array(medium, float)
    if medium is not None: u.A[:] += med[:, None, None, None]
    bath = 0.; mid = B // 2; off = np.zeros(3, int); lost = 0.; t0 = time.time()
    m0 = float(u.A.sum()); path = []; ext = 0; proj = []; poff = []; vox_i = []; vox_v = []; vox_n = []
    shell = np.ones((B, B, B), bool); shell[2:-2, 2:-2, 2:-2] = False
    for t in range(steps + 1):
        tot = u.A.sum(0)
        c = E.circ_com(tot) % B; sh = np.round(mid - c).astype(int)
        if sh.any():
            u.A[:] = np.roll(u.A, tuple(sh), axis=(1, 2, 3)); u.G[:] = np.roll(u.G, tuple(sh), axis=(0, 1, 2)); off -= sh
            c = c + sh
        out = float(u.A[:, shell].sum()) - float(med.sum()) * int(shell.sum())
        lost += out; u.A[:, shell] = med[:, None]
        path.append((off + c - mid).tolist())
        if t % 100 == 0: ext = max(ext, extent(u.A.sum(0), 1e-2 * float(u.A.sum(0).max())))
        if t % 20 == 0:
            T = u.A.sum(0); keep = T > 2e-3 * T.max(); ii = np.argwhere(keep).astype(np.int16)
            vox_i.append(ii); vox_v.append(u.A[:, keep].T.astype(np.float16)); vox_n.append(len(ii))
            proj.append(np.stack([u.A.sum(3), u.A.sum(2)]).astype(np.float32)); poff.append(off.copy())
        if t < steps: u.step()
    secs = time.time() - t0; tag = '' if medium is None else 'm'
    np.save(f'box_{code}_{B}{tag}.npy', np.array(path)); np.savez_compressed(f'proj_{code}_{B}{tag}.npz', proj=np.array(proj), off=np.array(poff), mid=mid)
    np.savez_compressed(f'vox_{code}_{B}{tag}.npz', idx=np.concatenate(vox_i), val=np.concatenate(vox_v), n=np.array(vox_n), off=np.array(poff), mid=mid)
    P = np.array(path); net = P[-1] - P[200]; seg = np.linalg.norm(np.diff(P[200::20], axis=0), axis=1).sum()
    return dict(code=code, mode=f'box{B}' + ('' if medium is None else 'm'), medium=None if medium is None else list(medium), steps=steps, distance=float(np.linalg.norm(net)), rectitude=float(np.linalg.norm(net) / seg), secs=round(secs), ms_per_step=round(1000 * secs / steps, 1), R=R, widest=ext,
                clearance=B - ext - R, lost=lost / m0, mass_change=float(u.A.sum()) / m0 - 1 + lost / m0)

def run_full(code, N, steps):
    u, R = start(code, N); t0 = time.time(); pos = np.zeros(3); prev = E.circ_com(u.A.sum(0)); path = [pos.copy()]
    for t in range(steps):
        u.step(); c = E.circ_com(u.A.sum(0)); pos = pos + ((c - prev + N / 2) % N - N / 2); prev = c; path.append(pos.copy())
    secs = time.time() - t0; np.save(f'full_{code}_{N}.npy', np.array(path))
    return dict(code=code, mode=f'full{N}', steps=steps, secs=round(secs), ms_per_step=round(1000 * secs / steps, 1))

if __name__ == '__main__':
    code = sys.argv[1]
    r = run_full(code, int(sys.argv[3]), int(sys.argv[4])) if sys.argv[2] == 'full' else run_box(code, int(sys.argv[2]), int(sys.argv[3]), [float(x) for x in sys.argv[4:7]] if len(sys.argv) > 4 else None)
    open('openbox.jsonl', 'a').write(json.dumps(r) + '\n'); print(r, flush=True)
