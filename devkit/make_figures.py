"""Draw every picture of the dev kit's guides. Each figure comes from the kit's own code, so it can be remade.

    python make_figures.py          writes figures/ and agent_writer/figures/   (needs matplotlib; about a minute)

Diagrams are drawn from the text of the guides; pictures of worlds are runs of compare.py and of the example model.
NumPy and Matplotlib only. MIT licence.
"""
import sys
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / 'agent_writer')]
import compare as C                                              # noqa: E402
import example_gray_scott as G                                   # noqa: E402
import math_recipes as R                                         # noqa: E402

INK, MUTED, LINE = '#16202a', '#5a6672', '#c9cfc9'
BLUE, ORANGE, GREEN, PINK, RED, YELLOW = '#0072B2', '#E69F00', '#009E73', '#CC79A7', '#D55E00', '#F0E442'   # colour-blind safe (Okabe-Ito)
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10, 'text.color': INK, 'axes.edgecolor': LINE, 'axes.labelcolor': INK,
                     'xtick.color': MUTED, 'ytick.color': MUTED, 'savefig.dpi': 150, 'savefig.facecolor': 'white', 'figure.facecolor': 'white'})
ROOT, KIT = HERE / 'figures', HERE / 'agent_writer' / 'figures'


def canvas(w, h, xmax, ymax):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, xmax); ax.set_ylim(0, ymax); ax.axis('off')
    return fig, ax


def box(ax, x, y, w, h, title, text='', colour=BLUE, fill=None):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.02,rounding_size=0.12', lw=1.6, ec=colour, fc=fill or 'white'))
    ax.text(x + w / 2, y + h - 0.16, title, ha='center', va='top', weight='bold', fontsize=10.5)
    if text:
        ax.text(x + w / 2, y + h - 0.52, text, ha='center', va='top', fontsize=8.6, color=MUTED, linespacing=1.35)


