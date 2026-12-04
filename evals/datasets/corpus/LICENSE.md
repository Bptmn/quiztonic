# Licences des fichiers commités du corpus

Ce fichier couvre les fichiers de données commités sous `evals/datasets/corpus/` : `files/`, `ocr_truth/` et `results/`. Le code (`evals/corpus/`) suit la licence du dépôt. Les fichiers téléchargés (`downloads/`) et générés (`generated/`) ne sont pas commités ; la licence, l'attribution et l'URL de chacun figurent dans `manifest.yaml`.

Les œuvres sous CC BY-SA restent sous CC BY-SA : elles sont rangées à côté du code, sans s'y mêler, et le partage à l'identique ne s'étend pas au reste du dépôt. Toute copie ou modification de ces fichiers doit garder la même licence et l'attribution ci-dessous.

## Textes originaux (CC0 1.0)

Écrits pour ce corpus et versés au domaine public ([CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)) :

- `files/text/original-fr-listes-python.md`
- `files/text/original-mixed-systeme-solaire.txt`
- `files/text/original-fr-html-colle.txt`
- `files/injection/injection-fr-volcans.md`
- `files/injection/injection-en-aqueducts.txt`
- `files/html/original-fr-page-photosynthese.html`
- `files/web/ssrf_urls.txt`
- `results/ingestion_check.md` (produit par `evals/corpus/check.py`)

## Wikipédia (CC BY-SA 4.0)

Textes sous [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), modifiés : extraits en texte, titres convertis en Markdown pour le fichier `.md`. L'instantané HTML a perdu ses scripts, styles, commentaires et gestionnaires d'événements.

| Fichier | Attribution | Source |
|---|---|---|
| `files/text/wikipedia-fr-cycle-de-l-eau.md` | Contributeurs de Wikipédia, « Cycle de l'eau », révision 240969677 du 2026-11-03 | https://fr.wikipedia.org/w/index.php?title=Cycle_de_l%27eau&oldid=240969677 |
| `files/html/wikipedia-fr-cycle-de-l-eau.html` | Contributeurs de Wikipédia, « Cycle de l'eau », révision 240969677 | même source |
| `files/text/wikipedia-en-water-cycle.txt` | Wikipedia contributors, "Water cycle", revision 1368240581 of 2026-08-07 | https://en.wikipedia.org/w/index.php?title=Water_cycle&oldid=1368240581 |
| `files/text/wikipedia-de-wasserkreislauf.txt` | Wikipedia-Autoren, „Wasserkreislauf“, Version 255730353 vom 2025-05-04 | https://de.wikipedia.org/w/index.php?title=Wasserkreislauf&oldid=255730353 |
| `files/text/wikipedia-es-ciclo-hidrologico.txt` | Colaboradores de Wikipedia, «Ciclo hidrológico», revisión 176222138 del 2026-11-09 | https://es.wikipedia.org/w/index.php?title=Ciclo_hidrol%C3%B3gico&oldid=176222138 |

## Creative Commons (CC BY 4.0)

| Fichier | Attribution | Source |
|---|---|---|
| `files/html/creativecommons-en-open-culture-five-years.html` | Creative Commons, "Five Years of CC's Open Culture Program: Landmarks, Lessons, and Legacy", 2026-11-18, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) ; scripts, styles, commentaires et gestionnaires d'événements retirés | https://creativecommons.org/2026/11/18/five-years-of-ccs-open-culture-program/ |

## Sous-titres de Wikimedia Commons (CC BY-SA 4.0)

Les fichiers `files/subtitles/*.truth.txt` sont le texte des répliques de sous-titres de Wikimedia Commons, par les contributeurs de Wikimedia Commons, sous [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Ils ont été modifiés : numéros et minutages retirés, une réplique par ligne.

| Fichier | Attribution | Source |
|---|---|---|
| `files/subtitles/commons-fr-esocast165.truth.txt` | Sous-titres français de « ESOcast 165 » (vidéo ESO, CC BY 4.0), contributeurs de Wikimedia Commons, TimedText révision 307708800 | https://commons.wikimedia.org/wiki/TimedText:ESOcast_165.webm.fr.srt |
| `files/subtitles/commons-en-esocast165.truth.txt` | English subtitles of "ESOcast 165" (ESO video, CC BY 4.0), Wikimedia Commons contributors, TimedText revision 307708772 | https://commons.wikimedia.org/wiki/TimedText:ESOcast_165.webm.en.srt |

## Transcriptions de Wikisource (CC BY-SA 4.0)

Les fichiers `ocr_truth/*.txt` sont les transcriptions relues et validées (niveau 4) de pages de Wikisource, par les contributeurs de Wikisource, sous [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Elles ont été modifiées : passées en texte brut, sans les appels de note, avec les espaces normalisées. Les scans sont dans le domaine public. Chaque fichier porte le nom de l'entrée du manifeste, qui donne la page source (`source_url`), la révision lue (`params.revid`) et l'œuvre imprimée (`attribution`).
