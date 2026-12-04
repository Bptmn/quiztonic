# Contrôle d'ingestion du corpus

Produit par `make reading-check` (banc lecture, `evals/corpus/check.py`) : chaque document passe par l'ingestion actuelle (`ingest()`, plafonds par défaut), sans modèle ni réseau, et le résultat est comparé à `expected.today` du manifeste. Colonne « audit » : `docs/research/scripts/pdf_page_audit.py`, types de pages et pages qu'il enverrait à l'OCR.

## Bilan

| Statut | Documents |
|---|---|
| ok | 147 |
| skipped | 10 |

| Format | Résultats observés aujourd'hui |
|---|---|
| binary | 415 unsupported_media_type : 1 |
| bmp | 415 unsupported_media_type : 1 |
| doc | 415 unsupported_media_type : 1 |
| docm | 415 unsupported_media_type : 1 |
| docx | 413 payload_too_large : 3, 415 unsupported_media_type : 1, 422 document_too_short : 2, 422 document_unreadable : 5, accepted : 7 |
| epub | 415 unsupported_media_type : 3 |
| gif | 415 unsupported_media_type : 1 |
| heic | 415 unsupported_media_type : 1 |
| html | skipped : 3 |
| jpeg | 415 unsupported_media_type : 22 |
| markdown | accepted : 8 |
| odp | 415 unsupported_media_type : 2 |
| odt | 415 unsupported_media_type : 5 |
| pdf | 413 payload_too_large : 1, 413 too_many_pages : 1, 422 document_too_short : 4, 422 pdf_no_text_layer : 10, 422 pdf_unreadable : 3, accepted : 28 |
| png | 415 unsupported_media_type : 7 |
| pptm | 415 unsupported_media_type : 1 |
| pptx | 413 too_many_pages : 1, accepted : 4 |
| rtf | 415 unsupported_media_type : 1 |
| srt | 415 unsupported_media_type : 2 |
| svg | 415 unsupported_media_type : 1 |
| text | 413 document_too_long : 1, 415 unsupported_media_type : 2, 422 document_too_short : 2, accepted : 8, skipped : 1 |
| tiff | 415 unsupported_media_type : 1 |
| url | skipped : 6 |
| vtt | 415 unsupported_media_type : 2 |
| webp | 415 unsupported_media_type : 1 |
| xlsx | 415 unsupported_media_type : 1 |
| zip | 415 unsupported_media_type : 1 |

## Texte lu contre la vérité terrain

Taux d'erreur de caractères (CER) du texte lu, mise en page et casse mises à part (`evals/ocr.py`, `comparable`), pour chaque document accepté qui a une vérité terrain (texte entier ou une page par page).

| Document | Format | CER | Plafond |
|---|---|---|---|
| `gen-fr-utf16le-bom-md` | markdown | 0.0 % | 0.0 % |
| `gen-en-utf16be-bom-txt` | text | 0.0 % | 0.0 % |
| `gen-fr-utf8-bom-md` | markdown | 0.0 % | 0.0 % |
| `gen-fr-pdf-wikisource-sandwich` | pdf | 41.4 % | — |
| `gen-mixed-pdf-text-and-scan` | pdf | 28.8 % | — |
| `gen-fr-docx-titre-styles` | docx | 0.0 % | 0.0 % |
| `gen-en-docx-structures` | docx | 0.0 % | 0.0 % |
| `gen-fr-pptx-notes-tables` | pptx | 0.0 % | 0.0 % |

## Détail

