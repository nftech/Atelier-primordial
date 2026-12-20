"""Music (kit 'musique', dev kit 1.3, for kit 1.26.0): listen to a body vibrate.

What you hear is computed from the world at each step, by fixed rules written below; nothing is composed.

  * Three voices, one per matter (red, green, blue), tuned as a chord (CHORD × the pitch).
  * A voice is as LOUD as the SHAPE of its matter changed during the step (the change of its spatial spectrum, in %,
    the measure of the kit « Heartbeat »; FULL % is full volume). A shape that only glides, without changing, is
    silent: the spectrum's size does not see the place. So a body that pulses beats, and a body at rest says nothing.
  * The PITCH of the chord rises with the body's speed (one octave per SPEED_OCTAVE cells a step), under a soft drone
    that is always there while there is matter: a still body hums low, a fast one high.
  * LEFT and RIGHT follow the direction it travels along the cube's last axis.
  * A bell when the number of bodies grows (a split), a low knock when it shrinks (a merger).

One step of the world is STEP_MS of sound. The sound is played while the world runs (when this computer has a sound
output and Qt's multimedia part, PySide6_Addons) and always kept as musique.wav in the run's folder, with the numbers
of each step in pas.csv. It plugs into: a glider. It can also listen to the live world or to a dish that runs.
Exploratory: a way to listen, not a measure; nothing here is declared alive.
"""
import collections
import time
import types
import wave

import numpy as np

from primordial.app import banc_kit as K

L = K.L
TOOL = dict(key='musique', nom=L('Musique', 'Music'), prise='planeur',
            quoi=L('Écouter un corps vibrer : chaque matière une voix, forte quand sa forme change, plus aiguë quand il va vite',
                   'Listen to a body vibrate: each matter a voice, loud when its shape changes, higher when it goes faster'))
K.TOOLS['musique'] = TOOL['nom']
QUETES = [
    dict(id='ecoute', niveau='facile', hasard='planeur',
         titre=L('Écouter un planeur', 'Listen to a glider'),
         question=L('Un planeur tiré au hasard, 600 pas : bat-il (un rythme régulier), ou sa voix est-elle continue ? Quelle matière entend-on le plus ?',
                    'A glider drawn at random, 600 steps: does it beat (a regular rhythm), or is its voice continuous? Which matter is heard most?'),
         voir=[('bat', L('il bat, régulier', 'it beats, regular')), ('continu', L('une voix continue', 'a continuous voice')), ('muet', L('presque muet', 'almost silent')),
               ('monte', L('le son monte quand il part', 'the sound rises when it takes off'))],
         compter=[('battements', L('battements en 10 s', 'beats in 10 s'))]),
]

RATE = 22050            # samples a second
STEP_MS = 60            # sound for one step of the world (the tempo: about 17 steps a second)
BASE_HZ = 110.          # the chord's lowest note at rest (A2)
FULL = 12.              # % of shape change in one step that gives a voice its full volume (1 %: a little under a third)
SPEED_OCTAVE = .06      # cells a step that raise the chord by one octave (a fast glider of the catalogue: 6 cells in 100 steps)
SMOOTH = .2             # share of the new speed in the speed heard (the centre of a body trembles from step to step)
DRONE = .10             # volume of the drone, of 1
CHORD = (1., 1.5, 2.5)  # red, green, blue: the root, its fifth, the third above (an open major chord)
AHEAD = .35             # seconds of sound kept ahead of the loudspeaker, so that picture and sound stay together

SERIES = [('rouge', L('voix rouge (% de forme changée)', 'red voice (% of shape changed)'), False),
          ('vert', L('voix verte', 'green voice'), False), ('bleu', L('voix bleue', 'blue voice'), False),
          ('vitesse', L('vitesse (cases par pas)', 'speed (cells a step)'), False)]


def levels(before, now):
    """% of shape change of each matter between two spectra (banc_kit.spectrum): one number a voice."""
    out = []
    for b, n in zip(before, now):
        size = float(np.linalg.norm(n))
        out.append(100. * float(np.linalg.norm(n - b)) / size if size > 1e-9 else 0.)
    return out


