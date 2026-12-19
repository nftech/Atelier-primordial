"""Draft the release notes of a version (1.25.11): the text to paste into the GitHub release.

    python outils/notes_de_version.py dist/Atelier_primordial_1.25.11.zip     writes dist/RELEASE_v1.25.11.md

It takes the newest « New in … » section of README.md (yours to have written), the lines that never change (the
Zenodo record, the sealed engine, how to start, the credits) and the zip's SHA-256. Read it before you paste it.
"""
import hashlib
import re
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent


def newest_section(readme):
    """(heading, body) of the newest « ## New in … » section of the README."""
    m = re.search(r'^## (New in [^\n]*)\n(.*?)(?=^## )', readme, re.M | re.S)
    return (m.group(1).strip(), m.group(2).strip()) if m else ('', '')


def draft(zip_path, version):
    head, body = newest_section((KIT / 'README.md').read_text(encoding='utf-8'))
    sha = hashlib.sha256(Path(zip_path).read_bytes()).hexdigest()
    return f"""# Atelier primordial {version}

Zenodo archives this release as a new version of the Atelier's record: **doi:10.5281/zenodo.25046240** (all versions;
it opens the newest).

The engine (`primordial/univers3d.py`) is unchanged: the same SHA-256 as in 1.22.0. To reproduce the paper and the
sealed Studies 6 to 10 exactly, use 1.22.0 (doi:10.5281/zenodo.25046241). `EMPREINTES.txt` gives the SHA-256 of
every file of this release (`python outils/empreintes.py --check`). Nothing here is declared alive.

## {head}

{body}

## Start

Unzip `{Path(zip_path).name}`, then double-click `Atelier primordial.cmd` on Windows, or run
`./atelier-primordial.sh` on macOS and Linux. Python 3.12 or later; the first start installs the rest. To let the
kit check itself first: `raccourcis/VERIFIER_CE_KIT.cmd`, or `./atelier-primordial.sh parcours`.

SHA-256 of `{Path(zip_path).name}`: `{sha}`

Lenia is Bert Chan's; Flow-Lenia is by Plantec et al. Discord: https://discord.gg/6xhWtqsrdd
"""


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print(__doc__)
        return 2
    z = Path(argv[0])
    m = re.search(r'Atelier_primordial_(\d+\.\d+\.\d+)\.zip$', z.name)
    if not m or not z.exists():
        sys.exit('give the zip made by outils/tout_en_un.py')
    out = z.with_name(f'RELEASE_v{m.group(1)}.md')
    if out.exists():
        sys.exit(f'{out} exists: nothing is written over')
    out.write_text(draft(z, m.group(1)), encoding='utf-8')
    print(out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
