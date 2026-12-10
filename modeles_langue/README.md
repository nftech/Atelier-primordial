# Your own language variant

1. Copy this folder and rename it with your tag: language, then `-x-` and how it is made. `ko-x-native`, `wo-x-native`,
   `pt-BR-x-auto`, `ja-x-chan-native` (native, with the terms of Bert Chan's glossary).
2. In `meta.json`: the same tag, the name shown in the menu, the parents a missing text falls back to.
3. In `strings.json`: `{"ID": "your text"}`. The IDs and their source texts are in `langs/catalogue.json`, and on the
   words page (`wiki.html`). In the app, click a text and press Ctrl+Shift+C to copy its ID.
4. **Public:** put it in `langs/` and open a pull request, or propose text by text from the words page.
   **Private:** keep it in your own repository (public or private) and clone it into
   `Documents/Atelier primordial/langues/<tag>/` (or `langues/` in the data folder chosen in the launcher). The app
   lists it in its Language menu; on your computer it wins over a public variant with the same tag.
5. `python -m pytest tests/test_langues.py -k "Catalogue or Fallback"` checks it.
