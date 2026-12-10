"""The game: feed or destroy, then see how varied the world ends up. Every game can be replayed and checked.

A game is a world (its settings and seed), played GAME_STEPS steps, with at most ACTIONS clicks:
  feed      adds matter in a ball around the clicked cell (each cell keeps its rule)
  destroy   removes all the matter in a ball around the clicked cell
The score is the effective number of rules at the end, exp(-sum p ln p) with p the share of the matter of each
rule: how many rules really share the world (the measure of the paper).

The game sheet holds the world, the clicks (step, kind, cell, radius) and the score, and a SHA-256 fingerprint of all
of it. Because a world is a deterministic function of its settings, its seed and the clicks, anyone can replay the
clicks and find the same score: `python -m primordial verifier_partie FILE`. On another computer the last digits can
differ; the check says by how much. Nothing here is declared alive.

    python -m primordial verifier_partie partie_....json
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

from . import VERSION
from . import univers3d as U

GAME_STEPS = 600
ACTIONS = 30
RADII = (1, 2, 3, 4, 5, 6)
FEED = 0.5                       # matter added to each cell of the ball, shared among the channels as the cell has it


def ball(n, x, y, z, r):
    """The cells within r of (x, y, z), the world's edges joined (as the world is), as index arrays."""
    d = np.arange(-r, r + 1)
    dx, dy, dz = np.meshgrid(d, d, d, indexing='ij')
    keep = dx ** 2 + dy ** 2 + dz ** 2 <= r * r
    return ((x + dx[keep]) % n, (y + dy[keep]) % n, (z + dz[keep]) % n)


def apply(u, act):
    """One click on the world, between two steps."""
    n = u.A.shape[1]
    idx = ball(n, int(act['x']), int(act['y']), int(act['z']), int(act['r']))
    walls = getattr(u, 'S', None)
    if act['quoi'] == 'detruire':
        u.A[(slice(None),) + idx] = 0
    else:
        here = u.A[(slice(None),) + idx]
        tot = here.sum(axis=0, keepdims=True)
        share = np.where(tot > 1e-9, here / np.maximum(tot, 1e-12), 1.0 / u.A.shape[0])
        u.A[(slice(None),) + idx] = here + FEED * share
    if walls is not None and np.ndim(walls) == 3:
        u.A[:, walls] = 0


def score(u):
    s = np.asarray(u.shares(), float)
    s = s[s > 0]
    s = s / s.sum() if s.size else s
    return float(np.exp(-(s * np.log(s)).sum())) if s.size else 0.


def fingerprint(sheet):
    """SHA-256 of what the game is: kit, world, seed, size, length, clicks, score (rounded to 4 decimals)."""
    core = dict(kit=sheet['kit'], reglages=sheet['reglages'], cote=sheet['cote'], pas=sheet['pas'],
                actions=sheet['actions'], score=round(float(sheet['score']), 4))
    return hashlib.sha256(json.dumps(core, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode('utf-8')).hexdigest()


def replay(settings, n, steps, actions, say=None):
    """The world played again with the same clicks at the same steps: (universe, score)."""
    u = U.Universe(settings, n=n)
    todo = sorted(actions, key=lambda a: a['pas'])
    k = 0
    while u.tick < steps:
        while k < len(todo) and todo[k]['pas'] == u.tick:
            apply(u, todo[k])
            k += 1
        u.step()
        if say and u.tick % 100 == 0:
            say(f'  step {u.tick} of {steps}')
    return u, score(u)


def check(path):
    d = json.loads(Path(path).read_text(encoding='utf-8'))
    want = fingerprint(d)
    print(f'Game: {d.get("monde")}, {len(d["actions"])} clicks, score {d["score"]:.4f}, by {d.get("joueur") or "?"}')
    print('Fingerprint of the sheet: ' + ('matches' if want == d.get('empreinte') else 'DOES NOT MATCH (the sheet was changed)'))
    _, got = replay(U.from_json(d['reglages']), int(d['cote']), int(d['pas']), d['actions'], say=print)
    gap = abs(got - float(d['score']))
    print(f'Replayed here: score {got:.4f} (difference {gap:.2g}).')
    print('Same game, same score.' if gap < 1e-6 else
          'Close: the last digits differ (another processor?).' if gap < 0.05 else 'The score is not found again.')
    return want == d.get('empreinte') and gap < 0.05


if __name__ == '__main__':
    check(sys.argv[1])
