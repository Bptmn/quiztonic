"""A 12-section Markdown course in French and a controllable clock, shared by the test suites."""

from quiztonic.config import Limits
from quiztonic.domain.document import Document
from quiztonic.ingestion.sources import TextSource, ingest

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


MD = TextSource(text=markdown_course(SECTIONS), format="markdown")
