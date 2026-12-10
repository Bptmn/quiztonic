"""Application settings (docs/configuration.md).

Sources, first one wins: arguments given in code, ``QUIZTONIC_*`` environment variables, ``.env``,
the optional ``quiztonic.toml``, then the defaults written here (C-68). Every setting has a
working default except the OpenRouter key. The credentials (the OpenRouter key, the client key
hashes, the instance password) are refused by the TOML file: it holds settings people copy and
share, never secrets. Model families are
checked at startup: a generator and verifier of the same family would share blind spots, which
defeats the second check (D7).
"""

import os
import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Any, Literal, Self

from pydantic import (
    AliasChoices,
    BaseModel,
    ConfigDict,
    Field,
    SecretStr,
    field_validator,
    model_validator,
)
from pydantic.fields import FieldInfo
from pydantic_core import PydanticCustomError
from pydantic_settings import (
    BaseSettings,
    NoDecode,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
    TomlConfigSettingsSource,
)

from quiztonic.domain.sessions import MIN_PASSWORD_CHARS
from quiztonic.observability.logging import LogFormat


def model_family(model_id: str) -> str:
    """Return the provider prefix of a model id (the part before the first ``/``)."""
    return model_id.split("/", 1)[0]


_SHA256_HEX = re.compile(r"[0-9a-f]{64}")


def _split_commas(value: object) -> object:
    """Read a comma-separated variable as a list; anything else goes to pydantic unchanged."""
    if isinstance(value, str):
        return [item.strip() for item in value.split(",") if item.strip()]
    return value


class _NestedSettings(BaseModel):
    """A group of settings read from ``QUIZTONIC_<GROUP>__<NAME>`` (docs/configuration.md).

    An unknown name fails at startup (``QUIZTONIC_MODELS__GENERATON``) instead of leaving the
    default in use without a word. pydantic-settings passes every variable under a known group to
    that group's model, so ``extra="forbid"`` here is what catches it; a misspelled group name
    (``QUIZTONIC_MODLES__GENERATION``) matches no field and stays ignored, as pydantic-settings
    documents for any unknown top-level name.
    """

    model_config = ConfigDict(extra="forbid")


class ModelSettings(_NestedSettings):
    """OpenRouter model id per task (``QUIZTONIC_MODELS__<TASK>``); the judge serves the
    measurements only."""

    generation: str = "anthropic/claude-haiku-5.5"
    verification: str = "openai/gpt-oss-120b"
    embeddings: str = "openai/text-embedding-3-small"
    judge: str = "google/gemini-4-hydrogen"
    # Blind check of undetermined options (docs/verification.md#blind-check): a third family, unlike
    # both the generator and the verifier (evals/results/UNDETERMINED.md).
    blind: str = "deepseek/deepseek-v4-flash-0731"
    # OCR of pages without a usable text layer (PDF, images, slides; docs/ingestion.md#pdf,
    # C-36): any family, as long as the model reads images (checked against the catalog at startup).
    ocr: str = "google/gemini-3.1-flash-lite"


def family_errors(models: ModelSettings) -> list[str]:
    """Family clashes between the generation, verification and blind-check models (D7).

    The blind solver judges the options the verifier could not determine, without the key: from
    the generator's family it would share the blind spot that let it write the distractor, and
    from the verifier's family the one that left the option undetermined.
    """
    generator = model_family(models.generation)
    verifier = model_family(models.verification)
    blind = model_family(models.blind)
    errors: list[str] = []
    if generator == verifier:
        errors.append(f"generation and verification models share the same family ({generator!r})")
    if blind in (generator, verifier):
        errors.append(
            f"the blind-check model must not share a family with the generation or "
            f"verification model ({blind!r})"
        )
    return errors


ReasoningEffort = Literal["none", "minimal", "low", "medium", "high", "xhigh", "max"]


class ReasoningSettings(_NestedSettings):
    """Per-task OpenRouter reasoning effort; unset keeps the model's own default.

    The blind solver defaults to ``low``, the effort measured in evals/results/UNDETERMINED.md.
    """

    generation: ReasoningEffort | None = None
    verification: ReasoningEffort | None = None
    judge: ReasoningEffort | None = None
    blind: ReasoningEffort | None = "low"
    ocr: ReasoningEffort | None = None

    @field_validator("generation", "verification", "judge", "blind", "ocr", mode="before")
    @classmethod
    def _blank_means_unset(cls, value: object) -> object:
        """An empty variable (``QUIZTONIC_REASONING__X=``) keeps the model's default."""
        if isinstance(value, str) and not value.strip():
            return None
        return value


