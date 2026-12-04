# OCR : google/gemini-3.1-flash-lite

Le 2026-12-04, prompt e6b946a4af75, sortie plafonnée à 8000 jetons, rendu à 150 dpi, 10 pages en parallèle, budget OCR de 25 s par document. Dépense : 0.0428 $ sur un plafond de 0.06 $.

CER : distance d'édition sur la longueur de la vérité, après normalisation du produit ; casse, espaces, barres de tableau et points de conduite mis de côté. Une page échouée compte pour 100 % dans le CER global. Une page non envoyée à l'OCR est notée sur sa couche texte.

## Par groupe

| Groupe | Pages | CER global | CER des pages lues | CER médian | Pages ≤ 3% | Échecs | Coût par page OCR | Durée médiane d'une page | p95 |
|---|---|---|---|---|---|---|---|---|---|
| Latence (30 pages) | 30 | n/d | n/d | n/d | 0/0 | 0 | 0.00143 $ | 2.7 s | 3.8 s |

## Par document

| Document | Pages | Pages OCR | Échecs | Rendu | Phase OCR | Coût | Erreur |
|---|---|---|---|---|---|---|---|
| gen-fr-pdf-31-scanned-pages-first-30 | 30 | 30 | 0 | 1.6 s | 10.5 s | 0.04277 $ |  |

## Par page

| Document | Page | Statut | CER | Caractères | Durée | Coût | Catégories |
|---|---|---|---|---|---|---|---|
| gen-fr-pdf-31-scanned-pages-first-30 | 1 | read | n/d | 0 | 3.1 s | 0.00149 $ | pdf, synthetic, limit, ocr_page_cap |
| gen-fr-pdf-31-scanned-pages-first-30 | 2 | read | n/d | 0 | 2.8 s | 0.00145 $ | pdf, synthetic, limit, ocr_page_cap |
| gen-fr-pdf-31-scanned-pages-first-30 | 3 | read | n/d | 0 | 3.3 s | 0.00151 $ | pdf, synthetic, limit, ocr_page_cap |
| gen-fr-pdf-31-scanned-pages-first-30 | 4 | read | n/d | 0 | 3.8 s | 0.00124 $ | pdf, synthetic, limit, ocr_page_cap |
| gen-fr-pdf-31-scanned-pages-first-30 | 5 | read | n/d | 0 | 2.8 s | 0.00149 $ | pdf, synthetic, limit, ocr_page_cap |
| gen-fr-pdf-31-scanned-pages-first-30 | 6 | read | n/d | 0 | 3.0 s | 0.00145 $ | pdf, synthetic, limit, ocr_page_cap |
| gen-fr-pdf-31-scanned-pages-first-30 | 7 | read | n/d | 0 | 2.7 s | 0.00151 $ | pdf, synthetic, limit, ocr_page_cap |
| gen-fr-pdf-31-scanned-pages-first-30 | 8 | read | n/d | 0 | 2.7 s | 0.00124 $ | pdf, synthetic, limit, ocr_page_cap |
| gen-fr-pdf-31-scanned-pages-first-30 | 9 | read | n/d | 0 | 2.9 s | 0.00149 $ | pdf, synthetic, limit, ocr_page_cap |
| gen-fr-pdf-31-scanned-pages-first-30 | 10 | read | n/d | 0 | 2.9 s | 0.00145 $ | pdf, synthetic, limit, ocr_page_cap |
| gen-fr-pdf-31-scanned-pages-first-30 | 11 | read | n/d | 0 | 2.3 s | 0.00151 $ | pdf, synthetic, limit, ocr_page_cap |
| gen-fr-pdf-31-scanned-pages-first-30 | 12 | read | n/d | 0 | 2.2 s | 0.00124 $ | pdf, synthetic, limit, ocr_page_cap |
| gen-fr-pdf-31-scanned-pages-first-30 | 13 | read | n/d | 0 | 2.9 s | 0.00149 $ | pdf, synthetic, limit, ocr_page_cap |
| gen-fr-pdf-31-scanned-pages-first-30 | 14 | read | n/d | 0 | 2.2 s | 0.00145 $ | pdf, synthetic, limit, ocr_page_cap |
| gen-fr-pdf-31-scanned-pages-first-30 | 15 | read | n/d | 0 | 3.6 s | 0.00151 $ | pdf, synthetic, limit, ocr_page_cap |
| gen-fr-pdf-31-scanned-pages-first-30 | 16 | read | n/d | 0 | 2.1 s | 0.00124 $ | pdf, synthetic, limit, ocr_page_cap |
| gen-fr-pdf-31-scanned-pages-first-30 | 17 | read | n/d | 0 | 4.0 s | 0.00149 $ | pdf, synthetic, limit, ocr_page_cap |
| gen-fr-pdf-31-scanned-pages-first-30 | 18 | read | n/d | 0 | 2.2 s | 0.00145 $ | pdf, synthetic, limit, ocr_page_cap |
| gen-fr-pdf-31-scanned-pages-first-30 | 19 | read | n/d | 0 | 3.6 s | 0.00151 $ | pdf, synthetic, limit, ocr_page_cap |
| gen-fr-pdf-31-scanned-pages-first-30 | 20 | read | n/d | 0 | 1.9 s | 0.00124 $ | pdf, synthetic, limit, ocr_page_cap |
| gen-fr-pdf-31-scanned-pages-first-30 | 21 | read | n/d | 0 | 2.5 s | 0.00149 $ | pdf, synthetic, limit, ocr_page_cap |
| gen-fr-pdf-31-scanned-pages-first-30 | 22 | read | n/d | 0 | 2.5 s | 0.00145 $ | pdf, synthetic, limit, ocr_page_cap |
| gen-fr-pdf-31-scanned-pages-first-30 | 23 | read | n/d | 0 | 2.6 s | 0.00151 $ | pdf, synthetic, limit, ocr_page_cap |
| gen-fr-pdf-31-scanned-pages-first-30 | 24 | read | n/d | 0 | 1.9 s | 0.00124 $ | pdf, synthetic, limit, ocr_page_cap |
| gen-fr-pdf-31-scanned-pages-first-30 | 25 | read | n/d | 0 | 2.1 s | 0.00149 $ | pdf, synthetic, limit, ocr_page_cap |
| gen-fr-pdf-31-scanned-pages-first-30 | 26 | read | n/d | 0 | 2.3 s | 0.00145 $ | pdf, synthetic, limit, ocr_page_cap |
| gen-fr-pdf-31-scanned-pages-first-30 | 27 | read | n/d | 0 | 2.3 s | 0.00151 $ | pdf, synthetic, limit, ocr_page_cap |
| gen-fr-pdf-31-scanned-pages-first-30 | 28 | read | n/d | 0 | 2.0 s | 0.00124 $ | pdf, synthetic, limit, ocr_page_cap |
| gen-fr-pdf-31-scanned-pages-first-30 | 29 | read | n/d | 0 | 2.4 s | 0.00149 $ | pdf, synthetic, limit, ocr_page_cap |
| gen-fr-pdf-31-scanned-pages-first-30 | 30 | read | n/d | 0 | 3.5 s | 0.00145 $ | pdf, synthetic, limit, ocr_page_cap |

