# Benchmark bench-v1 1.2.0 : niveau dev, profil easy-single

## Épinglage

- Profil de requête : `easy-single` (toutes les questions faciles, à réponse unique) ; `compare` et les rejeux refusent de mêler deux profils
- Manifeste : `c9233c107604dd49`, cœur `f650c78e05de4895`, SHA256SUMS `450f055f4a31a899`
- Commit : `edbc78d77517`
- Configuration `f6d0da0a` : generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`, ocr `google/gemini-3.1-flash-lite`
- Prompts : generation 8d6bcde1eb30, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 6984f819d42d
- Graine des plans : 12 ; juge : non (désactivé par défaut, `--judge` pour l'activer)
- Début : 2026-12-04T17:08:33+00:00 ; dépense 0.138 $ pour un budget de 0.80 $
- Cache des réponses : 136/451 appels de modèle rejoués (30%), coût produit 0.200 $ pour 0.138 $ dépensés
- Ingestion : texte lu `2eb088c123fa3f4a` (16 documents) ; `compare` refuse deux runs dont le texte lu diffère

## Résultats par strate

Livraison globale : 182/182 (100.0%, IC 95 % de Wilson 97.9%-100.0%). Les intervalles par strate ignorent la corrélation entre questions d'un même document : ils sont optimistes (docs/research/BENCHMARK_STRATEGY.md §4).

| Split | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| dev | 16 | 182/182 (100%, IC 98%-100%) | 12% | 90% |

| Langue | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| en | 5 | 56/56 (100%, IC 94%-100%) | 12% | 84% |
| fr | 11 | 126/126 (100%, IC 97%-100%) | 12% | 92% |

| Contamination | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| C0 | 6 | 56/56 (100%, IC 94%-100%) | 14% | 81% |
| C1 | 1 | 8/8 (100%, IC 68%-100%) | 0% | 75% |
| C2 | 5 | 50/50 (100%, IC 93%-100%) | 4% | 98% |
| C3 | 4 | 68/68 (100%, IC 95%-100%) | 18% | 95% |

| Genre | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| course | 6 | 56/56 (100%, IC 94%-100%) | 14% | 81% |
| essay | 1 | 20/20 (100%, IC 84%-100%) | 20% | 95% |
| guide | 3 | 32/32 (100%, IC 89%-100%) | 3% | 97% |
| history_book | 1 | 20/20 (100%, IC 84%-100%) | 25% | 95% |
| lecture_notes | 2 | 18/18 (100%, IC 82%-100%) | 6% | 100% |
| popular_science | 1 | 20/20 (100%, IC 84%-100%) | 10% | 90% |
| slides | 1 | 8/8 (100%, IC 68%-100%) | 0% | 75% |
| web_page | 1 | 8/8 (100%, IC 68%-100%) | 12% | 100% |

# Évaluation QuizTonic, suite `bench-v1:dev`

> **Juge non exécuté : il est désactivé par défaut (DESIGN C-30) et `--judge` l'active. Ce rapport ne mesure ni la clé exacte ni la fidélité des citations selon le juge.**

- Date : 2026-12-04
- Configuration : `f6d0da0a`
- Modèles : blind = `deepseek/deepseek-v4-flash-0731`, embeddings = `openai/text-embedding-3-small`, generation = `anthropic/claude-haiku-5.5`, judge = `google/gemini-4-hydrogen`, ocr = `google/gemini-3.1-flash-lite`, verification = `openai/gpt-oss-120b`
- Raisonnement : generation = défaut du modèle, verification = défaut du modèle, judge = défaut du modèle, blind = low, ocr = défaut du modèle
- Prompts : difficulty_rubric = `6984f819d42d`, generation = `8d6bcde1eb30`, judge = `03b91c2fe417`, verification = `d24dc2fa7f02`
- Juge : non exécuté (désactivé par défaut, `--judge` pour l'activer)

## Synthèse

| Indicateur | Valeur |
|---|---|
| Questions livrées / demandées | 182 / 182 |
| Taux de livraison (global) | 100.0 % |
| Citations valides (moyenne) | 100.0 % |
| Couverture (moyenne) | 89.6 % |
| Taux de rejet en première passe (moyenne) | 10.8 % |
| Tentatives / régénérations / remplacements | 207 / 25 / 0 |
| Latence p50 / p95 | 17.0 s / 47.7 s (appels rejoués à leur durée enregistrée) |
| Coût par question livrée | 0.0011 $ |
| Coût génération / juge / total (comme sans cache) | 0.2000 $ / 0.0000 $ / 0.2000 $ |
| Dépense réelle de ce run | 0.1379 $ |
| Appels de modèle rejoués depuis le cache | 136 / 451 (30.2 %) |

Cache des réponses (DESIGN C-30) : un appel rejoué reprend le coût, les tokens et la durée de l'appel enregistré. Les coûts et latences ci-dessus sont donc ceux du produit sans cache ; seule la dépense réelle baisse.

## Par document

| Document | Langue | Livrées | Tentatives | Rejets 1re passe | Citations valides | Couverture | Coût | Latence | Partiel | Erreur |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-revolution-francaise | fr | 10 / 10 | 11 | 1 | 100.0 % | 90.0 % | 0.0122 $ | 20.5 s | - | - |
| mini-en-plate-tectonics | en | 10 / 10 | 10 | 0 | 100.0 % | 90.0 % | 0.0093 $ | 28.0 s | - | - |
| mini-fr-photosynthese | fr | 8 / 8 | 8 | 0 | 100.0 % | 100.0 % | 0.0080 $ | 13.3 s | - | - |
| mini-en-vaccines | en | 8 / 8 | 9 | 1 | 100.0 % | 87.5 % | 0.0083 $ | 13.8 s | - | - |
| fiction-fr-archipel-kerstal | fr | 10 / 10 | 13 | 3 | 100.0 % | 70.0 % | 0.0118 $ | 23.6 s | - | - |
| fiction-en-halvren-tide-clock | en | 10 / 10 | 15 | 3 | 100.0 % | 50.0 % | 0.0095 $ | 20.3 s | - | - |
| long-fr-maspero-egyptologie | fr | 20 / 20 | 24 | 4 | 100.0 % | 95.0 % | 0.0232 $ | 37.8 s | - | - |
| long-fr-thiers-revolution | fr | 20 / 20 | 26 | 5 | 100.0 % | 95.0 % | 0.0255 $ | 77.6 s | - | - |
| long-en-ball-great-astronomers | en | 20 / 20 | 22 | 2 | 100.0 % | 90.0 % | 0.0218 $ | 32.3 s | - | - |
| hal-fr-magnetostatique | fr | 10 / 10 | 11 | 1 | 100.0 % | 100.0 % | 0.0133 $ | 15.7 s | - | - |
| hal-fr-pensee-economique | fr | 8 / 8 | 8 | 0 | 100.0 % | 100.0 % | 0.0060 $ | 12.0 s | - | - |
| mdn-fr-redirections | fr | 8 / 8 | 9 | 1 | 100.0 % | 100.0 % | 0.0083 $ | 16.3 s | - | - |
| zenodo-en-metadata-guide | en | 8 / 8 | 9 | 1 | 100.0 % | 100.0 % | 0.0070 $ | 13.6 s | - | - |
| halshs-fr-sociologie-recherche | fr | 8 / 8 | 8 | 0 | 100.0 % | 75.0 % | 0.0065 $ | 9.7 s | - | - |
| anssi-fr-cybersecurite-startups | fr | 12 / 12 | 12 | 0 | 100.0 % | 100.0 % | 0.0135 $ | 16.0 s | - | - |
| dinum-fr-guide-ia-agents | fr | 12 / 12 | 12 | 0 | 100.0 % | 91.7 % | 0.0158 $ | 17.8 s | - | - |

## Rejets par raison

| Raison | Total | mini-fr-revolution-francaise | mini-en-plate-tectonics | mini-fr-photosynthese | mini-en-vaccines | fiction-fr-archipel-kerstal | fiction-en-halvren-tide-clock | long-fr-maspero-egyptologie | long-fr-thiers-revolution | long-en-ball-great-astronomers | hal-fr-magnetostatique | hal-fr-pensee-economique | mdn-fr-redirections | zenodo-en-metadata-guide | halshs-fr-sociologie-recherche | anssi-fr-cybersecurite-startups | dinum-fr-guide-ia-agents |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| distractors_plausible | 10 | 1 | 0 | 0 | 1 | 1 | 0 | 1 | 4 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| duplicate | 4 | 0 | 0 | 0 | 0 | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| key_exact | 3 | 0 | 0 | 0 | 1 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| answer_unsupported | 2 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| citation_not_found | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 0 | 0 | 0 |
| difficulty_matches | 2 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| negated_stem | 2 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| options_invalid | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| self_contained | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| timeout | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## Rejet au premier passage par difficulté

| Difficulté | Slots initiaux | Rejetés | Taux |
|---|---|---|---|
| easy | 182 | 22 | 12.1 % |

## Rejets par motif et par difficulté

| Motif | easy | Total |
|---|---|---|
| answer_unsupported | 2 | 2 |
| citation_not_found | 2 | 2 |
| difficulty_matches | 2 | 2 |
| distractors_plausible | 10 | 10 |
| duplicate | 4 | 4 |
| key_exact | 3 | 3 |
| negated_stem | 2 | 2 |
| options_invalid | 1 | 1 |
| self_contained | 1 | 1 |
| timeout | 1 | 1 |

## Position de la bonne réponse (réponse unique)

| Position | Questions | Part |
|---|---|---|
| A | 34 | 18.7 % |
| B | 55 | 30.2 % |
| C | 48 | 26.4 % |
| D | 45 | 24.7 % |

Bonne réponse la plus longue : 73 / 182 (40.1 %), égalités comprises.

## Juge (calibré : clé exacte, fidélité)

Juge non exécuté : désactivé par défaut (DESIGN C-30), `--judge` pour l'activer.

## Coût par tâche (génération)

| Tâche | Coût |
|---|---|
| blind | 0.0120 $ |
| embeddings | 0.0042 $ |
| generation | 0.0936 $ |
| ocr | 0.0006 $ |
| verification | 0.0897 $ |

## Tokens par tâche

| Tâche | Entrée | Sortie | Appels | Coût |
|---|---|---|---|---|
| blind | 69966 | 20605 | 43 | 0.0120 $ |
| embeddings | 209183 | 0 | 403 | 0.0042 $ |
| generation | 880606 | 90468 | 207 | 0.0936 $ |
| ocr | 1863 | 97 | 1 | 0.0006 $ |
| verification | 442231 | 188476 | 200 | 0.0897 $ |
