"""The per-document evaluator that ``quiztonic quality run`` loops over (``evals.runner``)."""

import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest
import yaml

from evals.report import (
    CALIBRATED_JUDGE,
    SuiteReport,
    build_report,
    judge_is_calibrated,
    to_markdown,
)
from evals.runner import _Evaluator, config_hash, load_manifest, prompt_versions
from quiztonic.config import Settings
from quiztonic.llm.port import StructuredModel
from quiztonic.retrieval.embeddings import TrackableEmbeddings
from tests.graph.test_graph import always_invalid_quote, always_pass
from tests.support.fakes import FakeEmbeddings, ScriptedStructuredModel
from tests.support.service import CostedEmbeddings, CostedModel, build_service

TODAY = date(2026, 11, 27)


@pytest.fixture
def settings() -> Settings:
    return Settings(_env_file=None, openrouter_api_key="sk-or-test", api_key_hashes=["0" * 64])


def _judge() -> StructuredModel:
    return CostedModel("test/judge", always_pass, "judge")


async def _evaluate(
    settings: Settings,
    datasets: Path,
    *,
    gen: Any = None,
    ver: Any = None,
    judge: StructuredModel | None = None,
    embeddings: TrackableEmbeddings | None = None,
) -> SuiteReport:
    """Evaluate every document of the ``mini`` test dataset, as ``evals.bench.run`` does."""
    from tests.graph.test_graph import always_valid

    service = (
        build_service(settings, gen=gen or always_valid)
        if ver is None
        else build_service(settings, gen=gen or always_valid, ver=ver)
    )
    evaluate = _Evaluator(
        service=service,
        judge=judge,
        settings=settings,
        embeddings=embeddings or CostedEmbeddings(),
        suite_dir=datasets / "mini",
    )
    documents = [await evaluate(entry) for entry in load_manifest("mini", datasets)]
    return build_report(
        suite="mini",
        day=TODAY,
        config_hash=config_hash(settings),
        models=settings.models.model_dump(),
        reasoning=settings.reasoning.model_dump(),
        prompt_versions=prompt_versions(),
        documents=documents,
        judge_skipped=judge is None,
    )


async def _run(settings: Settings, datasets: Path, *, gen: Any = None) -> SuiteReport:
    return await _evaluate(settings, datasets, gen=gen, judge=_judge())


async def test_evaluated_documents_report_metrics_judge_and_costs(
    settings: Settings, datasets: Path
) -> None:
    report = await _run(settings, datasets)

    assert len(report.config_hash) == 8
    data = json.loads(report.model_dump_json())
    # The default judge, reasoning and judge.md are the calibrated configuration.
    assert data["judge_calibrated"] is True
    assert set(data["averages"]) >= {"citations_valid", "delivery_rate", "coverage"}
    assert data["averages"]["delivery_rate"] == 1.0
    assert data["models"]["generation"] == settings.models.generation
    assert data["reasoning"] == {
        "generation": None,
        "verification": None,
        "judge": None,
        "blind": "low",
        "ocr": None,
    }
    assert set(data["prompt_versions"]) == {
        "generation",
        "verification",
        "judge",
        "difficulty_rubric",
    }
    assert data["latency_p50_s"] >= 0 and data["latency_p95_s"] >= data["latency_p50_s"]
    document = data["documents"][0]
    assert document["delivered"] == 2 and document["judged"] == 2
    assert document["judge"]["key_exact"] == 1.0
    assert document["metrics"]["citations_valid"] == 1.0
    assert data["judge_cost_usd"] > 0 and data["total_cost_usd"] > data["generation_cost_usd"]

    markdown = to_markdown(report)
    assert "calibrated judge for exact key and citation faithfulness" in markdown.lower()
    assert "## Judge (calibrated: exact key, faithfulness)" in markdown
    assert "Rejections by reason" in markdown
    assert (
        "- Reasoning: generation = model default, verification = model default, "
        "judge = model default" in markdown
    )


async def test_failing_document_is_recorded_and_does_not_abort(
    settings: Settings, datasets: Path
) -> None:
    report = await _run(settings, datasets, gen=always_invalid_quote)
    document = report.documents[0]
    assert document.error == "no_valid_question" and document.delivered == 0
    assert document.requested == 2 and document.metrics["delivery_rate"] == 0.0
    assert document.judged == 0
    # The rejected attempts of a failed document stay in the report.
    assert document.slots and all(s.history for s in document.slots)
    assert report.totals.delivered == 0 and report.totals.requested == 2
    assert report.totals.rejections.get("citation_not_found", 0) > 0 or document.attempts == 0


