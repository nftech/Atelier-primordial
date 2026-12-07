# Putting the browser version online

This folder is a complete static page. On GitHub Pages:

1. In the repository of the site (nftech/Atelier-primordial), use **Add file → Upload files** and drag the whole `play` folder (with its `pyodide` folder inside). Every file is under GitHub's 25 MB limit; the biggest is `pyodide.asm.wasm`, 10 MB.
2. **Commit changes.** After a minute or two the page is at https://nftech.github.io/Atelier-primordial/play/

Anyone else can host it the same way on any static host. It needs no server program: Python runs in the visitor's browser.

To check it on your own computer first: `python -m http.server 8000` in the folder that holds `play`, then open http://localhost:8000/play/ (opening index.html directly from the disk does not work: browsers block workers on file:// pages).
