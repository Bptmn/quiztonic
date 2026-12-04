"""Graph test harness: a 12-passage Markdown course, a controllable clock and ``run``."""

import math
import random
from collections.abc import Sequence
from typing import Any, cast

import pytest
from langchain_core.messages import BaseMessage
from pydantic import BaseModel

from quiztonic.config import GenerationSettings, Limits
from quiztonic.domain.document import Document
from quiztonic.domain.options import QuizOptions
from quiztonic.domain.report import CostBreakdown, QuizResult
from quiztonic.generation.assemble import assemble
from quiztonic.generation.graph import build_graph
from quiztonic.generation.planner import build_zones, focus_passages
from quiztonic.generation.runtime import (
    AttemptBudget,
    Deadline,
    GenerationContext,
    ResultCollector,
    SlotResult,
)
from quiztonic.generation.schemas import BlindOption, BlindSolution
from quiztonic.ingestion.sources import TextSource, ingest
from quiztonic.llm.port import ModelSet, StructuredModel
from quiztonic.retrieval.index import PassageIndex
from tests.support.fakes import FakeEmbeddings, Script, ScriptedStructuredModel

SECTIONS = [
    (
        "La photosynthèse",
        "La photosynthèse permet aux plantes vertes de transformer la lumière du soleil en "
        "énergie chimique stockée dans les sucres. Elle se déroule dans les chloroplastes, qui "
        "contiennent la chlorophylle. Ce pigment absorbe surtout la lumière rouge et bleue.",
    ),
    (
        "Les volcans",
        "Un volcan se forme lorsque le magma remonte des profondeurs de la Terre jusqu'à la "
        "surface à travers une fissure. Les éruptions explosives projettent des cendres très "
        "haut dans l'atmosphère. Les coulées de lave, plus calmes, avancent lentement.",
    ),
    (
        "La Révolution française",
        "La Révolution française commence en 1789 avec la réunion des états généraux convoqués "
        "par le roi Louis XVI à Versailles. La prise de la Bastille, le 14 juillet, en devient "
        "le symbole. La Déclaration des droits de l'homme est adoptée en août.",
    ),
    (
        "La cellule",
        "La cellule est la plus petite unité vivante capable de se nourrir, de grandir et de se "
        "reproduire seule. Son noyau contient l'ADN qui porte l'information génétique. Les "
        "mitochondries fournissent l'énergie nécessaire à son fonctionnement.",
    ),
    (
        "Le cycle de l'eau",
        "Le cycle de l'eau décrit le parcours permanent de l'eau entre les océans, l'atmosphère "
        "et les continents de notre planète. L'évaporation transforme l'eau liquide en vapeur "
        "sous l'effet de la chaleur. La condensation forme ensuite les nuages.",
    ),
    (
        "Le système solaire",
        "Le système solaire regroupe le Soleil et l'ensemble des corps célestes qui tournent "
        "autour de lui sous l'effet de la gravitation. Il compte huit planètes, dont quatre "
        "planètes rocheuses. Jupiter est la plus grande planète du système.",
    ),
    (
        "Les châteaux forts",
        "Les châteaux forts du Moyen Âge étaient construits sur des hauteurs pour surveiller les "
        "environs et résister aux attaques ennemies. Le donjon constituait la tour principale. "
        "Des douves remplies d'eau entouraient souvent les murailles.",
    ),
    (
        "L'électricité",
        "Le courant électrique correspond à un déplacement ordonné de charges électriques dans "
        "un matériau conducteur comme le cuivre. Une pile crée une tension entre ses deux "
        "bornes. Les isolants, comme le plastique, empêchent le passage du courant.",
    ),
    (
        "La digestion",
        "La digestion transforme les aliments que nous mangeons en nutriments assez petits pour "
        "passer dans le sang au niveau de l'intestin. Elle commence dans la bouche grâce à la "
        "salive. L'intestin grêle absorbe ensuite la majorité des nutriments.",
    ),
    (
        "Le climat",
        "Le climat désigne les conditions météorologiques moyennes observées dans une région sur "
        "une période d'au moins trente années. Il ne faut pas le confondre avec la météo du "
        "jour. Les gaz à effet de serre influencent fortement le climat mondial.",
    ),
    (
        "L'imprimerie",
        "L'imprimerie à caractères mobiles fut mise au point en Europe par Gutenberg vers le "
        "milieu du quinzième siècle à Mayence. Elle permit de produire des livres bien plus "
        "vite qu'à la main. La Bible de Gutenberg fut l'un des premiers ouvrages imprimés.",
    ),
    (
        "Les océans",
        "Les océans recouvrent environ soixante et onze pour cent de la surface de la Terre et "
        "contiennent presque toute son eau. Ils régulent le climat en stockant une grande "
        "quantité de chaleur. Les courants marins transportent cette chaleur au loin.",
    ),
]


