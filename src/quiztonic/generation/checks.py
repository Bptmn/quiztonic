"""Deterministic prechecks on candidate questions, with citation resolution
(docs/verification.md#deterministic-prechecks).

They run before the paid verification call and cost nothing: option shape, key shape, inverted
stems, quotes that must be found verbatim in the cited passage (and inside the focus), a
supporting quote for every correct option, two distinct passages behind a hard answer, and the
quiz language. A failure's ``detail`` is fed back to the generator on the next attempt, so it is
written as an instruction to the model.
"""

import re
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from quiztonic.domain.document import Document
from quiztonic.domain.quiz import Citation
from quiztonic.generation.planner import Slot, distinct_passage_count
from quiztonic.generation.quotes import QUOTE_EXTENSION_MAX_CHARS, QuoteExtension, sentence_span
from quiztonic.generation.schemas import CandidateQuestion
from quiztonic.ingestion.language import detect_fr_en
from quiztonic.ingestion.normalize import find_quote

FailureCode = Literal[
    "options_invalid",
    "key_invalid",
    "negated_stem",
    "length_cue",
    "hard_one_passage",
    "hard_grid",
    "citation_not_found",
    "citation_out_of_focus",
    "answer_unsupported",
    "wrong_language",
    "faithfulness",
    "key_exact",
    "distractors_plausible",
    "difficulty_matches",
    "self_contained",
    "verifier_output_invalid",
    "blind_defensible",
    "blind_output_invalid",
    "generator_output_invalid",
    "timeout",
    "upstream_error",
    "duplicate",
]

_OPTION_COUNT = 4


@dataclass(frozen=True)
class Failure:
    """Why a step rejected a candidate: a stable code (counted in the report) and a detail."""

    code: FailureCode
    detail: str


@dataclass(frozen=True)
class AttemptRecord:
    """One generation attempt of a slot: its candidate and why it failed.

    ``candidate`` is ``None`` when the model call itself failed.
    """

    attempt: int
    candidate: CandidateQuestion | None
    failures: tuple[Failure, ...]


@dataclass(frozen=True)
class Outcome:
    """The verifier's aggregated decision on a candidate (``verifier.aggregate``)."""

    accepted: bool
    failures: list[Failure]
    # Distractors the verifier could not determine while the key passed: they go to the blind
    # check (docs/verification.md#aggregation-in-code) when ``accepted``.
    undetermined: tuple[int, ...] = ()


def _normalized(option: str) -> str:
    return " ".join(option.split()).casefold()


def _check_options(candidate: CandidateQuestion) -> Failure | None:
    options = candidate.options
    if len(options) != _OPTION_COUNT:
        return Failure("options_invalid", f"expected {_OPTION_COUNT} options, got {len(options)}")
    for index, option in enumerate(options):
        if not option.strip():
            return Failure("options_invalid", f"option {index} is empty")
    seen: dict[str, int] = {}
    for index, option in enumerate(options):
        key = _normalized(option)
        if key in seen:
            return Failure("options_invalid", f"options {seen[key]} and {index} are identical")
        seen[key] = index
    return None


def _check_key(candidate: CandidateQuestion, slot: Slot) -> Failure | None:
    if candidate.type != slot.type:
        return Failure("key_invalid", f"type {candidate.type!r} does not match slot {slot.type!r}")
    correct = candidate.correct_indices
    if len(set(correct)) != len(correct):
        return Failure("key_invalid", "correct_indices contains duplicates")
    for index in correct:
        if not 0 <= index < _OPTION_COUNT:
            return Failure("key_invalid", f"correct index {index} is out of range")
    if candidate.type == "single":
        if len(correct) != 1:
            return Failure(
                "key_invalid", f"single question needs 1 correct index, got {len(correct)}"
            )
    else:
        if len(correct) < 2:
            return Failure("key_invalid", "multiple question needs at least 2 correct indices")
        if len(correct) >= _OPTION_COUNT:
            return Failure("key_invalid", "multiple question needs at least 1 incorrect option")
    for number, citation in enumerate(candidate.citations):
        for index in citation.supports_options:
            if not 0 <= index < _OPTION_COUNT:
                return Failure(
                    "key_invalid", f"citation {number} supports out-of-range option {index}"
                )
    return None


# Haladyna, Downing & Rodriguez (2002), guidelines 24 and 28: options of about the same length, no
# conspicuous correct option. In the two easy-single reference runs of bench-v1 (364 questions),
# an option longer than every other by at least 10 characters and 10 % was the key in 30 of 53
# questions (57 %, against 25 % by chance); the overall "key is the longest" share was close to
# chance once ties are counted (docs/research/quality-phase.md section 5).
KEY_LENGTH_MARGIN_CHARS = 10
KEY_LENGTH_MARGIN_RATIO = 1.1