class Limits(_NestedSettings):
    """Input bounds (N-14): a source above one of them is refused before any model call."""

    max_file_mb: int = Field(default=20, ge=1)
    max_pages: int = Field(default=100, ge=1)
    max_chars: int = Field(default=250_000, ge=1)
    min_chars: int = Field(default=500, ge=0)
    # Pages sent to OCR in one request (F-35): above it, pages without a usable text layer get
    # a 413 before any spend (docs/ingestion.md#caps).
    max_ocr_pages: int = Field(default=30, ge=1)
    # ZIP-based files (Word, PowerPoint, OpenDocument, EPUB), checked before any parsing (N-14,
    # docs/ingestion.md#caps): the entries, the bytes decompressed (counted while reading) and the
    # compression ratio of an entry above 1 MiB decompressed. Above any of them, 413
    # payload_too_large.
    max_archive_entries: int = Field(default=2000, ge=1)
    max_archive_mb: int = Field(default=100, ge=1)
    max_archive_ratio: int = Field(default=100, ge=1)

    @model_validator(mode="after")
    def _min_below_max(self) -> Self:
        if self.min_chars > self.max_chars:
            raise ValueError("min_chars must not be greater than max_chars")
        return self


class GenerationSettings(_NestedSettings):
    """Graph budgets and quality levers (docs/architecture.md#the-graph, docs/generation.md
    and docs/verification.md).

    ``deadline_s`` bounds a whole request. ``attempt_budget_factor`` times the question count is
    the number of generation attempts the request may make, regenerations included;
    ``max_regenerations`` caps the retries of one slot. No attempt starts with less than
    ``min_attempt_s`` left before the deadline.
    """

    deadline_s: float = Field(default=120, gt=0)
    attempt_budget_factor: float = Field(default=2.0, gt=0)
    max_regenerations: int = Field(default=2, ge=0)
    # C-52: the whole first wave of the largest quiz (QuizOptions.count, 20) at once.
    max_concurrency: int = Field(default=20, ge=1)
    min_attempt_s: float = Field(default=15, ge=0)
    llm_timeout_s: float = Field(default=60, gt=0)
    blind_timeout_s: float = Field(default=60, gt=0)
    # C-38: cost levers. ``prompt_cache`` marks the generation system prompt, identical
    # for every slot of a document, as a provider cache breakpoint (Anthropic: reads at 0.1x).
    # ``batch_size`` > 1 writes the first attempt of the initial wave in one call per group of
    # that many slots; regenerations and replacements stay one call per slot.
    prompt_cache: bool = True
    batch_size: int = Field(default=1, ge=1, le=10)
    # C-43: distractor levers of the quality phase, off until a measure adopts them.
    # ``easy_distractors`` adds a rule to the generation system prompt: easy questions take every
    # distractor from the passages (prompts/easy_distractors.md). ``key_length_check`` rejects,
    # before verification, a single-answer question whose correct option is conspicuously the
    # longest (``generation.checks.key_length_cue``).
    easy_distractors: bool = False
    key_length_check: bool = False
    # C-50: the verifier judges faithfulness on the quotes alone, which is what the
    # learner sees, instead of the whole passages around them (prompts/verification_quotes.md).
    quote_faithfulness: bool = False
    # C-51: once a quote resolves, widen it to the sentence(s) it touches (``sentence``),
    # plus the next one (``sentence_next``), or the next one only after a quote cut in mid-sentence
    # and never over layout or markup (``sentence_cut``), inside its passage's section and within
    # ``generation.quotes.QUOTE_EXTENSION_MAX_CHARS`` (generation/quotes.py). Measured, left off.
    quote_extension: Literal["off", "sentence", "sentence_next", "sentence_cut"] = "off"
    # C-52, C-54: latency lever, on by default. A verification call still unanswered
    # after ``verification_hedge_s`` seconds gets a second identical request; the first answer
    # wins and the other request is cancelled (``llm.hedge``). 0: never hedge.
    verification_hedge_s: float = Field(default=20.0, ge=0)
    # C-53 (Q-15): a hard question starts with a grid (two facts, their combination,
    # each distractor's role) in its structured output, and a free precheck rejects a grid
    # where one fact alone rules out every distractor (generation.grid, prompts/hard_grid.md).
    hard_grid: bool = False
    # C-55: a rule appended to the generation system prompt: each correct option's quotes
    # hold the words that decide it, as whole sentences, not the context around them
    # (prompts/deciding_quotes.md). Same text for every slot, so the prompt cache holds. On by
    # default: it cuts quotes that do not prove the answer by two thirds on hard questions.
    deciding_quotes: bool = True
    # C-61: a rule appended to the generation system prompt: the passages, not knowledge of
    # the subject, must decide the answer; no distractor false by general knowledge
    # (prompts/guess_resistance.md). Same text for every slot. Off until a measure adopts it.
    guess_resistance: bool = False