def markdown_course(sections: list[tuple[str, str]]) -> str:
    return "\n\n".join(f"## {title}\n\n{body}" for title, body in sections) + "\n"


def ingest_markdown(text: str) -> Document:
    return ingest(TextSource(text=text, format="markdown"), Limits())


class FakeClock:
    """Monotonic clock under test control."""

    def __init__(self, start: float = 1000.0) -> None:
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


@pytest.fixture
def document() -> Document:
    return ingest_markdown(markdown_course(SECTIONS))


@pytest.fixture
def two_passage_doc() -> Document:
    return ingest_markdown(markdown_course(SECTIONS[:2]))


@pytest.fixture
async def index(document: Document) -> PassageIndex:
    return await PassageIndex.build(document, FakeEmbeddings())


def _blind_none_defensible(
    schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
) -> BaseModel:
    """Default blind solver: no option is defensible, so the blind check always passes."""
    return BlindSolution(
        options=[BlindOption(index=i, defensible=False, rationale="refuted") for i in range(4)]
    )


def _model(model_id: str, model: Script | StructuredModel) -> StructuredModel:
    """Wrap a script in a ``ScriptedStructuredModel``; pass a ready model through."""
    if hasattr(model, "ainvoke"):
        return cast("StructuredModel", model)
    return ScriptedStructuredModel(model_id, cast("Script", model))


class GraphRunner:
    """Runs the graph the way ``QuizService`` will, then assembles the result.

    The context of the last run stays available on ``ctx`` for assertions.
    """

    def __init__(self, document: Document) -> None:
        self._document = document
        self.ctx: GenerationContext | None = None
        self.results: list[SlotResult] = []

    async def context(
        self,
        *,
        gen: Script | StructuredModel,
        ver: Script | StructuredModel,
        blind: Script | StructuredModel | None = None,
        doc: Document | None = None,
        clock: FakeClock | None = None,
        **overrides: Any,
    ) -> GenerationContext:
        document = doc or self._document
        check_language = bool(overrides.pop("check_language", True))
        setting_names = GenerationSettings.model_fields.keys()
        settings = GenerationSettings(
            **{key: overrides.pop(key) for key in list(overrides) if key in setting_names}
        )
        options = QuizOptions.model_validate({"seed": 7, **overrides})
        index = await PassageIndex.build(document, FakeEmbeddings())
        focus = focus_passages(document, options.focus)
        verifier = _model("test/verifier", ver)
        return GenerationContext(
            document=document,
            index=index,
            options=options,
            language="fr",
            check_language=check_language,
            focus_ids={p.id for p in focus},
            zones=build_zones(focus, options.count),
            models=ModelSet(
                generation=_model("test/generator", gen),
                verification=verifier,
                judge=verifier,
                blind=_model("test/blind", blind or _blind_none_defensible),
            ),
            embeddings_model_id="test/embeddings",
            budget=AttemptBudget(math.ceil(settings.attempt_budget_factor * options.count)),
            deadline=Deadline(settings.deadline_s, clock=clock or FakeClock()),
            collector=ResultCollector(index),
            settings=settings,
            rng=random.Random(options.seed),  # noqa: S311 - deterministic test RNG
        )

    async def __call__(
        self,
        *,
        gen: Script | StructuredModel,
        ver: Script | StructuredModel,
        blind: Script | StructuredModel | None = None,
        max_concurrency: int | None = None,
        **kwargs: Any,
    ) -> QuizResult:
        ctx = await self.context(gen=gen, ver=ver, blind=blind, **kwargs)
        self.ctx = ctx
        graph = build_graph(ctx.settings)
        config = {"max_concurrency": max_concurrency or ctx.settings.max_concurrency}
        state = await graph.ainvoke({}, config, context=ctx)
        self.results = list(state["results"])
        return finish(ctx, self.results)


def finish(ctx: GenerationContext, results: list[SlotResult]) -> QuizResult:
    return assemble(
        ctx,
        results,
        cost=CostBreakdown(total_usd=0.0, complete=True, by_task={}),
        latency_ms=1234,
        request_id="req-test",
        trace_id="trace-test",
        warnings=["sample_warning"],
    )


@pytest.fixture
def run(document: Document) -> GraphRunner:
    return GraphRunner(document)


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()
