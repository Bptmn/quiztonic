"""The plain-LLM baseline (evals/bench/baseline.py, DESIGN C-35), offline with scripted models."""

import json
from collections.abc import Sequence
from pathlib import Path

import pytest
from langchain_core.messages import BaseMessage
from pydantic import BaseModel
from typer.testing import CliRunner

import quiztonic.cli as cli_module
from evals.bench import baseline as bl
from evals.bench.ingestion import run_pin
from evals.bench.integrity import record
from evals.bench.manifest import Benchmark
from evals.replay import read_report
from quiztonic.config import Settings
from quiztonic.domain.options import QuizOptions
from quiztonic.generation.schemas import CriterionVerdict, OptionVerdict, Verification
from quiztonic.ingestion.sources import TextSource, ingest
from quiztonic.llm.port import ModelOutputError
from tests.support.fakes import FakeEmbeddings
from tests.support.service import CostedModel

PLACEHOLDER = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
SENTENCES = [
    "La photosynthèse transforme la lumière en énergie chimique dans les feuilles.",
    "Les chloroplastes contiennent la chlorophylle qui absorbe surtout le bleu et le rouge.",
    "La respiration cellulaire libère l'énergie stockée dans le glucose.",
    "Les stomates règlent les échanges de gaz entre la feuille et l'air.",
    "La sève brute monte des racines vers les feuilles par le xylème.",
    "La sève élaborée descend des feuilles vers les organes de réserve par le phloème.",
]
TEXT = " ".join(SENTENCES * 4)


def _settings() -> Settings:
    return Settings(_env_file=None, openrouter_api_key="sk-or-test", api_key_hashes=["0" * 64])


def _document_yaml(doc_id: str, split: str, count: int) -> str:
    return f"""  - id: {doc_id}
    split: {split}
    title: "Document {doc_id}"
    language: fr
    domain: "test"
    genre: course
    level: "lycée"
    license: "CC0-1.0"
    attribution: "Écrit pour les tests"
    source_url: null
    published: "2026-12"
    contamination: C0
    tuning_exposed: false
    origin: "tests"
    main: {{path: documents/{doc_id}/text.txt, format: text, sha256: {PLACEHOLDER}, bytes: 1}}
    options: {{count: {count}, seed: 3, difficulty: {{easy: 0.5, medium: 0.5, hard: 0.0}}}}
"""


@pytest.fixture
def bench(tmp_path: Path) -> Benchmark:
    folder = tmp_path / "datasets" / "bench-v1"
    for doc_id in ("a", "b", "c"):
        (folder / "documents" / doc_id).mkdir(parents=True)
        (folder / "documents" / doc_id / "text.txt").write_text(TEXT, encoding="utf-8")
    documents = "".join(_document_yaml(d, "dev", 2) for d in ("a", "b")) + _document_yaml(
        "c", "test", 2
    )
    (folder / "manifest.yaml").write_text(
        f"""kind: quiztonic-bench
name: bench-v1
version: 1.0.0
frozen: 2026-12-03
description: "Benchmark de test"
contamination_reference: "2026-06"
default_seed: 12
tiers:
  smoke: [a]
test_reads_per_version: 2
gates:
  regressions:
    delivery_rate: {{direction: higher, threshold: 0.03}}
components: {{}}
documents:
{documents}""",
        encoding="utf-8",
    )
    (folder / "README.md").write_text("# Test\n", encoding="utf-8")
    record(Benchmark(folder))
    return Benchmark(folder)


def _question(
    stem: str = "Quel tissu conduit la sève brute vers les feuilles ?",
    *,
    options: Sequence[str] = ("Le xylème", "Le phloème", "Le stomate", "Le chloroplaste"),
    key: Sequence[int] = (0,),
    quote: str = SENTENCES[4],
    difficulty: str = "easy",
) -> bl.BaselineQuestion:
    return bl.BaselineQuestion(
        type="single",
        difficulty=difficulty,  # type: ignore[arg-type]
        stem=stem,
        options=list(options),
        correct_indices=list(key),
        explanation="Le xylème conduit la sève brute.",
        citations=[bl.BaselineCitation(quote=quote, supports_options=list(key))],
    )


def _document() -> object:
    return ingest(TextSource(text=TEXT, format="plain"), _settings().limits)


