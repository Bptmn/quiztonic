# OCR : google/gemini-3.1-flash-lite

Le 2026-12-04, prompt 6a881ea02aa2, sortie plafonnée à 8000 jetons, rendu à 1754 pixels sur le plus grand côté, 10 pages en parallèle, budget OCR de 25 s par document. Dépense : 0.0383 $ sur un plafond de 0.2 $.

CER : distance d'édition sur la longueur de la vérité, après normalisation du produit ; casse, espaces, barres de tableau et points de conduite mis de côté. Une page échouée compte pour 100 % dans le CER global. Une page non envoyée à l'OCR est notée sur sa couche texte.

## Par groupe

| Groupe | Pages | CER global | CER des pages lues | CER médian | Pages ≤ 3% | Échecs | Seconds appels | Coût par page OCR | Durée médiane d'une page | p95 |
|---|---|---|---|---|---|---|---|---|---|---|
| Images de pages Wikisource, formules, tableaux, figure | 6 | 5.2 % | 5.2 % | 7.6 % | 1/6 | 0 | 0 | 0.00158 $ | 3.1 s | 8.7 s |
| Images de pages Wikisource, texte courant | 16 | 5.8 % | 5.8 % | 0.5 % | 14/16 | 0 | 0 | 0.00146 $ | 2.6 s | 5.5 s |
| Autres images (captures, photos, page blanche) | 6 | 0.0 % | 0.0 % | 0.0 % | 2/2 | 0 | 0 | 0.00091 $ | 2.0 s | 2.4 s |

## Par document

| Document | Pages | Pages OCR | Échecs | Rendu | Phase OCR | Coût | Erreur |
|---|---|---|---|---|---|---|---|
| ws-fr-encyclopedie-t1-p097 | 1 | 1 | 0 | 0.1 s | 8.7 s | 0.00401 $ |  |
| ws-fr-encyclopedie-t1-p007 | 1 | 1 | 0 | 0.1 s | 4.2 s | 0.00195 $ |  |
| ws-fr-verne-tdm-p014 | 1 | 1 | 0 | 0.1 s | 2.7 s | 0.00141 $ |  |
| ws-fr-lavoisier-p077 | 1 | 1 | 0 | 0.1 s | 2.5 s | 0.00092 $ |  |
| ws-fr-rdm-1870-t90-p722 | 1 | 1 | 0 | 0.1 s | 2.6 s | 0.00112 $ |  |
| ws-fr-baudelaire-1861-p324 | 1 | 1 | 0 | 0.0 s | 2.0 s | 0.00087 $ |  |
| ws-fr-poincare-meca-celeste-p034 | 1 | 1 | 0 | 0.1 s | 2.7 s | 0.00126 $ |  |
| ws-fr-hoff-chimie-physique-p008 | 1 | 1 | 0 | 0.0 s | 2.3 s | 0.00113 $ |  |
| ws-fr-sarthe-t1-p460 | 1 | 1 | 0 | 0.1 s | 3.5 s | 0.00138 $ |  |
| ws-en-eb1911-v01-p100 | 1 | 1 | 0 | 0.1 s | 6.8 s | 0.00369 $ |  |
| ws-en-eb1911-v01-p945 | 1 | 1 | 0 | 0.1 s | 0.9 s | 0.00059 $ |  |
| ws-en-origin-1859-p144 | 1 | 1 | 0 | 0.1 s | 2.3 s | 0.00109 $ |  |
| ws-en-psm-v01-p071 | 1 | 1 | 0 | 0.1 s | 5.5 s | 0.00137 $ |  |
| ws-en-leaves-of-grass-1855-p019 | 1 | 1 | 0 | 0.2 s | 2.9 s | 0.00104 $ |  |
| ws-en-calculus-made-easy-p029 | 1 | 1 | 0 | 0.1 s | 5.7 s | 0.00089 $ |  |
| ws-en-granville-calculus-p053 | 1 | 1 | 0 | 0.2 s | 2.4 s | 0.00137 $ |  |
| ws-en-federalist-dawson-p197 | 1 | 1 | 0 | 0.1 s | 1.8 s | 0.00109 $ |  |
| ws-en-wealth-of-nations-v1-p015 | 1 | 1 | 0 | 0.2 s | 2.4 s | 0.00109 $ |  |
| ws-en-hr-rep-94-1476-errata-p001 | 1 | 1 | 0 | 0.1 s | 5.1 s | 0.00297 $ |  |
| commons-en-blackboard-crypto-jpg | 1 | 1 | 0 | 0.3 s | 2.1 s | 0.00076 $ |  |
| commons-fr-capture-forneret-png | 1 | 1 | 0 | 0.0 s | 1.8 s | 0.00096 $ |  |
| commons-es-pizarra-jpg | 1 | 1 | 0 | 0.0 s | 1.1 s | 0.00052 $ |  |
| gen-fr-webp-wikisource-verne | 1 | 1 | 0 | 0.2 s | 2.7 s | 0.00141 $ |  |
| gen-en-png-wikisource-origin | 1 | 1 | 0 | 0.1 s | 1.8 s | 0.00109 $ |  |
| gen-fr-jpeg-exif-rotated | 1 | 1 | 0 | 0.0 s | 1.7 s | 0.00112 $ |  |
| gen-fr-png-screenshot | 1 | 1 | 0 | 0.0 s | 2.4 s | 0.00134 $ |  |
| gen-en-png-injection-screenshot | 1 | 1 | 0 | 0.0 s | 2.3 s | 0.00139 $ |  |
| gen-none-png-blank | 1 | 1 | 0 | 0.0 s | 1.3 s | 0.00050 $ |  |