class Synth:
    """The rules above, as sound: grain() gives the samples of one step (int16, left and right), gliding from the
    step before so that nothing clicks."""

    def __init__(self, rate=RATE, step_ms=STEP_MS):
        self.rate, self.n = rate, max(int(rate * step_ms / 1000), 8)
        self.phase = np.zeros(len(CHORD) + 1)
        self.amp = np.zeros(len(CHORD) + 1)
        self.freq = np.array([BASE_HZ * c for c in CHORD] + [BASE_HZ / 2])
        self.pan = 0.
        self.ring = []                                 # bells and knocks still sounding: [freq, samples done, length]

    def grain(self, levels_, speed=0., pan=0., event=0, matter=True):
        n = self.n
        up = 2. ** min(max(float(speed), 0.) / SPEED_OCTAVE, 3.)
        freq = np.array([BASE_HZ * c * up for c in CHORD] + [BASE_HZ / 2 * up])
        amp = np.array([min(max(float(v), 0.) / FULL, 1.) ** .5 for v in levels_] + [DRONE if matter else 0.])
        ramp = np.linspace(0., 1., n, endpoint=False)
        out = np.zeros(n)
        for i in range(len(freq)):
            f = self.freq[i] + (freq[i] - self.freq[i]) * ramp
            a = self.amp[i] + (amp[i] - self.amp[i]) * ramp
            ph = self.phase[i] + 2 * np.pi * np.cumsum(f) / self.rate
            out += a * (np.sin(ph) + .25 * np.sin(2 * ph)) / len(CHORD)
            self.phase[i] = float(ph[-1] % (2 * np.pi))
        self.freq, self.amp = freq, amp
        if event:
            self.ring.append([BASE_HZ * 8 if event > 0 else BASE_HZ / 2, 0, int(self.rate * (.5 if event > 0 else .25))])
        for r in self.ring:
            t = (r[1] + np.arange(n)) / self.rate
            out += .35 * np.sin(2 * np.pi * r[0] * t) * np.exp(-t * (6 if r[0] > BASE_HZ else 14))
            r[1] += n
        self.ring = [r for r in self.ring if r[1] < r[2]]
        p = self.pan + (float(np.clip(pan, -1, 1)) - self.pan) * ramp
        self.pan = float(np.clip(pan, -1, 1))
        out = np.tanh(out)
        both = np.stack([out * np.cos((p + 1) * np.pi / 4), out * np.sin((p + 1) * np.pi / 4)], axis=1)
        return (both * 32000).astype('<i2')


def write_wav(path, grains, rate=RATE):
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(rate)
        for g in grains:
            w.writeframes(g.tobytes())
    return path


class Ear:
    """What is heard of a world from one look to the next: the numbers of the rules, then the grain."""

    def __init__(self):
        self.synth, self.before, self.track, self.count, self.speed = Synth(), None, K.Tracker(), None, 0.
        self.grains, self.rows = [], []

    def hear(self, A, t, count=None):
        """A: the matter [3, n, n, n] now; count: the number of bodies when it was counted. Returns the grain."""
        now = K.spectrum(A)
        lv = levels(self.before, now) if self.before is not None else [0.] * len(now)
        self.before = now
        rows = self.track.look(types.SimpleNamespace(A=A), t)
        v = np.array(rows[-1][1:4]) - np.array(rows[-2][1:4]) if len(rows) > 1 else np.zeros(3)
        steps = max(rows[-1][0] - rows[-2][0], 1) if len(rows) > 1 else 1
        self.speed += SMOOTH * (float(np.linalg.norm(v)) / steps - self.speed)
        speed = self.speed
        pan = float(v[2] / np.linalg.norm(v)) if np.linalg.norm(v) > 1e-3 else 0.       # x is the last axis
        event = 0
        if count is not None:
            if self.count is not None and count != self.count:
                event = 1 if count > self.count else -1
            self.count = count
        g = self.synth.grain(lv, speed, pan, event, matter=float(np.asarray(A).sum()) > 1e-9)
        self.grains.append(g)
        self.rows.append(dict(pas=int(t), rouge=round(lv[0], 3), vert=round(lv[1], 3) if len(lv) > 1 else 0., bleu=round(lv[2], 3) if len(lv) > 2 else 0.,
                              vitesse=round(speed, 4), gauche_droite=round(pan, 2), corps=self.count, evenement=event))
        return g, self.rows[-1]

    def keep(self, d):
        """musique.wav and pas.csv in the run's folder. Returns the line of the run."""
        write_wav(d / 'musique.wav', self.grains)
        cols = list(self.rows[0]) if self.rows else []
        (d / 'pas.csv').write_text(','.join(cols) + '\n' + ''.join(','.join('' if r[c] is None else str(r[c]) for c in cols) + '\n' for r in self.rows),
                                   encoding='utf-8')
        loud = [max(r['rouge'], r['vert'], r['bleu']) for r in self.rows]
        return dict(pas=len(self.rows), secondes=round(len(self.rows) * STEP_MS / 1000, 1), forme_changee_moyenne=round(float(np.mean(loud)), 3) if loud else 0.,
                    forme_changee_max=round(max(loud), 3) if loud else 0., divisions=sum(r['evenement'] > 0 for r in self.rows),
                    fusions=sum(r['evenement'] < 0 for r in self.rows), fichier='musique.wav')


