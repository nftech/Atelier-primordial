"""Figure of study 5: each pair a line from 'sans' to 'avec' (drawn after unblinding; descriptive)."""
import json
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

r = json.load(open(sys.argv[1], encoding='utf-8'))
panels = [('diversite', 'A', r['confirmatoire']['diversite'], 'Diversité effective (C1, toutes physiques)'),
          ('durables', 'B', r['confirmatoire']['durables'], 'Divisions durables (C2, boîtes fermées)'),
          ('lignees', 'A', r['secondaire']['lignees'], 'Lignées fondatrices à plus de 1 %'),
          ('regles', 'A', r['secondaire']['regles'], 'Règles à plus de 1 %')]
fig, axes = plt.subplots(2, 2, figsize=(7, 7.2), facecolor='#0b0c12')
for ax, (key, group, m, title) in zip(axes.ravel(), panels):
    ax.set_facecolor('#0b0c12')
    for p in r['par_paire'].values():
        if p[group]:
            a, b = p['sans_mesures'][key], p['avec_mesures'][key]
            ax.plot([0, 1], [a, b], color='#e0b040' if b > a else '#5aa0ff' if b < a else '#888', alpha=.75, lw=1.4, marker='o', ms=3)
    p_text = f"p = {m['p']:.4f}" + (f" (Holm {m['p_holm']:.4f})" if 'p_holm' in m else '')
    ax.set_title(f"{title}\n{p_text} · {m['paires_plus']} ↑ {m['paires_moins']} ↓", color='#dde', fontsize=9.5)
    ax.set_xticks([0, 1])
    ax.set_xticklabels(['sans CRISPR', 'avec CRISPR'], color='#bbc')
    ax.tick_params(colors='#bbc')
    for sp in ax.spines.values():
        sp.set_color('#445')
fig.suptitle('Étude n° 5 (réplication, nouvelles graines) : 30 paires, cube de 40, 800 pas', color='#eef', fontsize=11)
fig.tight_layout(rect=(0, 0, 1, .96))
fig.savefig(sys.argv[2], dpi=110, facecolor=fig.get_facecolor())
