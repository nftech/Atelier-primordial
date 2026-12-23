"""The dev kit's manual as one PDF, from its own Markdown files.

    pip install markdown playwright && playwright install chromium
    python make_manual.py OUT.pdf

Needs these two only for the PDF; nothing else in the dev kit uses them.
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PARTS = ['BUILD_ON_TOP.md', 'kits/sapin/LISEZ_MOI_SAPIN.md', 'MANUAL.md', 'MATHS.md', 'SCALING.md', 'agent_writer/README.md', 'agent_writer/0_THE_MATH_IN_PYTHON.md', 'agent_writer/1_WRITE_YOUR_MODEL.md',
         'agent_writer/2_CHECK_BY_HAND.md', 'agent_writer/3_CALIBRATE_THE_WRITER.md']
CSS = """@page{size:A4;margin:18mm 17mm 18mm}body{font:10.6pt/1.5 "Noto Sans","DejaVu Sans",sans-serif;color:#1b1e27}
h1{font-size:21pt;line-height:1.15;margin:0 0 6mm;color:#0f6f64}section{break-before:page}h1:not(:first-child){margin-top:10mm}h2{font-size:14pt;margin:8mm 0 2mm;color:#0f6f64}h3{font-size:11.5pt;margin:5mm 0 1mm}
h1,h2,h3{break-after:avoid}code{font:9pt "DejaVu Sans Mono",monospace;background:#f1f3f2;padding:0 2px;overflow-wrap:anywhere}
pre{background:#f1f3f2;padding:3mm;border-radius:2mm;break-inside:avoid;white-space:pre-wrap}pre code{padding:0;font-size:8.4pt}
table{border-collapse:collapse;width:100%;font-size:9.2pt;margin:3mm 0}td,th{border-bottom:.3mm solid #d5d9d8;padding:1.4mm 2mm;text-align:left;vertical-align:top}tr{break-inside:avoid}
img{max-width:100%;max-height:120mm;display:block;margin:4mm auto;break-inside:avoid}a{color:#0f6f64;overflow-wrap:anywhere}.cover h1{font-size:30pt;margin-top:30mm}.cover p{max-width:130mm}"""
COVER = """<div class="cover"><h1>Atelier primordial: open dev kit 1.4 (beta)</h1><p><b>Build on the Atelier, build a kit, write a model.</b></p>
<p>Dev kit 1.4 · 23 December 2026 · for the Atelier 1.29.1 · Sébastien Rouxel · code MIT, texts and pictures CC BY 4.0</p>
<img src="figures/three_trees.png" alt=""><p>Three trees of matter with the same start and three draws of rules, at steps 0, 6, 16, 40 and 150 (example kit « The tree »).</p>
<p>A beta, shared to be corrected. Nothing here is declared alive. Built on Lenia (Bert Chan), Flow-Lenia (Plantec and colleagues) and MaCE (Papadopoulos and Guichard).</p>
<p>https://github.com/nftech/Atelier-primordial (folder devkit/) · https://nftech.github.io/Atelier-primordial/devkit.html</p></div>"""


def body():
    import markdown
    out = [COVER]
    for p in PARTS:
        f = HERE / p
        if not f.exists():
            raise SystemExit(f'missing: {p}')
        h = markdown.markdown(f.read_text(encoding='utf-8'), extensions=['tables', 'fenced_code', 'sane_lists'])
        base = f.parent.relative_to(HERE).as_posix()
        h = re.sub(r'src="(?!http)([^"]+)"', lambda m: f'src="{"" if base == "." else base + "/"}{m[1]}"', h)
        out.append(f'<section>{h}</section>')
    return f'<!doctype html><html lang="en"><meta charset="utf-8"><title>Atelier primordial: open dev kit 1.4</title><style>{CSS}</style><body>' + '\n'.join(out)


def main(out):
    from playwright.sync_api import sync_playwright
    page_file = HERE / '_manual.html'
    page_file.write_text(body(), encoding='utf-8')
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch()
            page = b.new_page()
            page.goto(page_file.as_uri())
            page.wait_for_load_state('networkidle')
            broken = page.evaluate("[...document.images].filter(i=>!i.naturalWidth).map(i=>i.src)")
            if broken:
                raise SystemExit(f'pictures not found: {broken}')
            page.pdf(path=out, prefer_css_page_size=True, print_background=True, display_header_footer=True, header_template='<span></span>',
                     footer_template='<div style="font-size:8px;color:#666;width:100%;text-align:center">Atelier primordial · open dev kit 1.4 · <span class="pageNumber"></span> / <span class="totalPages"></span></div>')
            b.close()
    finally:
        page_file.unlink()


if __name__ == '__main__':
    main(sys.argv[1])