class OcrSettings(_NestedSettings):
    """OCR of pages without a usable text layer (PDF, images, slides) by a vision model
    (docs/ingestion.md#pdf).

    ``budget_s`` bounds the whole OCR phase inside the request deadline: a page still running
    when it runs out is reported in ``ocr_failed_pages`` and the quiz is made from the rest.
    ``max_output_tokens`` bounds one page: the densest corpus page (8,200 characters) takes about
    2,500 tokens, while a model caught in a repetition loop (the dot leaders of a table of
    contents) would otherwise write, and bill, up to its own maximum. ``side_px`` is the longest
    side of a rendered page in pixels, whatever its paper size (an A4 page at 150 dpi is 1,754
    pixels high), so a large page costs no more image tokens than an A4 page.
    """

    enabled: bool = True
    budget_s: float = Field(default=25, gt=0)
    max_concurrency: int = Field(default=10, ge=1)
    side_px: int = Field(default=1754, ge=512, le=3000)
    max_output_tokens: int = Field(default=8000, ge=256)


class WebSettings(_NestedSettings):
    """Web pages fetched by address (F-6, docs/ingestion.md#web-pages).

    ``max_mb`` bounds the body, counted after decompression; ``timeout_s`` the whole fetch
    (resolution, connections, redirects and body), not each read, so that a server sending one
    byte a second cannot hold a request. ``enabled`` turns the URL source off, as on a server
    whose outbound traffic does not go through an egress filter yet (docs/ingestion.md#web-pages).
    """

    enabled: bool = True
    max_mb: int = Field(default=5, ge=1, le=20)
    timeout_s: float = Field(default=10, gt=0, le=60)
    max_redirects: int = Field(default=3, ge=0, le=10)


class AppSettings(_NestedSettings):
    """The web app served next to the API (``GET /app``, C-67) and its review mode (C-49).

    ``enabled`` serves the app; off, the server is the API alone. ``review_dir`` turns the review
    mode on: the app then shows a review block under each question and saves the reviewer's
    judgments, with a copy of the source, in that folder (``POST /app/reviews``). Unset (the
    default), the app has no review block and the route does not exist. ``start.sh`` sets it to
    ``.reviews/`` in the main checkout, which git and Docker ignore.
    """

    enabled: bool = True
    review_dir: Path | None = None

    @field_validator("review_dir", mode="before")
    @classmethod
    def _blank_means_unset(cls, value: object) -> object:
        if isinstance(value, str) and not value.strip():
            return None
        return value


class MemorySettings(_NestedSettings):
    """The quiz memory (C-66, docs/api.md#quiz-memory): every delivered quiz is stored in one
    SQLite file, so its owner can find it again, review it and retake it.

    ``path`` is relative to the working directory unless absolute; ``start.sh`` points it at
    ``data/`` of the main checkout and the Docker image at its ``/app/data`` volume.
    ``scope`` ``instance`` (default): one memory for the whole server, whatever key or browser
    session made the quiz, since QuizTonic has one user per instance; ``key``: each client key
    sees only its own quizzes, for a server shared by several integrators. ``retention_days`` 0
    keeps quizzes until deleted; ``max_quizzes`` bounds one scope (one key, or the whole server),
    the oldest going first.
    """

    enabled: bool = True
    path: Path = Path("data/quiztonic.sqlite")
    scope: Literal["key", "instance"] = "instance"
    retention_days: int = Field(default=90, ge=0)
    max_quizzes: int = Field(default=500, ge=1)


