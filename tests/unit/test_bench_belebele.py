import hashlib
import json
import re
from collections.abc import Sequence
from datetime import date
from pathlib import Path

import pytest
from langchain_core.messages import BaseMessage
from pydantic import BaseModel
from typer.testing import CliRunner

from evals.bench import belebele
from evals.bench.belebele import (
    BelebeleItem,
    build_replay,
    inverted_pairs,
    items_from_jsonl,
    items_to_jsonl,
    parse_source,
    replay_input,
    run_belebele,
    sample_pairs,
)
from evals.bench.manifest import Benchmark
from quiztonic.cli import app
from quiztonic.config import Limits, Settings
from quiztonic.generation.schemas import CriterionVerdict, OptionVerdict, Verification
from quiztonic.llm.port import ModelOutputError
from tests.support.service import CostedModel

TODAY = date(2026, 12, 3)
PASSAGE = "Short passage about {topic}. It says the right answer plainly."  # under 500 chars


def _row(link: str, number: int, language: str, key: int = 2) -> dict[str, str]:
    options = {f"mc_answer{n}": f"{language} option {n}" for n in range(1, 5)}
    options[f"mc_answer{key}"] = f"Right {language} answer"
    return {
        "link": link,
        "question_number": str(number),
        "flores_passage": PASSAGE.format(topic=f"{link} in {language}"),
        "question": f"{language} question {number} on {link}?",
        **options,
        "correct_answer_num": str(key),
        "dialect": language,
        "ds": "2023-05-03",
    }


def _source(language: str, links: Sequence[str], *, drop: str | None = None) -> str:
    rows = [
        _row(link, number, language)
        for link in links
        for number in (1, 2)
        if f"{link}-{number}" != drop
    ]
    return "".join(json.dumps(row) + "\n" for row in rows)


LINKS = ("https://a", "https://b", "https://c", "https://d")


def _sources(**kwargs: str) -> dict[belebele.Language, list[BelebeleItem]]:
    return {
        "fr": parse_source(_source("fr", LINKS, **kwargs), "fr"),
        "en": parse_source(_source("en", LINKS), "en"),
    }


def test_parse_source_keeps_a_zero_based_key_and_a_pair_shared_across_languages() -> None:
    fr = parse_source(_source("fr", LINKS[:1]), "fr")
    en = parse_source(_source("en", LINKS[:1]), "en")
    assert [i.correct_index for i in fr] == [1, 1]
    assert fr[0].options[1] == "Right fr answer"
    assert fr[0].pair == en[0].pair and fr[0].id == f"{fr[0].pair}-fr"
    assert fr[0].pair != fr[1].pair


def test_sample_pairs_draws_one_question_per_passage_in_both_languages() -> None:
    items = sample_pairs(_sources(), pairs=3, seed=0)
    assert [i.language for i in items] == ["fr", "en"] * 3
    assert all(items[n].pair == items[n + 1].pair for n in range(0, 6, 2))
    assert len({i.link for i in items}) == 3
    assert items == sample_pairs(_sources(), pairs=3, seed=0)
    assert [i.pair for i in items] != [i.pair for i in sample_pairs(_sources(), pairs=4, seed=1)]
    assert items_from_jsonl(items_to_jsonl(items)) == items
    with pytest.raises(ValueError, match="only 4 passages"):
        sample_pairs(_sources(), pairs=5, seed=0)
    with pytest.raises(ValueError, match="one source per language"):
        sample_pairs({"fr": _sources()["fr"]}, pairs=1, seed=0)


def test_sample_pairs_skips_a_question_missing_in_one_language() -> None:
    items = sample_pairs(_sources(drop="https://a-1"), pairs=4, seed=0)
    dropped = parse_source(_source("en", LINKS[:1]), "en")[0].pair
    assert dropped not in {i.pair for i in items}


