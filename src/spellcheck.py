"""Minimal spellcheck adapter (optional dependency on pyenchant)."""
from typing import List

try:
    import enchant

    _has_enchant = True
except Exception:
    enchant = None
    _has_enchant = False


class SpellChecker:
    def __init__(self, lang: str = "en_US"):
        self.lang = lang
        if _has_enchant:
            try:
                self.dict = enchant.Dict(lang)
            except Exception:
                self.dict = None
        else:
            self.dict = None

    def check_word(self, word: str) -> bool:
        if not self.dict:
            # no-op: assume correct
            return True
        return self.dict.check(word)

    def suggestions(self, word: str) -> List[str]:
        if not self.dict:
            return []
        return self.dict.suggest(word)
