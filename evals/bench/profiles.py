"""Run-level request profiles of the quality bench (DESIGN C-39).

The frozen manifest fixes the request options of each document: count, difficulty and type
mix, focus, seed. Most documents mix 20 to 30 % easy questions with about 30 % ``multiple``
ones. A profile overrides the difficulty and type mix of every document for a whole run and
keeps the rest (count, focus, language, seed), so the quality phase can measure one kind of
question at a time without editing the frozen folder. ``mixed`` is the manifest as is.

A run records its profile (``Pins.profile``) and its report says which; runs recorded before
profiles existed read as ``mixed``. ``quality compare``, the replays and ``baseline-compare``
refuse to mix profiles: the questions asked differ, so the runs do not measure the same thing.

A profile's definition never changes once a run used it (``tests/unit/test_bench_profiles.py``
pins them): another mix is another name. Adding one, say ``medium-single``, is one entry in
``PROFILES`` and one in the CLI's ``ProfileName``.
"""

from pydantic import BaseModel, ConfigDict

from quiztonic.domain.options import Difficulty, QuestionType, QuizOptions

MIXED = "mixed"


class RequestProfile(BaseModel):
    """Overrides applied to every document's options; ``None`` keeps the manifest's value."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    name: str
    # French, for the run report and HISTORY.md.
    label: str
    difficulty: dict[Difficulty, float] | None = None
    types: dict[QuestionType, float] | None = None

    def apply(self, options: QuizOptions) -> QuizOptions:
        """``options`` with this profile's mix; count, focus, language and seed are kept."""
        update: dict[str, object] = {}
        if self.difficulty is not None:
            update["difficulty"] = self.difficulty
        if self.types is not None:
            update["types"] = self.types
        if not update:
            return options
        # Validated again, so a profile can never produce options the API would refuse.
        return QuizOptions.model_validate({**options.model_dump(by_alias=True), **update})


PROFILES: dict[str, RequestProfile] = {
    MIXED: RequestProfile(
        name=MIXED,
        label="options du manifeste telles quelles (difficultés et types mêlés)",
    ),
    "easy-single": RequestProfile(
        name="easy-single",
        label="toutes les questions faciles, à réponse unique",
        difficulty={"easy": 1.0},
        types={"single": 1.0},
    ),
    "medium-single": RequestProfile(
        name="medium-single",
        label="toutes les questions moyennes, à réponse unique",
        difficulty={"medium": 1.0},
        types={"single": 1.0},
    ),
    "hard-single": RequestProfile(
        name="hard-single",
        label="toutes les questions difficiles, à réponse unique",
        difficulty={"hard": 1.0},
        types={"single": 1.0},
    ),
}


def get_profile(name: str) -> RequestProfile:
    """The profile ``name``; ``ValueError`` naming the known ones otherwise."""
    try:
        return PROFILES[name]
    except KeyError:
        known = ", ".join(PROFILES)
        raise ValueError(f"unknown request profile {name!r} (known: {known})") from None


def profile_of(raw: object) -> str:
    """Profile of a stored run JSON (parsed): ``pins.profile``, ``mixed`` when absent.

    Suite reports without pins (the retired eval suites) and baseline runs, which use the
    manifest's options, read as ``mixed`` too.
    """
    if isinstance(raw, dict):
        pins = raw.get("pins")
        if isinstance(pins, dict):
            value = pins.get("profile")
            if isinstance(value, str):
                return value
    return MIXED


def describe(name: str) -> str:
    """One French line for a report header: the name and what it asks."""
    profile = PROFILES.get(name)
    label = profile.label if profile is not None else "profil inconnu de ce code"
    return f"`{name}` ({label})"
