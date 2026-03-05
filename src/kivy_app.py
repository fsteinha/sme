"""Kivy-based simple editor UI for the prototype."""
from __future__ import annotations

from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.popup import Popup
from kivy.uix.filechooser import FileChooserListView
from kivy.core.window import Window
from kivy.uix.label import Label
from kivy.uix.anchorlayout import AnchorLayout
from typing import Optional


def list_system_fonts(limit: int = 400):
    """Return a list of system font family names (Linux `fc-list`), best-effort."""
    try:
        import subprocess

        out = subprocess.check_output(["fc-list", ":", "family"], universal_newlines=True, stderr=subprocess.DEVNULL)
        families = []
        for line in out.splitlines():
            if not line:
                continue
            part = line.split(":", 1)[0]
            for fam in part.split(","):
                fam = fam.strip()
                if fam and fam not in families:
                    families.append(fam)
                    if len(families) >= limit:
                        return families
        return families
    except Exception:
        return []


class FileChooserPopup(Popup):
    def __init__(self, on_select, title="Open", mode="open", **kwargs):
        super().__init__(title=title, size_hint=(0.9, 0.9), **kwargs)
        self.on_select = on_select
        self.mode = mode
        layout = BoxLayout(orientation="vertical")
        self.fc = FileChooserListView(path='.', filters=["*.md", "*.*"], size_hint=(1, 0.85))
        # support double-click / Enter: bind on_submit to accept selection immediately
        try:
            self.fc.bind(on_submit=self._on_submit)
        except Exception:
            pass
        layout.add_widget(self.fc)

        # filename input for save mode
        self.filename_input = None
        if mode == "save":
            from kivy.uix.textinput import TextInput

            self.filename_input = TextInput(size_hint=(1, None), height=30, multiline=False)
            layout.add_widget(self.filename_input)

        btns = BoxLayout(size_hint_y=None, height=40)
        btns.add_widget(Button(text="Cancel", on_release=self.dismiss))
        if mode == "open":
            btns.add_widget(Button(text="Open", on_release=self._do_open))
        else:
            btns.add_widget(Button(text="Save", on_release=self._do_save))
        layout.add_widget(btns)
        self.content = layout

    def _do_open(self, *_):
        selection = self.fc.selection
        if selection:
            self.on_select(selection[0])
            self.dismiss()

    def _on_submit(self, instance, selection, touch=None):
        # FileChooserListView on_submit handler: selection is a list
        if not selection:
            return
        import os

        path = selection[0]
        if os.path.isdir(path):
            # navigate into directory
            try:
                self.fc.path = path
            except Exception:
                pass
            return

        # it's a file -> accept and close
        self.on_select(path)
        self.dismiss()

    def _do_save(self, *_):
        # Determine target path: filename input preferred, then selection
        target = None
        if self.filename_input and self.filename_input.text.strip():
            import os

            target = os.path.join(self.fc.path, self.filename_input.text.strip())
        else:
            sel = self.fc.selection
            if sel:
                target = sel[0]

        if target:
            self.on_select(target)
            self.dismiss()


class FontChooserPopup(Popup):
    """Popup that lists system fonts (uses `fc-list` on Linux) and returns a choice."""
    def __init__(self, on_select, title="Choose font", **kwargs):
        super().__init__(title=title, size_hint=(0.7, 0.7), **kwargs)
        self.on_select = on_select
        layout = BoxLayout(orientation="vertical", spacing=6, padding=6)

        from kivy.uix.scrollview import ScrollView
        from kivy.uix.gridlayout import GridLayout
        from kivy.uix.button import Button

        fonts = self._list_system_fonts()

        grid = GridLayout(cols=1, spacing=4, size_hint_y=None)
        grid.bind(minimum_height=grid.setter('height'))

        def _choose(name):
            try:
                self.on_select(name)
            finally:
                self.dismiss()

        if not fonts:
            grid.add_widget(Label(text="No system fonts found"))
        else:
            for f in fonts:
                btn = Button(text=f, size_hint_y=None, height=30)
                btn.bind(on_release=lambda inst, name=f: _choose(name))
                grid.add_widget(btn)

        sv = ScrollView()
        sv.add_widget(grid)
        layout.add_widget(sv)

        btns = BoxLayout(size_hint_y=None, height=40, spacing=6)
        btns.add_widget(Button(text="Cancel", on_release=self.dismiss))
        layout.add_widget(btns)
        self.content = layout

    def _list_system_fonts(self, limit: int = 400):
        try:
            import subprocess

            out = subprocess.check_output(["fc-list", ":", "family"], universal_newlines=True, stderr=subprocess.DEVNULL)
            families = []
            for line in out.splitlines():
                if not line:
                    continue
                # format: Family1,Family2:style=...
                part = line.split(":", 1)[0]
                for fam in part.split(","):
                    fam = fam.strip()
                    if fam and fam not in families:
                        families.append(fam)
                        if len(families) >= limit:
                            return families
            return families
        except Exception:
            return []


