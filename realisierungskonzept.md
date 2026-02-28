# Realisierungskonzept — Cross‑Plattform Markdown‑Editor

## Ziel
Dieses Dokument beschreibt ein umsetzbares Realisierungskonzept für den in `highl-level-requirments.md` beschriebenen Cross‑Plattform Markdown‑Editor (Android, Windows, Linux). Fokus: performantes Arbeiten mit großen Dateien, Markdown‑Support, mehrsprachige Rechtschreibprüfung, E‑Paper‑Tauglichkeit und plattformgerechte Paketierung (Buildozer, PyInstaller).

## Übersicht / Architekturprinzipien
- Technologie: Python + Kivy (UI). Optional KivyMD für UI‑Komponenten.
- Modularer Aufbau: klare Trennung von UI, Editor‑Core, Dateizugriff, Markdown‑Renderer und Rechtschreib‑Service.
- Performance: partielles Laden großer Dateien, Hintergrundverarbeitung (Indexing, Linting), asynchrone IO.
- Erweiterbarkeit: Plug‑in‑fähige Architektur für zusätzliche Sprachen und Formatierungen.

## Komponenten

1. Editor‑Core
   - Leichtgewichtiger Text‑Buffer mit Fenster‑Puffer (visible window + neighborhood buffer).
   - Operations: insert, delete, undo/redo (Command‑Pattern), cursor/selection tracking.
   - Strategie für große Dateien: Datei in Chunks (z.B. 64–256 KB) laden; sichtbares Chunk zuerst, Lazy‑Load für Nachbarchunks; evtl. `mmap` für effizienten Zugriff.

2. UI
   - Hauptlayout: Editor (links) + optional Markdown‑Preview (rechts / toggle).
   - Einstellungen: Schriftart, Schriftgröße, Zeilennummern (on/off), Theme (inkl. E‑Paper / high‑contrast / B/W).
   - Eingabegeräte: Touch/virt. Tastatur optimiert (Android), Hardware‑Tastatur Shortcuts (Desktop).
   - Widgets: Kivy `TextInput` als Basis, aber mit Optimierungen (chunked rendering) oder ein custom widget, falls nötig.

3. Dateimanagement
   - Direkter Lese-/Schreibzugriff auf lokales Dateisystem.
   - Safe‑save: Write‑to‑temp + atomic rename; Versionierung/Undo‑Checkpoint vor großem Save.
   - Handling von sehr großen Dateien: stream‑basiertes Schreiben, Background‑flush.

### Datei‑Öffnen / Dialoge

- UI‑öffnen: Der Editor soll Dateien sowohl per Kommandozeilenargument als auch über ein plattformgerechtes Datei‑Auswahl‑Dialog öffnen können. Desktop: native FileChooser (Kivy FileChooser / tkinter filedialog Fallback), Android: Buildozer‑konforme FilePicker / SAF‑Integration.
- Verhalten: Wenn beim Start ein Pfad übergeben wird, wird dieser geladen. Wenn kein Pfad übergeben wurde, stellt die UI einen prominenten "Open"‑Button zur Verfügung und das CLI bietet optional `--open` an, das einen grafischen Dialog (falls verfügbar) startet oder in Kopf‑losen Umgebungen auf eine Konsoleneingabe zurückfällt.
- Berechtigungen (Android): Falls nötig, Anfrage für Lese/Schreib‑Berechtigungen vor FilePicker‑Aufruf; ggf. Unterstützung für Storage Access Framework (SAF).
- Usability: Merke zuletzt geöffnete Dateien (MRU) in Settings; öffne auf mobilen Geräten zuerst in App‑spezifischem Storage, biete Import/Copy‑Optionen an.
   - Usability: Merke zuletzt geöffnete Dateien (MRU) in Settings; öffne auf mobilen Geräten zuerst in App‑spezifischem Storage, biete Import/Copy‑Optionen an.
   - MRU‑Details: Speichere MRU als JSON in der App‑Config (`$XDG_CONFIG_HOME/tablet_editor/settings.json` oder `~/.config/tablet_editor/settings.json`). Einträge enthalten `path` und `last_opened` (ISO‑Timestamp). Begrenze Liste auf z.B. 10 Einträge; entferne Duplikate beim Einfügen.


4. Markdown Rendering
   - Bibliothek: `markdown` (Python) oder `mistune` für Speed; Syntax‑Highlighting via `pygments` für Codeblocks.
   - Preview: HTML‑Rendering in eingebetteter WebView (kivy garden webview) oder native Kivy‑Renderer (z.B. `kivy_markdown`) falls WebView nicht zuverlässig ist.
   - Live‑Preview: inkrementelle Updates (nur geänderte Bereiche neu rendern) oder Debounce (z.B. 300–700 ms Delay).

