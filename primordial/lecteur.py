"""The universal player (1.29): one HTML page that plays recorded runs (runs.py) on any computer or phone, with no
installation and no network. It uses the same light as the Atelier's own views (data/eclat.glsl).

  python -m primordial lecteur                      the empty player: drop .atelier files or a whole folder on it
  python -m primordial lecteur FILES or FOLDERS     a page with these runs inside: one file to open, send or host
  --sortie FILE.html · --titre TEXT · --ouvrir      where, its title, and open it when it is written

A page holds 100 MB of runs at most (phones); more are shared among several pages, _1, _2… The website's player is not
touched by any of this. Nothing here is declared alive."""
import base64
import html
import json
from pathlib import Path

DATA = Path(__file__).resolve().parent / 'data'
MOST = 100_000_000


def _write(files, out, title):
    from .runs import read_header
    t = (DATA / 'lecteur_universel.html').read_text(encoding='utf-8')
    heads = []
    for f in files:
        h = read_header(f)
        h.pop('_debut')
        heads.append(dict(n=h['n'], fiche=h.get('fiche') or {}))       # the page reads the rest from the run itself
    safe = json.dumps(heads, ensure_ascii=False).replace('<', '\\u003c')
    parts = {'TITLE': html.escape(title), 'TITLE_JS': json.dumps(title)[1:-1].replace("'", "\\'").replace('<', '\\u003c'), 'RUNS': safe,
             'SHADER': (DATA / 'eclat.glsl').read_text(encoding='utf-8')}
    before, after = t.split('%%DATA%%')
    for k, v in parts.items():
        before, after = before.replace(f'%%{k}%%', v), after.replace(f'%%{k}%%', v)
    tmp = Path(out).with_suffix('.tmp')
    tmp.parent.mkdir(parents=True, exist_ok=True)
    with open(tmp, 'w', encoding='utf-8') as w:                        # run by run: a page never sits whole in memory
        w.write(before)
        for k, f in enumerate(files):
            w.write(f'<script type="text/plain" id="run-{k}">')
            w.write(base64.b64encode(Path(f).read_bytes()).decode('ascii'))
            w.write('</script>\n')
        w.write(after)
    tmp.replace(out)
    return Path(out)


def pages(files, out, title='Atelier primordial', most=MOST):
    """The page, or the pages when the runs weigh more than one should. Returns their paths."""
    out, groups, size = Path(out), [[]], 0
    for f in map(Path, files):
        s = f.stat().st_size
        if groups[-1] and size + s > most:
            groups.append([])
            size = 0
        groups[-1].append(f)
        size += s
    if len(groups) == 1:
        return [_write(groups[0], out, title)]
    return [_write(g, out.with_name(f'{out.stem}_{i + 1}.html'), f'{title} {i + 1}/{len(groups)}') for i, g in enumerate(groups)]


def find(places):
    """The run files among these files and folders, in the order given."""
    out = []
    for p in map(Path, places):
        out += sorted(p.rglob('*.atelier')) if p.is_dir() else [p]
    return out


def main(args):
    import argparse
    p = argparse.ArgumentParser(prog='lecteur', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('quoi', nargs='*')
    p.add_argument('--sortie')
    p.add_argument('--titre', default='Atelier primordial')
    p.add_argument('--ouvrir', action='store_true')
    a = p.parse_args(args)
    from .lots import folder
    files = find(a.quoi)
    if a.quoi and not files:
        print('Aucun fichier .atelier. / No .atelier file.')
        return 1
    out = Path(a.sortie) if a.sortie else folder() / ('lecteur.html' if not files else 'runs.html')
    got = pages(files, out, a.titre)
    for f in got:
        print('→', f, f'({f.stat().st_size / 1e6:.1f} Mo)')
    if a.ouvrir:
        import webbrowser
        webbrowser.open(got[0].resolve().as_uri())
    return 0
