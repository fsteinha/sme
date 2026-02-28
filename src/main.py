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
            # Try to open a Kivy-based GUI editor. No terminal fallback; exit on failure.
            try:
                from src.kivy_app import KivyEditorApp

                app = KivyEditorApp(ed, _settings)
                app.run()
            except Exception as e:
                print("Kivy GUI unavailable or failed to start. This application requires Kivy.", file=sys.stderr)
                print("Error:", e, file=sys.stderr)
                sys.exit(1)
        except Exception as e:
            print(f"Could not load {args.file}: {e}")
        else:
            # optional features
            if preview:
                try:
                    from src.markdown_renderer import render_markdown

                    full = ed.read_range(0, ed.filesize)
                    html = render_markdown(full)
                    print("\n=== Markdown preview (HTML) ===\n")
                    print(html[:400])
                except Exception as e:
                    print(f"Preview failed: {e}")

            if spellcheck:
                try:
                    from src.spellcheck import SpellChecker

                    sc = SpellChecker(lang=spell_lang)
                    text = ed.read_range(0, min(ed.filesize, 64 * 1024))
                    words = [w.strip(".,;:()[]\"'`)}") for w in text.split()][:200]
                    print("\n=== Spellcheck suggestions (first 200 words) ===\n")
                    for w in words:
                        ok = sc.check_word(w)
                        if not ok:
                            sugg = sc.suggestions(w)[:5]
                            print(f"{w!r} -> {sugg}")
                except Exception as e:
                    print(f"Spellcheck failed: {e}")

    print("tablet_editor placeholder — use the `Editor` class in src/editor.py")


if __name__ == "__main__":
    main()
