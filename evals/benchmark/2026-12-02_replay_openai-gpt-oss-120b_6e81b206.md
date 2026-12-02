# Rejeu du vérifieur, suite `mini`

- Date : 2026-12-02
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-02_4627ea8a_nojudge_r1`
- Preuves : 3 passages par option
- Éléments rejoués : 49 / 49
- Erreurs : 1
- Sorties invalides du vérifieur : 0
- Accord avec la référence : 83.3 %
- Rejets critiques manqués : 4
- Rejets en plus : 3
- Coût total : 0.029268 $
- Coût par vérification : 0.000602 $
- Tokens d'entrée par appel : 1976
- Tokens de sortie par appel : 1130
- Latence de l'appel p50 / p95 : 4.7 s / 6.5 s (délai par appel : 180 s)
- Plafond : 0.0600 $ (non atteint)

## Rejets de référence par motif

| Motif | Rejets de référence | Rattrapés |
|---|---|---|
| `difficulty_matches` | 7 | 5 |
| `distractors_plausible` | 2 | 1 |
| `faithfulness` | 1 | 0 |
| `key_exact` | 7 | 4 |

## Rejets en plus par motif

| Motif | Rejets |
|---|---|
| `key_exact` | 3 |

## Rejets critiques manqués

| Source | Document | Motifs de référence | Énoncé |
|---|---|---|---|
| `2026-12-02_4627ea8a_nojudge_r1` | `revolution-francaise` | `difficulty_matches`, `distractors_plausible`, `faithfulness` | Quelle bataille, remportée contre les Prussiens le 20 septembre 1792, est une victoire de l'armée française ? |
| `2026-12-02_4627ea8a_nojudge_r1` | `revolution-francaise` | `key_exact` | Quel événement a mis fin au régime du Directoire en novembre 1799 ? |
| `2026-12-02_4627ea8a_nojudge_r1` | `plate-tectonics` | `key_exact` | Which kind of earthquake is produced where one tectonic plate dives beneath another, and is among the most powerful ear… |
| `2026-12-02_4627ea8a_nojudge_r1` | `photosynthese` | `key_exact` | Dans un climat chaud et sec, quel mécanisme permet au maïs de limiter les pertes liées à la photosynthèse ? |
