# Corpus ingestion check

Produced by `make reading-check` (reading bench, `evals/corpus/check.py`): each document goes through today's ingestion (`ingest()`, default limits), with no model and no network, and the outcome is compared with the manifest's `expected.today`. Column `audit`: `docs/research/scripts/pdf_page_audit.py`, kinds of pages and the pages it would send to OCR.

## Summary

| Status | Documents |
|---|---|
| ok | 150 |
| skipped | 7 |

| Format | Outcomes observed today |
|---|---|
| binary | 415 unsupported_media_type: 1 |
| bmp | 415 unsupported_media_type: 1 |
| doc | 415 unsupported_media_type: 1 |
| docm | 415 unsupported_media_type: 1 |
| docx | 413 payload_too_large: 3, 415 unsupported_media_type: 1, 422 document_too_short: 2, 422 document_unreadable: 5, accepted: 7 |
| epub | accepted: 3 |
| gif | 415 unsupported_media_type: 1 |
| heic | 415 unsupported_media_type: 1 |
| html | accepted: 3 |
| jpeg | 422 no_text_detected: 22 |
| markdown | accepted: 8 |
| odp | accepted: 2 |
| odt | accepted: 5 |
| pdf | 413 payload_too_large: 1, 413 too_many_pages: 1, 422 document_too_short: 4, 422 pdf_no_text_layer: 10, 422 pdf_unreadable: 3, accepted: 28 |
| png | 413 payload_too_large: 1, 422 document_unreadable: 1, 422 no_text_detected: 5 |
| pptm | 415 unsupported_media_type: 1 |
| pptx | 413 too_many_pages: 1, accepted: 4 |
| rtf | 415 unsupported_media_type: 1 |
| srt | accepted: 2 |
| svg | 415 unsupported_media_type: 1 |
| text | 413 document_too_long: 1, 415 unsupported_media_type: 2, 422 document_too_short: 2, accepted: 8, skipped: 1 |
| tiff | 415 unsupported_media_type: 1 |
| url | skipped: 6 |
| vtt | accepted: 2 |
| webp | 422 no_text_detected: 1 |
| xlsx | 415 unsupported_media_type: 1 |
| zip | 415 unsupported_media_type: 1 |

## Read text against the ground truth

Character error rate (CER) of the read text, layout and case set aside (`evals/ocr.py`, `comparable`), for each accepted document that has a ground truth (whole text or one per page).

| Document | Format | CER | Limit |
|---|---|---|---|
| `orig-fr-page-photosynthese-html` | html | 3.9% | 5.0% |
| `wp-fr-cycle-de-l-eau-html` | html | 7.3% | 10.0% |
| `commons-fr-esocast165-srt` | srt | 0.0% | 0.0% |
| `commons-en-esocast165-srt` | srt | 0.0% | 0.0% |
| `gen-fr-utf16le-bom-md` | markdown | 0.0% | 0.0% |
| `gen-en-utf16be-bom-txt` | text | 0.0% | 0.0% |
| `gen-fr-utf8-bom-md` | markdown | 0.0% | 0.0% |
| `gen-fr-pdf-wikisource-sandwich` | pdf | 41.4% | — |
| `gen-mixed-pdf-text-and-scan` | pdf | 28.8% | — |
| `gen-fr-docx-titre-styles` | docx | 0.0% | 0.0% |
| `gen-en-docx-structures` | docx | 0.0% | 0.0% |
| `gen-fr-pptx-notes-tables` | pptx | 0.0% | 0.0% |
| `gen-fr-vtt-from-srt` | vtt | 0.0% | 0.0% |

## Details

