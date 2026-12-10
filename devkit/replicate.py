"""Before comparing models, check that each one does what its authors published.

    python replicate.py
    python replicate.py --kit PATH_TO_THE_ATELIER_KIT      (adds the Atelier's own check: a few minutes)

Each test takes one published claim about one model and checks it on the version in compare.py.
A model that has no test yet is listed as such: it should not be trusted in a comparison until it has one.

To add a test for your model: write a function that returns (passed, what was measured), and add it to TESTS
with the paper it comes from.
"""
import argparse
import subprocess
import sys

import numpy as np

import compare as C

# Orbium, the best-known Lenia glider (Chan 2019). R=13, T=10, mu=0.15, sigma=0.015, Gaussian kernel (0.5, 0.15).
# Cells checked row by row (rows 1, 7, 11, 20) against an independent open implementation, CAX (Faldor et al.).
ORBIUM = np.array([
 [0,0,0,0,0,0,0.1,0.14,0.1,0,0,0.03,0.03,0,0,0.3,0,0,0,0],
 [0,0,0,0,0,0.08,0.24,0.3,0.3,0.18,0.14,0.15,0.16,0.15,0.09,0.2,0,0,0,0],
 [0,0,0,0,0,0.15,0.34,0.44,0.46,0.38,0.18,0.14,0.11,0.13,0.19,0.18,0.45,0,0,0],
 [0,0,0,0,0.06,0.13,0.39,0.5,0.5,0.37,0.06,0,0,0,0.02,0.16,0.68,0,0,0],
 [0,0,0,0.11,0.17,0.17,0.33,0.4,0.38,0.28,0.14,0,0,0,0,0,0.18,0.42,0,0],
 [0,0,0.09,0.18,0.13,0.06,0.08,0.26,0.32,0.32,0.27,0,0,0,0,0,0,0.82,0,0],
 [0.27,0,0.16,0.12,0,0,0,0.25,0.38,0.44,0.45,0.34,0,0,0,0,0,0.22,0.17,0],
 [0,0.07,0.2,0.02,0,0,0,0.31,0.48,0.57,0.6,0.57,0,0,0,0,0,0,0.49,0],
 [0,0.59,0.19,0,0,0,0,0.2,0.57,0.69,0.76,0.76,0.49,0,0,0,0,0,0.36,0],
 [0,0.58,0.19,0,0,0,0,0,0.67,0.83,0.9,0.92,0.87,0.12,0,0,0,0,0.22,0.07],
 [0,0,0.46,0,0,0,0,0,0.7,0.93,1,1,1,0.61,0,0,0,0,0.18,0.11],
 [0,0,0.82,0,0,0,0,0,0.47,1,1,0.98,1,0.96,0.27,0,0,0,0.19,0.1],
 [0,0,0.46,0,0,0,0,0,0.25,1,1,0.84,0.92,0.97,0.54,0.14,0.04,0.1,0.21,0.05],
 [0,0,0,0.4,0,0,0,0,0.09,0.8,1,0.82,0.8,0.85,0.63,0.31,0.18,0.19,0.2,0.01],
 [0,0,0,0.36,0.1,0,0,0,0.05,0.54,0.86,0.79,0.74,0.72,0.6,0.39,0.28,0.24,0.13,0],
 [0,0,0,0.01,0.3,0.07,0,0,0.08,0.36,0.64,0.7,0.64,0.6,0.51,0.39,0.29,0.19,0.04,0],
 [0,0,0,0,0.1,0.24,0.14,0.1,0.15,0.29,0.45,0.53,0.52,0.46,0.4,0.31,0.21,0.08,0,0],
 [0,0,0,0,0,0.08,0.21,0.21,0.22,0.29,0.36,0.39,0.37,0.33,0.26,0.18,0.09,0,0,0],
 [0,0,0,0,0,0,0.03,0.13,0.19,0.22,0.24,0.24,0.23,0.18,0.13,0.05,0,0,0,0],
 [0,0,0,0,0,0,0,0,0.02,0.06,0.08,0.09,0.07,0.05,0.01,0,0,0,0,0]])