def test_grade_applies_the_product_prechecks_to_the_whole_text() -> None:
    document = _document()
    good = bl.grade(_question(), document, "fr")  # type: ignore[arg-type]
    assert good.failure is None and good.usable and len(good.citations) == 1
    assert document.text[good.citations[0].char_start : good.citations[0].char_end] == SENTENCES[4]  # type: ignore[attr-defined]

    invented = bl.grade(_question(quote="Le xylème est un tissu mort."), document, "fr")  # type: ignore[arg-type]
    assert invented.failure is not None and invented.failure.code == "citation_not_found"
    assert invented.usable and invented.citations == []

    three = bl.grade(_question(options=("A", "B", "C")), document, "fr")  # type: ignore[arg-type]
    assert three.failure is not None and three.failure.code == "options_invalid"
    assert not three.usable

    inverted = bl.grade(
        _question(stem="Lequel de ces tissus ne conduit pas la sève brute ?"),
        document,  # type: ignore[arg-type]
        "fr",
    )
    assert inverted.failure is not None and inverted.failure.code == "negated_stem"
    assert inverted.usable


def test_the_prompt_asks_for_the_tier_mix_and_carries_the_whole_document() -> None:
    options = QuizOptions(count=10, types={"single": 0.7, "multiple": 0.3})
    messages = bl.baseline_messages("Texte entier du document.", options, "fr")
    system, user = str(messages[0].content), str(messages[1].content)
    assert "exactly 10 questions in fr" in system
    assert "3 easy, 5 medium, 2 hard" in system and "7 single, 3 multiple" in system
    assert "<document>\nTexte entier du document.\n</document>" in user
    assert len(bl.prompt_version()) == 12


def test_arm_parsing_and_context_window() -> None:
    arm = bl.Arm.parse("google/gemini-x@low")
    assert (arm.model, arm.reasoning, arm.slug) == ("google/gemini-x", "low", "google-gemini-x@low")
    assert bl.Arm.parse("openai/gpt-x").reasoning is None
    assert bl.fits("x" * 3000, 10, None)
    assert not bl.fits("x" * 30_000, 10, 5_000)
    assert bl.fits("x" * 3000, 2, 100_000)


def _row(price_in: float, price_out: float, context: int, reasoning: bool) -> dict[str, object]:
    return {
        "id": "m/x",
        "context_length": context,
        "pricing": {"prompt": str(price_in), "completion": str(price_out)},
        "supported_parameters": ["structured_outputs", *(["reasoning"] if reasoning else [])],
    }


