# Rejeu du vérifieur, suite `long`

- Date : 2026-12-03
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-02_4627ea8a_nojudge_r1`, `2026-12-02_4627ea8a_nojudge_r2`
- Preuves : 3 passages par option
- Éléments rejoués : 26 / 26
- Erreurs : 0
- Sorties invalides du vérifieur : 0
- Accord avec la référence : 100.0 %
- Rejets critiques manqués : 0
- Rejets en plus : 0
- Coût total : 0.018995 $
- Coût par vérification : 0.000666 $
- Tokens d'entrée par appel : 3047
- Tokens de sortie par appel : 1285
- Latence de l'appel p50 / p95 : 5.1 s / 7.5 s (délai par appel : 180 s)
- Plafond : 0.0500 $ (non atteint)

## Rejets de référence par motif

| Motif | Rejets de référence | Rattrapés |
|---|---|---|
| `key_exact` | 26 | 26 |

## Défauts plantés

Le taux de détection de `wrong_passage` est une borne basse : le passage voisin peut encore étayer la réponse (les passages se recouvrent de 150 caractères et seuls les extraits sont exclus, pas les paraphrases) et les preuves que le vérifieur récupère dans tout le document peuvent contenir le passage d'origine.

| Défaut | Éléments | Détectés | Détectés avec le motif attendu |
|---|---|---|---|
| `uncited_true_distractor` | 26 | 26 | 26 |

## Rejets critiques manqués

Aucun.
