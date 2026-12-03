# Rejeu du vérifieur, suite `mini`

- Date : 2026-12-02
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-02_4627ea8a_nojudge_r1`
- Preuves : document entier
- Éléments rejoués : 49 / 49
- Erreurs : 1
- Sorties invalides du vérifieur : 0
- Accord avec la référence : 87.5 %
- Rejets critiques manqués : 3
- Rejets en plus : 1
- Coût total : 0.035267 $
- Coût par vérification : 0.000731 $
- Tokens d'entrée par appel : 3498
- Tokens de sortie par appel : 1146
- Latence de l'appel p50 / p95 : 4.7 s / 7.5 s (délai par appel : 180 s)
- Plafond : 0.0600 $ (non atteint)

## Rejets de référence par motif

| Motif | Rejets de référence | Rattrapés |
|---|---|---|
| `difficulty_matches` | 7 | 4 |
| `distractors_plausible` | 2 | 1 |
| `faithfulness` | 1 | 0 |
| `key_exact` | 6 | 4 |

## Rejets en plus par motif

| Motif | Rejets |
|---|---|
| `key_exact` | 1 |

## Rejets critiques manqués

| Source | Document | Motifs de référence | Énoncé |
|---|---|---|---|
| `2026-12-02_4627ea8a_nojudge_r1` | `revolution-francaise` | `difficulty_matches`, `distractors_plausible`, `faithfulness` | Quelle bataille, remportée contre les Prussiens le 20 septembre 1792, est une victoire de l'armée française ? |
| `2026-12-02_4627ea8a_nojudge_r1` | `revolution-francaise` | `key_exact` | Quelle mesure prise par la Convention a déclenché l'insurrection en Vendée au printemps 1793 ? |
| `2026-12-02_4627ea8a_nojudge_r1` | `plate-tectonics` | `key_exact` | Why does the chain of Hawaiian islands become older the farther they are from the currently active volcanic site? |
