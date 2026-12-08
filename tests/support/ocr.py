"""The drawn PDF fixture and the text its OCR pages hold."""

from pathlib import Path

MARKER = "Zorglub7f3a"  # a word only the OCR transcripts contain
PDF_DIR = Path(__file__).parents[1] / "fixtures" / "pdf"


# drawn.pdf: page 1 has a text layer; pages 2-4 (vector text, scan, figure) only OCR reads.
OCR_TEXTS = {
    2: (
        f"Les stomates {MARKER} sont de petites ouvertures situées sur la face inférieure des "
        "feuilles. Ils laissent entrer le dioxyde de carbone et sortir la vapeur d'eau produite "
        "par la transpiration de la plante."
    ),
    3: (
        "La phase sombre, ou cycle de Calvin, fixe le carbone dans le stroma du chloroplaste. "
        "Elle utilise l'ATP et le NADPH produits pendant la phase claire pour assembler le "
        "glucose, molécule de réserve de la plante."
    ),
    4: "Schéma : la lumière est captée par la chlorophylle, puis convertie en glucose.",
}
