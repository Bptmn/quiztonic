# Rejeu du vérifieur, suite `mini`

- Date : 2026-12-02
- Modèle : `openai/gpt-6-luna`
- Raisonnement : défaut du modèle
- Sources : `2026-12-01_9630741d_nojudge_r1`, `2026-12-01_9630741d_nojudge_r2`, `2026-12-01_9630741d_nojudge_r3`, `2026-12-01_5fcda47c_nojudge_r1`, `2026-12-01_5fcda47c_nojudge_r2`, `2026-12-01_5fcda47c_nojudge_r3`, `2026-12-01_5fcda47c`
- Éléments rejoués : 398 / 398
- Erreurs : 0
- Sorties invalides du vérifieur : 0
- Accord avec la référence : 78.4 %
- Rejets critiques manqués : 6
- Rejets en plus : 39
- Coût total : 0.283637 $
- Coût par vérification : 0.000708 $
- Tokens de sortie par appel : 880
- Plafond : 0.4500 $ (non atteint)

## Rejets de référence par motif

| Motif | Rejets de référence | Rattrapés |
|---|---|---|
| `difficulty_matches` | 95 | 72 |
| `distractors_plausible` | 72 | 48 |
| `faithfulness` | 6 | 6 |
| `key_exact` | 30 | 24 |
| `self_contained` | 3 | 2 |

## Rejets en plus par motif

| Motif | Rejets |
|---|---|
| `difficulty_matches` | 19 |
| `distractors_plausible` | 21 |
| `faithfulness` | 2 |
| `key_exact` | 5 |

## Rejets critiques manqués

| Source | Document | Motifs de référence | Énoncé |
|---|---|---|---|
| `2026-12-01_9630741d_nojudge_r1` | `revolution-francaise` | `distractors_plausible`, `key_exact` | Pourquoi le tiers état réclamait-il un vote par tête lors des états généraux de 1789 ? |
| `2026-12-01_9630741d_nojudge_r3` | `revolution-francaise` | `key_exact` | Pourquoi la mauvaise récolte de 1788 a-t-elle pesé plus lourdement sur le tiers état que sur les privilégiés, au point … |
| `2026-12-01_9630741d_nojudge_r3` | `revolution-francaise` | `distractors_plausible`, `key_exact` | Parmi les affirmations suivantes sur les origines de la crise qui mène à la réunion des états généraux de 1789, lesquel… |
| `2026-12-01_9630741d_nojudge_r3` | `revolution-francaise` | `distractors_plausible`, `key_exact` | Parmi les affirmations suivantes sur la prise de la Bastille le 14 juillet 1789, lesquelles sont exactes ? |
| `2026-12-01_5fcda47c_nojudge_r3` | `revolution-francaise` | `key_exact` | Quelles affirmations décrivent exactement le parcours de l'abolition de l'esclavage en France entre 1794 et 1848 ? |
| `2026-12-01_5fcda47c_nojudge_r3` | `plate-tectonics` | `key_exact` | Why can tectonic plates move over the layer beneath them even though that layer is not molten? |