def arrow(ax, a, b, colour=INK, text='', curve=0.0):
    ax.annotate('', xy=b, xytext=a, arrowprops=dict(arrowstyle='-|>', color=colour, lw=1.4, connectionstyle=f'arc3,rad={curve}'))
    if text:
        ax.text((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 0.14, text, ha='center', fontsize=8.4, color=MUTED)


def cells(ax, values, y, x0=0.0, label='', mark=None, fmt='{:g}', colour=BLUE):
    """A row of cells, one number each: the picture of a 1D world."""
    for i, v in enumerate(values):
        ax.add_patch(Rectangle((x0 + i, y), 1, 1, fc=colour if mark is not None and i in mark else 'white', ec=INK, lw=1.2, alpha=0.9 if mark is None or i not in mark else 0.35))
        ax.add_patch(Rectangle((x0 + i, y), 1, 1, fc='none', ec=INK, lw=1.2))
        ax.text(x0 + i + 0.5, y + 0.5, fmt.format(v), ha='center', va='center', fontsize=10)
    if label:
        ax.text(x0 - 0.2, y + 0.5, label, ha='right', va='center', fontsize=9.5, family='DejaVu Sans Mono')


def save(fig, folder, name):
    folder.mkdir(parents=True, exist_ok=True)
    fig.savefig(folder / name, bbox_inches='tight', pad_inches=0.15)
    plt.close(fig)
    print('  ', (folder / name).relative_to(HERE))


def world(ax, a, title='', vmax=None):
    ax.imshow(a, cmap='magma', vmin=0, vmax=vmax if vmax else (np.percentile(a, 99.5) or a.max() or 1), interpolation='nearest')
    ax.set_xticks([]); ax.set_yticks([])
    if title:
        ax.set_title(title, fontsize=9.5)


# ----------------------------------------------------------------------------- the manual
def method():
    fig, ax = canvas(12, 2.7, 15.6, 3.5)
    steps = [('1. Plan', 'the question,\nthe measure, the test,\nthe seeds, blind codes\nfor the versions', BLUE),
             ('2. Seal', 'SHA-256 of the plan\nand of every file\nthat will run', BLUE),
             ('3. Run', 'records are written\nonce; nobody looks\nat a result yet', GREEN),
             ('4. Measure', 'from the records\nalone, still under\nblind codes; then frozen', GREEN),
             ('5. Open', 'the codes are revealed;\nthe planned test\nis run once, as written', ORANGE)]
    for i, (t, s, c) in enumerate(steps):
        box(ax, 0.15 + i * 3.1, 0.8, 2.7, 2.4, t, s, c)
        if i:
            arrow(ax, (0.15 + i * 3.1 - 0.36, 2.0), (0.15 + i * 3.1 - 0.03, 2.0))
    ax.text(7.8, 0.3, 'The tool refuses to run unsealed, to measure before the runs end, to open altered material, and to open twice.', ha='center', fontsize=9, color=MUTED)
    save(fig, ROOT, 'sealed_method.png')


def confidence():
    fig, ax = canvas(9.5, 4.3, 12, 6.2)
    rungs = [('Built in', 'Matter is conserved: to about 1e-13 in the two sealed demonstration worlds', GREEN, 1.0),
             ('Sealed, blind, replicated', 'Studies 4 and 5: simulated CRISPR raised the effective number of rules\nin 16 of 18 pairs, twice (p = 0.002; corrected p = 0.0005)', GREEN, 1.0),
             ('Sealed, not confirmed', 'Study 6: 12 of 18 pairs, corrected p = 0.31', ORANGE, 0.75),
             ('Pilots, not sealed', 'Comparisons across models, ingredients, the mutation law: leads only', ORANGE, 0.5),
             ('Looked for, not found', 'Gliders, in 27 worlds', RED, 0.3)]
    for i, (t, s, c, strength) in enumerate(rungs):
        y = 5.0 - i * 1.12
        ax.add_patch(Rectangle((0.2, y), 0.28, 0.9, fc=c, ec='none', alpha=0.25 + 0.75 * strength))
        ax.text(0.75, y + 0.88, t, weight='bold', fontsize=10.5, va='top')
        ax.text(0.75, y + 0.52, s, fontsize=8.8, color=MUTED, va='top', linespacing=1.3)
        ax.plot([0.2, 11.8], [y - 0.1, y - 0.1], color=LINE, lw=0.8)
    ax.annotate('', xy=(11.6, 5.9), xytext=(11.6, 0.4), arrowprops=dict(arrowstyle='-|>', color=MUTED, lw=1.2))
    ax.text(11.45, 3.1, 'more confidence', rotation=90, ha='right', va='center', fontsize=8.6, color=MUTED)
    save(fig, ROOT, 'confidence_ladder.png')


def four_models():
    start, times = C.first_world((64, 64), 1), (0, 100, 300)
    fig, axes = plt.subplots(len(C.MODELS), len(times), figsize=(6.2, 8.3))
    for r, cls in enumerate(C.MODELS):
        m, t = cls(start), 0
        for c, stop in enumerate(times):
            while t < stop:
                m.step(); t += 1
            world(axes[r, c], m.field(), f'step {stop}' if r == 0 else '')
        axes[r, 0].set_ylabel(f'{cls.name}\n{"conserves" if cls.conserves else "does not conserve"}', fontsize=9.5)
    fig.suptitle('The same first world, four published rules (teaching versions, 64 x 64, shared settings).\nEach picture is scaled to its own brightest cells.', fontsize=10, y=0.95)
    save(fig, ROOT, 'four_models.png')


def measures():
    start = C.first_world((64, 64), 1)
    m = C.Flow(start)
    for _ in range(150):
        m.step()
    a = m.field()
    n, biggest = C.bodies(a)
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.5))
    world(axes[0], a, 'The matter')
    axes[1].imshow(a > 2 * a.mean(), cmap='gray_r', interpolation='nearest'); axes[1].set_xticks([]); axes[1].set_yticks([])
    axes[1].set_title(f'Above twice the mean: {n} bodies', fontsize=9.5)
    w = np.sort(a.ravel())[::-1].cumsum() / a.sum()
    axes[2].plot(np.arange(1, a.size + 1) / a.size * 100, w * 100, color=BLUE, lw=2)
    axes[2].set_xlabel('% of the cells, fullest first'); axes[2].set_ylabel('% of the matter they hold')
    axes[2].set_title(f'Biggest body: {100 * biggest:.0f} % of the matter', fontsize=9.5)
    axes[2].grid(color=LINE, lw=0.6); axes[2].set_xlim(0, 100); axes[2].set_ylim(0, 100)
    fig.suptitle(f'What the measures look at (Flow, step 150). Contrast = spread / mean = {a.std() / a.mean():.2f}. No unit depends on the model.', fontsize=10, y=1.03)
    fig.subplots_adjust(wspace=0.35)
    save(fig, ROOT, 'measures.png')


