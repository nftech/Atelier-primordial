"""Builds the glider page of the website and its folder of views, from gliders.json and the rendered clips.
  python build.py OUTDIR      writes OUTDIR/gliders.html and OUTDIR/gliders/<name>/..."""
import html, json, re, shutil, sys
from pathlib import Path

OUT = Path(sys.argv[1]); HERE = Path(__file__).parent
G = json.load(open(HERE / 'gliders.json'))
SRC = {
    'run.mp4': '/home/claude/e10cat/clips/Study10_{code}_{under}.mp4',
    'run.jpg': '/home/claude/e10cat/clips/{code}_still.jpg',
    'refinement.mp4': '/home/claude/dtdx/clips/dt_dx_{code}_{under}.mp4',
    'refinement.jpg': '/home/claude/dtdx/clips/{code}_p1.jpg',
    'open-space.mp4': '/home/claude/openbox/clips/open_space_3D_{code}_{under}.mp4',
    'open-space.jpg': '/home/claude/openbox/clips/{code}_persp_b.jpg',
    'open-space-blue-medium.mp4': '/home/claude/openbox/clips/open_space_3D_{code}m_{under}.mp4',
    'open-space-blue-medium.jpg': '/home/claude/openbox/clips/{code}m_persp_b.jpg',
}
NICK = {'Y015': 'var. cyanescens'}
ORDER = ['holds', 'space', 'space+wrap', 'time', 'grid', 'fragmenting']
KIND = {
    'holds': ('Holds when time and space are refined', 'Tient quand le temps et l’espace sont affinés'),
    'space': ('Holds when space is refined, not time', 'Tient quand l’espace est affiné, pas le temps'),
    'space+wrap': ('Holds when space is refined, but needs the small wrapped world', 'Tient quand l’espace est affiné, mais a besoin du petit monde refermé'),
    'time': ('Holds when time is refined, not space', 'Tient quand le temps est affiné, pas l’espace'),
    'grid': ('A grid artefact: stops when time or space is refined', 'Un artefact de la grille : s’arrête quand le temps ou l’espace est affiné'),
    'fragmenting': ('Fragmenting worlds, not single bodies', 'Des mondes qui se fragmentent, pas des corps uniques'),
}
VIEW = {
    'run.mp4': ('The sealed run', 'L’essai scellé'),
    'refinement.mp4': ('Refinement test: reference, half the time step, finer grid', 'Test de raffinement : référence, pas de temps divisé par deux, grille plus fine'),
    'open-space.mp4': ('Open space, in perspective', 'Espace ouvert, en perspective'),
    'open-space-blue-medium.mp4': ('Open space with a thin blue medium', 'Espace ouvert avec un milieu bleu fin'),
}

def slug(name): return re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')
def num(x, fr, d=1):
    if not isinstance(x, float): return str(x)
    s = f'{x:,.{d}f}'
    return s.replace(',', ' ').replace('.', ',') if fr else s

# copy the views into gliders/<slug>/
(OUT / 'gliders').mkdir(parents=True, exist_ok=True)
for g in G:
    d = OUT / 'gliders' / slug(g['name']); d.mkdir(exist_ok=True); g['slug'] = slug(g['name']); g['views'] = []
    for dst, pat in SRC.items():
        p = Path(pat.format(code=g['code'], under=g['name'].replace(' ', '_')))
        if p.exists():
            shutil.copyfile(p, d / dst)
            if dst.endswith('.mp4'): g['views'].append(dst)
json.dump([{k: v for k, v in g.items() if k not in ('views',)} for g in G], open(OUT / 'gliders' / 'gliders.json', 'w'), indent=1, ensure_ascii=False)

