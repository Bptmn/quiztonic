import json
import random
import re
from collections.abc import Sequence
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from langchain_core.messages import BaseMessage
from pydantic import BaseModel
from typer.testing import CliRunner

from evals.answer import (
    DEFAULT_CONDITIONS,
    Answer,
    AnswerItem,
    AnswerOutcome,
    answer_metrics,
    answer_stem,
    answer_to_markdown,
    extract_answer_items,
    is_correct,
    run_answer_check,
    shuffle_item,
)
from evals.report import DocumentReport, SuiteReport, build_report
from quiztonic.config import Settings
from quiztonic.llm.port import ModelOutputError
from tests.support.cli import patch_measure_settings
from tests.support.service import CostedEmbeddings, CostedModel

TODAY = date(2026, 12, 2)


def _settings() -> Settings:
    return Settings(_env_file=None, openrouter_api_key="sk-or-test", api_key_hashes=["0" * 64])


def _item(
    *,
    question_type: str = "single",
    difficulty: str = "easy",
    options: Sequence[str] = ("a", "bb", "ccc", "dddd"),
    correct: Sequence[int] = (0,),
    passages: Sequence[str] = ("p-0001",),
) -> AnswerItem:
    return AnswerItem(
        source="r",
        document_id="course-fr",
        difficulty=difficulty,  # type: ignore[arg-type]
        type=question_type,  # type: ignore[arg-type]
        stem="Quel est le bon choix ?",
        options=list(options),
        correct_indices=list(correct),
        cited_passage_ids=list(passages),
    )


def test_shuffle_item_renumbers_the_key_reproducibly() -> None:
    item = _item(options=["w", "x", "y", "z"], correct=[1, 3], question_type="multiple")
    options, key = shuffle_item(item, 5, seed=2)
    assert sorted(options) == ["w", "x", "y", "z"]
    assert sorted(options[i] for i in key) == ["x", "z"]
    assert key == sorted(key)
    assert shuffle_item(item, 5, seed=2) == (options, key)
    perm = list("wxyz")
    random.Random("2:5").shuffle(perm)  # noqa: S311
    assert options == perm  # the documented seed is f"{seed}:{item_index}"
    seen = {tuple(shuffle_item(item, n, seed=2)[0]) for n in range(30)}
    assert len(seen) > 1
    assert (
        shuffle_item(item, 5, seed=3)[0] != options or shuffle_item(item, 6, seed=3)[0] != options
    )


def test_is_correct_compares_sets_and_rejects_invalid_indices() -> None:
    assert is_correct([2], [2], 4)
    assert is_correct([3, 1], [1, 3], 4)
    assert not is_correct([1], [1, 3], 4)
    assert not is_correct([1, 3, 0], [1, 3], 4)
    assert not is_correct([4], [4], 4)  # out of range
    assert not is_correct([-1], [3], 4)
    assert not is_correct([1, 1], [1], 4)  # duplicate
    assert not is_correct([], [0], 4)


def _question(
    n: int,
    *,
    difficulty: str = "easy",
    question_type: str = "single",
    passages: Sequence[str] = ("p-0001",),
) -> dict[str, Any]:
    return {
        "id": f"q-{n}",
        "type": question_type,
        "difficulty": difficulty,
        "stem": f"Stem {n} ? (plusieurs réponses possibles)"
        if question_type == "multiple"
        else f"Stem {n} ?",
        "options": ["aa", "b", "c", "d"],
        "correct_indices": [0, 1] if question_type == "multiple" else [0],
        "explanation": "secret explanation",
        "citations": [
            {
                "passage_id": pid,
                "page": None,
                "char_start": 0,
                "char_end": 5,
                "quote": "secret quote",
                "origin": "text_layer",
                "supports_options": [0],
            }
            for pid in passages
        ],
    }


def _report(questions: list[dict[str, Any]], tmp_path: Path, name: str = "run-a") -> Path:
    document = DocumentReport(
        id="course-fr",
        language="fr",
        format="markdown",
        requested=len(questions),
        questions=questions,
    )
    report = build_report(
        suite="mini",
        day=TODAY,
        config_hash="h",
        models={},
        prompt_versions={},
        documents=[document],
    )
    path = tmp_path / f"{name}.json"
    path.write_text(report.model_dump_json(), encoding="utf-8")
    return path


