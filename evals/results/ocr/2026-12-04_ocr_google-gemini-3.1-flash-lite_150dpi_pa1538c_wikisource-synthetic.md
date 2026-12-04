# OCR : google/gemini-3.1-flash-lite

Le 2026-12-04, prompt a1538c8da581, sortie non plafonnée, rendu à 150 dpi, 10 pages en parallèle, budget OCR de 25 s par document. Dépense : 0.0505 $ sur un plafond de 0.05 $ (arrêt au plafond).

CER : distance d'édition sur la longueur de la vérité, après normalisation du produit ; casse, espaces, barres de tableau et points de conduite mis de côté. Une page échouée compte pour 100 % dans le CER global. Une page non envoyée à l'OCR est notée sur sa couche texte.

## Par groupe

| Groupe | Pages | CER global | CER des pages lues | CER médian | Pages ≤ 3% | Échecs | Coût par page OCR | Durée médiane d'une page | p95 |
|---|---|---|---|---|---|---|---|---|---|
| Wikisource, formules, tableaux, figure | 6 | 4.5 % | 4.5 % | 5.6 % | 1/6 | 0 | 0.00153 $ | 3.1 s | 9.6 s |
| Wikisource, texte courant | 13 | 5.5 % | 0.6 % | 0.6 % | 11/13 | 2 | 0.00165 $ | 3.7 s | 7.6 s |
| Scans générés | 19 | 0.0 % | 0.0 % | 0.0 % | 19/19 | 0 | 0.00121 $ | 2.8 s | 4.0 s |

## Par document

| Document | Pages | Pages OCR | Échecs | Rendu | Phase OCR | Coût | Erreur |
|---|---|---|---|---|---|---|---|
| ws-fr-encyclopedie-t1-p097 | 1 | 1 | 0 | 0.1 s | 9.6 s | 0.00393 $ |  |
| ws-fr-encyclopedie-t1-p007 | 1 | 1 | 0 | 0.1 s | 3.8 s | 0.00189 $ |  |
| ws-fr-verne-tdm-p014 | 1 | 1 | 0 | 0.2 s | 5.6 s | 0.00133 $ |  |
| ws-fr-lavoisier-p077 | 1 | 1 | 0 | 0.1 s | 3.7 s | 0.00092 $ |  |
| ws-fr-rdm-1870-t90-p722 | 1 | 1 | 0 | 0.1 s | 2.8 s | 0.00105 $ |  |
| ws-fr-baudelaire-1861-p324 | 1 | 1 | 1 | 0.0 s | 25.0 s | 0.00000 $ |  |
| ws-fr-poincare-meca-celeste-p034 | 1 | 1 | 0 | 0.1 s | 3.1 s | 0.00144 $ |  |
| ws-fr-hoff-chimie-physique-p008 | 1 | 1 | 0 | 0.1 s | 2.1 s | 0.00105 $ |  |
| ws-fr-sarthe-t1-p460 | 1 | 1 | 0 | 0.1 s | 3.1 s | 0.00133 $ |  |
| ws-en-eb1911-v01-p100 | 1 | 1 | 0 | 0.1 s | 7.6 s | 0.00362 $ |  |
| ws-en-eb1911-v01-p945 | 1 | 1 | 0 | 0.1 s | 1.6 s | 0.00052 $ |  |
| ws-en-origin-1859-p144 | 1 | 1 | 0 | 0.1 s | 2.3 s | 0.00101 $ |  |
| ws-en-psm-v01-p071 | 1 | 1 | 0 | 0.1 s | 5.3 s | 0.00130 $ |  |
| ws-en-leaves-of-grass-1855-p019 | 1 | 1 | 0 | 0.2 s | 2.2 s | 0.00097 $ |  |
| ws-en-calculus-made-easy-p029 | 1 | 1 | 0 | 0.1 s | 5.2 s | 0.00080 $ |  |
| ws-en-granville-calculus-p053 | 1 | 1 | 0 | 0.2 s | 2.3 s | 0.00118 $ |  |
| ws-en-federalist-dawson-p197 | 1 | 1 | 0 | 0.2 s | 2.4 s | 0.00103 $ |  |
| ws-en-wealth-of-nations-v1-p015 | 1 | 1 | 1 | 0.2 s | 25.0 s | 0.00000 $ |  |
| ws-en-hr-rep-94-1476-errata-p001 | 1 | 1 | 0 | 0.1 s | 6.4 s | 0.00402 $ |  |
| gen-fr-pdf-scan-copier | 4 | 4 | 0 | 0.2 s | 3.6 s | 0.00524 $ |  |
| gen-fr-pdf-scan-skewed | 4 | 4 | 0 | 0.2 s | 3.8 s | 0.00563 $ |  |
| gen-en-pdf-scan-low-dpi | 4 | 4 | 0 | 0.2 s | 4.1 s | 0.00443 $ |  |
| gen-en-pdf-scan-sideways | 4 | 4 | 0 | 0.2 s | 3.5 s | 0.00469 $ |  |
| gen-fr-pdf-phone-photo | 3 | 3 | 0 | 0.1 s | 4.0 s | 0.00306 $ |  |

## Par page