def facts(g, fr):
    t = (lambda en, f: f if fr else en)
    ch = t(f"{g['channels']} channel" + ('s' if g['channels'] > 1 else ''), f"{g['channels']} canal" if g['channels'] == 1 else f"{g['channels']} canaux")
    rows = [
        (t('Sealed run', 'Essai scellé'), f"{num(g['distance'], fr)} " + t('cells', 'cases') + f" · {t('straightness', 'rectitude')} {num(float(g['straightness']), fr, 2)}"),
        (t('Half the time step', 'Pas de temps / 2'), f"{num(g['half_dt']['distance'], fr)} " + t('cells', 'cases') + ' · ' + (t('travels', 'voyage') if g['half_dt']['travels'] else t('stops', 's’arrête'))),
        (t('Grid 1.5× finer', 'Grille 1,5× plus fine'), f"{num(g['finer_grid']['distance'], fr)} " + t('cells', 'cases') + ' · ' + (t('travels', 'voyage') if g['finer_grid']['travels'] else t('stops', 's’arrête'))),
    ]
    if 'cube64' in g: rows.append((t('Cube twice as wide', 'Cube deux fois plus large'), f"{num(g['cube64']['distance'], fr)} " + t('cells', 'cases')))
    if 'open_space' in g: rows.append((t('Open space', 'Espace ouvert'), f"{num(g['open_space']['distance'], fr)} " + t('cells', 'cases')))
    rows.append((t('Flicker', 'Scintillement'), t('two-step ratio ', 'rapport à deux pas ') + num(float(g['replay']['two_step_ratio']), fr, 2) + t(' (2 = smooth)', ' (2 = lisse)')))
    if g['pieces']['end'] > 1 or g['pieces']['max'] > 1:
        pc = g['pieces']; extra = t(f", up to {pc['max']}", f", jusqu’à {pc['max']}") if pc['max'] > max(pc['start'], pc['end']) else ''
        rows.append((t('Separate pieces in the world, start → end', 'Morceaux séparés dans le monde, début → fin'), f"{pc['start']} → {pc['end']}{extra}"))
    rows.append((t('Replay on another computer', 'Rejeu sur un autre ordinateur'), t('identical', 'identique') if g['replay']['exact'] else t(f"differs ({num(g['replay']['distance'], fr)} cells)", f"diffère ({num(g['replay']['distance'], fr)} cases)")))
    body = ''.join(f'<tr><th>{html.escape(a)}</th><td>{html.escape(b)}</td></tr>' for a, b in rows)
    return f'<p class="meta">{g["code"]} · {ch} · {num(g["speed"], fr)} ' + t('cells per 1,000 steps', 'cases pour 1 000 pas') + f' · {g["cells"]} ' + t('cells in size', 'cases de taille') + f'</p><table class="facts">{body}</table>'

def card(g, fr):
    i = 1 if fr else 0
    name = g['name'] + (f' {NICK[g["code"]]}' if g['code'] in NICK else '')
    vids = ''
    for v in g['views']:
        poster = v.replace('.mp4', '.jpg')
        vids += (f'<figure><video controls preload="none" playsinline poster="gliders/{g["slug"]}/{poster}" aria-label="{html.escape(name)}: {html.escape(VIEW[v][i])}">'
                 f'<source src="gliders/{g["slug"]}/{v}" type="video/mp4"></video><figcaption>{html.escape(VIEW[v][i])}</figcaption></figure>')
    return f'<article class="glider" id="{g["slug"]}{"-fr" if fr else ""}"><h3>{html.escape(name)}</h3>{facts(g, fr)}<div class="views">{vids}</div></article>'

def overview(fr):
    t = (lambda en, f: f if fr else en)
    rows = ''
    for k in ORDER:
        for g in [x for x in G if x['kind'] == k]:
            name = g['name'] + (f' {NICK[g["code"]]}' if g['code'] in NICK else '')
            yes, no = '✓', '·'
            rows += (f'<tr><td class="l"><a href="#{g["slug"]}{"-fr" if fr else ""}">{html.escape(name)}</a></td><td>{g["channels"]}</td><td>{num(g["distance"], fr)}</td>'
                     f'<td>{yes if g["half_dt"]["travels"] else no}</td><td>{yes if g["finer_grid"]["travels"] else no}</td><td class="l">{html.escape(KIND[k][1 if fr else 0])}</td></tr>')
    return (f'<table class="over"><thead><tr><th class="l">{t("Traveller", "Voyageur")}</th><th>{t("Channels", "Canaux")}</th><th>{t("Cells travelled", "Cases parcourues")}</th>'
            f'<th>{t("dt / 2", "dt / 2")}</th><th>{t("Finer grid", "Grille plus fine")}</th><th class="l">{t("What it is", "Ce que c’est")}</th></tr></thead><tbody>{rows}</tbody></table>')

def sections(fr):
    out = ''
    for k in ORDER:
        gs = [x for x in G if x['kind'] == k]
        if gs: out += f'<h2>{html.escape(KIND[k][1 if fr else 0])}</h2>' + ''.join(card(g, fr) for g in gs)
    return out

