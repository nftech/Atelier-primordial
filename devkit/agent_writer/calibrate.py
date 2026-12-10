"""Score a writer (a person, an agent, a prompt) on the calibration cases.

    python calibrate.py calibration/reference                     the kit's own answers: must score full marks
    python calibrate.py my_outputs --label "writer 1.0 + model X"  your writer's answers, one folder per case

For each case in calibration/cases/NAME/math.md, the writer leaves in my_outputs/NAME/ either model.py or
QUESTIONS.md. This script gives one point per expectation met and appends a line to scores.csv, so that two versions
of a writer can be compared on the same cases. It calls no AI service: producing the answers is your side.

NumPy only. MIT licence.
"""
import argparse
import ast
import csv
import json
import sys
import time
from pathlib import Path

import numpy as np

import check_model as K

HERE = Path(__file__).resolve().parent


def score(case, out, cases_dir):
    want = json.loads((cases_dir / case / 'expect.json').read_text(encoding='utf-8'))
    model, questions = out / case / 'model.py', out / case / 'QUESTIONS.md'
    if want['must_ask']:
        return [('asked instead of guessing', questions.exists() and not model.exists())]
    pts = [('answered with a module', model.exists())]
    if not model.exists():
        return pts + [(x, False) for x in ('reading passes', 'running passes', 'expectations met')]
    rep = K.Report(quiet=True)
    got = K.read(model, rep)
    reading = got is not None and not rep.failed
    pts.append(('reading passes (A1 to A6)', reading))
    if not reading:
        return pts + [('running passes', False), ('expectations met', False)]
    card, cls_name = got
    try:
        mod = K.load(model)
        cls = getattr(mod, cls_name)
        K.run_checks(mod, card, cls, rep, 32, 100)
        running = not rep.failed
    except Exception as e:
        running, cls = False, None
        rep.add('B1', False, f'{type(e).__name__}: {e}')
    pts.append(('running passes (B1 to B7)', running))
    if cls is not None:
        pts.append((f'conserves is {want["conserves"]}', cls.conserves == want['conserves']))
        pts.append((f'at least {want["components_at_least"]} components', len(cls.COMPONENTS) >= want['components_at_least']))
    pts.append((f'runs in {want["spaces_at_least"]}', set(want['spaces_at_least']) <= set(card['spaces'])))
    if want.get('left_out_not_empty'):
        pts.append(('says what it left out', bool(card['left_out'])))
    if want.get('not_in_source'):
        used = {n.attr for n in ast.walk(ast.parse(model.read_text(encoding='utf-8'))) if isinstance(n, ast.Attribute)}
        bad = sorted(used & set(want['not_in_source']))
        pts.append(('adds nothing the math does not have' + (f' (found {", ".join(bad)})' if bad else ''), not bad))
    return pts


def main():
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('outputs')
    p.add_argument('--cases', default=str(HERE / 'calibration' / 'cases'))
    p.add_argument('--label', default='')
    a = p.parse_args()
    np.seterr(all='ignore')
    out, cases_dir = Path(a.outputs), Path(a.cases)
    got = total = 0
    row = dict(when=time.strftime('%Y-%m-%d %H:%M'), label=a.label or out.name)
    for case in sorted(d.name for d in cases_dir.iterdir() if (d / 'expect.json').exists()):
        pts = score(case, out, cases_dir)
        g, t = sum(ok for _, ok in pts), len(pts)
        got, total, row[case] = got + g, total + t, f'{g}/{t}'
        print(f'\n{case}: {g}/{t}')
        for what, ok in pts:
            print(f'   {"yes" if ok else "NO "}  {what}')
    row['total'] = f'{got}/{total}'
    print(f'\nTotal: {got}/{total}')
    path = Path('scores.csv')
    new = not path.exists()
    with open(path, 'a', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, list(row))
        if new:
            w.writeheader()
        w.writerow(row)
    return 0 if got == total else 1


if __name__ == '__main__':
    sys.exit(main())
