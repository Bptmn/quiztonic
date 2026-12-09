"""Inverted stems: questions that ask for the false option, the exception or the least likely one
(docs/verification.md#deterministic-prechecks).

An inverted stem asks for the option that is false, absent or the exception. The verifier judges
whether each option is true, so on such a question it inverts its verdicts (Belebele,
evals/results/bench-v1/REFERENCE.md section 3.5): the prechecks forbid them (``checks.py``). A
negation inside a cause, condition or consequence question is legitimate ("Pourquoi le plastique
ne conduit-il pas...", "What happens when a cell does not..."), and so is a factual superlative
("la planète la moins dense"). French and English lexicons, matched on a normalized stem.
"""

import re
import unicodedata

_EPISTEMIC_FR = (
    "probable|plausible|vraisemblable|susceptible|credible|certain|sur|exact|juste|correct|vrai"
    "|fonde|justifie|defendable|coherent|compatible|conforme|soutenu|appuye|adapte|approprie"
    "|pertinent|enclin"
)
_EPISTEMIC_EN = (
    "likely|probable|plausible|accurate|correct|true|supported|consistent|credible|reasonable"
    "|valid|justified|defensible|appropriate|suitable|relevant"
)
_STATEMENT_FR = "affirmation|proposition|enonce|phrase|option|reponse|assertion|hypothese"
_STATEMENT_EN = "statement|option|answer|claim|assertion|explanation|description"
_FALSE_FR = "faux|fausses?|inexacte?s?|incorrecte?s?|erronee?s?"
_FALSE_EN = "false|incorrect|untrue|inaccurate|wrong|invalid"

# Matched on the normalized stem (``_normalize_stem``: lower case, no accents, "à" -> "aa").
_INVERTED_PHRASES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("least", re.compile(rf"\b(?:le|la|les)\s+moins\s+(?:{_EPISTEMIC_FR})e?s?\b")),
    ("least", re.compile(r"\ble moins de chances?\b")),
    ("least", re.compile(rf"\bleast\s+(?:{_EPISTEMIC_EN})\b")),
    ("false", re.compile(rf"\b(?:{_STATEMENT_FR})s?\s+(?:{_FALSE_FR})\b")),
    ("false", re.compile(rf"\b(?:{_FALSE_EN})\s+(?:{_STATEMENT_EN})s?\b")),
    ("exception", re.compile(r"\b(?:tou(?:te)?s|chacune?)\b.*\b(?:sauf|excepte|hormis)\b")),
    ("exception", re.compile(r"\b(?:tou(?:te)?s|chacune?)\b.*\baa l'exception\b")),
    (
        "exception",
        re.compile(r"\b(?:sauf|excepte|hormis)\s*(?:une?\b|laquelle\b|lequel\b|:|\?|\.|$)"),
    ),
    ("exception", re.compile(r"\baa l'exception d(?:e|')\s*(?::|\?|\.|$)")),
    ("exception", re.compile(r"\bfait exception\b|\b(?:is|are) (?:the|an) exception\b")),
    ("exception", re.compile(r"\b(?:all|each|every)\b.*\bexcept\b")),
    ("exception", re.compile(r"\bexcept(?:\s+for)?\s*(?::|\?|\.|$|one\b|which\b)")),
    ("exception", re.compile(r"\bodd one out\b")),
)

_TOKEN = re.compile(r"[a-z]+'|[a-z]+|[?.!;:,]")
_WINDOW = 10  # tokens between a selector and its verb: the selector's noun phrase
_AFTER_AUXILIARY = 8  # tokens between an English auxiliary and "not" (inverted word order)

