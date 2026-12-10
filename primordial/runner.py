"""A run: the current snapshot, the checkpoints kept, the events, the timing.

Headless. The window drives the same object from a worker thread.
"""
from __future__ import annotations

import time
from dataclasses import replace
from uuid import uuid4

from .world import InvariantError, step


class Run:
    def __init__(self, start):
        self.current = start
        self.history = [start]            # checkpoints, oldest first; never thinned by itself
        self.events = [dict(type='creation', run=start.run_id, tick=0, mode=start.mode, terrain=start.terrain,
                            shape=list(start.shape), digest=start.digest)]
        self.ms_per_step = None
        self.error = None
        self._edited = False              # current state comes from an edit not yet stepped

    def checkpoint(self):
        if self.history[-1] is not self.current:
            self.history.append(self.current)

    def advance(self, steps, keep_every=10, should_stop=lambda: False, on_step=None):
        """Run up to `steps` generations; stop between two steps when asked.
        On a broken invariant the last valid state stays current."""
        self.checkpoint()
        self._edited = False
        self.error = None
        done = 0
        while done < steps and not should_stop():
            t = time.perf_counter()
            try:
                new = step(self.current)
            except (InvariantError, ArithmeticError, ValueError) as e:
                self.error = str(e)
                self.events.append(dict(type='invariant', run=self.current.run_id, tick=self.current.tick, message=str(e)))
                break
            ms = (time.perf_counter() - t) * 1000
            self.ms_per_step = ms if self.ms_per_step is None else .7 * self.ms_per_step + .3 * ms
            self.current = new
            done += 1
            if keep_every > 0 and done % keep_every == 0:
                self.history.append(new)
            if on_step:
                on_step(new, ms)
        return done

    def intervene(self, new, **what):
        """An edit from outside: the result starts a new branch; the state before
        it is kept as a checkpoint, and the event says what was done."""
        if not self._edited:              # keep the state before the first edit; later edits undo by their own record
            self.checkpoint()
        self._edited = True
        before = self.current
        new = replace(new, run_id=uuid4().hex[:12], parent=before.digest)
        self.events.append(dict(type='intervention', run=new.run_id, parent_run=before.run_id, tick=new.tick,
                                mass_before=before.mass(), mass_after=new.mass(), **what))
        self.current = new
        return new

    def resume_from(self, index):
        """Go back to a checkpoint as a new branch (nothing is dropped)."""
        self.checkpoint()
        old = self.history[index]
        new = replace(old, run_id=uuid4().hex[:12], parent=old.digest)
        self.events.append(dict(type='reprise', run=new.run_id, parent_run=old.run_id, tick=old.tick))
        self.current = new
        self.history.append(new)
        self._edited = False
        return new

    def find(self, digest):
        for s in self.history + [self.current]:
            if s.digest == digest:
                return s
        return None
