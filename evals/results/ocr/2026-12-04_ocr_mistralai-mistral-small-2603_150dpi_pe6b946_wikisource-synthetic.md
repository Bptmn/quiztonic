# OCR : mistralai/mistral-small-2603

Le 2026-12-04, prompt e6b946a4af75, sortie plafonnée à 8000 jetons, rendu à 150 dpi, 10 pages en parallèle, budget OCR de 25 s par document. Dépense : 0.0333 $ sur un plafond de 0.05 $.

CER : distance d'édition sur la longueur de la vérité, après normalisation du produit ; casse, espaces, barres de tableau et points de conduite mis de côté. Une page échouée compte pour 100 % dans le CER global. Une page non envoyée à l'OCR est notée sur sa couche texte.

## Par groupe

| Groupe | Pages | CER global | CER des pages lues | CER médian | Pages ≤ 3% | Échecs | Coût par page OCR | Durée médiane d'une page | p95 |
|---|---|---|---|---|---|---|---|---|---|
| Wikisource, formules, tableaux, figure | 6 | 5.4 % | 5.4 % | 7.6 % | 1/6 | 0 | 0.00081 $ | 3.7 s | 17.1 s |
| Wikisource, texte courant | 13 | 1.2 % | 1.2 % | 1.0 % | 10/13 | 0 | 0.00081 $ | 3.4 s | 10.5 s |
| Scans générés | 28 | 2.9 % | 2.9 % | 0.0 % | 26/28 | 0 | 0.00069 $ | 3.8 s | 6.4 s |

## Par document

| Document | Pages | Pages OCR | Échecs | Rendu | Phase OCR | Coût | Erreur |
|---|---|---|---|---|---|---|---|
| ws-fr-encyclopedie-t1-p097 | 1 | 1 | 0 | 0.1 s | 17.1 s | 0.00171 $ |  |
| ws-fr-encyclopedie-t1-p007 | 1 | 1 | 0 | 0.1 s | 6.7 s | 0.00093 $ |  |
| ws-fr-verne-tdm-p014 | 1 | 1 | 0 | 0.2 s | 4.2 s | 0.00066 $ |  |
| ws-fr-lavoisier-p077 | 1 | 1 | 0 | 0.1 s | 2.8 s | 0.00059 $ |  |
| ws-fr-rdm-1870-t90-p722 | 1 | 1 | 0 | 0.1 s | 3.4 s | 0.00064 $ |  |
| ws-fr-baudelaire-1861-p324 | 1 | 1 | 0 | 0.0 s | 2.6 s | 0.00059 $ |  |
| ws-fr-poincare-meca-celeste-p034 | 1 | 1 | 0 | 0.1 s | 3.6 s | 0.00071 $ |  |
| ws-fr-hoff-chimie-physique-p008 | 1 | 1 | 0 | 0.1 s | 3.2 s | 0.00064 $ |  |
| ws-fr-sarthe-t1-p460 | 1 | 1 | 0 | 0.2 s | 5.3 s | 0.00087 $ |  |
| ws-en-eb1911-v01-p100 | 1 | 1 | 0 | 0.1 s | 11.6 s | 0.00171 $ |  |
| ws-en-eb1911-v01-p945 | 1 | 1 | 0 | 0.1 s | 1.7 s | 0.00039 $ |  |
| ws-en-origin-1859-p144 | 1 | 1 | 0 | 0.1 s | 3.1 s | 0.00068 $ |  |
| ws-en-psm-v01-p071 | 1 | 1 | 0 | 0.1 s | 3.9 s | 0.00068 $ |  |
| ws-en-leaves-of-grass-1855-p019 | 1 | 1 | 0 | 0.2 s | 2.8 s | 0.00055 $ |  |
| ws-en-calculus-made-easy-p029 | 1 | 1 | 0 | 0.1 s | 2.2 s | 0.00048 $ |  |
| ws-en-granville-calculus-p053 | 1 | 1 | 0 | 0.2 s | 3.9 s | 0.00071 $ |  |
| ws-en-federalist-dawson-p197 | 1 | 1 | 0 | 0.2 s | 2.9 s | 0.00052 $ |  |
| ws-en-wealth-of-nations-v1-p015 | 1 | 1 | 0 | 0.2 s | 3.6 s | 0.00063 $ |  |
| ws-en-hr-rep-94-1476-errata-p001 | 1 | 1 | 0 | 0.1 s | 10.5 s | 0.00170 $ |  |
| gen-fr-pdf-scan-copier | 4 | 4 | 0 | 0.2 s | 4.2 s | 0.00288 $ |  |
| gen-fr-pdf-scan-skewed | 4 | 4 | 0 | 0.2 s | 6.4 s | 0.00298 $ |  |
| gen-en-pdf-scan-low-dpi | 4 | 4 | 0 | 0.2 s | 3.9 s | 0.00255 $ |  |
| gen-en-pdf-scan-sideways | 4 | 4 | 0 | 0.2 s | 4.3 s | 0.00258 $ |  |
| gen-fr-pdf-phone-photo | 3 | 3 | 0 | 0.1 s | 3.6 s | 0.00187 $ |  |
| gen-fr-pdf-wikisource-sandwich | 3 | 3 | 0 | 0.4 s | 7.0 s | 0.00210 $ |  |
| gen-mixed-pdf-text-and-scan | 3 | 1 | 0 | 0.2 s | 4.9 s | 0.00072 $ |  |
| vector-fr-revolution-francaise | 3 | 3 | 0 | 0.2 s | 4.9 s | 0.00229 $ |  |

