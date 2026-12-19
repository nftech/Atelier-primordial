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


SIZES = {'discord': (1280, 720, 20.), 'nitro': (1920, 1080, 50.), 'hd': (1920, 1080, None), '4k': (3840, 2160, None)}


def size_names():
    return [('discord', tr('lab.films.q_discord', 'Discord : 720p, 20 Mo au plus (la limite gratuite)')),
            ('nitro', tr('lab.films.q_nitro', 'Discord Nitro Basic : 1080p, 50 Mo au plus')),
            ('hd', tr('lab.films.q_hd', 'HD : 1080p, haute qualité, toute taille')),
            ('4k', tr('lab.films.q_4k', '4K : 2160p, haute qualité, toute taille (long à faire)'))]


def ask_options(parent, title, by='', can_record=True):
    """The video's options, asked before anything is made: what (the pictures it recorded, or a 3D tour of it now,
    the camera turning while it goes on), the size, the colours of the tour, its length, the title and the name shown
    on the video. None if cancelled."""
    from PySide6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QFormLayout, QLineEdit, QSpinBox)
    from .. import films as F
    d = QDialog(parent)
    d.setWindowTitle(tr('lab.travaux.options', 'La vidéo'))
    f = QFormLayout(d)
    kind = QComboBox()
    kind.addItem(tr('lab.travaux.tour', 'Un tour en 3D, maintenant : la caméra tourne pendant que la boîte continue'), 'tour')
    if can_record:
        kind.addItem(tr('lab.travaux.enregistre', 'Ce qu’elle a enregistré depuis le début (ses images)'), 'images')
    size = QComboBox()
    for k, text in size_names():
        size.addItem(text, k)
    colour = QComboBox()
    for k in ('canaux', 'energie', 'rotation', 'mouvement', 'especes'):
        colour.addItem(F.labels()[k], k)
    secs = QSpinBox()
    secs.setRange(3, 300)
    secs.setValue(20)
    secs.setSuffix(' s')
    name = QLineEdit(title)
    who = QLineEdit(by)
    who.setPlaceholderText(tr('lab.films.nom_aide', 'votre nom ou pseudo, montré sur le film (facultatif)'))
    f.addRow(tr('lab.travaux.quoi', 'Quoi'), kind)
    f.addRow(tr('lab.films.qualite', 'Qualité'), size)
    f.addRow(tr('lab.travaux.couleurs', 'Couleurs du tour'), colour)
    f.addRow(tr('lab.travaux.duree', 'Durée du tour'), secs)
    f.addRow(tr('lab.travaux.titre', 'Titre'), name)
    f.addRow(tr('lab.films.nom', 'Votre nom sur le film'), who)
    kind.currentIndexChanged.connect(lambda *_: (colour.setEnabled(kind.currentData() == 'tour'), secs.setEnabled(kind.currentData() == 'tour')))
    bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
    bb.accepted.connect(d.accept)
    bb.rejected.connect(d.reject)
    f.addRow(bb)
    d._fields = (kind, size, colour, secs, name, who)
    if d.exec() != QDialog.DialogCode.Accepted:
        return None
    return dict(kind=kind.currentData(), size=size.currentData(), colour=colour.currentData(), seconds=secs.value(),
                title=name.text().strip() or title, by=who.text().strip() or None)


def frame(rgb, w, h, title, by, sub=''):
    """A frame of w x h: the picture enlarged to fit (cells kept sharp), the title, the name, a line, the credit."""
    from PySide6.QtCore import QRectF, Qt
    from PySide6.QtGui import QColor, QFont, QImage, QPainter
    from .. import films as F
    rgb = np.ascontiguousarray(rgb)
    pic = QImage(rgb.data, rgb.shape[1], rgb.shape[0], 3 * rgb.shape[1], QImage.Format.Format_RGB888)
    img = QImage(w, h, QImage.Format.Format_RGB888)
    img.fill(QColor(*F.BG))
    q = QPainter(img)
    head, foot = int(h * .07), int(h * .045)
    k = min(w / pic.width(), (h - head - foot) / pic.height())
    pw, ph = pic.width() * k, pic.height() * k
    q.drawImage(QRectF((w - pw) / 2, head + (h - head - foot - ph) / 2, pw, ph), pic)
    font = QFont()

    def text(x, y, s, size, colour, bold=False, align=Qt.AlignmentFlag.AlignLeft):
        font.setPixelSize(max(9, int(size)))
        font.setBold(bold)
        q.setFont(font)
        q.setPen(QColor(*colour))
        q.drawText(QRectF(x, y, w * .96, size * 1.5), int(align | Qt.AlignmentFlag.AlignVCenter), s)
    text(w * .02, head * .2, title, head * .42, (230, 232, 238), True)
    if sub:
        text(w * .02, head * .2, sub, head * .3, (170, 178, 196), align=Qt.AlignmentFlag.AlignRight)
    text(w * .02, h - foot * .9, (tr('lab.films.par', 'film : {n}').format(n=by) + ' · ' if by else '') + F.CREDIT, foot * .4, (110, 118, 136))
    q.end()
    b = img.constBits()
    return np.frombuffer(b, np.uint8, img.sizeInBytes()).reshape(h, img.bytesPerLine())[:, :w * 3].reshape(h, w, 3).copy()


