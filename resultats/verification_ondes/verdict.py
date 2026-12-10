import json
from collections import Counter
from pathlib import Path
import numpy as np
rows = [json.loads(l) for f in sorted(Path('.').glob('resultats_*.jsonl')) for l in f.read_text().splitlines()]
rows.sort(key=lambda r: (r['preset'], r['graine']))
words, ok, eligible, lines = Counter(), 0, 0, []
allr = []
for r in rows:
    org = r['organites']
    for o in org:
        words[o['courant']] += 1
        allr.append(o['rapport'])
    med = float(np.median([o['rapport'] for o in org])) if org else float('nan')
    tr = sum(o['traverse'] for o in org)
    if len(org) >= 3:
        eligible += 1
        ok += med >= 3
    lines.append(f"{r['monde']:<17} graine {r['graine']} : {len(org):>3} organites · rapport médian {med:5.1f} · traversent {tr}")
print('\n'.join(lines))
print(f"\n{len(rows)} mondes · {eligible} avec au moins 3 organites · rapport médian ≥ 3 dans {ok} d'entre eux ({ok / max(eligible, 1) * 100:.0f} %)")
print('mots :', ', '.join(f'{w} {c}' for w, c in words.most_common()), f"· rapport médian sur tous : {np.median(allr):.1f}")
most = words.most_common(1)[0][0] if words else None
if eligible < 6:
    print('VERDICT : pas assez de données')
elif ok >= 2 * eligible / 3 and most == 'onde':
    print('VERDICT : ça tient')
else:
    print('VERDICT : ça ne tient pas')