def test_inverted_pairs_follow_the_english_stem() -> None:
    items = sample_pairs(_sources(), pairs=3, seed=0)

    def ask(item: BelebeleItem, question: str) -> BelebeleItem:
        return item.model_copy(update={"question": question})

    assert inverted_pairs(items) == frozenset()
    english = items[3]  # the English version of the second pair
    flipped = [ask(i, "Which one is not reported?") if i is english else i for i in items]
    assert inverted_pairs(flipped) == {english.pair}
    for question in ("Where is it least likely?", "Which is false?", "All EXCEPT which one?"):
        assert inverted_pairs([ask(english, question)]) == {english.pair}
    # A French negation alone does not invert the pair: translations rephrase.
    french = [ask(i, "Laquelle n'est pas citée ?") if i.language == "fr" else i for i in items]
    assert inverted_pairs(french) == frozenset()


def test_replay_input_ingests_a_short_passage_and_cites_all_of_it() -> None:
    item = sample_pairs(_sources(), pairs=1, seed=0)[0]
    assert len(item.passage) < Limits().min_chars
    document, replay = replay_input(item, Limits())
    candidate = replay.candidate
    assert candidate.correct_indices == [item.correct_index] and candidate.type == "single"
    assert [c.passage_id for c in candidate.citations] == [p.id for p in document.passages]
    assert candidate.citations[0].quote == document.text
    assert replay.reference_accepted and replay.difficulty == "medium"


def test_build_replay_follows_each_clean_item_with_its_wrong_key_twin() -> None:
    items = sample_pairs(_sources(), pairs=2, seed=0)
    documents, replay = build_replay(items, Limits(), seed=0)
    assert set(documents) == {i.id for i in items}
    assert [r.source for r in replay] == ["clean", "wrong_key"] * 4
    for clean, planted in zip(replay[::2], replay[1::2], strict=True):
        assert clean.document_id == planted.document_id
        assert planted.candidate.correct_indices != clean.candidate.correct_indices
        assert planted.defect == "wrong_key" and not planted.reference_accepted


_OPTION = re.compile(r"^(\d)\) (.*)$", re.MULTILINE)


