"""Background jobs of the 1.25 window (travaux = jobs): exporting a run's data as one zip, and a video of a dish from
the pictures it recorded. Each shows in the running strip with its progress; when it is done it stays there, purple,
until it is opened or marked as seen. They run below the simulations, which come first. Files are created, never
written over. Nothing here is declared alive."""
import time
import zipfile
from pathlib import Path

import numpy as np
from PySide6.QtCore import QThread

from ..i18n import tr


def free(folder, stem, suffix):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    k = 1
    while (folder / f'{stem}_{k:03d}{suffix}').exists():
        k += 1
    return folder / f'{stem}_{k:03d}{suffix}'


def plain(name):
    """A file name from any name: letters of any language, digits, - and _, one _ between words."""
    import re
    return re.sub(r'_+', '_', ''.join(c if c.isalnum() or c in '-_' else '_' for c in str(name))).strip('_') or 'donnees'


class Job(QThread):
    kind = 'job'

    def __init__(self, name):
        super().__init__()
        self.name, self.done, self.total, self.error, self.result, self.stop, self.paused = name, 0, 1, None, None, False, False

    def progress(self):
        return self.done / max(self.total, 1)

    def wait_if_paused(self):
        while self.paused and not self.stop:
            time.sleep(.2)


class Export(Job):
    """A run's folder, every file in it, packed into <exports>/<name>_NNN.zip (the files the run keeps writing are
    taken as they are now)."""
    kind = 'export'

    def __init__(self, source, exports, name):
        super().__init__(name)
        self.source, self.exports = Path(source), Path(exports)

    def label(self):
        return tr('lab.travaux.export', 'Export : {n}').format(n=self.name)

    def run(self):
        try:
            files = [p for p in self.source.rglob('*') if p.is_file()]
            self.total = max(len(files), 1)
            out = free(self.exports, plain(self.name), '.zip')
            part = out.with_name(out.stem + '_en_cours.zip')
            with zipfile.ZipFile(part, 'x', zipfile.ZIP_DEFLATED) as z:
                for p in files:
                    self.wait_if_paused()
                    if self.stop:
                        break
                    try:
                        z.write(p, Path(self.source.name) / p.relative_to(self.source))
                    except OSError:
                        pass                                  # a file being written right now: left for the next export
                    self.done += 1
            if self.stop:
                part.unlink(missing_ok=True)
                return
            part.rename(out)
            self.result = out
        except Exception as e:
            self.error = f'{type(e).__name__}: {e}'


class DishVideo(Job):
    """The pictures a dish recorded (its folder's images/), in order, as one MP4 in <films>/: 30 a second, each
    picture enlarged to about 720 pixels high without blurring its cells."""
    kind = 'video'

    def __init__(self, images, films, name, fps=30):
        super().__init__(name)
        self.images, self.films, self.fps = Path(images), Path(films), fps

    def label(self):
        return tr('lab.travaux.video', 'Vidéo : {n}').format(n=self.name)

    def run(self):
        try:
            from PySide6.QtGui import QImage
            from .. import films as F
            pics = sorted(self.images.glob('pas_*.png'))
            if not pics:
                self.error = tr('lab.travaux.pas_d_images', 'Cette boîte n’a pas encore enregistré d’images.')
                return
            self.total = len(pics)
            first = QImage(str(pics[0]))
            k = max(1, int(round(720 / max(first.height(), 1))))
            w, h = first.width() * k // 2 * 2, first.height() * k // 2 * 2
            out = free(self.films, 'boite_' + plain(self.name), '.mp4')
            enc = F.Encoder(out, w, h, self.fps, seconds=len(pics) / self.fps)
            for p in pics:
                self.wait_if_paused()
                if self.stop:
                    break
                img = QImage(str(p)).convertToFormat(QImage.Format.Format_RGB888)
                if img.width() != first.width() or img.height() != first.height():
                    continue                                   # a picture of another size (the dish was resized): left out
                a = np.frombuffer(img.constBits(), np.uint8, img.sizeInBytes()).reshape(img.height(), img.bytesPerLine())[:, :img.width() * 3]
                a = a.reshape(img.height(), img.width(), 3)
                a = np.repeat(np.repeat(a, k, axis=0), k, axis=1)[:h, :w]
                enc.add(a)
                self.done += 1
            self.result = enc.close()
        except Exception as e:
            self.error = f'{type(e).__name__}: {e}'