5. Rechtschreibprüfung
   - Offlinefähige Lösung: Hunspell (Bindings) oder `pyenchant` mit passenden Sprachpaketen; alternativ LanguageTool (Server/Client) für erweiterte Grammatik‑Checks.
   - Architektur: Hintergrund‑Worker indexiert und prüft Dokumentabschnitte; UI zeigt inline Hervorhebungen; Klick auf Hervorhebung öffnet Popup mit Korrekturvorschlägen.
   - Mehrsprachigkeit: Sprache pro Dokument oder automatische Erkennung mit Fallbacks.

6. Settings & Internationalisierung
   - Zentrale Settings‑Store (JSON) für UI, Spellcheck‑Pfade, Default‑Encodings.
   - i18n für UI‑Strings (Deutsch, Englisch, erweiterbar).

7. Packaging & Deployment
   - Android: Buildozer (spec file), Test auf ARM/ARM64 Geräten.
   - Desktop: PyInstaller für Windows/Linux; Erstellung von AppImage/Deb/RPM optional.

## Nicht‑funktionale Anforderungen
- Performance: Öffnen/Scrollen von >100 MB Textdateien ohne UI‑Freeze (Chunked IO, background threads).
- Speicher: aktiver Arbeitsspeicher beschränkt durch chunk cache (z. B. max 3–5 Chunks gleichzeitig).
- Offline: Rechtschreibprüfung offline möglich; keine zwingende Internetverbindung.
- Energie/E‑Paper: Low‑refresh Mode für E‑Paper—reduziere Re‑Rendering, keine Animationen, hohe Kontrast‑UI.

## Datenfluss (Kurz)
1. Datei öffnen → Dateimanager lädt Metadaten + sichtbares Chunk → Editor zeigt Chunk.
2. Nutzer editiert → Änderungen in Editor‑Buffer → Debounced Background‑Saver schreibt Änderungen sequentiell in Temp → Atomic replace.
3. Background‑Worker führt Rechtschreibprüfung + Markdown‑Preprocessing durch → Ergebnisse per Event an UI (Hervorhebung, Vorschläge).

## Implementation‑Details / Empfehlungen
- Chunk‑Größe experimentell wählen (Start: 128 KB). Bei Zeilenbasierten Operationen Zeilenindex pro Chunk vorhalten.
- Use Python `concurrent.futures.ThreadPoolExecutor` für IO und leichte Hintergrundaufgaben; `asyncio` ist möglich, aber Kivy ist synchron‑eventloopbasiert.
- Undo/Redo: Command Stack mit Snapshots nur für geänderte Regionen (speicherfreundlich).
- Spellcheck‑Integration: arbeite auf Wort‑/Satz‑Level, nicht auf ganze Datei; maintain cache of checked ranges to avoid re‑checking unchanged text.
- Markdown Preview: render to HTML in worker thread; deliver diffs or full HTML depending on complexity.

## Libraries & Tools (Vorschlag)
- Kivy (+ KivyMD optional)
- markdown oder mistune
- pygments
- hunspell oder pyenchant (für Rechtschreibung)
- buildozer, pyinstaller
- pytest (Tests), flake8/black (Style)

## Tests & Akzeptanzkriterien
- Unit‑Tests: Editor‑Buffer, Chunk‑Loader, File‑save‑logic, Spellcheck‑API.
- Integration: Öffnen / Editieren / Speichern von Dateien unterschiedlicher Größe (1 KB, 1 MB, 100 MB).
- UI Acceptance: Zeilennummern Toggle, Schriftgrößenwechsel, Android‑Tastaturverhalten, E‑Paper Mode.
- Spellcheck: Fehlerkennung + Vorschlags‑Popup in DE/EN.

## Risiken & Offene Entscheidungen
- Kivy `TextInput` kann bei sehr großen Dateien unzureichend sein → evtl. eigener Renderer nötig.
- WebView‑Verfügbarkeit auf allen Plattformen prüfen; falls nicht, native Markdown‑Renderer verwenden.
- Wahl der Spellcheck‑Engine (Hunspell vs. LanguageTool) beeinflusst Paketgröße und Offline‑Fähigkeit.

## Migrations‑/Erweiterungsplan (nächste Schritte)
1. Minimaler Prototyp: Datei öffnen, chunked viewing, einfacher Editor, Save.
2. Markdown Preview & basic Spellcheck (single‑language).
3. UI‑Polish: Settings, Zeilennummern, Schriftart, E‑Paper Mode.
4. Packaging für Desktop, dann Android.

## Akzeptanzkriterien (konkret)
- Editor öffnet 100 MB Text und scrollt flüssig auf einem Standard‑Laptop.
- Markdown‑Preview rendert Dokumente mit Codeblocks korrekt.
- Rechtschreibprüfung erkennt Fehler in Deutsch/Englisch und zeigt Vorschläge.
- Build funktioniert mit PyInstaller (Desktop) und Buildozer (Android).

---
Wenn du möchtest, erstelle ich jetzt ein Issue‑Template oder eine minimal lauffähige Projektstruktur (Prototyp) basierend auf diesem Konzept.
