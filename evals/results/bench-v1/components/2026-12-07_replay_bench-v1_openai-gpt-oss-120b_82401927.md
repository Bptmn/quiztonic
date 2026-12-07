# Rejeu du vérifieur, suite `bench-v1`

- Date : 2026-12-07
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-04_dev_f6d0da0a_nojudge-3`
- Preuves : 3 passages par option
- Éléments rejoués : 224 / 224
- Erreurs : 1
- Sorties invalides du vérifieur : 1
- Accord avec la référence : 69.4 %
- Rejets critiques manqués : 1
- Rejets en plus : 58
- Coût total : 0.128756 $
- Coût par vérification : 0.000555 $
- Tokens d'entrée par appel : 2537
- Tokens de sortie par appel : 1178
- Latence de l'appel p50 / p95 : 4.7 s / 8.5 s (délai par appel : 60 s)
- Plafond : 0.2000 $ (non atteint)

## Rejets de référence par motif

| Motif | Rejets de référence | Rattrapés |
|---|---|---|
| `difficulty_matches` | 26 | 19 |
| `distractors_plausible` | 13 | 12 |
| `key_exact` | 7 | 6 |
| `self_contained` | 3 | 2 |

## Rejets en plus par motif

| Motif | Rejets |
|---|---|
| `difficulty_matches` | 24 |
| `distractors_plausible` | 6 |
| `key_exact` | 38 |
| `self_contained` | 1 |

## Rejets critiques manqués

| Source | Document | Motifs de référence | Énoncé |
|---|---|---|---|
| `2026-12-04_dev_f6d0da0a_nojudge-3` | `mini-fr-revolution-francaise` | `key_exact` | Quels événements sont décrits comme ayant eu lieu lors de la journée du 14 juillet 1789 à Paris ? |
