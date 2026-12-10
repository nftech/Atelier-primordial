"""The plan before a run: what it will cost, checked against ceilings.

Nothing starts until the plan fits. Memory figures are computed from the grid;
the temporaries of a step were measured (tests re-measure them). The time per
step is unknown until this PC has run a step: it is then measured, never guessed.
"""
from __future__ import annotations

import ctypes
import os
import sys
from dataclasses import dataclass, field

FIELD_BYTES = 8                       # float64 is the reference
N_FIELDS = 7
# Peak working memory of one step, in fields (8 bytes x voxels), measured with
# tracemalloc at 32 and 64 voxels a side and rounded up.
STEP_FIELDS = {'bays': 20, 'lenia': 24, 'flowrt': 38, 'flow': 26, 'chem': 30}
# Fields a step replaces: only these cost memory in a kept checkpoint.
CHANGING = {'bays': 4, 'lenia': 2, 'flowrt': 2, 'flow': 2, 'chem': 4}
DEFAULT_MEMORY = 2 * 1024 ** 3        # ceiling used when the PC's memory is unknown
MAX_STEPS = 5000
MAX_SECONDS = 1800


def free_memory():
    """Bytes of RAM available now, or None when it cannot be read."""
    try:
        import psutil
        return int(psutil.virtual_memory().available)
    except Exception:
        pass
    try:
        if sys.platform == 'win32':
            class M(ctypes.Structure):
                _fields_ = [('n', ctypes.c_ulong), ('load', ctypes.c_ulong)] + [(k, ctypes.c_ulonglong) for k in 'abcdefg']
            m = M()
            m.n = ctypes.sizeof(M)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            return int(m.b)             # ullAvailPhys
        return os.sysconf('SC_AVPHYS_PAGES') * os.sysconf('SC_PAGE_SIZE')
    except Exception:
        return None


def memory_ceiling():
    """Half of what is free now; a fixed 2 GiB when that is unknown."""
    free = free_memory()
    return (free // 2, True) if free else (DEFAULT_MEMORY, False)


@dataclass(frozen=True)
class Plan:
    shape: tuple
    mode: str
    steps: int
    keep_every: int = 10              # one checkpoint every k steps (0 = none)
    kept_already: int = 1             # checkpoints already in the history
    ms_per_step: float | None = None  # measured on this PC, or None
    gpu: bool = True
    memory_ceiling: int | None = None
    max_steps: int = MAX_STEPS
    max_seconds: int = MAX_SECONDS


@dataclass(frozen=True)
class Estimate:
    lines: tuple                      # (label, bytes)
    memory: int
    ceiling: int
    ceiling_measured: bool
    checkpoints: int
    seconds: float | None
    reasons: tuple = field(default=())

    @property
    def ok(self):
        return not self.reasons


def human(n):
    for unit in ('o', 'Kio', 'Mio', 'Gio'):
        if n < 1024 or unit == 'Gio':
            return f'{n:.0f} {unit}' if unit == 'o' else f'{n:.1f} {unit}'
        n /= 1024


def estimate(plan):
    v = plan.shape[0] * plan.shape[1] * plan.shape[2]
    one = v * FIELD_BYTES
    new = plan.steps // plan.keep_every if plan.keep_every > 0 else 0
    lines = [
        ('État courant (7 champs)', N_FIELDS * one),
        ('Calcul d’un pas (pic mesuré)', STEP_FIELDS[plan.mode] * one),
        (f'Histoire : {plan.kept_already} point(s) de reprise gardés', plan.kept_already * CHANGING[plan.mode] * one),
        (f'Histoire : {new} nouveau(x)', new * CHANGING[plan.mode] * one),
        ('Observation (étiquettes)', v * 5),
        ('Affichage (couleurs' + (' + texture GPU)' if plan.gpu else ')'), v * 4 * (2 if plan.gpu else 1)),
    ]
    memory = sum(b for _, b in lines)
    ceiling, measured = (plan.memory_ceiling, True) if plan.memory_ceiling else memory_ceiling()
    seconds = plan.steps * plan.ms_per_step / 1000 if plan.ms_per_step else None
    reasons = []
    if plan.steps < 1:
        reasons.append('Le nombre de pas doit être au moins 1.')
    if plan.steps > plan.max_steps:
        reasons.append(f'{plan.steps} pas demandés : le plafond est {plan.max_steps} par lancement.')
    if memory > ceiling:
        reasons.append(f'Mémoire prévue {human(memory)} : le plafond est {human(ceiling)}. '
                       'Réduire la grille, ou garder moins de points de reprise.')
    if seconds is not None and seconds > plan.max_seconds:
        reasons.append(f'Durée prévue {seconds:.0f} s : le plafond est {plan.max_seconds} s.')
    return Estimate(tuple(lines), memory, ceiling, measured, new, seconds, tuple(reasons))


def text(e):
    out = [f'{label} : {human(b)}' for label, b in e.lines]
    out.append(f'Total prévu : {human(e.memory)} · plafond : {human(e.ceiling)}'
               + ('' if e.ceiling_measured else ' (mémoire du PC non lue : plafond fixe)'))
    out.append('Durée prévue : ' + (f'{e.seconds:.1f} s' if e.seconds is not None else 'non mesurée (aucun pas encore calculé ici)'))
    out += ['✗ ' + r for r in e.reasons] or ['✓ Le plan tient dans les plafonds.']
    return '\n'.join(out)