class DishVideo(Job):
    """The pictures a dish recorded (its folder's images/), in order, as one MP4 in <films>/: 30 a second, at the size
    chosen (SIZES), each picture enlarged by a whole number so its cells stay sharp, with its title, the name of who
    made it and the credit."""
    kind = 'video'

    def __init__(self, images, films, name, fps=30, size='discord', by=None):
        super().__init__(name)
        self.images, self.films, self.fps, self.size, self.by = Path(images), Path(films), fps, size, by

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
            W, H, mb = SIZES[self.size]
            out = free(self.films, 'boite_' + plain(self.name), '.mp4')
            enc = F.Encoder(out, W, H, self.fps, seconds=len(pics) / self.fps, mb=mb)
            for p in pics:
                self.wait_if_paused()
                if self.stop:
                    break
                img = QImage(str(p)).convertToFormat(QImage.Format.Format_RGB888)
                if img.width() != first.width() or img.height() != first.height():
                    continue                                   # a picture of another size (the dish was resized): left out
                a = np.frombuffer(img.constBits(), np.uint8, img.sizeInBytes()).reshape(img.height(), img.bytesPerLine())[:, :img.width() * 3]
                a = a.reshape(img.height(), img.width(), 3)
                k = max(1, int(min(W / img.width(), H * .88 / img.height())))       # cells kept sharp: whole enlargements
                a = np.repeat(np.repeat(a, k, axis=0), k, axis=1)
                step = p.stem.split('_')[-1].lstrip('0') or '0'
                enc.add(frame(a, W, H, self.name, self.by, tr('lab.travaux.pas', 'pas {t}').format(t=step)))
                self.done += 1
            self.result = enc.close()
        except Exception as e:
            self.error = f'{type(e).__name__}: {e}'


class DishTour(Job):
    """A 3D tour of a running dish, the camera turning around it, for `seconds` at 30 a second. Its colours are asked
    of the dish between two of its steps (chambres.Job); each frame shows the newest state it has given, so the camera
    turns smoothly whatever the dish's pace. The dish goes on meanwhile (paused, it is a still tour)."""
    kind = 'video'

    def __init__(self, panel, films, name, size='discord', colour='canaux', seconds=20, by=None, fps=30):
        super().__init__(name)
        self.panel, self.films, self.size, self.colour, self.seconds, self.by, self.fps = panel, Path(films), size, colour, seconds, by, fps
        self.total = int(seconds * fps)

    def label(self):
        return tr('lab.travaux.video', 'Vidéo : {n}').format(n=self.name)

    def run(self):
        try:
            import math
            from .. import films as F
            W, H, mb = SIZES[self.size]
            out = free(self.films, 'tour_' + plain(self.name), '.mp4')
            enc = F.Encoder(out, W, H, self.fps, seconds=self.seconds, mb=mb)
            side = max(160, min(int(H * .45), 420))
            colour = self.colour

            def grab(u):
                T = u.A.sum(0)
                level = max(float(np.percentile(T[T > 1e-3], 99)) if (T > 1e-3).any() else 1., 1e-6)
                return dict(rgba=u.rgba(level=level, show=colour), pas=int(getattr(u, 'tick', 0)))
            last, job, i = None, self.panel.ask(grab, 'vidéo'), 0
            end = time.time() + 30
            while last is None and time.time() < end and not self.stop:          # the first state, between two steps
                if job.done:
                    if job.error:
                        raise RuntimeError(job.error)
                    last = job.result
                time.sleep(.01)
            if last is None:
                raise RuntimeError(tr('lab.travaux.pas_de_reponse', 'la boîte ne répond pas'))
            job = self.panel.ask(grab, 'vidéo')
            while i < self.total:
                self.wait_if_paused()
                if self.stop:
                    break
                if job.done:                                   # a newer state is in: take it, ask the next one
                    if not job.error:
                        last = job.result
                    job = self.panel.ask(grab, 'vidéo')
                yaw = .6 + 2 * math.pi * i / (self.fps * 12.)                       # a turn every 12 seconds
                rgb = F.volume_picture(last['rgba'], side, yaw=yaw, zoom=2.2)        # the open-space box follows the body: come close
                enc.add(frame(rgb, W, H, self.name, self.by, tr('lab.travaux.pas', 'pas {t}').format(t=last['pas']) + ' · ' + F.labels()[colour]))
                self.done += 1
                i += 1
            self.result = enc.close()
        except Exception as e:
            self.error = f'{type(e).__name__}: {e}'
