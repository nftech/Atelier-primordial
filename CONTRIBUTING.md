# Contributing

## Words and translations

Every text of the interface has an ID (`lab.window.lancer_le_plan`) and lives in `langs/<variant>/strings.json`.

English (`en`) and French (`fr`) are the base and are complete: start your language from either. A translation keeps
every `{name}` and its format (`{v:.1f}`) and any markup of its source, or it is refused. Labels of the engine's tables
have IDs `lab.label.<table>.<key>`: translate the label, never the key (keys are saved in files).

- **The easy way:** the words page (`wiki.html` on the website). Find a text, read the definitions offered for its
  words, write yours, press "Propose on GitHub". You need a GitHub account.
- **Approval:** a maintainer reads the issue and adds the label `approved`. The workflow
  `.github/workflows/proposition.yml` then checks it with `outils/appliquer_proposition.py` and commits it, with the
  issue number in the commit. A refused proposal gets a comment saying why.
- **With git:** edit `langs/<variant>/strings.json` and open a pull request. `.github/workflows/langues.yml` checks it.
- **A new variant:** "Propose a new variant" on the words page, or copy `modeles_langue/` (see its README).
- **From the app:** click any text and press Ctrl+C. The copied text holds its ID, its source, the file and function
  that show it, the version, the variant and the world on screen. Paste it in your issue. Ctrl+Shift+C copies the ID.

Variant tags say how a text was made: `-x-auto` (machine or AI, not checked), `-x-native` (native speakers),
`-x-chan-native` (native, with the terms of Bert Chan's AI & ALife Glossary, see `langs/glossaire.json`).

## Correct a model

The models of other researchers (`modeles/`: Lenia, asymptotic Lenia, Flow-Lenia, MaCE, Gray-Scott) are our
implementations of published equations, not reviewed by their authors. To correct one, open its file on GitHub and
press the pencil (the models window has a button for it): your change becomes a pull request,
`.github/workflows/modeles.yml` runs `check_model.py` on it with the checker of the main branch, and the maintainer
reads it and merges it. Say which page or equation of the paper the change follows. Details: `modeles/README.md`.

## Code and models

A model of your own goes through the dev kit's writer kit (`devkit/agent_writer/` in this repository, beta): a card, one class, its
components and its tests, checked by `check_model.py`. It can live in your own repository, public or private.

## Rules

Nothing here is declared alive. Name your sources. Keep every result replayable. Texts are CC BY 4.0, code MIT.
