# OCR : google/gemini-3.1-flash-lite

Le 2026-12-04, prompt e6b946a4af75, sortie plafonnée à 8000 jetons, rendu à 150 dpi, 10 pages en parallèle, budget OCR de 25 s par document. Dépense : 0.0628 $ sur un plafond de 0.09 $.

CER : distance d'édition sur la longueur de la vérité, après normalisation du produit ; casse, espaces, barres de tableau et points de conduite mis de côté. Une page échouée compte pour 100 % dans le CER global. Une page non envoyée à l'OCR est notée sur sa couche texte.

## Par groupe

| Groupe | Pages | CER global | CER des pages lues | CER médian | Pages ≤ 3% | Échecs | Coût par page OCR | Durée médiane d'une page | p95 |
|---|---|---|---|---|---|---|---|---|---|
| Wikisource, formules, tableaux, figure | 6 | 4.0 % | 4.0 % | 5.5 % | 1/6 | 0 | 0.00153 $ | 3.1 s | 9.3 s |
| Wikisource, texte courant | 13 | 0.6 % | 0.6 % | 0.5 % | 13/13 | 0 | 0.00155 $ | 2.4 s | 6.3 s |
| Scans générés | 28 | 0.2 % | 0.2 % | 0.0 % | 28/28 | 0 | 0.00129 $ | 2.7 s | 3.3 s |

## Par document

| Document | Pages | Pages OCR | Échecs | Rendu | Phase OCR | Coût | Erreur |
|---|---|---|---|---|---|---|---|
| ws-fr-encyclopedie-t1-p097 | 1 | 1 | 0 | 0.1 s | 9.3 s | 0.00395 $ |  |
| ws-fr-encyclopedie-t1-p007 | 1 | 1 | 0 | 0.1 s | 4.2 s | 0.00190 $ |  |
| ws-fr-verne-tdm-p014 | 1 | 1 | 0 | 0.1 s | 3.0 s | 0.00135 $ |  |
| ws-fr-lavoisier-p077 | 1 | 1 | 0 | 0.1 s | 2.5 s | 0.00087 $ |  |
| ws-fr-rdm-1870-t90-p722 | 1 | 1 | 0 | 0.1 s | 2.4 s | 0.00107 $ |  |
| ws-fr-baudelaire-1861-p324 | 1 | 1 | 0 | 0.0 s | 1.6 s | 0.00081 $ |  |
| ws-fr-poincare-meca-celeste-p034 | 1 | 1 | 0 | 0.1 s | 3.3 s | 0.00145 $ |  |
| ws-fr-hoff-chimie-physique-p008 | 1 | 1 | 0 | 0.1 s | 2.4 s | 0.00107 $ |  |
| ws-fr-sarthe-t1-p460 | 1 | 1 | 0 | 0.1 s | 3.0 s | 0.00125 $ |  |
| ws-en-eb1911-v01-p100 | 1 | 1 | 0 | 0.1 s | 8.5 s | 0.00364 $ |  |
| ws-en-eb1911-v01-p945 | 1 | 1 | 0 | 0.1 s | 1.8 s | 0.00053 $ |  |
| ws-en-origin-1859-p144 | 1 | 1 | 0 | 0.1 s | 2.1 s | 0.00103 $ |  |
| ws-en-psm-v01-p071 | 1 | 1 | 0 | 0.1 s | 5.5 s | 0.00131 $ |  |
| ws-en-leaves-of-grass-1855-p019 | 1 | 1 | 0 | 0.2 s | 2.4 s | 0.00098 $ |  |
| ws-en-calculus-made-easy-p029 | 1 | 1 | 0 | 0.1 s | 5.3 s | 0.00081 $ |  |
| ws-en-granville-calculus-p053 | 1 | 1 | 0 | 0.2 s | 2.5 s | 0.00119 $ |  |
| ws-en-federalist-dawson-p197 | 1 | 1 | 0 | 0.2 s | 2.2 s | 0.00104 $ |  |
| ws-en-wealth-of-nations-v1-p015 | 1 | 1 | 0 | 0.2 s | 1.7 s | 0.00103 $ |  |
| ws-en-hr-rep-94-1476-errata-p001 | 1 | 1 | 0 | 0.1 s | 6.3 s | 0.00404 $ |  |
| gen-fr-pdf-scan-copier | 4 | 4 | 0 | 0.2 s | 3.3 s | 0.00530 $ |  |
| gen-fr-pdf-scan-skewed | 4 | 4 | 0 | 0.2 s | 3.0 s | 0.00569 $ |  |
| gen-en-pdf-scan-low-dpi | 4 | 4 | 0 | 0.2 s | 3.3 s | 0.00448 $ |  |
| gen-en-pdf-scan-sideways | 4 | 4 | 0 | 0.2 s | 2.8 s | 0.00475 $ |  |
| gen-fr-pdf-phone-photo | 3 | 3 | 0 | 0.1 s | 2.3 s | 0.00310 $ |  |
| gen-fr-pdf-wikisource-sandwich | 3 | 3 | 0 | 0.3 s | 4.3 s | 0.00432 $ |  |
| gen-mixed-pdf-text-and-scan | 3 | 1 | 0 | 0.2 s | 2.9 s | 0.00135 $ |  |
| vector-fr-revolution-francaise | 3 | 3 | 0 | 0.2 s | 3.1 s | 0.00445 $ |  |