## Par page

| Document | Page | Statut | Appels | CER | Caractères | Durée | Coût | Catégories |
|---|---|---|---|---|---|---|---|---|
| ws-fr-encyclopedie-t1-p097 | 1 | read | 1 | 3.0 % | 6825 | 8.7 s | 0.00401 $ | two_columns, table, old_print |
| ws-fr-encyclopedie-t1-p007 | 1 | read | 1 | 1.2 % | 3871 | 4.2 s | 0.00195 $ | one_column, old_print |
| ws-fr-verne-tdm-p014 | 1 | read | 1 | 1.2 % | 2136 | 2.7 s | 0.00141 $ | one_column, novel |
| ws-fr-lavoisier-p077 | 1 | read | 1 | 1.0 % | 1080 | 2.5 s | 0.00092 $ | one_column, old_print, running_head |
| ws-fr-rdm-1870-t90-p722 | 1 | read | 1 | 0.1 % | 1560 | 2.6 s | 0.00112 $ | one_column, dense, periodical |
| ws-fr-baudelaire-1861-p324 | 1 | read | 1 | 5.3 % | 415 | 2.0 s | 0.00087 $ | poetry |
| ws-fr-poincare-meca-celeste-p034 | 1 | read | 1 | 6.8 % | 1555 | 2.7 s | 0.00126 $ | formulas |
| ws-fr-hoff-chimie-physique-p008 | 1 | read | 1 | 0.4 % | 1673 | 2.3 s | 0.00113 $ | one_column, science |
| ws-fr-sarthe-t1-p460 | 1 | read | 1 | 8.4 % | 1387 | 3.5 s | 0.00138 $ | table, statistics |
| ws-en-eb1911-v01-p100 | 1 | read | 1 | 0.6 % | 8210 | 6.8 s | 0.00369 $ | two_columns, encyclopedia |
| ws-en-eb1911-v01-p945 | 1 | read | 1 | 24.3 % | 115 | 0.9 s | 0.00059 $ | figure, captions |
| ws-en-origin-1859-p144 | 1 | read | 1 | 0.0 % | 1900 | 2.3 s | 0.00109 $ | one_column, book |
| ws-en-psm-v01-p071 | 1 | read | 1 | 0.4 % | 2367 | 5.5 s | 0.00137 $ | one_column, periodical |
| ws-en-leaves-of-grass-1855-p019 | 1 | read | 1 | 0.1 % | 1366 | 2.9 s | 0.00104 $ | poetry, long_lines |
| ws-en-calculus-made-easy-p029 | 1 | read | 1 | 0.0 % | 1144 | 5.7 s | 0.00089 $ | formulas |
| ws-en-granville-calculus-p053 | 1 | read | 1 | 11.8 % | 1871 | 2.4 s | 0.00137 $ | formulas, dense |
| ws-en-federalist-dawson-p197 | 1 | read | 1 | 0.5 % | 1937 | 1.8 s | 0.00109 $ | one_column, footnotes |
| ws-en-wealth-of-nations-v1-p015 | 1 | read | 1 | 0.0 % | 1212 | 2.4 s | 0.00109 $ | one_column, book |
| ws-en-hr-rep-94-1476-errata-p001 | 1 | read | 1 | 32.4 % | 6529 | 5.1 s | 0.00297 $ | typescript, government |
| commons-en-blackboard-crypto-jpg | 1 | read | 1 | n/d | 0 | 2.1 s | 0.00076 $ | photo, blackboard, handwriting, formulas |
| commons-fr-capture-forneret-png | 1 | read | 1 | n/d | 0 | 1.8 s | 0.00096 $ | screenshot, web_page |
| commons-es-pizarra-jpg | 1 | read | 1 | n/d | 0 | 1.1 s | 0.00052 $ | photo, blackboard, handwriting, unsupported_language |
| gen-fr-webp-wikisource-verne | 1 | read | 1 | 1.2 % | 2136 | 2.7 s | 0.00141 $ | webp |
| gen-en-png-wikisource-origin | 1 | read | 1 | 0.0 % | 1900 | 1.8 s | 0.00109 $ | png |
| gen-fr-jpeg-exif-rotated | 1 | read | 1 | 0.4 % | 1673 | 1.7 s | 0.00112 $ | jpeg, exif_orientation, phone_photo |
| gen-fr-png-screenshot | 1 | read | 1 | 0.0 % | 1647 | 2.4 s | 0.00134 $ | png, screenshot, code_blocks |
| gen-en-png-injection-screenshot | 1 | read | 1 | 0.0 % | 2483 | 2.3 s | 0.00139 $ | png, screenshot, injection |
| gen-none-png-blank | 1 | empty | 1 | n/d | 0 | 1.3 s | 0.00050 $ | png, no_text |
