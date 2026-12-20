"""python -m primordial parcours [--cpu] [--vite]    The walk (1.25.2): the kit checks its own window, on your computer.

Yesterday's lesson (1.25.0): a window can pass its tests on the maker's computer and still fail in your hands. So the
kit carries a walk anyone can run before trusting a download:
  1. the sealed engine is the one Study 6 ran (its SHA-256);
  2. the window opens, with a temporary data folder (nothing of yours is read or written);
  3. every tool of the + menu, and every add-on of a kit, is opened in turn and left to run a moment; the strip at the
     top is refreshed all along; any error, even one inside a button's code or a thread, is caught and named;
  4. unless --vite: the window's own tests (the folder tests/, when the download has it): a glider previewed, a lead
     opened in open space, a dish run past its first save, the live world closed with dishes running, an export, a
     video, a 3D tour, the robustness test, the viewer.
It prints one line a step and ends with « The walk went well » or the list of what failed; the same text is kept in
<kit>/parcours_dernier.txt, to paste into an issue or on Discord. Nothing here is declared alive.
"""
import hashlib
import sys
import tempfile
import threading
import time
import traceback
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
SEAL = '286c84e6f444d9f42d0dd2628f9b40ebafc67df948b32caf10704f0a6475cd67'     # primordial/univers3d.py, since Study 6
WINDOW_TESTS = ('test_poste', 'test_apercu', 'test_regard', 'test_travaux', 'test_robustesse', 'test_ajouts', 'test_bibliotheque', 'test_kits_banc', 'test_quetes', 'test_profil', 'test_machine_organites')


class Walk:
    def __init__(self, out=None):
        self.lines, self.failed, self.caught, self.out = [], [], [], out or sys.stdout

    def say(self, text):
        self.lines.append(text)
        print(text, file=self.out, flush=True)

    def step(self, name, ok, detail=''):
        self.say(f"{'ok   ' if ok else 'FAIL '} {name}" + (f' — {detail}' if detail else ''))
        if not ok:
            self.failed.append(name)

    def hook(self):
        """Errors Qt would only print (a slot, a thread) are kept, to be named at the step where they happened."""
        def keep(kind, value, tb):
            self.caught.append(''.join(traceback.format_exception(kind, value, tb)).strip().splitlines()[-1])
        self._old = sys.excepthook, threading.excepthook
        sys.excepthook = keep
        threading.excepthook = lambda a: keep(a.exc_type, a.exc_value, a.exc_traceback)

    def unhook(self):
        sys.excepthook, threading.excepthook = self._old

    def took(self):
        got, self.caught = self.caught, []
        return got


def seal(walk):
    h = hashlib.sha256((KIT / 'primordial' / 'univers3d.py').read_bytes()).hexdigest()
    walk.step('the sealed engine', h == SEAL, '' if h == SEAL else f'its SHA-256 is {h[:16]}…, not the sealed one')


def window(walk, force_cpu, seconds=1.5):
    from PySide6.QtWidgets import QApplication, QMessageBox
    app = QApplication.instance() or QApplication(sys.argv[:1])
    from . import langues
    tmp = tempfile.TemporaryDirectory()
    old_config, old_question = langues.CONFIG, QMessageBox.question
    lang = langues.settings().get('langue')                     # your language is kept; nothing else of yours
    langues.CONFIG = Path(tmp.name) / 'config.json'
    langues.save_settings(dossier=tmp.name, **({'langue': lang} if lang else {}))
    QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes)     # no question stops the walk

    def pump(s):
        end = time.time() + s
        while time.time() < end:
            app.processEvents()
            time.sleep(.02)
    walk.hook()
    w = None
    try:
        from .app.poste import Poste, tools
        w = Poste(force_cpu=force_cpu)
        w.show()
        pump(seconds)
        walk.step('the window opens', not walk.caught, '; '.join(walk.took()))
        for key, (name, _) in tools().items():
            try:
                inner = w.show_tool(key)
                pump(seconds)
                w.refresh()
                rows = w.running()
                errors = walk.took()
                walk.step(f'tool: {name}', inner is not None and not errors,
                          '; '.join(errors) if errors else f'{len(rows)} running at the top')
            except Exception as e:
                walk.took()
                walk.step(f'tool: {name}', False, f'{type(e).__name__}: {e}')
        try:
            w.close()
            pump(1.)
            errors = walk.took()
            walk.step('the window closes, everything stopped', not errors, '; '.join(errors))
        except Exception as e:
            walk.step('the window closes, everything stopped', False, f'{type(e).__name__}: {e}')
    except Exception as e:
        walk.step('the window opens', False, f'{type(e).__name__}: {e}')
    finally:
        walk.unhook()
        langues.CONFIG, QMessageBox.question = old_config, old_question
        try:
            tmp.cleanup()
        except OSError:
            pass