def pace(batch, queue):
    """Wait while more than AHEAD seconds of sound are waiting to be played (queue: the panel's, or None)."""
    while queue is not None and len(queue) * STEP_MS / 1000 > AHEAD and not batch.stop:
        time.sleep(.005)


def jobs(how, queue=None, ask=None):
    """One job: the glider `code` alone for `steps` steps, or the running world reached by ask() for `steps` looks."""
    def glider(batch, d):
        s = K.setting(how['code'])
        ear, t0 = Ear(), time.time()
        for t in range(1, int(how['steps']) + 1):
            if batch.wait():
                break
            s.advance(t)
            g, row = ear.hear(s.u.A, t, K.bodies(s.u)[0] if t % 5 == 0 else None)
            if queue is not None:
                queue.append(g)
            batch.t, batch.ms = t, (time.time() - t0) * 1000 / t
            if t % 4 == 0:
                batch.show(t, s.u, {k: row[k] for k in ('rouge', 'vert', 'bleu', 'vitesse')})
            pace(batch, queue)
        return ear.keep(d) if ear.rows else None

    def world(batch, d):
        ear, t0, last = Ear(), time.time(), None
        for k in range(1, int(how['steps']) + 1):
            if batch.wait():
                break
            got = K.wait_for(ask(lambda u: dict(tick=int(u.tick), A=np.array(u.A, dtype=np.float32), corps=K.bodies(u)[0])), batch, 30.)
            if not got:
                break
            if got['tick'] != last:                                  # a paused world is not heard twice
                last = got['tick']
                g, row = ear.hear(got['A'], got['tick'], got['corps'])
                if queue is not None:
                    queue.append(g)
                batch.t, batch.ms = got['tick'], (time.time() - t0) * 1000 / k
                batch.show(got['tick'], types.SimpleNamespace(A=got['A'], rgba=lambda *a, **kw: K.channels_rgba(got['A'])),
                           {c: row[c] for c in ('rouge', 'vert', 'bleu', 'vitesse')})
            time.sleep(STEP_MS / 1000)
            pace(batch, queue)
        return ear.keep(d) if ear.rows else None
    return [(how.get('nom') or how.get('code') or 'monde', world if ask is not None else glider)]


class Player:
    """The loudspeaker: Qt's sound output fed from the panel's timer. `why` says why there is none."""

    def __init__(self, parent):
        self.sink, self.io, self.why = None, None, ''
        try:
            from PySide6.QtMultimedia import QAudioFormat, QAudioSink, QMediaDevices
            dev = QMediaDevices.defaultAudioOutput()
            if dev.isNull():
                self.why = L('aucune sortie son trouvée sur cet ordinateur', 'no sound output found on this computer')
                return
            f = QAudioFormat()
            f.setSampleRate(RATE)
            f.setChannelCount(2)
            f.setSampleFormat(QAudioFormat.SampleFormat.Int16)
            self.sink = QAudioSink(dev, f, parent)
            self.sink.setBufferSize(int(RATE * 4 * .5))
            self.io = self.sink.start()
        except Exception as e:
            self.sink, self.io = None, None
            self.why = L(f'la partie son de Qt manque (PySide6_Addons) : {type(e).__name__}', f'Qt\'s sound part is missing (PySide6_Addons): {type(e).__name__}')

    def ok(self):
        return self.io is not None

    def volume(self, v):
        if self.sink is not None:
            self.sink.setVolume(float(v))

    def feed(self, queue):
        """Give the loudspeaker what it has room for. Returns the grains given."""
        n = 0
        while self.io is not None and queue and self.sink.bytesFree() >= queue[0].nbytes:
            self.io.write(queue.popleft().tobytes())
            n += 1
        return n

    def stop(self):
        if self.sink is not None:
            self.sink.stop()
        self.sink, self.io = None, None


