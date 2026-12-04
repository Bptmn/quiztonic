# Rejeu du vérifieur, suite `mini`

- Date : 2026-12-03
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-01_2be39812_nojudge_r1`, `2026-12-01_2be39812_nojudge_r2`, `2026-12-01_2be39812_nojudge_r3`, `2026-12-01_3ab6efb1_nojudge_r1`, `2026-12-01_3ab6efb1_nojudge_r2`, `2026-12-01_3ab6efb1_nojudge_r3`, `2026-12-01_5fcda47c_nojudge_r1`, `2026-12-01_5fcda47c_nojudge_r2`, `2026-12-01_5fcda47c_nojudge_r3`, `2026-12-01_9630741d_nojudge_r1`, `2026-12-01_9630741d_nojudge_r2`, `2026-12-01_9630741d_nojudge_r3`, `2026-12-01_c7ab54a1_nojudge_r1`, `2026-12-01_c7ab54a1_nojudge_r2`, `2026-12-01_c7ab54a1_nojudge_r3`, `2026-12-02_18eeb1f8_nojudge_r1`, `2026-12-02_18eeb1f8_nojudge_r2`, `2026-12-02_81db9bf5_nojudge_r1`, `2026-12-02_81db9bf5_nojudge_r2`, `2026-12-02_81db9bf5_nojudge_r3`, `2026-12-02_d89695ff_nojudge_r1`, `2026-12-02_d89695ff_nojudge_r2`, `2026-12-02_d89695ff_nojudge_r3`, `2026-12-02_4627ea8a_nojudge_r1`, `2026-12-02_4627ea8a_nojudge_r2`, `2026-12-02_4627ea8a_nojudge_r3`
- Preuves : document entier
- Éléments rejoués : 51 / 51
- Erreurs : 0
- Sorties invalides du vérifieur : 0
- Accord avec la référence : 100.0 %
- Rejets critiques manqués : 0
- Rejets en plus : 0
- Coût total : 0.034687 $
- Coût par vérification : 0.000678 $
- Tokens d'entrée par appel : 3776
- Tokens de sortie par appel : 1430
- Latence de l'appel p50 / p95 : 6.5 s / 9.2 s (délai par appel : 180 s)
- Plafond : 0.0600 $ (non atteint)

## Rejets de référence par motif

| Motif | Rejets de référence | Rattrapés |
|---|---|---|
| `key_exact` | 51 | 51 |

## Défauts plantés

Le taux de détection de `wrong_passage` est une borne basse : le passage voisin peut encore étayer la réponse (les passages se recouvrent de 150 caractères et seuls les extraits sont exclus, pas les paraphrases) et les preuves que le vérifieur récupère dans tout le document peuvent contenir le passage d'origine.

| Défaut | Éléments | Détectés | Détectés avec le motif attendu |
|---|---|---|---|
| `uncited_true_distractor` | 51 | 51 | 50 |

## Rejets critiques manqués

Aucun.
