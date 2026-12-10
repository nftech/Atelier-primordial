// The models of other researchers, in a worker so the page stays responsive. Pyodide and NumPy come from the same folder.
importScripts('pyodide.js');
let py = null, D = null, running = false, busy = false, mode = 'one', every = 1, speeds = {}, names = [];

function post(type, data, transfer) { postMessage(Object.assign({ type }, data || {}), transfer || []); }

async function init(files) {
  post('status', { text: 'Loading Python (first time only, then cached)…' });
  py = await loadPyodide({ indexURL: './' });
  post('status', { text: 'Loading NumPy…' });
  await py.loadPackage('numpy');
  post('status', { text: 'Loading the models…' });
  py.FS.mkdirTree('/home/pyodide/m');
  for (const [url, name] of files) py.FS.writeFile('/home/pyodide/m/' + name, await (await fetch(url)).text());
  py.runPython("import sys; sys.path.insert(0, '/home/pyodide/m')");
  D = py.pyimport('models_driver');
  names = files.map(f => f[1]).filter(n => !['compare.py', 'models_driver.py'].includes(n)).map(n => n.replace(/\.py$/, ''));
  post('ready', { models: JSON.parse(D.load(JSON.stringify(names))) });
}

function picture(r) {
  const out = r.toJs(); r.destroy && r.destroy();
  const px = new Uint8ClampedArray(out[2]);
  return { w: out[0], h: out[1], px };
}

async function loop() {
  if (busy) return;
  busy = true;
  while (running) {
    if (mode === 'one') {
      const facts = JSON.parse(D.step(every));
      const p = picture(D.render());
      post('frame', Object.assign(p, { facts }), [p.px.buffer]);
      if (facts.broke) { running = false; post('stopped', {}); }
    } else {
      const facts = JSON.parse(D.side_step(JSON.stringify(speeds)));
      for (let i = 0; i < facts.length; i++) {
        const p = picture(D.side_render(i));
        post('small', Object.assign(p, { i, facts: facts[i] }), [p.px.buffer]);
      }
    }
    await new Promise(r => setTimeout(r, 0));
  }
  busy = false;
}

onmessage = async (e) => {
  const m = e.data;
  try {
    if (m.type === 'init') await init(m.files);
    else if (m.type === 'start') {
      mode = 'one'; running = false;
      const facts = JSON.parse(D.start(m.stem, m.size, m.seed, JSON.stringify(m.without || []), m.dim || 2));
      every = m.every || 1;
      const p = picture(D.render());
      post('frame', Object.assign(p, { facts }), [p.px.buffer]);
      running = true; loop();
    }
    else if (m.type === 'side') {
      mode = 'side'; running = false; speeds = m.speeds || {};
      D.side_start(JSON.stringify(names), m.size, m.seed, m.dim || 2);
      running = true; loop();
    }
    else if (m.type === 'every') every = m.every;
    else if (m.type === 'pause') running = false;
    else if (m.type === 'run') { running = true; loop(); }
  } catch (err) {
    running = false;
    post('error', { text: String(err) });
  }
};