def test_extract_answer_items_takes_the_delivered_questions_only() -> None:
    document = DocumentReport(
        id="doc",
        language="fr",
        format="plain",
        requested=2,
        questions=[
            _question(1),
            _question(
                2,
                difficulty="hard",
                question_type="multiple",
                passages=("p-0001", "p-0001", "p-0002"),
            ),
        ],
    )
    report = SuiteReport.model_construct(
        suite="s",
        date="2026-12-02",
        config_hash="h",
        judge_calibrated=False,
        judge_note="",
        judge_skipped=True,
        models={},
        prompt_versions={},
        documents=[document],
    )
    first, second = extract_answer_items([("stem", report)])
    assert (first.source, first.document_id, first.type, first.difficulty) == (
        "stem",
        "doc",
        "single",
        "easy",
    )
    assert first.correct_indices == [0] and first.cited_passage_ids == ["p-0001"]
    assert second.cited_passage_ids == ["p-0001", "p-0002"]
    assert second.correct_indices == [0, 1]


def _out(
    i: int,
    condition: str,
    correct: bool | None,
    passage: str | None = None,
) -> AnswerOutcome:
    return AnswerOutcome(
        item_index=i,
        condition=condition,  # type: ignore[arg-type]
        passage_id=passage,
        chosen=None if correct is None else [0],
        correct=correct,
        error="TimeoutError" if correct is None else None,
    )


def test_answer_metrics_breakdowns() -> None:
    items = [
        _item(options=["aaaa", "b", "c", "d"], correct=[0]),  # single, correct is longest
        _item(options=["aaaa", "bbbb", "c", "d"], correct=[1]),  # single, longest tie
        _item(options=["a", "bbbb", "c", "d"], correct=[0], difficulty="medium"),  # not longest
        _item(question_type="multiple", correct=[0, 1], difficulty="hard", passages=["p-1", "p-2"]),
        _item(difficulty="hard", passages=["p-1", "p-2", "p-3"]),
        _item(difficulty="hard", passages=["p-1"]),  # one passage only: not in single_passage
    ]
    outcomes = [
        _out(0, "options_only", True),
        _out(1, "options_only", False),
        _out(2, "options_only", True),
        _out(3, "options_only", False),
        _out(4, "options_only", None),  # error
        _out(5, "options_only", True),
        _out(3, "single_passage", False, "p-1"),
        _out(3, "single_passage", False, "p-2"),
        _out(4, "single_passage", False, "p-1"),
        _out(4, "single_passage", True, "p-2"),
        _out(4, "single_passage", None, "p-3"),
    ]
    m = answer_metrics(items, outcomes)
    assert m.errors == 2
    assert (m.options_only.total, m.options_only.correct) == (5, 3)
    assert m.options_only.accuracy == 0.6
    assert {k: (t.total, t.correct) for k, t in m.by_type.items()} == {
        "single": (4, 3),
        "multiple": (1, 0),
    }
    assert {k: (t.total, t.correct) for k, t in m.by_difficulty.items()} == {
        "easy": (2, 1),
        "medium": (1, 1),
        "hard": (2, 1),
    }
    assert {k: (t.total, t.correct) for k, t in m.single_longest.items()} == {
        "longest": (2, 1),
        "not_longest": (2, 2),
    }
    assert m.single_passage_questions == 2
    assert m.single_passage_solved == 1
    assert (m.single_passage_calls.total, m.single_passage_calls.correct) == (4, 1)
    assert m.single_passage_calls.accuracy == 0.25


def test_answer_metrics_empty() -> None:
    m = answer_metrics([], [])
    assert m.options_only.accuracy is None and m.single_passage_calls.accuracy is None
    assert (m.single_passage_questions, m.single_passage_solved, m.errors) == (0, 0, 0)


