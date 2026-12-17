"""Thalia indigans in a slope of blue, three ways round (exploratory): does it turn towards the richer side each time?
x: cells along its heading in empty space; y: cells towards the richer side of that slope."""
import json, sys
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.path.insert(0, '/home/claude/openspace')
import medium_runs as MR
H = Path('/home/claude/openspace'); CODE = 'Y015'
p0, h = MR.heading(CODE)
fig, ax = plt.subplots(figsize=(8.4, 6.2), dpi=150)
P = np.load(H / f'ko_{CODE}_none.npz')['path']; Q = P - P[0]
ax.plot(Q @ h, Q @ MR.side(h), color='#8a8f9c', lw=2, label='empty space')
LAB = dict(slope='blue rising to one side', slopeneg='blue rising to the other side', slopew='blue rising the third way')
COL = dict(slope='#3d7dd8', slopeneg='#1f4e9a', slopew='#7fb0ef')
for k in ('slope', 'slopeneg', 'slopew'):
    f = H / f'med_{CODE}_{k}_2.npz'
    if not f.exists(): continue
    P = np.load(f)['path']; P = P[~np.isnan(P[:, 0])]; Q = P - P[0]; up = MR.uphill(CODE, k)
    ax.plot(Q @ h, Q @ up, color=COL[k], lw=2, label=LAB[k])
    ax.annotate(f'{(Q[-1] @ up):+.0f}', (Q[-1] @ h, Q[-1] @ up), xytext=(6, 0), textcoords='offset points', va='center', fontsize=9, color='#333333')
ax.set_xlim(-5, 115); ax.set_ylim(-8, 75); ax.set_aspect('equal', adjustable='box')
ax.set_xlabel('cells along its path in empty space'); ax.set_ylabel('cells towards more blue')
ax.grid(color='#eeeeee', lw=.8); [ax.spines[s].set_visible(False) for s in ('top', 'right')]
ax.legend(frameon=False, fontsize=9, loc='upper left')
ax.set_title('Thalia indigans turns towards blue, whichever way the blue rises', fontsize=12, loc='left')
fig.text(0.01, 0.01, 'Same start (step 600), 1,400 steps, open space. Blue 0 to 0.04 over 40 cells, flat beyond. Exploratory unplanned runs, 17 Dec 2026. Engine unchanged.', fontsize=7.5, color='#888888')
fig.tight_layout(rect=(0, 0.04, 1, 1)); out = H / 'clips' / 'thalia_turns_towards_blue.png'; fig.savefig(out); print(out)
