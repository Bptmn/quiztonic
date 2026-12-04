# OCR : anthropic/claude-haiku-5.5

Le 2026-12-04, prompt e6b946a4af75, sortie plafonnée à 8000 jetons, rendu à 150 dpi, 10 pages en parallèle, budget OCR de 25 s par document. Dépense : 0.0427 $ sur un plafond de 0.05 $.

CER : distance d'édition sur la longueur de la vérité, après normalisation du produit ; casse, espaces, barres de tableau et points de conduite mis de côté. Une page échouée compte pour 100 % dans le CER global. Une page non envoyée à l'OCR est notée sur sa couche texte.

## Par groupe

| Groupe | Pages | CER global | CER des pages lues | CER médian | Pages ≤ 3% | Échecs | Coût par page OCR | Durée médiane d'une page | p95 |
|---|---|---|---|---|---|---|---|---|---|
| Wikisource, formules, tableaux, figure | 6 | 3.7 % | 3.7 % | 6.6 % | 2/6 | 0 | 0.00096 $ | 3.3 s | 11.6 s |
| Wikisource, texte courant | 13 | 11.5 % | 0.3 % | 0.2 % | 12/13 | 1 | 0.00093 $ | 3.0 s | 9.4 s |
| Scans générés | 28 | 0.9 % | 0.2 % | 0.0 % | 27/28 | 1 | 0.00097 $ | 3.7 s | 9.0 s |

## Par document

| Document | Pages | Pages OCR | Échecs | Rendu | Phase OCR | Coût | Erreur |
|---|---|---|---|---|---|---|---|
| ws-fr-encyclopedie-t1-p097 | 1 | 1 | 0 | 0.1 s | 11.6 s | 0.00204 $ |  |
| ws-fr-encyclopedie-t1-p007 | 1 | 1 | 1 | 0.1 s | 3.6 s | 0.00070 $ |  |
| ws-fr-verne-tdm-p014 | 1 | 1 | 0 | 0.2 s | 4.1 s | 0.00095 $ |  |
| ws-fr-lavoisier-p077 | 1 | 1 | 0 | 0.1 s | 2.3 s | 0.00063 $ |  |
| ws-fr-rdm-1870-t90-p722 | 1 | 1 | 0 | 0.1 s | 3.0 s | 0.00078 $ |  |
| ws-fr-baudelaire-1861-p324 | 1 | 1 | 0 | 0.0 s | 1.8 s | 0.00054 $ |  |
| ws-fr-poincare-meca-celeste-p034 | 1 | 1 | 0 | 0.1 s | 3.5 s | 0.00088 $ |  |
| ws-fr-hoff-chimie-physique-p008 | 1 | 1 | 0 | 0.0 s | 2.9 s | 0.00079 $ |  |
| ws-fr-sarthe-t1-p460 | 1 | 1 | 0 | 0.1 s | 3.4 s | 0.00091 $ |  |
| ws-en-eb1911-v01-p100 | 1 | 1 | 0 | 0.1 s | 9.4 s | 0.00189 $ |  |
| ws-en-eb1911-v01-p945 | 1 | 1 | 0 | 0.1 s | 1.4 s | 0.00046 $ |  |
| ws-en-origin-1859-p144 | 1 | 1 | 0 | 0.1 s | 2.8 s | 0.00070 $ |  |
| ws-en-psm-v01-p071 | 1 | 1 | 0 | 0.1 s | 3.5 s | 0.00092 $ |  |
| ws-en-leaves-of-grass-1855-p019 | 1 | 1 | 0 | 0.2 s | 2.5 s | 0.00070 $ |  |
| ws-en-calculus-made-easy-p029 | 1 | 1 | 0 | 0.1 s | 2.0 s | 0.00062 $ |  |
| ws-en-granville-calculus-p053 | 1 | 1 | 0 | 0.2 s | 3.3 s | 0.00084 $ |  |
| ws-en-federalist-dawson-p197 | 1 | 1 | 0 | 0.2 s | 3.5 s | 0.00077 $ |  |
| ws-en-wealth-of-nations-v1-p015 | 1 | 1 | 0 | 0.2 s | 3.1 s | 0.00073 $ |  |
| ws-en-hr-rep-94-1476-errata-p001 | 1 | 1 | 0 | 0.1 s | 9.9 s | 0.00178 $ |  |
| gen-fr-pdf-scan-copier | 4 | 4 | 0 | 0.2 s | 4.2 s | 0.00356 $ |  |
| gen-fr-pdf-scan-skewed | 4 | 4 | 0 | 0.2 s | 4.4 s | 0.00353 $ |  |
| gen-en-pdf-scan-low-dpi | 4 | 4 | 0 | 0.2 s | 3.7 s | 0.00296 $ |  |
| gen-en-pdf-scan-sideways | 4 | 4 | 0 | 0.2 s | 12.2 s | 0.00646 $ |  |
| gen-fr-pdf-phone-photo | 3 | 3 | 0 | 0.1 s | 3.6 s | 0.00241 $ |  |
| gen-fr-pdf-wikisource-sandwich | 3 | 3 | 1 | 0.3 s | 3.7 s | 0.00243 $ |  |
| gen-mixed-pdf-text-and-scan | 3 | 1 | 0 | 0.2 s | 3.7 s | 0.00095 $ |  |
| vector-fr-revolution-francaise | 3 | 3 | 0 | 0.2 s | 3.8 s | 0.00276 $ |  |

