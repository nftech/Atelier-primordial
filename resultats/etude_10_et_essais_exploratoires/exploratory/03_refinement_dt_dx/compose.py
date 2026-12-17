"""Side-by-side clip: reference | half time step | finer grid. Part 1: the run, every 20 reference steps (3D view).
Part 2: every single step over 40 reference steps, a slice through the body. Step and time on every frame."""
import json, subprocess, sys
from pathlib import Path
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
CODE = sys.argv[1]; OUT = Path('/home/claude/dtdx/out'); CLIPS = Path('/home/claude/dtdx/clips'); CLIPS.mkdir(exist_ok=True)
cat = {e['code']: e for e in json.load(open('/tmp/e10open/res/resultats.json'))['catalogue']}[CODE]
NAME = cat['nom'].rsplit(' (', 1)[0]
MODES = ['ref', 'half', 'fine']
TITLE = {'ref': 'reference: dt 0.2, grid 32', 'half': 'half the time step: dt 0.1, grid 32', 'fine': 'finer grid: dt 0.2, grid 48, kernels ×1.5'}
info = {m: json.load(open(OUT / f'{CODE}_{m}' / 'info.json')) for m in MODES}
FB, FR = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
f_t, f_s, f_m, f_b = ImageFont.truetype(FB, 34), ImageFont.truetype(FR, 22), ImageFont.truetype(FR, 20), ImageFont.truetype(FB, 26)
W, H, P, X0, Y0 = 1920, 1080, 600, 30, 170
xs = [X0 + i * (P + 30) for i in range(3)]

def frame(panels, title, sub, tline, steps, notes):
    im = Image.new('RGB', (W, H), (14, 15, 21)); d = ImageDraw.Draw(im)
    d.text((X0, 28), title, font=f_t, fill=(240, 240, 246)); d.text((X0, 78), sub, font=f_s, fill=(165, 170, 185))
    for i, m in enumerate(MODES):
        d.text((xs[i], 128), TITLE[m], font=f_m, fill=(220, 222, 230))
        im.paste(Image.fromarray(cv2.cvtColor(panels[i], cv2.COLOR_BGR2RGB)), (xs[i], Y0))
        d.text((xs[i], Y0 + P + 12), f'its own step {steps[i]:,}', font=f_m, fill=(165, 170, 185))
        d.text((xs[i], Y0 + P + 42), notes[i], font=f_m, fill=(165, 170, 185))
    d.text((W - X0, 28), tline, font=f_b, fill=(255, 214, 140), anchor='ra')
    d.text((X0, H - 48), 'Rouxel Lenia+ · Study 10 catalogue, exploratory replay after opening, 16 Dec 2026 · same start in every panel', font=f_m, fill=(120, 125, 140))
    return cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR)

notes = [f"matter moving per step {info[m]['moved']*100:.0f}% · two-step ratio {info[m]['ratio']:.2f}" for m in MODES]
FR_DIR = Path(f'/tmp/frames_{CODE}'); FR_DIR.mkdir(exist_ok=True); k = 0
# part 1: the run
nf = min(info[m]['frames'] for m in MODES)
for j in range(nf):
    pans = []
    for m in MODES:
        img = cv2.imread(str(OUT / f'{CODE}_{m}' / 'v3d' / f'{j:05d}.jpg'))[160:920, 580:1340]
        pans.append(cv2.resize(img, (P, P), interpolation=cv2.INTER_AREA))
    steps = [int(round(j * info[m]['every3d'])) for m in MODES]
    cv2.imwrite(str(FR_DIR / f'{k:05d}.jpg'), frame(pans, f'{NAME}: does it still travel when time or space is refined?',
        'The whole run, one picture every 20 reference steps. Each panel is the same start over the same span of time.',
        f't = {j * 20:,} reference steps', steps, notes)); k += 1
# hold the last frame 1 s
for _ in range(30):
    cv2.imwrite(str(FR_DIR / f'{k:05d}.jpg'), cv2.imread(str(FR_DIR / f'{k-1:05d}.jpg'))); k += 1
# part 2: every step, a slice through the body
win = {m: np.load(OUT / f'{CODE}_{m}' / 'window.npz') for m in MODES}
half_cells = 12
def slice_img(m, idx):
    s = win[m]['slices'][idx]; n = s.shape[1]; c = n // 2; h = int(round(half_cells * info[m]['scale']))
    a = s[:, c - h:c + h, c - h:c + h]
    vmax = np.percentile(win[m]['slices'].sum(1), 99.9) + 1e-9
    if a[1:].max() < 1e-6:                                   # one channel: brightness only
        g = np.clip(a[0] / vmax, 0, 1) ** .7; rgb = np.stack([g, g * .85, g * .6], -1)
    else:
        rgb = np.clip(np.moveaxis(a, 0, -1) / vmax * 1.6, 0, 1) ** .7
    img = (rgb[:, :, ::-1] * 255).astype(np.uint8)
    return cv2.resize(img, (P, P), interpolation=cv2.INTER_NEAREST)
tgrid = np.arange(1500, 1540, .25)
for t in tgrid:
    pans, steps = [], []
    for m in MODES:
        times = win[m]['times']; idx = int(np.searchsorted(times, t + 1e-9) - 1); idx = max(idx, 0)
        pans.append(slice_img(m, idx)); steps.append(int(round(times[idx] * info[m]['F'])))
    cv2.imwrite(str(FR_DIR / f'{k:05d}.jpg'), frame(pans, f'{NAME}: every single step, slowed down',
        'A slice through the body, 24 reference cells wide. Each square is one cell; a panel changes picture at each of its own steps.',
        f't = {t:,.2f} reference steps', steps, notes)); k += 1
tmp = CLIPS / f'{CODE}.tmp.mp4'
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '20', '-i', str(FR_DIR / '%05d.jpg'), '-c:v', 'libx264', '-preset', 'veryfast',
                '-crf', '23', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(tmp)], check=True)
dst = CLIPS / f"dt_dx_{CODE}_{NAME.replace(' ', '_')}.mp4"; tmp.rename(dst)
cv2.imwrite(str(CLIPS / f'{CODE}_p1.jpg'), cv2.imread(str(FR_DIR / f'{nf*2//3:05d}.jpg')))
cv2.imwrite(str(CLIPS / f'{CODE}_p2.jpg'), cv2.imread(str(FR_DIR / f'{k-80:05d}.jpg')))
print(dst, k, 'frames')