# ----------------------------------------------------------------------------- the writer kit
def three_parts():
    fig, ax = canvas(10.5, 4.6, 15, 6.6)
    box(ax, 0.2, 3.6, 4.5, 2.7, '1. Classic development', 'by hand, no AI\n\n0_THE_MATH_IN_PYTHON.md\nmath_recipes.py\nexample and template, commented\n2_CHECK_BY_HAND.md', BLUE)
    box(ax, 5.25, 3.6, 4.5, 2.7, '2. The AI handoff', 'an agent writes the module\n\n1_WRITE_YOUR_MODEL.md\n(the whole brief)\nthe app: paste the math', GREEN)
    box(ax, 10.3, 3.6, 4.5, 2.7, '3. AI engineering', 'tune the writer in a private fork\n\n3_CALIBRATE_THE_WRITER.md\ncalibrate.py\ncalibration cases, with traps', ORANGE)
    box(ax, 1.4, 0.5, 12.2, 2.0, 'check_model.py: the same check for everyone',
        'A. READ the file: scope, card, class, tests. Nothing runs.\nB. RUN it: shape, repeatability, conservation, components, its own tests.\nC. COMPARE: the model with and without each component, same start, same measures.', INK, '#f3f4f0')
    for x in (2.45, 7.5, 12.55):
        arrow(ax, (x, 3.55), (7.5 + (x - 7.5) * 0.45, 2.55))
    ax.text(7.5, 3.02, 'one module: the math of one paper, and nothing else', ha='center', fontsize=9, color=MUTED, style='italic',
            bbox=dict(fc='white', ec='none', pad=2))
    save(fig, KIT, 'three_parts.png')


def anatomy():
    fig, ax = canvas(11, 5.2, 14, 7.4)
    parts = [('The equations', 'at the top of the file, numbered as in the paper', MUTED, 0.9),
             ('CARD', 'paper · implements · left_out · deviations · start\nsettings (value, source) · spaces · written_by\nplain data: read before any code runs', BLUE, 1.8),
             ('class Mine(compare.Model)', 'name · conserves · the settings · COMPONENTS · without = ()\nstep(): one term of the math per line, each behind  if \'its_name\' not in self.without:\nfield(): the array the measures look at', GREEN, 2.0),
             ('TESTS', 'one claim of the paper each  ->  (passed, what was measured)', ORANGE, 1.1)]
    y = 7.45
    for t, s, c, h in parts:
        y -= h + 0.25
        ax.add_patch(Rectangle((0.3, y), 0.22, h, fc=c, ec='none'))
        ax.add_patch(Rectangle((0.3, y), 10.0, h, fc='none', ec=LINE, lw=1))
        ax.text(0.8, y + h - 0.3, t, weight='bold', fontsize=10.5, va='center', family='DejaVu Sans Mono')
        ax.text(0.8, y + (h - 0.45) / 2, s, fontsize=8.6, color=MUTED, va='center', linespacing=1.4)
    notes = [(4.95, 'A4: complete,\nevery setting\nhas a source'), (2.8, 'B4: conserves if it says so\nB5: each switch changes\nthe result'), (1.0, 'B7: they pass')]
    for yy, s in notes:
        ax.text(10.55, yy, s, fontsize=8.4, color=INK, va='center', linespacing=1.35)
    ax.text(0.3, 0.25, 'One file. The rule numbers are those of check_model.py.', fontsize=9, color=MUTED)
    save(fig, KIT, 'module_anatomy.png')


