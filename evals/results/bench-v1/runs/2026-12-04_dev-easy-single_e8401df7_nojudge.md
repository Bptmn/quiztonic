# Benchmark bench-v1 1.2.0 : niveau dev, profil easy-single

## Épinglage

- Profil de requête : `easy-single` (toutes les questions faciles, à réponse unique) ; `compare` et les rejeux refusent de mêler deux profils
- Manifeste : `c9233c107604dd49`, cœur `f650c78e05de4895`, SHA256SUMS `450f055f4a31a899`
- Commit : `f1881641c94b` (modifications non commitées)
- Configuration `e8401df7` : generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`, ocr `google/gemini-3.1-flash-lite`
- Prompts : generation 8d6bcde1eb30, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 6984f819d42d
- Graine des plans : 12 ; juge : non (désactivé par défaut, `--judge` pour l'activer)
- Début : 2026-12-04T18:46:04+00:00 ; dépense 0.217 $ pour un budget de 0.35 $
- Cache des réponses : 65/462 appels de modèle rejoués (14%), coût produit 0.256 $ pour 0.217 $ dépensés
- Ingestion : texte lu `2eb088c123fa3f4a` (16 documents) ; `compare` refuse deux runs dont le texte lu diffère

## Résultats par strate

Livraison globale : 180/182 (98.9%, IC 95 % de Wilson 96.1%-99.7%). Les intervalles par strate ignorent la corrélation entre questions d'un même document : ils sont optimistes (docs/research/BENCHMARK_STRATEGY.md §4).

| Split | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| dev | 16 | 180/182 (99%, IC 96%-100%) | 17% | 86% |

| Langue | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| en | 5 | 56/56 (100%, IC 94%-100%) | 23% | 87% |
| fr | 11 | 124/126 (98%, IC 94%-100%) | 14% | 86% |

| Contamination | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| C0 | 6 | 56/56 (100%, IC 94%-100%) | 14% | 81% |
| C1 | 1 | 8/8 (100%, IC 68%-100%) | 25% | 75% |
| C2 | 5 | 49/50 (98%, IC 90%-100%) | 16% | 89% |
| C3 | 4 | 67/68 (99%, IC 92%-100%) | 19% | 94% |

| Genre | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| course | 6 | 56/56 (100%, IC 94%-100%) | 14% | 81% |
| essay | 1 | 19/20 (95%, IC 76%-99%) | 15% | 84% |
| guide | 3 | 32/32 (100%, IC 89%-100%) | 16% | 93% |
| history_book | 1 | 20/20 (100%, IC 84%-100%) | 20% | 90% |
| lecture_notes | 2 | 17/18 (94%, IC 74%-99%) | 17% | 83% |
| popular_science | 1 | 20/20 (100%, IC 84%-100%) | 25% | 100% |
| slides | 1 | 8/8 (100%, IC 68%-100%) | 25% | 75% |
| web_page | 1 | 8/8 (100%, IC 68%-100%) | 12% | 100% |

# Évaluation QuizTonic, suite `bench-v1:dev`

> **Juge non exécuté : il est désactivé par défaut (DESIGN C-30) et `--judge` l'active. Ce rapport ne mesure ni la clé exacte ni la fidélité des citations selon le juge.**

- Date : 2026-12-04
- Configuration : `e8401df7`
- Modèles : blind = `deepseek/deepseek-v4-flash-0731`, embeddings = `openai/text-embedding-3-small`, generation = `anthropic/claude-haiku-5.5`, judge = `google/gemini-4-hydrogen`, ocr = `google/gemini-3.1-flash-lite`, verification = `openai/gpt-oss-120b`
- Raisonnement : generation = défaut du modèle, verification = défaut du modèle, judge = défaut du modèle, blind = low, ocr = défaut du modèle
- Prompts : difficulty_rubric = `6984f819d42d`, generation = `8d6bcde1eb30`, judge = `03b91c2fe417`, verification = `d24dc2fa7f02`
- Juge : non exécuté (désactivé par défaut, `--judge` pour l'activer)

## Synthèse

| Indicateur | Valeur |
|---|---|
| Questions livrées / demandées | 180 / 182 |
| Taux de livraison (global) | 98.9 % |
| Citations valides (moyenne) | 100.0 % |
| Couverture (moyenne) | 86.3 % |
| Taux de rejet en première passe (moyenne) | 16.2 % |
| Tentatives / régénérations / remplacements | 222 / 38 / 2 |
| Latence p50 / p95 | 72.3 s / 120.0 s (appels rejoués à leur durée enregistrée) |
| Coût par question livrée | 0.0014 $ |
| Coût génération / juge / total (comme sans cache) | 0.2564 $ / 0.0000 $ / 0.2564 $ |
| Dépense réelle de ce run | 0.2170 $ |
| Appels de modèle rejoués depuis le cache | 65 / 462 (14.1 %) |

Cache des réponses (DESIGN C-30) : un appel rejoué reprend le coût, les tokens et la durée de l'appel enregistré. Les coûts et latences ci-dessus sont donc ceux du produit sans cache ; seule la dépense réelle baisse.

## Par document

| Document | Langue | Livrées | Tentatives | Rejets 1re passe | Citations valides | Couverture | Coût | Latence | Partiel | Erreur |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-revolution-francaise | fr | 10 / 10 | 12 | 1 | 100.0 % | 80.0 % | 0.0150 $ | 39.9 s | - | - |
| mini-en-plate-tectonics | en | 10 / 10 | 11 | 1 | 100.0 % | 80.0 % | 0.0113 $ | 31.6 s | - | - |
| mini-fr-photosynthese | fr | 8 / 8 | 8 | 0 | 100.0 % | 100.0 % | 0.0090 $ | 20.7 s | - | - |
| mini-en-vaccines | en | 8 / 8 | 9 | 1 | 100.0 % | 87.5 % | 0.0093 $ | 69.9 s | - | - |
| fiction-fr-archipel-kerstal | fr | 10 / 10 | 11 | 1 | 100.0 % | 60.0 % | 0.0125 $ | 31.0 s | - | - |
| fiction-en-halvren-tide-clock | en | 10 / 10 | 17 | 4 | 100.0 % | 80.0 % | 0.0135 $ | 96.5 s | - | - |
| long-fr-maspero-egyptologie | fr | 19 / 20 | 23 | 3 | 100.0 % | 84.2 % | 0.0290 $ | 120.0 s | deadline_exceeded | - |
| long-fr-thiers-revolution | fr | 20 / 20 | 24 | 4 | 100.0 % | 90.0 % | 0.0305 $ | 39.0 s | - | - |
| long-en-ball-great-astronomers | en | 20 / 20 | 26 | 5 | 100.0 % | 100.0 % | 0.0313 $ | 78.3 s | - | - |
| hal-fr-magnetostatique | fr | 9 / 10 | 13 | 3 | 100.0 % | 77.8 % | 0.0187 $ | 120.0 s | deadline_exceeded | - |
| hal-fr-pensee-economique | fr | 8 / 8 | 8 | 0 | 100.0 % | 87.5 % | 0.0079 $ | 12.3 s | - | - |
| mdn-fr-redirections | fr | 8 / 8 | 9 | 1 | 100.0 % | 100.0 % | 0.0078 $ | 68.1 s | - | - |
| zenodo-en-metadata-guide | en | 8 / 8 | 12 | 2 | 100.0 % | 87.5 % | 0.0096 $ | 81.9 s | - | - |
| halshs-fr-sociologie-recherche | fr | 8 / 8 | 11 | 2 | 100.0 % | 75.0 % | 0.0129 $ | 94.1 s | - | - |
| anssi-fr-cybersecurite-startups | fr | 12 / 12 | 13 | 1 | 100.0 % | 100.0 % | 0.0185 $ | 83.6 s | - | - |
| dinum-fr-guide-ia-agents | fr | 12 / 12 | 15 | 2 | 100.0 % | 91.7 % | 0.0198 $ | 74.7 s | - | - |

## Rejets par raison

| Raison | Total | mini-fr-revolution-francaise | mini-en-plate-tectonics | mini-fr-photosynthese | mini-en-vaccines | fiction-fr-archipel-kerstal | fiction-en-halvren-tide-clock | long-fr-maspero-egyptologie | long-fr-thiers-revolution | long-en-ball-great-astronomers | hal-fr-magnetostatique | hal-fr-pensee-economique | mdn-fr-redirections | zenodo-en-metadata-guide | halshs-fr-sociologie-recherche | anssi-fr-cybersecurite-startups | dinum-fr-guide-ia-agents |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| timeout | 13 | 0 | 0 | 0 | 1 | 0 | 1 | 2 | 0 | 1 | 3 | 0 | 1 | 1 | 1 | 1 | 1 |
| length_cue | 11 | 0 | 1 | 0 | 0 | 0 | 1 | 1 | 0 | 4 | 0 | 0 | 0 | 2 | 1 | 0 | 1 |
| distractors_plausible | 8 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 3 | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 1 |
| duplicate | 4 | 0 | 0 | 0 | 0 | 1 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| difficulty_matches | 3 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 |
| answer_unsupported | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| citation_not_found | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| faithfulness | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 |
| negated_stem | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| self_contained | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |

## Rejet au premier passage par difficulté

| Difficulté | Slots initiaux | Rejetés | Taux |
|---|---|---|---|
| easy | 182 | 31 | 17.0 % |

## Rejets par motif et par difficulté

| Motif | easy | Total |
|---|---|---|
| answer_unsupported | 1 | 1 |
| citation_not_found | 1 | 1 |
| difficulty_matches | 3 | 3 |
| distractors_plausible | 8 | 8 |
| duplicate | 4 | 4 |
| faithfulness | 1 | 1 |
| length_cue | 11 | 11 |
| negated_stem | 1 | 1 |
| self_contained | 1 | 1 |
| timeout | 13 | 13 |

## Position de la bonne réponse (réponse unique)

| Position | Questions | Part |
|---|---|---|
| A | 39 | 21.7 % |
| B | 53 | 29.4 % |
| C | 49 | 27.2 % |
| D | 39 | 21.7 % |

Bonne réponse la plus longue : 63 / 180 (35.0 %), égalités comprises.

## Juge (calibré : clé exacte, fidélité)

Juge non exécuté : désactivé par défaut (DESIGN C-30), `--judge` pour l'activer.

## Coût par tâche (génération)

| Tâche | Coût |
|---|---|
| blind | 0.0105 $ |
| embeddings | 0.0042 $ |
| generation | 0.1659 $ |
| ocr | 0.0006 $ |
| verification | 0.0753 $ |

## Tokens par tâche

| Tâche | Entrée | Sortie | Appels | Coût |
|---|---|---|---|---|
| blind | 50516 | 17893 | 31 | 0.0105 $ |
| embeddings | 207941 | 0 | 409 | 0.0042 $ |
| generation | 1038150 | 233350 | 222 | 0.1659 $ |
| ocr | 1863 | 97 | 1 | 0.0006 $ |
| verification | 445249 | 183545 | 208 | 0.0753 $ |
