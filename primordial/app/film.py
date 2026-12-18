"""A film of the 3D view (1.8.0): one picture per step (or per few steps), at a fixed number of pictures a
second, so the film is smooth however long each step took to compute. No text, no cuts, no cursor.

The mp4 is written by Qt's own recorder (PySide6's QtMultimedia, which uses the system's video encoder: H.264).
If the recorder cannot start or stops on an error, the pictures are kept instead as numbered PNG files in the
same folder, so a film is never lost: nothing else is needed on the PC. Files are created, never written over.
PROPOSALS: 30 pictures a second, the quality asked of the encoder, the arrows' spacing and length.
"""
import math
from pathlib import Path

import numpy as np
from PySide6.QtCore import QUrl
from PySide6.QtGui import QColor, QImage, QPainter, QPen

FPS = 30
MISSING = ('la partie vidéo de PySide6 manque ; fermez l\'atelier et relancez Atelier primordial.cmd, '
           'il l\'ajoute une fois (PySide6_Addons)')


class Film:
    def __init__(self, folder, name='film', fps=FPS, bitrate=None):
        self.folder, self.fps, self.count, self.sent, self.error = Path(folder), int(fps), 0, 0, None
        self.bitrate = int(bitrate) if bitrate else None          # 1.25: bits a second, to aim at a size (films.py)
        self.folder.mkdir(parents=True, exist_ok=True)
        k = 1
        while (self.folder / f'{name}_{k:03d}.mp4').exists() or (self.folder / f'{name}_{k:03d}_images').exists():
            k += 1
        self.path, self.frames = self.folder / f'{name}_{k:03d}.mp4', self.folder / f'{name}_{k:03d}_images'
        self.size, self.queue, self.png, self.rec = None, [], False, None

    def _start(self, size):
        self.size = size
        try:
            from PySide6.QtMultimedia import QMediaCaptureSession, QMediaFormat, QMediaRecorder, QVideoFrameInput
            self.session, self.input, self.rec = QMediaCaptureSession(), QVideoFrameInput(), QMediaRecorder()
            self.session.setVideoFrameInput(self.input)
            self.session.setRecorder(self.rec)
            fmt = QMediaFormat(QMediaFormat.FileFormat.MPEG4)
            fmt.setVideoCodec(QMediaFormat.VideoCodec.H264)
            self.rec.setMediaFormat(fmt)
            self.rec.setQuality(QMediaRecorder.Quality.HighQuality)
            if self.bitrate:
                self.rec.setEncodingMode(QMediaRecorder.EncodingMode.AverageBitRateEncoding)
                self.rec.setVideoBitRate(self.bitrate)
            self.rec.setVideoFrameRate(self.fps)
            self.rec.setVideoResolution(size)
            self.rec.setOutputLocation(QUrl.fromLocalFile(str(self.path)))
            self.rec.errorOccurred.connect(self._failed)
            self.input.readyToSendVideoFrame.connect(self._flush)
            self.rec.record()
        except ModuleNotFoundError:                           # PySide6_Essentials alone has no QtMultimedia (1.12.0)
            self._failed(None, MISSING)
        except Exception as e:                                # no recorder on this PC: the pictures, then
            self._failed(None, f'{type(e).__name__} : {e}')

    def _failed(self, _code=None, text=''):
        self.error = text or 'le codeur vidéo a refusé'
        self._to_png()

    def _to_png(self):
        if not self.png:
            self.png = True
            self.frames.mkdir(parents=True, exist_ok=True)
        for k, img in self.queue:
            self._png(k, img)
        self.queue = []

    def _png(self, k, img):
        p = self.frames / f'image_{k:06d}.png'
        if not p.exists():
            img.save(str(p))

    def add(self, img):
        """One more picture of the film."""
        w, h = img.width() // 2 * 2, img.height() // 2 * 2    # the encoder wants even sides
        if self.size is None:
            self._start(img.size().__class__(w, h))
        if (w, h) != (self.size.width(), self.size.height()):  # the window was resized: same picture size all along
            img = img.scaled(self.size)
        elif (w, h) != (img.width(), img.height()):
            img = img.copy(0, 0, w, h)
        self.count += 1
        if self.png:
            self._png(self.count, img)
            return
        self.queue.append((self.count, img.convertToFormat(QImage.Format.Format_RGBX8888)))
        self._flush()
        if len(self.queue) > 4 * self.fps:                     # the recorder never asked for pictures: keep them as files
            self._failed(None, 'le codeur vidéo ne prend pas les images')

    def _flush(self):
        from PySide6.QtMultimedia import QVideoFrame
        while self.queue and not self.png:
            k, img = self.queue[0]
            frame = QVideoFrame(img)
            frame.setStartTime(int((k - 1) * 1e6 / self.fps))  # the film's own clock: one picture every 1/fps second
            frame.setEndTime(int(k * 1e6 / self.fps))
            if not self.input.sendVideoFrame(frame):
                return
            self.queue.pop(0)
            self.sent += 1

    def stop(self):
        """End the film. Returns where it is (the mp4, or the folder of pictures)."""
        if self.rec is not None and not self.png:
            self._flush()
            if self.queue:                                     # pictures the recorder never took
                self._to_png()
            self.rec.stop()
        if self.png:
            return self.frames
        return self.path

    def seconds(self):
        return self.count / self.fps


