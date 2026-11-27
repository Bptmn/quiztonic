"""Application settings (DESIGN section 13)."""

from typing import Annotated, Literal, Self

from pydantic import AliasChoices, BaseModel, Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


def model_family(model_id: str) -> str:
    """Return the provider prefix of a model id (the part before the first ``/``)."""
    return model_id.split("/", 1)[0]


def _split_commas(value: object) -> object:
    if isinstance(value, str):
        return [item.strip() for item in value.split(",") if item.strip()]
    return value


class ModelSettings(BaseModel):
    generation: str = "anthropic/claude-haiku-5.5"
    verification: str = "openai/gpt-6-luna"
    embeddings: str = "openai/text-embedding-3-small"
    judge: str = "google/gemini-4-hydrogen"


class Limits(BaseModel):
    max_file_mb: int = 20
    max_pages: int = 100
    max_chars: int = 250_000
    min_chars: int = 500


class GenerationSettings(BaseModel):
    deadline_s: float = 120
    attempt_budget_factor: float = 2.0
    max_regenerations: int = 2
    max_concurrency: int = 10
    min_attempt_s: float = 15
    llm_timeout_s: float = 60


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="QUIZTONIC_",
        env_nested_delimiter="__",
        env_file=".env",
        extra="ignore",
        hide_input_in_errors=True,
    )

    openrouter_api_key: SecretStr = Field(
        validation_alias=AliasChoices("OPENROUTER_API_KEY", "openrouter_api_key")
    )
    api_key_hashes: Annotated[list[str], NoDecode]
    models: ModelSettings = Field(default_factory=ModelSettings)
    allow_same_family: bool = False
    openrouter_data_collection: Literal["allow", "deny"] = "deny"
    openrouter_zdr: bool = False
    generation: GenerationSettings = Field(default_factory=GenerationSettings)
    limits: Limits = Field(default_factory=Limits)
    cors_origins: Annotated[list[str], NoDecode] = Field(default_factory=list)

    @field_validator("api_key_hashes", "cors_origins", mode="before")
    @classmethod
    def _parse_comma_separated(cls, value: object) -> object:
        return _split_commas(value)

    @model_validator(mode="after")
    def _reject_same_family(self) -> Self:
        generator = model_family(self.models.generation)
        verifier = model_family(self.models.verification)
        if generator == verifier and not self.allow_same_family:
            raise ValueError(
                f"generation and verification models share the same family ({generator!r}); "
                "use different families or set QUIZTONIC_ALLOW_SAME_FAMILY=true"
            )
        return self