class SettingsPopup(Popup):
    """Popup to edit simple settings: font name and spellcheck language."""
    def __init__(self, current: dict, on_apply, **kwargs):
        super().__init__(title="Settings", size_hint=(0.6, 0.5), **kwargs)
        self.on_apply = on_apply
        layout = BoxLayout(orientation="vertical", padding=6, spacing=6)

        # Font name input
        from kivy.uix.label import Label
        from kivy.uix.textinput import TextInput
        from kivy.uix.spinner import Spinner

        layout.add_widget(Label(text="Font name (optional):", size_hint_y=None, height=20))
        # spinner (combo) with available system fonts only
        fonts = list_system_fonts(limit=300)
        if not fonts:
            fonts = [""]
        from kivy.uix.spinner import Spinner as _Spinner
        spinner = _Spinner(text=current.get("font_name", "") or fonts[0], values=fonts, size_hint_x=None, width=300)
        choose_row = BoxLayout(size_hint_y=None, height=34, spacing=6)
        choose_row.add_widget(spinner)
        layout.add_widget(choose_row)
        self.font_spinner = spinner

        # Font size input
        layout.add_widget(Label(text="Font size (pt):", size_hint_y=None, height=20))
        fs_default = str(current.get("font_size", 14)) if current.get("font_size", None) is not None else "14"
        self.fontsize_input = TextInput(text=fs_default, size_hint_y=None, height=30, multiline=False, input_filter='float')
        layout.add_widget(self.fontsize_input)

        # Spell language selector
        layout.add_widget(Label(text="Spellcheck language:", size_hint_y=None, height=20))
        langs = ["de_DE", "en_US", "fr_FR", "es_ES"]
        default_lang = current.get("spell_lang", "de_DE")
        if default_lang not in langs:
            langs.append(default_lang)
        self.lang_spinner = Spinner(text=default_lang, values=langs, size_hint_y=None, height=30)
        layout.add_widget(self.lang_spinner)

        # buttons
        btns = BoxLayout(size_hint_y=None, height=40, spacing=6)
        btns.add_widget(Button(text="Cancel", on_release=self.dismiss))
        btns.add_widget(Button(text="Apply", on_release=self._apply))
        layout.add_widget(btns)
        self.content = layout

    def _apply(self, *_):
        # collect values and coerce font size to a number when provided
        data = {"font_name": getattr(self, 'font_spinner', None).text.strip() or None, "spell_lang": self.lang_spinner.text}
        try:
            fs_text = self.fontsize_input.text.strip()
            if fs_text == "":
                data["font_size"] = None
            else:
                data["font_size"] = float(fs_text)
        except Exception:
            data["font_size"] = None
        try:
            self.on_apply(data)
        finally:
            self.dismiss()