def test_answer_stem_follows_the_replay_naming() -> None:
    stem = answer_stem(TODAY, "openai/gpt-oss-120b", None, ["b", "a"])
    assert stem.startswith("2026-12-02_answer_openai-gpt-oss-120b_")
    assert len(stem.rsplit("_", 1)[1]) == 8
    assert stem == answer_stem(TODAY, "openai/gpt-oss-120b", None, ["a", "b"])
    assert "@high" in answer_stem(TODAY, "m", "high", ["a"])


def test_answer_stem_suffixes_conditions_other_than_the_default_ones() -> None:
    default = answer_stem(TODAY, "m", None, ["a"])
    assert answer_stem(TODAY, "m", None, ["a"], ["single_passage", "options_only"]) == default
    sentence = answer_stem(TODAY, "m", None, ["a"], ["cited_sentence"])
    assert sentence == f"{default}_cited-sentence"
    both = answer_stem(TODAY, "m", None, ["a"], ["cited_sentence", "options_only"])
    assert both == f"{default}_options-only+cited-sentence"


# --- run_answer_check ------------------------------------------------------------------------


def _answering(
    schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
) -> BaseModel:
    return Answer(chosen_indices=[0])


def _model(script: Any) -> CostedModel:
    return CostedModel("vendor/model", script, "answer")


async def _run(
    tmp_path: Path, datasets: Path, script: Any, questions: list[dict[str, Any]], **kwargs: Any
) -> Any:
    return await run_answer_check(
        sources=[_report(questions, tmp_path)],
        suite="mini",
        settings=_settings(),
        model=kwargs.pop("model", _model(script)),
        budget_usd=kwargs.pop("budget", 1.0),
        concurrency=kwargs.pop("concurrency", 2),
        timeout_s=5.0,
        out_dir=tmp_path / "out",
        seed=kwargs.pop("seed", 0),
        conditions=kwargs.pop("conditions", DEFAULT_CONDITIONS),
        today=TODAY,
        datasets_dir=datasets,
    )


def _hard(n: int) -> dict[str, Any]:
    return _question(n, difficulty="hard", passages=("p-0001", "p-0001"))


