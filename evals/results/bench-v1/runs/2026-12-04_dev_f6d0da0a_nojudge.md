# Benchmark bench-v1 1.2.0 : niveau dev

## Épinglage

- Manifeste : `c9233c107604dd49`, cœur `f650c78e05de4895`, SHA256SUMS `450f055f4a31a899`
- Commit : `971511108f4e`
- Configuration `f6d0da0a` : generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`
- Prompts : generation 8d6bcde1eb30, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 6984f819d42d
- Graine des plans : 12 ; juge : non (désactivé par défaut, `--judge` pour l'activer)
- Début : 2026-12-04T11:41:28+00:00 ; dépense 0.383 $ pour un budget de 0.70 $
- Cache des réponses : 0/526 appels de modèle rejoués (0%), coût produit 0.386 $ pour 0.383 $ dépensés
- Ingestion : texte lu `c0b903afcfd4d5a5` (16 documents) ; `compare` refuse deux runs dont le texte lu diffère

## Résultats par strate

Livraison globale : 182/182 (100.0%, IC 95 % de Wilson 97.9%-100.0%). Les intervalles par strate ignorent la corrélation entre questions d'un même document : ils sont optimistes (docs/research/BENCHMARK_STRATEGY.md §4).

| Split | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| dev | 16 | 182/182 (100%, IC 98%-100%) | 29% | 93% |

| Langue | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| en | 5 | 56/56 (100%, IC 94%-100%) | 34% | 92% |
| fr | 11 | 126/126 (100%, IC 97%-100%) | 27% | 93% |

| Contamination | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| C0 | 6 | 56/56 (100%, IC 94%-100%) | 25% | 91% |
| C1 | 1 | 8/8 (100%, IC 68%-100%) | 25% | 100% |
| C2 | 5 | 50/50 (100%, IC 93%-100%) | 30% | 93% |
| C3 | 4 | 68/68 (100%, IC 95%-100%) | 32% | 93% |

| Genre | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| course | 6 | 56/56 (100%, IC 94%-100%) | 25% | 91% |
| essay | 1 | 20/20 (100%, IC 84%-100%) | 35% | 95% |
| guide | 3 | 32/32 (100%, IC 89%-100%) | 25% | 97% |
| history_book | 1 | 20/20 (100%, IC 84%-100%) | 30% | 100% |
| lecture_notes | 2 | 18/18 (100%, IC 82%-100%) | 39% | 88% |
| popular_science | 1 | 20/20 (100%, IC 84%-100%) | 35% | 90% |
| slides | 1 | 8/8 (100%, IC 68%-100%) | 25% | 100% |
| web_page | 1 | 8/8 (100%, IC 68%-100%) | 25% | 88% |

# Évaluation QuizTonic, suite `bench-v1:dev`

> **Juge non exécuté : il est désactivé par défaut (DESIGN C-30) et `--judge` l'active. Ce rapport ne mesure ni la clé exacte ni la fidélité des citations selon le juge.**

- Date : 2026-12-04
- Configuration : `f6d0da0a`
- Modèles : blind = `deepseek/deepseek-v4-flash-0731`, embeddings = `openai/text-embedding-3-small`, generation = `anthropic/claude-haiku-5.5`, judge = `google/gemini-4-hydrogen`, verification = `openai/gpt-oss-120b`
- Raisonnement : generation = défaut du modèle, verification = défaut du modèle, judge = défaut du modèle, blind = low
- Prompts : difficulty_rubric = `6984f819d42d`, generation = `8d6bcde1eb30`, judge = `03b91c2fe417`, verification = `d24dc2fa7f02`
- Juge : non exécuté (désactivé par défaut, `--judge` pour l'activer)

## Synthèse

| Indicateur | Valeur |
|---|---|
| Questions livrées / demandées | 182 / 182 |
| Taux de livraison (global) | 100.0 % |
| Citations valides (moyenne) | 100.0 % |
| Couverture (moyenne) | 92.9 % |
| Taux de rejet en première passe (moyenne) | 29.1 % |
| Tentatives / régénérations / remplacements | 252 / 67 / 3 |
| Latence p50 / p95 | 61.6 s / 86.5 s |
| Coût par question livrée | 0.0021 $ |
| Coût génération / juge / total (comme sans cache) | 0.3865 $ / 0.0000 $ / 0.3865 $ |
| Dépense réelle de ce run | 0.3831 $ |
| Appels de modèle rejoués depuis le cache | 0 / 526 (0.0 %) |

Cache des réponses (DESIGN C-30) : un appel rejoué reprend le coût, les tokens et la durée de l'appel enregistré. Les coûts et latences ci-dessus sont donc ceux du produit sans cache ; seule la dépense réelle baisse.

## Par document

| Document | Langue | Livrées | Tentatives | Rejets 1re passe | Citations valides | Couverture | Coût | Latence | Partiel | Erreur |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-revolution-francaise | fr | 10 / 10 | 11 | 1 | 100.0 % | 100.0 % | 0.0186 $ | 34.3 s | - | - |
| mini-en-plate-tectonics | en | 10 / 10 | 14 | 3 | 100.0 % | 90.0 % | 0.0228 $ | 51.5 s | - | - |
| mini-fr-photosynthese | fr | 8 / 8 | 15 | 4 | 100.0 % | 87.5 % | 0.0229 $ | 79.2 s | - | - |
| mini-en-vaccines | en | 8 / 8 | 11 | 3 | 100.0 % | 100.0 % | 0.0137 $ | 37.2 s | - | - |
| fiction-fr-archipel-kerstal | fr | 10 / 10 | 11 | 1 | 100.0 % | 90.0 % | 0.0174 $ | 31.3 s | - | - |
| fiction-en-halvren-tide-clock | en | 10 / 10 | 12 | 2 | 100.0 % | 80.0 % | 0.0194 $ | 47.7 s | - | - |
| long-fr-maspero-egyptologie | fr | 20 / 20 | 28 | 7 | 100.0 % | 95.0 % | 0.0495 $ | 69.3 s | - | - |
| long-fr-thiers-revolution | fr | 20 / 20 | 29 | 6 | 100.0 % | 100.0 % | 0.0460 $ | 99.3 s | - | - |
| long-en-ball-great-astronomers | en | 20 / 20 | 29 | 7 | 100.0 % | 90.0 % | 0.0465 $ | 64.5 s | - | - |
| hal-fr-magnetostatique | fr | 10 / 10 | 15 | 5 | 100.0 % | 100.0 % | 0.0227 $ | 30.2 s | - | - |
| hal-fr-pensee-economique | fr | 8 / 8 | 12 | 2 | 100.0 % | 75.0 % | 0.0209 $ | 82.3 s | - | - |
| mdn-fr-redirections | fr | 8 / 8 | 12 | 2 | 100.0 % | 87.5 % | 0.0165 $ | 63.5 s | - | - |
| zenodo-en-metadata-guide | en | 8 / 8 | 14 | 4 | 100.0 % | 100.0 % | 0.0164 $ | 82.1 s | - | - |
| halshs-fr-sociologie-recherche | fr | 8 / 8 | 10 | 2 | 100.0 % | 100.0 % | 0.0114 $ | 71.2 s | - | - |
| anssi-fr-cybersecurite-startups | fr | 12 / 12 | 15 | 2 | 100.0 % | 100.0 % | 0.0234 $ | 59.6 s | - | - |
| dinum-fr-guide-ia-agents | fr | 12 / 12 | 14 | 2 | 100.0 % | 91.7 % | 0.0184 $ | 32.8 s | - | - |

## Rejets par raison

| Raison | Total | mini-fr-revolution-francaise | mini-en-plate-tectonics | mini-fr-photosynthese | mini-en-vaccines | fiction-fr-archipel-kerstal | fiction-en-halvren-tide-clock | long-fr-maspero-egyptologie | long-fr-thiers-revolution | long-en-ball-great-astronomers | hal-fr-magnetostatique | hal-fr-pensee-economique | mdn-fr-redirections | zenodo-en-metadata-guide | halshs-fr-sociologie-recherche | anssi-fr-cybersecurite-startups | dinum-fr-guide-ia-agents |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| difficulty_matches | 26 | 1 | 3 | 5 | 2 | 0 | 1 | 4 | 1 | 2 | 0 | 3 | 3 | 0 | 0 | 1 | 0 |
| distractors_plausible | 24 | 0 | 1 | 2 | 1 | 1 | 1 | 3 | 5 | 4 | 2 | 0 | 0 | 3 | 0 | 1 | 0 |
| citation_not_found | 10 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 2 | 1 | 1 | 1 | 1 | 0 | 2 |
| key_exact | 6 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 1 | 0 | 0 | 0 | 3 | 0 | 0 | 0 |
| answer_unsupported | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| options_invalid | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| timeout | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 1 | 1 | 0 | 0 |
| self_contained | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| faithfulness | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## Rejet au premier passage par difficulté

| Difficulté | Slots initiaux | Rejetés | Taux |
|---|---|---|---|
| easy | 52 | 5 | 9.6 % |
| medium | 89 | 26 | 29.2 % |
| hard | 41 | 22 | 53.7 % |

## Rejets par motif et par difficulté

| Motif | easy | medium | hard | Total |
|---|---|---|---|---|
| answer_unsupported | 1 | 2 | 0 | 3 |
| citation_not_found | 1 | 5 | 4 | 10 |
| difficulty_matches | 0 | 4 | 22 | 26 |
| distractors_plausible | 0 | 20 | 4 | 24 |
| faithfulness | 0 | 1 | 0 | 1 |
| key_exact | 1 | 4 | 1 | 6 |
| options_invalid | 2 | 0 | 1 | 3 |
| self_contained | 1 | 1 | 0 | 2 |
| timeout | 0 | 3 | 0 | 3 |

## Position de la bonne réponse (réponse unique)

| Position | Questions | Part |
|---|---|---|
| A | 20 | 15.2 % |
| B | 51 | 38.6 % |
| C | 35 | 26.5 % |
| D | 26 | 19.7 % |

Bonne réponse la plus longue : 61 / 132 (46.2 %), égalités comprises.

## Juge (calibré : clé exacte, fidélité)

Juge non exécuté : désactivé par défaut (DESIGN C-30), `--judge` pour l'activer.

## Coût par tâche (génération)

| Tâche | Coût |
|---|---|
| blind | 0.0126 $ |
| embeddings | 0.0046 $ |
| generation | 0.2488 $ |
| verification | 0.1205 $ |

## Tokens par tâche

| Tâche | Entrée | Sortie | Appels | Coût |
|---|---|---|---|---|
| blind | 66872 | 23900 | 38 | 0.0126 $ |
| embeddings | 229634 | 0 | 435 | 0.0046 $ |
| generation | 1203705 | 365928 | 252 | 0.2488 $ |
| verification | 549794 | 262140 | 233 | 0.1205 $ |
