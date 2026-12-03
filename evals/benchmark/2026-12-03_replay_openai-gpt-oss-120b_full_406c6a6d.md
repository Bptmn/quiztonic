# Rejeu du vérifieur, suite `mini`

- Date : 2026-12-03
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-02_4627ea8a_nojudge_r2`, `2026-12-02_4627ea8a_nojudge_r3`
- Preuves : document entier
- Éléments rejoués : 98 / 98
- Erreurs : 0
- Sorties invalides du vérifieur : 0
- Accord avec la référence : 89.8 %
- Rejets critiques manqués : 4
- Rejets en plus : 3
- Coût total : 0.047949 $
- Coût par vérification : 0.000487 $
- Tokens d'entrée par appel : 3773
- Tokens de sortie par appel : 1058
- Latence de l'appel p50 / p95 : 4.6 s / 6.6 s (délai par appel : 180 s)
- Plafond : 0.1000 $ (non atteint)

## Rejets de référence par motif

| Motif | Rejets de référence | Rattrapés |
|---|---|---|
| `difficulty_matches` | 15 | 11 |
| `distractors_plausible` | 6 | 5 |
| `key_exact` | 16 | 12 |

## Rejets en plus par motif

| Motif | Rejets |
|---|---|
| `difficulty_matches` | 1 |
| `distractors_plausible` | 1 |
| `key_exact` | 2 |

## Rejets critiques manqués

| Source | Document | Motifs de référence | Énoncé |
|---|---|---|---|
| `2026-12-02_4627ea8a_nojudge_r2` | `revolution-francaise` | `difficulty_matches`, `key_exact` | Quelle combinaison de facteurs explique le mieux pourquoi Louis XVI a convoqué les états généraux en 1789 ? |
| `2026-12-02_4627ea8a_nojudge_r2` | `photosynthese` | `key_exact` | Un blé est exposé à une forte lumière en plein après-midi d'été, mais ses stomates se referment presque complètement po… |
| `2026-12-02_4627ea8a_nojudge_r3` | `revolution-francaise` | `key_exact` | Quelle assemblée a adopté la Déclaration des droits de l'homme et du citoyen le 26 août 1789 ? |
| `2026-12-02_4627ea8a_nojudge_r3` | `revolution-francaise` | `distractors_plausible`, `key_exact` | Lors de sa tentative de fuite de la nuit du 20 au 21 juin 1791 pour rejoindre les troupes loyales à la frontière, dans … |
