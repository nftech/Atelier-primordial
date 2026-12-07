// The kit's Python engine, in a worker so the page stays responsive. Pyodide and NumPy are served from the same folder (flat: no sub-folder needed).
importScripts('pyodide.js');
let py = null, E = null, running = false, busy = false, every = 2, quality = 'vite';

function post(type, data, transfer) { postMessage(Object.assign({ type }, data || {}), transfer || []); }

async function init() {
  post('status', { text: 'Loading Python (first time only, then cached)…' });
  py = await loadPyodide({ indexURL: './' });
  post('status', { text: 'Loading NumPy…' });
  await py.loadPackage('numpy');
  post('status', { text: 'Loading the lab…' });
  const kit = await (await fetch('kit.zip')).arrayBuffer();
  py.unpackArchive(kit, 'zip', { extractDir: '/home/pyodide/kit' });
  py.FS.writeFile('/home/pyodide/kit/engine.py', await (await fetch('engine.py')).text());
  py.runPython("import sys; sys.path.insert(0, '/home/pyodide/kit')");
  E = py.pyimport('engine');
  post('ready', { names: JSON.parse(E.names()), version: py.runPython('import primordial, numpy; primordial.VERSION + " · NumPy " + numpy.__version__') });
}

function frame(q) {
  const t0 = performance.now();
  const r = E.render(q || quality).toJs();
  const w = r[0], h = r[1];
  const px = new Uint8ClampedArray(r[2].buffer ? r[2] : r[2]);
  const facts = JSON.parse(E.facts());
  post('frame', { w, h, px, facts, ms: performance.now() - t0 }, [px.buffer]);
}

async function loop() {
  if (busy) return;
  busy = true;
  while (running) {
    const t0 = performance.now();
    const res = E.step(every);
    frame();
    if (res === 'over') {
      running = false;
      post('over', { facts: JSON.parse(E.facts()) });
      frame('fin');
      break;
    }
    post('speed', { ms: performance.now() - t0 });
    await new Promise(r => setTimeout(r, 0));          // let messages in (clicks, pause)
  }
  busy = false;
}

onmessage = async (e) => {
  const m = e.data;
  try {
    if (m.type === 'init') await init();
    else if (m.type === 'start') { running = false; E.start(m.world, m.size, m.seed || null); frame(); }
    else if (m.type === 'run') { running = true; loop(); }
    else if (m.type === 'pause') { running = false; setTimeout(() => frame('fin'), 30); }
    else if (m.type === 'view') { E.set_view(m.turn ?? null, m.open ?? null, m.mode ?? null, m.look ?? null); if (!running) frame(m.fine ? 'fin' : 'vite'); }
    else if (m.type === 'every') every = m.every;
    else if (m.type === 'game') { E.new_game(); frame(); running = true; loop(); }
    else if (m.type === 'click') { const r = E.click(m.x, m.y, m.destroy, m.radius); post('clicked', { result: r, facts: JSON.parse(E.facts()) }); if (!running) frame(); }
    else if (m.type === 'sheet') post('sheet', { kind: m.kind, text: m.kind === 'game' ? E.game_sheet(m.player || '') : E.creature_sheet() });
    else if (m.type === 'open') {
      running = false;
      const target = E.start_from(m.text);
      post('status', { text: 'Replaying the shared creature to step ' + target + '…' });
      let f = JSON.parse(E.facts());
      while (f.pas < target) { E.step(Math.min(10, target - f.pas)); f = JSON.parse(E.facts()); if (f.pas % 50 === 0) frame(); }
      frame('fin');
      post('status', { text: 'Shared creature at step ' + target + '.' });
    }
  } catch (err) {
    post('error', { text: String(err) });
  }
};
