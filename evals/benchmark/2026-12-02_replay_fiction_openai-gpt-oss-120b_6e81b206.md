# Rejeu du vérifieur, suite `fiction`

- Date : 2026-12-02
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-02_4627ea8a_nojudge_r1`
- Preuves : 3 passages par option
- Éléments rejoués : 34 / 34
- Erreurs : 1
- Sorties invalides du vérifieur : 0
- Accord avec la référence : 75.8 %
- Rejets critiques manqués : 4
- Rejets en plus : 3
- Coût total : 0.019710 $
- Coût par vérification : 0.000592 $
- Tokens d'entrée par appel : 2019
- Tokens de sortie par appel : 1156
- Latence de l'appel p50 / p95 : 4.5 s / 6.3 s (délai par appel : 180 s)
- Plafond : 0.0400 $ (non atteint)

## Rejets de référence par motif

| Motif | Rejets de référence | Rattrapés |
|---|---|---|
| `difficulty_matches` | 6 | 5 |
| `key_exact` | 9 | 5 |

## Rejets en plus par motif

| Motif | Rejets |
|---|---|
| `difficulty_matches` | 1 |
| `distractors_plausible` | 1 |
| `key_exact` | 2 |

## Rejets critiques manqués

| Source | Document | Motifs de référence | Énoncé |
|---|---|---|---|
| `2026-12-02_4627ea8a_nojudge_r1` | `archipel-kerstal` | `key_exact` | Dans quelles conditions de salinité la verrine peut-elle survivre ? |
| `2026-12-02_4627ea8a_nojudge_r1` | `archipel-kerstal` | `key_exact` | Quel événement a provoqué la baisse de salinité des lagunes de Port-Hélice lors de la crise du sel de 1743 ? |
| `2026-12-02_4627ea8a_nojudge_r1` | `archipel-kerstal` | `key_exact` | Dans l'archipel de Kerstal, la verrine ne survit que au-delà d'un seuil de salinité, et les eaux de la mer ont changé a… |
| `2026-12-02_4627ea8a_nojudge_r1` | `halvren-tide-clock` | `key_exact` | Telloway replaced the copper parts with a tin and lead alloy because it resisted brackish water. What drawback did the … |
