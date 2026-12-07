# Bilan du MVP

> **État au 2026-12-04** : historique — bilan du MVP au 2026-11-27, sorti du README. Les commandes `quiztonic eval` et `quiztonic benchmark` et la suite `mini` sont retirées ; l'état actuel est dans [status.md](status.md).

## Critères de sortie

Critères de sortie du MVP ([PRD](../PRD.md) §10.2), vérifiés le 2026-11-27 sur la branche `feat/mvp` :

| Critère | État | Preuve |
|---|---|---|
| Quiz vérifié depuis un texte et depuis un PDF, dans Docker, avec `single` et `multiple` | ✅ | Image Docker lancée par `docker compose`. Markdown (`plate_tectonics.md`) : 200, 6/6 questions (3 `single`, 3 `multiple`), 65 s, 0,016 $ ; PDF (`photosynthese.pdf`) : 200, 5/5 (3 `single`, 2 `multiple`), 106 s, 0,017 $. Coût complet et citations présentes dans les deux cas. |
| 100 % de citations valides, aucune erreur 500 sur l'évaluation minimale | ✅ | Citations valides à 100 % et aucune erreur sur les 4 documents (`evals/results/2026-11-27_6e97ef0b.md`). |
| Coût réel et latence dans chaque rapport | ✅ | `report.cost` (total, par tâche, `complete`) et `report.latency_ms` dans chaque réponse et dans chaque rapport d'évaluation. |
| Une trace LangSmith par génération | ⏳ | Le traçage est branché (`trace_id` renvoyé, run racine `quiz_generation`) et un test hors ligne vérifie qu'une génération donne exactement une trace, régénérations, contrôle à l'aveugle et remplacements compris. Le contrôle en conditions réelles reste à faire : le quota gratuit de LangSmith a été épuisé le 2 décembre par les outils de mesure, qui ne tracent plus par défaut. |
| CI verte (lint, typage, tests, build Docker, scan de secrets) | ⏳ | Équivalent local : `ruff check`, `ruff format --check`, `mypy --strict`, 391 tests et `docker build` passent. CI sur GitHub : en attente du premier push. |
| Mesure de référence versionnée | ✅ | `evals/results/2026-11-27_30d59308.{json,md}` (référence) et `2026-11-27_6e97ef0b.{json,md}` (configuration finale). |

## Premières mesures (suite `mini`)

Ces premières mesures datent du MVP. La suite `mini` est retirée depuis le 2026-12-04 : ses documents sont dans le banc qualité (voir plus bas).

Suite `mini` : 4 documents originaux (2 FR, 2 EN ; texte, Markdown, 2 PDF), 36 questions demandées, une seule exécution par configuration (à cette taille, 2 à 3 questions d'écart sont du bruit).
Modèles : génération `anthropic/claude-haiku-5.5`, vérification `openai/gpt-6-luna`, juge `google/gemini-4-hydrogen`.

| Métrique | Référence `30d59308` | Finale `6e97ef0b` | Cible de réglage |
|---|---|---|---|
| Taux de livraison | 72,2 % (26/36) | **100 %** (36/36) | ≥ 90 % : atteinte |
| Rejet au premier passage | 56,2 % | 47,5 % | ≤ 35 % : **manquée** |
| Citations valides | 100 % | 100 % | 100 % : atteinte |
| Couverture@N (**borne basse** : calculée avec la première citation de chaque question, corrigée depuis) | 84,3 % | 72,5 % | — |
| Juge (non calibré) : fidélité / clé exacte | 100 % / 100 % | 100 % / 100 % | ≥ 95 % : atteinte |
| Juge (non calibré) : distracteurs plausibles | 84,6 % | 80,6 % | ≥ 85 % : **manquée** |
| Juge (non calibré) : justesse de difficulté | 88,5 % | 88,9 % | ≥ 75 % : atteinte |
| Latence p50 / p95 | 94 s / 114 s | 45 s / 84 s | p95 ≤ 90 s : atteinte sur cette mesure, pas de façon fiable |
| Coût par quiz (génération) | ≈ 0,028 $ | ≈ 0,025 $ | ≤ 0,10 $ : atteinte |

Les scores du juge sont **indicatifs** : aucune annotation humaine ne l'a encore calibré, et il ne constitue pas un critère de sortie.
Les deux cibles manquées (rejet au premier passage, plausibilité des distracteurs) sont documentées avec leurs causes probables et les leviers de l'itération 1 dans [`evals/results/TUNING.md`](../evals/results/TUNING.md).
Un tour de réduction du coût, mesuré sur 3 runs par configuration (commande `quiztonic eval`, retirée depuis), est décrit dans [`evals/results/COST.md`](../evals/results/COST.md). Il a montré qu'un run unique varie d'environ 10 points sur le rejet au premier passage (33,5 % en moyenne sur 3 runs de la configuration actuelle), et qu'aucun levier indépendant du modèle ne baissait le coût par question livrée (environ 0,003 $) au-delà de ce bruit.
Depuis le PRD 0.8, il n'y a plus de cible de coût chiffrée : la configuration par défaut est celle du meilleur rapport prix/qualité mesuré par le benchmark des modèles, avec la fidélité et la clé exacte comme limites dures.
Le journal de ce benchmark est [`evals/results/BENCHMARK.md`](../evals/results/BENCHMARK.md). Il a été fait avec la commande `quiztonic benchmark`, retirée le 2026-12-04 avec les suites : on compare désormais des modèles en lançant le banc qualité une fois par configuration, puis `quiztonic quality compare`. `quiztonic replay-verifier` rejoue toujours des questions enregistrées à travers un autre vérifieur (crédits OpenRouter, rapports dans `evals/benchmark/`).
Résultat du 2026-12-02 : le vérifieur par défaut devient `openai/gpt-oss-120b`, avec `anthropic/claude-haiku-5.5` en génération. Le coût passe d'environ 0,0029 $ à 0,0019 $ par question livrée, sans baisse de qualité mesurée par le juge. Ce vérifieur est en revanche plus permissif au rejeu ; les réserves sont détaillées dans le journal.
La couverture des résultats versionnés est une borne basse : le calcul initial ne regardait que la première citation de chaque question, alors que le PRD compte toutes les citations. Il est corrigé dans le code, sans réexécution payante des mesures.
