# OCR : qwen/qwen3-vl-30b-a3b-instruct

Le 2026-12-04, prompt e6b946a4af75, sortie plafonnée à 8000 jetons, rendu à 150 dpi, 10 pages en parallèle, budget OCR de 25 s par document. Dépense : 0.0166 $ sur un plafond de 0.05 $.

CER : distance d'édition sur la longueur de la vérité, après normalisation du produit ; casse, espaces, barres de tableau et points de conduite mis de côté. Une page échouée compte pour 100 % dans le CER global. Une page non envoyée à l'OCR est notée sur sa couche texte.

## Par groupe

| Groupe | Pages | CER global | CER des pages lues | CER médian | Pages ≤ 3% | Échecs | Coût par page OCR | Durée médiane d'une page | p95 |
|---|---|---|---|---|---|---|---|---|---|
| Wikisource, formules, tableaux, figure | 6 | 76.4 % | 2.7 % | 62.2 % | 2/6 | 3 | 0.00062 $ | 13.7 s | 17.0 s |
| Wikisource, texte courant | 13 | 69.9 % | 0.3 % | 100.0 % | 6/13 | 7 | 0.00073 $ | 16.5 s | 23.8 s |
| Scans générés | 28 | 46.4 % | 5.3 % | 2.6 % | 15/28 | 12 | 0.00074 $ | 21.0 s | 22.5 s |

## Par document

| Document | Pages | Pages OCR | Échecs | Rendu | Phase OCR | Coût | Erreur |
|---|---|---|---|---|---|---|---|
| ws-fr-encyclopedie-t1-p097 | 1 | 1 | 1 | 0.1 s | 25.0 s | 0.00000 $ |  |
| ws-fr-encyclopedie-t1-p007 | 1 | 1 | 1 | 0.1 s | 25.0 s | 0.00000 $ |  |
| ws-fr-verne-tdm-p014 | 1 | 1 | 1 | 0.2 s | 25.0 s | 0.00000 $ |  |
| ws-fr-lavoisier-p077 | 1 | 1 | 0 | 0.1 s | 15.9 s | 0.00063 $ |  |
| ws-fr-rdm-1870-t90-p722 | 1 | 1 | 1 | 0.1 s | 25.0 s | 0.00000 $ |  |
| ws-fr-baudelaire-1861-p324 | 1 | 1 | 1 | 0.0 s | 25.0 s | 0.00000 $ |  |
| ws-fr-poincare-meca-celeste-p034 | 1 | 1 | 1 | 0.1 s | 25.0 s | 0.00000 $ |  |
| ws-fr-hoff-chimie-physique-p008 | 1 | 1 | 0 | 0.1 s | 23.8 s | 0.00076 $ |  |
| ws-fr-sarthe-t1-p460 | 1 | 1 | 1 | 0.2 s | 25.0 s | 0.00000 $ |  |
| ws-en-eb1911-v01-p100 | 1 | 1 | 1 | 0.1 s | 25.0 s | 0.00000 $ |  |
| ws-en-eb1911-v01-p945 | 1 | 1 | 0 | 0.1 s | 4.0 s | 0.00046 $ |  |
| ws-en-origin-1859-p144 | 1 | 1 | 0 | 0.1 s | 16.0 s | 0.00070 $ |  |
| ws-en-psm-v01-p071 | 1 | 1 | 0 | 0.1 s | 20.6 s | 0.00087 $ |  |
| ws-en-leaves-of-grass-1855-p019 | 1 | 1 | 0 | 0.2 s | 15.5 s | 0.00067 $ |  |
| ws-en-calculus-made-easy-p029 | 1 | 1 | 0 | 0.1 s | 13.7 s | 0.00061 $ |  |
| ws-en-granville-calculus-p053 | 1 | 1 | 0 | 0.2 s | 17.0 s | 0.00078 $ |  |
| ws-en-federalist-dawson-p197 | 1 | 1 | 0 | 0.2 s | 16.9 s | 0.00077 $ |  |
| ws-en-wealth-of-nations-v1-p015 | 1 | 1 | 1 | 0.2 s | 25.0 s | 0.00000 $ |  |
| ws-en-hr-rep-94-1476-errata-p001 | 1 | 1 | 1 | 0.1 s | 25.0 s | 0.00000 $ |  |
| gen-fr-pdf-scan-copier | 4 | 4 | 4 | 0.2 s | 25.0 s | 0.00000 $ |  |
| gen-fr-pdf-scan-skewed | 4 | 4 | 3 | 0.2 s | 25.0 s | 0.00075 $ |  |
| gen-en-pdf-scan-low-dpi | 4 | 4 | 0 | 0.2 s | 22.5 s | 0.00274 $ |  |
| gen-en-pdf-scan-sideways | 4 | 4 | 0 | 0.2 s | 21.3 s | 0.00285 $ |  |
| gen-fr-pdf-phone-photo | 3 | 3 | 0 | 0.1 s | 18.1 s | 0.00235 $ |  |
| gen-fr-pdf-wikisource-sandwich | 3 | 3 | 1 | 0.3 s | 25.0 s | 0.00167 $ |  |
| gen-mixed-pdf-text-and-scan | 3 | 1 | 1 | 0.2 s | 25.0 s | 0.00000 $ |  |
| vector-fr-revolution-francaise | 3 | 3 | 3 | 0.2 s | 25.0 s | 0.00000 $ |  |

