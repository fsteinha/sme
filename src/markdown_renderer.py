"""Minimal Markdown renderer wrapper."""
from typing import Optional

try:
    import mistune

    _has_mistune = True
except Exception:
    mistune = None
    _has_mistune = False


def render_markdown(text: str) -> str:
    """Render markdown to HTML. Falls back to a simple passthrough if no lib."""
    if _has_mistune:
        md = mistune.create_markdown(renderer="html")
        return md(text)
    # simple minimal fallback: escape < and >
    return (text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")).replace("\n", "<br/>")
