"""Language detection with py3langid (docs/ingestion.md#language).

The document's language is the quiz language when the request names none; only French and
English are told apart, any other language is ``other`` (an English quiz). ``detect_fr_en``
checks that each generated stem is in the quiz language.
"""

from typing import Literal, cast

from py3langid.langid import MODEL_FILE, LanguageIdentifier

from quiztonic.domain.document import Language

# The vote reads at most 5 windows of 1,000 characters, evenly spaced over the text.
_WINDOW = 1000
_MAX_WINDOWS = 5

# The full model must stay unrestricted: restricted to FR/EN it labels German as English.
_full = LanguageIdentifier.from_model_file(MODEL_FILE, norm_probs=True)
_fr_en = LanguageIdentifier.from_model_file(MODEL_FILE, norm_probs=True)
_fr_en.set_languages(["fr", "en"])


def _windows(text: str) -> list[str]:
    if len(text) <= _WINDOW:
        return [text]
    count = min(_MAX_WINDOWS, len(text) // _WINDOW)
    step = (len(text) - _WINDOW) / (count - 1) if count > 1 else 0
    return [text[round(i * step) : round(i * step) + _WINDOW] for i in range(count)]


def detect_language(text: str) -> Language:
    """Majority vote over evenly spaced windows (a tie goes to the higher summed probability);
    anything but fr/en is ``other``."""
    votes: dict[str, tuple[int, float]] = {}
    for window in _windows(text):
        lang, prob = _full.classify(window)
        count, total = votes.get(lang, (0, 0.0))
        votes[lang] = (count + 1, total + float(prob))
    winner = max(votes, key=lambda lang: votes[lang])
    return cast(Language, winner) if winner in ("fr", "en") else "other"


def detect_fr_en(text: str) -> Literal["fr", "en"]:
    """Cheap FR/EN decision for short statements (restricted model)."""
    lang, _ = _fr_en.classify(text)
    return "fr" if lang == "fr" else "en"
