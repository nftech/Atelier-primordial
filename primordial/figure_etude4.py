"""Figure of study 4, decided before unblinding: one panel per measure, each pair a line from 'sans' to 'avec'."""
import json, sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
r = json.load(open(sys.argv[1], encoding='utf-8'))
order = [('lignees', 'Lignées à plus de 1 %\n(critère principal)'), ('dominance', 'Part de la plus grosse lignée'),
         ('regles', 'Règles à plus de 1 %'), ('diversite', 'Diversité effective'),
         ('changements_de_tete', 'Changements de tête'), ('corps', 'Corps (moyenne)')]
fig, axes = plt.subplots(3, 2, figsize=(7, 10), facecolor='#0b0c12')
for ax, (key, title) in zip(axes.ravel(), order):
    ax.set_facecolor('#0b0c12')
    for p in r['par_paire'].values():
        a, b = p['sans_mesures'][key], p['avec_mesures'][key]
        ax.plot([0, 1], [a, b], color='#e0b040' if b > a else '#5aa0ff' if b < a else '#888', alpha=.75, lw=1.4, marker='o', ms=3)
    m = r['mesures'][key]
    ax.set_title(f"{title}\np = {m['p']:.3f} · {m['paires_plus']} ↑ {m['paires_moins']} ↓", color='#dde', fontsize=10)
    ax.set_xticks([0, 1]); ax.set_xticklabels(['sans CRISPR', 'avec CRISPR'], color='#bbc')
    ax.tick_params(colors='#bbc'); [s.set_color('#445') for s in ax.spines.values()]
fig.suptitle('Étude n° 4 : 18 paires de mondes (cube de 40, 800 pas)', color='#eef', fontsize=12)
fig.tight_layout(rect=(0, 0, 1, .97))
fig.savefig(sys.argv[2], dpi=110, facecolor=fig.get_facecolor())
