"""The walk (primordial/parcours.py): the seal is checked, a failing step is named, errors of slots and threads are
caught. The window part is run for real by `python -m primordial parcours` (and before every release)."""
import io
import sys
import threading
import unittest


class TheWalk(unittest.TestCase):
    def test_seal_and_report(self):
        from primordial import parcours as P
        w = P.Walk(out=io.StringIO())
        P.seal(w)
        self.assertEqual(w.failed, [])
        w.step('a tool', False, 'TypeError: x')
        self.assertEqual(w.failed, ['a tool'])
        self.assertIn('FAIL', w.lines[-1])

    def test_errors_of_threads_are_caught(self):
        from primordial import parcours as P
        w = P.Walk(out=io.StringIO())
        old = sys.excepthook, threading.excepthook
        w.hook()
        try:
            t = threading.Thread(target=lambda: 1 / 0)
            t.start()
            t.join()
            got = w.took()
        finally:
            w.unhook()
        self.assertEqual((sys.excepthook, threading.excepthook), old)
        self.assertEqual(len(got), 1)
        self.assertIn('ZeroDivisionError', got[0])
        self.assertEqual(w.took(), [])


if __name__ == '__main__':
    unittest.main()
