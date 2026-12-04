# Rejeu du vérifieur, suite `fiction`

- Date : 2026-12-02
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-02_4627ea8a_nojudge_r1`
- Preuves : document entier
- Éléments rejoués : 34 / 34
- Erreurs : 1
- Sorties invalides du vérifieur : 0
- Accord avec la référence : 87.9 %
- Rejets critiques manqués : 1
- Rejets en plus : 2
- Coût total : 0.020578 $
- Coût par vérification : 0.000622 $
- Tokens d'entrée par appel : 2314
- Tokens de sortie par appel : 1174
- Latence de l'appel p50 / p95 : 4.6 s / 7.7 s (délai par appel : 180 s)
- Plafond : 0.0400 $ (non atteint)

## Rejets de référence par motif

| Motif | Rejets de référence | Rattrapés |
|---|---|---|
| `difficulty_matches` | 6 | 5 |
| `key_exact` | 8 | 7 |

## Rejets en plus par motif

| Motif | Rejets |
|---|---|
| `key_exact` | 1 |
| `self_contained` | 1 |

## Rejets critiques manqués

| Source | Document | Motifs de référence | Énoncé |
|---|---|---|---|
| `2026-12-02_4627ea8a_nojudge_r1` | `archipel-kerstal` | `key_exact` | Pourquoi un brouillard épais recouvre-t-il presque chaque matin les îles de Kerstal pendant l'été ? |