# Question words that select an option ("Laquelle... n'est pas"). ``qui``, ``ourel`` (où) and
# their English twins also introduce relative clauses, so they select only at the start of the
# stem or of a sentence; ``quesque`` stands for "qu'est-ce qui/que". English "which" and "what"
# also start embedded questions ("describes what...") and relative clauses (", which..."), so
# they select only at the start of a sentence or after a comma that ends an opening phrase ("Of
# the following, which...").
_SELECTORS_FR = frozenset(
    {"lequel", "laquelle", "lesquels", "lesquelles", "quel", "quelle", "quels", "quelles"}
)
_OPENING_SELECTORS_FR = frozenset({"qui", "ourel", "quesque"})
# A selector after a preposition asks for a circumstance ("dans quel cas", "pour quelle raison"),
# or is a relative pronoun ("la raison pour laquelle").
_PREPOSITIONS_FR = frozenset(
    {
        "aa", "au", "aux", "dans", "en", "pour", "par", "sur", "sous", "avec", "de", "d'", "du",
        "des", "depuis", "pendant", "selon", "vers", "chez", "entre", "contre", "apres", "avant",
        "lors", "parmi",
    }
)  # fmt: skip
# Words that end the selector's clause before any negation of its own verb: subordinators, and
# common finite verbs (a verb before "ne" belongs to the selector's clause, not negated).
_STOPS_FR = frozenset(
    {
        "que", "qu'", "qui", "dont", "ourel", "si", "lorsque", "lorsqu'", "quand", "parce",
        "puisque", "puisqu'", "comme", "car", "pour", "afin", "sans", "tandis", "et",
        "pourquoi", "comment", "est", "sont",
        "etait", "etaient", "sera", "seront", "serait", "seraient", "fut", "a", "ont", "avait",
        "avaient", "aura", "aurait", "peut", "peuvent", "pourrait", "doit", "doivent", "devrait",
        "fait", "font", "permet", "permettent", "explique", "expliquent", "decrit", "designe",
        "caracterise", "correspond", "indique", "montre", "joue", "jouent", "reste", "devient",
        "constitue", "represente", "provoque", "entraine", "produit", "contient", "se", "s'",
    }
)  # fmt: skip
_NEGATORS_FR = frozenset({"ne", "n'"})
_CLOSERS_FR = frozenset(
    {"pas", "jamais", "plus", "point", "aucun", "aucune", "guere", "nullement", "rien", "ni"}
)
_BE_FR = frozenset({"est", "sont", "etait", "etaient", "serait", "seraient"})
_FALSE_WORDS_FR = frozenset(
    {"faux", "fausse", "fausses", "inexact", "inexacte", "inexacts", "inexactes", "incorrect",
     "incorrecte", "incorrects", "incorrectes", "errone", "erronee", "errones", "erronees"}
)  # fmt: skip

_SELECTORS_EN = frozenset({"which", "what"})
_OPENING_SELECTORS_EN = frozenset({"who", "whom", "where"})
_PREPOSITIONS_EN = frozenset(
    {
        "in", "at", "on", "under", "for", "to", "by", "from", "with", "during", "after",
        "before", "into", "of", "about", "through", "upon", "within", "without", "against",
    }
)  # fmt: skip
_STOPS_EN = frozenset(
    {
        "that", "who", "whom", "whose", "where", "when", "whenever", "if", "because", "why",
        "while", "although", "though", "since", "as", "unless", "until", "how", "and",
    }
)  # fmt: skip
_AUXILIARIES_EN = frozenset(
    {
        "is", "are", "was", "were", "be", "been", "do", "does", "did", "can", "could", "would",
        "will", "shall", "should", "may", "might", "must", "has", "have", "had",
    }
)  # fmt: skip
_NEGATIONS_EN = frozenset({"not", "never"})
_FALSE_WORDS_EN = frozenset(_FALSE_EN.split("|"))