| Document | Page | Statut | CER | Caractères | Durée | Coût | Catégories |
|---|---|---|---|---|---|---|---|
| ws-fr-encyclopedie-t1-p097 | 1 | read | 3.0 % | 6825 | 9.6 s | 0.00393 $ | two_columns, table, old_print |
| ws-fr-encyclopedie-t1-p007 | 1 | read | 1.1 % | 3871 | 3.8 s | 0.00189 $ | one_column, old_print |
| ws-fr-verne-tdm-p014 | 1 | read | 1.2 % | 2136 | 5.6 s | 0.00133 $ | one_column, novel |
| ws-fr-lavoisier-p077 | 1 | read | 1.0 % | 1080 | 3.7 s | 0.00092 $ | one_column, old_print, running_head |
| ws-fr-rdm-1870-t90-p722 | 1 | read | 0.1 % | 1560 | 2.8 s | 0.00105 $ | one_column, dense, periodical |
| ws-fr-baudelaire-1861-p324 | 1 | failed | 100.0 % | 415 | 25.0 s | n/d | poetry |
| ws-fr-poincare-meca-celeste-p034 | 1 | read | 6.8 % | 1555 | 3.1 s | 0.00144 $ | formulas |
| ws-fr-hoff-chimie-physique-p008 | 1 | read | 0.4 % | 1673 | 2.1 s | 0.00105 $ | one_column, science |
| ws-fr-sarthe-t1-p460 | 1 | read | 10.7 % | 1387 | 3.1 s | 0.00133 $ | table, statistics |
| ws-en-eb1911-v01-p100 | 1 | read | 0.6 % | 8210 | 7.6 s | 0.00362 $ | two_columns, encyclopedia |
| ws-en-eb1911-v01-p945 | 1 | read | 24.3 % | 115 | 1.6 s | 0.00052 $ | figure, captions |
| ws-en-origin-1859-p144 | 1 | read | 0.0 % | 1900 | 2.3 s | 0.00101 $ | one_column, book |
| ws-en-psm-v01-p071 | 1 | read | 0.4 % | 2367 | 5.3 s | 0.00130 $ | one_column, periodical |
| ws-en-leaves-of-grass-1855-p019 | 1 | read | 0.1 % | 1418 | 2.2 s | 0.00097 $ | poetry, long_lines |
| ws-en-calculus-made-easy-p029 | 1 | read | 0.0 % | 1144 | 5.2 s | 0.00080 $ | formulas |
| ws-en-granville-calculus-p053 | 1 | read | 4.5 % | 1871 | 2.3 s | 0.00118 $ | formulas, dense |
| ws-en-federalist-dawson-p197 | 1 | read | 0.5 % | 1937 | 2.4 s | 0.00103 $ | one_column, footnotes |
| ws-en-wealth-of-nations-v1-p015 | 1 | failed | 100.0 % | 1284 | 25.0 s | n/d | one_column, book |
| ws-en-hr-rep-94-1476-errata-p001 | 1 | read | 0.6 % | 6533 | 6.3 s | 0.00402 $ | typescript, government |
| gen-fr-pdf-scan-copier | 1 | read | 0.0 % | 2741 | 3.1 s | 0.00144 $ | pdf, synthetic, copier |
| gen-fr-pdf-scan-copier | 2 | read | 0.2 % | 2533 | 3.6 s | 0.00133 $ | pdf, synthetic, copier |
| gen-fr-pdf-scan-copier | 3 | read | 0.0 % | 2606 | 2.9 s | 0.00136 $ | pdf, synthetic, copier |
| gen-fr-pdf-scan-copier | 4 | read | 0.0 % | 1853 | 2.7 s | 0.00111 $ | pdf, synthetic, copier |
| gen-fr-pdf-scan-skewed | 1 | read | 0.0 % | 2643 | 2.8 s | 0.00148 $ | pdf, synthetic, skewed |
| gen-fr-pdf-scan-skewed | 2 | read | 0.0 % | 2561 | 3.5 s | 0.00144 $ | pdf, synthetic, skewed |
| gen-fr-pdf-scan-skewed | 3 | read | 0.1 % | 2640 | 2.6 s | 0.00150 $ | pdf, synthetic, skewed |
| gen-fr-pdf-scan-skewed | 4 | read | 0.0 % | 1869 | 3.8 s | 0.00122 $ | pdf, synthetic, skewed |
| gen-en-pdf-scan-low-dpi | 1 | read | 0.0 % | 2727 | 2.8 s | 0.00126 $ | pdf, synthetic, low_resolution |
| gen-en-pdf-scan-low-dpi | 2 | read | 0.0 % | 2329 | 2.4 s | 0.00115 $ | pdf, synthetic, low_resolution |
| gen-en-pdf-scan-low-dpi | 3 | read | 0.0 % | 2675 | 4.1 s | 0.00125 $ | pdf, synthetic, low_resolution |
| gen-en-pdf-scan-low-dpi | 4 | read | 0.0 % | 1172 | 1.8 s | 0.00077 $ | pdf, synthetic, low_resolution |
| gen-en-pdf-scan-sideways | 1 | read | 0.0 % | 2690 | 2.8 s | 0.00132 $ | pdf, synthetic, sideways, upside_down |
| gen-en-pdf-scan-sideways | 2 | read | 0.0 % | 2644 | 3.5 s | 0.00127 $ | pdf, synthetic, sideways, upside_down |
| gen-en-pdf-scan-sideways | 3 | read | 0.0 % | 2639 | 3.5 s | 0.00126 $ | pdf, synthetic, sideways, upside_down |
| gen-en-pdf-scan-sideways | 4 | read | 0.0 % | 1443 | 2.1 s | 0.00085 $ | pdf, synthetic, sideways, upside_down |
| gen-fr-pdf-phone-photo | 1 | read | 0.0 % | 1457 | 2.3 s | 0.00120 $ | pdf, synthetic, phone_photo, perspective, uneven_light |
| gen-fr-pdf-phone-photo | 2 | read | 0.0 % | 1653 | 4.0 s | 0.00123 $ | pdf, synthetic, phone_photo, perspective, uneven_light |
| gen-fr-pdf-phone-photo | 3 | read | 0.0 % | 366 | 1.5 s | 0.00064 $ | pdf, synthetic, phone_photo, perspective, uneven_light |

