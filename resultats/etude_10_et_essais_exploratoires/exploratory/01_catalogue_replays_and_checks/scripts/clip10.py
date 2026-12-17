"""One clip per traveller from the captured frames: name, numbers, a faint trail, the step."""
import json, subprocess, sys
from pathlib import Path
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
REP = {j['code']: j for j in map(json.loads, open('/home/claude/e10cat/robust.jsonl')) if j['mode'] == 'replay'}
CAT = {e['code']: e for e in json.loads(open('/tmp/e10open/res/resultats.json').read())['catalogue']}
F = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'; FB = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
f1, f2, f3 = ImageFont.truetype(FB, 40), ImageFont.truetype(F, 26), ImageFont.truetype(F, 22)
OUTD = Path('/home/claude/e10cat/clips'); OUTD.mkdir(exist_ok=True)
for code in sys.argv[1:]:
    e = CAT[code]; CAP = Path('/home/claude/e10cat/cap') / code
    steps = json.loads((CAP / 'steps.json').read_text())['steps']
    FR = Path(f'/tmp/clipframes_{code}'); FR.mkdir(exist_ok=True)
    name = e['nom'].rsplit(' (', 1)[0]
    ch = 'one channel' if e['voies'] == 1 else 'three channels'
    sub = f"{ch} · {e['vitesse']:.1f} cells per 1,000 steps · {e['cases']} cells · straightness {e['rectitude']:.2f}"
    trail = None
    for i, s in enumerate(steps):
        img = cv2.imread(str(CAP / f'{i:05d}.jpg'))[220:980, 560:1320]
        f = img.astype(np.float32)
        trail = f if trail is None else np.maximum(f, trail * 0.96)
        img = np.maximum(img, (trail * 0.4).astype(np.uint8))
        img = cv2.resize(img, (1080, 1080), interpolation=cv2.INTER_CUBIC)
        img[:150] = (img[:150] * 0.3).astype(np.uint8); img[975:] = (img[975:] * 0.3).astype(np.uint8)
        im = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)); d = ImageDraw.Draw(im)
        d.text((40, 30), f'{name} ({code})', font=f1, fill=(240, 240, 246))
        d.text((40, 86), sub, font=f3, fill=(170, 175, 190))
        if abs(REP[code]['distance'] - e['distance']) > .5:
            img2 = np.array(im); img2[880:975] = (img2[880:975] * 0.3).astype(np.uint8); im = Image.fromarray(img2); d = ImageDraw.Draw(im)
            d.text((40, 890), f"Replayed on another computer: {REP[code]['distance']:.1f} cells travelled, {e['distance']:.1f} in the sealed run.", font=f3, fill=(255, 205, 120))
            d.text((40, 922), 'Tiny rounding differences grow over 3,000 steps: same start, different path.', font=f3, fill=(255, 205, 120))
        d.text((40, 1000), 'Rouxel Lenia+ · cube of 32, faces join', font=f3, fill=(170, 175, 190))
        d.text((1040, 1000), f'step {s:,}', font=f2, fill=(222, 224, 232), anchor='ra')
        im.save(FR / f'{i:05d}.jpg', quality=92)
    tmp = OUTD / f'{code}.tmp.mp4'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '30', '-i', str(FR / '%05d.jpg'), '-c:v', 'libx264',
                    '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', str(tmp)], check=True)
    fname = f"Study10_{code}_{name.replace(' ', '_')}.mp4"
    tmp.rename(OUTD / fname)
    cv2.imwrite(str(OUTD / f'{code}_still.jpg'), cv2.imread(str(FR / f'{len(steps) * 2 // 3:05d}.jpg')))
    print(code, fname, len(steps), flush=True)