def _reader(undetermined_in: str = "") -> object:
    """A verifier that finds the "Right" option and leaves one distractor undetermined in the
    question whose stem contains ``undetermined_in`` (never when it is empty)."""

    def script(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> BaseModel:
        text = str(messages[-1].content)
        unsure = bool(undetermined_in) and undetermined_in in text
        options: list[OptionVerdict] = []
        for index, option in _OPTION.findall(text):
            status = "correct" if option.startswith("Right") else "incorrect"
            if (
                unsure
                and status == "incorrect"
                and not any(o.status == "not_determinable" for o in options)
            ):
                status = "not_determinable"
            options.append(
                OptionVerdict(
                    index=int(index), status=status, evidence_passage_ids=[], rationale=""
                )
            )
        ok = CriterionVerdict(passed=True, rationale="ok")
        return Verification(
            options=options,
            faithfulness=ok,
            distractors_plausible=ok,
            difficulty_matches=ok,
            self_contained=CriterionVerdict(passed=False, rationale="according to the passage"),
        )

    return script


def _settings() -> Settings:
    return Settings(_env_file=None, openrouter_api_key="sk-or-test", api_key_hashes=["0" * 64])


async def _run(tmp_path: Path, script: object, *, budget: float = 1.0) -> belebele.BelebeleReport:
    items = sample_pairs(_sources(), pairs=2, seed=0)
    return await run_belebele(
        items=items,
        items_sha256="ab" * 32,
        dataset="bench-v1",
        dataset_version="1.1.0",
        settings=_settings(),
        model=CostedModel("vendor/verifier", script, "verification"),  # type: ignore[arg-type]
        budget_usd=budget,
        concurrency=1,
        timeout_s=5.0,
        out_dir=tmp_path,
        today=TODAY,
    )


async def test_run_belebele_counts_key_verdicts_apart_from_style_criteria(tmp_path: Path) -> None:
    items = sample_pairs(_sources(), pairs=2, seed=0)
    unsure_stem = items[0].question
    report = await _run(tmp_path, _reader(unsure_stem))
    clean, planted = report.counts["clean"], report.counts["wrong_key"]
    assert clean["all"].judged == 4 and planted["all"].judged == 4
    # The undetermined distractor rejects under the product rule, not under rule b.
    assert clean["all"].key_strict == 3 and clean["all"].key_lenient == 4
    assert clean["fr"].key_strict == 1 and clean["en"].key_strict == 2
    assert clean["all"].distractor_undetermined == 1
    # Style failures never count against the key.
    assert clean["all"].accepted == 0 and clean["all"].critical_passed == 3
    assert clean["all"].codes == {"key_exact": 1, "self_contained": 4}
    # Every planted key is judged incorrect, and the true answer correct.
    assert planted["all"].key_strict == 0 and planted["all"].key_refuted == 4
    assert planted["all"].distractor_correct == 4
    assert report.spent_usd == pytest.approx(0.008) and not report.stopped_by_budget
    assert {o.source for o in report.outcomes} == {"clean", "wrong_key"}
    stem = "2026-12-03_belebele_bench-v1_vendor-verifier_abababab"
    markdown = (tmp_path / f"{stem}.md").read_text(encoding="utf-8")
    assert "**Bonne clé confirmée, questions affirmatives** : 75.0 %" in markdown
    assert report.inverted_pairs == 0 and clean["inverted"].judged == 0
    assert clean["affirmative"] == clean["all"]
    assert "**Mauvaise clé détectée** : 100.0 %" in markdown
    data = json.loads((tmp_path / f"{stem}.json").read_text(encoding="utf-8"))
    assert data["counts"]["clean"]["all"]["key_lenient"] == 4


async def test_run_belebele_excludes_failed_calls_and_stops_at_the_budget(
    tmp_path: Path,
) -> None:
    calls = 0

    def flaky(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> BaseModel | Exception:
        nonlocal calls
        calls += 1
        if calls == 1:
            return ModelOutputError("bad output")
        return _reader()(schema, messages, tags)  # type: ignore[operator, no-any-return]

    report = await _run(tmp_path, flaky)
    assert report.counts["clean"]["all"].errors == 1
    assert report.counts["clean"]["all"].judged == 3
    stopped = await _run(tmp_path / "cap", _reader(), budget=0.0025)
    assert stopped.stopped_by_budget and len(stopped.outcomes) < 8


def _write_sources(folder: Path) -> dict[str, tuple[str, str]]:
    folder.mkdir()
    pinned = {}
    for language, name in (("fr", "fra_Latn.jsonl"), ("en", "eng_Latn.jsonl")):
        text = _source(language, LINKS)
        (folder / name).write_text(text, encoding="utf-8")
        pinned[language] = (f"data/{name}", hashlib.sha256(text.encode()).hexdigest())
    return pinned


def test_belebele_sample_command_checks_the_pinned_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    pinned = _write_sources(tmp_path / "src")
    out = tmp_path / "items.jsonl"
    base = ["bench", "belebele-sample", "--source-dir", str(tmp_path / "src"), "--out", str(out)]
    result = CliRunner().invoke(app, [*base, "--pairs", "2"])
    assert result.exit_code == 2 and "pinned revision" in result.output
    monkeypatch.setattr(belebele, "SOURCE_FILES", pinned)
    result = CliRunner().invoke(app, [*base, "--pairs", "2"])
    assert result.exit_code == 0, result.output
    assert len(items_from_jsonl(out.read_text(encoding="utf-8"))) == 4
    assert CliRunner().invoke(app, [*base, "--pairs", "9"]).exit_code == 2


def test_belebele_command_refuses_a_zero_budget() -> None:
    result = CliRunner().invoke(app, ["bench", "belebele", "--budget-usd", "0"])
    assert result.exit_code == 2


def test_frozen_sample_is_parallel_and_one_question_per_passage() -> None:
    bench = Benchmark.load("bench-v1")
    component = bench.manifest.components[belebele.COMPONENT]
    assert component.status == "ready" and component.path is not None
    items = items_from_jsonl(
        (bench.folder / component.path / belebele.ITEMS_FILE).read_text(encoding="utf-8")
    )
    assert len(items) == 2 * belebele.SAMPLE_PAIRS
    assert [i.language for i in items] == ["fr", "en"] * belebele.SAMPLE_PAIRS
    assert len({i.link for i in items}) == belebele.SAMPLE_PAIRS
    assert all(a.pair == b.pair for a, b in zip(items[::2], items[1::2], strict=True))
