# Rejeu du vérifieur, suite `fiction`

- Date : 2026-12-03
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-02_4627ea8a_nojudge_r1`, `2026-12-02_4627ea8a_nojudge_r2`, `2026-12-02_4627ea8a_nojudge_r3`
- Preuves : document entier
- Éléments rejoués : 12 / 12
- Erreurs : 0
- Sorties invalides du vérifieur : 0
- Accord avec la référence : 100.0 %
- Rejets critiques manqués : 0
- Rejets en plus : 0
- Coût total : 0.008805 $
- Coût par vérification : 0.000730 $
- Tokens d'entrée par appel : 2681
- Tokens de sortie par appel : 1496
- Latence de l'appel p50 / p95 : 7.7 s / 9.5 s (délai par appel : 180 s)
- Plafond : 0.0300 $ (non atteint)

## Rejets de référence par motif

| Motif | Rejets de référence | Rattrapés |
|---|---|---|
| `key_exact` | 12 | 12 |

## Défauts plantés

Le taux de détection de `wrong_passage` est une borne basse : le passage voisin peut encore étayer la réponse (les passages se recouvrent de 150 caractères et seuls les extraits sont exclus, pas les paraphrases) et les preuves que le vérifieur récupère dans tout le document peuvent contenir le passage d'origine.

| Défaut | Éléments | Détectés | Détectés avec le motif attendu |
|---|---|---|---|
| `uncited_true_distractor` | 12 | 12 | 12 |

## Rejets critiques manqués

Aucun.