class KivyEditorRoot(BoxLayout):
    def __init__(self, editor, settings, markdown_renderer=None, spell_checker=None, **kwargs):
        super().__init__(orientation="vertical", **kwargs)
        self.editor = editor
        self.settings = settings
        self.markdown_renderer = markdown_renderer
        self.spell_checker = spell_checker

        
        # toolbar
        toolbar = BoxLayout(size_hint_y=None, height=40)
        toolbar.add_widget(Button(text="Open", on_release=self.open_dialog))
        toolbar.add_widget(Button(text="Save", on_release=self.save))
        
        if self.markdown_renderer:
            toolbar.add_widget(Button(text="Preview", on_release=self.do_preview))
        if self.spell_checker:
            toolbar.add_widget(Button(text="Check", on_release=self.do_spellcheck))

        # Overflow menu (three vertical dots) for Settings (Android-style)
        from kivy.uix.dropdown import DropDown
        overflow_dropdown = DropDown(auto_width=False, width=150)
        # settings item inside dropdown
        sd = Button(text="Settings", size_hint_y=None, height=40, width=120)
        sd.bind(on_release=lambda inst: (overflow_dropdown.dismiss(), self.open_settings()))
        ssa = Button(text="Save As", size_hint_y=None, height=40, width=120)
        ssa.bind(on_release=lambda inst: (overflow_dropdown.dismiss(), self.save_as()))
        sq = Button(text="Quit", size_hint_y=None, height=40, width=120)
        sq.bind(on_release=lambda inst: (overflow_dropdown.dismiss(), self.quit()))
        
        
        overflow_dropdown.add_widget(sd)
        overflow_dropdown.add_widget(ssa)
        overflow_dropdown.add_widget(sq)
        
        
        
        overflow_btn = Button(text="⋮", size_hint_x=None, width=40)
        overflow_btn.bind(on_release=lambda inst: overflow_dropdown.open(overflow_btn))
        toolbar.add_widget(overflow_btn)

        self.add_widget(toolbar)

        # text area (don't force a specific font file to avoid missing-ttf errors)
        self.text = TextInput(multiline=True, font_size=14)
        self.add_widget(self.text)

        # status bar at bottom: message (left) + filename (right)
        from kivy.clock import Clock

        self._status_clear_ev = None
        bottom_bar = BoxLayout(size_hint_y=None, height=24)
        self.status = Label(size_hint_x=0.8, text="Ready")
        self.filename_label = Label(size_hint_x=0.2, text="New")
        bottom_bar.add_widget(self.status)
        bottom_bar.add_widget(self.filename_label)
        self.add_widget(bottom_bar)

    def set_status(self, msg: str, timeout: float = 3.0) -> None:
        """Set status message; optionally clear after `timeout` seconds."""
        from kivy.clock import Clock

        self.status.text = msg
        if self._status_clear_ev:
            try:
                Clock.unschedule(self._status_clear_ev)
            except Exception:
                pass
        if timeout and timeout > 0:
            def _clear(dt):
                self.status.text = ""

            self._status_clear_ev = _clear
            Clock.schedule_once(_clear, timeout)

    def set_filename(self, path: Optional[str]) -> None:
        """Update the filename shown in the status bar. Shows 'New' for untitled docs."""
        import os

        try:
            if not path:
                self.filename_label.text = "New"
            else:
                # show just the basename for brevity
                self.filename_label.text = os.path.basename(path)
        except Exception:
            try:
                self.filename_label.text = ""
            except Exception:
                pass

    def load_path(self, path: str):
        # Normalize path (handle file:// URIs and ~)
        import os
        from kivy.clock import Clock

        try:
            if path.startswith("file://"):
                # strip file:// prefix
                path = path[7:]
            path = os.path.expanduser(path)

            # clear editor chunk cache to force re-read
            try:
                if hasattr(self.editor, "_chunk_cache"):
                    self.editor._chunk_cache.clear()
                    self.editor._cache_order.clear()
            except Exception:
                pass

            self.editor.load(path)
            content = self.editor.read_range(0, self.editor.filesize)

            def _set_text(dt):
                self.text.text = content
                # move cursor to start
                try:
                    self.text.cursor = (0, 0)
                except Exception:
                    pass
                try:
                    self.set_status(f"Loaded: {os.path.basename(path)}")
                except Exception:
                    pass
                try:
                    self.set_filename(path)
                except Exception:
                    pass

            Clock.schedule_once(_set_text, 0)
        except Exception as e:
            from kivy.uix.popup import Popup
            from kivy.uix.label import Label

            Popup(title="Load failed", content=Label(text=str(e)), size_hint=(0.6, 0.4)).open()

    def open_dialog(self, *_):
        def _on_select(p):
            self.load_path(p)

        popup = FileChooserPopup(on_select=_on_select, title="Open file")
        popup.open()

    def open_settings(self, *_):
        # load existing settings dict and show popup
        try:
            current = self.settings.load_settings()
        except Exception:
            current = {}

        def _on_apply(changes: dict):
            # merge and save
            try:
                s = self.settings.load_settings()
            except Exception:
                s = {}
            # apply changes
            if changes.get("font_name") is None:
                s.pop("font_name", None)
            else:
                s["font_name"] = changes.get("font_name")
            # font size
            if changes.get("font_size") is None:
                s.pop("font_size", None)
            else:
                s["font_size"] = changes.get("font_size")

            s["spell_lang"] = changes.get("spell_lang", s.get("spell_lang", "de_DE"))
            try:
                self.settings.save_settings(s)
            except Exception:
                pass
            # apply font immediately
            try:
                fn = s.get("font_name")
                if fn:
                    self.text.font_name = fn
                else:
                    # reset to default by clearing attribute if possible
                    try:
                        del self.text.font_name
                    except Exception:
                        pass
            except Exception:
                pass
            # apply font size if provided
            try:
                fs = s.get("font_size")
                if fs is not None:
                    try:
                        self.text.font_size = float(fs)
                    except Exception:
                        pass
                else:
                    try:
                        del self.text.font_size
                    except Exception:
                        pass
            except Exception:
                pass
            try:
                self.set_status("Settings saved")
            except Exception:
                pass

        popup = SettingsPopup(current=current, on_apply=_on_apply)
        popup.open()

    def save(self, *_):
        # If the current file is a temporary untitled file, open Save As dialog
        import os

        path = getattr(self.editor, "filepath", None)
        is_temp = False
        if path:
            # heuristics: temp files created by the CLI start with 'untitled_' in /tmp
            if (os.path.basename(path).startswith("untitled_") and os.path.dirname(path) in ("/tmp", "/var/tmp")):
                is_temp = True

        if not path or is_temp:
            return self.save_as()

        new = self.text.text
        try:
            # try to use editor atomic write
            self.editor._write_atomic(new)
            self.editor.filesize = len(new.encode("utf-8"))
            try:
                self.settings.add_mru(self.editor.filepath)
            except Exception:
                pass
            try:
                self.set_status(f"Saved: {os.path.basename(self.editor.filepath)}")
            except Exception:
                pass
                try:
                    self.set_filename(self.editor.filepath)
                except Exception:
                    pass
        except Exception as e:
            Popup(title="Save failed", content=Label(text=str(e)), size_hint=(0.6, 0.4)).open()

    def save_as(self, *_):
        def _on_select(p):
            try:
                with open(p, "w", encoding="utf-8") as f:
                    f.write(self.text.text)
                self.editor.filepath = p
                self.editor.filesize = len(self.text.text.encode("utf-8"))
                try:
                    self.settings.add_mru(p)
                except Exception:
                    pass
                try:
                    self.set_status(f"Saved as: {os.path.basename(p)}")
                except Exception:
                    pass
                try:
                    self.set_filename(p)
                except Exception:
                    pass
            except Exception as e:
                Popup(title="Save as failed", content=Label(text=str(e)), size_hint=(0.6, 0.4)).open()

        popup = FileChooserPopup(on_select=_on_select, title="Save as", mode="save")
        popup.open()

    def quit(self, *_):
        App.get_running_app().stop()

    def do_preview(self, *_):
        if not self.markdown_renderer:
            return

        try:
            html = self.markdown_renderer(self.text.text)

            # Simple scrolling popup
            # Use TextInput(readonly=True) to allow copying text
            content = BoxLayout(orientation="vertical")
            txt = TextInput(text=html, readonly=True, size_hint_y=1)
            content.add_widget(txt)
            
            popup = Popup(title="Markdown Preview (HTML Source)", content=content, size_hint=(0.9, 0.9))
            
            cls_btn = Button(text="Close", size_hint_y=None, height=40, on_release=lambda x: popup.dismiss())
            content.add_widget(cls_btn)
            
            popup.open()
        except Exception as e:
            msg = Label(text=f"Preview error: {e}")
            Popup(title="Error", content=msg, size_hint=(0.6, 0.4)).open()

    def do_spellcheck(self, *_):
        if not self.spell_checker:
            return

        try:
            # Simple spellcheck: find first 50 unique errors
            text = self.text.text
            import re
            words = re.findall(r'\b\w+\b', text)

            errors = []
            seen = set()
            count = 0
            for w in words:
                if w in seen:
                    continue
                # strip common punctuation just in case regex included them
                clean_w = w.strip(".,;:()[]\"'`)}")
                if not clean_w:
                    continue

                if not self.spell_checker.check_word(clean_w):
                    sug = self.spell_checker.suggestions(clean_w)[:3]
                    errors.append(f"{clean_w}: {', '.join(sug)}")
                    seen.add(clean_w)
                    count += 1
                    if count >= 50:
                        break

            result_text = "Misspelled words:\n\n" + ("\n".join(errors) if errors else "No errors found.")

            content = BoxLayout(orientation="vertical")
            txt = TextInput(text=result_text, readonly=True)
            content.add_widget(txt)
            
            popup = Popup(title="Spell Check Results", content=content, size_hint=(0.6, 0.8))

            cls_btn = Button(text="Close", size_hint_y=None, height=40, on_release=lambda x: popup.dismiss())
            content.add_widget(cls_btn)

            popup.open()
        except Exception as e:
             msg = Label(text=f"Spellcheck error: {e}")
             Popup(title="Error", content=msg, size_hint=(0.6, 0.4)).open()


class KivyEditorApp(App):
    def __init__(self, editor, settings, markdown_renderer=None, spell_checker=None, **kwargs):
        super().__init__(**kwargs)
        self.editor = editor
        self.settings = settings
        self.markdown_renderer = markdown_renderer
        self.spell_checker = spell_checker

    def build(self):
        Window.size = (900, 700)
        root = KivyEditorRoot(self.editor, self.settings,
                              markdown_renderer=self.markdown_renderer,
                              spell_checker=self.spell_checker)
        if self.editor.filepath:
            root.load_path(self.editor.filepath)
        return root
