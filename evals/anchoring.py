"""Anchoring: does a cited quote hold the words of the correct answer?
(docs/research/quality-phase.md §2.3)

An easy question asks for a fact that one cited sentence states, and its correct option may reuse
that sentence's words. Anchoring measures the second half for free: per correct option, the share
of its content words found in one quote. Medium questions reword the passage, so their options are
expected to score lower; a low score on an easy question flags a reworded key or a quote that does
not hold the answer.
"""

import re
import unicodedata
from collections.abc import Sequence

ANCHORED = 0.5  # "most of the content words" (§2.3)
PREFIX = 5  # letter words match on their first five letters: plurals, conjugations

_STOPWORDS_TEXT = """
    les des une aux avec ces cet cette dans elle elles est etre ils leur leurs lui mais meme nous
    par pas pour plus que quel quelle quelles quels qui sans ses son sont sur tes ton tous tout
    toute toutes tres une vos votre vous ont ete etait etaient avait avaient fait faire selon lors
    apres avant entre comme dont ainsi aussi donc cela celle celui ceux sous vers chez
    peut doit tant afin
    the and was were are been for from with that this which who whom whose what when where why how
    its his her their they them than then into not has have had does did can could would should
    will also only other such each both all any some most more
"""
STOPWORDS = frozenset(_STOPWORDS_TEXT.split())
_DIGIT_GAP = re.compile(r"(?<=\d) (?=\d{3}\b)")  # "1 200": NFKC already made the gap a space
_TOKEN = re.compile(r"\d+|[a-z]+")


def _fold(text: str) -> str:
    folded = unicodedata.normalize("NFKD", unicodedata.normalize("NFKC", text).casefold())
    return _DIGIT_GAP.sub("", "".join(c for c in folded if not unicodedata.combining(c)))


def content_words(text: str) -> set[str]:
    """Numbers as written (digit groups joined), and letter words of three letters or more that are
    not stopwords, cut to their first five letters."""
    return {
        token if token.isdigit() else token[:PREFIX]
        for token in _TOKEN.findall(_fold(text))
        if token.isdigit() or (len(token) >= 3 and token not in STOPWORDS)
    }


def option_anchoring(option: str, quotes: Sequence[str]) -> float:
    """The best share, over ``quotes``, of the option's content words that one quote holds.

    An option with no content word scores 1.0; with no quote, 0.0.
    """
    words = content_words(option)
    if not words:
        return 1.0
    return max((len(words & content_words(quote)) / len(words) for quote in quotes), default=0.0)


def question_anchoring(
    options: Sequence[str],
    correct_indices: Sequence[int],
    citations: Sequence[tuple[str, Sequence[int]]],
) -> float:
    """The lowest anchoring among the correct options.

    ``citations`` are ``(quote, supports_options)`` pairs. Each correct option is compared with the
    quotes that support it, or with every quote when none says so.
    """
    scores = []
    for index in correct_indices:
        supporting = [quote for quote, supports in citations if index in supports]
        scores.append(option_anchoring(options[index], supporting or [q for q, _ in citations]))
    return min(scores, default=0.0)
