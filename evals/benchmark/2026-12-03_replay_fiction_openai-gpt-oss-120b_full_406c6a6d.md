# Rejeu du vérifieur, suite `fiction`

- Date : 2026-12-03
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-02_4627ea8a_nojudge_r2`, `2026-12-02_4627ea8a_nojudge_r3`
- Preuves : document entier
- Éléments rejoués : 58 / 58
- Erreurs : 0
- Sorties invalides du vérifieur : 0
- Accord avec la référence : 86.2 %
- Rejets critiques manqués : 4
- Rejets en plus : 2
- Coût total : 0.025374 $
- Coût par vérification : 0.000437 $
- Tokens d'entrée par appel : 2543
- Tokens de sortie par appel : 1062
- Latence de l'appel p50 / p95 : 4.7 s / 6.8 s (délai par appel : 180 s)
- Plafond : 0.0600 $ (non atteint)

## Rejets de référence par motif

| Motif | Rejets de référence | Rattrapés |
|---|---|---|
| `difficulty_matches` | 8 | 6 |
| `distractors_plausible` | 3 | 3 |
| `key_exact` | 10 | 6 |

## Rejets en plus par motif

| Motif | Rejets |
|---|---|
| `key_exact` | 2 |

## Rejets critiques manqués

| Source | Document | Motifs de référence | Énoncé |
|---|---|---|---|
| `2026-12-02_4627ea8a_nojudge_r3` | `halvren-tide-clock` | `key_exact` | Why did Telloway replace the copper parts of the Brelwick tide clock with a tin and lead alloy in 1776? |
| `2026-12-02_4627ea8a_nojudge_r3` | `halvren-tide-clock` | `key_exact` | Why did the float chamber of the Brelwick tide clock have to be made twice as thick after Telloway switched to the pewt… |
| `2026-12-02_4627ea8a_nojudge_r3` | `halvren-tide-clock` | `key_exact` | Telloway's narrower pipe made the Brelwick tide clock's reading steadier. What drawback came with that change? |
| `2026-12-02_4627ea8a_nojudge_r3` | `halvren-tide-clock` | `key_exact` | What explains why the clock installed at the Callan Ferry harbour never worked well? |
