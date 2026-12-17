"""Big-world clip from a box run: open space, zoomed out. Ghost of the start, the path, a faint grid, the computed box, a scale bar.
Two views: from above (x, y) and from the side (x, z). Distance from the start in cells and in body widths."""
import json, subprocess, sys
from pathlib import Path
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
CODE, B = sys.argv[1], int(sys.argv[2])
H = Path('/home/claude/openbox'); OUTD = H / 'clips'; OUTD.mkdir(exist_ok=True)
z = np.load(H / f'proj_{CODE}_{B}.npz'); PR, OFF, mid = z['proj'], z['off'], int(z['mid'])
path = np.load(H / f'box_{CODE}_{B}.npy')                       # virtual centre, every step
run = [json.loads(l) for l in open(H / 'openbox.jsonl') if json.loads(l)['code'] == CODE and json.loads(l)['mode'] == f'box{B}'][-1]
cat = {e['code']: e for e in json.load(open('/tmp/e10open/res/resultats.json'))['catalogue']}[CODE]
NAME = cat['nom'].rsplit(' (', 1)[0]
FB, FR = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
f_t, f_s, f_m, f_b = ImageFont.truetype(FB, 34), ImageFont.truetype(FR, 22), ImageFont.truetype(FR, 20), ImageFont.truetype(FB, 26)
W, Hh, PW, PH, X0, Y0 = 1920, 1080, 900, 780, 40, 150
VIEWS = [((0, 1), 'seen from above'), ((0, 2), 'seen from the side')]
# world extent per view, from the path, plus the box half-width
lo = path.min(0) - B / 2 - 6; hi = path.max(0) + B / 2 + 6
span = max(max(hi[a] - lo[a] for a in v) * 1.0 for v, _ in VIEWS)
s = min(PW / max(hi[0] - lo[0], 1), min(PH / max(hi[a] - lo[a], 1) for a in (1, 2)))
vmax = np.percentile(PR[:, 0].sum(1), 99.7) + 1e-9
gl = PR[-1, 0].sum(0); m = gl > .05 * gl.max()
width = int(max(m.any(1).sum(), m.any(0).sum()))
def to_px(v, a, ax_i):            # virtual coord -> pixel in panel (horizontal ax_i == 0, vertical flipped)
    return (v - lo[a]) * s if ax_i == 0 else PH - (v - lo[a]) * s
def rgb(img3):
    x = np.clip(np.moveaxis(img3, 0, -1) / vmax * 1.5, 0, 1) ** .6
    return (x * 255).astype(np.uint8)