def roll():
    a = np.array([10., 20, 30, 40, 50])
    fig, ax = canvas(9.5, 3.3, 12.3, 4.4)
    cells(ax, R.before(a), 3.0, 4, 'np.roll(a, 1)   = a[i - 1]', mark=[0], colour=ORANGE)
    cells(ax, a, 1.7, 4, 'a', mark=None)
    cells(ax, R.after(a), 0.4, 4, 'np.roll(a, -1)  = a[i + 1]', mark=[4], colour=ORANGE)
    for i in range(5):
        ax.text(4.5 + i, 2.82, f'i = {i}', ha='center', fontsize=7.5, color=MUTED)
    ax.text(9.25, 3.5, 'the last value (50)\ncomes round to the front', fontsize=8.2, color=MUTED, va='center')
    ax.text(9.25, 0.9, 'the first value (10)\ncomes round to the end', fontsize=8.2, color=MUTED, va='center')
    save(fig, KIT, 'recipe_roll.png')


def stencil_and_stability():
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.3), gridspec_kw=dict(width_ratios=[1, 1, 1.6]))
    ax = axes[0]; ax.set_xlim(-0.3, 3.3); ax.set_ylim(-1.2, 2.2); ax.axis('off'); ax.set_title('Laplacian on a line', fontsize=9.5)
    for i, v in enumerate(('+1', '-2', '+1')):
        ax.add_patch(Rectangle((i, 0), 1, 1, fc=BLUE if i == 1 else 'white', ec=INK, alpha=0.35 if i == 1 else 1)); ax.add_patch(Rectangle((i, 0), 1, 1, fc='none', ec=INK))
        ax.text(i + 0.5, 0.5, v, ha='center', va='center', fontsize=12)
    ax.text(1.5, -0.6, 'a[i-1] + a[i+1] - 2 a[i]', ha='center', fontsize=8.6, family='DejaVu Sans Mono', color=MUTED)
    ax = axes[1]; ax.set_xlim(-0.3, 3.3); ax.set_ylim(-0.7, 3.2); ax.axis('off'); ax.set_title('on a plane', fontsize=9.5)
    for (i, j), v in {(1, 1): '-4', (0, 1): '+1', (2, 1): '+1', (1, 0): '+1', (1, 2): '+1'}.items():
        ax.add_patch(Rectangle((i, j), 1, 1, fc=BLUE if v == '-4' else 'white', ec=INK, alpha=0.35 if v == '-4' else 1)); ax.add_patch(Rectangle((i, j), 1, 1, fc='none', ec=INK))
        ax.text(i + 0.5, j + 0.5, v, ha='center', va='center', fontsize=12)
    ax.text(1.5, -0.45, 'the same line of code, one more axis', ha='center', fontsize=8.6, color=MUTED)
    ax = axes[2]
    for d, c, label in ((0.4, GREEN, 'D dt / dx² = 0.4: stable (limit 0.5)'), (0.55, RED, 'D dt / dx² = 0.55: the zigzag grows')):
        a = np.zeros(32); a[16] = 1; a[15] = -0.02
        size = []
        for _ in range(40):
            size.append(abs(a).max()); a = R.euler(a, R.laplacian, d)
        ax.semilogy(size, color=c, lw=2, label=label)
    ax.set_xlabel('steps'); ax.set_ylabel('largest value'); ax.legend(frameon=False, fontsize=8.4); ax.grid(color=LINE, lw=0.6)
    ax.set_title('Diffusion and the size of the step', fontsize=9.5)
    save(fig, KIT, 'recipe_laplacian_stability.png')


def kernel_centre():
    shape, radius = (33, 33), 6
    world_ = np.zeros(shape); world_[10, 12] = 1
    axes_ = [np.minimum(np.arange(n), n - np.arange(n)) for n in shape]
    dist = np.sqrt(sum(g.astype(float) ** 2 for g in np.meshgrid(*axes_, indexing='ij')))
    right = (dist <= radius).astype(float)
    yy, xx = np.mgrid[:33, :33]
    wrong = (np.hypot(yy - 16, xx - 16) <= radius).astype(float)
    conv = lambda k: np.fft.irfftn(np.fft.rfftn(world_) * np.fft.rfftn(k / k.sum()), s=shape, axes=(0, 1))
    fig, axes = plt.subplots(2, 2, figsize=(6.2, 6.4))
    for r, (k, name) in enumerate(((right, 'RIGHT: centred on index 0\n(it wraps round the four corners)'), (wrong, 'WRONG: centred in the middle'))):
        axes[r, 0].imshow(k, cmap='gray_r', interpolation='nearest'); axes[r, 0].set_title('The kernel. ' + name, fontsize=8.8)
        axes[r, 1].imshow(conv(k), cmap='magma', interpolation='nearest')
        axes[r, 1].plot(12, 10, '+', color='white' if r == 0 else YELLOW, ms=12, mew=2)
        axes[r, 1].set_title('What one cell (+) becomes: ' + ('around it' if r == 0 else 'shifted by half the world'), fontsize=8.8)
        for ax in axes[r]:
            ax.set_xticks([]); ax.set_yticks([])
    fig.tight_layout()
    save(fig, KIT, 'recipe_kernel_centre.png')