async def test_rejections_by_reason_are_aggregated(settings: Settings, datasets: Path) -> None:
    from tests.graph.test_graph import valid_except_in

    # The first passage always yields an invalid quote, other passages are fine.
    report = await _run(settings, datasets, gen=valid_except_in({"p-0001"}))
    document = report.documents[0]
    assert report.totals.first_pass_rejections == document.first_pass_rejections
    assert report.totals.rejections == document.rejections
    assert report.totals.attempts == document.attempts >= document.delivered


async def test_judge_error_is_counted_not_fatal(settings: Settings, datasets: Path) -> None:
    from quiztonic.llm.port import ModelOutputError

    judge = ScriptedStructuredModel("test/judge", lambda *_: ModelOutputError("bad"))
    report = await _evaluate(settings, datasets, judge=judge, embeddings=FakeEmbeddings())
    document = report.documents[0]
    assert document.delivered == 2 and document.judged == 0 and document.judge_errors == 2
    assert document.judge == {}


def test_only_the_calibrated_judge_configuration_is_marked_calibrated() -> None:
    model, reasoning, prompt = CALIBRATED_JUDGE
    models = {"generation": "anthropic/x", "judge": model}
    assert judge_is_calibrated(models, {"judge": reasoning}, {"judge": prompt})
    assert judge_is_calibrated(models, {}, {"judge": prompt})
    assert not judge_is_calibrated({"judge": "mistralai/other"}, {}, {"judge": prompt})
    assert not judge_is_calibrated(models, {"judge": "low"}, {"judge": prompt})
    assert not judge_is_calibrated(models, {}, {"judge": "000000000000"})

    report = build_report(
        suite="mini",
        day=TODAY,
        config_hash="abcd1234",
        models={"judge": "mistralai/other"},
        prompt_versions={"judge": prompt},
        documents=[],
    )
    assert not report.judge_calibrated
    assert report.judge_note.startswith("Uncalibrated judge")


def test_load_manifest_resolves_options(datasets: Path) -> None:
    (entry,) = load_manifest("mini", datasets)
    assert entry.id == "course-fr" and entry.options.count == 2
    assert entry.options.type_counts() == {"single": 1, "multiple": 1}


async def test_evaluation_without_judge_skips_judging(settings: Settings, datasets: Path) -> None:
    report = await _evaluate(settings, datasets)
    document = report.documents[0]
    assert document.delivered == 2
    assert document.judged == 0 and document.judge == {} and document.judge_cost_usd == 0.0
    assert report.judge_skipped is True
    assert report.judge_averages == {} and report.judge_cost_usd == 0.0
    markdown = to_markdown(report)
    assert "Judge not run: off by default" in markdown
    assert "> **Judge not run" in markdown  # the banner says so too, not the calibration
    assert "Response cache | not used" in markdown


async def test_evaluation_with_judge_is_not_marked_skipped(
    settings: Settings, datasets: Path
) -> None:
    report = await _run(settings, datasets)
    assert report.judge_skipped is False


