# Benchmark bench-v1 1.2.0 : niveau dev

## Épinglage

- Profil de requête : `mixed` (options du manifeste telles quelles (difficultés et types mêlés)) ; `compare` et les rejeux refusent de mêler deux profils
- Manifeste : `c9233c107604dd49`, cœur `f650c78e05de4895`, SHA256SUMS `450f055f4a31a899`
- Commit : `098ed7bc6973` (modifications non commitées)
- Configuration `47c6db2c` : generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`, ocr `google/gemini-3.1-flash-lite`
- Prompts : generation da6d4e1a612c, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 64212bacd2cd
- Graine des plans : 12 ; juge : non (désactivé par défaut, `--judge` pour l'activer)
- Début : 2026-12-07T13:30:38+00:00 ; dépense 0.297 $ pour un budget de 0.70 $
- Cache des réponses : 112/457 appels de modèle rejoués (25%), coût produit 0.423 $ pour 0.297 $ dépensés
- Ingestion : texte lu `2eb088c123fa3f4a` (16 documents) ; `compare` refuse deux runs dont le texte lu diffère

## Résultats par strate

Livraison globale : 182/182 (100.0%, IC 95 % de Wilson 97.9%-100.0%). Les intervalles par strate ignorent la corrélation entre questions d'un même document : ils sont optimistes (docs/research/BENCHMARK_STRATEGY.md §4).

| Split | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| dev | 16 | 182/182 (100%, IC 98%-100%) | 17% | 93% |

| Langue | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| en | 5 | 56/56 (100%, IC 94%-100%) | 27% | 91% |
| fr | 11 | 126/126 (100%, IC 97%-100%) | 13% | 94% |

| Contamination | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| C0 | 6 | 56/56 (100%, IC 94%-100%) | 12% | 95% |
| C1 | 1 | 8/8 (100%, IC 68%-100%) | 12% | 88% |
| C2 | 5 | 50/50 (100%, IC 93%-100%) | 18% | 92% |
| C3 | 4 | 68/68 (100%, IC 95%-100%) | 21% | 93% |

| Genre | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| course | 6 | 56/56 (100%, IC 94%-100%) | 12% | 95% |
| essay | 1 | 20/20 (100%, IC 84%-100%) | 10% | 95% |
| guide | 3 | 32/32 (100%, IC 89%-100%) | 16% | 86% |
| history_book | 1 | 20/20 (100%, IC 84%-100%) | 10% | 100% |
| lecture_notes | 2 | 18/18 (100%, IC 82%-100%) | 22% | 100% |
| popular_science | 1 | 20/20 (100%, IC 84%-100%) | 35% | 90% |
| slides | 1 | 8/8 (100%, IC 68%-100%) | 12% | 88% |
| web_page | 1 | 8/8 (100%, IC 68%-100%) | 38% | 88% |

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
| Questions livrées / demandées | 182 / 182 |
| Taux de livraison (global) | 100.0 % |
| Citations valides (moyenne) | 100.0 % |
| Couverture (moyenne) | 93.0 % |
| Taux de rejet en première passe (moyenne) | 17.6 % |
| Tentatives / régénérations / remplacements | 221 / 38 / 1 |
| Latence p50 / p95 | 44.4 s / 96.5 s (appels rejoués à leur durée enregistrée) |
| Coût par question livrée | 0.0023 $ |
| Coût génération / juge / total (comme sans cache) | 0.4231 $ / 0.0000 $ / 0.4231 $ |
| Dépense réelle de ce run | 0.2967 $ |
| Appels de modèle rejoués depuis le cache | 112 / 457 (24.5 %) |

Cache des réponses (DESIGN C-30) : un appel rejoué reprend le coût, les tokens et la durée de l'appel enregistré. Les coûts et latences ci-dessus sont donc ceux du produit sans cache ; seule la dépense réelle baisse.

## Par document

| Document | Langue | Livrées | Tentatives | Rejets 1re passe | Citations valides | Couverture | Coût | Latence | Partiel | Erreur |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-revolution-francaise | fr | 10 / 10 | 11 | 1 | 100.0 % | 90.0 % | 0.0205 $ | 44.3 s | - | - |
| mini-en-plate-tectonics | en | 10 / 10 | 12 | 1 | 100.0 % | 90.0 % | 0.0242 $ | 58.5 s | - | - |
| mini-fr-photosynthese | fr | 8 / 8 | 9 | 1 | 100.0 % | 100.0 % | 0.0156 $ | 44.5 s | - | - |
| mini-en-vaccines | en | 8 / 8 | 9 | 1 | 100.0 % | 100.0 % | 0.0132 $ | 41.3 s | - | - |
| fiction-fr-archipel-kerstal | fr | 10 / 10 | 10 | 0 | 100.0 % | 90.0 % | 0.0176 $ | 32.0 s | - | - |
| fiction-en-halvren-tide-clock | en | 10 / 10 | 13 | 3 | 100.0 % | 100.0 % | 0.0231 $ | 48.1 s | - | - |
| long-fr-maspero-egyptologie | fr | 20 / 20 | 22 | 2 | 100.0 % | 95.0 % | 0.0433 $ | 58.8 s | - | - |
| long-fr-thiers-revolution | fr | 20 / 20 | 22 | 2 | 100.0 % | 100.0 % | 0.0467 $ | 48.4 s | - | - |
| long-en-ball-great-astronomers | en | 20 / 20 | 29 | 7 | 100.0 % | 90.0 % | 0.0595 $ | 97.5 s | - | - |
| hal-fr-magnetostatique | fr | 10 / 10 | 11 | 1 | 100.0 % | 100.0 % | 0.0254 $ | 51.8 s | - | - |
| hal-fr-pensee-economique | fr | 8 / 8 | 11 | 3 | 100.0 % | 100.0 % | 0.0219 $ | 42.2 s | - | - |
| mdn-fr-redirections | fr | 8 / 8 | 15 | 3 | 100.0 % | 87.5 % | 0.0295 $ | 96.2 s | - | - |
| zenodo-en-metadata-guide | en | 8 / 8 | 11 | 3 | 100.0 % | 75.0 % | 0.0152 $ | 28.6 s | - | - |
| halshs-fr-sociologie-recherche | fr | 8 / 8 | 9 | 1 | 100.0 % | 87.5 % | 0.0162 $ | 20.4 s | - | - |
| anssi-fr-cybersecurite-startups | fr | 12 / 12 | 14 | 1 | 100.0 % | 100.0 % | 0.0257 $ | 33.9 s | - | - |
| dinum-fr-guide-ia-agents | fr | 12 / 12 | 13 | 1 | 100.0 % | 83.3 % | 0.0255 $ | 28.1 s | - | - |

## Rejets par raison

| Raison | Total | mini-fr-revolution-francaise | mini-en-plate-tectonics | mini-fr-photosynthese | mini-en-vaccines | fiction-fr-archipel-kerstal | fiction-en-halvren-tide-clock | long-fr-maspero-egyptologie | long-fr-thiers-revolution | long-en-ball-great-astronomers | hal-fr-magnetostatique | hal-fr-pensee-economique | mdn-fr-redirections | zenodo-en-metadata-guide | halshs-fr-sociologie-recherche | anssi-fr-cybersecurite-startups | dinum-fr-guide-ia-agents |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| difficulty_matches | 17 | 0 | 2 | 0 | 0 | 0 | 2 | 1 | 1 | 2 | 1 | 1 | 5 | 0 | 1 | 0 | 1 |
| distractors_plausible | 9 | 1 | 1 | 1 | 1 | 0 | 0 | 1 | 0 | 3 | 0 | 0 | 0 | 1 | 0 | 0 | 0 |
| key_exact | 4 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| citation_not_found | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| hard_one_passage | 3 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 0 | 0 | 0 |
| blind_defensible | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| key_invalid | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 0 |
| options_invalid | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 1 | 0 |
| timeout | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## Rejet au premier passage par difficulté

| Difficulté | Slots initiaux | Rejetés | Taux |
|---|---|---|---|
| easy | 52 | 9 | 17.3 % |
| medium | 89 | 6 | 6.7 % |
| hard | 41 | 16 | 39.0 % |

## Rejets par motif et par difficulté

| Motif | easy | medium | hard | Total |
|---|---|---|---|---|
| blind_defensible | 1 | 1 | 0 | 2 |
| citation_not_found | 0 | 2 | 1 | 3 |
| difficulty_matches | 3 | 2 | 12 | 17 |
| distractors_plausible | 3 | 1 | 5 | 9 |
| hard_one_passage | 0 | 0 | 3 | 3 |
| key_exact | 1 | 1 | 2 | 4 |
| key_invalid | 1 | 1 | 0 | 2 |
| options_invalid | 0 | 1 | 1 | 2 |
| timeout | 1 | 0 | 0 | 1 |

## Ancrage des bonnes réponses par difficulté

Une question est ancrée quand au moins la moitié des mots porteurs de sa bonne réponse figurent dans une de ses citations ; entièrement ancrée quand tous y figurent. Une question facile devrait l'être : elle reprend une phrase citée. Une question moyenne reformule, et l'est moins (QUALITY_PHASE §2.3).

| Difficulté | Questions | Ancrées | Entièrement ancrées |
|---|---|---|---|
| easy | 52 | 47 (90.4 %) | 38 (73.1 %) |
| medium | 89 | 36 (40.4 %) | 6 (6.7 %) |
| hard | 41 | 10 (24.4 %) | 1 (2.4 %) |

## Indicateurs de niveau (gratuits)

Une question moyenne s'établit avec un passage (son voisin qui le chevauche compte avec lui) ; une difficile en combine au moins deux distincts. « Reformulée » : l'énoncé et la bonne réponse ne copient pas plus de 4 mots qui se suivent dans les citations, noms et nombres à part (l'une des quatre voies d'une question moyenne). Les passages ne sont comptés que pour les runs qui les enregistrent (docs/research/DIFFICULTY_LEVELS.md).

| Difficulté | Questions | Un passage | Deux passages distincts ou plus | Reformulées |
|---|---|---|---|---|
| easy | 52 | 48 (92.3 %) | 4 (7.7 %) | 15 (28.8 %) |
| medium | 89 | 83 (93.3 %) | 6 (6.7 %) | 67 (75.3 %) |
| hard | 41 | 0 (0.0 %) | 41 (100.0 %) | 29 (70.7 %) |

## Position de la bonne réponse (réponse unique)

| Position | Questions | Part |
|---|---|---|
| A | 17 | 12.9 % |
| B | 55 | 41.7 % |
| C | 40 | 30.3 % |
| D | 20 | 15.2 % |

Bonne réponse la plus longue : 51 / 132 (38.6 %), égalités comprises.

## Juge (calibré : clé exacte, fidélité)

Juge non exécuté : désactivé par défaut (DESIGN C-30), `--judge` pour l'activer.

## Coût par tâche (génération)

| Tâche | Coût |
|---|---|
| blind | 0.0096 $ |
| embeddings | 0.0045 $ |
| generation | 0.2827 $ |
| ocr | 0.0006 $ |
| verification | 0.1257 $ |

## Tokens par tâche

| Tâche | Entrée | Sortie | Appels | Coût |
|---|---|---|---|---|
| blind | 43383 | 18321 | 24 | 0.0096 $ |
| embeddings | 227335 | 0 | 410 | 0.0045 $ |
| generation | 1216154 | 443175 | 221 | 0.2827 $ |
| ocr | 1863 | 97 | 1 | 0.0006 $ |
| verification | 528002 | 248354 | 211 | 0.1257 $ |
