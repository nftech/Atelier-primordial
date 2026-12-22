// The miner's worker: the kit's own Python (the sealed engine, unchanged) in the browser, with Pyodide.
// A world is computed in pieces of 10 steps (enregistre_web.follow_steps, the same numbers as tournoi.follow_in_cube),
// so « Stop » and « Next world » stop it between two pieces, without reloading the engine.
import { loadPyodide } from './pyodide/pyodide.mjs';
const PY = `
import json
import numpy as np
from primordial import tournoi as T
from primordial import enregistre_web as RW

def params(date):
    return json.dumps(T.day_params(date))

JOB = [None]

def job(date, numero, univers, emit):
    w = T.day_world(date, numero, univers)
    e = T.day_entry(date, numero, univers=univers)
    emit(json.dumps(dict(type='start', numero=numero, name=T.auto_name(e), P=w['reglages']['P'][0], ws=w['reglages']['seed'],
                         bs=w['graine'], fp=T.fingerprint(e)[:12])), None)
    rec = RW.Recording(date, numero, univers, T.auto_name(e), e)
    scale = [None]
    def watch(t, A, pos):
        if scale[0] is None:
            scale[0] = float(np.percentile(A.sum(0), 99.9)) or 1.
        data = np.clip(A / scale[0] * 255, 0, 255).astype(np.uint8).tobytes()
        emit(json.dumps(dict(type='frame', t=t, pos=[round(float(x), 2) for x in pos])), data)
        rec.watch(t, pos, T.STEPS)
    out = None
    for x in RW.follow_steps(w['reglages'], w['graine'], progress=lambda t, n: emit(json.dumps(dict(type='progress', t=t, n=n)), None),
                             watch=watch, watch_every=1, emptied=T.TWO_CHANNEL.get(univers, -1)):
        if x is None:
            yield
        else:
            out = x
    d, st, cells, hops = out
    voyage = bool(d >= T.TRAVEL and st >= T.STRAIGHT)
    emit(json.dumps(dict(type='done', univers=univers, numero=numero, distance=round(d, 2), rectitude=round(st, 3), cases=cells, sauts=hops,
                         voyage=voyage)), None)
    try:                                                   # the world as a run, for the library (never stops the mining)
        b = rec.finish(d, voyage)
        emit(json.dumps(dict(type='run', univers=univers, numero=numero, adresse=rec.r.fiche['adresse'], nom=rec.r.fiche['nom'], voyage=voyage, octets=len(b))), b)
    except Exception as x:
        emit(json.dumps(dict(type='runerror', message=str(x)[-300:])), None)

def start(date, numero, univers, emit):
    JOB[0] = job(date, numero, univers, emit)

def advance():
    if JOB[0] is None:
        return False
    try:
        next(JOB[0])
        return True
    except StopIteration:
        JOB[0] = None
        return False

def stop():
    JOB[0] = None
`;
let py = null, id = null, gen = 0, advance = null;
function emit(msg, bytes) {
  const m = JSON.parse(msg);
  m.id = id;
  if (bytes) { m.data = bytes.toJs(); bytes.destroy(); postMessage(m, [m.data.buffer]); } else postMessage(m);
}
function pump(g) {                                         // one piece, then the page's messages, then the next piece
  if (g !== gen) return;
  let more = false;
  try { more = advance(); } catch (e) { postMessage({ type: 'error', id, message: String(e && e.message || e).slice(-600) }); return; }
  if (more) setTimeout(() => pump(g), 0);
}
onmessage = async (ev) => {
  const m = ev.data;
  try {
    if (m.type === 'init') {
      py = await loadPyodide({ indexURL: new URL('./pyodide/', import.meta.url).href });
      await py.loadPackage('numpy');
      const zip = await (await fetch(new URL('./primordial_core.zip?v=runs2', import.meta.url))).arrayBuffer();
      py.unpackArchive(zip, 'zip');
      py.runPython(PY);
      advance = py.globals.get('advance');
      postMessage({ type: 'ready', params: JSON.parse(py.globals.get('params')(m.date)) });
    } else if (m.type === 'run') {
      gen++; py.globals.get('stop')(); id = m.id;
      py.globals.get('start')(m.date, m.numero, m.univers || 1, emit);
      const g = gen; setTimeout(() => pump(g), 0);
    } else if (m.type === 'stop') {
      gen++; py.globals.get('stop')(); id = null;
    }
  } catch (e) { postMessage({ type: 'error', id, message: String(e && e.message || e).slice(-600) }); }
};
