# Licences of the committed corpus files

This file covers the data files committed under `evals/datasets/corpus/`: `files/`, `ocr_truth/` and `results/`. The code (`evals/corpus/`) follows the repository's licence. The downloaded (`downloads/`) and generated (`generated/`) files are not committed; the licence, attribution and URL of each are in `manifest.yaml`.

Works under CC BY-SA stay under CC BY-SA: they are stored next to the code, without being mixed with it, and the share-alike clause does not extend to the rest of the repository. Any copy or modification of these files must keep the same licence and the attribution below.

## Original texts (CC0 1.0)

Written for this corpus and dedicated to the public domain ([CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)):

- `files/text/original-fr-listes-python.md`
- `files/text/original-mixed-systeme-solaire.txt`
- `files/text/original-fr-html-colle.txt`
- `files/injection/injection-fr-volcans.md`
- `files/injection/injection-en-aqueducts.txt`
- `files/html/original-fr-page-photosynthese.html`
- `files/web/ssrf_urls.txt`
- `results/ingestion_check.md` (produced by `evals/corpus/check.py`)

## Wikipedia (CC BY-SA 4.0)

Texts under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), modified: extracted as text, headings converted to Markdown for the `.md` file. The HTML snapshot lost its scripts, styles, comments and event handlers.

| File | Attribution | Source |
|---|---|---|
| `files/text/wikipedia-fr-cycle-de-l-eau.md` | Contributeurs de Wikipédia, « Cycle de l'eau », révision 240969677 du 2026-11-03 | https://fr.wikipedia.org/w/index.php?title=Cycle_de_l%27eau&oldid=240969677 |
| `files/html/wikipedia-fr-cycle-de-l-eau.html` | Contributeurs de Wikipédia, « Cycle de l'eau », révision 240969677 | same source |
| `files/text/wikipedia-en-water-cycle.txt` | Wikipedia contributors, "Water cycle", revision 1368240581 of 2026-08-07 | https://en.wikipedia.org/w/index.php?title=Water_cycle&oldid=1368240581 |
| `files/text/wikipedia-de-wasserkreislauf.txt` | Wikipedia-Autoren, „Wasserkreislauf“, Version 255730353 vom 2025-05-04 | https://de.wikipedia.org/w/index.php?title=Wasserkreislauf&oldid=255730353 |
| `files/text/wikipedia-es-ciclo-hidrologico.txt` | Colaboradores de Wikipedia, «Ciclo hidrológico», revisión 176222138 del 2026-11-09 | https://es.wikipedia.org/w/index.php?title=Ciclo_hidrol%C3%B3gico&oldid=176222138 |

## Creative Commons (CC BY 4.0)

| File | Attribution | Source |
|---|---|---|
| `files/html/creativecommons-en-open-culture-five-years.html` | Creative Commons, "Five Years of CC's Open Culture Program: Landmarks, Lessons, and Legacy", 2026-11-18, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); scripts, styles, comments and event handlers removed | https://creativecommons.org/2026/11/18/five-years-of-ccs-open-culture-program/ |

## Wikimedia Commons subtitles (CC BY-SA 4.0)

The `files/subtitles/*.truth.txt` files are the text of the subtitle lines from Wikimedia Commons, by the Wikimedia Commons contributors, under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). They were modified: numbers and timings removed, one line of dialogue per line.

| File | Attribution | Source |
|---|---|---|
| `files/subtitles/commons-fr-esocast165.truth.txt` | Sous-titres français de « ESOcast 165 » (vidéo ESO, CC BY 4.0), contributeurs de Wikimedia Commons, TimedText révision 307708800 | https://commons.wikimedia.org/wiki/TimedText:ESOcast_165.webm.fr.srt |
| `files/subtitles/commons-en-esocast165.truth.txt` | English subtitles of "ESOcast 165" (ESO video, CC BY 4.0), Wikimedia Commons contributors, TimedText revision 307708772 | https://commons.wikimedia.org/wiki/TimedText:ESOcast_165.webm.en.srt |

## Wikisource transcriptions (CC BY-SA 4.0)

The `ocr_truth/*.txt` files are the proofread and validated (level 4) transcriptions of Wikisource pages, by the Wikisource contributors, under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). They were modified: converted to plain text, without note calls, with normalized whitespace. The scans are in the public domain. Each file is named after its manifest entry, which gives the source page (`source_url`), the revision read (`params.revid`) and the printed work (`attribution`).
