"""Check a model module written with the writer kit, then compare it with and without each of its components.

    python check_model.py example_gray_scott.py              read it, run it, compare its variations
    python check_model.py my_model.py --read-only            read it only: nothing in the module is run
    python check_model.py my_model.py --compare              also run the four teaching models from the same start
    python check_model.py my_model.py --size 48 --steps 300 --seeds 5 --out my_report

The module is READ before it is RUN. If the reading finds something outside the scope (rules A1 to A7 of
1_WRITE_YOUR_MODEL.md), the module is not imported and nothing in it runs. Every check has the same number here,
in the writer's guide and in 2_CHECK_BY_HAND.md, where the same check is described for a person with a pencil.

NumPy only. MIT licence.
"""
import argparse
import ast
import csv
import hashlib
import importlib.util
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))        # in the dev kit, compare.py is one folder up
sys.path.insert(0, str(Path(__file__).resolve().parent))               # in the Atelier kit, it is beside this file (modeles/)
import compare as C                                                     # noqa: E402

ALLOWED_IMPORTS = {'numpy', 'compare', 'math', 'itertools'}
FORBIDDEN_CALLS = {'open', 'exec', 'eval', 'compile', '__import__', 'input', 'globals', 'locals', 'vars', 'breakpoint',
                   'getattr', 'setattr', 'delattr', 'exit', 'quit'}
FORBIDDEN_NUMPY = {'save', 'savez', 'savez_compressed', 'savetxt', 'load', 'loadtxt', 'genfromtxt', 'fromfile', 'tofile',
                   'memmap', 'DataSource', 'seterr', 'seterrcall'}
RANDOM_ALLOWED = {'default_rng', 'Generator', 'SeedSequence'}           # a generator you seed yourself; never the shared global one
CARD_FIELDS = ('paper', 'implements', 'left_out', 'deviations', 'start', 'settings', 'spaces', 'written_by')
WORDS = ('alive', 'living', 'conscious', 'sentient', 'feels', 'wants')  # human words that need a measure behind them


class Report:
    def __init__(self, quiet=False):
        self.lines, self.failed, self.quiet = [], 0, quiet

    def add(self, rule, ok, text):
        """ok: True (pass), False (fail), None (a note for the person reading)."""
        self.failed += ok is False
        self.lines.append((rule, {True: 'pass', False: 'FAIL', None: 'note'}[ok], text))
        if not self.quiet:
            print(f'  {rule:<3} {self.lines[-1][1]}  {text}')


# ----------------------------------------------------------------------------- A. reading (nothing runs)
def plain(node):
    """Read plain data from the source without running it: texts, numbers, lists, tuples and dict(...)."""
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -plain(node.operand)
    if isinstance(node, (ast.List, ast.Tuple)):
        out = [plain(e) for e in node.elts]
        return out if isinstance(node, ast.List) else tuple(out)
    if isinstance(node, ast.Dict):
        return {plain(k): plain(v) for k, v in zip(node.keys, node.values)}
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'dict' and not node.args:
        return {k.arg: plain(k.value) for k in node.keywords}
    raise ValueError('not plain data')