## Par page

| Document | Page | Statut | CER | Caractères | Durée | Coût | Catégories |
|---|---|---|---|---|---|---|---|
| ws-fr-encyclopedie-t1-p097 | 1 | failed | 100.0 % | 6825 | 25.0 s | n/d | two_columns, table, old_print |
| ws-fr-encyclopedie-t1-p007 | 1 | failed | 100.0 % | 3871 | 25.0 s | n/d | one_column, old_print |
| ws-fr-verne-tdm-p014 | 1 | failed | 100.0 % | 2136 | 25.0 s | n/d | one_column, novel |
| ws-fr-lavoisier-p077 | 1 | read | 0.6 % | 1080 | 15.9 s | 0.00063 $ | one_column, old_print, running_head |
| ws-fr-rdm-1870-t90-p722 | 1 | failed | 100.0 % | 1560 | 25.0 s | n/d | one_column, dense, periodical |
| ws-fr-baudelaire-1861-p324 | 1 | failed | 100.0 % | 415 | 25.0 s | n/d | poetry |
| ws-fr-poincare-meca-celeste-p034 | 1 | failed | 100.0 % | 1555 | 25.0 s | n/d | formulas |
| ws-fr-hoff-chimie-physique-p008 | 1 | read | 0.3 % | 1673 | 23.8 s | 0.00076 $ | one_column, science |
| ws-fr-sarthe-t1-p460 | 1 | failed | 100.0 % | 1387 | 25.0 s | n/d | table, statistics |
| ws-en-eb1911-v01-p100 | 1 | failed | 100.0 % | 8210 | 25.0 s | n/d | two_columns, encyclopedia |
| ws-en-eb1911-v01-p945 | 1 | read | 24.3 % | 115 | 4.0 s | 0.00046 $ | figure, captions |
| ws-en-origin-1859-p144 | 1 | read | 0.0 % | 1900 | 16.0 s | 0.00070 $ | one_column, book |
| ws-en-psm-v01-p071 | 1 | read | 0.4 % | 2367 | 20.6 s | 0.00087 $ | one_column, periodical |
| ws-en-leaves-of-grass-1855-p019 | 1 | read | 0.1 % | 1366 | 15.5 s | 0.00067 $ | poetry, long_lines |
| ws-en-calculus-made-easy-p029 | 1 | read | 0.0 % | 1144 | 13.7 s | 0.00061 $ | formulas |
| ws-en-granville-calculus-p053 | 1 | read | 2.9 % | 1871 | 17.0 s | 0.00078 $ | formulas, dense |
| ws-en-federalist-dawson-p197 | 1 | read | 0.3 % | 1937 | 16.9 s | 0.00077 $ | one_column, footnotes |
| ws-en-wealth-of-nations-v1-p015 | 1 | failed | 100.0 % | 1212 | 25.0 s | n/d | one_column, book |
| ws-en-hr-rep-94-1476-errata-p001 | 1 | failed | 100.0 % | 6529 | 25.0 s | n/d | typescript, government |
| gen-fr-pdf-scan-copier | 1 | failed | 100.0 % | 2741 | 25.0 s | n/d | pdf, synthetic, copier |
| gen-fr-pdf-scan-copier | 2 | failed | 100.0 % | 2533 | 0.8 s | n/d | pdf, synthetic, copier |
| gen-fr-pdf-scan-copier | 3 | failed | 100.0 % | 2606 | 0.8 s | n/d | pdf, synthetic, copier |
| gen-fr-pdf-scan-copier | 4 | failed | 100.0 % | 1853 | 25.0 s | n/d | pdf, synthetic, copier |
| gen-fr-pdf-scan-skewed | 1 | failed | 100.0 % | 2643 | 25.0 s | n/d | pdf, synthetic, skewed |
| gen-fr-pdf-scan-skewed | 2 | failed | 100.0 % | 2561 | 25.0 s | n/d | pdf, synthetic, skewed |
| gen-fr-pdf-scan-skewed | 3 | failed | 100.0 % | 2640 | 25.0 s | n/d | pdf, synthetic, skewed |
| gen-fr-pdf-scan-skewed | 4 | read | 0.0 % | 1869 | 20.9 s | 0.00075 $ | pdf, synthetic, skewed |
| gen-en-pdf-scan-low-dpi | 1 | read | 0.0 % | 2727 | 22.5 s | 0.00075 $ | pdf, synthetic, low_resolution |
| gen-en-pdf-scan-low-dpi | 2 | read | 0.0 % | 2329 | 21.4 s | 0.00072 $ | pdf, synthetic, low_resolution |
| gen-en-pdf-scan-low-dpi | 3 | read | 0.0 % | 2675 | 21.7 s | 0.00073 $ | pdf, synthetic, low_resolution |
| gen-en-pdf-scan-low-dpi | 4 | read | 0.0 % | 1172 | 12.2 s | 0.00054 $ | pdf, synthetic, low_resolution |
| gen-en-pdf-scan-sideways | 1 | read | 2.7 % | 2690 | 21.3 s | 0.00076 $ | pdf, synthetic, sideways, upside_down |
| gen-en-pdf-scan-sideways | 2 | read | 59.5 % | 2644 | 21.3 s | 0.00076 $ | pdf, synthetic, sideways, upside_down |
| gen-en-pdf-scan-sideways | 3 | read | 2.5 % | 2639 | 21.2 s | 0.00075 $ | pdf, synthetic, sideways, upside_down |
| gen-en-pdf-scan-sideways | 4 | read | 0.0 % | 1443 | 13.2 s | 0.00059 $ | pdf, synthetic, sideways, upside_down |
| gen-fr-pdf-phone-photo | 1 | read | 0.1 % | 1457 | 17.1 s | 0.00085 $ | pdf, synthetic, phone_photo, perspective, uneven_light |
| gen-fr-pdf-phone-photo | 2 | read | 0.0 % | 1653 | 18.1 s | 0.00088 $ | pdf, synthetic, phone_photo, perspective, uneven_light |
| gen-fr-pdf-phone-photo | 3 | read | 0.0 % | 366 | 4.7 s | 0.00062 $ | pdf, synthetic, phone_photo, perspective, uneven_light |
| gen-fr-pdf-wikisource-sandwich | 1 | read | 1.2 % | 2136 | 23.5 s | 0.00089 $ | pdf, real_scan, existing_ocr_layer, bad_ocr |
| gen-fr-pdf-wikisource-sandwich | 2 | failed | 11.8 % | 3871 | 25.0 s | n/d | pdf, real_scan, existing_ocr_layer, bad_ocr |
| gen-fr-pdf-wikisource-sandwich | 3 | read | 0.3 % | 1560 | 16.9 s | 0.00078 $ | pdf, real_scan, existing_ocr_layer, bad_ocr |
| gen-mixed-pdf-text-and-scan | 1 | text_layer | 0.0 % | 2741 | n/d | n/d | pdf, mixed_pages, native |
| gen-mixed-pdf-text-and-scan | 2 | text_layer | 0.0 % | 2533 | n/d | n/d | pdf, mixed_pages, native |
| gen-mixed-pdf-text-and-scan | 3 | failed | 100.0 % | 2136 | 25.0 s | n/d | pdf, mixed_pages, native |
| vector-fr-revolution-francaise | 1 | failed | 100.0 % | 2643 | 25.0 s | n/d | pdf, synthetic, vector_text |
| vector-fr-revolution-francaise | 2 | failed | 100.0 % | 2561 | 25.0 s | n/d | pdf, synthetic, vector_text |
| vector-fr-revolution-francaise | 3 | failed | 100.0 % | 2640 | 25.0 s | n/d | pdf, synthetic, vector_text |

