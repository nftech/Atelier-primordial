# The models of the Atelier primordial 1.22.0

Seven modules written with the writer kit, copied from the Atelier's `modeles/` folder (10 December 2026). Each one
passes `python check_model.py atelier_models/<file>` from the `agent_writer/` folder.

| File | Model |
|---|---|
| `lenia.py` | Lenia (Chan 2019) |
| `asymptotic_lenia.py` | Asymptotic Lenia (Kawaguchi, Suzuki, Arita and Chan 2024) |
| `flow_lenia.py` | Flow-Lenia (Plantec et al. 2023) |
| `mace.py` | MaCE (Papadopoulos and Guichard 2025) |
| `gray_scott.py` | Gray-Scott reaction and diffusion (as simulated by Pearson 1993) |
| `rouxel_lenia.py` | Rouxel Lenia+ at one rule (Rouxel 2026) |
| `metaordial.py` | The metaordial model: the parts of all of them in one rule |

These are our implementations of the published equations, not the authors' code, and no author has reviewed them.
A mistake? Correct it in the Atelier's `modeles/` folder on GitHub: https://github.com/nftech/Atelier-primordial
Nothing here is declared alive.
