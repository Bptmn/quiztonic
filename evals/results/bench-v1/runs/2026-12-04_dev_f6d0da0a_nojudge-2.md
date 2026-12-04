# Benchmark bench-v1 1.2.0 : niveau dev

## Épinglage

- Manifeste : `c9233c107604dd49`, cœur `f650c78e05de4895`, SHA256SUMS `450f055f4a31a899`
- Commit : `8f8385878a9f`
- Configuration `f6d0da0a` : generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`, ocr `google/gemini-3.1-flash-lite`
- Prompts : generation 8d6bcde1eb30, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 6984f819d42d
- Graine des plans : 12 ; juge : non (désactivé par défaut, `--judge` pour l'activer)
- Début : 2026-12-04T12:40:28+00:00 ; dépense 0.360 $ pour un budget de 0.39 $
- Cache des réponses : non utilisé (`--no-cache`), chaque appel a été payé
- Ingestion : texte lu `2eb088c123fa3f4a` (16 documents) ; `compare` refuse deux runs dont le texte lu diffère

## Résultats par strate

Livraison globale : 182/182 (100.0%, IC 95 % de Wilson 97.9%-100.0%). Les intervalles par strate ignorent la corrélation entre questions d'un même document : ils sont optimistes (docs/research/BENCHMARK_STRATEGY.md §4).

| Split | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| dev | 16 | 182/182 (100%, IC 98%-100%) | 20% | 93% |

| Langue | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| en | 5 | 56/56 (100%, IC 94%-100%) | 18% | 94% |
| fr | 11 | 126/126 (100%, IC 97%-100%) | 21% | 92% |

| Contamination | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| C0 | 6 | 56/56 (100%, IC 94%-100%) | 18% | 91% |
| C1 | 1 | 8/8 (100%, IC 68%-100%) | 25% | 88% |
| C2 | 5 | 50/50 (100%, IC 93%-100%) | 16% | 94% |
| C3 | 4 | 68/68 (100%, IC 95%-100%) | 25% | 96% |

| Genre | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| course | 6 | 56/56 (100%, IC 94%-100%) | 18% | 91% |
| essay | 1 | 20/20 (100%, IC 84%-100%) | 25% | 95% |
| guide | 3 | 32/32 (100%, IC 89%-100%) | 16% | 96% |
| history_book | 1 | 20/20 (100%, IC 84%-100%) | 25% | 100% |
| lecture_notes | 2 | 18/18 (100%, IC 82%-100%) | 17% | 90% |
| popular_science | 1 | 20/20 (100%, IC 84%-100%) | 25% | 100% |
| slides | 1 | 8/8 (100%, IC 68%-100%) | 25% | 88% |
| web_page | 1 | 8/8 (100%, IC 68%-100%) | 25% | 88% |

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
| Citations valides (moyenne) | 93.8 % |
| Couverture (moyenne) | 92.8 % |
| Taux de rejet en première passe (moyenne) | 19.6 % |
| Tentatives / régénérations / remplacements | 230 / 45 / 3 |
| Latence p50 / p95 | 49.4 s / 106.2 s |
| Coût par question livrée | 0.0020 $ |
| Coût génération / juge / total | 0.3599 $ / 0.0000 $ / 0.3599 $ |
| Cache des réponses | non utilisé : chaque appel a été payé |

## Par document

| Document | Langue | Livrées | Tentatives | Rejets 1re passe | Citations valides | Couverture | Coût | Latence | Partiel | Erreur |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-revolution-francaise | fr | 10 / 10 | 12 | 2 | 100.0 % | 90.0 % | 0.0202 $ | 39.4 s | - | - |
| mini-en-plate-tectonics | en | 10 / 10 | 11 | 1 | 100.0 % | 90.0 % | 0.0191 $ | 32.0 s | - | - |
| mini-fr-photosynthese | fr | 8 / 8 | 12 | 2 | 100.0 % | 87.5 % | 0.0186 $ | 74.8 s | - | - |
| mini-en-vaccines | en | 8 / 8 | 9 | 1 | 100.0 % | 100.0 % | 0.0118 $ | 31.4 s | - | - |
| fiction-fr-archipel-kerstal | fr | 10 / 10 | 12 | 2 | 100.0 % | 90.0 % | 0.0160 $ | 36.6 s | - | - |
| fiction-en-halvren-tide-clock | en | 10 / 10 | 12 | 2 | 100.0 % | 90.0 % | 0.0176 $ | 48.4 s | - | - |
| long-fr-maspero-egyptologie | fr | 20 / 20 | 25 | 5 | 100.0 % | 95.0 % | 0.0416 $ | 51.4 s | - | - |
| long-fr-thiers-revolution | fr | 20 / 20 | 26 | 5 | 100.0 % | 100.0 % | 0.0440 $ | 50.4 s | - | - |
| long-en-ball-great-astronomers | en | 20 / 20 | 26 | 5 | 100.0 % | 100.0 % | 0.0415 $ | 73.8 s | - | - |
| hal-fr-magnetostatique | fr | 10 / 10 | 11 | 1 | 100.0 % | 80.0 % | 0.0163 $ | 72.8 s | - | - |
| hal-fr-pensee-economique | fr | 8 / 8 | 10 | 2 | 100.0 % | 100.0 % | 0.0154 $ | 55.3 s | - | - |
| mdn-fr-redirections | fr | 8 / 8 | 15 | 2 | 100.0 % | 87.5 % | 0.0245 $ | 112.9 s | - | - |
| zenodo-en-metadata-guide | en | 8 / 8 | 9 | 1 | 100.0 % | 87.5 % | 0.0133 $ | 39.3 s | - | - |
| halshs-fr-sociologie-recherche | fr | 8 / 8 | 12 | 2 | 100.0 % | 87.5 % | 0.0185 $ | 103.9 s | - | - |
| anssi-fr-cybersecurite-startups | fr | 12 / 12 | 14 | 2 | 100.0 % | 100.0 % | 0.0210 $ | 44.7 s | - | - |
| dinum-fr-guide-ia-agents | fr | 12 / 12 | 14 | 2 | 0.0 % | 100.0 % | 0.0204 $ | 22.6 s | - | - |

## Rejets par raison

| Raison | Total | mini-fr-revolution-francaise | mini-en-plate-tectonics | mini-fr-photosynthese | mini-en-vaccines | fiction-fr-archipel-kerstal | fiction-en-halvren-tide-clock | long-fr-maspero-egyptologie | long-fr-thiers-revolution | long-en-ball-great-astronomers | hal-fr-magnetostatique | hal-fr-pensee-economique | mdn-fr-redirections | zenodo-en-metadata-guide | halshs-fr-sociologie-recherche | anssi-fr-cybersecurite-startups | dinum-fr-guide-ia-agents |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| difficulty_matches | 22 | 1 | 1 | 4 | 1 | 0 | 1 | 1 | 1 | 1 | 0 | 2 | 5 | 1 | 3 | 0 | 0 |
| distractors_plausible | 13 | 1 | 0 | 0 | 0 | 1 | 1 | 2 | 2 | 2 | 0 | 1 | 2 | 0 | 0 | 1 | 0 |
| key_exact | 8 | 1 | 0 | 0 | 0 | 1 | 0 | 2 | 1 | 0 | 0 | 1 | 2 | 0 | 0 | 0 | 0 |
| options_invalid | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| citation_not_found | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| timeout | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 0 | 0 |
| blind_defensible | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| faithfulness | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| key_invalid | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| verifier_output_invalid | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## Rejet au premier passage par difficulté

| Difficulté | Slots initiaux | Rejetés | Taux |
|---|---|---|---|
| easy | 52 | 6 | 11.5 % |
| medium | 89 | 19 | 21.3 % |
| hard | 41 | 12 | 29.3 % |

## Rejets par motif et par difficulté

| Motif | easy | medium | hard | Total |
|---|---|---|---|---|
| blind_defensible | 0 | 1 | 0 | 1 |
| citation_not_found | 0 | 2 | 0 | 2 |
| difficulty_matches | 0 | 4 | 18 | 22 |
| distractors_plausible | 4 | 8 | 1 | 13 |
| faithfulness | 0 | 0 | 1 | 1 |
| key_exact | 2 | 3 | 3 | 8 |
| key_invalid | 0 | 1 | 0 | 1 |
| options_invalid | 0 | 3 | 0 | 3 |
| timeout | 0 | 1 | 1 | 2 |
| verifier_output_invalid | 0 | 1 | 0 | 1 |

## Position de la bonne réponse (réponse unique)

| Position | Questions | Part |
|---|---|---|
| A | 22 | 16.7 % |
| B | 58 | 43.9 % |
| C | 26 | 19.7 % |
| D | 26 | 19.7 % |

Bonne réponse la plus longue : 57 / 132 (43.2 %), égalités comprises.

## Juge (calibré : clé exacte, fidélité)

Juge non exécuté : désactivé par défaut (DESIGN C-30), `--judge` pour l'activer.

## Coût par tâche (génération)

| Tâche | Coût |
|---|---|
| blind | 0.0155 $ |
| embeddings | 0.0045 $ |
| generation | 0.2270 $ |
| ocr | 0.0006 $ |
| verification | 0.1122 $ |

## Tokens par tâche

| Tâche | Entrée | Sortie | Appels | Coût |
|---|---|---|---|---|
| blind | 74343 | 34628 | 41 | 0.0155 $ |
| embeddings | 227241 | 0 | 423 | 0.0045 $ |
| generation | 1078798 | 336788 | 230 | 0.2270 $ |
| ocr | 1863 | 97 | 1 | 0.0006 $ |
| verification | 543294 | 246238 | 222 | 0.1122 $ |