def key_length_cue(candidate: CandidateQuestion) -> Failure | None:
    """A single-answer question whose correct option is conspicuously the longest."""
    if candidate.type != "single" or len(candidate.correct_indices) != 1:
        return None
    key = candidate.correct_indices[0]
    lengths = [len(" ".join(option.split())) for option in candidate.options]
    longest_other = max(length for index, length in enumerate(lengths) if index != key)
    if (
        lengths[key] - longest_other >= KEY_LENGTH_MARGIN_CHARS
        and lengths[key] >= KEY_LENGTH_MARGIN_RATIO * longest_other
    ):
        return Failure(
            "length_cue",
            f"the correct option is noticeably longer than every distractor ({lengths[key]} "
            f"characters, against at most {longest_other}): a reader picks it without knowing the "
            "answer. Make the four options about the same length, by shortening the correct "
            "option or giving the distractors comparable detail",
        )
    return None


# --- difficulty features (C-48, docs/research/difficulty-levels.md) ---------------------


def key_passage_ids(
    citations: Sequence[tuple[str, Sequence[int]]], correct_indices: Sequence[int]
) -> list[str]:
    """Passage ids, in citation order, of the quotes that support a correct option.

    ``citations`` are ``(passage_id, supports_options)`` pairs. A quote that only rules out a
    distractor does not make the answer need its passage.
    """
    key = set(correct_indices)
    return list(dict.fromkeys(pid for pid, supports in citations if key.intersection(supports)))


def answer_passage_count(
    document: Document,
    citations: Sequence[tuple[str, Sequence[int]]],
    correct_indices: Sequence[int],
) -> int:
    """Distinct passages behind the correct options; overlapping neighbours count once."""
    ids = key_passage_ids(citations, correct_indices)
    return distinct_passage_count([document.passage(pid) for pid in ids])


def hard_one_passage(
    document: Document, citations: Sequence[Citation], correct_indices: Sequence[int]
) -> Failure | None:
    """A hard question whose answer comes from fewer than two distinct passages.

    The cheap fix for "hard judged too simple" (docs/research/cost-levers.md point 2): a
    conclusion drawn inside one passage is medium, so the verifier would reject it at a cost;
    this rejects it for free.
    """
    pairs = [(c.passage_id, c.supports_options) for c in citations]
    if answer_passage_count(document, pairs, correct_indices) >= 2:
        return None
    cited = ", ".join(key_passage_ids(pairs, correct_indices)) or "none"
    return Failure(
        "hard_one_passage",
        f"a hard question combines facts from at least two distinct passages, but the quotes "
        f"supporting the correct option come from one passage or overlapping neighbours "
        f"({cited}). Combine a fact of the main passages with a fact of a passage that does not "
        "overlap it (a related passage, or a main passage that is not its neighbour), and cite "
        "both as supporting the correct option(s). A conclusion drawn inside one passage is not "
        "hard",
    )


_RUN_TOKEN = re.compile(r"\w+", re.UNICODE)


def _run_tokens(text: str) -> list[tuple[str, bool]]:
    """Folded words of ``text`` and whether each is exempt from the copied-run count.

    Names (a capital letter that does not start the text) and words with a digit are exempt
    (C-48: "names and technical terms aside"); technical terms are not detected.
    """
    tokens: list[tuple[str, bool]] = []
    for position, match in enumerate(_RUN_TOKEN.finditer(text)):
        word = match.group(0)
        decomposed = unicodedata.normalize("NFKD", word.casefold())
        folded = "".join(c for c in decomposed if not unicodedata.combining(c))
        exempt = any(c.isdigit() for c in word) or (position > 0 and word[0].isupper())
        tokens.append((folded, exempt))
    return tokens


def copied_run(text: str, sources: Sequence[str]) -> int:
    """Longest run of consecutive words of ``text`` copied from one of ``sources``.

    Exempt words (``_run_tokens``) do not count towards the run's length but do not break it.
    A medium question rephrases when its stem and correct option copy at most
    ``MEDIUM_COPIED_RUN_MAX`` words (feature (a), C-48); a report indicator, not a rejection rule.
    """
    words = _run_tokens(text)
    best = 0
    for source in sources:
        haystack = " " + " ".join(word for word, _ in _run_tokens(source)) + " "
        for start in range(len(words)):
            end = start + 1
            while end <= len(words) and (
                " " + " ".join(w for w, _ in words[start:end]) + " " in haystack
            ):
                best = max(best, sum(not exempt for _, exempt in words[start:end]))
                end += 1
    return best


