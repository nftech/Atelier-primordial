"""No thread is ever destroyed while it runs (1.25.11).

Qt ends the whole program (« QThread: Destroyed while thread is still running », then an abort) when a thread object
is deleted while its thread still runs. In Python that happens when the last reference to a running thread goes: a
tool asks its thread to stop, waits a few seconds, then drops it, and the thread was still finishing a step (on a
busy computer, a thread at idle priority can wait a long time for its turn). The glider preview did exactly that,
and the Atelier could die on a quick click through the list while the live world ran.

So every thread started in the Atelier is kept here until it has finished: QThread.start is wrapped once, when this
package is imported. Finished threads are let go at the next start (never from inside their own thread). When the
program ends, the threads still running are asked to stop and waited for (end_all). Nothing else changes: a tool
still asks its thread to stop, and need not wait for it any more.
"""
from PySide6.QtCore import QThread

_ALIVE = []
_START = QThread.start


def _prune():
    keep = []
    for t in _ALIVE:
        try:
            if not t.isFinished() or t.isRunning():
                keep.append(t)
        except RuntimeError:                                   # its Qt side is gone already
            pass
    _ALIVE[:] = keep


def _start(self, *args):
    _prune()
    if self not in _ALIVE:
        _ALIVE.append(self)
    return _START(self, *args)


def alive():
    """The threads kept now (started and not yet seen finished)."""
    _prune()
    return list(_ALIVE)


def end_all(limit=15.):
    """At the end of the program: every thread still running is asked to stop (its `stop` flag, when it has one) and
    waited for, `limit` seconds in all; one that still runs after that is ended. Without this, a thread still finishing
    its step when the program ends made it die with « Destroyed while thread is still running »."""
    import time
    end = time.time() + limit
    for t in alive():
        try:
            if hasattr(t, 'stop') and not callable(getattr(t, 'stop')):
                t.stop = True
            t.requestInterruption()
        except RuntimeError:
            pass
    for t in alive():
        try:
            t.wait(max(1, int((end - time.time()) * 1000)))
            if t.isRunning():
                t.terminate()
                t.wait(1000)
        except RuntimeError:
            pass


if getattr(QThread.start, '__name__', '') != '_start':
    import atexit
    QThread.start = _start
    atexit.register(end_all)
