# OCR : openai/gpt-5.4-nano (effort none)

Le 2026-12-04, prompt 6a881ea02aa2, sortie plafonnée à 8000 jetons, rendu à 1754 pixels sur le plus grand côté, 10 pages en parallèle, budget OCR de 25 s par document. Dépense : 0.0101 $ sur un plafond de 0.02 $.

CER : distance d'édition sur la longueur de la vérité, après normalisation du produit ; casse, espaces, barres de tableau et points de conduite mis de côté. Une page échouée compte pour 100 % dans le CER global. Une page non envoyée à l'OCR est notée sur sa couche texte.

## Par groupe

| Groupe | Pages | CER global | CER des pages lues | CER médian | Pages ≤ 3% | Échecs | Seconds appels | Coût par page OCR | Durée médiane d'une page | p95 |
|---|---|---|---|---|---|---|---|---|---|---|
| Scans générés | 4 | 19.5 % | 19.5 % | 0.0 % | 3/4 | 0 | 4 | 0.00253 $ | 7.7 s | 11.1 s |

## Par document

| Document | Pages | Pages OCR | Échecs | Rendu | Phase OCR | Coût | Erreur |
|---|---|---|---|---|---|---|---|
| gen-en-pdf-scan-sideways | 4 | 4 | 0 | 0.2 s | 11.2 s | 0.01012 $ |  |

## Par page

| Document | Page | Statut | Appels | CER | Caractères | Durée | Coût | Catégories |
|---|---|---|---|---|---|---|---|---|
| gen-en-pdf-scan-sideways | 1 | read | 2 | 0.1 % | 2690 | 11.1 s | 0.00315 $ | pdf, synthetic, sideways, upside_down |
| gen-en-pdf-scan-sideways | 2 | read | 2 | 0.0 % | 2644 | 7.1 s | 0.00219 $ | pdf, synthetic, sideways, upside_down |
| gen-en-pdf-scan-sideways | 3 | read | 2 | 69.4 % | 2639 | 8.3 s | 0.00258 $ | pdf, synthetic, sideways, upside_down |
| gen-en-pdf-scan-sideways | 4 | read | 2 | 0.0 % | 1443 | 6.7 s | 0.00221 $ | pdf, synthetic, sideways, upside_down |