## Par page

| Document | Page | Statut | CER | Caractères | Durée | Coût | Catégories |
|---|---|---|---|---|---|---|---|
| ws-fr-encyclopedie-t1-p097 | 1 | read | 0.6 % | 6825 | 11.6 s | 0.00204 $ | two_columns, table, old_print |
| ws-fr-encyclopedie-t1-p007 | 1 | failed | 100.0 % | 3871 | 3.6 s | 0.00070 $ | one_column, old_print |
| ws-fr-verne-tdm-p014 | 1 | read | 1.2 % | 2136 | 4.1 s | 0.00095 $ | one_column, novel |
| ws-fr-lavoisier-p077 | 1 | read | 0.2 % | 1080 | 2.3 s | 0.00063 $ | one_column, old_print, running_head |
| ws-fr-rdm-1870-t90-p722 | 1 | read | 0.1 % | 1560 | 3.0 s | 0.00078 $ | one_column, dense, periodical |
| ws-fr-baudelaire-1861-p324 | 1 | read | 1.7 % | 415 | 1.8 s | 0.00054 $ | poetry |
| ws-fr-poincare-meca-celeste-p034 | 1 | read | 12.2 % | 1555 | 3.5 s | 0.00088 $ | formulas |
| ws-fr-hoff-chimie-physique-p008 | 1 | read | 0.4 % | 1673 | 2.9 s | 0.00079 $ | one_column, science |
| ws-fr-sarthe-t1-p460 | 1 | read | 5.8 % | 1387 | 3.4 s | 0.00091 $ | table, statistics |
| ws-en-eb1911-v01-p100 | 1 | read | 0.1 % | 8210 | 9.4 s | 0.00189 $ | two_columns, encyclopedia |
| ws-en-eb1911-v01-p945 | 1 | read | 24.3 % | 115 | 1.4 s | 0.00046 $ | figure, captions |
| ws-en-origin-1859-p144 | 1 | read | 0.0 % | 1900 | 2.8 s | 0.00070 $ | one_column, book |
| ws-en-psm-v01-p071 | 1 | read | 0.4 % | 2367 | 3.5 s | 0.00092 $ | one_column, periodical |
| ws-en-leaves-of-grass-1855-p019 | 1 | read | 0.0 % | 1366 | 2.5 s | 0.00070 $ | poetry, long_lines |
| ws-en-calculus-made-easy-p029 | 1 | read | 0.0 % | 1144 | 2.0 s | 0.00062 $ | formulas |
| ws-en-granville-calculus-p053 | 1 | read | 7.4 % | 1871 | 3.3 s | 0.00084 $ | formulas, dense |
| ws-en-federalist-dawson-p197 | 1 | read | 0.2 % | 1937 | 3.5 s | 0.00077 $ | one_column, footnotes |
| ws-en-wealth-of-nations-v1-p015 | 1 | read | 0.7 % | 1212 | 3.1 s | 0.00073 $ | one_column, book |
| ws-en-hr-rep-94-1476-errata-p001 | 1 | read | 0.2 % | 6529 | 9.9 s | 0.00178 $ | typescript, government |
| gen-fr-pdf-scan-copier | 1 | read | 0.0 % | 2741 | 4.2 s | 0.00095 $ | pdf, synthetic, copier |
| gen-fr-pdf-scan-copier | 2 | read | 0.0 % | 2533 | 3.7 s | 0.00092 $ | pdf, synthetic, copier |
| gen-fr-pdf-scan-copier | 3 | read | 0.0 % | 2606 | 3.9 s | 0.00092 $ | pdf, synthetic, copier |
| gen-fr-pdf-scan-copier | 4 | read | 0.0 % | 1853 | 3.1 s | 0.00077 $ | pdf, synthetic, copier |
| gen-fr-pdf-scan-skewed | 1 | read | 0.0 % | 2643 | 4.0 s | 0.00093 $ | pdf, synthetic, skewed |
| gen-fr-pdf-scan-skewed | 2 | read | 0.2 % | 2561 | 3.9 s | 0.00090 $ | pdf, synthetic, skewed |
| gen-fr-pdf-scan-skewed | 3 | read | 0.0 % | 2640 | 3.8 s | 0.00093 $ | pdf, synthetic, skewed |
| gen-fr-pdf-scan-skewed | 4 | read | 0.0 % | 1869 | 4.4 s | 0.00078 $ | pdf, synthetic, skewed |
| gen-en-pdf-scan-low-dpi | 1 | read | 1.0 % | 2727 | 3.7 s | 0.00083 $ | pdf, synthetic, low_resolution |
| gen-en-pdf-scan-low-dpi | 2 | read | 0.0 % | 2329 | 3.3 s | 0.00078 $ | pdf, synthetic, low_resolution |
| gen-en-pdf-scan-low-dpi | 3 | read | 0.0 % | 2675 | 3.3 s | 0.00079 $ | pdf, synthetic, low_resolution |
| gen-en-pdf-scan-low-dpi | 4 | read | 0.0 % | 1172 | 2.1 s | 0.00056 $ | pdf, synthetic, low_resolution |
| gen-en-pdf-scan-sideways | 1 | read | 0.0 % | 2690 | 9.0 s | 0.00163 $ | pdf, synthetic, sideways, upside_down |
| gen-en-pdf-scan-sideways | 2 | read | 0.0 % | 2644 | 12.2 s | 0.00211 $ | pdf, synthetic, sideways, upside_down |
| gen-en-pdf-scan-sideways | 3 | read | 0.0 % | 2639 | 8.6 s | 0.00162 $ | pdf, synthetic, sideways, upside_down |
| gen-en-pdf-scan-sideways | 4 | read | 0.0 % | 1443 | 5.7 s | 0.00111 $ | pdf, synthetic, sideways, upside_down |
| gen-fr-pdf-phone-photo | 1 | read | 0.0 % | 1457 | 2.9 s | 0.00088 $ | pdf, synthetic, phone_photo, perspective, uneven_light |
| gen-fr-pdf-phone-photo | 2 | read | 0.0 % | 1653 | 3.6 s | 0.00091 $ | pdf, synthetic, phone_photo, perspective, uneven_light |
| gen-fr-pdf-phone-photo | 3 | read | 0.0 % | 366 | 1.5 s | 0.00062 $ | pdf, synthetic, phone_photo, perspective, uneven_light |
| gen-fr-pdf-wikisource-sandwich | 1 | read | 1.2 % | 2136 | 3.7 s | 0.00095 $ | pdf, real_scan, existing_ocr_layer, bad_ocr |
| gen-fr-pdf-wikisource-sandwich | 2 | failed | 11.8 % | 3871 | 3.5 s | 0.00070 $ | pdf, real_scan, existing_ocr_layer, bad_ocr |
| gen-fr-pdf-wikisource-sandwich | 3 | read | 0.8 % | 1560 | 3.5 s | 0.00079 $ | pdf, real_scan, existing_ocr_layer, bad_ocr |
| gen-mixed-pdf-text-and-scan | 1 | text_layer | 0.0 % | 2741 | n/d | n/d | pdf, mixed_pages, native |
| gen-mixed-pdf-text-and-scan | 2 | text_layer | 0.0 % | 2533 | n/d | n/d | pdf, mixed_pages, native |
| gen-mixed-pdf-text-and-scan | 3 | read | 1.2 % | 2136 | 3.7 s | 0.00095 $ | pdf, mixed_pages, native |
| vector-fr-revolution-francaise | 1 | read | 0.0 % | 2643 | 3.8 s | 0.00093 $ | pdf, synthetic, vector_text |
| vector-fr-revolution-francaise | 2 | read | 0.0 % | 2561 | 3.6 s | 0.00090 $ | pdf, synthetic, vector_text |
| vector-fr-revolution-francaise | 3 | read | 0.0 % | 2640 | 3.7 s | 0.00093 $ | pdf, synthetic, vector_text |