## Par page

| Document | Page | Statut | CER | Caractères | Durée | Coût | Catégories |
|---|---|---|---|---|---|---|---|
| ws-fr-encyclopedie-t1-p097 | 1 | read | 3.1 % | 6825 | 9.3 s | 0.00395 $ | two_columns, table, old_print |
| ws-fr-encyclopedie-t1-p007 | 1 | read | 1.0 % | 3871 | 4.2 s | 0.00190 $ | one_column, old_print |
| ws-fr-verne-tdm-p014 | 1 | read | 1.4 % | 2136 | 3.0 s | 0.00135 $ | one_column, novel |
| ws-fr-lavoisier-p077 | 1 | read | 1.0 % | 1080 | 2.5 s | 0.00087 $ | one_column, old_print, running_head |
| ws-fr-rdm-1870-t90-p722 | 1 | read | 0.1 % | 1560 | 2.4 s | 0.00107 $ | one_column, dense, periodical |
| ws-fr-baudelaire-1861-p324 | 1 | read | 1.9 % | 415 | 1.6 s | 0.00081 $ | poetry |
| ws-fr-poincare-meca-celeste-p034 | 1 | read | 6.8 % | 1555 | 3.3 s | 0.00145 $ | formulas |
| ws-fr-hoff-chimie-physique-p008 | 1 | read | 0.4 % | 1673 | 2.4 s | 0.00107 $ | one_column, science |
| ws-fr-sarthe-t1-p460 | 1 | read | 6.4 % | 1387 | 3.0 s | 0.00125 $ | table, statistics |
| ws-en-eb1911-v01-p100 | 1 | read | 0.5 % | 8210 | 8.5 s | 0.00364 $ | two_columns, encyclopedia |
| ws-en-eb1911-v01-p945 | 1 | read | 24.3 % | 115 | 1.8 s | 0.00053 $ | figure, captions |
| ws-en-origin-1859-p144 | 1 | read | 0.0 % | 1900 | 2.1 s | 0.00103 $ | one_column, book |
| ws-en-psm-v01-p071 | 1 | read | 0.4 % | 2367 | 5.5 s | 0.00131 $ | one_column, periodical |
| ws-en-leaves-of-grass-1855-p019 | 1 | read | 0.1 % | 1366 | 2.4 s | 0.00098 $ | poetry, long_lines |
| ws-en-calculus-made-easy-p029 | 1 | read | 0.0 % | 1144 | 5.3 s | 0.00081 $ | formulas |
| ws-en-granville-calculus-p053 | 1 | read | 4.5 % | 1871 | 2.5 s | 0.00119 $ | formulas, dense |
| ws-en-federalist-dawson-p197 | 1 | read | 0.5 % | 1937 | 2.2 s | 0.00104 $ | one_column, footnotes |
| ws-en-wealth-of-nations-v1-p015 | 1 | read | 0.0 % | 1212 | 1.7 s | 0.00103 $ | one_column, book |
| ws-en-hr-rep-94-1476-errata-p001 | 1 | read | 0.7 % | 6529 | 6.3 s | 0.00404 $ | typescript, government |
| gen-fr-pdf-scan-copier | 1 | read | 0.0 % | 2741 | 3.3 s | 0.00145 $ | pdf, synthetic, copier |
| gen-fr-pdf-scan-copier | 2 | read | 0.0 % | 2533 | 2.5 s | 0.00135 $ | pdf, synthetic, copier |
| gen-fr-pdf-scan-copier | 3 | read | 0.0 % | 2606 | 2.9 s | 0.00138 $ | pdf, synthetic, copier |
| gen-fr-pdf-scan-copier | 4 | read | 0.0 % | 1853 | 2.5 s | 0.00112 $ | pdf, synthetic, copier |
| gen-fr-pdf-scan-skewed | 1 | read | 0.0 % | 2643 | 3.0 s | 0.00149 $ | pdf, synthetic, skewed |
| gen-fr-pdf-scan-skewed | 2 | read | 0.0 % | 2561 | 2.7 s | 0.00145 $ | pdf, synthetic, skewed |
| gen-fr-pdf-scan-skewed | 3 | read | 0.0 % | 2640 | 2.7 s | 0.00151 $ | pdf, synthetic, skewed |
| gen-fr-pdf-scan-skewed | 4 | read | 0.0 % | 1869 | 2.6 s | 0.00124 $ | pdf, synthetic, skewed |
| gen-en-pdf-scan-low-dpi | 1 | read | 0.0 % | 2727 | 2.8 s | 0.00128 $ | pdf, synthetic, low_resolution |
| gen-en-pdf-scan-low-dpi | 2 | read | 0.0 % | 2329 | 2.6 s | 0.00116 $ | pdf, synthetic, low_resolution |
| gen-en-pdf-scan-low-dpi | 3 | read | 0.0 % | 2675 | 3.3 s | 0.00126 $ | pdf, synthetic, low_resolution |
| gen-en-pdf-scan-low-dpi | 4 | read | 0.0 % | 1172 | 1.5 s | 0.00078 $ | pdf, synthetic, low_resolution |
| gen-en-pdf-scan-sideways | 1 | read | 0.0 % | 2690 | 2.6 s | 0.00133 $ | pdf, synthetic, sideways, upside_down |
| gen-en-pdf-scan-sideways | 2 | read | 0.0 % | 2644 | 2.8 s | 0.00128 $ | pdf, synthetic, sideways, upside_down |
| gen-en-pdf-scan-sideways | 3 | read | 0.0 % | 2639 | 2.6 s | 0.00127 $ | pdf, synthetic, sideways, upside_down |
| gen-en-pdf-scan-sideways | 4 | read | 0.0 % | 1443 | 1.7 s | 0.00087 $ | pdf, synthetic, sideways, upside_down |
| gen-fr-pdf-phone-photo | 1 | read | 0.0 % | 1457 | 2.3 s | 0.00121 $ | pdf, synthetic, phone_photo, perspective, uneven_light |
| gen-fr-pdf-phone-photo | 2 | read | 0.0 % | 1653 | 2.3 s | 0.00125 $ | pdf, synthetic, phone_photo, perspective, uneven_light |
| gen-fr-pdf-phone-photo | 3 | read | 0.0 % | 366 | 1.6 s | 0.00065 $ | pdf, synthetic, phone_photo, perspective, uneven_light |
| gen-fr-pdf-wikisource-sandwich | 1 | read | 1.2 % | 2136 | 2.8 s | 0.00135 $ | pdf, real_scan, existing_ocr_layer, bad_ocr |
| gen-fr-pdf-wikisource-sandwich | 2 | read | 1.0 % | 3871 | 4.3 s | 0.00191 $ | pdf, real_scan, existing_ocr_layer, bad_ocr |
| gen-fr-pdf-wikisource-sandwich | 3 | read | 0.6 % | 1560 | 1.9 s | 0.00106 $ | pdf, real_scan, existing_ocr_layer, bad_ocr |
| gen-mixed-pdf-text-and-scan | 1 | text_layer | 0.0 % | 2741 | n/d | n/d | pdf, mixed_pages, native |
| gen-mixed-pdf-text-and-scan | 2 | text_layer | 0.0 % | 2533 | n/d | n/d | pdf, mixed_pages, native |
| gen-mixed-pdf-text-and-scan | 3 | read | 1.2 % | 2136 | 2.9 s | 0.00135 $ | pdf, mixed_pages, native |
| vector-fr-revolution-francaise | 1 | read | 0.0 % | 2643 | 2.6 s | 0.00149 $ | pdf, synthetic, vector_text |
| vector-fr-revolution-francaise | 2 | read | 0.0 % | 2561 | 3.1 s | 0.00145 $ | pdf, synthetic, vector_text |
| vector-fr-revolution-francaise | 3 | read | 0.0 % | 2640 | 2.9 s | 0.00151 $ | pdf, synthetic, vector_text |

