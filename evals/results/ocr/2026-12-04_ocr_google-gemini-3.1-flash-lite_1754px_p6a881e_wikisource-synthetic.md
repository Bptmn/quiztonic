# OCR : google/gemini-3.1-flash-lite

Le 2026-12-04, prompt 6a881ea02aa2, sortie plafonnée à 8000 jetons, rendu à 1754 pixels sur le plus grand côté, 10 pages en parallèle, budget OCR de 25 s par document. Dépense : 0.0675 $ sur un plafond de 0.09 $.

CER : distance d'édition sur la longueur de la vérité, après normalisation du produit ; casse, espaces, barres de tableau et points de conduite mis de côté. Une page échouée compte pour 100 % dans le CER global. Une page non envoyée à l'OCR est notée sur sa couche texte.

## Par groupe

| Groupe | Pages | CER global | CER des pages lues | CER médian | Pages ≤ 3% | Échecs | Seconds appels | Coût par page OCR | Durée médiane d'une page | p95 |
|---|---|---|---|---|---|---|---|---|---|---|
| Wikisource, formules, tableaux, figure | 6 | 4.5 % | 4.5 % | 5.6 % | 1/6 | 0 | 0 | 0.00156 $ | 2.7 s | 7.7 s |
| Wikisource, texte courant | 13 | 0.6 % | 0.6 % | 0.4 % | 13/13 | 0 | 0 | 0.00160 $ | 2.3 s | 5.9 s |
| Scans générés | 28 | 0.2 % | 0.2 % | 0.0 % | 28/28 | 0 | 2 | 0.00143 $ | 2.6 s | 4.3 s |

## Par document

| Document | Pages | Pages OCR | Échecs | Rendu | Phase OCR | Coût | Erreur |
|---|---|---|---|---|---|---|---|
| ws-fr-encyclopedie-t1-p097 | 1 | 1 | 0 | 0.1 s | 7.7 s | 0.00374 $ |  |
| ws-fr-encyclopedie-t1-p007 | 1 | 1 | 0 | 0.1 s | 3.6 s | 0.00196 $ |  |
| ws-fr-verne-tdm-p014 | 1 | 1 | 0 | 0.1 s | 2.9 s | 0.00141 $ |  |
| ws-fr-lavoisier-p077 | 1 | 1 | 0 | 0.1 s | 1.9 s | 0.00091 $ |  |
| ws-fr-rdm-1870-t90-p722 | 1 | 1 | 0 | 0.1 s | 2.3 s | 0.00112 $ |  |
| ws-fr-baudelaire-1861-p324 | 1 | 1 | 0 | 0.0 s | 1.8 s | 0.00087 $ |  |
| ws-fr-poincare-meca-celeste-p034 | 1 | 1 | 0 | 0.1 s | 2.9 s | 0.00149 $ |  |
| ws-fr-hoff-chimie-physique-p008 | 1 | 1 | 0 | 0.0 s | 2.1 s | 0.00113 $ |  |
| ws-fr-sarthe-t1-p460 | 1 | 1 | 0 | 0.1 s | 2.5 s | 0.00141 $ |  |
| ws-en-eb1911-v01-p100 | 1 | 1 | 0 | 0.1 s | 7.2 s | 0.00369 $ |  |
| ws-en-eb1911-v01-p945 | 1 | 1 | 0 | 0.1 s | 1.5 s | 0.00059 $ |  |
| ws-en-origin-1859-p144 | 1 | 1 | 0 | 0.1 s | 1.9 s | 0.00109 $ |  |
| ws-en-psm-v01-p071 | 1 | 1 | 0 | 0.1 s | 4.6 s | 0.00137 $ |  |
| ws-en-leaves-of-grass-1855-p019 | 1 | 1 | 0 | 0.2 s | 2.2 s | 0.00104 $ |  |
| ws-en-calculus-made-easy-p029 | 1 | 1 | 0 | 0.1 s | 4.7 s | 0.00087 $ |  |
| ws-en-granville-calculus-p053 | 1 | 1 | 0 | 0.2 s | 2.5 s | 0.00129 $ |  |
| ws-en-federalist-dawson-p197 | 1 | 1 | 0 | 0.1 s | 1.9 s | 0.00110 $ |  |
| ws-en-wealth-of-nations-v1-p015 | 1 | 1 | 0 | 0.2 s | 2.4 s | 0.00109 $ |  |
| ws-en-hr-rep-94-1476-errata-p001 | 1 | 1 | 0 | 0.1 s | 5.9 s | 0.00410 $ |  |
| gen-fr-pdf-scan-copier | 4 | 4 | 0 | 0.2 s | 3.2 s | 0.00553 $ |  |
| gen-fr-pdf-scan-skewed | 4 | 4 | 0 | 0.2 s | 2.9 s | 0.00592 $ |  |
| gen-en-pdf-scan-low-dpi | 4 | 4 | 0 | 0.2 s | 3.0 s | 0.00471 $ |  |
| gen-en-pdf-scan-sideways | 4 | 4 | 0 | 0.2 s | 5.0 s | 0.00725 $ |  |
| gen-fr-pdf-phone-photo | 3 | 3 | 0 | 0.1 s | 2.4 s | 0.00328 $ |  |
| gen-fr-pdf-wikisource-sandwich | 3 | 3 | 0 | 0.3 s | 3.8 s | 0.00448 $ |  |
| gen-mixed-pdf-text-and-scan | 3 | 1 | 0 | 0.1 s | 2.3 s | 0.00141 $ |  |
| vector-fr-revolution-francaise | 3 | 3 | 0 | 0.2 s | 2.9 s | 0.00463 $ |  |

