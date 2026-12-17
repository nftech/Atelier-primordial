"""Size check: A001 and A016 in a cube of 48 (same ball, same matter), 2,500 steps: does the travel survive more room?"""
import sys
from multiprocessing import Pool
sys.path.insert(0, '/home/claude/onechan')
import search as S
import numpy as np

S.CFG.update(end=2500, travel=12.0)
orig_universe = None

def go(job):
    import primordial.bases as B
    real = B.universe
    B.universe = lambda s, n: real(s, n=48)
    S.OUT = S.Path('/home/claude/onechan/big.jsonl')
    return S.run(job)

if __name__ == '__main__':
    jobs = [j for j in S.plan() if j['id'] in ('A001', 'A016')]
    with Pool(2) as p:
        for r in p.imap_unordered(go, jobs):
            print(*r, flush=True)
