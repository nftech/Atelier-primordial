# The Atelier primordial: what it is, and its dated record

The Atelier primordial is a three-dimensional Flow-Lenia laboratory written by Sébastien Rouxel, an independent researcher in France ([ORCID 0009-0001-4877-6225](https://orcid.org/0009-0001-4877-6225)). It runs on one home computer, in Python with NumPy and PySide6. It adds kingdoms, light, food and a simulated CRISPR, which acts on parameters written as genes of four letters. Every hypothesis is written before any world is run; the main studies are sealed and run blind. Nothing in it is declared alive.

## Dated record

Each line below can be checked by anyone: a Zenodo record carries its own date, and a fingerprint (SHA-256) proves that a file has not changed since.

| What | Where it is dated | Reference |
|---|---|---|
| Paper, version 1 | Zenodo record | [doi:10.5281/zenodo.24850515](https://doi.org/10.5281/zenodo.24850515) |
| Paper, version 2, with a French translation | Zenodo record | [doi:10.5281/zenodo.24855332](https://doi.org/10.5281/zenodo.24855332) |
| Study 6 pre-registration, deposited before any of its worlds ran | Zenodo record | [doi:10.5281/zenodo.24856157](https://doi.org/10.5281/zenodo.24856157) |
| Study 6 sealed: the fingerprints of its protocol, scripts and key, written before the first world | `SCEAU_ETUDE_6.txt`, 2026-12-07 03:32:57 (the author's computer, local time) | this kit; checked by `verifier.py` |
| Paper, version 3 (English and French), technical addendum, data | Zenodo record, 7 December 2026 | [doi:10.5281/zenodo.24926102](https://doi.org/10.5281/zenodo.24926102) |
| This kit, 1.22.0 (MIT), with its user manual and example bank: the version the paper and Studies 6 to 10 ran | its GitHub release, archived by Zenodo (`.zenodo.json`), 10 December 2026 | [doi:10.5281/zenodo.25046241](https://doi.org/10.5281/zenodo.25046241) |
| Study 10: data, seeds, method and videos | Zenodo record, 17 December 2026 | [doi:10.5281/zenodo.25317469](https://doi.org/10.5281/zenodo.25317469) |
| This kit, 1.25.6 (MIT), with dev kit 1.2.2, its user manual, the glider register and the leads P001 to P021 with their seeds | Zenodo record, a new version of 1.22.0's, 19 December 2026 | [doi:10.5281/zenodo.25046240](https://doi.org/10.5281/zenodo.25046240) (all versions) |

## The fingerprints of this kit

`EMPREINTES.txt` lists the SHA-256 of every file in the kit. Once the kit is deposited on Zenodo, that record dates it: anyone can then check that a copy is the one deposited.

## Credits

Built on Lenia (Bert Wang-Chak Chan) and on Flow-Lenia (Erwan Plantec, Gautier Hamon, Mayalen Etcheverry, Pierre-Yves Oudeyer, Clément Moulin-Frier, Bert Wang-Chak Chan). The models folder writes from their papers asymptotic Lenia (Takako Kawaguchi, Reiji Suzuki, Takaya Arita, Bert Chan), MaCE (Vassilis Papadopoulos, Etienne Guichard) and Gray-Scott (John E. Pearson): our implementations, not reviewed by their authors. The code was written with Claude (Anthropic), an AI coding assistant, under rules set by the author.