def read(path, rep):
    src = Path(path).read_text(encoding='utf-8')
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        rep.add('A1', False, f'the file is not valid Python: line {e.lineno}, {e.msg}')
        return None
    rep.add('A1', True, f'valid Python, {len(src.splitlines())} lines')

    bad = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            bad += [f'line {n.lineno}: import {a.name}' for a in n.names if a.name.split('.')[0] not in ALLOWED_IMPORTS]
        if isinstance(n, ast.ImportFrom) and (n.module or '').split('.')[0] not in ALLOWED_IMPORTS:
            bad.append(f'line {n.lineno}: from {n.module} import ...')
    rep.add('A2', not bad, 'imports only numpy, compare, math, itertools' if not bad else 'imports outside the scope: ' + '; '.join(bad))

    bad = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in FORBIDDEN_CALLS:
            bad.append(f'line {n.lineno}: {n.func.id}()')
        if isinstance(n, ast.Attribute):
            if n.attr.startswith('__') and n.attr != '__init__':
                bad.append(f'line {n.lineno}: .{n.attr}')
            if n.attr in FORBIDDEN_NUMPY:
                bad.append(f'line {n.lineno}: .{n.attr} (reads or writes a file, or changes NumPy for everyone)')
            if isinstance(n.value, ast.Attribute) and n.value.attr == 'random' and n.attr not in RANDOM_ALLOWED:
                bad.append(f'line {n.lineno}: np.random.{n.attr} (the shared generator: use np.random.default_rng(seed))')
        if isinstance(n, (ast.Global, ast.Nonlocal)):
            bad.append(f'line {n.lineno}: global state')
    rep.add('A3', not bad, 'no file, network, clock, shared randomness or hidden access' if not bad else 'outside the scope: ' + '; '.join(bad))

    top = {t.id: n.value for n in tree.body if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name)}
    card = None
    if 'CARD' in top:
        try:
            card = plain(top['CARD'])
        except ValueError:
            card = None
    if not isinstance(card, dict):
        rep.add('A4', False, 'no CARD, or the CARD is not plain data (write it with dict(...) of texts, lists and numbers only)')
    else:
        miss = [f for f in CARD_FIELDS if f not in card]
        empty = [f for f in ('paper', 'implements', 'start', 'spaces', 'written_by') if f in card and not card[f]]
        nosrc = [k for k, v in (card.get('settings') or {}).items() if not (isinstance(v, (tuple, list)) and len(v) == 2 and str(v[1]).strip())]
        unfilled = 'FILL' in repr(card)
        ok = not (miss or empty or nosrc or unfilled)
        rep.add('A4', ok, f"the card is complete: {card['paper'][:70]}" if ok else
                'the card is incomplete: ' + '; '.join(x for x in (miss and 'missing ' + ', '.join(miss), empty and 'empty ' + ', '.join(empty),
                                                                  nosrc and 'settings with no source: ' + ', '.join(nosrc),
                                                                  unfilled and 'parts still marked FILL') if x))

    classes = [n for n in tree.body if isinstance(n, ast.ClassDef)]
    names = [{t.id for s in c.body if isinstance(s, ast.Assign) for t in s.targets for t in (t.elts if isinstance(t, ast.Tuple) else [t]) if isinstance(t, ast.Name)}
             for c in classes]
    good = [c.name for c, n in zip(classes, names) if {'name', 'conserves', 'COMPONENTS'} <= n and any(isinstance(s, ast.FunctionDef) and s.name == 'step' for s in c.body)]
    rep.add('A5', len(good) == 1, f'one model class, {good[0]}, with name, conserves, COMPONENTS and step' if len(good) == 1 else
            f'expected exactly one class with name, conserves, COMPONENTS and step; found {len(good)}')
    rep.add('A6', 'TESTS' in top, 'the module brings its own replication tests (TESTS)' if 'TESTS' in top else 'no TESTS: a model with no replication test is not compared')
    found = sorted({w for w in WORDS for line in src.splitlines() if w in line.lower().replace('"', ' ').replace("'", ' ').split()})
    rep.add('A7', None, 'human words to check by hand (is there a measure behind each?): ' + ', '.join(found) if found else 'no human word that needs a measure')
    return card, (good[0] if len(good) == 1 else None)


