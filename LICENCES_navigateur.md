# Licences of what the browser page (play.html) serves

- **Atelier primordial** (`engine.py`, `worker.js`, `index.html`, `kit.zip`): MIT licence, Sébastien Rouxel 2026. The same Python files as the open kit 1.21.0.
- **Pyodide 0.27.7** (`pyodide/pyodide.js`, `pyodide.asm.js`, `pyodide.asm.wasm`, `python_stdlib.zip`, `pyodide-lock.json`): Mozilla Public License 2.0. Source and licence: https://github.com/pyodide/pyodide . The files are served unchanged, as released.
- **CPython** (inside Pyodide's standard library): Python Software Foundation License.
- **NumPy 2.0.2** (`pyodide/numpy-2.0.2-cp312-cp312-pyodide_2024_0_wasm32.whl`): BSD 3-Clause licence. Source: https://github.com/numpy/numpy . The wheel is the one released with Pyodide 0.27.7 (SHA-256 ebb61241d962…, as in pyodide-lock.json).

Built on Lenia (Bert Wang-Chak Chan) and Flow-Lenia (Erwan Plantec, Gautier Hamon, Mayalen Etcheverry, Pierre-Yves Oudeyer, Clément Moulin-Frier, Bert Wang-Chak Chan).
