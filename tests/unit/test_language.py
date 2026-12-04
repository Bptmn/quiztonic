from quiztonic.ingestion.language import detect_fr_en, detect_language

FR_PARAGRAPH = (
    "La photosynthèse est le processus par lequel les plantes vertes transforment la "
    "lumière du soleil en énergie chimique. Pendant la phase claire, la chlorophylle "
    "absorbe les photons et produit de l'ATP et du NADPH, qui seront utilisés ensuite "
    "pour fabriquer des sucres dans le cycle de Calvin. "
)
EN_PARAGRAPH = (
    "Photosynthesis is the process by which green plants convert sunlight into chemical "
    "energy. During the light-dependent phase, chlorophyll absorbs photons and produces "
    "ATP and NADPH, which are then used to build sugars in the Calvin cycle. "
)
DE_PARAGRAPH = (
    "Die Photosynthese ist der Vorgang, bei dem grüne Pflanzen das Sonnenlicht in "
    "chemische Energie umwandeln. Während der Lichtreaktion nimmt das Chlorophyll "
    "Photonen auf und bildet ATP und NADPH, die anschließend im Calvin-Zyklus zum "
    "Aufbau von Zucker verwendet werden. "
)


def test_detect_language():
    assert detect_language(FR_PARAGRAPH * 3) == "fr"
    assert detect_language(EN_PARAGRAPH * 3) == "en"
    assert detect_language(DE_PARAGRAPH * 3) == "other"


def test_detect_language_votes_over_windows():
    text = FR_PARAGRAPH * 40 + EN_PARAGRAPH * 5
    assert detect_language(text) == "fr"


def test_detect_fr_en():
    assert detect_fr_en("Quels éléments sont produits pendant la phase claire ?") == "fr"
    assert detect_fr_en("Which elements are produced during the light phase?") == "en"