def in_place_and_transport():
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 3.4))
    for ax in (a1, a2):
        ax.set_xlim(-4.4, 4.6); ax.set_ylim(-0.3, 4.6); ax.axis('off')
    w = np.array([0., 8, 0, 0])
    a1.set_title('Recipe 12. Average each cell with the one before it', fontsize=9.5)
    cells(a1, w, 3.2, 0, 'the old world')
    cells(a1, R.spread_right(w), 1.7, 0, 'RIGHT: from the old world', mark=[1, 2], colour=GREEN)
    cells(a1, R.spread_wrong(w), 0.2, 0, 'WRONG: changed in place', mark=[2, 3], colour=RED)
    m, share = np.array([4., 0, 0, 2]), np.array([0.5, 0, 0, 1.0])
    a2.set_title('Recipe 9. What leaves one cell arrives in the next', fontsize=9.5)
    cells(a2, m, 3.2, 0, 'matter (total 6)')
    cells(a2, share * m, 1.7, 0, 'leaving = share x matter', mark=[0, 3], colour=ORANGE)
    cells(a2, R.move_right(m, share), 0.2, 0, 'new (total 6)', mark=[0, 1], colour=GREEN)
    save(fig, KIT, 'recipe_in_place_and_transport.png')


def one_cell():
    m = G.GrayScott(np.array([0, 0, 0, 1, 1, 0, 0, 0.]))
    u0, v0 = m.u.copy(), m.v.copy(); m.step()
    fig, ax = canvas(10.5, 4.2, 14.5, 5.6)
    cells(ax, u0, 4.3, 2, 'U before', mark=[3], fmt='{:.2f}')
    cells(ax, v0, 3.2, 2, 'V before', mark=[3], fmt='{:.2f}')
    cells(ax, m.u, 1.5, 2, 'U after', mark=[3], fmt='{:.3f}', colour=GREEN)
    cells(ax, m.v, 0.4, 2, 'V after', mark=[3], fmt='{:.3f}', colour=GREEN)
    ax.text(10.5, 4.9, 'Cell 3, by hand', weight='bold', fontsize=10)
    ax.text(10.5, 3.05, 'U:  0.5\n   + 0.104858   spread\n   - 0.031250   reaction\n   + 0.020000   feed\n   = 0.593608', fontsize=8.8, family='DejaVu Sans Mono', va='center')
    ax.text(10.5, 0.95, 'V:  0.25\n   - 0.026214   spread\n   + 0.031250   reaction\n   - 0.025000   removal\n   = 0.230036', fontsize=8.8, family='DejaVu Sans Mono', va='center')
    arrow(ax, (5.5, 3.15), (5.5, 2.55), INK, '')
    ax.text(5.75, 2.85, 'one step', fontsize=8.6, color=MUTED, va='center')
    save(fig, KIT, 'one_cell_by_hand.png')


def variations():
    start, times = C.first_world((64, 64), 1), (0, 50, 500, 2000)
    arms = [('full model', ())] + [(f'without {n}', (n,)) for n in G.GrayScott.COMPONENTS]
    fig, axes = plt.subplots(len(times), len(arms), figsize=(11, 9.0))
    with np.errstate(all='ignore'):
        for c, (label, off) in enumerate(arms):
            m, t = G.GrayScott(start, without=off), 0
            for r, stop in enumerate(times):
                while t < stop:
                    m.step(); t += 1
                v = m.field()
                if np.isfinite(v).all():
                    world(axes[r, c], v, label if r == 0 else '', vmax=0.4)
                else:
                    axes[r, c].set_facecolor('#f3f4f0'); axes[r, c].set_xticks([]); axes[r, c].set_yticks([])
                    axes[r, c].text(0.5, 0.5, 'the numbers\nblow up', transform=axes[r, c].transAxes, ha='center', va='center', color=RED, fontsize=9.5)
                    if r == 0:
                        axes[r, c].set_title(label, fontsize=9.5)
                if c == 0:
                    axes[r, c].set_ylabel(f'step {stop}', fontsize=9.5)
    fig.suptitle('Gray-Scott (the substance V) from the same start, with and without each of its four components. One colour scale.', fontsize=10, y=0.93)
    save(fig, KIT, 'gray_scott_variations.png')