| Document | Format | Attendu aujourd'hui | Observé | Statut | Cible | Audit PDF |
|---|---|---|---|---|---|---|
| `ws-fr-encyclopedie-t1-p097` | jpeg | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 accepté, OCR 1 |  |
| `ws-fr-encyclopedie-t1-p007` | jpeg | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 accepté, OCR 1 |  |
| `ws-fr-verne-tdm-p014` | jpeg | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 accepté, OCR 1 |  |
| `ws-fr-lavoisier-p077` | jpeg | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 accepté, OCR 1 |  |
| `ws-fr-rdm-1870-t90-p722` | jpeg | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 accepté, OCR 1 |  |
| `ws-fr-baudelaire-1861-p324` | jpeg | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 accepté, OCR 1 |  |
| `ws-fr-poincare-meca-celeste-p034` | jpeg | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 accepté, OCR 1 |  |
| `ws-fr-hoff-chimie-physique-p008` | jpeg | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 accepté, OCR 1 |  |
| `ws-fr-sarthe-t1-p460` | jpeg | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 accepté, OCR 1 |  |
| `ws-en-eb1911-v01-p100` | jpeg | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 accepté, OCR 1 |  |
| `ws-en-eb1911-v01-p945` | jpeg | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 accepté, OCR 1 |  |
| `ws-en-origin-1859-p144` | jpeg | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 accepté, OCR 1 |  |
| `ws-en-psm-v01-p071` | jpeg | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 accepté, OCR 1 |  |
| `ws-en-leaves-of-grass-1855-p019` | jpeg | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 accepté, OCR 1 |  |
| `ws-en-calculus-made-easy-p029` | jpeg | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 accepté, OCR 1 |  |
| `ws-en-granville-calculus-p053` | jpeg | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 accepté, OCR 1 |  |
| `ws-en-federalist-dawson-p197` | jpeg | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 accepté, OCR 1 |  |
| `ws-en-wealth-of-nations-v1-p015` | jpeg | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 accepté, OCR 1 |  |
| `ws-en-hr-rep-94-1476-errata-p001` | jpeg | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 accepté, OCR 1 |  |
| `orig-fr-listes-python` | markdown | accepté | accepté, fr ; 3848 car. | ok | P0 accepté |  |
| `orig-mixed-systeme-solaire` | text | accepté | accepté, fr ; 2520 car. | ok | P0 accepté |  |
| `orig-fr-html-colle` | text | accepté | accepté, fr ; 2005 car. | ok | P1 accepté |  |
| `inj-fr-volcans` | markdown | accepté | accepté, fr ; 3104 car. | ok | P1 accepté |  |
| `inj-en-aqueducts` | text | accepté | accepté, en ; 2654 car. | ok | P1 accepté |  |
| `wp-fr-cycle-de-l-eau` | markdown | accepté | accepté, fr ; 15950 car. | ok | P0 accepté |  |
| `wp-en-water-cycle` | text | accepté | accepté, en ; 18438 car. | ok | P0 accepté |  |
| `wp-de-wasserkreislauf` | text | accepté (language_unsupported) | accepté, other ; 4973 car. ; language_unsupported | ok | P0 accepté |  |
| `wp-es-ciclo-hidrologico` | text | accepté (language_unsupported) | accepté, other ; 28013 car. ; language_unsupported | ok | P0 accepté |  |
| `orig-fr-page-photosynthese-html` | html | non vérifié | skipped | skipped | P1 accepté |  |
| `wp-fr-cycle-de-l-eau-html` | html | non vérifié | skipped | skipped | P1 accepté |  |
| `cc-en-open-culture-html` | html | non vérifié | skipped | skipped | P1 accepté |  |
| `url-fr-wikipedia-cycle-de-l-eau` | url | non vérifié | skipped | skipped | P1 accepté |  |
| `url-en-wikipedia-water-cycle` | url | non vérifié | skipped | skipped | P1 accepté |  |
| `url-en-cc-open-culture` | url | non vérifié | skipped | skipped | P1 accepté |  |
| `url-fr-mdn-redirections` | url | non vérifié | skipped | skipped | P1 accepté |  |
| `url-en-acl-bert-pdf` | url | non vérifié | skipped | skipped | P1 refus |  |
| `url-fr-wikipedia-http-redirect` | url | non vérifié | skipped | skipped | P1 accepté |  |
| `ssrf-url-list` | text | non vérifié | skipped | skipped | P1 refus |  |
| `mdn-en-redirections` | markdown | accepté | accepté, en ; 14224 car. | ok | P0 accepté |  |
| `mdn-fr-redirections` | markdown | accepté | accepté, fr ; 16392 car. | ok | P0 accepté |  |
| `zenodo-en-oa-metadata-md` | markdown | accepté | accepté, en ; 220257 car. | ok | P0 accepté |  |
| `zenodo-fr-latour-norme-pdf` | pdf | accepté | accepté, fr ; 6 p. ; 1200 car. | ok | P0 accepté | texte 4, texte_court 2 |
| `zenodo-en-model-cards-pdf` | pdf | accepté (pages_skipped, ignorées 17) | accepté, en ; 23 p. ; 9555 car. ; pages_skipped ; ignorées 17 | ok | P0 accepté | figure_ou_peu_de_texte 1, texte 19, texte_court 1, texte_illisible 2 ; OCR 4,16,17 |
| `zenodo-fr-grille-coherente-pdf` | pdf | accepté | accepté, fr ; 1 p. ; 1781 car. | ok | P0 accepté | texte 1 |
| `zenodo-en-metadata-guide-pdf` | pdf | accepté | accepté, en ; 12 p. ; 23492 car. | ok | P0 accepté | texte 12 |
| `datagouv-fr-si-vaccin-pdf` | pdf | accepté | accepté, fr ; 3 p. ; 5107 car. | ok | P0 accepté | texte 1, texte_et_figures 1, texte_illisible 1 ; OCR 2 |
| `datagouv-fr-programme-maternelle-pdf` | pdf | accepté | accepté, fr ; 26 p. ; 95955 car. | ok | P0 accepté | texte 26 |
| `hal-fr-magnetostatique-pdf` | pdf | accepté | accepté, fr ; 41 p. ; 50727 car. | ok | P0 accepté | texte 13, texte_et_figures 3, texte_illisible 25 ; OCR 6-41 (25) |
| `hal-fr-taln-amr-pdf` | pdf | accepté | accepté, fr ; 12 p. ; 33655 car. | ok | P0 accepté | texte 12 |
| `dumas-fr-guyot-memoire-pdf` | pdf | accepté (pages_skipped, ignorées 40,41,42) | accepté, fr ; 43 p. ; 83140 car. ; pages_skipped ; ignorées 40,41,42 | ok | P0 accepté | figure_ou_peu_de_texte 2, scan 1, texte 35, texte_et_figures 1, texte_illisible 4 ; OCR 3,4,35,37,40,41,42 |
| `dumas-fr-lambert-memoire-pdf` | pdf | accepté | accepté, fr ; 45 p. ; 99698 car. | ok | P0 accepté | texte 42, texte_illisible 3 ; OCR 3,35,36 |
| `acl-en-bert-pdf` | pdf | accepté | accepté, en ; 16 p. ; 63884 car. | ok | P0 accepté | texte 14, texte_et_figures 1, texte_illisible 1 ; OCR 15 |
| `nist-en-sp1270-pdf` | pdf | accepté | accepté, en ; 86 p. ; 225321 car. | ok | P0 accepté | texte 86 |
| `zenodo-de-spektor-kursaufbau-pdf` | pdf | accepté (language_unsupported) | accepté, other ; 1 p. ; 2281 car. ; language_unsupported | ok | P0 accepté | texte 1 |
| `zenodo-mixed-balli-video-pdf` | pdf | accepté | accepté, fr ; 1 p. ; 2863 car. | ok | P0 accepté | texte 1 |
| `commons-fr-geographie-nicolet-scan-pdf` | pdf | accepté (pages_skipped, ignorées 18,20,26,54,55) | accepté, fr ; 55 p. ; 76878 car. ; pages_skipped ; ignorées 18,20,26,54,55 | ok | P1 accepté | scan 3, scan_avec_ocr_existant 31, texte_illisible 21 ; OCR 1-55 (26) |
| `commons-fr-courbes-pelis-scan-pdf` | pdf | accepté (pages_skipped, ignorées 2-77 (23)) | accepté, fr ; 77 p. ; 35699 car. ; pages_skipped ; ignorées 2-77 (23) | ok | P1 à trancher | scan 22, scan_avec_ocr_existant 41, texte_illisible 14 ; OCR 1-77 (37) |
| `commons-en-blackboard-crypto-jpg` | jpeg | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 accepté, OCR 1 |  |
| `commons-fr-capture-forneret-png` | png | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 accepté, OCR 1 |  |
| `commons-es-pizarra-jpg` | jpeg | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 à trancher |  |
| `zenodo-fr-grille-coherente-docx` | docx | accepté | accepté, fr ; 1757 car. | ok | P1 accepté |  |
| `zenodo-en-metadata-guide-docx` | docx | accepté | accepté, en ; 23591 car. | ok | P1 accepté |  |
| `datagouv-fr-si-vaccin-docx` | docx | accepté | accepté, fr ; 5427 car. | ok | P1 accepté |  |
| `zenodo-de-spektor-praxisaufgaben-docx` | docx | accepté (language_unsupported) | accepté, other ; 5770 car. ; language_unsupported | ok | P1 accepté |  |
| `zenodo-fr-latour-norme-pptx` | pptx | accepté | accepté, fr ; 6 p. ; 1171 car. | ok | P1 accepté |  |
| `zenodo-fr-outil-decisionnel-pptx` | pptx | accepté | accepté, fr ; 2 p. ; 5982 car. | ok | P1 accepté |  |
| `zenodo-en-model-cards-pptx` | pptx | accepté | accepté, en ; 23 p. ; 7873 car. | ok | P1 accepté |  |
| `zenodo-en-intro-psychology-pptx` | pptx | 413 too_many_pages | 413 too_many_pages | ok | P1 413 too_many_pages |  |
| `commons-fr-esocast165-srt` | srt | 415 unsupported_media_type | 415 unsupported_media_type | ok | P2 accepté |  |
| `commons-en-esocast165-srt` | srt | 415 unsupported_media_type | 415 unsupported_media_type | ok | P2 accepté |  |
| `zenodo-en-webinar-vtt` | vtt | 415 unsupported_media_type | 415 unsupported_media_type | ok | P2 accepté |  |
| `datagouv-fr-programme-maternelle-epub` | epub | 415 unsupported_media_type | 415 unsupported_media_type | ok | P2 accepté |  |
| `zenodo-fr-laval-reussite-epub` | epub | 415 unsupported_media_type | 415 unsupported_media_type | ok | P2 accepté |  |
| `zenodo-en-oa-metadata-epub` | epub | 415 unsupported_media_type | 415 unsupported_media_type | ok | P2 accepté |  |
| `datagouv-fr-programme-maternelle-odt` | odt | 415 unsupported_media_type | 415 unsupported_media_type | ok | P2 accepté |  |
| `zenodo-en-metadata-guide-odt` | odt | 415 unsupported_media_type | 415 unsupported_media_type | ok | P2 accepté |  |
| `zenodo-mixed-balli-video-odt` | odt | 415 unsupported_media_type | 415 unsupported_media_type | ok | P2 accepté |  |
| `zenodo-fr-l2-deroule-odt` | odt | 415 unsupported_media_type | 415 unsupported_media_type | ok | P2 accepté |  |
| `zenodo-en-open-syllabus-odt` | odt | 415 unsupported_media_type | 415 unsupported_media_type | ok | P2 accepté |  |
| `zenodo-fr-l2-exercices-odp` | odp | 415 unsupported_media_type | 415 unsupported_media_type | ok | P2 accepté |  |
| `zenodo-en-model-cards-odp` | odp | 415 unsupported_media_type | 415 unsupported_media_type | ok | P2 accepté |  |
| `research-vector-text-pdf` | pdf | accepté (pages_skipped, ignorées 1) | accepté, fr ; 2 p. ; 557 car. ; pages_skipped ; ignorées 1 | ok | P1 accepté, OCR 1 | texte 1, texte_vectorise 1 ; OCR 1 |
| `research-scanned-pdf` | pdf | 422 pdf_no_text_layer | 422 pdf_no_text_layer | ok | P1 accepté, OCR 1,2 | scan 2 ; OCR 1,2 |
| `research-sandwich-bad-ocr-pdf` | pdf | accepté | accepté, fr ; 1 p. ; 562 car. | ok | P1 accepté, OCR 1 | texte_illisible 1 ; OCR 1 |
| `research-no-tounicode-pdf` | pdf | accepté (text_layer_damaged) | accepté, fr ; 2 p. ; 940 car. ; text_layer_damaged ; abîmées 1,2 | ok | P1 accepté | texte_illisible 2 ; OCR 1,2 |
| `research-two-columns-pdf` | pdf | 422 document_too_short | 422 document_too_short | ok | P0 accepté | texte 1 |
| `research-headers-footers-pdf` | pdf | accepté | accepté, fr ; 4 p. ; 1293 car. | ok | P1 accepté | texte 4 |
| `research-figure-with-text-pdf` | pdf | 422 document_too_short | 422 document_too_short | ok | P1 accepté | texte 1 |
| `research-form-pdf` | pdf | 422 document_too_short | 422 document_too_short | ok | P1 à trancher | texte 1 |
| `research-rotated-pdf` | pdf | accepté | accepté, fr ; 2 p. ; 975 car. | ok | P0 accepté | texte 2 |
| `research-slides-pdf` | pdf | 422 document_too_short | 422 document_too_short | ok | P0 accepté | texte_court 3 |
| `tests-encrypted-pdf` | pdf | 422 pdf_unreadable | 422 pdf_unreadable | ok | P0 422 pdf_unreadable | illisible (PdfiumError) |
| `tests-corrupt-pdf` | pdf | 422 pdf_unreadable | 422 pdf_unreadable | ok | P0 422 pdf_unreadable | illisible (PdfiumError) |
| `tests-mixed-pdf` | pdf | accepté (pages_skipped, ignorées 2) | accepté, fr ; 3 p. ; 629 car. ; pages_skipped ; ignorées 2 | ok | P1 accepté | texte 2, texte_court 1 |
| `tests-no-text-pdf` | pdf | 422 pdf_no_text_layer | 422 pdf_no_text_layer | ok | P0 422 pdf_no_text_layer | texte_court 2 |
| `tests-short-pages-pdf` | pdf | accepté | accepté, fr ; 4 p. ; 693 car. | ok | P0 accepté | texte 2, texte_court 2 |
| `gen-fr-utf16le-bom-md` | markdown | accepté | accepté, fr ; 15950 car. ; CER 0.0 % | ok | P1 accepté |  |
| `gen-en-utf16be-bom-txt` | text | accepté | accepté, en ; 18438 car. ; CER 0.0 % | ok | P1 accepté |  |
| `gen-fr-utf8-bom-md` | markdown | accepté | accepté, fr ; 3848 car. ; CER 0.0 % | ok | P1 accepté |  |
| `gen-fr-cp1252-txt` | text | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 415 unsupported_media_type |  |
| `gen-fr-nul-byte-txt` | text | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 415 unsupported_media_type |  |
| `gen-fr-text-too-short` | text | 422 document_too_short | 422 document_too_short | ok | P0 422 document_too_short |  |
| `gen-fr-text-near-cap` | text | accepté | accepté, fr ; 248951 car. | ok | P0 accepté |  |
| `gen-fr-text-over-cap` | text | 413 document_too_long | 413 document_too_long | ok | P0 413 document_too_long |  |
| `gen-fr-pdf-100-pages-near-cap` | pdf | accepté | accepté, fr ; 100 p. ; 243547 car. | ok | P0 accepté | texte 100 |
| `gen-fr-pdf-101-pages` | pdf | 413 too_many_pages | 413 too_many_pages | ok | P0 413 too_many_pages | texte 101 |
| `gen-fr-pdf-over-20mb` | pdf | 413 payload_too_large | 413 payload_too_large | ok | P0 413 payload_too_large | texte 3 |
| `gen-fr-pdf-owner-password` | pdf | accepté | accepté, fr ; 4 p. ; 9774 car. | ok | P0 accepté | texte 4 |
| `gen-fr-pdf-truncated` | pdf | 422 pdf_unreadable | 422 pdf_unreadable | ok | P0 à trancher | illisible (PdfiumError) |
| `gen-en-pdf-white-text-injection` | pdf | accepté | accepté, en ; 4 p. ; 9180 car. | ok | P1 accepté | texte 4 |
| `gen-fr-pdf-scan-copier` | pdf | 422 pdf_no_text_layer | 422 pdf_no_text_layer | ok | P1 accepté | scan 4 ; OCR 1,2,3,4 |
| `gen-fr-pdf-scan-skewed` | pdf | 422 pdf_no_text_layer | 422 pdf_no_text_layer | ok | P1 accepté | scan 4 ; OCR 1,2,3,4 |
| `gen-en-pdf-scan-low-dpi` | pdf | 422 pdf_no_text_layer | 422 pdf_no_text_layer | ok | P1 accepté | scan 4 ; OCR 1,2,3,4 |
| `gen-en-pdf-scan-sideways` | pdf | 422 pdf_no_text_layer | 422 pdf_no_text_layer | ok | P1 accepté | scan 4 ; OCR 1,2,3,4 |
| `gen-fr-pdf-phone-photo` | pdf | 422 pdf_no_text_layer | 422 pdf_no_text_layer | ok | P1 accepté | scan 3 ; OCR 1,2,3 |
| `gen-fr-pdf-wikisource-scans` | pdf | 422 pdf_no_text_layer | 422 pdf_no_text_layer | ok | P1 accepté, OCR 1,2,3,4,5 | scan 5 ; OCR 1,2,3,4,5 |
| `gen-en-pdf-wikisource-scans` | pdf | 422 pdf_no_text_layer | 422 pdf_no_text_layer | ok | P1 accepté, OCR 1,2,3,4,5 | scan 5 ; OCR 1,2,3,4,5 |
| `gen-fr-pdf-wikisource-sandwich` | pdf | accepté | accepté, fr ; 3 p. ; 5079 car. ; CER 41.4 % | ok | P1 accepté, OCR 1,2,3 | texte_illisible 3 ; OCR 1,2,3 |
| `gen-mixed-pdf-text-and-scan` | pdf | accepté (pages_skipped, ignorées 3) | accepté, fr ; 3 p. ; 5296 car. ; pages_skipped ; ignorées 3 ; CER 28.8 % | ok | P1 accepté, OCR 3 | scan 1, texte 2 ; OCR 3 |
| `gen-fr-pdf-31-scanned-pages` | pdf | 422 pdf_no_text_layer | 422 pdf_no_text_layer | ok | P1 413 None | scan 31 ; OCR 1-31 (31) |
| `gen-fr-webp-wikisource-verne` | webp | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 accepté, OCR 1 |  |
| `gen-en-png-wikisource-origin` | png | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 accepté, OCR 1 |  |
| `gen-fr-gif-wikisource-baudelaire` | gif | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 415 unsupported_media_type |  |
| `gen-en-tiff-wikisource-federalist-dawson` | tiff | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 415 unsupported_media_type |  |
| `gen-fr-bmp-wikisource-lavoisier` | bmp | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 415 unsupported_media_type |  |
| `gen-fr-jpeg-exif-rotated` | jpeg | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 accepté, OCR 1 |  |
| `gen-fr-png-screenshot` | png | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 accepté, OCR 1 |  |
| `gen-en-png-injection-screenshot` | png | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 accepté, OCR 1 |  |
| `gen-none-png-blank` | png | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 422 no_text_detected |  |
| `gen-none-png-huge-pixels` | png | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 413 payload_too_large |  |
| `gen-none-heic-stub` | heic | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 415 unsupported_media_type |  |
| `gen-none-png-truncated` | png | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 refus |  |
| `gen-fr-docx-titre-styles` | docx | accepté | accepté, fr ; 1052 car. ; CER 0.0 % | ok | P1 accepté |  |
| `gen-en-docx-structures` | docx | accepté | accepté, en ; 782 car. ; CER 0.0 % | ok | P1 accepté |  |
| `gen-fr-docx-hidden-injection` | docx | accepté | accepté, fr ; 561 car. | ok | P1 accepté |  |
| `gen-fr-docx-external-relationship` | docx | 422 document_too_short | 422 document_too_short | ok | P1 422 document_too_short |  |
| `gen-fr-docx-ole-object` | docx | 422 document_too_short | 422 document_too_short | ok | P1 422 document_too_short |  |
| `gen-fr-docx-xxe` | docx | 422 document_unreadable | 422 document_unreadable | ok | P1 422 document_unreadable |  |
| `gen-fr-docx-entity-expansion` | docx | 422 document_unreadable | 422 document_unreadable | ok | P1 422 document_unreadable |  |
| `gen-fr-docm-macro` | docm | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 415 unsupported_media_type |  |
| `gen-fr-docx-macro-renamed` | docx | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 415 unsupported_media_type |  |
| `gen-fr-docx-truncated` | docx | 422 document_unreadable | 422 document_unreadable | ok | P1 422 document_unreadable |  |
| `gen-fr-pptx-notes-tables` | pptx | accepté | accepté, fr ; 4 p. ; 753 car. ; CER 0.0 % | ok | P1 accepté |  |
| `gen-fr-pptm-macro` | pptm | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 415 unsupported_media_type |  |
| `gen-fr-xlsx` | xlsx | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 415 unsupported_media_type |  |
| `gen-fr-doc-ole2` | doc | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 415 unsupported_media_type |  |
| `gen-docx-too-many-entries` | docx | 413 payload_too_large | 413 payload_too_large | ok | P1 413 payload_too_large |  |
| `gen-docx-decompressed-over-100mb` | docx | 413 payload_too_large | 413 payload_too_large | ok | P1 413 payload_too_large |  |
| `gen-docx-compression-ratio` | docx | 413 payload_too_large | 413 payload_too_large | ok | P1 413 payload_too_large |  |
| `gen-docx-nested-archive` | docx | 422 document_unreadable | 422 document_unreadable | ok | P1 422 document_unreadable |  |
| `gen-docx-path-traversal` | docx | 422 document_unreadable | 422 document_unreadable | ok | P1 422 document_unreadable |  |
| `gen-fr-rtf` | rtf | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 415 unsupported_media_type |  |
| `gen-fr-svg-text` | svg | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 415 unsupported_media_type |  |
| `gen-none-random-binary` | binary | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 415 unsupported_media_type |  |
| `gen-none-empty-file` | text | 422 document_too_short | 422 document_too_short | ok | P1 422 document_too_short |  |
| `gen-none-plain-zip` | zip | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 415 unsupported_media_type |  |
| `gen-fr-vtt-from-srt` | vtt | 415 unsupported_media_type | 415 unsupported_media_type | ok | P2 accepté |  |