class Settings(BaseSettings):
    """Root settings; nested groups read ``QUIZTONIC_<GROUP>__<NAME>``."""

    model_config = SettingsConfigDict(
        env_prefix="QUIZTONIC_",
        env_nested_delimiter="__",
        env_file=".env",
        extra="ignore",
        hide_input_in_errors=True,
    )

    # Required, except on a demo instance, which must have none (C-72).
    openrouter_api_key: SecretStr | None = Field(
        default=None, validation_alias=AliasChoices("OPENROUTER_API_KEY", "openrouter_api_key")
    )
    # The public demo instance (C-72, docs/deployment.md#a-demo-instance): open to anyone,
    # read-only, its memory reset to the committed demo quizzes at startup and every night.
    demo: bool = False
    api_key_hashes: Annotated[list[str], NoDecode] = Field(default_factory=list)
    # Browser sessions (C-69, docs/api.md#browser-sessions): unset, the web app asks for a key.
    app_password: SecretStr | None = None
    models: ModelSettings = Field(default_factory=ModelSettings)
    reasoning: ReasoningSettings = Field(default_factory=ReasoningSettings)
    allow_same_family: bool = False
    openrouter_data_collection: Literal["allow", "deny"] = "deny"
    openrouter_zdr: bool = False
    generation: GenerationSettings = Field(default_factory=GenerationSettings)
    limits: Limits = Field(default_factory=Limits)
    ocr: OcrSettings = Field(default_factory=OcrSettings)
    web: WebSettings = Field(default_factory=WebSettings)
    cors_origins: Annotated[list[str], NoDecode] = Field(default_factory=list)
    app: AppSettings = Field(default_factory=AppSettings)
    memory: MemorySettings = Field(default_factory=MemorySettings)
    log_format: LogFormat = "auto"
    # Document text in LangSmith traces (F-31): "masked" keeps the structure, verdicts, codes,
    # numbers and costs and replaces every other string by its length; "full" sends it all.
    trace_content: Literal["masked", "full"] = "masked"

    @field_validator("api_key_hashes", "cors_origins", mode="before")
    @classmethod
    def _parse_comma_separated(cls, value: object) -> object:
        return _split_commas(value)

    @field_validator("app_password", mode="before")
    @classmethod
    def _blank_password_means_unset(cls, value: object) -> object:
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @field_validator("app_password")
    @classmethod
    def _check_password_length(cls, password: SecretStr | None) -> SecretStr | None:
        # Never quote the value: the message names the rule only.
        if password is not None and len(password.get_secret_value()) < MIN_PASSWORD_CHARS:
            raise ValueError(
                f"the instance password needs at least {MIN_PASSWORD_CHARS} characters"
            )
        return password

    @field_validator("api_key_hashes")
    @classmethod
    def _check_key_hashes(cls, hashes: list[str]) -> list[str]:
        # Never name the offending entry: the message must not echo configuration values.
        normalized = [key_hash.lower() for key_hash in hashes]
        if not all(_SHA256_HEX.fullmatch(key_hash) for key_hash in normalized):
            raise ValueError(
                "every API key hash must be a SHA-256 hex digest (64 hexadecimal characters); "
                "generate one with `quiztonic hash-key`"
            )
        return normalized

    @field_validator("demo", mode="before")
    @classmethod
    def _strict_demo(cls, value: object) -> object:
        # Only true or false: a typo ("yes", "1", "ture") must not open or close a public
        # instance by surprise.
        if isinstance(value, str):
            if value.strip().lower() not in ("true", "false"):
                raise ValueError("QUIZTONIC_DEMO must be true or false")
            return value.strip().lower() == "true"
        if not isinstance(value, bool):
            raise ValueError("QUIZTONIC_DEMO must be true or false")
        return value

    @model_validator(mode="after")
    def _check_demo(self) -> Self:
        """A demo holds no secret and needs no key; any other instance needs the OpenRouter key.

        Fail closed: an operator who sets a secret on a demo, or the demo flag on an instance
        that has secrets, has mixed the two up, and the demo, open to anyone, would expose them.
        """
        if not self.demo:
            if self.openrouter_api_key is None:
                raise PydanticCustomError(
                    MISSING_KEY_ERROR, "OPENROUTER_API_KEY is required (unless QUIZTONIC_DEMO=true)"
                )
            return self
        secrets = [
            name
            for name, present in (
                ("OPENROUTER_API_KEY", self.openrouter_api_key is not None),
                ("QUIZTONIC_API_KEY_HASHES", bool(self.api_key_hashes)),
                ("QUIZTONIC_APP_PASSWORD", self.app_password is not None),
                *((name, bool(os.environ.get(name, "").strip())) for name in TRACING_KEYS),
            )
            if present
        ]
        if secrets:
            raise ValueError(
                f"a demo instance (QUIZTONIC_DEMO=true) must hold no secret; remove "
                f"{', '.join(secrets)}"
            )
        if not self.memory.enabled:
            raise ValueError("a demo instance needs the quiz memory (QUIZTONIC_MEMORY__ENABLED)")
        if self.app.review_dir is not None:
            raise ValueError("a demo instance has no review mode (QUIZTONIC_APP__REVIEW_DIR)")
        if not self.app.enabled:
            raise ValueError("a demo instance needs the web app (QUIZTONIC_APP__ENABLED)")
        return self

    def require_openrouter_key(self) -> SecretStr:
        """The OpenRouter key; only a demo instance, which calls no model, has none."""
        if self.openrouter_api_key is None:
            raise RuntimeError("no OpenRouter key: a demo instance calls no model")
        return self.openrouter_api_key

    @model_validator(mode="after")
    def _reject_same_family(self) -> Self:
        if not self.allow_same_family and (errors := family_errors(self.models)):
            raise ValueError(
                "; ".join(errors)
                + "; use different families or set QUIZTONIC_ALLOW_SAME_FAMILY=true"
            )
        return self

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        """Code arguments, then the environment, then ``.env``, then ``quiztonic.toml`` (C-68)."""
        refuse_renamed(env_settings, dotenv_settings)
        toml = ConfigFileSource(settings_cls, config_file_path())
        return init_settings, env_settings, dotenv_settings, toml, file_secret_settings


