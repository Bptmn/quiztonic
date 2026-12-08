"""The quality bench measures the product: the API's QuizService, wired with the API's settings."""

from contextlib import asynccontextmanager
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quiztonic.config import Settings
from quiztonic.observability.tracing import config_hash


class _Stop(Exception):
    pass


async def test_run_tier_hands_the_wired_service_and_the_given_settings_to_the_evaluator(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import evals.bench.run as run_module
    import evals.runner as runner_module
    import quiztonic.wiring as wiring_module
    from evals.bench.manifest import Benchmark
    from quiztonic.llm.catalog import CatalogCheck

    settings = Settings(_env_file=None, openrouter_api_key="sk-or-test", api_key_hashes=[])
    service = object()
    seen: dict[str, Any] = {}

    class _Catalog:
        async def current(self) -> CatalogCheck:
            return CatalogCheck(ok=True)

    @asynccontextmanager
    async def fake_wiring(given: Settings, **_: Any) -> Any:
        seen["wiring_settings"] = given
        yield SimpleNamespace(
            service=service, models=SimpleNamespace(judge=None), embeddings=None, catalog=_Catalog()
        )

    def fake_evaluator(**kwargs: Any) -> Any:
        seen.update(kwargs)
        raise _Stop

    monkeypatch.setattr(wiring_module, "open_wiring", fake_wiring)
    monkeypatch.setattr(runner_module, "_Evaluator", fake_evaluator)
    monkeypatch.setattr(run_module, "run_pin", lambda *_, **__: None)
    monkeypatch.setattr(run_module, "estimate", lambda *_, **__: SimpleNamespace(total_usd=0.0))
    bench = Benchmark.load("bench-v1")

    with pytest.raises(_Stop):
        await run_module.run_tier(
            bench, "smoke", settings, budget_usd=1.0, use_judge=False, results_dir=tmp_path
        )

    assert seen["wiring_settings"] is settings
    assert seen["service"] is service  # wiring.service, the object the API lifespan serves
    assert seen["settings"] is settings


def test_bench_settings_differ_from_the_api_settings_only_by_the_client_key_hashes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # The documented overrides are the environment (QUIZTONIC_MODELS__<TASK>=..., read by both)
    # and the client key hashes, which only HTTP needs. Nothing else may differ.
    from quiztonic.cli.measure.common import eval_settings

    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    monkeypatch.delenv("QUIZTONIC_API_KEY_HASHES", raising=False)
    monkeypatch.chdir(Path(__file__).parent)  # no .env here
    bench = eval_settings()
    api = Settings(api_key_hashes=["0" * 64])
    assert bench.model_dump(exclude={"api_key_hashes"}) == api.model_dump(
        exclude={"api_key_hashes"}
    )
    assert config_hash(bench) == config_hash(api)
