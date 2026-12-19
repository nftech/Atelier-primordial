"""Build the manual's PDF from manual_en.html and the pictures of outils/captures_manuel.py.

    python outils/manuel/build_manual.py CAPTURES_FOLDER OUT.pdf [--fr]

--fr builds the French manual (manuel_fr.html) from pictures captured in French
(ATELIER_VARIANT=fr python outils/captures_manuel.py CAPTURES_FOLDER). The footer carries the kit's version.

Needs Playwright with its Chromium (pip install playwright; playwright install chromium): a tool for whoever
remakes the manual, not something the Atelier needs to run. `group:TITLE` in the HTML is the picture of the settings
group of that title (captures' live_settings_groups.json).
"""
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
BANK = HERE.parent.parent / 'primordial' / 'data' / 'banque_exemple'
STATE = dict(tient='holds', divise='divides', defait='comes apart', gonfle='swells')
STATES = dict(tient='hold', divise='divide', defait='come apart', gonfle='swell')
KING = dict(plante='plant', champignon='fungus', mangeur='eater')
STATE_FR = dict(tient='tient', divise='se divise', defait='se défait', gonfle='gonfle')
STATES_FR = dict(tient='tiennent', divise='se divisent', defait='se défont', gonfle='gonflent')
KING_FR = dict(plante='plante', champignon='champignon', mangeur='mangeur')


def example_bank(work, fr=False):
    """The example bank's chapter: a summary table, then each kept species' picture with its name and behaviour."""
    import html
    try:
        cat = json.loads((BANK / 'catalogue.json').read_text(encoding='utf-8'))
    except OSError:
        return '<p><i>' + ("La banque d'exemple n'est pas dans ce kit." if fr else 'The example bank is not in this kit.') + '</i></p>'
    (work / 'img' / 'banque').mkdir(parents=True, exist_ok=True)
    kept = [r for r in cat['lignes'] if r.get('dans_la_banque')]
    counts = {}
    for r in kept:
        counts[r['etat']] = counts.get(r['etat'], 0) + 1
    said = lambda e, n: ((STATE_FR if n == 1 else STATES_FR) if fr else (STATE if n == 1 else STATES)).get(e, e)
    box = cat['boite']
    worlds = len({r['monde'] for r in kept})
    if fr:
        out = [f"<p>{len(kept)} espèces, de {worlds} mondes, chacune seule dans une boîte fermée de sa propre physique "
               f"(nue, sans milieu, graine {box['graine']}, {box['pas']} pas). Dans cette boîte : "
               + ', '.join(f'{n} {said(e, n)}' for e, n in sorted(counts.items(), key=lambda x: -x[1])) + '.</p>']
    else:
        out = [f"<p>{len(kept)} species, from {worlds} worlds, each alone in a closed dish of its own physics "
               f"(bare, no medium, seed {box['graine']}, {box['pas']} steps). In that dish: "
               + ', '.join(f'{n} {said(e, n)}' for e, n in sorted(counts.items(), key=lambda x: -x[1])) + '.</p>']
    out.append('<div class="grid4">')
    for r in kept:
        stem = Path(r['fichier']).stem
        src = BANK / 'images' / f'{stem}.png'
        if src.exists():
            shutil.copyfile(src, work / 'img' / 'banque' / f'{stem}.png')
        king = '+'.join((KING_FR if fr else KING).get(k, k) for k in str(r['regne']).split('+'))
        if fr:
            moved = f", a bougé de {r['deplacement']} cases" if r.get('deplacement') else ''
            beat = f", bat tous les {r['battement']} pas" if r.get('battement') else ''
            bodies = f"{r['corps']} corps"
        else:
            moved = f", moved {r['deplacement']} cells" if r.get('deplacement') else ''
            beat = f", beats every {r['battement']} steps" if r.get('battement') else ''
            bodies = f"{r['corps']} bod{'y' if r['corps'] == 1 else 'ies'}"
        out.append(f"<figure><img src=\"img/banque/{html.escape(stem)}.png\"><figcaption><b><i>{html.escape(r['nom'])}</i></b><br>"
                   f"{html.escape(str(r['monde']))} · {king}<br>{(STATE_FR if fr else STATE).get(r['etat'], r['etat'])}, {bodies}{moved}{beat}"
                   f"</figcaption></figure>")
    out.append('</div>')
    return '\n'.join(out)


def main(captures, out, fr=False):
    sys.path.insert(0, str(HERE.parent.parent))
    from primordial import VERSION
    captures, out = Path(captures), Path(out)
    work = Path(tempfile.mkdtemp(prefix='manual_'))
    shutil.copytree(captures, work / 'img')
    shutil.copyfile(HERE.parent.parent / 'primordial' / 'data' / 'icone' / 'atelier_primordial.png', work / 'img' / 'icone.png')
    groups = {title: name for title, name in json.loads((captures / 'live_settings_groups.json').read_text(encoding='utf-8'))}
    html = (HERE / ('manuel_fr.html' if fr else 'manual_en.html')).read_text(encoding='utf-8')
    missing = []

    def group(m):
        name = groups.get(m.group(1))
        if name is None:
            missing.append(m.group(1))
            return 'src=""'
        return f'src="img/{name}.png"'
    html = re.sub(r'src="group:([^"]+)"', group, html)
    html = html.replace('__EXAMPLE_TABLE__', example_bank(work, fr))
    for src in re.findall(r'src="img/([^"]+)"', html):
        if not (work / 'img' / src).exists():
            missing.append(src)
    (work / 'manual.html').write_text(html, encoding='utf-8')
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto((work / 'manual.html').as_uri())
        page.wait_for_load_state('networkidle')
        page.pdf(path=str(out), format='A4', print_background=True, display_header_footer=True,
                 header_template='<div></div>',
                 footer_template='<div style="font-size:8px;color:#888;width:100%;text-align:center;font-family:DejaVu Sans,Arial">'
                                 f'Atelier primordial {VERSION} · ' + ('Manuel d’utilisation' if fr else 'User manual')
                                 + ' · <span class="pageNumber"></span> / <span class="totalPages"></span></div>',
                 margin=dict(top='16mm', bottom='18mm', left='15mm', right='15mm'))
        browser.close()
    print(out, 'missing:', missing or 'none')


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    main(args[0], args[1], fr='--fr' in sys.argv)
