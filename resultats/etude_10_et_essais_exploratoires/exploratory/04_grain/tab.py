import json, numpy as np
from collections import defaultdict
names={e['code']:e['nom'].rsplit(' (',1)[0] for e in json.load(open('/tmp/e10open/res/resultats.json'))['catalogue']}
R=defaultdict(dict)
for l in open('grain.jsonl'):
    j=json.loads(l); R[j['code']][j['scale']]=j
def kind(d):
    a=np.sort(np.abs(d))[::-1]
    if a[0]==0: return '-'
    c={'axis':a[0],'face diag':(a[0]+a[1])/np.sqrt(2),'cube diag':a.sum()/np.sqrt(3)}
    k=max(c,key=c.get); ang=np.degrees(np.arccos(min(1,c[k])))
    return f'{k} {ang:.0f}°'
for c in R:
    print(names[c][:22].ljust(22), ' | '.join(f"{s}: {j['distance']:6.1f} s{j['rectitude']:.2f} {kind(j['dir']) if j['distance']>=15 else 'stops'}" for s,j in sorted(R[c].items())))