def calibration_loop():
    fig, ax = canvas(10, 4.4, 14, 6.2)
    box(ax, 0.3, 3.7, 3.0, 1.9, 'The brief', '1_WRITE_YOUR_MODEL.md\nchange ONE thing,\ncommit it with the reason', BLUE)
    box(ax, 5.5, 3.7, 3.0, 1.9, 'The agent', 'any frontier model\nbrief + one case\'s math\nseveral runs per case', GREEN)
    box(ax, 10.7, 3.7, 3.0, 1.9, 'Its answers', 'model.py\nor QUESTIONS.md\none folder per case', GREEN)
    box(ax, 10.7, 0.5, 3.0, 1.9, 'calibrate.py', 'one point per\nexpectation met\na line in scores.csv', ORANGE)
    box(ax, 5.5, 0.5, 3.0, 1.9, 'Read the failures', 'brief unclear? example\nmisleading? case unfair?\nwrite the cause down', ORANGE)
    box(ax, 0.3, 0.5, 3.0, 1.9, 'Held-out cases', 'private, never tuned on.\nUsed only to choose\nbetween two versions', RED)
    arrow(ax, (3.4, 4.65), (5.4, 4.65)); arrow(ax, (8.6, 4.65), (10.6, 4.65)); arrow(ax, (12.2, 3.6), (12.2, 2.5))
    arrow(ax, (10.6, 1.45), (8.6, 1.45)); arrow(ax, (5.9, 2.5), (2.9, 3.6))
    ax.plot([3.4, 5.4], [1.45, 1.45], color=RED, lw=1.2, ls=':')
    ax.text(4.4, 1.6, 'never feeds\nthe loop', ha='center', fontsize=8.2, color=RED)
    save(fig, KIT, 'calibration_loop.png')


def scaling():
    """Drawn from scaling_measured.csv: the times printed by `python scale.py bench` on the machine named in SCALING.md."""
    import csv
    rows = list(csv.DictReader(open(HERE / 'scaling_measured.csv', encoding='utf-8')))
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.9), sharey=True)
    for ax, dim in zip(axes, ('2', '3')):
        mine = [r for r in rows if r['dim'] == dim]
        x = [int(r['cells']) for r in mine]
        for key, label, c, mk in (('compare_ms', 'compare.py (NumPy, to be read)', MUTED, 'o'), ('numpy_ms', 'scale.py, NumPy', BLUE, 's'), ('jax_ms', 'scale.py, JAX compiled', GREEN, '^')):
            ax.loglog(x, [float(r[key]) for r in mine], marker=mk, color=c, lw=2, ms=6, label=label)
        ax.loglog(x, [float(mine[0]['numpy_ms']) * v / x[0] for v in x], color=LINE, lw=1, ls='--', label='in proportion to the cells')
        ax.set_title(f'Flow, {dim}D', fontsize=10); ax.set_xlabel('cells in the world'); ax.grid(color=LINE, lw=0.5, which='both', alpha=0.6)
    axes[0].set_ylabel('milliseconds for one step'); axes[0].legend(frameon=False, fontsize=8.4)
    fig.suptitle('Time for one step against the size of the world. One processor with 2 cores, no accelerator.', fontsize=10, y=1.0)
    save(fig, ROOT, 'scaling.png')


def main():
    print('Drawing:')
    for f in (method, confidence, four_models, measures, three_parts, anatomy, roll, stencil_and_stability, kernel_centre,
              in_place_and_transport, one_cell, variations, calibration_loop, scaling):
        f()


if __name__ == '__main__':
    main()
