# OCR : openai/gpt-5.4-nano (effort none)

Le 2026-12-04, prompt e6b946a4af75, sortie plafonnée à 8000 jetons, rendu à 150 dpi, 10 pages en parallèle, budget OCR de 25 s par document. Dépense : 0.0661 $ sur un plafond de 0.08 $.

CER : distance d'édition sur la longueur de la vérité, après normalisation du produit ; casse, espaces, barres de tableau et points de conduite mis de côté. Une page échouée compte pour 100 % dans le CER global. Une page non envoyée à l'OCR est notée sur sa couche texte.

## Par groupe

| Groupe | Pages | CER global | CER des pages lues | CER médian | Pages ≤ 3% | Échecs | Coût par page OCR | Durée médiane d'une page | p95 |
|---|---|---|---|---|---|---|---|---|---|
| Wikisource, formules, tableaux, figure | 6 | 20.2 % | 20.2 % | 9.7 % | 1/6 | 0 | 0.00148 $ | 4.0 s | 14.8 s |
| Wikisource, texte courant | 13 | 4.2 % | 4.2 % | 1.3 % | 10/13 | 0 | 0.00170 $ | 4.9 s | 14.1 s |
| Scans générés | 28 | 14.1 % | 14.1 % | 0.3 % | 22/28 | 0 | 0.00135 $ | 5.0 s | 6.8 s |

## Par document

| Document | Pages | Pages OCR | Échecs | Rendu | Phase OCR | Coût | Erreur |
|---|---|---|---|---|---|---|---|
| ws-fr-encyclopedie-t1-p097 | 1 | 1 | 0 | 0.1 s | 14.8 s | 0.00344 $ |  |
| ws-fr-encyclopedie-t1-p007 | 1 | 1 | 0 | 0.1 s | 10.2 s | 0.00229 $ |  |
| ws-fr-verne-tdm-p014 | 1 | 1 | 0 | 0.2 s | 6.1 s | 0.00151 $ |  |
| ws-fr-lavoisier-p077 | 1 | 1 | 0 | 0.1 s | 3.5 s | 0.00109 $ |  |
| ws-fr-rdm-1870-t90-p722 | 1 | 1 | 0 | 0.1 s | 4.3 s | 0.00126 $ |  |
| ws-fr-baudelaire-1861-p324 | 1 | 1 | 0 | 0.0 s | 5.6 s | 0.00156 $ |  |
| ws-fr-poincare-meca-celeste-p034 | 1 | 1 | 0 | 0.1 s | 4.5 s | 0.00142 $ |  |
| ws-fr-hoff-chimie-physique-p008 | 1 | 1 | 0 | 0.0 s | 3.8 s | 0.00125 $ |  |
| ws-fr-sarthe-t1-p460 | 1 | 1 | 0 | 0.1 s | 5.4 s | 0.00144 $ |  |
| ws-en-eb1911-v01-p100 | 1 | 1 | 0 | 0.1 s | 14.5 s | 0.00323 $ |  |
| ws-en-eb1911-v01-p945 | 1 | 1 | 0 | 0.1 s | 2.3 s | 0.00078 $ |  |
| ws-en-origin-1859-p144 | 1 | 1 | 0 | 0.1 s | 4.0 s | 0.00127 $ |  |
| ws-en-psm-v01-p071 | 1 | 1 | 0 | 0.1 s | 5.6 s | 0.00144 $ |  |
| ws-en-leaves-of-grass-1855-p019 | 1 | 1 | 0 | 0.2 s | 4.1 s | 0.00119 $ |  |
| ws-en-calculus-made-easy-p029 | 1 | 1 | 0 | 0.1 s | 3.6 s | 0.00109 $ |  |
| ws-en-granville-calculus-p053 | 1 | 1 | 0 | 0.2 s | 1.4 s | 0.00073 $ |  |
| ws-en-federalist-dawson-p197 | 1 | 1 | 0 | 0.2 s | 4.0 s | 0.00120 $ |  |
| ws-en-wealth-of-nations-v1-p015 | 1 | 1 | 0 | 0.2 s | 4.9 s | 0.00131 $ |  |
| ws-en-hr-rep-94-1476-errata-p001 | 1 | 1 | 0 | 0.1 s | 14.1 s | 0.00347 $ |  |
| gen-fr-pdf-scan-copier | 4 | 4 | 0 | 0.2 s | 5.5 s | 0.00548 $ |  |
| gen-fr-pdf-scan-skewed | 4 | 4 | 0 | 0.2 s | 6.2 s | 0.00588 $ |  |
| gen-en-pdf-scan-low-dpi | 4 | 4 | 0 | 0.2 s | 5.3 s | 0.00490 $ |  |
| gen-en-pdf-scan-sideways | 4 | 4 | 0 | 0.2 s | 6.8 s | 0.00520 $ |  |
| gen-fr-pdf-phone-photo | 3 | 3 | 0 | 0.1 s | 4.5 s | 0.00352 $ |  |
| gen-fr-pdf-wikisource-sandwich | 3 | 3 | 0 | 0.4 s | 7.7 s | 0.00476 $ |  |
| gen-mixed-pdf-text-and-scan | 3 | 1 | 0 | 0.2 s | 4.9 s | 0.00100 $ |  |
| vector-fr-revolution-francaise | 3 | 3 | 0 | 0.2 s | 5.3 s | 0.00440 $ |  |