def lenia_orbium(size=64, steps=600):
    """Claim (Chan 2019): Orbium is a glider. It keeps its shape and travels in a straight line at a constant speed."""
    a = np.zeros((size, size)); a[10:30, 10:30] = ORBIUM
    m = C.Lenia(a, ring=dict(radius=13, peak=0.5, width=0.15), likes=dict(mu=0.15, sigma=0.015), dt=0.1)
    mass, where, total, before = [], [], np.zeros(2), None
    for t in range(steps + 1):
        if t % 10 == 0:
            c = C.centre(m.field()) if m.field().sum() > 0 else None
            if c is None:
                return False, f'the pattern died before step {t}'
            if before is not None:
                total = total + ((c - before + size / 2) % size - size / 2)      # unwrap: the world wraps around
            before = c
            mass.append(m.field().sum()); where.append(total.copy())
        m.step()
    mass, where = np.array(mass[10:]), np.array(where[10:])                       # leave out the first 100 steps (settling)
    hops = np.sqrt((np.diff(where, axis=0) ** 2).sum(axis=1)) / 10               # speed, in cells per step
    n, biggest = C.bodies(m.field())                                             # Orbium has a thin tail: count the matter, not the pieces
    path = np.sqrt(((where[-1] - where[0]) ** 2).sum()) / (hops.sum() * 10 + 1e-12)   # 1 = perfectly straight
    ok = biggest > 0.9 and mass.std() / mass.mean() < 0.05 and hops.std() / hops.mean() < 0.05 and path > 0.98 and hops.mean() > 0.05
    return ok, (f'{100 * biggest:.0f} % of the matter in one body ({n} pieces); mass steady to {100 * mass.std() / mass.mean():.2f} %; speed {hops.mean():.4f} cells per step, '
                f'steady to {100 * hops.std() / hops.mean():.2f} %; path straight to {100 * path:.2f} %; travelled {np.sqrt((where[-1] ** 2).sum()):.0f} cells')


def conserved(cls, shape, steps=200, **kw):
    a = C.first_world(shape, 1)
    m = cls(a, **kw); m0 = m.field().sum()
    for _ in range(steps):
        m.step()
    return abs(m.field().sum() / m0 - 1), float(m.field().min())


def flow_conserves():
    """Claim (Plantec et al. 2023): Flow-Lenia conserves the total mass exactly, and matter never goes negative."""
    out = [conserved(C.Flow, s) for s in ((256,), (64, 64), (16, 16, 16))]
    return all(d < 1e-10 and lo >= 0 for d, lo in out), 'mass kept to ' + ', '.join(f'{d:.0e}' for d, _ in out) + ' in 1D, 2D, 3D; never negative'


def mace_conserves():
    """Claim (Papadopoulos & Guichard 2025): the shares a cell sends add up to one, so mass is conserved exactly."""
    out = [conserved(C.MaCE, s) for s in ((256,), (64, 64), (16, 16, 16))]
    return all(d < 1e-10 and lo >= 0 for d, lo in out), 'mass kept to ' + ', '.join(f'{d:.0e}' for d, _ in out) + ' in 1D, 2D, 3D; never negative'


