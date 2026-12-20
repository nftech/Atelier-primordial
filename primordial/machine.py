"""python -m primordial machine [--vite] [--appliquer]      Measure this computer (1.25.7): what it runs well.

The lab's computer is small (2 cores); yours may not be. This measures the sealed engine's step on YOUR machine, for
cubes of growing size and for several numbers of cores, and says:
  - the number of cores that is fastest here (more is not always faster: the memory bus fills up);
  - the biggest cube that stays comfortable to watch (a step in 0.3 s or less);
  - the biggest cube for a long run (a step in 3 s or less, within 70 % of the memory), and how many steps an hour.
The world measured is a cloud with the rules of a catalogue glider (nuages.py), a few steps each; the numbers the
engine computes do not depend on the number of cores, only the time does. It stops growing when a step takes more
than 6 s or the memory would not fit. --vite: up to a cube of 96 only. --appliquer: keep the fastest number of cores in
the settings. The result is printed and kept in <data folder>/machine/mesure_NNN.json; the Clouds tab reads the newest
one (« Measure this computer »). Nothing of the engine changes.
"""
import json
import os
import platform
import sys
import time
from pathlib import Path

SIDES = (32, 48, 64, 96, 128, 160, 192, 256)
COMFORT_MS, LONG_MS, STOP_MS, MEMORY_SHARE = 300., 3000., 6000., .7          # PROPOSALS


def memory():
    """The computer's memory in bytes, or None when it cannot be read."""
    try:
        import psutil
        return int(psutil.virtual_memory().total)
    except Exception:
        pass
    try:
        if os.name == 'nt':
            import ctypes

            class Status(ctypes.Structure):
                _fields_ = [('dwLength', ctypes.c_ulong), ('dwMemoryLoad', ctypes.c_ulong)] + [
                    (k, ctypes.c_ulonglong) for k in ('ullTotalPhys', 'ullAvailPhys', 'ullTotalPageFile', 'ullAvailPageFile',
                                                      'ullTotalVirtual', 'ullAvailVirtual', 'sullAvailExtendedVirtual')]
            st = Status()
            st.dwLength = ctypes.sizeof(Status)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st))
            return int(st.ullTotalPhys)
        return int(os.sysconf('SC_PAGE_SIZE') * os.sysconf('SC_PHYS_PAGES'))
    except Exception:
        return None