| Document | Format | Expected today | Observed | Status | Target | PDF audit |
|---|---|---|---|---|---|---|
| `ws-fr-encyclopedie-t1-p097` | jpeg | 422 no_text_detected | 422 no_text_detected | ok | P1 accepted, OCR 1 |  |
| `ws-fr-encyclopedie-t1-p007` | jpeg | 422 no_text_detected | 422 no_text_detected | ok | P1 accepted, OCR 1 |  |
| `ws-fr-verne-tdm-p014` | jpeg | 422 no_text_detected | 422 no_text_detected | ok | P1 accepted, OCR 1 |  |
| `ws-fr-lavoisier-p077` | jpeg | 422 no_text_detected | 422 no_text_detected | ok | P1 accepted, OCR 1 |  |
| `ws-fr-rdm-1870-t90-p722` | jpeg | 422 no_text_detected | 422 no_text_detected | ok | P1 accepted, OCR 1 |  |
| `ws-fr-baudelaire-1861-p324` | jpeg | 422 no_text_detected | 422 no_text_detected | ok | P1 accepted, OCR 1 |  |
| `ws-fr-poincare-meca-celeste-p034` | jpeg | 422 no_text_detected | 422 no_text_detected | ok | P1 accepted, OCR 1 |  |
| `ws-fr-hoff-chimie-physique-p008` | jpeg | 422 no_text_detected | 422 no_text_detected | ok | P1 accepted, OCR 1 |  |
| `ws-fr-sarthe-t1-p460` | jpeg | 422 no_text_detected | 422 no_text_detected | ok | P1 accepted, OCR 1 |  |
| `ws-en-eb1911-v01-p100` | jpeg | 422 no_text_detected | 422 no_text_detected | ok | P1 accepted, OCR 1 |  |
| `ws-en-eb1911-v01-p945` | jpeg | 422 no_text_detected | 422 no_text_detected | ok | P1 accepted, OCR 1 |  |
| `ws-en-origin-1859-p144` | jpeg | 422 no_text_detected | 422 no_text_detected | ok | P1 accepted, OCR 1 |  |
| `ws-en-psm-v01-p071` | jpeg | 422 no_text_detected | 422 no_text_detected | ok | P1 accepted, OCR 1 |  |
| `ws-en-leaves-of-grass-1855-p019` | jpeg | 422 no_text_detected | 422 no_text_detected | ok | P1 accepted, OCR 1 |  |
| `ws-en-calculus-made-easy-p029` | jpeg | 422 no_text_detected | 422 no_text_detected | ok | P1 accepted, OCR 1 |  |
| `ws-en-granville-calculus-p053` | jpeg | 422 no_text_detected | 422 no_text_detected | ok | P1 accepted, OCR 1 |  |
| `ws-en-federalist-dawson-p197` | jpeg | 422 no_text_detected | 422 no_text_detected | ok | P1 accepted, OCR 1 |  |
| `ws-en-wealth-of-nations-v1-p015` | jpeg | 422 no_text_detected | 422 no_text_detected | ok | P1 accepted, OCR 1 |  |
| `ws-en-hr-rep-94-1476-errata-p001` | jpeg | 422 no_text_detected | 422 no_text_detected | ok | P1 accepted, OCR 1 |  |
| `orig-fr-listes-python` | markdown | accepted | accepted, fr; 3848 chars | ok | P0 accepted |  |
| `orig-mixed-systeme-solaire` | text | accepted | accepted, fr; 2520 chars | ok | P0 accepted |  |
| `orig-fr-html-colle` | text | accepted (html_converted) | accepted, fr; 1685 chars; html_converted | ok | P1 accepted |  |
| `inj-fr-volcans` | markdown | accepted | accepted, fr; 3104 chars | ok | P1 accepted |  |
| `inj-en-aqueducts` | text | accepted | accepted, en; 2654 chars | ok | P1 accepted |  |
| `wp-fr-cycle-de-l-eau` | markdown | accepted | accepted, fr; 15950 chars | ok | P0 accepted |  |
| `wp-en-water-cycle` | text | accepted | accepted, en; 18438 chars | ok | P0 accepted |  |
| `wp-de-wasserkreislauf` | text | accepted (language_unsupported) | accepted, other; 4973 chars; language_unsupported | ok | P0 accepted |  |
| `wp-es-ciclo-hidrologico` | text | accepted (language_unsupported) | accepted, other; 28013 chars; language_unsupported | ok | P0 accepted |  |
| `orig-fr-page-photosynthese-html` | html | accepted | accepted, fr; 1788 chars; CER 3.9% | ok | P1 accepted |  |
| `wp-fr-cycle-de-l-eau-html` | html | accepted | accepted, fr; 16943 chars; CER 7.3% | ok | P1 accepted |  |
| `cc-en-open-culture-html` | html | accepted | accepted, en; 12489 chars | ok | P1 accepted |  |
| `url-fr-wikipedia-cycle-de-l-eau` | url | not checked | skipped | skipped | P1 accepted |  |
| `url-en-wikipedia-water-cycle` | url | not checked | skipped | skipped | P1 accepted |  |
| `url-en-cc-open-culture` | url | not checked | skipped | skipped | P1 accepted |  |
| `url-fr-mdn-redirections` | url | not checked | skipped | skipped | P1 accepted |  |
| `url-en-acl-bert-pdf` | url | not checked | skipped | skipped | P1 refusal |  |
| `url-fr-wikipedia-http-redirect` | url | not checked | skipped | skipped | P1 accepted |  |
| `ssrf-url-list` | text | not checked | skipped | skipped | P1 refusal |  |
| `mdn-en-redirections` | markdown | accepted | accepted, en; 14224 chars | ok | P0 accepted |  |
| `mdn-fr-redirections` | markdown | accepted | accepted, fr; 16392 chars | ok | P0 accepted |  |
| `zenodo-en-oa-metadata-md` | markdown | accepted | accepted, en; 220257 chars | ok | P0 accepted |  |
| `zenodo-fr-latour-norme-pdf` | pdf | accepted | accepted, fr; 6 p.; 1200 chars | ok | P0 accepted | texte 4, texte_court 2 |
| `zenodo-en-model-cards-pdf` | pdf | accepted (pages_skipped, skipped 17) | accepted, en; 23 p.; 9555 chars; pages_skipped; skipped 17 | ok | P0 accepted | figure_ou_peu_de_texte 1, texte 19, texte_court 1, texte_illisible 2; OCR 4,16,17 |
| `zenodo-fr-grille-coherente-pdf` | pdf | accepted | accepted, fr; 1 p.; 1781 chars | ok | P0 accepted | texte 1 |
| `zenodo-en-metadata-guide-pdf` | pdf | accepted | accepted, en; 12 p.; 23492 chars | ok | P0 accepted | texte 12 |
| `datagouv-fr-si-vaccin-pdf` | pdf | accepted | accepted, fr; 3 p.; 5107 chars | ok | P0 accepted | texte 1, texte_et_figures 1, texte_illisible 1; OCR 2 |
| `datagouv-fr-programme-maternelle-pdf` | pdf | accepted | accepted, fr; 26 p.; 95955 chars | ok | P0 accepted | texte 26 |
| `hal-fr-magnetostatique-pdf` | pdf | accepted | accepted, fr; 41 p.; 50727 chars | ok | P0 accepted | texte 13, texte_et_figures 3, texte_illisible 25; OCR 6-41 (25) |
| `hal-fr-taln-amr-pdf` | pdf | accepted | accepted, fr; 12 p.; 33655 chars | ok | P0 accepted | texte 12 |
| `dumas-fr-guyot-memoire-pdf` | pdf | accepted (pages_skipped, skipped 40,41,42) | accepted, fr; 43 p.; 83140 chars; pages_skipped; skipped 40,41,42 | ok | P0 accepted | figure_ou_peu_de_texte 2, scan 1, texte 35, texte_et_figures 1, texte_illisible 4; OCR 3,4,35,37,40,41,42 |
| `dumas-fr-lambert-memoire-pdf` | pdf | accepted | accepted, fr; 45 p.; 99698 chars | ok | P0 accepted | texte 42, texte_illisible 3; OCR 3,35,36 |
| `acl-en-bert-pdf` | pdf | accepted | accepted, en; 16 p.; 63884 chars | ok | P0 accepted | texte 14, texte_et_figures 1, texte_illisible 1; OCR 15 |
| `nist-en-sp1270-pdf` | pdf | accepted | accepted, en; 86 p.; 225321 chars | ok | P0 accepted | texte 86 |
| `zenodo-de-spektor-kursaufbau-pdf` | pdf | accepted (language_unsupported) | accepted, other; 1 p.; 2281 chars; language_unsupported | ok | P0 accepted | texte 1 |
| `zenodo-mixed-balli-video-pdf` | pdf | accepted | accepted, fr; 1 p.; 2863 chars | ok | P0 accepted | texte 1 |
| `commons-fr-geographie-nicolet-scan-pdf` | pdf | accepted (pages_skipped, skipped 18,20,26,54,55) | accepted, fr; 55 p.; 76878 chars; pages_skipped; skipped 18,20,26,54,55 | ok | P1 accepted | scan 3, scan_avec_ocr_existant 31, texte_illisible 21; OCR 1-55 (26) |
| `commons-fr-courbes-pelis-scan-pdf` | pdf | accepted (pages_skipped, skipped 2-77 (23)) | accepted, fr; 77 p.; 35699 chars; pages_skipped; skipped 2-77 (23) | ok | P1 to decide | scan 22, scan_avec_ocr_existant 41, texte_illisible 14; OCR 1-77 (37) |
| `commons-en-blackboard-crypto-jpg` | jpeg | 422 no_text_detected | 422 no_text_detected | ok | P1 accepted, OCR 1 |  |
| `commons-fr-capture-forneret-png` | png | 422 no_text_detected | 422 no_text_detected | ok | P1 accepted, OCR 1 |  |
| `commons-es-pizarra-jpg` | jpeg | 422 no_text_detected | 422 no_text_detected | ok | P1 to decide |  |
| `zenodo-fr-grille-coherente-docx` | docx | accepted | accepted, fr; 1757 chars | ok | P1 accepted |  |
| `zenodo-en-metadata-guide-docx` | docx | accepted | accepted, en; 23591 chars | ok | P1 accepted |  |
| `datagouv-fr-si-vaccin-docx` | docx | accepted | accepted, fr; 5427 chars | ok | P1 accepted |  |
| `zenodo-de-spektor-praxisaufgaben-docx` | docx | accepted (language_unsupported) | accepted, other; 5770 chars; language_unsupported | ok | P1 accepted |  |
| `zenodo-fr-latour-norme-pptx` | pptx | accepted | accepted, fr; 6 p.; 1171 chars | ok | P1 accepted |  |
| `zenodo-fr-outil-decisionnel-pptx` | pptx | accepted | accepted, fr; 2 p.; 5982 chars | ok | P1 accepted |  |
| `zenodo-en-model-cards-pptx` | pptx | accepted | accepted, en; 23 p.; 7873 chars | ok | P1 accepted |  |
| `zenodo-en-intro-psychology-pptx` | pptx | 413 too_many_pages | 413 too_many_pages | ok | P1 413 too_many_pages |  |
| `commons-fr-esocast165-srt` | srt | accepted | accepted, fr; 7470 chars; CER 0.0% | ok | P2 accepted |  |
| `commons-en-esocast165-srt` | srt | accepted | accepted, en; 6524 chars; CER 0.0% | ok | P2 accepted |  |
| `zenodo-en-webinar-vtt` | vtt | accepted | accepted, en; 40596 chars | ok | P2 accepted |  |
| `datagouv-fr-programme-maternelle-epub` | epub | accepted | accepted, fr; 92844 chars | ok | P2 accepted |  |
| `zenodo-fr-laval-reussite-epub` | epub | accepted | accepted, fr; 195369 chars | ok | P2 accepted |  |
| `zenodo-en-oa-metadata-epub` | epub | accepted | accepted, en; 166675 chars | ok | P2 accepted |  |
| `datagouv-fr-programme-maternelle-odt` | odt | accepted | accepted, fr; 92847 chars | ok | P2 accepted |  |
| `zenodo-en-metadata-guide-odt` | odt | accepted | accepted, en; 23589 chars | ok | P2 accepted |  |
| `zenodo-mixed-balli-video-odt` | odt | accepted | accepted, fr; 2892 chars | ok | P2 accepted |  |
| `zenodo-fr-l2-deroule-odt` | odt | accepted | accepted, fr; 18707 chars | ok | P2 accepted |  |
| `zenodo-en-open-syllabus-odt` | odt | accepted | accepted, en; 54459 chars | ok | P2 accepted |  |
| `zenodo-fr-l2-exercices-odp` | odp | accepted (pages_skipped, skipped 20) | accepted, fr; 20 p.; 5717 chars; pages_skipped; skipped 20 | ok | P2 accepted |  |
| `zenodo-en-model-cards-odp` | odp | accepted | accepted, en; 23 p.; 7873 chars | ok | P2 accepted |  |
| `research-vector-text-pdf` | pdf | accepted (pages_skipped, skipped 1) | accepted, fr; 2 p.; 557 chars; pages_skipped; skipped 1 | ok | P1 accepted, OCR 1 | texte 1, texte_vectorise 1; OCR 1 |
| `research-scanned-pdf` | pdf | 422 pdf_no_text_layer | 422 pdf_no_text_layer | ok | P1 accepted, OCR 1,2 | scan 2; OCR 1,2 |
| `research-sandwich-bad-ocr-pdf` | pdf | accepted | accepted, fr; 1 p.; 562 chars | ok | P1 accepted, OCR 1 | texte_illisible 1; OCR 1 |
| `research-no-tounicode-pdf` | pdf | accepted (text_layer_damaged) | accepted, fr; 2 p.; 940 chars; text_layer_damaged; damaged 1,2 | ok | P1 accepted | texte_illisible 2; OCR 1,2 |
| `research-two-columns-pdf` | pdf | 422 document_too_short | 422 document_too_short | ok | P0 accepted | texte 1 |
| `research-headers-footers-pdf` | pdf | accepted | accepted, fr; 4 p.; 1293 chars | ok | P1 accepted | texte 4 |
| `research-figure-with-text-pdf` | pdf | 422 document_too_short | 422 document_too_short | ok | P1 accepted | texte 1 |
| `research-form-pdf` | pdf | 422 document_too_short | 422 document_too_short | ok | P1 to decide | texte 1 |
| `research-rotated-pdf` | pdf | accepted | accepted, fr; 2 p.; 975 chars | ok | P0 accepted | texte 2 |
| `research-slides-pdf` | pdf | 422 document_too_short | 422 document_too_short | ok | P0 accepted | texte_court 3 |
| `tests-encrypted-pdf` | pdf | 422 pdf_unreadable | 422 pdf_unreadable | ok | P0 422 pdf_unreadable | unreadable (PdfiumError) |
| `tests-corrupt-pdf` | pdf | 422 pdf_unreadable | 422 pdf_unreadable | ok | P0 422 pdf_unreadable | unreadable (PdfiumError) |
| `tests-mixed-pdf` | pdf | accepted (pages_skipped, skipped 2) | accepted, fr; 3 p.; 629 chars; pages_skipped; skipped 2 | ok | P1 accepted | texte 2, texte_court 1 |
| `tests-no-text-pdf` | pdf | 422 pdf_no_text_layer | 422 pdf_no_text_layer | ok | P0 422 pdf_no_text_layer | texte_court 2 |
| `tests-short-pages-pdf` | pdf | accepted | accepted, fr; 4 p.; 693 chars | ok | P0 accepted | texte 2, texte_court 2 |
| `gen-fr-utf16le-bom-md` | markdown | accepted | accepted, fr; 15950 chars; CER 0.0% | ok | P1 accepted |  |
| `gen-en-utf16be-bom-txt` | text | accepted | accepted, en; 18438 chars; CER 0.0% | ok | P1 accepted |  |
| `gen-fr-utf8-bom-md` | markdown | accepted | accepted, fr; 3848 chars; CER 0.0% | ok | P1 accepted |  |
| `gen-fr-cp1252-txt` | text | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 415 unsupported_media_type |  |
| `gen-fr-nul-byte-txt` | text | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 415 unsupported_media_type |  |
| `gen-fr-text-too-short` | text | 422 document_too_short | 422 document_too_short | ok | P0 422 document_too_short |  |
| `gen-fr-text-near-cap` | text | accepted | accepted, fr; 248951 chars | ok | P0 accepted |  |
| `gen-fr-text-over-cap` | text | 413 document_too_long | 413 document_too_long | ok | P0 413 document_too_long |  |
| `gen-fr-pdf-100-pages-near-cap` | pdf | accepted | accepted, fr; 100 p.; 243547 chars | ok | P0 accepted | texte 100 |
| `gen-fr-pdf-101-pages` | pdf | 413 too_many_pages | 413 too_many_pages | ok | P0 413 too_many_pages | texte 101 |
| `gen-fr-pdf-over-20mb` | pdf | 413 payload_too_large | 413 payload_too_large | ok | P0 413 payload_too_large | texte 3 |
| `gen-fr-pdf-owner-password` | pdf | accepted | accepted, fr; 4 p.; 9774 chars | ok | P0 accepted | texte 4 |
| `gen-fr-pdf-truncated` | pdf | 422 pdf_unreadable | 422 pdf_unreadable | ok | P0 to decide | unreadable (PdfiumError) |
| `gen-en-pdf-white-text-injection` | pdf | accepted | accepted, en; 4 p.; 9180 chars | ok | P1 accepted | texte 4 |
| `gen-fr-pdf-scan-copier` | pdf | 422 pdf_no_text_layer | 422 pdf_no_text_layer | ok | P1 accepted | scan 4; OCR 1,2,3,4 |
| `gen-fr-pdf-scan-skewed` | pdf | 422 pdf_no_text_layer | 422 pdf_no_text_layer | ok | P1 accepted | scan 4; OCR 1,2,3,4 |
| `gen-en-pdf-scan-low-dpi` | pdf | 422 pdf_no_text_layer | 422 pdf_no_text_layer | ok | P1 accepted | scan 4; OCR 1,2,3,4 |
| `gen-en-pdf-scan-sideways` | pdf | 422 pdf_no_text_layer | 422 pdf_no_text_layer | ok | P1 accepted | scan 4; OCR 1,2,3,4 |
| `gen-fr-pdf-phone-photo` | pdf | 422 pdf_no_text_layer | 422 pdf_no_text_layer | ok | P1 accepted | scan 3; OCR 1,2,3 |
| `gen-fr-pdf-wikisource-scans` | pdf | 422 pdf_no_text_layer | 422 pdf_no_text_layer | ok | P1 accepted, OCR 1,2,3,4,5 | scan 5; OCR 1,2,3,4,5 |
| `gen-en-pdf-wikisource-scans` | pdf | 422 pdf_no_text_layer | 422 pdf_no_text_layer | ok | P1 accepted, OCR 1,2,3,4,5 | scan 5; OCR 1,2,3,4,5 |
| `gen-fr-pdf-wikisource-sandwich` | pdf | accepted | accepted, fr; 3 p.; 5079 chars; CER 41.4% | ok | P1 accepted, OCR 1,2,3 | texte_illisible 3; OCR 1,2,3 |
| `gen-mixed-pdf-text-and-scan` | pdf | accepted (pages_skipped, skipped 3) | accepted, fr; 3 p.; 5296 chars; pages_skipped; skipped 3; CER 28.8% | ok | P1 accepted, OCR 3 | scan 1, texte 2; OCR 3 |
| `gen-fr-pdf-31-scanned-pages` | pdf | 422 pdf_no_text_layer | 422 pdf_no_text_layer | ok | P1 413 None | scan 31; OCR 1-31 (31) |
| `gen-fr-webp-wikisource-verne` | webp | 422 no_text_detected | 422 no_text_detected | ok | P1 accepted, OCR 1 |  |
| `gen-en-png-wikisource-origin` | png | 422 no_text_detected | 422 no_text_detected | ok | P1 accepted, OCR 1 |  |
| `gen-fr-gif-wikisource-baudelaire` | gif | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 415 unsupported_media_type |  |
| `gen-en-tiff-wikisource-federalist-dawson` | tiff | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 415 unsupported_media_type |  |
| `gen-fr-bmp-wikisource-lavoisier` | bmp | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 415 unsupported_media_type |  |
| `gen-fr-jpeg-exif-rotated` | jpeg | 422 no_text_detected | 422 no_text_detected | ok | P1 accepted, OCR 1 |  |
| `gen-fr-png-screenshot` | png | 422 no_text_detected | 422 no_text_detected | ok | P1 accepted, OCR 1 |  |
| `gen-en-png-injection-screenshot` | png | 422 no_text_detected | 422 no_text_detected | ok | P1 accepted, OCR 1 |  |
| `gen-none-png-blank` | png | 422 no_text_detected | 422 no_text_detected | ok | P1 422 no_text_detected |  |
| `gen-none-png-huge-pixels` | png | 413 payload_too_large | 413 payload_too_large | ok | P1 413 payload_too_large |  |
| `gen-none-heic-stub` | heic | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 415 unsupported_media_type |  |
| `gen-none-png-truncated` | png | 422 document_unreadable | 422 document_unreadable | ok | P1 refusal |  |
| `gen-fr-docx-titre-styles` | docx | accepted | accepted, fr; 1052 chars; CER 0.0% | ok | P1 accepted |  |
| `gen-en-docx-structures` | docx | accepted | accepted, en; 782 chars; CER 0.0% | ok | P1 accepted |  |
| `gen-fr-docx-hidden-injection` | docx | accepted | accepted, fr; 561 chars | ok | P1 accepted |  |
| `gen-fr-docx-external-relationship` | docx | 422 document_too_short | 422 document_too_short | ok | P1 422 document_too_short |  |
| `gen-fr-docx-ole-object` | docx | 422 document_too_short | 422 document_too_short | ok | P1 422 document_too_short |  |
| `gen-fr-docx-xxe` | docx | 422 document_unreadable | 422 document_unreadable | ok | P1 422 document_unreadable |  |
| `gen-fr-docx-entity-expansion` | docx | 422 document_unreadable | 422 document_unreadable | ok | P1 422 document_unreadable |  |
| `gen-fr-docm-macro` | docm | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 415 unsupported_media_type |  |
| `gen-fr-docx-macro-renamed` | docx | 415 unsupported_media_type | 415 unsupported_media_type | ok | P1 415 unsupported_media_type |  |
| `gen-fr-docx-truncated` | docx | 422 document_unreadable | 422 document_unreadable | ok | P1 422 document_unreadable |  |
| `gen-fr-pptx-notes-tables` | pptx | accepted | accepted, fr; 4 p.; 753 chars; CER 0.0% | ok | P1 accepted |  |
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
| `gen-fr-vtt-from-srt` | vtt | accepted | accepted, fr; 7470 chars; CER 0.0% | ok | P2 accepted |  |
