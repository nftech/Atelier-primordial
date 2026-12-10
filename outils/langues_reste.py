"""List the interface texts that have no ID yet: what the next translation pass, or a contributor, should wrap.

    python outils/langues_reste.py            a count per file
    python outils/langues_reste.py --all      every text, with its line

A text counts when it is a string in a window file that looks like words (letters and a space, or accents), is not a
docstring, and is not inside tr(). Built texts (f-strings) are counted apart: they need a template with names.
Some are not interface at all (file names, keys): the list is a starting point, not a verdict.
"""
import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORDS = re.compile(r"[A-Za-zÀ-ÿ]{2,}.*\s.*[A-Za-zÀ-ÿ]{2,}|[À-ÿ]")


def scan(path):
    tree = ast.parse(path.read_text(encoding='utf-8'))
    inside, docs = set(), set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and getattr(n.func, 'id', '') == 'tr':
            inside |= {id(a) for a in ast.walk(n)}
        if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and n.body and isinstance(n.body[0], ast.Expr) \
                and isinstance(n.body[0].value, ast.Constant):
            docs.add(id(n.body[0].value))
    plain, built = [], []
    for n in ast.walk(tree):
        if id(n) in inside or id(n) in docs:
            continue
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and WORDS.search(n.value) and '/' not in n.value[:3]:
            plain.append((n.lineno, n.value))
        elif isinstance(n, ast.JoinedStr):
            built.append((n.lineno, ast.unparse(n)[:90]))
    return sorted(plain), sorted(built)


def main():
    files = sorted((ROOT / 'primordial' / 'app').glob('*.py'))
    total_p = total_b = 0
    for p in files:
        plain, built = scan(p)
        if not plain and not built:
            continue
        total_p, total_b = total_p + len(plain), total_b + len(built)
        print(f'{p.name:22} {len(plain):4} texts, {len(built):4} built texts')
        if '--all' in sys.argv:
            for line, v in plain:
                print(f'   {line:5}  {v[:100]!r}')
            for line, v in built:
                print(f'   {line:5}  (built) {v}')
    print(f'\n{total_p} texts and {total_b} built texts still without an ID.')


if __name__ == '__main__':
    main()
