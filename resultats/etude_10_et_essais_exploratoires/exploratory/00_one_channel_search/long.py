"""Follow-up, also exploratory: the one-channel near misses run 4,000 steps, to tell slow travellers from still bodies.
Same start and tracker as search.py; travels at Study 9's speed (8 cells per 1,500 steps), so 20 cells from 200 to
4,000, straightness at least 0.5."""
import json
import sys
from multiprocessing import Pool

sys.path.insert(0, '/home/claude/onechan')
import search as S                                                    # noqa: E402

S.CFG.update(end=4000, travel=20.0)
IDS = ['A001', 'A016', 'A035', 'A078', 'A118']


def go(job):
    S.OUT = S.Path('/home/claude/onechan/long.jsonl')
    return S.run(job)


if __name__ == '__main__':
    jobs = [j for j in S.plan() if j['id'] in IDS]
    with Pool(2) as p:
        for r in p.imap_unordered(go, jobs):
            print(*r, flush=True)