def mace_beta_zero():
    """Claim (Papadopoulos & Guichard 2025): with beta = 0 the rule is pure diffusion. One cell of matter then spreads
    like a plain average over the neighbours: its spread grows by exactly 2/3 per axis at every step."""
    n, steps = 65, 20
    a = np.zeros((n, n)); a[n // 2, n // 2] = 1.0
    m = C.MaCE(a, beta=0.0)
    for _ in range(steps):
        m.step()
    x = np.arange(n) - n // 2
    var = float((m.field().sum(axis=1) * x ** 2).sum())
    return abs(var - steps * 2 / 3) < 1e-9, f'spread after {steps} steps: {var:.6f}, expected {steps * 2 / 3:.6f}'


def asymptotic_converges():
    """Claim (Kojima & Ikegami 2023, after Kawaguchi et al. 2021): asymptotic Lenia is described by a differential
    equation, and unlike the original Lenia its result does not depend on the time step. So halving the time step
    must halve the error (a first-order method converging), while classic Lenia does not settle."""
    start = C.first_world((64, 64), 1)

    def run(cls, dt, T=2.0):                                                    # long enough for Lenia's cut-off at 0 and 1 to act
        m = cls(start, dt=dt)
        for _ in range(int(round(T / dt))):
            m.step()
        return m.field()

    def ratios(cls):
        a = [run(cls, dt) for dt in (0.1, 0.05, 0.025, 0.0125)]
        e = [np.abs(a[i] - a[i + 1]).max() for i in range(3)]
        return e, e[0] / e[1], e[1] / e[2]
    ea, r1, r2 = ratios(C.Asymptotic)
    el, l1, l2 = ratios(C.Lenia)
    ok = 1.7 < r1 < 2.3 and 1.7 < r2 < 2.3                                       # the claim is about asymptotic Lenia; Lenia is shown for information
    return ok, (f'halving the step divides the error by {r1:.2f}, then {r2:.2f} (2 expected); '
                f'for information, classic Lenia: {l1:.2f}, then {l2:.2f}, error left {el[-1]:.3f} against {ea[-1]:.3f}')


def atelier_fingerprint(kit):
    """Claim (the kit, 1.21.0): Study 6 in miniature gives the same fingerprint as when the kit was made."""
    r = subprocess.run([sys.executable, '-m', 'primordial', 'essai'], cwd=kit, capture_output=True, text=True)
    line = [x for x in r.stdout.splitlines() if 'fingerprint' in x.lower()]
    return 'Same fingerprint' in r.stdout, (line[-1] if line else 'no answer from the kit: ' + r.stderr[-200:])


TESTS = [
    ('lenia', 'Orbium travels (Chan 2019)', lenia_orbium),
    ('asymptotic', 'follows a differential equation, step-size independent (Kojima & Ikegami 2023)', asymptotic_converges),
    ('flow', 'mass conserved (Plantec et al. 2023)', flow_conserves),
    ('mace', 'mass conserved (Papadopoulos & Guichard 2025)', mace_conserves),
    ('mace', 'beta = 0 is pure diffusion (same paper)', mace_beta_zero),
]
MISSING = {
    'asymptotic': 'only the equation is tested: the published glider (Davis 2024) needs its starting pattern, not printed in the paper',
    'flow': 'only conservation is tested: the paper publishes no fixed creature with its settings to reproduce',
    'mace': 'two properties are tested: its solitons come from randomly drawn settings, with no fixed one printed',
}

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--kit', help='folder of the Atelier primordial kit, to run its own check (a few minutes)')
    g = p.parse_args()
    tests = list(TESTS)
    if g.kit:
        tests.append(('atelier', 'Study 6 in miniature, same fingerprint (kit 1.21.0)', lambda: atelier_fingerprint(g.kit)))
    passed = failed = 0
    for model, claim, fn in tests:
        if fn is None:
            print(f'[ NO TEST ] {model:11s} {MISSING[model]}')
            continue
        ok, what = fn()
        passed += ok; failed += not ok
        print(f"[{'  PASS   ' if ok else '  FAIL   '}] {model:11s} {claim}\n            {what}")
    for model in ('asymptotic', 'flow', 'mace'):
        print(f'[  NOTE   ] {model:11s} {MISSING[model]}')
    if not g.kit:
        print('[ NO TEST ] atelier     give --kit to run its own check')
    print(f'\n{passed} passed, {failed} failed.')
    sys.exit(1 if failed else 0)
