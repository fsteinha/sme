# tablet_editor (prototype)

A lightweight Kivy-based Markdown editor prototype with a chunked file backend, simple settings, and spellcheck integration.

This repository contains a small prototype editor implemented in Python using Kivy for the GUI. It is intended as a starting point for the real implementation described in `realisierungskonzept.md`.

Features
- Kivy GUI only (no terminal fallback)
- Chunked file I/O for large files (`src/editor.py`)
- Open / Save / Save As with atomic writes
- Settings popup (font family, font size, spellcheck language)
- Font chooser (desktop fonts via `fc-list`) and spinner control
- MRU persistence in XDG config (`src/settings.py`)

Quick start
1. Create and activate a Python virtual environment (recommended):

```bash
python -m venv venv
source venv/bin/activate
```

2. Install requirements:

```bash
pip install -r requirements.txt
```

3. Run the prototype:

```bash
python ./src/main.py [optional-file.md]
```

If no file is given the app creates a temporary untitled document and you can open files from the GUI using the Open button.

Settings
- Open the `Settings` button in the toolbar.
- Choose a font (dropdown) and font size, and the editor will apply them immediately and save into your config file.
- The chosen spellcheck language is persisted as `spell_lang` in the settings JSON.

Fonts
- On Linux the prototype enumerates system fonts using `fc-list`. If you want extra fonts installed, we provide a convenience script at `scripts/install_fonts.sh` that will attempt to install common font packages using `apt`, `dnf`, or `pacman` (requires sudo).

Configuration file location
- Settings are stored in `$XDG_CONFIG_HOME/tablet_editor/settings.json` or `~/.config/tablet_editor/settings.json`.

Notes and limitations
- This is a prototype: features like undo/redo are basic, spellcheck requires optional system packages (e.g., `pyenchant`), and the font chooser uses `fc-list` on Linux only.
- The Kivy GUI must be available in your environment — if Kivy is not installed the app will fail to start.

Development
- Source lives under `src/`:
	- `src/editor.py` — chunked file backend
	- `src/kivy_app.py` — GUI and dialogs
	- `src/settings.py` — settings persistence
	- `src/markdown_renderer.py` — markdown -> HTML preview helper
	- `src/spellcheck.py` — spellcheck adapter

Contributing
- This is an early prototype. If you want help extending it (better font previews, searchable font list, improved spellcheck integration), open an issue or create a PR.

License
- Prototype code — no license specified.