# ----------------------------------------------------------------------------- B. running
def load(path):
    spec = importlib.util.spec_from_file_location(Path(path).stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def play(cls, start, steps, **kw):
    m = cls(start, **kw)
    for _ in range(steps):
        m.step()
    return m


def everything(m):
    return float(m.everything()) if hasattr(m, 'everything') else float(m.field().sum())


def fingerprint(a):
    return hashlib.sha256(np.ascontiguousarray(a, dtype=np.float64).tobytes()).hexdigest()[:12]


def run_checks(mod, card, cls, rep, size, steps):
    spaces = tuple(card['spaces'])
    shapes = {d: (size * 4,) if d == 1 else (size,) * 2 if d == 2 else (max(16, size // 2),) * 3 for d in spaces}
    ok, notes, finals = True, [], {}
    for d, shape in shapes.items():
        start = C.first_world(shape, 1)
        keep = start.copy()
        try:
            t0 = time.perf_counter()
            m = play(cls, start, steps)
            per = (time.perf_counter() - t0) / steps
        except Exception as e:                                                       # the report must say what broke, whatever it is
            rep.add('B1', False, f'{d}D: stopped with {type(e).__name__}: {e}')
            return False
        f = m.field()
        good = isinstance(f, np.ndarray) and f.shape == shape and np.isfinite(f).all()
        ok &= good
        notes.append(f'{d}D {"x".join(map(str, shape))}: ' + ('fine' if good else f'shape {getattr(f, "shape", None)} or numbers that are not finite') + f', {1000 * per:.1f} ms a step')
        finals[d] = (start, keep, m)
    rep.add('B1', ok, 'runs and keeps its shape and finite numbers: ' + '; '.join(notes))
    rep.add('B2', all((s == k).all() for s, k, _ in finals.values()), 'the shared first world is left untouched')
    same = all(fingerprint(play(cls, s, steps).field()) == fingerprint(m.field()) for s, _, m in finals.values())
    rep.add('B3', same, 'the same start gives exactly the same world twice' if same else 'two runs from the same start differ: something is not seeded')

    drift, low = {}, {}
    for d, (s, _, m) in finals.items():
        e0 = everything(cls(s))
        drift[d] = abs(everything(m) / e0 - 1) if e0 else float('nan')
        low[d] = float(m.field().min())
    text = ', '.join(f'{d}D {v:.0e}' for d, v in drift.items())
    if cls.conserves:
        good = all(v < 1e-9 for v in drift.values()) and all(v > -1e-12 for v in low.values())
        rep.add('B4', good, f'declared to conserve, and does: change of the total {text}; never negative' if good else
                f'declared to conserve but the total changes by {text}, lowest value {min(low.values()):.2e}')
    else:
        rep.add('B4', None, f'not declared to conserve: the total changes by {text} over {steps} steps'
                + ('. It looks conserved: should the card say so?' if all(v < 1e-9 for v in drift.values()) else ''))

    d0 = spaces[-1] if 2 not in spaces else 2
    s, _, m = finals[d0]
    full, dead, broke, burst = fingerprint(m.field()), [], [], []
    for name in cls.COMPONENTS:
        try:
            f = play(cls, s, steps, without=(name,)).field()
            if fingerprint(f) == full:
                dead.append(name)
            elif not np.isfinite(f).all():
                burst.append(name)
        except Exception as e:
            broke.append(f'{name} ({type(e).__name__}: {e})')
    good = bool(cls.COMPONENTS) and not dead and not broke
    rep.add('B5', good, f'each of the {len(cls.COMPONENTS)} components changes the result when it is switched off: ' + ', '.join(cls.COMPONENTS)
            + (f'. Without {", ".join(burst)} the numbers stop being finite: the model needs it to hold' if burst else '') if good else
            'no component declared' if not cls.COMPONENTS else '; '.join(x for x in (dead and 'switching these off changes nothing: ' + ', '.join(dead),
                                                                                    broke and 'these cannot be switched off: ' + '; '.join(broke)) if x))
    shared = dict(C.RING, **C.LIKES)                                                # the kit's shared ring and preference, used through self.ring and self.likes
    used = lambda k: getattr(cls, k) if hasattr(cls, k) else shared.get(k, 'missing')
    wrong = [f'{k} is {used(k)!r}, the card says {v[0]!r}' for k, v in card['settings'].items() if used(k) != v[0]]
    rep.add('B6', not wrong, f'the {len(card["settings"])} settings of the card are the ones the code uses' if not wrong else '; '.join(wrong))

    res = []
    for fn, claim in getattr(mod, 'TESTS', []):
        try:
            passed, measured = fn()
        except Exception as e:
            passed, measured = False, f'{type(e).__name__}: {e}'
        res.append(bool(passed))
        rep.add('B7', bool(passed), f'{claim} -> {measured}')
    if not res:
        rep.add('B7', False, 'no replication test to run')
    return True


# ----------------------------------------------------------------------------- C. with and without each component
def variations(cls, card, size, steps, seeds, compare, out):
    d = 2 if 2 in card['spaces'] else card['spaces'][-1]
    shape = (size,) * d if d > 1 else (size * 4,)
    arms = [('full', {})] + [(f'without {n}', dict(without=(n,))) for n in cls.COMPONENTS]
    if len(cls.COMPONENTS) > 1:
        arms.append(('without all', dict(without=tuple(cls.COMPONENTS))))
    others = [m for m in C.MODELS] if compare else []
    rows, films = [], {}
    for seed in range(1, seeds + 1):
        start = C.first_world(shape, seed)
        for label, kw in arms + [(m.name, None) for m in others]:
            try:
                m = cls(start, **kw) if kw is not None else next(o for o in others if o.name == label)(start)
                r, film = C.run(m, steps, max(1, steps // 20))
            except Exception as e:
                rows.append(dict(version=label, seed=seed, error=f'{type(e).__name__}: {e}'))
                continue
            if not np.isfinite(film).all():
                rows.append(dict(version=label, seed=seed, error='the numbers stop being finite: this version blows up'))
                continue
            last, e0 = r[-1], r[0]['everything']
            rows.append(dict(version=label, seed=seed, total_change=(last['everything'] / e0 - 1) if e0 else float('nan'), contrast=last['contrast'],
                             bodies=last['bodies'], biggest_share=last['biggest_share'], steadiness=round(C.steadiness(r), 4), drift=last['drift'], error=''))
            if seed == 1:
                films[label] = film
    out.mkdir(parents=True, exist_ok=True)
    keys = ['version', 'seed', 'total_change', 'contrast', 'bodies', 'biggest_share', 'steadiness', 'drift', 'error']
    with open(out / 'variations.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(rows)
    np.savez_compressed(out / 'films_seed1.npz', **{k.replace(' ', '_'): v for k, v in films.items()})

    print(f'\nC. With and without each component ({d}D, {"x".join(map(str, shape))}, {steps} steps, {seeds} seeds; medians)\n')
    print(f'  {"version":<24}{"total change":>14}{"contrast":>10}{"bodies":>8}{"biggest":>9}{"steady":>8}')
    table = []
    for label in dict.fromkeys(r['version'] for r in rows):
        mine = [r for r in rows if r['version'] == label and not r['error']]
        if not mine:
            table.append(dict(version=label, error=next(r['error'] for r in rows if r['version'] == label)))
            print(f'  {label:<24}  {table[-1]["error"]}')
            continue
        med = {k: float(np.median([r[k] for r in mine])) for k in keys[2:8]}
        table.append(dict(version=label, error='', **med))
        print(f'  {label:<24}{med["total_change"]:>14.1e}{med["contrast"]:>10.2f}{med["bodies"]:>8.1f}{med["biggest_share"]:>9.2f}{med["steadiness"]:>8.2f}')
    print(f'\n  Every run is in {out / "variations.csv"}; the films of seed 1 are in {out / "films_seed1.npz"}.')
    print('  This table describes. It tests nothing: for a claim, write a sealed study (MANUAL.md, part 2, section 3).')
    return table


def main():
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('module')
    p.add_argument('--read-only', action='store_true')
    p.add_argument('--compare', action='store_true')
    p.add_argument('--size', type=int, default=48)
    p.add_argument('--steps', type=int, default=200)
    p.add_argument('--seeds', type=int, default=3)
    p.add_argument('--out', default=None)
    a = p.parse_args()
    rep = Report()
    np.seterr(all='ignore')                                                          # a version that blows up is reported in words, not in warnings
    print(f'\nA. Reading {a.module} (nothing in it runs)\n')
    got = read(a.module, rep)
    if got is None or rep.failed or a.read_only:
        print(f'\n{"Read only." if a.read_only and not rep.failed else "The reading failed: the module was not run."} {rep.failed} failed.')
        return 1 if rep.failed else 0
    card, cls_name = got
    print('\nB. Running it\n')
    mod = load(a.module)
    cls = getattr(mod, cls_name)
    if not (isinstance(cls, type) and issubclass(cls, C.Model)):
        rep.add('B1', False, f'{cls_name} does not inherit from compare.Model')
    elif run_checks(mod, card, cls, rep, a.size, a.steps) and not rep.failed:
        variations(cls, card, a.size, a.steps, a.seeds, a.compare, Path(a.out or Path(a.module).stem + '_report'))
    print(f'\n{sum(1 for l in rep.lines if l[1] == "pass")} passed, {rep.failed} failed, {sum(1 for l in rep.lines if l[1] == "note")} notes for you to read.')
    return 1 if rep.failed else 0


if __name__ == '__main__':
    sys.exit(main())
