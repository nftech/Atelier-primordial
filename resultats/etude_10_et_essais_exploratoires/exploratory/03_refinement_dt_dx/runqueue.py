"""Two workers pull the three-panel runs in order; each traveller's clip is made as soon as its three runs are done."""
import subprocess, json
from multiprocessing import Pool
from pathlib import Path
ORDER = ['Y234', 'Y048', 'Y212', 'Y062', 'Y140', 'Y077', 'Y116']
OUT = Path('/home/claude/dtdx/out')
def run(job):
    code, mode = job
    if not (OUT / f'{code}_{mode}' / 'info.json').exists():
        subprocess.run(['sh', '-c', f'QT_SCALE_FACTOR=2 xvfb-run -a -s "-screen 0 1920x1080x24" python3 cmp.py {code} {mode} /home/claude/dtdx/out > log_{code}_{mode}.txt 2>&1'], cwd='/home/claude/dtdx')
    return code, mode
if __name__ == '__main__':
    jobs = [(c, m) for c in ORDER for m in ('fine', 'ref', 'half')]
    with Pool(2) as p:
        for code, mode in p.imap(run, jobs):
            print(code, mode, 'done', flush=True)
            if all((OUT / f'{code}_{m}' / 'info.json').exists() for m in ('ref', 'half', 'fine')) and not list(Path('clips').glob(f'dt_dx_{code}_*.mp4')):
                subprocess.run(['python3', 'compose.py', code]); subprocess.run(['rm', '-rf', f'/tmp/frames_{code}'])
                print(code, 'clip made', flush=True)