def core_choices(cores):
    """The numbers of cores worth measuring; one only without scipy (NumPy's Fourier transform uses one)."""
    try:
        import scipy  # noqa: F401
    except ImportError:
        return [1]
    return sorted({c for c in (1, 2, 4, cores // 2, cores - 1, cores, 8, 12, 16) if 1 <= c <= cores})


def time_step(n, workers, steps=2, rules='Y015'):
    """Milliseconds a step of a cloud of side n takes with `workers` cores (the best of `steps`, after one to warm up)."""
    import contextlib
    try:
        from scipy import fft
        cores = fft.set_workers(workers)
    except ImportError:                                    # NumPy's Fourier transform: one core, whatever is asked
        cores = contextlib.nullcontext()
    from . import nuages, univers3d as U
    from .bases import universe
    settings, channels, emptied, _ = nuages.rules_of(rules)
    s = U.from_json(settings)
    s['murs'] = [0, 0, 0]
    u = universe(s, n=n, channels=channels)
    u.A[:] = nuages.cloud(n, channels, .05, 6., 1, emptied, 1.)
    u.G[:] = nuages.patches(n, len(u.P), 6., 1)
    best = None
    with cores:
        u.step()
        for _ in range(steps):
            t0 = time.perf_counter()
            u.step()
            dt = (time.perf_counter() - t0) * 1000
            best = dt if best is None else min(best, dt)
    return best


def advice(rows, mem, cores):
    """From the rows [dict(cote, coeurs, ms)]: the fastest cores, the comfortable and long-run sizes."""
    from .nuages import BYTES_PER_CELL
    best = {}
    for r in rows:
        if r['cote'] not in best or r['ms'] < best[r['cote']]['ms']:
            best[r['cote']] = r
    fits = lambda n: mem is None or n ** 3 * BYTES_PER_CELL <= MEMORY_SHARE * mem  # noqa: E731
    comfy = max((n for n, r in best.items() if r['ms'] <= COMFORT_MS and fits(n)), default=min(best))
    long_ = max((n for n, r in best.items() if r['ms'] <= LONG_MS and fits(n)), default=comfy)
    biggest = max(best)
    votes = [best[n]['coeurs'] for n in best if n >= min(64, biggest)]
    workers = max(set(votes), key=votes.count)
    return dict(coeurs=workers, confort=comfy, confort_ms=round(best[comfy]['ms']), long=long_, long_ms=round(best[long_]['ms']),
                long_pas_par_heure=int(3600000 / best[long_]['ms']), meilleur={str(n): r for n, r in sorted(best.items())})


def measure(quick=False, say=print, stop=lambda: False, sides=SIDES):
    """Run the measure; returns the result (also what is saved). `say` gets one line at a time."""
    from . import VERSION
    from .nuages import BYTES_PER_CELL
    cores, mem = os.cpu_count() or 1, memory()
    say(f'Atelier primordial {VERSION} · {platform.system()} {platform.release()} · {platform.processor() or platform.machine()}')
    say(f'{cores} cores' + (f', {mem / 1e9:.0f} GB of memory' if mem else ', memory unknown'))
    rows, choices = [], core_choices(cores)
    for n in sides:
        if quick and n > 96:
            break
        if mem and n ** 3 * BYTES_PER_CELL > MEMORY_SHARE * mem:
            say(f'cube of {n}: needs about {n ** 3 * BYTES_PER_CELL / 1e9:.1f} GB, more than {int(MEMORY_SHARE * 100)} % of the memory: not tried')
            break
        line, slow = [], True
        for c in choices:
            if stop():
                break
            ms = time_step(n, c, steps=2 if n <= 96 else 1)
            rows.append(dict(cote=n, coeurs=c, ms=round(ms, 1)))
            line.append(f'{c} core{"s" if c > 1 else ""}: {ms:,.0f} ms')
            slow = slow and ms > STOP_MS
        say(f'cube of {n:3d} · ' + ' · '.join(line))
        if len(choices) > 3 and n >= 64:                          # past 64: only the three fastest numbers of cores
            here = sorted((r for r in rows if r['cote'] == n), key=lambda r: r['ms'])[:3]
            choices = sorted(r['coeurs'] for r in here)
        if slow or stop():
            break
    if not rows:
        return None
    out = dict(format='machine/1', kit=VERSION, systeme=f'{platform.system()} {platform.release()}', processeur=platform.processor() or platform.machine(),
               coeurs_machine=cores, memoire=mem, lignes=rows, conseil=advice(rows, mem, cores),
               quand=time.strftime('%Y-%m-%dT%H:%M:%S'))
    a = out['conseil']
    say('')
    say(f"Fastest here: {a['coeurs']} core{'s' if a['coeurs'] > 1 else ''}.")
    say(f"Comfortable to watch: a cube of {a['confort']} ({a['confort_ms']} ms a step).")
    say(f"For a long run: a cube of {a['long']} ({a['long_ms']} ms a step, about {a['long_pas_par_heure']:,} steps an hour).")
    return out


def cost(result, n):
    """(milliseconds a step, cores) a cube of side n should take on the measured computer: the measured value when
    that side was tried, else scaled from the nearest measured side by the number of cells (n³ log n)."""
    import math
    best = {int(k): v for k, v in result['conseil']['meilleur'].items()}
    if n in best:
        return best[n]['ms'], best[n]['coeurs']
    k = min(best, key=lambda m: abs(math.log(m / n)))
    return best[k]['ms'] * (n ** 3 * math.log(n)) / (k ** 3 * math.log(k)), best[k]['coeurs']


def side_for(extent, bodies=1, room=3.):
    """The content first: the side of a cube that holds `bodies` bodies of `extent` cells across with `room` times
    their size each to move in (a PROPOSAL), rounded up to a multiple of 16 (lengths the transform handles fast)."""
    need = extent * room * max(bodies, 1) ** (1 / 3)
    return int(max(32, -(-need // 16) * 16))


def save(result, folder):
    d = Path(folder) / 'machine'
    d.mkdir(parents=True, exist_ok=True)
    k = 1
    while (d / f'mesure_{k:03d}.json').exists():
        k += 1
    f = d / f'mesure_{k:03d}.json'
    f.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding='utf-8')
    return f


def newest(folder):
    """The newest saved measure of this data folder, or None."""
    fs = sorted((Path(folder) / 'machine').glob('mesure_*.json'))
    try:
        return json.loads(fs[-1].read_text(encoding='utf-8')) if fs else None
    except (OSError, ValueError):
        return None


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    from . import langues
    res = measure(quick='--vite' in argv)
    if res is None:
        return 1
    folder = langues.settings().get('dossier') or str(Path.home() / 'Atelier primordial')
    print('kept in', save(res, folder))
    if '--appliquer' in argv:
        langues.save_settings(coeurs=res['conseil']['coeurs'])
        print(f"the Atelier will use {res['conseil']['coeurs']} cores (Settings can change it)")
    else:
        print('To keep this number of cores: run again with --appliquer, or set it in the window\'s Settings.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