async def test_run_answer_check_never_leaks_the_key_and_sends_passages_only_when_asked(
    tmp_path: Path, datasets: Path
) -> None:
    prompts: list[tuple[str, str, str]] = []

    def script(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> BaseModel:
        prompts.append(
            (
                " ".join(tags),
                "\n".join(str(m.content) for m in messages),
                str(messages[-1].content),
            )
        )
        return Answer(chosen_indices=[0])

    report = await _run(tmp_path, datasets, script, [_question(1), _question(2)])
    assert len(prompts) == 2 and report.metrics.options_only.total == 2
    for tags, text, user in prompts:
        assert "task:answer" in tags
        assert "secret" not in text and "Correct indices" not in text
        assert "<passage" not in user
        assert "Stem" in user and "0)" in user and "3)" in user


async def test_run_answer_check_single_passage_condition(tmp_path: Path, datasets: Path) -> None:
    prompts: list[str] = []

    def script(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> BaseModel:
        prompts.append("\n".join(str(m.content) for m in messages))
        return Answer(chosen_indices=[0])

    questions = [_question(1), _hard(2), _question(3, difficulty="hard")]
    # q-2 cites p-0001 twice only: one distinct passage, so not eligible.
    report = await _run(tmp_path, datasets, script, questions)
    assert report.metrics.single_passage_questions == 0
    assert len(report.outcomes) == 3

    from evals.runner import load_manifest, source_for
    from quiztonic.ingestion.sources import ingest

    entry = load_manifest("mini", datasets)[0]
    document = ingest(source_for(entry, datasets / "mini"), _settings().limits)
    ids = [p.id for p in document.passages]
    assert len(ids) >= 2
    document_passages = ids[:2]
    prompts.clear()
    two = _question(4, difficulty="hard", passages=document_passages)
    two["citations"][0]["quote"] = "secret quote"
    report = await _run(tmp_path, datasets, script, [two])
    conditions = sorted(o.condition for o in report.outcomes)
    assert conditions == ["options_only", "single_passage", "single_passage"]
    passage_prompts = [p for p in prompts if "<passage id=" in p.split("Passages:")[-1]]
    assert len(passage_prompts) == 2
    for prompt in passage_prompts:
        assert "secret" not in prompt
        assert sum(f'<passage id="{pid}"' in prompt for pid in document_passages) == 1
    m = report.metrics
    assert m.single_passage_questions == 1
    assert m.single_passage_calls.total == 2


async def test_run_answer_check_scores_against_the_remapped_key(
    tmp_path: Path, datasets: Path
) -> None:
    def script(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> BaseModel:
        text = str(messages[-1].content)
        # Answer with the option whose text is "aa" (the key in the recorded question).
        options = [line for line in text.splitlines() if line[:2] in {"0)", "1)", "2)", "3)"}]
        chosen = next(int(line[0]) for line in options if line[3:] == "aa")
        return Answer(chosen_indices=[chosen])

    report = await _run(tmp_path, datasets, script, [_question(n) for n in range(6)], seed=9)
    assert report.metrics.options_only.accuracy == 1.0
    assert all(o.correct for o in report.outcomes)
    positions = {o.chosen[0] for o in report.outcomes if o.chosen}
    assert len(positions) > 1  # the shuffle moved the key around


async def test_run_answer_check_counts_errors_without_aborting(
    tmp_path: Path, datasets: Path
) -> None:
    calls = iter(range(10))

    def script(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> BaseModel | Exception:
        return ModelOutputError("bad") if next(calls) == 1 else Answer(chosen_indices=[0])

    report = await _run(tmp_path, datasets, script, [_question(n) for n in range(3)], concurrency=1)
    assert report.metrics.errors == 1 and len(report.outcomes) == 3
    assert [o.correct is None for o in report.outcomes] == [False, True, False]
    assert report.metrics.options_only.total == 2


async def test_run_answer_check_stops_launching_at_the_budget(
    tmp_path: Path, datasets: Path
) -> None:
    report = await _run(
        tmp_path,
        datasets,
        _answering,
        [_question(n) for n in range(8)],
        budget=0.0025,
        concurrency=1,
    )
    assert report.stopped_by_budget
    assert 1 <= len(report.outcomes) < 8
    assert report.spent_usd <= 0.0025 + 0.0011
    assert report.cost_per_call_usd == pytest.approx(0.001)


async def test_run_answer_check_writes_reports(tmp_path: Path, datasets: Path) -> None:
    report = await _run(tmp_path, datasets, _answering, [_question(1), _question(2)])
    files = sorted((tmp_path / "out").glob("2026-12-02_answer_vendor-model_*"))
    assert [f.suffix for f in files] == [".json", ".md"]
    data = json.loads(files[0].read_text(encoding="utf-8"))
    assert data["model"] == "vendor/model" and data["seed"] == 0
    assert files[0].read_text(encoding="utf-8").endswith("\n")
    md = files[1].read_text(encoding="utf-8")
    assert "Test de réponse" in md and "25" in md and "run-a" in md
    assert "Plafond" in md and answer_to_markdown(report) == md


async def test_run_answer_check_rejects_unknown_documents_and_passages_before_spending(
    tmp_path: Path, datasets: Path
) -> None:
    model = _model(_answering)
    ghost = _hard(1)
    ghost["citations"][1]["passage_id"] = "p-9999"
    with pytest.raises(ValueError, match="p-9999"):
        await _run(tmp_path, datasets, _answering, [ghost], model=model)
    assert model.calls == []
    assert not (tmp_path / "out").exists()


def test_answer_check_cli_requires_options() -> None:
    from quiztonic.cli import app

    runner = CliRunner()
    assert runner.invoke(app, ["answer-check"]).exit_code == 2
    result = runner.invoke(app, ["answer-check", "--from", "x.json", "--model", "m"])
    assert result.exit_code == 2
    result = runner.invoke(
        app, ["answer-check", "--from", "x.json", "--model", "m", "--budget-usd", "0"]
    )
    assert result.exit_code == 2


def _patched_cli(monkeypatch: pytest.MonkeyPatch, *, ok: bool, calls: dict[str, Any]) -> Any:
    from contextlib import asynccontextmanager
    from types import SimpleNamespace

    import evals.answer as answer_module
    import quiztonic.cli as cli_module
    import quiztonic.wiring as wiring_module

    class _Catalog:
        async def current(self) -> Any:
            return SimpleNamespace(ok=ok, errors=["unknown model"])

    @asynccontextmanager
    async def fake_wiring(settings: Settings) -> Any:
        calls["settings"] = settings
        yield SimpleNamespace(
            catalog=_Catalog(), models=SimpleNamespace(verification=object()), embeddings=object()
        )

    async def fake_run(**kwargs: Any) -> Any:
        calls["run"] = kwargs
        from evals.answer import AnswerReport

        return AnswerReport(
            date="2026-12-02",
            suite="mini",
            model="m/x",
            reasoning=None,
            sources=["run-a"],
            seed=kwargs["seed"],
            budget_usd=1.0,
            spent_usd=0.0,
            stopped_by_budget=False,
            calls=0,
            cost_per_call_usd=None,
            metrics=answer_metrics([], []),
            outcomes=[],
        )

    monkeypatch.setattr(wiring_module, "open_wiring", fake_wiring)
    monkeypatch.setattr(answer_module, "run_answer_check", fake_run)
    patch_measure_settings(monkeypatch, _settings)
    return cli_module.app


def test_answer_check_cli_runs_the_cli_model_after_the_catalog_check(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: dict[str, Any] = {}
    app = _patched_cli(monkeypatch, ok=True, calls=calls)
    source = tmp_path / "run-a.json"
    source.write_text("{}")
    result = CliRunner().invoke(
        app,
        [
            "answer-check",
            "--from",
            str(source),
            "--model",
            "m/x",
            "--budget-usd",
            "1",
            "--seed",
            "3",
        ],
    )
    assert result.exit_code == 0, result.output
    assert calls["settings"].models.verification == "m/x"
    assert calls["run"]["seed"] == 3 and calls["run"]["budget_usd"] == 1.0
    assert "Answer check written" in result.output


def test_answer_check_cli_aborts_before_any_spend_when_the_catalog_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: dict[str, Any] = {}
    app = _patched_cli(monkeypatch, ok=False, calls=calls)
    source = tmp_path / "run-a.json"
    source.write_text("{}")
    result = CliRunner().invoke(
        app, ["answer-check", "--from", str(source), "--model", "m/x", "--budget-usd", "1"]
    )
    assert result.exit_code == 1
    assert "run" not in calls


def test_a_fixed_position_guesser_scores_at_chance_on_shuffled_single_items() -> None:
    items = [_item(options=["a", "b", "c", "d"], correct=[0]) for _ in range(4000)]
    hits = 0
    for index, item in enumerate(items):
        options, key = shuffle_item(item, index, seed=0)
        hits += is_correct([0], key, len(options))
    assert 0.20 <= hits / len(items) <= 0.30


def test_answer_metrics_counts_fully_judged_single_passage_questions() -> None:
    items = [_item(difficulty="hard", passages=["p-1", "p-2"]) for _ in range(2)]
    outcomes = [
        _out(0, "single_passage", True, "p-1"),
        _out(0, "single_passage", False, "p-2"),
        _out(1, "single_passage", True, "p-1"),
        _out(1, "single_passage", None, "p-2"),
    ]
    m = answer_metrics(items, outcomes)
    assert (m.single_passage_questions, m.single_passage_fully_judged) == (2, 1)


async def test_answer_check_interleaves_single_passage_calls_and_warns(
    tmp_path: Path, datasets: Path
) -> None:
    from evals.runner import load_manifest, source_for
    from quiztonic.ingestion.sources import ingest

    entry = load_manifest("mini", datasets)[0]
    document = ingest(source_for(entry, datasets / "mini"), _settings().limits)
    ids = [p.id for p in document.passages][:2]
    questions = [_question(n) for n in range(6)] + [_question(9, difficulty="hard", passages=ids)]
    report = await _run(tmp_path, datasets, _answering, questions, concurrency=1)
    order = [o.condition for o in report.outcomes]
    first_sp = order.index("single_passage")
    assert first_sp < len(order) - 2  # not all pushed to the end
    assert "devinabilité" in answer_to_markdown(report)
    assert "tous les appels ont été jugés" in answer_to_markdown(report)


async def test_run_answer_check_cited_sentence_condition_sends_the_quotes_only(
    tmp_path: Path, datasets: Path
) -> None:
    prompts: list[str] = []

    def script(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> BaseModel:
        prompts.append(str(messages[-1].content))
        return Answer(chosen_indices=[0])

    easy = _question(1)
    easy["citations"][0]["quote"] = "The sentence that states it."
    hard = _question(2, difficulty="hard", passages=("p-0001", "p-0002"))
    hard["citations"][1]["quote"] = "Another sentence."
    report = await _run(
        tmp_path, datasets, script, [easy, hard], conditions=["cited_sentence"], concurrency=1
    )
    assert [o.condition for o in report.outcomes] == ["cited_sentence", "cited_sentence"]
    assert report.conditions == ["cited_sentence"]
    passages = sorted(prompt.split("Passages:")[-1].strip() for prompt in prompts)
    assert passages == [
        '<passage id="p-0001">The sentence that states it.</passage>',
        '<passage id="p-0001">secret quote</passage>\n\n'
        '<passage id="p-0002">Another sentence.</passage>',
    ]
    assert all("secret explanation" not in prompt for prompt in prompts)
    m = report.metrics
    assert m.options_only.total == 0 and m.single_passage_calls.total == 0
    assert m.cited_sentence.total == 2
    assert set(m.cited_sentence_by_difficulty) == {"easy", "hard"}
    files = sorted(p.name for p in (tmp_path / "out").iterdir())
    assert all(name.split(".")[0].endswith("_cited-sentence") for name in files)
    md = answer_to_markdown(report)
    assert "Phrase citée seule" in md and "Options seules" not in md and "Un seul passage" not in md


async def test_run_answer_check_default_report_has_no_cited_sentence_section(
    tmp_path: Path, datasets: Path
) -> None:
    report = await _run(tmp_path, datasets, _answering, [_question(1)])
    assert report.conditions == list(DEFAULT_CONDITIONS)
    md = answer_to_markdown(report)
    assert "Options seules" in md and "Phrase citée seule" not in md
    assert report.metrics.cited_sentence.total == 0


async def test_run_answer_check_rejects_unknown_conditions_before_spending(
    tmp_path: Path, datasets: Path
) -> None:
    model = _model(_answering)
    for conditions in ([], ["everything"]):
        with pytest.raises(ValueError, match="conditions"):
            await _run(tmp_path, datasets, _answering, [_question(1)], model=model,
                       conditions=conditions)  # fmt: skip
    assert model.calls == []


def test_extract_answer_items_keeps_distinct_quotes_in_citation_order() -> None:
    question = _question(1, passages=("p-0001", "p-0002", "p-0001"))
    question["citations"][1]["quote"] = "second"
    report = build_report(
        suite="mini",
        day=TODAY,
        config_hash="h",
        models={},
        prompt_versions={},
        documents=[
            DocumentReport(
                id="course-fr", language="fr", format="markdown", requested=1,
                questions=[question],
            )
        ],
    )  # fmt: skip
    (item,) = extract_answer_items([("run-a", report)])
    assert item.cited_quotes == [("p-0001", "secret quote"), ("p-0002", "second")]


def test_answer_check_cli_passes_the_conditions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = tmp_path / "run-a.json"
    source.write_text("{}")
    base = ["answer-check", "--from", str(source), "--model", "m/x", "--budget-usd", "1"]
    calls: dict[str, Any] = {}
    app = _patched_cli(monkeypatch, ok=True, calls=calls)
    result = CliRunner().invoke(app, [*base, "--condition", "cited_sentence"])
    assert result.exit_code == 0, result.output
    assert calls["run"]["conditions"] == ["cited_sentence"]
    result = CliRunner().invoke(app, base)
    assert result.exit_code == 0, result.output
    assert calls["run"]["conditions"] == list(DEFAULT_CONDITIONS)
    assert CliRunner().invoke(app, [*base, "--condition", "nope"]).exit_code == 2


# --- necessity and level order (DESIGN C-new) --------------------------------------------------


def _key_index(prompt: str, key: str = "aa") -> int:
    """The number the prompt gives the key option ``key`` after the shuffle."""
    for line in prompt.splitlines():
        number, _, text = line.partition(") ")
        if number.isdigit() and text == key:
            return int(number)
    raise AssertionError("key option not in the prompt")


def _passage_ids(prompt: str) -> set[str]:
    return set(re.findall(r'<passage id="([^"]+)"', prompt.split("Passages:")[-1]))


async def test_cited_passages_with_single_passage_measure_necessity(
    tmp_path: Path, datasets: Path
) -> None:
    def needs_both(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> BaseModel:
        prompt = str(messages[-1].content)
        key = _key_index(prompt)
        both = _passage_ids(prompt) == {"p-0001", "p-0003"}
        return Answer(chosen_indices=[key if both else (key + 1) % 4])

    hard = _question(1, difficulty="hard", passages=("p-0001", "p-0003"))
    report = await _run(
        tmp_path,
        datasets,
        needs_both,
        [hard, _question(2)],
        conditions=["single_passage", "cited_passages"],
    )
    assert sorted(o.condition for o in report.outcomes) == [
        "cited_passages",
        "single_passage",
        "single_passage",
    ]
    m = report.metrics
    assert (m.cited_passages.correct, m.cited_passages.total) == (1, 1)
    assert (m.single_passage_calls.correct, m.single_passage_calls.total) == (0, 2)
    assert (m.necessity_judged, m.necessity_each_needed) == (1, 1)
    md = answer_to_markdown(report)
    assert "## Tous les passages cités ensemble (nécessité)" in md
    assert "Dont aucun passage seul ne suffit (chacun nécessaire) : 1" in md


async def test_retrieved_passage_gives_each_question_the_passage_closest_to_its_stem(
    tmp_path: Path, datasets: Path
) -> None:
    prompts: list[str] = []

    def script(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> BaseModel:
        prompt = str(messages[-1].content)
        prompts.append(prompt)
        return Answer(chosen_indices=[_key_index(prompt)])

    easy = _question(1)
    easy["stem"] = "Quel pigment des chloroplastes absorbe la lumière rouge et bleue ?"
    hard = _question(2, difficulty="hard", passages=("p-0001", "p-0003"))
    hard["stem"] = "Comment les éruptions explosives projettent-elles des cendres ?"
    report = await run_answer_check(
        sources=[_report([easy, hard], tmp_path)],
        suite="mini",
        settings=_settings(),
        model=_model(script),
        budget_usd=1.0,
        concurrency=1,
        timeout_s=5.0,
        out_dir=tmp_path / "out",
        conditions=["retrieved_passage"],
        embeddings=CostedEmbeddings(),
        today=TODAY,
        datasets_dir=datasets,
    )
    retrieved = {o.item_index: o.passage_id for o in report.outcomes}
    assert retrieved == {0: "p-0001", 1: "p-0002"}  # photosynthesis, then volcanoes
    assert all(len(_passage_ids(prompt)) == 1 for prompt in prompts)
    m = report.metrics
    assert (m.retrieved_passage.correct, m.retrieved_passage.total) == (2, 2)
    assert set(m.retrieved_passage_by_difficulty) == {"easy", "hard"}
    assert report.spent_usd > 0  # the indexing counts against the cap
    assert "## Lecteur pressé" in answer_to_markdown(report)


async def test_retrieved_passage_needs_embeddings(tmp_path: Path, datasets: Path) -> None:
    with pytest.raises(ValueError, match="retrieved_passage needs embeddings"):
        await _run(tmp_path, datasets, _answering, [_question(1)], conditions=["retrieved_passage"])