MEDIUM_COPIED_RUN_MAX = 4


# --- inverted stems ("which is NOT...", "le moins probable") ----------------------------------
#
# An inverted stem asks for the option that is false, absent or the exception. The verifier judges
# whether each option is true, so on such a question it inverts its verdicts (Belebele,
# evals/results/bench-v1/REFERENCE.md section 3.5): they are forbidden
# (docs/verification.md#deterministic-prechecks). A negation inside a cause, condition or
# consequence question is legitimate ("Pourquoi le plastique ne conduit-il pas...", "What happens
# when a cell does not..."), and so is a factual superlative ("la planète la moins dense").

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


def _check_stem(candidate: CandidateQuestion) -> Failure | None:
    reason = inverted_stem(candidate.stem)
    if reason is None:
        return None
    return Failure(
        "negated_stem",
        f"the stem asks for the false option or the exception ({reason}); ask for what is true "
        "instead, with a positive stem",
    )


def precheck(
    candidate: CandidateQuestion,
    *,
    slot: Slot,
    document: Document,
    allowed_ids: set[str],
    focus_ids: set[str],
    language: Literal["fr", "en"] | None,
    key_length_check: bool = False,
    quote_extension: QuoteExtension = "off",
) -> list[Citation] | Failure:
    """Run the deterministic checks; return the resolved citations or the first failure.

    ``key_length_check`` adds ``key_length_cue`` (C-43), off by default.
    ``quote_extension`` widens each resolved quote to whole sentences (``sentence_span``,
    C-51), inside the section of its passage; two quotes of one passage that become the same
    span are merged into one citation. Off by default.
    """
    failure = _check_options(candidate) or _check_key(candidate, slot) or _check_stem(candidate)
    if failure is None and key_length_check:
        failure = key_length_cue(candidate)
    if failure is not None:
        return failure
    if not candidate.citations:
        return Failure("answer_unsupported", "no citation provided")

    resolved: list[Citation] = []
    for candidate_citation in candidate.citations:
        pid = candidate_citation.passage_id
        if pid not in allowed_ids:
            return Failure("citation_not_found", f"passage {pid} is not available")
        try:
            passage = document.passage(pid)
        except KeyError:
            return Failure("citation_not_found", f"passage {pid} does not exist")
        found = find_quote(document.passage_text(pid), candidate_citation.quote)
        if found is None:
            return Failure("citation_not_found", f"quote not found in passage {pid}")
        char_start = passage.start + found[0]
        char_end = passage.start + found[1]
        if quote_extension != "off":
            section = next(s for s in document.sections if s.id == passage.section_id)
            char_start, char_end = sentence_span(
                document.text,
                char_start,
                char_end,
                lo=section.start,
                hi=section.end,
                mode=quote_extension,
                max_chars=QUOTE_EXTENSION_MAX_CHARS,
            )
            same = next(
                (
                    i
                    for i, earlier in enumerate(resolved)
                    if (earlier.passage_id, earlier.char_start, earlier.char_end)
                    == (pid, char_start, char_end)
                ),
                None,
            )
            if same is not None:
                options = set(resolved[same].supports_options) | set(
                    candidate_citation.supports_options
                )
                resolved[same] = resolved[same].model_copy(
                    update={"supports_options": sorted(options)}
                )
                continue
        resolved.append(
            Citation(
                passage_id=pid,
                page=document.page_at(char_start),
                char_start=char_start,
                char_end=char_end,
                quote=document.text[char_start:char_end],
                origin=passage.origin,
                supports_options=list(candidate_citation.supports_options),
                url=document.url,
                timestamp=document.timestamp_at(char_start),
                chapter=document.chapter_at(char_start),
            )
        )

    for citation in resolved:
        if citation.passage_id not in focus_ids:
            return Failure(
                "citation_out_of_focus", f"passage {citation.passage_id} is out of focus"
            )

    supported = {index for citation in resolved for index in citation.supports_options}
    for index in candidate.correct_indices:
        if index not in supported:
            return Failure(
                "answer_unsupported", f"correct option {index} has no supporting citation"
            )

    if slot.difficulty == "hard":
        failure = hard_one_passage(document, resolved, candidate.correct_indices)
        if failure is not None:
            return failure

    if language is not None:
        text = candidate.stem + " " + " ".join(candidate.options)
        if detect_fr_en(text) != language:
            return Failure("wrong_language", f"question text is not in {language}")
    return resolved