## Par page

| Document | Page | Statut | CER | Caractères | Durée | Coût | Catégories |
|---|---|---|---|---|---|---|---|
| ws-fr-encyclopedie-t1-p097 | 1 | read | 6.3 % | 6825 | 14.8 s | 0.00344 $ | two_columns, table, old_print |
| ws-fr-encyclopedie-t1-p007 | 1 | read | 21.6 % | 3871 | 10.2 s | 0.00229 $ | one_column, old_print |
| ws-fr-verne-tdm-p014 | 1 | read | 1.3 % | 2136 | 6.1 s | 0.00151 $ | one_column, novel |
| ws-fr-lavoisier-p077 | 1 | read | 2.4 % | 1080 | 3.5 s | 0.00109 $ | one_column, old_print, running_head |
| ws-fr-rdm-1870-t90-p722 | 1 | read | 1.1 % | 1560 | 4.3 s | 0.00126 $ | one_column, dense, periodical |
| ws-fr-baudelaire-1861-p324 | 1 | read | 5.8 % | 415 | 5.6 s | 0.00156 $ | poetry |
| ws-fr-poincare-meca-celeste-p034 | 1 | read | 10.0 % | 1555 | 4.5 s | 0.00142 $ | formulas |
| ws-fr-hoff-chimie-physique-p008 | 1 | read | 1.6 % | 1673 | 3.8 s | 0.00125 $ | one_column, science |
| ws-fr-sarthe-t1-p460 | 1 | read | 9.5 % | 1387 | 5.4 s | 0.00144 $ | table, statistics |
| ws-en-eb1911-v01-p100 | 1 | read | 3.9 % | 8210 | 14.5 s | 0.00323 $ | two_columns, encyclopedia |
| ws-en-eb1911-v01-p945 | 1 | read | 24.3 % | 115 | 2.3 s | 0.00078 $ | figure, captions |
| ws-en-origin-1859-p144 | 1 | read | 0.0 % | 1900 | 4.0 s | 0.00127 $ | one_column, book |
| ws-en-psm-v01-p071 | 1 | read | 0.5 % | 2367 | 5.6 s | 0.00144 $ | one_column, periodical |
| ws-en-leaves-of-grass-1855-p019 | 1 | read | 0.4 % | 1366 | 4.1 s | 0.00119 $ | poetry, long_lines |
| ws-en-calculus-made-easy-p029 | 1 | read | 0.2 % | 1144 | 3.6 s | 0.00109 $ | formulas |
| ws-en-granville-calculus-p053 | 1 | read | 99.2 % | 1871 | 1.4 s | 0.00073 $ | formulas, dense |
| ws-en-federalist-dawson-p197 | 1 | read | 0.6 % | 1937 | 4.0 s | 0.00120 $ | one_column, footnotes |
| ws-en-wealth-of-nations-v1-p015 | 1 | read | 2.6 % | 1212 | 4.9 s | 0.00131 $ | one_column, book |
| ws-en-hr-rep-94-1476-errata-p001 | 1 | read | 1.2 % | 6529 | 14.1 s | 0.00347 $ | typescript, government |
| gen-fr-pdf-scan-copier | 1 | read | 0.0 % | 2741 | 5.5 s | 0.00149 $ | pdf, synthetic, copier |
| gen-fr-pdf-scan-copier | 2 | read | 0.1 % | 2533 | 5.0 s | 0.00139 $ | pdf, synthetic, copier |
| gen-fr-pdf-scan-copier | 3 | read | 0.0 % | 2606 | 5.2 s | 0.00141 $ | pdf, synthetic, copier |
| gen-fr-pdf-scan-copier | 4 | read | 0.2 % | 1853 | 4.5 s | 0.00119 $ | pdf, synthetic, copier |
| gen-fr-pdf-scan-skewed | 1 | read | 22.2 % | 2643 | 6.2 s | 0.00164 $ | pdf, synthetic, skewed |
| gen-fr-pdf-scan-skewed | 2 | read | 0.7 % | 2561 | 6.0 s | 0.00151 $ | pdf, synthetic, skewed |
| gen-fr-pdf-scan-skewed | 3 | read | 2.6 % | 2640 | 5.1 s | 0.00146 $ | pdf, synthetic, skewed |
| gen-fr-pdf-scan-skewed | 4 | read | 0.7 % | 1869 | 4.4 s | 0.00127 $ | pdf, synthetic, skewed |
| gen-en-pdf-scan-low-dpi | 1 | read | 0.1 % | 2727 | 5.3 s | 0.00135 $ | pdf, synthetic, low_resolution |
| gen-en-pdf-scan-low-dpi | 2 | read | 0.0 % | 2329 | 4.3 s | 0.00130 $ | pdf, synthetic, low_resolution |
| gen-en-pdf-scan-low-dpi | 3 | read | 0.0 % | 2675 | 4.5 s | 0.00132 $ | pdf, synthetic, low_resolution |
| gen-en-pdf-scan-low-dpi | 4 | read | 0.0 % | 1172 | 3.0 s | 0.00093 $ | pdf, synthetic, low_resolution |
| gen-en-pdf-scan-sideways | 1 | read | 106.1 % | 2690 | 6.8 s | 0.00176 $ | pdf, synthetic, sideways, upside_down |
| gen-en-pdf-scan-sideways | 2 | read | 78.6 % | 2644 | 3.2 s | 0.00091 $ | pdf, synthetic, sideways, upside_down |
| gen-en-pdf-scan-sideways | 3 | read | 76.7 % | 2639 | 5.4 s | 0.00147 $ | pdf, synthetic, sideways, upside_down |
| gen-en-pdf-scan-sideways | 4 | read | 81.7 % | 1443 | 3.3 s | 0.00106 $ | pdf, synthetic, sideways, upside_down |
| gen-fr-pdf-phone-photo | 1 | read | 0.1 % | 1457 | 4.5 s | 0.00131 $ | pdf, synthetic, phone_photo, perspective, uneven_light |
| gen-fr-pdf-phone-photo | 2 | read | 0.4 % | 1653 | 4.5 s | 0.00134 $ | pdf, synthetic, phone_photo, perspective, uneven_light |
| gen-fr-pdf-phone-photo | 3 | read | 0.5 % | 366 | 2.3 s | 0.00087 $ | pdf, synthetic, phone_photo, perspective, uneven_light |
| gen-fr-pdf-wikisource-sandwich | 1 | read | 1.6 % | 2136 | 5.0 s | 0.00150 $ | pdf, real_scan, existing_ocr_layer, bad_ocr |
| gen-fr-pdf-wikisource-sandwich | 2 | read | 3.2 % | 3871 | 7.7 s | 0.00200 $ | pdf, real_scan, existing_ocr_layer, bad_ocr |
| gen-fr-pdf-wikisource-sandwich | 3 | read | 1.2 % | 1560 | 4.4 s | 0.00126 $ | pdf, real_scan, existing_ocr_layer, bad_ocr |
| gen-mixed-pdf-text-and-scan | 1 | text_layer | 0.0 % | 2741 | n/d | n/d | pdf, mixed_pages, native |
| gen-mixed-pdf-text-and-scan | 2 | text_layer | 0.0 % | 2533 | n/d | n/d | pdf, mixed_pages, native |
| gen-mixed-pdf-text-and-scan | 3 | read | 1.3 % | 2136 | 4.9 s | 0.00100 $ | pdf, mixed_pages, native |
| vector-fr-revolution-francaise | 1 | read | 0.0 % | 2643 | 5.2 s | 0.00147 $ | pdf, synthetic, vector_text |
| vector-fr-revolution-francaise | 2 | read | 0.0 % | 2561 | 5.3 s | 0.00145 $ | pdf, synthetic, vector_text |
| vector-fr-revolution-francaise | 3 | read | 0.0 % | 2640 | 5.3 s | 0.00147 $ | pdf, synthetic, vector_text |