def _normalize_stem(stem: str) -> str:
    """Lower case, straight apostrophes, no accents, English negations spelled ``not``.

    "à" and "où" become ``aa`` and ``ourel`` first, so that they stay apart from "a" (has) and
    "ou" (or) once the accents are gone; dots inside abbreviations ("U.N.'s") are dropped.
    """
    text = (
        stem.lower()
        .replace("\N{RIGHT SINGLE QUOTATION MARK}", "'")
        .replace("\N{MODIFIER LETTER APOSTROPHE}", "'")
    )
    text = re.sub(r"\bà\b", " aa ", text).replace("où", " ourel ")
    text = re.sub(r"qu'est-ce qu(?:i\b|e\b|')", " quesque ", text)
    text = "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))
    text = re.sub(r"\.(?=[a-z'])", "", text)
    text = re.sub(r"\bcan't\b|\bcannot\b", "can not", text)
    text = re.sub(r"\bwon't\b", "will not", text)
    return " ".join(re.sub(r"n't\b", " not", text).split())


def _scan_fr(tokens: list[str], start: int) -> str | None:
    """Negation of the verb that follows a French selector and its noun phrase."""
    for j in range(start, min(start + _WINDOW, len(tokens))):
        word = tokens[j]
        if word == ",":
            continue
        if word in _NEGATORS_FR:
            after = tokens[j + 1 : j + 7]
            # "ne pas" before an infinitive negates that infinitive, not the selector's verb.
            if after and after[0] not in _CLOSERS_FR and _CLOSERS_FR.intersection(after):
                return "negation"
            return None
        if word in _BE_FR and j + 1 < len(tokens) and tokens[j + 1] in _FALSE_WORDS_FR:
            return "false"
        if word in _STOPS_FR or not word[0].isalpha():
            return None
    return None


def _scan_en(tokens: list[str], start: int) -> str | None:
    """Negation of the first auxiliary after an English selector and its noun phrase."""
    for j in range(start, min(start + _WINDOW, len(tokens))):
        word = tokens[j]
        if word == ",":
            continue
        if word == "never":
            return "negation"
        if word in _AUXILIARIES_EN:
            return _after_auxiliary(tokens[j + 1 : j + 1 + _AFTER_AUXILIARY])
        if word in _STOPS_EN or not word[0].isalpha():
            return None
    return None


def _after_auxiliary(after: list[str]) -> str | None:
    """``not`` after the auxiliary, up to the next auxiliary (a relative clause) or clause end."""
    if after and after[0] in _FALSE_WORDS_EN:
        return "false"
    for word in after:
        if word in _NEGATIONS_EN:
            return "negation"
        if word in _AUXILIARIES_EN or word in _STOPS_EN or word in {"?", ".", "!", ";", ":"}:
            return None
    return None


_SENTENCE_START = frozenset({"", ".", "?", "!", ":", ";"})


def _after_opening_phrase(tokens: list[str], i: int) -> bool:
    """A comma before ``tokens[i]`` and none after it in its sentence: not a relative clause."""
    if i == 0 or tokens[i - 1] != ",":
        return False
    for word in tokens[i + 1 :]:
        if word == ",":
            return False
        if word in _SENTENCE_START:
            break
    return True


def inverted_stem(stem: str) -> str | None:
    """Why ``stem`` asks for the false option or the exception (FR and EN), or ``None``.

    The reason is ``negation`` ("Laquelle n'est pas...", "Which is NOT..."), ``false`` ("Quelle
    affirmation est fausse ?"), ``least`` ("le moins probable", "least likely") or ``exception``
    ("toutes sauf une", "all of the following EXCEPT").
    """
    text = _normalize_stem(stem)
    for reason, pattern in _INVERTED_PHRASES:
        if pattern.search(text):
            return reason
    tokens = _TOKEN.findall(text)
    for i, word in enumerate(tokens):
        before = tokens[i - 1] if i else ""
        opening = before in _SENTENCE_START
        if (word in _SELECTORS_FR and before not in _PREPOSITIONS_FR) or (
            word in _OPENING_SELECTORS_FR and (opening or word == "quesque")
        ):
            found = _scan_fr(tokens, i + 1)
        elif (word in _SELECTORS_EN and (opening or _after_opening_phrase(tokens, i))) or (
            word in _OPENING_SELECTORS_EN and opening
        ):
            found = _scan_en(tokens, i + 1)
        else:
            continue
        if found is not None:
            return found
    return None