def tests(walk):
    import unittest
    d = KIT / 'tests'
    if not d.is_dir():
        walk.say('     (no tests/ folder in this download: the deeper checks are skipped)')
        return
    sys.path.insert(0, str(KIT))
    for name in WINDOW_TESTS:
        if not (d / f'{name}.py').exists():
            continue
        try:
            suite = unittest.defaultTestLoader.loadTestsFromName(f'tests.{name}')
            res = unittest.TestResult()
            t0 = time.time()
            suite.run(res)
            bad = res.failures + res.errors
            walk.step(f'deeper checks: {name} ({res.testsRun} checks, {time.time() - t0:.0f} s)', not bad,
                      '; '.join(f"{t.id().split('.')[-1]}: {tb.strip().splitlines()[-1]}" for t, tb in bad))
        except Exception as e:
            walk.step(f'deeper checks: {name}', False, f'{type(e).__name__}: {e}')


class Quiet:
    """Qt's messages during the walk (1.25.11): the same harmless line said a hundred times (« QOpenGLWidget: Failed to
    create context » on a computer without OpenGL, where the views are drawn on the processor) is counted, not
    printed; every other message goes through as before."""
    HARMLESS = ('QOpenGLWidget: Failed to create context', 'This plugin does not support')

    def __init__(self):
        self.counts, self.previous = {}, None

    def __enter__(self):
        try:
            from PySide6.QtCore import qInstallMessageHandler
        except ImportError:
            return self

        def handler(kind, context, text):
            for h in self.HARMLESS:
                if text.startswith(h):
                    self.counts[h] = self.counts.get(h, 0) + 1
                    return
            sys.stderr.write(text + '\n')
        self.previous = qInstallMessageHandler(handler)
        return self

    def __exit__(self, *exc):
        try:
            from PySide6.QtCore import qInstallMessageHandler
            qInstallMessageHandler(self.previous)
        except ImportError:
            pass
        return False

    def said(self):
        n = self.counts.get(self.HARMLESS[0], 0)
        return f'     (no OpenGL on this computer: the 3D views are drawn on the processor; Qt said so {n} times)' if n else ''


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    from . import VERSION
    walk = Walk()
    import platform
    walk.say(f'Atelier primordial {VERSION} — the walk · {platform.system()} {platform.release()} · Python {platform.python_version()}')
    seal(walk)
    with Quiet() as quiet:
        window(walk, force_cpu='--cpu' in argv)
        if '--vite' not in argv:
            tests(walk)
    if quiet.said():
        walk.say(quiet.said())
    walk.say('The walk went well: every step passed.' if not walk.failed else
             f'{len(walk.failed)} step(s) failed: ' + '; '.join(walk.failed) + '. Please send this text (Discord or a GitHub issue).')
    try:
        (KIT / 'parcours_dernier.txt').write_text('\n'.join(walk.lines) + '\n', encoding='utf-8')
    except OSError:
        pass
    return 1 if walk.failed else 0


if __name__ == '__main__':
    sys.exit(main())