# ── The optional settings file (C-68, docs/configuration.md#settings-file) ───────────────────

CONFIG_FILE_VARIABLE = "QUIZTONIC_CONFIG_FILE"
# Read by compose.yaml, not by the app: the machine's address for the container's port
# (docs/configuration.md#variables).
ADDRESS_VARIABLE = "QUIZTONIC_ADDRESS"
DEFAULT_CONFIG_FILE = Path("quiztonic.toml")
# The credentials: in the environment or `.env` only, never in the settings file.
SECRET_FIELDS = frozenset({"openrouter_api_key", "api_key_hashes", "app_password"})
# LangSmith keys, read by the langsmith library from the environment, not by Settings: a demo
# instance refuses to start with one (C-72).
TRACING_KEYS = ("LANGSMITH_API_KEY", "LANGCHAIN_API_KEY")
# The error type of a missing OpenRouter key, which the offline commands tolerate.
MISSING_KEY_ERROR = "missing_openrouter_key"


# Names the web app had while it was called the demo (C-71): an old name stops startup with its
# new one instead of being ignored without a word; `quiztonic config migrate` renames it in .env.
RENAMED_SETTINGS = {
    "QUIZTONIC_DEMO_ENABLED": "QUIZTONIC_APP__ENABLED",
    "QUIZTONIC_DEMO__REVIEW_DIR": "QUIZTONIC_APP__REVIEW_DIR",
}
RENAMED_FILE_KEYS = {"demo_enabled": "enabled in [app]", "demo": "[app]"}


class RenamedSettingError(ValueError):
    """The environment or ``.env`` sets a setting under a former name; the message names the
    new one, never a value."""


def refuse_renamed(*sources: PydanticBaseSettingsSource) -> None:
    """Stop on a former setting name in the environment or ``.env`` sources."""
    found: set[str] = set()
    for source in sources:
        names = getattr(source, "env_vars", None) or {}
        found.update(name.upper() for name in names if name.upper() in RENAMED_SETTINGS)
    if found:
        renames = "; ".join(f"{old} is now {RENAMED_SETTINGS[old]}" for old in sorted(found))
        raise RenamedSettingError(
            f"{renames}. Rename it, or run `uv run quiztonic config migrate` to fix .env"
        )


class ConfigFileError(ValueError):
    """The settings file is missing where named, holds an unknown name or a credential.

    Messages name the file and the keys, never a value.
    """


def config_file_path(environ: dict[str, str] | None = None) -> Path | None:
    """The settings file to read: ``QUIZTONIC_CONFIG_FILE``, else ``quiztonic.toml`` in the
    working directory; ``None`` when the variable is set empty (no file at all).

    A file named by the variable must exist: a typo in its path must not leave every default in
    place without a word. The default file is optional.
    """
    raw = (os.environ if environ is None else environ).get(CONFIG_FILE_VARIABLE)
    if raw is None:
        return DEFAULT_CONFIG_FILE
    if not raw.strip():
        return None
    path = Path(raw.strip()).expanduser()
    if not path.is_file():
        raise ConfigFileError(f"{CONFIG_FILE_VARIABLE} names {path}, which is not a file")
    return path


