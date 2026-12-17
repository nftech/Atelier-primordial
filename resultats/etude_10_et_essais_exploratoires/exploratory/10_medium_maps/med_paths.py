"""Seen from above: the path of a glider in empty space and beside / across each medium map (exploratory).
Axes: along the control's heading, and across it (towards the richer side of the slope). python med_paths.py CODE"""
import json, sys
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.path.insert(0, '/home/claude/openspace')
import medium_runs as MR
CODE = sys.argv[1]; H = Path('/home/claude/openspace')
NAME = {e['code']: e['nom'].rsplit(' (', 1)[0] for e in json.load(open('/tmp/e10open/res/resultats.json'))['catalogue']}[CODE]
p0, h = MR.heading(CODE); g = MR.side(h)
COL = {0: '#d1495b', 1: '#3f9d5a', 2: '#3d7dd8'}; WORD = {0: 'red', 1: 'green', 2: 'blue'}
fig, axs = plt.subplots(1, 2, figsize=(13, 4.6), dpi=150, sharey=True)
for ax, kind in zip(axs, ('band', 'slope')):
    P = np.load(H / f'ko_{CODE}_none.npz')['path']; Q = P - P[0]
    ax.plot(Q @ h, Q @ g, color='#8a8f9c', lw=2, label='empty space')
    for c in (0, 1, 2):
        f = H / f'med_{CODE}_{kind}_{c}.npz'
        if not f.exists(): continue
        z = np.load(f); P = z['path']; ok = ~np.isnan(P[:, 0]); Q = P[ok] - P[ok][0]
        ax.plot(Q @ h, Q @ g, color=COL[c], lw=2, label=f'{kind} of {WORD[c]}')
        if 'clearance' in z.files and (z['clearance'] < 0).any():
            ax.plot((Q @ h)[-1], (Q @ g)[-1], 'x', color=COL[c], ms=9, mew=2)
    if kind == 'band':
        ax.axvspan(12, 28, color='#e9e3d0', zorder=0); ax.text(20, 0.03, 'band', transform=ax.get_xaxis_transform(), ha='center', va='bottom', color='#7a7360', fontsize=9)
        ax.set_title('A band of one channel across the path (density 0.02)', fontsize=11, loc='left')
    else:
        ax.set_title('One channel rising sideways (0 at −20, 0.02 at 0, 0.04 at +20)', fontsize=11, loc='left')
    ax.set_xlabel('cells along the path in empty space'); ax.grid(color='#eeeeee', lw=.8); ax.set_xlim(-5, 110); ax.set_ylim(-12, 36); ax.set_aspect('equal', adjustable='box')
    for s in ('top', 'right'): ax.spines[s].set_visible(False)
axs[0].set_ylabel('cells across (+ = richer side of the slope)')
[a.legend(frameon=False, fontsize=9, loc='upper left') for a in axs]
fig.suptitle(f'{NAME}: paths seen from above, 1,400 steps from the same start (× = body outgrew the box, run stopped)', fontsize=12, x=0.01, ha='left')
fig.text(0.01, 0.005, 'Rouxel Lenia+ · open space · exploratory unplanned runs, 17 Dec 2026 · engine unchanged', fontsize=8, color='#888888')
fig.tight_layout(rect=(0, 0.03, 1, 0.95)); out = H / 'clips' / f'paths_medium_{CODE}.png'; fig.savefig(out); print(out)
