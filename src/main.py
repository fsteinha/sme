#!/usr/bin/env python3
"""Entry point for the minimal tablet_editor placeholder."""
import argparse
import os
import sys

# When running this file directly (python ./src/main.py) the containing
# directory (`src`) is added to `sys.path[0]` which prevents the parent
# package from being importable as `src`. Ensure the project root is on
# `sys.path` so `from src.editor import Editor` works in both cases.
_this_dir = os.path.dirname(os.path.abspath(__file__))
_project_root = os.path.dirname(_this_dir)
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

from src.editor import Editor


def main():
    parser = argparse.ArgumentParser(prog="tablet_editor")
    parser.add_argument("file", nargs="?", help="File to open")
    # Simplified prototype: preview, spellcheck and spell-lang are always enabled
    # No CLI flags for toggling these in this prototype.
    args = parser.parse_args()

    ed = Editor()
    # default behaviors (always enabled)
    preview = True
    spellcheck = True
    spell_lang = "de_DE"
    user_provided = bool(args.file)
    # import settings helper lazily
    from src import settings as _settings
    # If no file was supplied, create a new empty document (backed by a temporary file).
    # The user can open an existing file via the UI "Open" button (not implemented here)
    # For CLI usage we offer a simple prompt to open a file or continue with the empty doc.
    if not args.file:
        # Automatically create a new empty document (temporary file) and open it.
        import tempfile

        fd, tmp = tempfile.mkstemp(prefix="untitled_", suffix=".md")
        os.close(fd)
        args.file = tmp
        print(f"No file specified — created new document backed by: {tmp}")

    if args.file:
        try:
            ed.load(args.file)
            print(f"Loaded {args.file} (size={ed.filesize} bytes)")
            # add to MRU only for user-provided files (not auto-created temp files)
            if user_provided:
                try:
                    _settings.add_mru(args.file)
                except Exception:
                    pass
            # print a short preview of the start
            start = ed.read_range(0, min(1024, ed.filesize)).replace("\n", "\\n")
            print("start=", start)
            
            # Prepare optional features for the GUI
            md_renderer = None
            spell_checker = None
            
            if preview:
                try:
                    from src.markdown_renderer import render_markdown
                    md_renderer = render_markdown
                except Exception as e:
                    print(f"Preview init failed: {e}")

            if spellcheck:
                try:
                    from src.spellcheck import SpellChecker
                    spell_checker = SpellChecker(lang=spell_lang)
                except Exception as e:
                    print(f"Spellcheck init failed: {e}")

            # Try to open a Kivy-based GUI editor. No terminal fallback; exit on failure.
            try:
                from src.kivy_app import KivyEditorApp

                app = KivyEditorApp(ed, _settings, markdown_renderer=md_renderer, spell_checker=spell_checker)
                app.run()
            except Exception as e:
                print("Kivy GUI unavailable or failed to start. This application requires Kivy.", file=sys.stderr)
                print("Error:", e, file=sys.stderr)
                sys.exit(1)
        except Exception as e:
            print(f"Could not load {args.file}: {e}")


    print("tablet_editor placeholder — use the `Editor` class in src/editor.py")


if __name__ == "__main__":
    main()
