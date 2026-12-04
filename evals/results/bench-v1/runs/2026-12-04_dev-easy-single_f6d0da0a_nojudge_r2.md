# Benchmark bench-v1 1.2.0 : niveau dev, profil easy-single

## Épinglage

- Profil de requête : `easy-single` (toutes les questions faciles, à réponse unique) ; `compare` et les rejeux refusent de mêler deux profils
- Manifeste : `c9233c107604dd49`, cœur `f650c78e05de4895`, SHA256SUMS `450f055f4a31a899`
- Commit : `edbc78d77517`
- Configuration `f6d0da0a` : generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`, ocr `google/gemini-3.1-flash-lite`
- Prompts : generation 8d6bcde1eb30, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 6984f819d42d
- Graine des plans : 12 ; juge : non (désactivé par défaut, `--judge` pour l'activer)
- Début : 2026-12-04T17:14:42+00:00 ; dépense 0.187 $ pour un budget de 0.80 $
- Cache des réponses : 0/455 appels de modèle rejoués (0%), coût produit 0.190 $ pour 0.187 $ dépensés
- Ingestion : texte lu `2eb088c123fa3f4a` (16 documents) ; `compare` refuse deux runs dont le texte lu diffère

## Résultats par strate

Livraison globale : 182/182 (100.0%, IC 95 % de Wilson 97.9%-100.0%). Les intervalles par strate ignorent la corrélation entre questions d'un même document : ils sont optimistes (docs/research/BENCHMARK_STRATEGY.md §4).

| Split | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| dev | 16 | 182/182 (100%, IC 98%-100%) | 16% | 91% |

| Langue | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| en | 5 | 56/56 (100%, IC 94%-100%) | 20% | 87% |
| fr | 11 | 126/126 (100%, IC 97%-100%) | 14% | 93% |

| Contamination | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| C0 | 6 | 56/56 (100%, IC 94%-100%) | 18% | 82% |
| C1 | 1 | 8/8 (100%, IC 68%-100%) | 12% | 88% |
| C2 | 5 | 50/50 (100%, IC 93%-100%) | 14% | 98% |
| C3 | 4 | 68/68 (100%, IC 95%-100%) | 16% | 98% |

| Genre | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| course | 6 | 56/56 (100%, IC 94%-100%) | 18% | 82% |
| essay | 1 | 20/20 (100%, IC 84%-100%) | 15% | 100% |
| guide | 3 | 32/32 (100%, IC 89%-100%) | 16% | 97% |
| history_book | 1 | 20/20 (100%, IC 84%-100%) | 10% | 95% |
| lecture_notes | 2 | 18/18 (100%, IC 82%-100%) | 11% | 100% |
| popular_science | 1 | 20/20 (100%, IC 84%-100%) | 20% | 95% |
| slides | 1 | 8/8 (100%, IC 68%-100%) | 12% | 88% |
| web_page | 1 | 8/8 (100%, IC 68%-100%) | 25% | 100% |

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
| Couverture (moyenne) | 91.2 % |
| Taux de rejet en première passe (moyenne) | 16.2 % |
| Tentatives / régénérations / remplacements | 212 / 30 / 0 |
| Latence p50 / p95 | 17.3 s / 43.7 s |
| Coût par question livrée | 0.0010 $ |
| Coût génération / juge / total (comme sans cache) | 0.1902 $ / 0.0000 $ / 0.1902 $ |
| Dépense réelle de ce run | 0.1868 $ |
| Appels de modèle rejoués depuis le cache | 0 / 455 (0.0 %) |

Cache des réponses (DESIGN C-30) : un appel rejoué reprend le coût, les tokens et la durée de l'appel enregistré. Les coûts et latences ci-dessus sont donc ceux du produit sans cache ; seule la dépense réelle baisse.

## Par document

| Document | Langue | Livrées | Tentatives | Rejets 1re passe | Citations valides | Couverture | Coût | Latence | Partiel | Erreur |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-revolution-francaise | fr | 10 / 10 | 13 | 3 | 100.0 % | 80.0 % | 0.0094 $ | 15.0 s | - | - |
| mini-en-plate-tectonics | en | 10 / 10 | 11 | 1 | 100.0 % | 90.0 % | 0.0073 $ | 15.5 s | - | - |
| mini-fr-photosynthese | fr | 8 / 8 | 8 | 0 | 100.0 % | 100.0 % | 0.0064 $ | 12.5 s | - | - |
| mini-en-vaccines | en | 8 / 8 | 9 | 1 | 100.0 % | 100.0 % | 0.0056 $ | 17.8 s | - | - |
| fiction-fr-archipel-kerstal | fr | 10 / 10 | 12 | 2 | 100.0 % | 70.0 % | 0.0091 $ | 29.9 s | - | - |
| fiction-en-halvren-tide-clock | en | 10 / 10 | 13 | 3 | 100.0 % | 50.0 % | 0.0086 $ | 15.7 s | - | - |
| long-fr-maspero-egyptologie | fr | 20 / 20 | 23 | 3 | 100.0 % | 100.0 % | 0.0207 $ | 80.2 s | - | - |
| long-fr-thiers-revolution | fr | 20 / 20 | 22 | 2 | 100.0 % | 95.0 % | 0.0240 $ | 31.5 s | - | - |
| long-en-ball-great-astronomers | en | 20 / 20 | 25 | 4 | 100.0 % | 95.0 % | 0.0256 $ | 31.3 s | - | - |
| hal-fr-magnetostatique | fr | 10 / 10 | 10 | 0 | 100.0 % | 100.0 % | 0.0124 $ | 11.3 s | - | - |
| hal-fr-pensee-economique | fr | 8 / 8 | 10 | 2 | 100.0 % | 100.0 % | 0.0066 $ | 13.2 s | - | - |
| mdn-fr-redirections | fr | 8 / 8 | 10 | 2 | 100.0 % | 100.0 % | 0.0073 $ | 16.7 s | - | - |
| zenodo-en-metadata-guide | en | 8 / 8 | 10 | 2 | 100.0 % | 100.0 % | 0.0087 $ | 26.7 s | - | - |
| halshs-fr-sociologie-recherche | fr | 8 / 8 | 9 | 1 | 100.0 % | 87.5 % | 0.0066 $ | 13.1 s | - | - |
| anssi-fr-cybersecurite-startups | fr | 12 / 12 | 13 | 1 | 100.0 % | 91.7 % | 0.0150 $ | 27.5 s | - | - |
| dinum-fr-guide-ia-agents | fr | 12 / 12 | 14 | 2 | 100.0 % | 100.0 % | 0.0171 $ | 30.2 s | - | - |

## Rejets par raison

| Raison | Total | mini-fr-revolution-francaise | mini-en-plate-tectonics | mini-fr-photosynthese | mini-en-vaccines | fiction-fr-archipel-kerstal | fiction-en-halvren-tide-clock | long-fr-maspero-egyptologie | long-fr-thiers-revolution | long-en-ball-great-astronomers | hal-fr-magnetostatique | hal-fr-pensee-economique | mdn-fr-redirections | zenodo-en-metadata-guide | halshs-fr-sociologie-recherche | anssi-fr-cybersecurite-startups | dinum-fr-guide-ia-agents |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| distractors_plausible | 14 | 1 | 1 | 0 | 1 | 0 | 0 | 0 | 1 | 3 | 0 | 1 | 0 | 2 | 1 | 1 | 2 |
| duplicate | 5 | 0 | 0 | 0 | 0 | 2 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| citation_not_found | 4 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 |
| key_exact | 4 | 0 | 0 | 0 | 1 | 0 | 0 | 2 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| difficulty_matches | 2 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| answer_unsupported | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| self_contained | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| timeout | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## Rejet au premier passage par difficulté

| Difficulté | Slots initiaux | Rejetés | Taux |
|---|---|---|---|
| easy | 182 | 29 | 15.9 % |

## Rejets par motif et par difficulté

| Motif | easy | Total |
|---|---|---|
| answer_unsupported | 1 | 1 |
| citation_not_found | 4 | 4 |
| difficulty_matches | 2 | 2 |
| distractors_plausible | 14 | 14 |
| duplicate | 5 | 5 |
| key_exact | 4 | 4 |
| self_contained | 1 | 1 |
| timeout | 1 | 1 |

## Position de la bonne réponse (réponse unique)

| Position | Questions | Part |
|---|---|---|
| A | 31 | 17.0 % |
| B | 72 | 39.6 % |
| C | 36 | 19.8 % |
| D | 43 | 23.6 % |

Bonne réponse la plus longue : 70 / 182 (38.5 %), égalités comprises.

## Juge (calibré : clé exacte, fidélité)

Juge non exécuté : désactivé par défaut (DESIGN C-30), `--judge` pour l'activer.

## Coût par tâche (génération)

| Tâche | Coût |
|---|---|
| blind | 0.0099 $ |
| embeddings | 0.0042 $ |
| generation | 0.0889 $ |
| ocr | 0.0006 $ |
| verification | 0.0866 $ |

## Tokens par tâche

| Tâche | Entrée | Sortie | Appels | Coût |
|---|---|---|---|---|
| blind | 57914 | 16615 | 35 | 0.0099 $ |
| embeddings | 210406 | 0 | 411 | 0.0042 $ |
| generation | 906320 | 98654 | 212 | 0.0889 $ |
| ocr | 1863 | 97 | 1 | 0.0006 $ |
| verification | 468677 | 197929 | 207 | 0.0866 $ |