class ConfigFileSource(TomlConfigSettingsSource):
    """``quiztonic.toml``: top-level settings, and one table per group (``[models]``, …).

    Stricter than the environment: an unknown top-level name stops startup (a misspelled table
    such as ``[modles]`` would otherwise be ignored), and so does a credential. Unknown names
    inside a table are refused by the group itself (``extra="forbid"``).
    """

    def __init__(self, settings_cls: type[BaseSettings], toml_file: Path | None) -> None:
        super().__init__(settings_cls, toml_file=toml_file)
        known = set(settings_cls.model_fields)
        keys = {str(key) for key in self.toml_data}
        # `demo = true` is the demo flag (C-72); only a `[demo]` table is the former name.
        renamed = sorted(
            key
            for key in keys & RENAMED_FILE_KEYS.keys()
            if key != "demo" or isinstance(self.toml_data[key], dict)
        )
        if renamed:
            raise ConfigFileError(
                f"{toml_file}: "
                + "; ".join(f"{old} is now {RENAMED_FILE_KEYS[old]}" for old in renamed)
            )
        if unknown := sorted(keys - known):
            raise ConfigFileError(
                f"{toml_file}: unknown setting(s) {', '.join(unknown)}; "
                "the names are listed in docs/configuration.md"
            )
        if secrets := sorted(keys & SECRET_FIELDS):
            raise ConfigFileError(
                f"{toml_file}: {', '.join(secrets)} is a credential; put it in .env or the "
                "environment, never in the settings file"
            )


# ── Every setting by name, for the docs test and `quiztonic config` ───────────────────────────


@dataclass(frozen=True)
class SettingSpec:
    """One setting: its environment name, its place in ``Settings`` and its default."""

    env_name: str
    path: tuple[str, ...]
    field: FieldInfo

    @property
    def secret(self) -> bool:
        return self.path[0] in SECRET_FIELDS

    @property
    def required(self) -> bool:
        """Required to start: the OpenRouter key has no default but a demo goes without it."""
        return self.field.is_required() or self.path == ("openrouter_api_key",)

    @property
    def default(self) -> Any:
        return self.field.get_default(call_default_factory=True)

    @property
    def dotted(self) -> str:
        return ".".join(self.path)


def _specs(model: type[BaseModel], prefix: str, path: tuple[str, ...]) -> Iterator[SettingSpec]:
    for name, field in model.model_fields.items():
        annotation = field.annotation
        if isinstance(annotation, type) and issubclass(annotation, BaseModel):
            yield from _specs(annotation, f"{prefix}{name.upper()}__", (*path, name))
            continue
        aliases = getattr(field.validation_alias, "choices", None)
        if aliases:  # a third-party standard name such as OPENROUTER_API_KEY
            env_name = next(str(a) for a in aliases if str(a).isupper())
        else:
            env_name = f"{prefix}{name.upper()}"
        yield SettingSpec(env_name, (*path, name), field)


def setting_specs() -> list[SettingSpec]:
    """Every setting of ``Settings``, nested groups flattened, in declaration order."""
    return list(_specs(Settings, "QUIZTONIC_", ()))


class _CodeOnlySettings(Settings):
    """``Settings`` reading its code arguments only: the environment, ``.env`` and the settings
    file stay out, so a value is checked against the defaults alone."""

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        return (init_settings,)


def parse_setting(spec: SettingSpec, raw: object) -> Any:
    """Read ``raw`` (an environment string or a TOML value) as the setting ``spec`` would be.

    Runs the field's own validators, with every other setting at its default; raises a
    ``ValidationError`` for a value the setting refuses.
    """
    data: dict[str, Any] = {"openrouter_api_key": "-", "api_key_hashes": []}
    target = data
    for part in spec.path[:-1]:
        target = target.setdefault(part, {})
    target[spec.path[-1]] = raw
    value: Any = _CodeOnlySettings.model_validate(data)
    for part in spec.path:
        value = getattr(value, part)
    if isinstance(value, SecretStr):
        return value.get_secret_value()
    return value
