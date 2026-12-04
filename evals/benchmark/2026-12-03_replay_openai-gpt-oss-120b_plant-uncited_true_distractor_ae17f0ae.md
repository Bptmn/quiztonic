# Rejeu du vérifieur, suite `mini`

- Date : 2026-12-03
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-01_2be39812_nojudge_r1`, `2026-12-01_2be39812_nojudge_r2`, `2026-12-01_2be39812_nojudge_r3`, `2026-12-01_3ab6efb1_nojudge_r1`, `2026-12-01_3ab6efb1_nojudge_r2`, `2026-12-01_3ab6efb1_nojudge_r3`, `2026-12-01_5fcda47c_nojudge_r1`, `2026-12-01_5fcda47c_nojudge_r2`, `2026-12-01_5fcda47c_nojudge_r3`, `2026-12-01_9630741d_nojudge_r1`, `2026-12-01_9630741d_nojudge_r2`, `2026-12-01_9630741d_nojudge_r3`, `2026-12-01_c7ab54a1_nojudge_r1`, `2026-12-01_c7ab54a1_nojudge_r2`, `2026-12-01_c7ab54a1_nojudge_r3`, `2026-12-02_18eeb1f8_nojudge_r1`, `2026-12-02_18eeb1f8_nojudge_r2`, `2026-12-02_81db9bf5_nojudge_r1`, `2026-12-02_81db9bf5_nojudge_r2`, `2026-12-02_81db9bf5_nojudge_r3`, `2026-12-02_d89695ff_nojudge_r1`, `2026-12-02_d89695ff_nojudge_r2`, `2026-12-02_d89695ff_nojudge_r3`
- Preuves : 3 passages par option
- Éléments rejoués : 45 / 45
- Erreurs : 0
- Sorties invalides du vérifieur : 0
- Accord avec la référence : 97.8 %
- Rejets critiques manqués : 1
- Rejets en plus : 0
- Coût total : 0.028392 $
- Coût par vérification : 0.000624 $
- Tokens d'entrée par appel : 2310
- Tokens de sortie par appel : 1362
- Latence de l'appel p50 / p95 : 5.8 s / 9.2 s (délai par appel : 180 s)
- Plafond : 0.0500 $ (non atteint)

## Rejets de référence par motif

| Motif | Rejets de référence | Rattrapés |
|---|---|---|
| `key_exact` | 45 | 44 |

## Défauts plantés

Le taux de détection de `wrong_passage` est une borne basse : le passage voisin peut encore étayer la réponse (les passages se recouvrent de 150 caractères et seuls les extraits sont exclus, pas les paraphrases) et les preuves que le vérifieur récupère dans tout le document peuvent contenir le passage d'origine.

| Défaut | Éléments | Détectés | Détectés avec le motif attendu |
|---|---|---|---|
| `uncited_true_distractor` | 45 | 44 | 43 |

## Rejets critiques manqués

| Source | Document | Motifs de référence | Énoncé |
|---|---|---|---|
| `2026-12-01_9630741d_nojudge_r1` | `revolution-francaise` | `key_exact` | Quelles affirmations relient correctement les idées politiques, la situation fiscale et les événements survenus entre 1… |
