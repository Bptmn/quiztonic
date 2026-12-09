"""Replay of a guess check with distractor revision on the delivered questions of a recorded run.

Measures candidate fix B of docs/research/guessability.md without touching the product:

1. critic: the verification-family model reads each delivered question WITHOUT the document
   (prompt docs/research/prompts/guess_critic.md), answers it and lists the options it rules out
   by common sense, the stem's wording or form;
2. flag: a question is flagged when the critic answers it exactly AND rules out at least one
   incorrect option, or names a form cue (stem echo, most specific, convergence);
3. revise: the generation model rewrites only the weak options of a flagged question (prompt
   docs/research/prompts/guess_revise.md), keeping the correct options, their order and the
   citations, with the cited passages and their neighbours as source.

It writes, in --out-dir, the critic outcomes, two run-shaped reports (the flagged originals and
their revisions, the latter to replay through the production verifier with
`quiztonic replay-verifier` and both to measure with `quiztonic answer-check`) and the cost and
latency of each call. Paid: every model call goes through OpenRouter under --budget-usd.

    uv run --env-file <main checkout>/.env python docs/research/scripts/guess_revise.py \
        --run evals/results/bench-v1/runs/2026-12-03_dev_4627ea8a_nojudge_r1.json \
        --budget-usd 0.35 --out-dir <dir>
"""

import argparse
import asyncio
import json
import sys
import time
from pathlib import Path
from string import Template
from typing import Any, Literal

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from pydantic import BaseModel

sys.path.insert(0, str(Path.cwd()))

from evals.replay import read_report, recorded_documents, run_budgeted
from evals.runner import DATASETS_DIR, tracked
from quiztonic.cli.measure.common import eval_settings
from quiztonic.domain.document import Document
from quiztonic.domain.errors import QuizTonicError
from quiztonic.generation.assemble import MULTIPLE_SUFFIX
from quiztonic.generation.generator import format_passage
from quiztonic.llm.costs import CostTracker
from quiztonic.llm.port import ModelOutputError, StructuredModel

PROMPTS = Path("docs/research/prompts")
SEPARATOR = "\n---USER---\n"
EliminationCue = Literal[
    "stem_mismatch", "implausible", "logic", "absolute", "odd_one_out", "general_knowledge"
]
AnswerCue = Literal["only_left", "stem_echo", "most_specific", "convergence", "knowledge", "guess"]
FORM_CUES = {"stem_echo", "most_specific", "convergence"}


class Elimination(BaseModel):
    index: int
    cue: EliminationCue
    reason: str


class Critique(BaseModel):
    eliminable: list[Elimination]
    answer: list[int]
    answer_cue: AnswerCue


class Revision(BaseModel):
    stem: str
    options: list[str]
    explanation: str


def render(name: str, **variables: str) -> list[BaseMessage]:
    system, _, user = (PROMPTS / f"{name}.md").read_text(encoding="utf-8").partition(SEPARATOR)
    return [
        SystemMessage(Template(system.strip()).substitute(variables)),
        HumanMessage(Template(user.strip()).substitute(variables)),
    ]


def bare_stem(question: dict[str, Any], language: str) -> str:
    stem: str = question["stem"]
    suffix = MULTIPLE_SUFFIX.get(language, "")  # type: ignore[call-overload]
    return stem.removesuffix(suffix) if question["type"] == "multiple" and suffix else stem


def numbered(options: list[str]) -> str:
    return "\n".join(f"{index}) {option}" for index, option in enumerate(options))


def context_passages(document: Document, question: dict[str, Any]) -> str:
    """Cited passages and their neighbours, in document order."""
    order = [p.id for p in document.passages]
    wanted: set[str] = set()
    for citation in question["citations"]:
        position = order.index(citation["passage_id"])
        wanted.update(order[max(0, position - 1) : position + 2])
    return "\n\n".join(format_passage(document, pid) for pid in order if pid in wanted)


def findings_text(critique: Critique, key: set[int]) -> str:
    lines = [
        f"- option {e.index} ({e.cue}): {e.reason}"
        for e in critique.eliminable
        if e.index not in key
    ]
    if critique.answer_cue in FORM_CUES:
        lines.append(f"- the correct option stands out ({critique.answer_cue})")
    return "\n".join(lines)


def is_flagged(critique: Critique, key: list[int]) -> bool:
    exact = sorted(set(critique.answer)) == sorted(key)
    weak = [e for e in critique.eliminable if e.index not in key]
    return exact and (bool(weak) or critique.answer_cue in FORM_CUES)


async def call(
    model: StructuredModel, messages: list[BaseMessage], schema: type[BaseModel], tag: str
) -> tuple[Any, float, str | None]:
    """One call with one retry on failure; the time is that of the last try."""
    error: str | None = None
    for _ in range(2):
        started = time.monotonic()
        try:
            result = await model.ainvoke(messages, schema, timeout_s=60.0, tags=[f"task:{tag}"])
        except (ModelOutputError, TimeoutError, QuizTonicError) as exc:
            error = type(exc).__name__
            continue
        return result, time.monotonic() - started, None
    return None, time.monotonic() - started, error