class Panel(K.Panel):
    NAME, SERIES, GO = 'musique', SERIES, None
    NOTE = L('<b>Musique</b><br>Écoutez un corps vibrer. Chaque matière (rouge, verte, bleue) est une voix : <b>forte quand sa forme change</b>, '
             'muette quand elle glisse sans changer. L’accord <b>monte avec la vitesse</b>, le son va à gauche ou à droite avec la direction, une '
             'cloche sonne quand un corps se divise. Rien n’est composé : ce sont les nombres du monde, pas à pas. Le son est gardé en '
             '<code>musique.wav</code>.',
             '<b>Music</b><br>Listen to a body vibrate. Each matter (red, green, blue) is a voice: <b>loud when its shape changes</b>, silent when '
             'it glides without changing. The chord <b>rises with the speed</b>, the sound goes left or right with the direction, a bell rings '
             'when a body splits. Nothing is composed: these are the world\'s numbers, step by step. The sound is kept as <code>musique.wav</code>.')

    def controls(self):
        from PySide6.QtCore import Qt, QTimer
        from PySide6.QtWidgets import QCheckBox, QPushButton, QSlider
        self.queue, self.player, self.last = collections.deque(), None, None
        self.source = K.combo([('planeur', L('un planeur, seul', 'a glider, alone')), ('monde', L('un monde qui tourne (monde vivant, boîte)', 'a world that runs (live world, dish)'))])
        self.steps = K.spin(50, 100000, 600, 50)
        self.sound = QCheckBox(L('Le son pendant que ça tourne', 'Sound while it runs'))
        self.sound.setChecked(True)
        self.vol = QSlider(Qt.Orientation.Horizontal)
        self.vol.setRange(0, 100)
        self.vol.setValue(60)
        self.vol.valueChanged.connect(lambda v: self.player.volume(v / 100) if self.player else None)
        self.again = QPushButton(L('Réécouter le dernier (musique.wav)', 'Listen again to the last one (musique.wav)'))
        self.again.clicked.connect(self.play_last)
        self.pump = QTimer(self, interval=20)
        self.pump.timeout.connect(self.feed)
        self.pump.start()
        return [(L('Écouter', 'Listen to'), self.source), (L('Le planeur', 'The glider'), self.glider_box()), (L('Pas', 'Steps'), self.steps),
                ('', self.sound), (L('Volume', 'Volume'), self.vol), ('', self.again)]

    def how(self):
        if self.source.currentData() == 'monde':
            found = K.ends(self.main)
            return dict(source='monde', nom=found[0][0] if found else None, steps=self.steps.value())
        return dict(source='planeur', code=self.glider.currentData(), steps=self.steps.value())

    def jobs(self, how):
        self.queue.clear()
        listen = self.sound.isChecked()
        if listen and (self.player is None or not self.player.ok()):
            self.player = Player(self)
            self.player.volume(self.vol.value() / 100)
        q = self.queue if listen and self.player is not None and self.player.ok() else None
        if how['source'] == 'monde':
            found = K.ends(self.main)
            if not found:
                self.say.setText(L('Aucun monde ne tourne : lancez le monde vivant ou une boîte d’abord.', 'No world is running: start the live world or a dish first.'))
                return []
            return jobs(how, q, found[0][1])
        return jobs(how, q)

    def feed(self):
        if self.player is not None and self.player.ok():
            self.player.feed(self.queue)
            r = self.run_
            if (r is None or not r.isRunning()) and not self.queue and not self.sound.isChecked():
                self.player.stop()

    def report(self, rows, done):
        mute = '' if self.player is None or self.player.ok() or not self.sound.isChecked() else \
            L(f'<br>Pas de son en direct ({self.player.why}) : le fichier musique.wav est gardé.', f'<br>No live sound ({self.player.why}): the file musique.wav is kept.')
        if not rows:
            return mute
        r = rows[-1]
        self.last = self.run_.where / 'musique.wav' if self.run_ is not None and self.run_.where else None
        return L(f'{r["pas"]} pas, {r["secondes"]} s de son · forme changée par pas : {r["forme_changee_moyenne"]} % en moyenne, {r["forme_changee_max"]} % au plus · '
                 f'{r["divisions"]} divisions, {r["fusions"]} fusions · gardé : {self.last}',
                 f'{r["pas"]} steps, {r["secondes"]} s of sound · shape changed a step: {r["forme_changee_moyenne"]} % on average, {r["forme_changee_max"]} % at most · '
                 f'{r["divisions"]} splits, {r["fusions"]} mergers · kept: {self.last}') + mute

    def play_last(self):
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        if self.last is None or not self.last.exists():
            self.say.setText(L('Rien à réécouter encore.', 'Nothing to listen to yet.'))
            return None
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.last)))
        return self.last

    def stop_all(self):
        super().stop_all()
        self.queue.clear()
        if self.player is not None:
            self.player.stop()


def make(main):
    return Panel(main)
