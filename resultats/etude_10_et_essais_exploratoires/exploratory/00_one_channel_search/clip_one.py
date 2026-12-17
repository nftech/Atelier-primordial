import json, subprocess
from pathlib import Path
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
CAP = Path('/home/claude/onechan/cap/A016'); OUT = Path('/home/claude/onechan/clipframes'); OUT.mkdir(exist_ok=True)
F = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
meta = json.loads((CAP / 'steps.json').read_text()); steps = meta['steps']
f1, f2, f3 = ImageFont.truetype(F, 34), ImageFont.truetype(F, 26), ImageFont.truetype(F, 22)
trail = None
for i, s in enumerate(steps):
    img = cv2.imread(str(CAP / f'{i:05d}.jpg'))[220:980, 560:1320]
    f = img.astype(np.float32)
    trail = f if trail is None else np.maximum(f, trail * 0.97)
    img = np.maximum(img, (trail * 0.45).astype(np.uint8))
    img = cv2.resize(img, (1080, 1080), interpolation=cv2.INTER_CUBIC)
    img[:130] = (img[:130] * 0.35).astype(np.uint8); img[975:] = (img[975:] * 0.35).astype(np.uint8)
    im = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)); d = ImageDraw.Draw(im)
    d.text((40, 36), 'A one-channel body travelling on its own', font=f1, fill=(236, 236, 242))
    d.text((40, 84), 'Rouxel Lenia+ \u00b7 one channel, 9 kernels \u00b7 random world A016, cube of 32 \u00b7 exploratory', font=f3, fill=(165, 170, 186))
    d.text((40, 1000), 'The world wraps: out one face, back in the other.', font=f3, fill=(165, 170, 186))
    d.text((1040, 1000), f'step {s:,}', font=f2, fill=(220, 222, 230), anchor='ra')
    im.save(OUT / f'{i:05d}.jpg', quality=92)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '30', '-i', str(OUT / '%05d.jpg'), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '/home/claude/onechan/One_channel_traveller_A016.tmp.mp4'], check=True)
Path('/home/claude/onechan/One_channel_traveller_A016.tmp.mp4').rename('/home/claude/onechan/One_channel_traveller_A016.mp4')
print(len(steps), 'frames')