def project(points, cam, dims, width, height):
    """Where points of the volume (in the order of the array's axes) fall in the 3D view's picture.
    Returns (x, y, depth); the same camera as the view's shader."""
    eye, right, up, fwd = cam
    d3 = np.array(dims, float)                                # shader x, y, z = the array's last, middle, first axis
    p = (points[:, ::-1] / d3 * 2 - 1) * (d3 / d3.max() * .5)
    d = p - eye
    z = d @ fwd
    z = np.where(z > 1e-6, z, np.nan)
    x = (d @ right) / (z * .45 * (width / max(1, height)))
    y = (d @ up) / (z * .45)
    return (x + 1) / 2 * width, (1 - y) / 2 * height, z


def arrows(flow, total, spacing=None):
    """The flow as arrows on a coarse grid: (starts, ends) in cells, where there is matter. flow (X, Y, Z, 3)."""
    shape = np.array(total.shape)
    g = spacing or max(4, int(shape.max()) // 9)
    cut = tuple(slice(0, (s // g) * g) for s in shape)
    blocks = tuple(x for s in shape for x in (s // g, g))
    w = total[cut].reshape(blocks).sum(axis=(1, 3, 5))
    f = (flow[cut] * total[cut][..., None]).reshape(blocks + (3,)).sum(axis=(1, 3, 5)) / np.maximum(w, 1e-9)[..., None]
    on = (w / g ** 3 > .05) & (np.sqrt((f ** 2).sum(axis=-1)) > .02)
    idx = np.argwhere(on)
    starts = (idx + .5) * g
    v = f[on]
    if len(v):                                                # the fast ones nearly a block long, the others in proportion
        v = v * (.9 * g / max(float(np.percentile(np.sqrt((v ** 2).sum(axis=-1)), 90)), 1e-9))
        long = np.sqrt((v ** 2).sum(axis=-1, keepdims=True))
        v = v * np.minimum(1., 1.2 * g / np.maximum(long, 1e-9))
    return starts - v / 2, starts + v / 2


def draw_arrows(painter, flow, total, cam, dims, width, height):
    """Paint the flow's arrows over a picture of the 3D view, the far ones first and fainter."""
    if flow is None:
        return 0
    a, b = arrows(flow, total)
    if not len(a):
        return 0
    ax, ay, az = project(a, cam, dims, width, height)
    bx, by, _ = project(b, cam, dims, width, height)
    near, far = np.nanmin(az), np.nanmax(az)
    cell = max(10., min(width, height) / 34)                  # one arrow per patch of the picture: the nearest one,
    front = {}                                                # so the ones behind do not pile up under it
    for i in np.argsort(np.nan_to_num(az, nan=1e9)):
        if np.isfinite(az[i]):
            front.setdefault((int((ax[i] + bx[i]) / 2 // cell), int((ay[i] + by[i]) / 2 // cell)), i)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    for i in sorted(front.values(), key=lambda i: -az[i]):
        t = 1 - (az[i] - near) / max(far - near, 1e-9)
        x0, y0, x1, y1 = float(ax[i]), float(ay[i]), float(bx[i]), float(by[i])
        length = math.hypot(x1 - x0, y1 - y0)
        if length < 3:                                        # pointing at the eye or away from it: a dot says nothing
            continue
        painter.setPen(QPen(QColor(255, 255, 255, int(110 + 120 * t)), 1. + .8 * t))
        painter.drawLine(int(x0), int(y0), int(x1), int(y1))
        ang, head = math.atan2(y1 - y0, x1 - x0), min(.4 * length, 3 + 4 * t)
        for s in (2.6, -2.6):
            painter.drawLine(int(x1), int(y1), int(x1 + head * math.cos(ang + s)), int(y1 + head * math.sin(ang + s)))
    return len(front)
