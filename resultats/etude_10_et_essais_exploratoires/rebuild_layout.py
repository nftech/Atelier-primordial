"""Rebuild the folder layout the scripts were run in, under a folder of your choice, so they run unchanged.

The scripts in this archive are kept exactly as they were run. They read and write absolute paths such as
/tmp/kitfull (the kit), /tmp/e10open/res (Study 10, opened) and /home/claude/openspace (the open-space runs).
This script copies the archive into that layout under ROOT and gives you copies of the scripts in which those
paths point inside ROOT. The archived originals are not changed.

  python rebuild_layout.py KIT ROOT

KIT   the unzipped Atelier primordial kit 1.22.0 (DOI 10.5281/zenodo.25046241), the folder holding primordial/
ROOT  an empty folder for the rebuilt layout

Then, for example:  cd ROOT/home/claude/openspace && python twoch.py 0 1
"""
import hashlib, re, shutil, sys
from pathlib import Path

PKG = Path(__file__).resolve().parent
KIT, ROOT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
if ROOT.exists() and any(ROOT.iterdir()): sys.exit(f'{ROOT} is not empty')

# the engine must be the sealed one
seal = {l.split()[1]: l.split()[0] for l in (PKG / 'study10/SCEAU.txt').read_text().splitlines() if re.match(r'^[0-9a-f]{64} ', l)}
for f in ('primordial/univers3d.py', 'primordial/bases.py', 'primordial/corps.py', 'primordial/vite.py'):
    h = hashlib.sha256((KIT / f).read_bytes()).hexdigest()
    if h != seal[f]: sys.exit(f'{f} in {KIT} is not the sealed engine ({h[:12]} instead of {seal[f][:12]})')

def put(src, dst):
    src, dst = Path(src), ROOT / dst
    dst.parent.mkdir(parents=True, exist_ok=True)
    (shutil.copytree(src, dst, dirs_exist_ok=True) if src.is_dir() else shutil.copy2(src, dst))
def flat(folder, dst):                      # every file of folder (any depth) into dst, keeping out/ and clips/ as folders
    for f in Path(folder).rglob('*'):
        if not f.is_file(): continue
        rel = f.relative_to(folder); parts = rel.parts
        sub = Path(*parts[:-1]) if parts[0] in ('out', 'clips', 'check') else Path()
        put(f, Path(dst) / sub / rel.name)

put(KIT, 'tmp/kitfull')
put(PKG / 'study10/kit_files_as_sealed', 'tmp/kitfull')
put(PKG / 'study10', 'tmp/e10open/res')
X = PKG / 'exploratory'
flat(X / '00_one_channel_search', 'home/claude/onechan')
flat(X / '01_catalogue_replays_and_checks', 'home/claude/e10cat')
put(X / '01_catalogue_replays_and_checks/scripts/capture_hd.py', 'tmp/film/capture_hd.py')
flat(X / '02_cube_of_64', 'home/claude/e10more')
flat(X / '03_refinement_dt_dx', 'home/claude/dtdx')
flat(X / '04_grain', 'home/claude/grain')
flat(X / '05_chaos', 'home/claude/chaos')
flat(X / '06_open_box', 'home/claude/openbox')
for d in ('07_open_space_module', '08_channel_removal', '09_baths', '10_medium_maps', '11_two_channels'):
    flat(X / d, 'home/claude/openspace')
for f in (X / '11_two_channels/data').glob('*_Y027_*'): put(f, f'home/claude/openbox/{f.name}')
put(PKG / 'gliders/build_glider_page.py', 'home/claude/gliderpage/build.py')
put(PKG / 'gliders/website_gliders_folder', 'home/claude/ghp/gliders')

# point the absolute paths of the copies inside ROOT
pat = re.compile(r'(?<![\w./-])/(tmp|home/claude)/')
n = 0
for f in ROOT.rglob('*'):
    if f.suffix in ('.py', '.sh') and f.is_file():
        t = f.read_text(errors='replace'); t2 = pat.sub(lambda m: f'{ROOT.as_posix()}/{m.group(1)}/', t)
        if t2 != t: f.write_text(t2); n += 1
print(f'layout rebuilt under {ROOT}; paths pointed inside it in {n} scripts')