def test_the_baseline_pin_names_no_ocr_pages(
    bench: Benchmark, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A file the product would send to OCR: the product's pin names the OCR pages, the
    # baseline's does not, since it reads with ``ingest`` (text layer only).
    monkeypatch.setattr(
        "evals.bench.ingestion.fingerprint",
        lambda bench, file, settings: {"text_sha256": "abc", "ocr_pages": [1]},
    )
    prepared = bl.prepare(bench, "dev", _settings())
    product = run_pin(bench, [p.document for p in prepared], _settings())
    assert all("+ocr:" in value for value in product.texts.values())
    assert set(bl.read_pin(bench, prepared, _settings()).texts.values()) == {"abc"}


def test_estimate_counts_tokens_prices_unfit_documents_and_reasoning(bench: Benchmark) -> None:
    prepared = bl.prepare(bench, "dev", _settings())
    arm = bl.Arm.parse("m/x")
    plain = bl.estimate_arm(arm, prepared, _row(1e-6, 2e-6, 1_000_000, False), judge_sample=3)
    assert plain.documents == 2 and plain.unfit == []
    assert plain.output_tokens == 2 * 2 * bl.OUTPUT_TOKENS_PER_QUESTION
    assert plain.generation_usd == pytest.approx(
        plain.input_tokens * 1e-6 + plain.output_tokens * 2e-6
    )
    assert plain.judge_usd == pytest.approx(3 * bl.JUDGE_USD_PER_QUESTION)
    thinking = bl.estimate_arm(arm, prepared, _row(1e-6, 2e-6, 1_000_000, True), judge_sample=0)
    assert thinking.output_tokens == plain.output_tokens * bl.REASONING_OUTPUT_FACTOR
    off = bl.estimate_arm(bl.Arm.parse("m/x@none"), prepared, _row(1e-6, 2e-6, 10**6, True), 0)
    assert off.output_tokens == plain.output_tokens
    tiny = bl.estimate_arm(arm, prepared, _row(1e-6, 2e-6, 500, False), judge_sample=0)
    assert tiny.unfit == ["a", "b"] and tiny.generation_usd == 0
    absent = bl.estimate_arm(arm, prepared, None, judge_sample=3)
    assert not absent.found and absent.total_usd == 0
    markdown = bl.estimate_markdown(
        [plain, absent], tier="dev", judge_sample=3, quiztonic_judge=True
    )
    assert "absent du catalogue" in markdown and "**Total :" in markdown
    assert bl.catalog_problem(None, arm) is not None
    assert bl.catalog_problem({"supported_parameters": []}, arm) is not None
    assert bl.catalog_problem(_row(0, 0, 1, False), arm) is None


async def test_run_baseline_grades_each_answer_and_writes_a_readable_run(
    bench: Benchmark, tmp_path: Path
) -> None:
    def script(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> BaseModel | Exception:
        if "document:b" in tags:
            return ModelOutputError("not json")
        return bl.BaselineQuiz(
            questions=[
                _question(),
                _question(
                    stem="Quel pigment absorbe surtout le bleu et le rouge ?",
                    options=("La chlorophylle", "Le carotène", "Le glucose", "Le xylème"),
                    quote="Les chloroplastes contiennent la chlorophylle inventée.",
                    difficulty="medium",
                ),
                _question(stem="Une question de trop ?"),
            ]
        )

    model = CostedModel("m/x", script, bl.TASK)
    prepared = bl.prepare(bench, "dev", _settings())
    run = await bl.run_baseline(
        bench=bench,
        tier="dev",
        prepared=prepared,
        ingestion=run_pin(bench, [p.document for p in prepared], _settings()),
        arm=bl.Arm.parse("m/x"),
        model=model,  # type: ignore[arg-type]
        context_length=None,
        temperature=0.7,
        budget_usd=1.0,
        concurrency=2,
        timeout_s=5.0,
        retries=0,
    )
    assert len(model.calls) == 2 and run.unfit == {}
    a, b = run.report.documents
    assert (a.id, a.delivered, a.requested) == ("a", 2, 2)
    assert a.metrics["returned"] == 3 and a.metrics["contract_rate"] == 0.5
    assert a.metrics["citations_valid"] == 0.5 and a.metrics["mix_matches"] == 0.0
    assert a.rejections == {"citation_not_found": 1}
    assert a.metrics["correct_first_option_rate"] == 1.0
    assert b.error == "ModelOutputError" and b.delivered == 0
    assert run.spent_usd == pytest.approx(0.001)  # the double costs answered calls only

    path = bl.write_run(bench, run, bl.Arm.parse("m/x"), results_dir=tmp_path / "results")
    stored = path.with_suffix(".json")
    assert read_report(stored).totals.delivered == 2  # answer-check and the judge read it as is
    assert "`m/x`" in path.read_text(encoding="utf-8")
    summary = bl.summarize(bl.BaselineRun.model_validate_json(stored.read_text()), "base")
    assert summary.contract == 1 and summary.citations_valid == 0.5
    assert summary.failed_documents == 1 and summary.kind == "baseline"


async def test_unfit_documents_are_not_sent(bench: Benchmark) -> None:
    model = CostedModel("m/x", lambda *_: ModelOutputError("unused"), bl.TASK)
    prepared = bl.prepare(bench, "dev", _settings())
    run = await bl.run_baseline(
        bench=bench,
        tier="dev",
        prepared=prepared,
        ingestion=run_pin(bench, [p.document for p in prepared], _settings()),
        arm=bl.Arm.parse("m/x"),
        model=model,  # type: ignore[arg-type]
        context_length=100,
        temperature=0.7,
        budget_usd=1.0,
        concurrency=1,
        timeout_s=5.0,
    )
    assert model.calls == [] and run.unfit == {"a": "context_window", "b": "context_window"}


def _report_with_questions(per_document: dict[str, int]) -> object:
    from evals.report import DocumentReport, build_report

    question = bl.to_question(1, bl.grade(_question(), _document(), "fr"))  # type: ignore[arg-type]
    docs = [
        DocumentReport(
            id=doc,
            language="fr",
            format="text",
            requested=n,
            delivered=n,
            questions=[question.model_dump(mode="json") for _ in range(n)],
        )
        for doc, n in per_document.items()
    ]
    from datetime import date

    return build_report(
        suite="s",
        day=date(2026, 12, 4),
        config_hash="x",
        models={},
        prompt_versions={},
        documents=docs,
    )


def test_the_judge_sample_spreads_over_documents_and_is_reproducible() -> None:
    report = _report_with_questions({"a": 5, "b": 1, "c": 3})
    drawn = bl.draw_sample(report, 3, seed=1)  # type: ignore[arg-type]
    assert sorted(doc for doc, _ in drawn) == ["a", "b", "c"]
    assert drawn == bl.draw_sample(report, 3, seed=1)  # type: ignore[arg-type]
    assert len(bl.draw_sample(report, 50, seed=1)) == 9  # type: ignore[arg-type]
    assert len(set(bl.draw_sample(report, 9, seed=2))) == 9  # type: ignore[arg-type]


async def test_judge_sample_grades_the_drawn_questions(tmp_path: Path) -> None:
    report = _report_with_questions({"a": 2})
    source = tmp_path / "run.json"
    source.write_text(json.dumps({"pins": {}, "report": report.model_dump(mode="json")}))  # type: ignore[attr-defined]

    def verdict(passed: bool) -> CriterionVerdict:
        return CriterionVerdict(passed=passed, rationale="r")

    def script(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> BaseModel | Exception:
        return Verification(
            options=[
                OptionVerdict(
                    index=i,
                    status="correct" if i == 0 else "incorrect",
                    evidence_passage_ids=[],
                    rationale="r",
                )
                for i in range(4)
            ],
            faithfulness=verdict(True),
            distractors_plausible=verdict(True),
            difficulty_matches=verdict(False),
            self_contained=verdict(True),
        )

    sample = await bl.judge_sample(
        source=source,
        documents={"a": _document()},  # type: ignore[dict-item]
        judge=CostedModel("google/judge", script, "judge"),  # type: ignore[arg-type]
        embeddings=FakeEmbeddings(),
        size=5,
        seed=0,
        budget_usd=1.0,
        concurrency=2,
    )
    assert len(sample.questions) == 2
    assert sample.rate("key_exact") == (2, 2) and sample.rate("difficulty_matches") == (0, 2)


def test_the_comparison_table_names_each_system(bench: Benchmark) -> None:
    from evals.bench.run import BenchRun

    report = _report_with_questions({"a": 2})
    quiztonic = BenchRun.model_construct(pins=object(), report=report)
    summary = bl.summarize(quiztonic, "qt")
    assert summary.kind == "quiztonic" and summary.contract == 2 and summary.ingestion is None
    table = bl.to_markdown([summary], answers={"qt": 0.75})
    assert "QuizTonic" in table and "75.0 %" in table and "non épinglé" in table


def test_baseline_command_refuses_the_test_split_and_runs_dry(
    bench: Benchmark, monkeypatch: pytest.MonkeyPatch
) -> None:
    result = CliRunner().invoke(
        cli_module.app, ["bench", "baseline", "--tier", "test", "--dry-run"]
    )
    assert result.exit_code == 2 and "milestones" in result.output

    async def catalog() -> list[dict[str, object]]:
        return [{**_row(1e-7, 5e-7, 10**6, False), "id": "m/x"}]

    monkeypatch.setattr(bl, "fetch_catalog", catalog)
    monkeypatch.setattr("quiztonic.cli.measure.baseline.load_bench", lambda name: bench)
    dry = CliRunner().invoke(
        cli_module.app, ["bench", "baseline", "--tier", "dev", "--dry-run", "--model", "m/x"]
    )
    assert dry.exit_code == 0, dry.output
    assert "`m/x`" in dry.output and "**Total :" in dry.output
    refused = CliRunner().invoke(
        cli_module.app, ["bench", "baseline", "--tier", "dev", "--model", "m/y", "--dry-run"]
    )
    assert refused.exit_code == 2 and "not in the OpenRouter catalog" in refused.output