ghost = []
for vi in range(2):
    g = PR[0, vi].sum(0); m = (g > .15 * g.max()).astype(np.uint8)
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    ghost.append([c[:, 0, :].astype(float) for c in cs])     # box index coords (row = first axis, col = second)
FRD = Path(f'/tmp/bigframes_{CODE}'); FRD.mkdir(exist_ok=True); k = 0
nfr = len(PR)
for f in range(nfr + 30):
    fi = min(f, nfr - 1); t = fi * 20
    canvas = np.full((Hh, W, 3), (21, 15, 14), np.uint8)
    for vi, ((a0, a1), label) in enumerate(VIEWS):
        px0 = X0 + vi * (PW + 40)
        pan = np.full((PH, PW, 3), (30, 22, 20), np.uint8)
        # grid every 10 cells, stronger every 50
        for a, ax_i in ((a0, 0), (a1, 1)):
            for g in range(int(np.floor(lo[a] / 10) * 10), int(hi[a]) + 1, 10):
                p = int(round(to_px(g, a, ax_i))); col = (70, 60, 56) if g % 50 else (100, 88, 82)
                if ax_i == 0 and 0 <= p < PW: pan[:, p] = col
                if ax_i == 1 and 0 <= p < PH: pan[p, :] = col
        # computed box (faint dashed)
        off = OFF[fi]
        bx0, bx1 = to_px(off[a0] - mid, a0, 0), to_px(off[a0] - mid + B, a0, 0)
        by0, by1 = to_px(off[a1] - mid + B, a1, 1), to_px(off[a1] - mid, a1, 1)
        for x in np.arange(bx0, bx1, 12): cv2.line(pan, (int(x), int(by0)), (int(min(x + 6, bx1)), int(by0)), (120, 120, 120), 1); cv2.line(pan, (int(x), int(by1)), (int(min(x + 6, bx1)), int(by1)), (120, 120, 120), 1)
        for y in np.arange(by0, by1, 12): cv2.line(pan, (int(bx0), int(y)), (int(bx0), int(min(y + 6, by1))), (120, 120, 120), 1); cv2.line(pan, (int(bx1), int(y)), (int(bx1), int(min(y + 6, by1))), (120, 120, 120), 1)
        # body: the box projection placed at its virtual position
        img = rgb(PR[fi, vi])                                   # rows = a0, cols = a1
        img = np.flipud(np.transpose(img, (1, 0, 2)))           # rows = a1 (up), cols = a0 (right)
        size = int(round(B * s)); img = cv2.resize(img, (size, size), interpolation=cv2.INTER_LINEAR)[:, :, ::-1]
        x0, y0 = int(round(bx0)), int(round(by0))
        xa, ya, xb, yb = max(x0, 0), max(y0, 0), min(x0 + size, PW), min(y0 + size, PH)
        if xb > xa and yb > ya:
            pan[ya:yb, xa:xb] = np.maximum(pan[ya:yb, xa:xb], img[ya - y0:yb - y0, xa - x0:xb - x0])
        # ghost of the start
        for c in ghost[vi]:
            pts = np.stack([to_px(OFF[0][a0] - mid + c[:, 0], a0, 0), to_px(OFF[0][a1] - mid + c[:, 1], a1, 1)], 1).astype(np.int32)
            cv2.polylines(pan, [pts], True, (235, 235, 235), 1, cv2.LINE_AA)
        # path so far
        P = path[:t + 1]; pts = np.stack([to_px(P[:, a0], a0, 0), to_px(P[:, a1], a1, 1)], 1).astype(np.int32)
        if len(pts) > 1: cv2.polylines(pan, [pts], False, (110, 200, 245), 1, cv2.LINE_AA)
        canvas[Y0:Y0 + PH, px0:px0 + PW] = pan
    im = Image.fromarray(cv2.cvtColor(canvas, cv2.COLOR_BGR2RGB)); d = ImageDraw.Draw(im)
    d.text((X0, 26), f'{NAME} in open space', font=f_t, fill=(240, 240, 246))
    d.text((X0, 74), 'No walls. Only the dashed box around the body is computed; matter that leaves it is no longer followed.', font=f_s, fill=(165, 170, 185))
    for vi, (_, label) in enumerate(VIEWS): d.text((X0 + vi * (PW + 40), 118), label + ' · white outline: where it started · yellow line: its path', font=f_m, fill=(200, 202, 210))
    dist = float(np.linalg.norm(path[t] - path[0]))
    d.text((W - X0, 26), f'step {t:,}', font=f_b, fill=(255, 214, 140), anchor='ra')
    d.text((W - X0, 66), f'{dist:,.0f} cells from the start = {dist / width:.1f} body widths', font=f_s, fill=(255, 214, 140), anchor='ra')
    # scale bar: 20 cells
    L = 20 * s; yb = Y0 + PH + 34
    d.line([(X0, yb), (X0 + L, yb)], fill=(230, 230, 236), width=4); d.text((X0 + L + 12, yb - 13), '20 cells', font=f_m, fill=(230, 230, 236))
    d.text((X0 + L + 120, yb - 13), f'· grid: 10 cells · body about {width} cells wide · computed box {B}³ cells', font=f_m, fill=(165, 170, 185))
    d.text((X0, Hh - 44), 'Rouxel Lenia+ · Study 10 traveller, exploratory open-space run, 16 Dec 2026 · engine unchanged, box re-centred on the body each step', font=f_m, fill=(120, 125, 140))
    im.save(FRD / f'{k:05d}.jpg', quality=90); k += 1
tmp = OUTD / f'{CODE}.tmp.mp4'
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '15', '-i', str(FRD / '%05d.jpg'), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '23',
                '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(tmp)], check=True)
dst = OUTD / f"open_space_{CODE}_{NAME.replace(' ', '_')}.mp4"; tmp.rename(dst)
cv2.imwrite(str(OUTD / f'{CODE}_still.jpg'), cv2.imread(str(FRD / f'{int(nfr * .55):05d}.jpg')))
subprocess.run(['rm', '-rf', str(FRD)]); print(dst, k)