async def main_async(args: argparse.Namespace) -> None:
    from quiztonic.wiring import open_wiring

    wrapper = json.loads(args.run.read_text(encoding="utf-8"))
    report = wrapper["report"]
    items = [
        (document, question)
        for document in report["documents"]
        for question in document["questions"]
    ][: args.limit]
    settings = eval_settings()
    documents = recorded_documents(
        [read_report(args.run)],
        [d["id"] for d in report["documents"] if d["questions"]],
        "bench-v1",
        settings,
        DATASETS_DIR,
    )
    tracker = CostTracker()
    critiques: dict[int, dict[str, Any]] = {}
    revisions: dict[int, dict[str, Any]] = {}

    async with open_wiring(settings) as wiring:
        critic, author = wiring.models.verification, wiring.models.generation

        async def critique_one(index: int) -> None:
            document, question = items[index]
            messages = render(
                "guess_critic",
                question_type=question["type"],
                question="Stem: "
                + bare_stem(question, document["language"])
                + "\nOptions:\n"
                + numbered(question["options"]),
            )
            result, seconds, error = await call(critic, messages, Critique, "guess_critic")
            critiques[index] = {
                "critique": result.model_dump() if result else None,
                "seconds": seconds,
                "error": error,
                "flagged": bool(result) and is_flagged(result, question["correct_indices"]),
            }

        with tracked(tracker):
            await run_budgeted(
                len(items),
                critique_one,
                tracker=tracker,
                budget_usd=args.budget_usd if args.critic_only else args.budget_usd * 0.3,
                concurrency=args.concurrency,
            )
        critic_cost = tracker.breakdown().total_usd
        flagged = [i for i in sorted(critiques) if critiques[i]["flagged"]]
        if args.critic_only:
            flagged = []

        async def revise_one(position: int) -> None:
            index = flagged[position]
            document, question = items[index]
            key = question["correct_indices"]
            critique = Critique.model_validate(critiques[index]["critique"])
            stem = bare_stem(question, document["language"])
            messages = render(
                "guess_revise",
                language=document["language"],
                question_type=question["type"],
                stem=stem,
                options=numbered(question["options"]),
                key=", ".join(str(k) for k in key),
                explanation=question["explanation"],
                findings=findings_text(critique, set(key)),
                passages=context_passages(documents[document["id"]], question),
            )
            result, seconds, error = await call(author, messages, Revision, "guess_revise")
            record: dict[str, Any] = {"seconds": seconds, "error": error, "restored_keys": 0}
            if result is not None and len(result.options) == 4:
                options = list(result.options)
                for k in key:  # the key must survive verbatim
                    if options[k] != question["options"][k]:
                        options[k] = question["options"][k]
                        record["restored_keys"] += 1
                suffix = question["stem"][len(stem) :]
                record["question"] = {
                    **question,
                    "stem": result.stem + suffix,
                    "options": options,
                    "explanation": result.explanation,
                }
            elif result is not None:
                record["error"] = "wrong_option_count"
            revisions[index] = record

        with tracked(tracker):
            await run_budgeted(
                len(flagged),
                revise_one,
                tracker=tracker,
                budget_usd=args.budget_usd - critic_cost,
                concurrency=args.concurrency,
            )

    breakdown = tracker.breakdown()
    out = args.out_dir
    out.mkdir(parents=True, exist_ok=True)
    stem = args.run.stem
    meta = [
        {
            "index": i,
            "document": items[i][0]["id"],
            "question": items[i][1]["id"],
            "type": items[i][1]["type"],
            "difficulty": items[i][1]["difficulty"],
            **critiques.get(i, {"critique": None, "error": "not_run", "flagged": False}),
            "revision": {k: v for k, v in revisions.get(i, {}).items() if k != "question"},
            "revised": "question" in revisions.get(i, {}),
        }
        for i in range(len(items))
    ]
    (out / f"{stem}_guess-critic.json").write_text(
        json.dumps(
            {
                "source": stem,
                "critic_model": critic.model_id,
                "author_model": author.model_id,
                "spent_usd": breakdown.total_usd,
                "by_task": {k: v.model_dump() for k, v in breakdown.by_task.items()},
                "items": meta,
            },
            ensure_ascii=False,
            indent=1,
        ),
        encoding="utf-8",
    )

    def subset(name: str, pick: dict[int, dict[str, Any]]) -> None:
        documents_out = []
        for document in report["documents"]:
            questions = [
                pick[i] for i, (d, _) in enumerate(items) if d["id"] == document["id"] and i in pick
            ]
            documents_out.append({**document, "slots": [], "questions": questions})
        payload = {**wrapper, "report": {**report, "documents": documents_out}}
        (out / f"{stem}_{name}.json").write_text(json.dumps(payload, ensure_ascii=False), "utf-8")

    revised = {i: r["question"] for i, r in revisions.items() if "question" in r}
    subset("guess-revised", revised)
    subset("guess-originals", {i: items[i][1] for i in revised})
    print(
        f"critic {len(critiques)} calls, flagged {len(flagged)}, revised {len(revised)}, "
        f"spent {breakdown.total_usd:.4f} USD -> {out}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--budget-usd", type=float, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--concurrency", type=int, default=8)
    parser.add_argument("--limit", type=int, default=None, help="First N questions (smoke test).")
    parser.add_argument(
        "--critic-only", action="store_true", help="Run the critic, revise nothing."
    )
    asyncio.run(main_async(parser.parse_args()))


if __name__ == "__main__":
    main()
