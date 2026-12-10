import sys, json, time, glob
sys.path.insert(0, '/home/claude/atelier')
from primordial import cherche_planeurs as CP, univers3d as U
files = sys.argv[1:]
for f in files:
    d = json.load(open(f))
    t0 = time.time()
    res = CP.confirm(U.from_json(d['settings']))
    out = dict(fichier=f, nom=d['name'], score=d['score'], par_graine=[len(x) for x in res], corps=res, secondes=round(time.time() - t0))
    with open('/home/claude/shots/planeurs/confirmations.jsonl', 'a') as g:
        g.write(json.dumps(out, default=float) + '\n')
    print(d['name'], d['score'], '→ A1 par graine', out['par_graine'], round(time.time() - t0), 's', flush=True)