def test_config_hash_follows_the_difficulty_rubric(
    settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    import quiztonic.generation.generator as generator

    before = config_hash(settings)
    monkeypatch.setitem(generator.DIFFICULTY_DEFINITIONS, "hard", "something else")
    after_definition = config_hash(settings)
    monkeypatch.setattr(generator, "EASY_MULTIPLE_NOTE", "another note")
    after_note = config_hash(settings)
    assert len({before, after_definition, after_note}) == 3


def test_config_hash_unchanged_when_reasoning_unset_and_changed_when_set(
    settings: Settings,
) -> None:
    import hashlib

    legacy = {
        # The OCR model changes the text read, recorded by the ingestion pin, not by this hash.
        "models": sorted(settings.models.model_dump(exclude={"ocr"}).values()),
        "prompts": sorted(f"{name}={version}" for name, version in prompt_versions().items()),
    }
    legacy_hash = hashlib.sha256(json.dumps(legacy, sort_keys=True).encode()).hexdigest()[:8]
    unset = settings.model_copy(deep=True)
    unset.reasoning.blind = None  # the only effort set by default (blind check, ``low``)
    unset.generation.prompt_cache = False  # cost lever on by default since C-38
    unset.generation.verification_hedge_s = 0  # latency lever on by default since C-54
    unset.generation.deciding_quotes = False  # quality rule on by default since C-55
    assert config_hash(unset) == legacy_hash
    tuned = unset.model_copy(deep=True)
    tuned.reasoning.verification = "low"
    other = unset.model_copy(deep=True)
    other.reasoning.judge = "low"
    hashes = {legacy_hash, config_hash(tuned), config_hash(other), config_hash(settings)}
    assert len(hashes) == 4


def _write_manifest_options(datasets: Path, options: dict[str, Any]) -> None:
    path = datasets / "mini" / "manifest.yaml"
    manifest = yaml.safe_load(path.read_text(encoding="utf-8"))
    manifest[0]["options"] = options
    path.write_text(yaml.safe_dump(manifest), encoding="utf-8")


def _fail_once_on_difficulty() -> Any:
    from tests.graph.test_graph import verdict

    seen: list[int] = []

    def script(schema: Any, messages: Any, tags: Any) -> Any:
        if not seen:
            seen.append(1)
            return verdict(messages, failing=("difficulty_matches",))
        return verdict(messages)

    return script


async def _run_medium_rejected_once(
    settings: Settings, datasets: Path, *, judge: bool = True
) -> SuiteReport:
    _write_manifest_options(
        datasets, {"count": 1, "types": {"single": 1.0}, "difficulty": {"medium": 1.0}}
    )
    return await _evaluate(
        settings, datasets, ver=_fail_once_on_difficulty(), judge=_judge() if judge else None
    )


async def test_document_report_records_slots_and_questions(
    settings: Settings, datasets: Path
) -> None:
    report = await _run_medium_rejected_once(settings, datasets)
    document = json.loads(report.model_dump_json())["documents"][0]

    (slot,) = document["slots"]
    assert slot["difficulty"] == "medium" and slot["status"] == "accepted"
    assert slot["replacement_of"] is None and slot["attempts"] == 2
    (row,) = slot["history"]
    assert row["attempt"] == 1
    assert row["failures"][0]["code"] == "difficulty_matches"
    assert isinstance(row["failures"][0]["detail"], str)
    assert row["candidate"]["stem"] and row["candidate"]["citations"]

    (question,) = document["questions"]
    assert question["stem"] and question["difficulty"] == "medium"
    assert set(document["usage_by_task"]["generation"]) == {
        "input_tokens",
        "output_tokens",
        "calls",
        "cost_usd",
    }
    assert report.documents[0].usage_by_task["generation"]["calls"] == 2


async def test_totals_break_rejections_down_by_difficulty(
    settings: Settings, datasets: Path
) -> None:
    report = await _run_medium_rejected_once(settings, datasets, judge=False)
    totals = report.totals
    assert totals.rejections_by_difficulty["medium"]["difficulty_matches"] == 1
    assert totals.first_pass_by_difficulty["medium"] == {"slots": 1, "rejected": 1}
    assert totals.cost_per_delivered_usd == pytest.approx(report.generation_cost_usd)
    assert totals.tokens_by_task["generation"]["calls"] == 2
    markdown = to_markdown(report)
    for heading in (
        "Cost per delivered question",
        "First-attempt rejection by difficulty",
        "Rejections by reason and difficulty",
        "Tokens by task",
    ):
        assert heading in markdown


async def test_cost_per_delivered_is_absent_when_nothing_is_delivered(
    settings: Settings, datasets: Path
) -> None:
    report = await _run(settings, datasets, gen=always_invalid_quote)
    assert report.totals.delivered == 0
    assert report.totals.cost_per_delivered_usd is None
    assert "cost_per_delivered_usd" not in report.documents[0].metrics


def test_markdown_shows_correct_answer_position_distribution() -> None:
    from evals.report import DocumentReport

    def single(options: list[str], correct: int) -> dict[str, Any]:
        return {"type": "single", "options": options, "correct_indices": [correct]}

    document = DocumentReport(
        id="d",
        language="fr",
        format="text",
        requested=4,
        delivered=4,
        questions=[
            single(["bb", "a", "c", "d"], 0),
            single(["a", "bbb", "c", "d"], 1),
            single(["a", "b", "cc", "d"], 1),
            {"type": "multiple", "options": ["a", "b", "c", "d"], "correct_indices": [0, 3]},
        ],
    )
    report = build_report(
        suite="mini",
        day=TODAY,
        config_hash="abcd1234",
        models={},
        prompt_versions={},
        documents=[document],
        judge_skipped=True,
    )
    markdown = to_markdown(report)
    assert "## Position of the correct answer (single answer)" in markdown
    assert "| A | 1 | 33.3% |" in markdown
    assert "| B | 2 | 66.7% |" in markdown
    assert "| C | 0 | 0.0% |" in markdown
    assert "Correct answer is the longest: 2 / 3 (66.7%)" in markdown


def test_config_hash_follows_the_cost_levers(settings: Settings) -> None:
    from evals.runner import config_hash

    base = config_hash(settings)
    cached = settings.model_copy(deep=True)
    cached.generation.prompt_cache = not settings.generation.prompt_cache
    batched = settings.model_copy(deep=True)
    batched.generation.batch_size = 4
    assert len({base, config_hash(cached), config_hash(batched)}) == 3
    assert config_hash(settings.model_copy(deep=True)) == base


def test_config_hash_follows_the_distractor_levers_only_when_one_is_on(
    settings: Settings,
) -> None:
    from evals.runner import config_hash

    base = config_hash(settings)
    explicit_off = settings.model_copy(deep=True)
    explicit_off.generation.easy_distractors = False
    explicit_off.generation.key_length_check = False
    rule = settings.model_copy(deep=True)
    rule.generation.easy_distractors = True
    check = settings.model_copy(deep=True)
    check.generation.key_length_check = True
    both = settings.model_copy(deep=True)
    both.generation.easy_distractors = both.generation.key_length_check = True
    assert config_hash(explicit_off) == base  # earlier hashes stay valid
    assert len({base, config_hash(rule), config_hash(check), config_hash(both)}) == 4


def test_config_hash_follows_the_quote_faithfulness_lever_only_when_on(
    settings: Settings,
) -> None:
    from evals.runner import config_hash

    base = config_hash(settings)
    explicit_off = settings.model_copy(deep=True)
    explicit_off.generation.quote_faithfulness = False
    lever = settings.model_copy(deep=True)
    lever.generation.quote_faithfulness = True
    assert config_hash(explicit_off) == base  # earlier hashes stay valid
    assert config_hash(lever) != base


def test_config_hash_follows_the_guess_resistance_rule_only_when_on(
    settings: Settings,
) -> None:
    from evals.runner import config_hash

    base = config_hash(settings)
    explicit_off = settings.model_copy(deep=True)
    explicit_off.generation.guess_resistance = False
    lever = settings.model_copy(deep=True)
    lever.generation.guess_resistance = True
    assert config_hash(explicit_off) == base  # earlier hashes stay valid
    assert config_hash(lever) != base


def test_config_hash_follows_the_quote_extension_only_when_on(settings: Settings) -> None:
    from evals.runner import config_hash

    base = config_hash(settings)
    explicit_off = settings.model_copy(deep=True)
    explicit_off.generation.quote_extension = "off"
    sentence = settings.model_copy(deep=True)
    sentence.generation.quote_extension = "sentence"
    following = settings.model_copy(deep=True)
    following.generation.quote_extension = "sentence_next"
    cut = settings.model_copy(deep=True)
    cut.generation.quote_extension = "sentence_cut"
    assert config_hash(explicit_off) == base  # earlier hashes stay valid
    assert len({base, config_hash(sentence), config_hash(following), config_hash(cut)}) == 4


def test_config_hash_follows_the_hard_grid_lever_only_when_on(settings: Settings) -> None:
    from evals.runner import config_hash

    base = config_hash(settings)
    explicit_off = settings.model_copy(deep=True)
    explicit_off.generation.hard_grid = False
    lever = settings.model_copy(deep=True)
    lever.generation.hard_grid = True
    assert config_hash(explicit_off) == base  # earlier hashes stay valid
    assert config_hash(lever) != base


def test_config_hash_follows_the_deciding_quotes_rule_only_when_on(settings: Settings) -> None:
    from evals.runner import config_hash

    assert settings.generation.deciding_quotes  # on by default (C-55)
    off = settings.model_copy(deep=True)
    off.generation.deciding_quotes = False
    # Off leaves no trace, so runs made before the rule keep their hash (see the legacy test).
    assert config_hash(settings) != config_hash(off)


def test_report_counts_anchored_questions_by_difficulty() -> None:
    from evals.report import DocumentReport

    def question(difficulty: str, key: str, quote: str) -> dict[str, Any]:
        return {
            "type": "single",
            "difficulty": difficulty,
            "options": [key, "Autre réponse", "Troisième", "Quatrième"],
            "correct_indices": [0],
            "citations": [{"quote": quote, "supports_options": [0]}],
        }

    document = DocumentReport(
        id="d",
        language="fr",
        format="text",
        requested=4,
        delivered=4,
        questions=[
            question("easy", "Louis XVI", "Louis XVI règne depuis 1774."),
            question("easy", "Le roi Louis XVI", "Louis XVI règne depuis 1774."),
            question("easy", "Necker", "Louis XVI règne depuis 1774."),
            question("medium", "Le souverain", "Louis XVI règne depuis 1774."),
        ],
    )
    report = build_report(
        suite="mini",
        day=TODAY,
        config_hash="abcd1234",
        models={},
        prompt_versions={},
        documents=[document],
        judge_skipped=True,
    )
    assert report.totals.anchoring_by_difficulty == {
        "easy": {"questions": 3, "anchored": 2, "fully_anchored": 1},
        "medium": {"questions": 1, "anchored": 0, "fully_anchored": 0},
    }
    markdown = to_markdown(report)
    assert "## Anchoring of correct answers by difficulty" in markdown
    assert "| easy | 3 | 2 (66.7%) | 1 (33.3%) |" in markdown


def test_report_counts_level_features_by_difficulty() -> None:
    from evals.report import DocumentReport

    quote = "La prise de la Bastille le 14 juillet devient le symbole de la Révolution."

    def question(difficulty: str, stem: str, key: str) -> dict[str, Any]:
        return {
            "type": "single",
            "difficulty": difficulty,
            "stem": stem,
            "options": [key, "Autre réponse", "Troisième", "Quatrième"],
            "correct_indices": [0],
            "citations": [{"quote": quote, "supports_options": [0]}],
        }

    recorded = DocumentReport(
        id="d",
        language="fr",
        format="text",
        requested=3,
        delivered=3,
        questions=[
            # Copies "la prise de la bastille le": 5 words, names aside ("Bastille").
            question("medium", "Que symbolise la prise de la Bastille le 14 juillet ?", "Un tout"),
            question("medium", "Quel événement marque l'été 1789 ?", "Un assaut parisien"),
            question("hard", "Quel lien unit ces deux faits ?", "Une même cause"),
        ],
        answer_passages=[1, 1, 2],
    )
    older = recorded.model_copy(update={"id": "e", "answer_passages": []})
    report = build_report(
        suite="mini",
        day=TODAY,
        config_hash="abcd1234",
        models={},
        prompt_versions={},
        documents=[recorded, older],
        judge_skipped=True,
    )
    assert report.totals.level_features_by_difficulty == {
        "medium": {
            "questions": 4,
            "reworded": 2,
            "passages_known": 2,
            "one_passage": 2,
            "two_passages": 0,
        },
        "hard": {
            "questions": 2,
            "reworded": 2,
            "passages_known": 1,
            "one_passage": 0,
            "two_passages": 1,
        },
    }
    markdown = to_markdown(report)
    assert "## Level indicators (free)" in markdown
    assert "| medium | 4 | 2 (100.0%) | 0 (0.0%) | 2 (50.0%) |" in markdown
    assert "| hard | 2 | 0 (0.0%) | 1 (100.0%) | 2 (100.0%) |" in markdown


def test_reworded_reads_the_stem_and_every_correct_option() -> None:
    from evals.report import reworded

    quote = {"quote": "Le noyau contient l'ADN de la cellule.", "supports_options": [0, 1]}
    question = {
        "stem": "Que renferme le centre de commande ?",
        "options": ["Le matériel génétique", "contient l'ADN de la cellule", "C", "D"],
        "correct_indices": [0],
        "citations": [quote],
    }
    assert reworded(question)
    assert not reworded({**question, "correct_indices": [0, 1]})  # 5 words copied


def test_report_reads_runs_recorded_before_anchoring() -> None:
    report = build_report(
        suite="mini",
        day=TODAY,
        config_hash="abcd1234",
        models={},
        prompt_versions={},
        documents=[],
        judge_skipped=True,
    )
    data = report.model_dump(mode="json")
    del data["totals"]["anchoring_by_difficulty"]
    assert SuiteReport.model_validate(data).totals.anchoring_by_difficulty == {}