EN = f'''<div class="L en" lang="en">
<p class="by"><a href="./">Atelier primordial</a> · Sébastien Rouxel · 16 December 2026</p>
<h1>3D gliders</h1>
<p class="lead">Fourteen bodies that travel on their own, found in random worlds of a 3D mass-conserving model of the Flow-Lenia family, and the tests that sort the robust ones from the grid artefacts.</p>
<nav><a href="./#gliders">Back to the main page</a><a href="#how">How they were found</a><a href="#tests">The tests</a><a href="#all">All fourteen</a><a href="gliders/gliders.json">The numbers (JSON)</a></nav>
<h2 id="how">How they were found</h2>
<p>Study 10 was <a href="https://doi.org/10.5281/zenodo.25197973">registered before it ran</a>, then run blind on 286 worlds. In random worlds, a smooth ball of matter became a body that travels on its own in 12 of 80 worlds with three channels, against 2 of 160 with one channel (p = 0.00005). These fourteen travellers are the catalogue of that study. Its full results are not published yet.</p>
<p>To our knowledge, Thalia indigans var. cyanescens and Itheoma chlorula may be the first documented gliders that hold under refinement in a 3D mass-conserving model of the Flow-Lenia family. Bert Chan's Lenia already has 3D creatures that move; what is new here is the conserved matter, and the tests below.</p>
<h2 id="tests">The tests</h2>
<p>A grid model can make things move that a smooth flow would not. Each traveller was run again from the same start in settings that refine the model, over the same span of time:</p>
<ul>
<li><strong>Half the time step</strong> (dt 0.1 instead of 0.2): finer time.</li>
<li><strong>A grid 1.5 times finer</strong>, with kernels 1.5 times wider: finer space.</li>
<li><strong>A cube twice as wide</strong>, and <strong>open space</strong>: no walls, only a box around the body is computed. Does it need the small world that wraps around?</li>
<li><strong>Flicker</strong>: how much matter jumps back and forth on a two-step beat. A ratio near 2 means smooth drift; near 0 means the body moves by flickering.</li>
</ul>
<p class="note">These checks were made after the study was opened, with one run per setting. They are exploratory; a sealed test is planned. The engine is Rouxel Lenia+, built on Lenia (Bert Chan) and Flow-Lenia (Plantec and colleagues). Nothing here is declared alive.</p>
<h2 id="all">All fourteen</h2>
{overview(False)}
{sections(False)}
<footer>Atelier primordial · Sébastien Rouxel, independent researcher, France. Every view on this page is in the <a href="gliders/">gliders folder</a>, one folder per traveller. This page sets no cookie and collects nothing about you: visits and downloads are counted anonymously with GoatCounter.</footer>
</div>
'''
FR = f'''<div class="L fr" lang="fr">
<p class="by"><a href="./">Atelier primordial</a> · Sébastien Rouxel · 16 décembre 2026</p>
<h1>Planeurs 3D</h1>
<p class="lead">Quatorze corps qui voyagent tout seuls, trouvés dans des mondes tirés au hasard d’un modèle 3D de la famille Flow-Lenia qui conserve la matière, et les tests qui séparent les robustes des artefacts de la grille.</p>
<nav><a href="./#gliders-fr">Retour à la page principale</a><a href="#how-fr">Comment ils ont été trouvés</a><a href="#tests-fr">Les tests</a><a href="#all-fr">Les quatorze</a><a href="gliders/gliders.json">Les nombres (JSON)</a></nav>
<h2 id="how-fr">Comment ils ont été trouvés</h2>
<p>L’étude 10 a été <a href="https://doi.org/10.5281/zenodo.25197973">enregistrée avant d’être lancée</a>, puis menée à l’aveugle sur 286 mondes. Dans des mondes tirés au hasard, une boule lisse de matière est devenue un corps qui voyage tout seul dans 12 mondes sur 80 avec trois canaux, contre 2 sur 160 avec un seul canal (p = 0,00005). Ces quatorze voyageurs forment le catalogue de cette étude. Ses résultats complets ne sont pas encore publiés.</p>
<p>À notre connaissance, Thalia indigans var. cyanescens et Itheoma chlorula sont peut-être les premiers planeurs documentés qui tiennent au raffinement dans un modèle 3D de la famille Flow-Lenia qui conserve la matière. Le Lenia de Bert Chan a déjà des créatures 3D qui se déplacent ; ce qui est nouveau ici, c’est la matière conservée, et les tests ci-dessous.</p>
<h2 id="tests-fr">Les tests</h2>
<p>Un modèle sur grille peut faire bouger des choses qu’un écoulement lisse ne ferait pas bouger. Chaque voyageur a été relancé du même départ dans des réglages qui affinent le modèle, sur la même durée :</p>
<ul>
<li><strong>Un pas de temps divisé par deux</strong> (dt 0,1 au lieu de 0,2) : un temps plus fin.</li>
<li><strong>Une grille 1,5 fois plus fine</strong>, avec des noyaux 1,5 fois plus larges : un espace plus fin.</li>
<li><strong>Un cube deux fois plus large</strong>, et <strong>l’espace ouvert</strong> : sans murs, seule une boîte autour du corps est calculée. A-t-il besoin du petit monde qui se referme sur lui-même ?</li>
<li><strong>Le scintillement</strong> : la part de matière qui va et vient sur un rythme de deux pas. Un rapport proche de 2 veut dire une dérive lisse ; proche de 0, le corps avance en scintillant.</li>
</ul>
<p class="note">Ces vérifications ont été faites après l’ouverture de l’étude, avec un seul essai par réglage. Elles sont exploratoires ; un test scellé est prévu. Le moteur est Rouxel Lenia+, construit sur Lenia (Bert Chan) et Flow-Lenia (Plantec et ses collègues). Rien ici n’est déclaré vivant. Les vidéos sont en anglais.</p>
<h2 id="all-fr">Les quatorze</h2>
{overview(True)}
{sections(True)}
<footer>Atelier primordial · Sébastien Rouxel, chercheur indépendant, France. Chaque vue de cette page est dans le <a href="gliders/">dossier des planeurs</a>, un dossier par voyageur. Cette page ne pose aucun cookie et ne collecte rien sur vous : les visites et les téléchargements sont comptés anonymement avec GoatCounter.</footer>
</div>
'''
tpl = Path('/home/claude/ghp/about.html').read_text(encoding='utf-8')
head, rest = tpl.split('</style>', 1)
head = head.replace('<title>About Sébastien Rouxel · Atelier primordial</title>', '<title>3D gliders · Atelier primordial</title>')
head = re.sub(r'<meta name="description" content="[^"]*">', '<meta name="description" content="Fourteen 3D gliders of the Atelier primordial, a mass-conserving model of the Flow-Lenia family, with refinement and open-space tests.">', head)
head += '''.glider{border-top:1px solid var(--line);padding-top:1rem;margin-top:1.5rem}
.glider h3{font-size:1.25rem;margin:0 0 .2rem}
.meta{color:var(--soft);font-size:.92rem;margin:.1rem 0 .6rem}
table.facts{font-size:.88rem;margin:.4rem 0 .8rem}table.facts th{text-align:left;font-weight:500;color:var(--soft);padding-right:1.2rem}table.facts td{text-align:left}
table.over{width:100%;font-size:.88rem}table.over th{white-space:nowrap}table.over .l{text-align:left}table.over th{font-weight:600}
.views{display:grid;gap:1rem;grid-template-columns:1fr 1fr}@media (max-width:40rem){.views{grid-template-columns:1fr}}
.views figure{margin:0}.views video{width:100%;aspect-ratio:16/9;object-fit:contain;border-radius:10px;background:#000;display:block}
main{max-width:58rem}
'''
head = head
meta = rest.split('<body>', 1)[0]
meta = meta.replace('about.html', 'gliders.html').replace('About Sébastien Rouxel · Atelier primordial', '3D gliders · Atelier primordial').replace('Independent researcher and founder: the Atelier primordial and uibos.', 'Fourteen 3D gliders, and the tests that sort the robust ones from the grid artefacts.').replace('world.jpg', 'gliders/thalia-indigans/open-space.jpg')
script = tpl[tpl.index('<script>'):]
langbar = '<div class="langbar" role="navigation" aria-label="Language"><a href="?lang=en" data-set="en" lang="en">English</a><a href="?lang=fr" data-set="fr" lang="fr">Français</a></div>\n'
page = head + '</style>' + meta + '<body>\n<main>\n' + langbar + EN + FR + '</main>\n' + script
(OUT / 'gliders.html').write_text(page, encoding='utf-8')
print('page', len(page), 'views', sum(len(g['views']) for g in G))
