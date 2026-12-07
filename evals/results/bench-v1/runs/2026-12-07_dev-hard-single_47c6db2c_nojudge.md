# Benchmark bench-v1 1.2.0 : niveau dev, profil hard-single

## Épinglage

- Profil de requête : `hard-single` (toutes les questions difficiles, à réponse unique) ; `compare` et les rejeux refusent de mêler deux profils
- Manifeste : `c9233c107604dd49`, cœur `f650c78e05de4895`, SHA256SUMS `450f055f4a31a899`
- Commit : `098ed7bc6973`
- Configuration `47c6db2c` : generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`, ocr `google/gemini-3.1-flash-lite`
- Prompts : generation da6d4e1a612c, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 64212bacd2cd
- Graine des plans : 12 ; juge : non (désactivé par défaut, `--judge` pour l'activer)
- Début : 2026-12-07T13:07:49+00:00 ; dépense 0.652 $ pour un budget de 0.75 $
- Cache des réponses : 1/538 appels de modèle rejoués (0%), coût produit 0.656 $ pour 0.652 $ dépensés
- Ingestion : texte lu `2eb088c123fa3f4a` (16 documents) ; `compare` refuse deux runs dont le texte lu diffère

## Résultats par strate

Livraison globale : 179/182 (98.4%, IC 95 % de Wilson 95.3%-99.4%). Les intervalles par strate ignorent la corrélation entre questions d'un même document : ils sont optimistes (docs/research/BENCHMARK_STRATEGY.md §4).

| Split | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| dev | 16 | 179/182 (98%, IC 95%-99%) | 32% | 90% |

| Langue | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| en | 5 | 56/56 (100%, IC 94%-100%) | 29% | 88% |
| fr | 11 | 123/126 (98%, IC 93%-99%) | 34% | 91% |

| Contamination | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| C0 | 6 | 56/56 (100%, IC 94%-100%) | 36% | 83% |
| C1 | 1 | 8/8 (100%, IC 68%-100%) | 0% | 100% |
| C2 | 5 | 49/50 (98%, IC 90%-100%) | 26% | 98% |
| C3 | 4 | 66/68 (97%, IC 90%-99%) | 38% | 88% |

| Genre | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| course | 6 | 56/56 (100%, IC 94%-100%) | 36% | 83% |
| essay | 1 | 20/20 (100%, IC 84%-100%) | 40% | 100% |
| guide | 3 | 32/32 (100%, IC 89%-100%) | 19% | 100% |
| history_book | 1 | 19/20 (95%, IC 76%-99%) | 40% | 95% |
| lecture_notes | 2 | 17/18 (94%, IC 74%-99%) | 39% | 94% |
| popular_science | 1 | 20/20 (100%, IC 84%-100%) | 25% | 100% |
| slides | 1 | 8/8 (100%, IC 68%-100%) | 0% | 100% |
| web_page | 1 | 7/8 (88%, IC 53%-98%) | 62% | 57% |

# Évaluation QuizTonic, suite `bench-v1:dev`

> **Juge non exécuté : il est désactivé par défaut (DESIGN C-30) et `--judge` l'active. Ce rapport ne mesure ni la clé exacte ni la fidélité des citations selon le juge.**

- Date : 2026-12-07
- Configuration : `47c6db2c`
- Modèles : blind = `deepseek/deepseek-v4-flash-0731`, embeddings = `openai/text-embedding-3-small`, generation = `anthropic/claude-haiku-5.5`, judge = `google/gemini-4-hydrogen`, ocr = `google/gemini-3.1-flash-lite`, verification = `openai/gpt-oss-120b`
- Raisonnement : generation = défaut du modèle, verification = défaut du modèle, judge = défaut du modèle, blind = low, ocr = défaut du modèle
- Prompts : difficulty_rubric = `64212bacd2cd`, generation = `da6d4e1a612c`, judge = `03b91c2fe417`, verification = `d24dc2fa7f02`
- Juge : non exécuté (désactivé par défaut, `--judge` pour l'activer)

## Synthèse

| Indicateur | Valeur |
|---|---|
| Questions livrées / demandées | 179 / 182 |
| Taux de livraison (global) | 98.4 % |
| Citations valides (moyenne) | 100.0 % |
| Couverture (moyenne) | 89.9 % |
| Taux de rejet en première passe (moyenne) | 32.1 % |
| Tentatives / régénérations / remplacements | 260 / 76 / 2 |
| Latence p50 / p95 | 65.3 s / 101.9 s (appels rejoués à leur durée enregistrée) |
| Coût par question livrée | 0.0037 $ |
| Coût génération / juge / total (comme sans cache) | 0.6560 $ / 0.0000 $ / 0.6560 $ |
| Dépense réelle de ce run | 0.6520 $ |
| Appels de modèle rejoués depuis le cache | 1 / 538 (0.2 %) |

Cache des réponses (DESIGN C-30) : un appel rejoué reprend le coût, les tokens et la durée de l'appel enregistré. Les coûts et latences ci-dessus sont donc ceux du produit sans cache ; seule la dépense réelle baisse.

## Par document

| Document | Langue | Livrées | Tentatives | Rejets 1re passe | Citations valides | Couverture | Coût | Latence | Partiel | Erreur |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-revolution-francaise | fr | 10 / 10 | 15 | 4 | 100.0 % | 100.0 % | 0.0407 $ | 67.0 s | - | - |
| mini-en-plate-tectonics | en | 10 / 10 | 14 | 3 | 100.0 % | 90.0 % | 0.0340 $ | 58.4 s | - | - |
| mini-fr-photosynthese | fr | 8 / 8 | 11 | 3 | 100.0 % | 100.0 % | 0.0244 $ | 97.8 s | - | - |
| mini-en-vaccines | en | 8 / 8 | 10 | 2 | 100.0 % | 87.5 % | 0.0209 $ | 41.3 s | - | - |
| fiction-fr-archipel-kerstal | fr | 10 / 10 | 16 | 4 | 100.0 % | 60.0 % | 0.0403 $ | 63.6 s | - | - |
| fiction-en-halvren-tide-clock | en | 10 / 10 | 16 | 4 | 100.0 % | 60.0 % | 0.0318 $ | 88.9 s | - | - |
| long-fr-maspero-egyptologie | fr | 20 / 20 | 29 | 8 | 100.0 % | 100.0 % | 0.0824 $ | 100.3 s | - | - |
| long-fr-thiers-revolution | fr | 19 / 20 | 30 | 8 | 100.0 % | 94.7 % | 0.0878 $ | 107.0 s | deadline_exceeded | - |
| long-en-ball-great-astronomers | en | 20 / 20 | 26 | 5 | 100.0 % | 100.0 % | 0.0680 $ | 92.8 s | - | - |
| hal-fr-magnetostatique | fr | 9 / 10 | 20 | 5 | 100.0 % | 88.9 % | 0.0542 $ | 74.6 s | budget_exhausted | - |
| hal-fr-pensee-economique | fr | 8 / 8 | 10 | 2 | 100.0 % | 100.0 % | 0.0262 $ | 42.2 s | - | - |
| mdn-fr-redirections | fr | 7 / 8 | 16 | 5 | 100.0 % | 57.1 % | 0.0326 $ | 52.0 s | budget_exhausted | - |
| zenodo-en-metadata-guide | en | 8 / 8 | 10 | 2 | 100.0 % | 100.0 % | 0.0199 $ | 32.1 s | - | - |
| halshs-fr-sociologie-recherche | fr | 8 / 8 | 8 | 0 | 100.0 % | 100.0 % | 0.0174 $ | 22.4 s | - | - |
| anssi-fr-cybersecurite-startups | fr | 12 / 12 | 14 | 2 | 100.0 % | 100.0 % | 0.0374 $ | 60.3 s | - | - |
| dinum-fr-guide-ia-agents | fr | 12 / 12 | 15 | 2 | 100.0 % | 100.0 % | 0.0380 $ | 94.6 s | - | - |

## Rejets par raison

| Raison | Total | mini-fr-revolution-francaise | mini-en-plate-tectonics | mini-fr-photosynthese | mini-en-vaccines | fiction-fr-archipel-kerstal | fiction-en-halvren-tide-clock | long-fr-maspero-egyptologie | long-fr-thiers-revolution | long-en-ball-great-astronomers | hal-fr-magnetostatique | hal-fr-pensee-economique | mdn-fr-redirections | zenodo-en-metadata-guide | halshs-fr-sociologie-recherche | anssi-fr-cybersecurite-startups | dinum-fr-guide-ia-agents |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| difficulty_matches | 43 | 3 | 4 | 1 | 1 | 1 | 4 | 5 | 6 | 4 | 8 | 1 | 4 | 0 | 0 | 0 | 1 |
| hard_one_passage | 14 | 0 | 0 | 0 | 0 | 0 | 1 | 3 | 1 | 0 | 2 | 1 | 3 | 2 | 0 | 0 | 1 |
| distractors_plausible | 13 | 2 | 1 | 1 | 1 | 2 | 0 | 1 | 3 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| key_exact | 11 | 2 | 1 | 0 | 0 | 1 | 1 | 2 | 1 | 0 | 2 | 1 | 0 | 0 | 0 | 0 | 0 |
| citation_not_found | 3 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 |
| options_invalid | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 1 | 0 | 0 | 1 | 0 |
| timeout | 2 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| duplicate | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## Rejet au premier passage par difficulté

| Difficulté | Slots initiaux | Rejetés | Taux |
|---|---|---|---|
| hard | 182 | 59 | 32.4 % |

## Rejets par motif et par difficulté

| Motif | hard | Total |
|---|---|---|
| citation_not_found | 3 | 3 |
| difficulty_matches | 43 | 43 |
| distractors_plausible | 13 | 13 |
| duplicate | 1 | 1 |
| hard_one_passage | 14 | 14 |
| key_exact | 11 | 11 |
| options_invalid | 3 | 3 |
| timeout | 2 | 2 |

## Ancrage des bonnes réponses par difficulté

Une question est ancrée quand au moins la moitié des mots porteurs de sa bonne réponse figurent dans une de ses citations ; entièrement ancrée quand tous y figurent. Une question facile devrait l'être : elle reprend une phrase citée. Une question moyenne reformule, et l'est moins (QUALITY_PHASE §2.3).

| Difficulté | Questions | Ancrées | Entièrement ancrées |
|---|---|---|---|
| hard | 179 | 71 (39.7 %) | 14 (7.8 %) |

## Indicateurs de niveau (gratuits)

Une question moyenne s'établit avec un passage (son voisin qui le chevauche compte avec lui) ; une difficile en combine au moins deux distincts. « Reformulée » : l'énoncé et la bonne réponse ne copient pas plus de 4 mots qui se suivent dans les citations, noms et nombres à part (l'une des quatre voies d'une question moyenne). Les passages ne sont comptés que pour les runs qui les enregistrent (docs/research/DIFFICULTY_LEVELS.md).

| Difficulté | Questions | Un passage | Deux passages distincts ou plus | Reformulées |
|---|---|---|---|---|
| hard | 179 | 0 (0.0 %) | 179 (100.0 %) | 130 (72.6 %) |

## Position de la bonne réponse (réponse unique)

| Position | Questions | Part |
|---|---|---|
| A | 30 | 16.8 % |
| B | 60 | 33.5 % |
| C | 51 | 28.5 % |
| D | 38 | 21.2 % |

Bonne réponse la plus longue : 88 / 179 (49.2 %), égalités comprises.

## Juge (calibré : clé exacte, fidélité)

Juge non exécuté : désactivé par défaut (DESIGN C-30), `--judge` pour l'activer.

## Coût par tâche (génération)

| Tâche | Coût |
|---|---|
| blind | 0.0188 $ |
| embeddings | 0.0050 $ |
| generation | 0.4778 $ |
| ocr | 0.0006 $ |
| verification | 0.1538 $ |

## Tokens par tâche

| Tâche | Entrée | Sortie | Appels | Coût |
|---|---|---|---|---|
| blind | 70271 | 40640 | 37 | 0.0188 $ |
| embeddings | 249685 | 0 | 437 | 0.0050 $ |
| generation | 1689993 | 761811 | 260 | 0.4778 $ |
| ocr | 1863 | 97 | 1 | 0.0006 $ |
| verification | 629725 | 310321 | 240 | 0.1538 $ |