## Par page

| Document | Page | Statut | Appels | CER | Caractères | Durée | Coût | Catégories |
|---|---|---|---|---|---|---|---|---|
| ws-fr-encyclopedie-t1-p097 | 1 | read | 1 | 3.1 % | 6825 | 7.7 s | 0.00374 $ | two_columns, table, old_print |
| ws-fr-encyclopedie-t1-p007 | 1 | read | 1 | 1.2 % | 3871 | 3.6 s | 0.00196 $ | one_column, old_print |
| ws-fr-verne-tdm-p014 | 1 | read | 1 | 1.2 % | 2136 | 2.9 s | 0.00141 $ | one_column, novel |
| ws-fr-lavoisier-p077 | 1 | read | 1 | 0.2 % | 1080 | 1.9 s | 0.00091 $ | one_column, old_print, running_head |
| ws-fr-rdm-1870-t90-p722 | 1 | read | 1 | 0.1 % | 1560 | 2.3 s | 0.00112 $ | one_column, dense, periodical |
| ws-fr-baudelaire-1861-p324 | 1 | read | 1 | 1.7 % | 415 | 1.8 s | 0.00087 $ | poetry |
| ws-fr-poincare-meca-celeste-p034 | 1 | read | 1 | 6.8 % | 1555 | 2.9 s | 0.00149 $ | formulas |
| ws-fr-hoff-chimie-physique-p008 | 1 | read | 1 | 0.4 % | 1673 | 2.1 s | 0.00113 $ | one_column, science |
| ws-fr-sarthe-t1-p460 | 1 | read | 1 | 10.6 % | 1387 | 2.5 s | 0.00141 $ | table, statistics |
| ws-en-eb1911-v01-p100 | 1 | read | 1 | 0.5 % | 8210 | 7.2 s | 0.00369 $ | two_columns, encyclopedia |
| ws-en-eb1911-v01-p945 | 1 | read | 1 | 24.3 % | 115 | 1.4 s | 0.00059 $ | figure, captions |
| ws-en-origin-1859-p144 | 1 | read | 1 | 0.0 % | 1900 | 1.9 s | 0.00109 $ | one_column, book |
| ws-en-psm-v01-p071 | 1 | read | 1 | 0.4 % | 2367 | 4.6 s | 0.00137 $ | one_column, periodical |
| ws-en-leaves-of-grass-1855-p019 | 1 | read | 1 | 0.1 % | 1366 | 2.2 s | 0.00104 $ | poetry, long_lines |
| ws-en-calculus-made-easy-p029 | 1 | read | 1 | 0.0 % | 1144 | 4.7 s | 0.00087 $ | formulas |
| ws-en-granville-calculus-p053 | 1 | read | 1 | 4.5 % | 1871 | 2.5 s | 0.00129 $ | formulas, dense |
| ws-en-federalist-dawson-p197 | 1 | read | 1 | 0.5 % | 1937 | 1.9 s | 0.00110 $ | one_column, footnotes |
| ws-en-wealth-of-nations-v1-p015 | 1 | read | 1 | 0.0 % | 1212 | 2.4 s | 0.00109 $ | one_column, book |
| ws-en-hr-rep-94-1476-errata-p001 | 1 | read | 1 | 0.9 % | 6529 | 5.9 s | 0.00410 $ | typescript, government |
| gen-fr-pdf-scan-copier | 1 | read | 1 | 0.0 % | 2741 | 3.2 s | 0.00151 $ | pdf, synthetic, copier |
| gen-fr-pdf-scan-copier | 2 | read | 1 | 0.0 % | 2533 | 2.5 s | 0.00141 $ | pdf, synthetic, copier |
| gen-fr-pdf-scan-copier | 3 | read | 1 | 0.0 % | 2606 | 2.9 s | 0.00143 $ | pdf, synthetic, copier |
| gen-fr-pdf-scan-copier | 4 | read | 1 | 0.0 % | 1853 | 2.6 s | 0.00118 $ | pdf, synthetic, copier |
| gen-fr-pdf-scan-skewed | 1 | read | 1 | 0.0 % | 2643 | 2.8 s | 0.00155 $ | pdf, synthetic, skewed |
| gen-fr-pdf-scan-skewed | 2 | read | 1 | 0.0 % | 2561 | 2.6 s | 0.00151 $ | pdf, synthetic, skewed |
| gen-fr-pdf-scan-skewed | 3 | read | 1 | 0.0 % | 2640 | 2.9 s | 0.00157 $ | pdf, synthetic, skewed |
| gen-fr-pdf-scan-skewed | 4 | read | 1 | 0.0 % | 1869 | 2.6 s | 0.00129 $ | pdf, synthetic, skewed |
| gen-en-pdf-scan-low-dpi | 1 | read | 1 | 0.0 % | 2727 | 2.5 s | 0.00133 $ | pdf, synthetic, low_resolution |
| gen-en-pdf-scan-low-dpi | 2 | read | 1 | 0.0 % | 2329 | 3.0 s | 0.00122 $ | pdf, synthetic, low_resolution |
| gen-en-pdf-scan-low-dpi | 3 | read | 1 | 0.0 % | 2675 | 2.7 s | 0.00132 $ | pdf, synthetic, low_resolution |
| gen-en-pdf-scan-low-dpi | 4 | read | 1 | 0.0 % | 1172 | 1.7 s | 0.00084 $ | pdf, synthetic, low_resolution |
| gen-en-pdf-scan-sideways | 1 | read | 1 | 0.0 % | 2690 | 2.4 s | 0.00139 $ | pdf, synthetic, sideways, upside_down |
| gen-en-pdf-scan-sideways | 2 | read | 2 | 0.0 % | 2644 | 4.9 s | 0.00268 $ | pdf, synthetic, sideways, upside_down |
| gen-en-pdf-scan-sideways | 3 | read | 1 | 0.0 % | 2639 | 2.3 s | 0.00133 $ | pdf, synthetic, sideways, upside_down |
| gen-en-pdf-scan-sideways | 4 | read | 2 | 0.0 % | 1443 | 4.3 s | 0.00185 $ | pdf, synthetic, sideways, upside_down |
| gen-fr-pdf-phone-photo | 1 | read | 1 | 0.0 % | 1457 | 2.2 s | 0.00127 $ | pdf, synthetic, phone_photo, perspective, uneven_light |
| gen-fr-pdf-phone-photo | 2 | read | 1 | 0.0 % | 1653 | 2.4 s | 0.00130 $ | pdf, synthetic, phone_photo, perspective, uneven_light |
| gen-fr-pdf-phone-photo | 3 | read | 1 | 0.0 % | 366 | 1.0 s | 0.00071 $ | pdf, synthetic, phone_photo, perspective, uneven_light |
| gen-fr-pdf-wikisource-sandwich | 1 | read | 1 | 1.2 % | 2136 | 2.8 s | 0.00141 $ | pdf, real_scan, existing_ocr_layer, bad_ocr |
| gen-fr-pdf-wikisource-sandwich | 2 | read | 1 | 1.5 % | 3871 | 3.8 s | 0.00195 $ | pdf, real_scan, existing_ocr_layer, bad_ocr |
| gen-fr-pdf-wikisource-sandwich | 3 | read | 1 | 0.3 % | 1560 | 2.3 s | 0.00113 $ | pdf, real_scan, existing_ocr_layer, bad_ocr |
| gen-mixed-pdf-text-and-scan | 1 | text_layer |  | 0.0 % | 2741 | n/d | n/d | pdf, mixed_pages, native |
| gen-mixed-pdf-text-and-scan | 2 | text_layer |  | 0.0 % | 2533 | n/d | n/d | pdf, mixed_pages, native |
| gen-mixed-pdf-text-and-scan | 3 | read | 1 | 1.2 % | 2136 | 2.3 s | 0.00141 $ | pdf, mixed_pages, native |
| vector-fr-revolution-francaise | 1 | read | 1 | 0.0 % | 2643 | 2.7 s | 0.00155 $ | pdf, synthetic, vector_text |
| vector-fr-revolution-francaise | 2 | read | 1 | 0.0 % | 2561 | 2.8 s | 0.00151 $ | pdf, synthetic, vector_text |
| vector-fr-revolution-francaise | 3 | read | 1 | 0.0 % | 2640 | 2.9 s | 0.00157 $ | pdf, synthetic, vector_text |

