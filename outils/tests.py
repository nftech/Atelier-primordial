"""All the tests in one command, on every core (1.25.11).

    python outils/tests.py              every test file, shared among the cores, the slowest first
    python outils/tests.py 3            three processes
    python outils/tests.py -k mots      only the files whose name holds « mots »

The files are shared among N processes (N: the cores, 4 at most) so that each gets about the same time, from the
times of the last run (outils/tests_durees.json, written again after each run). Each process runs pytest on its share,
with the window drawn off-screen. At the end: one line per process and the total; the end of the output of any
process that failed. On the lab's 2-core computer the whole suite takes about 4 minutes instead of 8.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
TIMES = KIT / 'outils' / 'tests_durees.json'


def share(files, times, n):
    """[[files]] for n processes, each about the same time (the longest first, each to the least loaded)."""
    groups = [[] for _ in range(max(1, n))]
    load = [0.] * len(groups)
    for f in sorted(files, key=lambda f: -times.get(f, 10.)):
        i = load.index(min(load))
        groups[i].append(f)
        load[i] += times.get(f, 10.)
    return [g for g in groups if g]


def file_times(xml_path):
    """{test file: seconds} from a pytest junit report."""
    out = {}
    try:
        root = ET.parse(xml_path).getroot()
    except (OSError, ET.ParseError):
        return out
    for case in root.iter('testcase'):
        cls = case.get('classname', '')
        mod = cls.split('.')[1] if cls.startswith('tests.') else cls.split('.')[0]
        out[f'tests/{mod}.py'] = out.get(f'tests/{mod}.py', 0.) + float(case.get('time', 0) or 0)
    return out


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    only = argv[argv.index('-k') + 1] if '-k' in argv else ''
    nums = [a for a in argv if a.isdigit()]
    n = int(nums[0]) if nums else min(os.cpu_count() or 2, 4)
    files = sorted(f'tests/{p.name}' for p in (KIT / 'tests').glob('test_*.py') if only in p.name)
    if not files:
        print('no test file matches')
        return 2
    try:
        times = json.loads(TIMES.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        times = {}
    groups = share(files, times, n)
    profile = tempfile.mkdtemp(prefix='profil_tests_')        # 1.26: the tests never touch your kept profile
    env = dict(os.environ, QT_QPA_PLATFORM='offscreen', PYTHONDONTWRITEBYTECODE='1', ATELIER_PROFIL=profile)
    tmp = Path(tempfile.mkdtemp(prefix='tests_'))
    t0 = time.time()
    procs = []
    for i, g in enumerate(groups):
        log = open(tmp / f'{i}.log', 'w', encoding='utf-8')
        procs.append((subprocess.Popen([sys.executable, '-m', 'pytest', '-q', '-p', 'no:cacheprovider', f'--junitxml={tmp / f"{i}.xml"}', *g],
                                       cwd=KIT, env=env, stdout=log, stderr=subprocess.STDOUT), log, g))
    total, failed, new_times = {'passed': 0, 'failed': 0, 'skipped': 0, 'errors': 0}, False, dict(times)
    for i, (p, log, g) in enumerate(procs):
        code = p.wait()
        log.close()
        text = (tmp / f'{i}.log').read_text(encoding='utf-8', errors='replace')
        tail = [line for line in text.splitlines() if line.strip()][-1:] or ['']
        print(f'process {i + 1} ({len(g)} files): {tail[0]}')
        for k in total:
            m = re.search(rf'(\d+) {k[:-1] if k == "errors" else k}', tail[0])
            total[k] += int(m.group(1)) if m else 0
        new_times.update(file_times(tmp / f'{i}.xml'))
        if code != 0:
            failed = True
            print('\n'.join(text.splitlines()[-40:]))
    TIMES.write_text(json.dumps({k: round(v, 1) for k, v in sorted(new_times.items())}, indent=1) + '\n', encoding='utf-8')
    print(f"all: {total['passed']} passed, {total['failed']} failed, {total['skipped']} skipped, {total['errors']} errors, "
          f'in {time.time() - t0:.0f} s on {len(groups)} processes' + (' — FAILED' if failed else ''))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
