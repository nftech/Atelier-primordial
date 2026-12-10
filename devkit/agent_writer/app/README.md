# The app

One page that does the whole ramp: paste the math, let Claude write the module (or paste your own), check it and
watch it with and without each component. It runs Python and NumPy inside the page (Pyodide), with the same
`check_model.py` and `compare.py` as the kit, so the app and the command line give the same report.

The seven `.txt` files are copies of the kit's files; after changing the kit, copy them again:

    cp ../../compare.py compare.py.txt
    cp ../check_model.py check_model.py.txt
    cp ../1_WRITE_YOUR_MODEL.md brief.md.txt
    cp ../example_gray_scott.py example.py.txt
    cp ../model_template.py template.py.txt

What the writer is told is `brief.md.txt`, the top of `compare.py`, the example, and two lines on the output
format (in `index.html`, function `prompt`). Nothing else. To calibrate it, see `3_CALIBRATE_THE_WRITER.md`.

Python in the page: Pyodide 0.26.4 (from its npm package) and Pyodide's build of NumPy 1.26.4 (from Pyodide's
release on GitHub), in `pyodide/`. The page fetches nothing from other sites: an artifact may not. The artifact
host serves no `.zip`, so Python's standard library and the NumPy package travel as base64 text
(`python_stdlib.zip.b64.txt`, `numpy.whl.b64.txt`) and are decoded in the page. The first run downloads about
30 MB. Pyodide is under the Mozilla Public License 2.0 and NumPy under the BSD licence; their files are unchanged
apart from that encoding.

To publish your own copy, publish `index.html`, the seven `.txt` files and the `pyodide/` folder, with the same
paths, and declare the capabilities `sample` and `downloads`.

Level of confidence: the checker gives the same report in the page as on the command line (Python 3.12, NumPy 1.26,
tested outside the browser). The page was run in a copy of the artifact viewer ("All checks passed", films playing)
and by the author in his own browser. The writer passed two calibration traps it had not seen (cases 03 and 05).