## Par page

| Document | Page | Statut | CER | Caractères | Durée | Coût | Catégories |
|---|---|---|---|---|---|---|---|
| ws-fr-encyclopedie-t1-p097 | 1 | read | 3.5 % | 6825 | 17.1 s | 0.00171 $ | two_columns, table, old_print |
| ws-fr-encyclopedie-t1-p007 | 1 | read | 1.9 % | 3871 | 6.7 s | 0.00093 $ | one_column, old_print |
| ws-fr-verne-tdm-p014 | 1 | read | 1.2 % | 2136 | 4.2 s | 0.00066 $ | one_column, novel |
| ws-fr-lavoisier-p077 | 1 | read | 5.6 % | 1080 | 2.7 s | 0.00059 $ | one_column, old_print, running_head |
| ws-fr-rdm-1870-t90-p722 | 1 | read | 0.6 % | 1560 | 3.4 s | 0.00064 $ | one_column, dense, periodical |
| ws-fr-baudelaire-1861-p324 | 1 | read | 3.1 % | 415 | 2.6 s | 0.00059 $ | poetry |
| ws-fr-poincare-meca-celeste-p034 | 1 | read | 10.9 % | 1555 | 3.6 s | 0.00071 $ | formulas |
| ws-fr-hoff-chimie-physique-p008 | 1 | read | 5.6 % | 1673 | 3.2 s | 0.00064 $ | one_column, science |
| ws-fr-sarthe-t1-p460 | 1 | read | 6.1 % | 1387 | 5.3 s | 0.00087 $ | table, statistics |
| ws-en-eb1911-v01-p100 | 1 | read | 0.5 % | 8210 | 11.6 s | 0.00171 $ | two_columns, encyclopedia |
| ws-en-eb1911-v01-p945 | 1 | read | 24.3 % | 115 | 1.7 s | 0.00039 $ | figure, captions |
| ws-en-origin-1859-p144 | 1 | read | 0.0 % | 1900 | 3.1 s | 0.00068 $ | one_column, book |
| ws-en-psm-v01-p071 | 1 | read | 1.2 % | 2367 | 3.9 s | 0.00068 $ | one_column, periodical |
| ws-en-leaves-of-grass-1855-p019 | 1 | read | 0.1 % | 1366 | 2.8 s | 0.00055 $ | poetry, long_lines |
| ws-en-calculus-made-easy-p029 | 1 | read | 0.0 % | 1144 | 2.2 s | 0.00048 $ | formulas |
| ws-en-granville-calculus-p053 | 1 | read | 9.1 % | 1871 | 3.9 s | 0.00071 $ | formulas, dense |
| ws-en-federalist-dawson-p197 | 1 | read | 0.3 % | 1937 | 2.9 s | 0.00052 $ | one_column, footnotes |
| ws-en-wealth-of-nations-v1-p015 | 1 | read | 0.3 % | 1212 | 3.6 s | 0.00063 $ | one_column, book |
| ws-en-hr-rep-94-1476-errata-p001 | 1 | read | 1.0 % | 6529 | 10.5 s | 0.00170 $ | typescript, government |
| gen-fr-pdf-scan-copier | 1 | read | 0.0 % | 2741 | 4.2 s | 0.00074 $ | pdf, synthetic, copier |
| gen-fr-pdf-scan-copier | 2 | read | 0.0 % | 2533 | 3.8 s | 0.00076 $ | pdf, synthetic, copier |
| gen-fr-pdf-scan-copier | 3 | read | 0.0 % | 2606 | 3.9 s | 0.00078 $ | pdf, synthetic, copier |
| gen-fr-pdf-scan-copier | 4 | read | 0.0 % | 1853 | 3.5 s | 0.00060 $ | pdf, synthetic, copier |
| gen-fr-pdf-scan-skewed | 1 | read | 0.0 % | 2643 | 4.2 s | 0.00074 $ | pdf, synthetic, skewed |
| gen-fr-pdf-scan-skewed | 2 | read | 0.0 % | 2561 | 6.4 s | 0.00073 $ | pdf, synthetic, skewed |
| gen-fr-pdf-scan-skewed | 3 | read | 1.4 % | 2640 | 4.1 s | 0.00081 $ | pdf, synthetic, skewed |
| gen-fr-pdf-scan-skewed | 4 | read | 0.0 % | 1869 | 3.3 s | 0.00070 $ | pdf, synthetic, skewed |
| gen-en-pdf-scan-low-dpi | 1 | read | 0.0 % | 2727 | 3.9 s | 0.00075 $ | pdf, synthetic, low_resolution |
| gen-en-pdf-scan-low-dpi | 2 | read | 0.0 % | 2329 | 3.4 s | 0.00064 $ | pdf, synthetic, low_resolution |
| gen-en-pdf-scan-low-dpi | 3 | read | 0.0 % | 2675 | 3.5 s | 0.00068 $ | pdf, synthetic, low_resolution |
| gen-en-pdf-scan-low-dpi | 4 | read | 0.0 % | 1172 | 1.9 s | 0.00049 $ | pdf, synthetic, low_resolution |
| gen-en-pdf-scan-sideways | 1 | read | 0.0 % | 2690 | 4.0 s | 0.00071 $ | pdf, synthetic, sideways, upside_down |
| gen-en-pdf-scan-sideways | 2 | read | 1.7 % | 2644 | 4.0 s | 0.00072 $ | pdf, synthetic, sideways, upside_down |
| gen-en-pdf-scan-sideways | 3 | read | 60.7 % | 2639 | 4.3 s | 0.00064 $ | pdf, synthetic, sideways, upside_down |
| gen-en-pdf-scan-sideways | 4 | read | 0.0 % | 1443 | 2.4 s | 0.00052 $ | pdf, synthetic, sideways, upside_down |
| gen-fr-pdf-phone-photo | 1 | read | 0.9 % | 1457 | 3.6 s | 0.00073 $ | pdf, synthetic, phone_photo, perspective, uneven_light |
| gen-fr-pdf-phone-photo | 2 | read | 0.1 % | 1653 | 3.6 s | 0.00068 $ | pdf, synthetic, phone_photo, perspective, uneven_light |
| gen-fr-pdf-phone-photo | 3 | read | 10.4 % | 366 | 1.7 s | 0.00046 $ | pdf, synthetic, phone_photo, perspective, uneven_light |
| gen-fr-pdf-wikisource-sandwich | 1 | read | 1.2 % | 2136 | 4.8 s | 0.00066 $ | pdf, real_scan, existing_ocr_layer, bad_ocr |
| gen-fr-pdf-wikisource-sandwich | 2 | read | 1.6 % | 3871 | 7.0 s | 0.00086 $ | pdf, real_scan, existing_ocr_layer, bad_ocr |
| gen-fr-pdf-wikisource-sandwich | 3 | read | 0.6 % | 1560 | 3.5 s | 0.00058 $ | pdf, real_scan, existing_ocr_layer, bad_ocr |
| gen-mixed-pdf-text-and-scan | 1 | text_layer | 0.0 % | 2741 | n/d | n/d | pdf, mixed_pages, native |
| gen-mixed-pdf-text-and-scan | 2 | text_layer | 0.0 % | 2533 | n/d | n/d | pdf, mixed_pages, native |
| gen-mixed-pdf-text-and-scan | 3 | read | 1.2 % | 2136 | 4.9 s | 0.00072 $ | pdf, mixed_pages, native |
| vector-fr-revolution-francaise | 1 | read | 0.0 % | 2643 | 3.8 s | 0.00074 $ | pdf, synthetic, vector_text |
| vector-fr-revolution-francaise | 2 | read | 0.0 % | 2561 | 3.8 s | 0.00080 $ | pdf, synthetic, vector_text |
| vector-fr-revolution-francaise | 3 | read | 0.0 % | 2640 | 4.9 s | 0.00075 $ | pdf, synthetic, vector_text |

