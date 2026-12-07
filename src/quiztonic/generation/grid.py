"""Grid precheck of hard questions (setting ``hard_grid``, DESIGN C-new, PRD Q-15).

A hard question combines two facts from two distinct passages, but in nine cases out of ten one
passage alone rules out every distractor (docs/research/DIFFICULTY_LEVELS.md section 7). With
``hard_grid`` the generator fills a grid before the question: fact A and fact B with their
passages, the conclusion they give together, and for each distractor whether fact A alone and
fact B alone rule it out. This check reads the grid, for free: each fact must leave at least
one distractor standing, so that neither passage alone is enough to choose.

The grid is the generator's own declaration: the check makes the model plan the crossed
distractors and keeps its plan consistent with the question, it cannot prove the plan true.
"""

from collections.abc import Sequence

from quiztonic.domain.document import Document
from quiztonic.domain.quiz import Citation
from quiztonic.generation.checks import Failure, key_passage_ids
from quiztonic.generation.planner import distinct_passage_count
from quiztonic.generation.schemas import CandidateQuestion, HardCandidateQuestion


def _normalized(text: str) -> str:
    return " ".join(text.split()).casefold()


def _fail(detail: str) -> Failure:
    return Failure("hard_grid", detail)


def hard_grid(
    candidate: CandidateQuestion, document: Document, citations: Sequence[Citation]
) -> Failure | None:
    """Why the grid of a hard candidate does not make both passages needed, or ``None``.

    Runs after ``precheck``, on resolved citations: every passage id there exists.
    """
    if not isinstance(candidate, HardCandidateQuestion):
        return _fail("a hard question starts with its grid (fact_a, fact_b, bridge, plan)")
    ids = (candidate.fact_a.passage_id, candidate.fact_b.passage_id)
    known = {passage.id for passage in document.passages}
    if not set(ids) <= known:
        missing = ", ".join(pid for pid in ids if pid not in known)
        return _fail(f"the grid names a passage that does not exist ({missing})")
    if distinct_passage_count([document.passage(pid) for pid in ids]) < 2:
        return _fail(
            f"fact_a ({ids[0]}) and fact_b ({ids[1]}) come from the same passage or from "
            "overlapping neighbours: take fact B from a passage that does not overlap fact A's "
            "(a related passage, or a main passage whose id differs by at least 2)"
        )
    pairs = [(c.passage_id, c.supports_options) for c in citations]
    key_ids = set(key_passage_ids(pairs, candidate.correct_indices))
    uncited = [pid for pid in ids if pid not in key_ids]
    if uncited:
        return _fail(
            f"the passage of each grid fact must be cited as supporting the correct option; "
            f"{', '.join(uncited)} is not"
        )
    key = set(candidate.correct_indices)
    distractors = [_normalized(o) for i, o in enumerate(candidate.options) if i not in key]
    planned = [_normalized(entry.option) for entry in candidate.distractor_plan]
    if sorted(planned) != sorted(distractors):
        return _fail(
            "distractor_plan must list each distractor once, with its exact text as in the "
            "options, and nothing else"
        )
    plan = candidate.distractor_plan
    if all(entry.ruled_out_by_fact_a for entry in plan):
        return _fail(
            "fact A alone rules out every distractor, so a reader of fact A's passage needs "
            "nothing else: at least one distractor must agree with fact A and be wrong only "
            "because of fact B"
        )
    if all(entry.ruled_out_by_fact_b for entry in plan):
        return _fail(
            "fact B alone rules out every distractor, so a reader of fact B's passage needs "
            "nothing else: at least one distractor must agree with fact B and be wrong only "
            "because of fact A"
        )
    return None
