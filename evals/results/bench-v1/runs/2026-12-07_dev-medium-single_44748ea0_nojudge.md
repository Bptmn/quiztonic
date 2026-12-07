# Benchmark bench-v1 1.2.0 : niveau dev, profil medium-single

## Épinglage

- Profil de requête : `medium-single` (toutes les questions moyennes, à réponse unique) ; `compare` et les rejeux refusent de mêler deux profils
- Manifeste : `c9233c107604dd49`, cœur `f650c78e05de4895`, SHA256SUMS `450f055f4a31a899`
- Commit : `e23357f5bde2` (modifications non commitées)
- Configuration `44748ea0` : generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`, ocr `google/gemini-3.1-flash-lite`
- Prompts : generation e0316dd957a7, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 64212bacd2cd
- Graine des plans : 12 ; juge : non (désactivé par défaut, `--judge` pour l'activer)
- Début : 2026-12-07T12:10:40+00:00 ; dépense 0.320 $ pour un budget de 0.70 $
- Cache des réponses : 65/498 appels de modèle rejoués (13%), coût produit 0.377 $ pour 0.320 $ dépensés
- Ingestion : texte lu `2eb088c123fa3f4a` (16 documents) ; `compare` refuse deux runs dont le texte lu diffère

## Résultats par strate

Livraison globale : 182/182 (100.0%, IC 95 % de Wilson 97.9%-100.0%). Les intervalles par strate ignorent la corrélation entre questions d'un même document : ils sont optimistes (docs/research/BENCHMARK_STRATEGY.md §4).

| Split | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| dev | 16 | 182/182 (100%, IC 98%-100%) | 18% | 89% |

| Langue | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| en | 5 | 56/56 (100%, IC 94%-100%) | 20% | 80% |
| fr | 11 | 126/126 (100%, IC 97%-100%) | 17% | 93% |

| Contamination | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| C0 | 6 | 56/56 (100%, IC 94%-100%) | 12% | 79% |
| C1 | 1 | 8/8 (100%, IC 68%-100%) | 25% | 100% |
| C2 | 5 | 50/50 (100%, IC 93%-100%) | 22% | 96% |
| C3 | 4 | 68/68 (100%, IC 95%-100%) | 19% | 94% |

| Genre | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| course | 6 | 56/56 (100%, IC 94%-100%) | 12% | 79% |
| essay | 1 | 20/20 (100%, IC 84%-100%) | 10% | 95% |
| guide | 3 | 32/32 (100%, IC 89%-100%) | 16% | 93% |
| history_book | 1 | 20/20 (100%, IC 84%-100%) | 15% | 90% |
| lecture_notes | 2 | 18/18 (100%, IC 82%-100%) | 33% | 100% |
| popular_science | 1 | 20/20 (100%, IC 84%-100%) | 30% | 90% |
| slides | 1 | 8/8 (100%, IC 68%-100%) | 25% | 100% |
| web_page | 1 | 8/8 (100%, IC 68%-100%) | 25% | 100% |

# Évaluation QuizTonic, suite `bench-v1:dev`

> **Juge non exécuté : il est désactivé par défaut (DESIGN C-30) et `--judge` l'active. Ce rapport ne mesure ni la clé exacte ni la fidélité des citations selon le juge.**

- Date : 2026-12-07
- Configuration : `44748ea0`
- Modèles : blind = `deepseek/deepseek-v4-flash-0731`, embeddings = `openai/text-embedding-3-small`, generation = `anthropic/claude-haiku-5.5`, judge = `google/gemini-4-hydrogen`, ocr = `google/gemini-3.1-flash-lite`, verification = `openai/gpt-oss-120b`
- Raisonnement : generation = défaut du modèle, verification = défaut du modèle, judge = défaut du modèle, blind = low, ocr = défaut du modèle
- Prompts : difficulty_rubric = `64212bacd2cd`, generation = `e0316dd957a7`, judge = `03b91c2fe417`, verification = `d24dc2fa7f02`
- Juge : non exécuté (désactivé par défaut, `--judge` pour l'activer)

## Synthèse

| Indicateur | Valeur |
|---|---|
| Questions livrées / demandées | 182 / 182 |
| Taux de livraison (global) | 100.0 % |
| Citations valides (moyenne) | 100.0 % |
| Couverture (moyenne) | 89.3 % |
| Taux de rejet en première passe (moyenne) | 18.6 % |
| Tentatives / régénérations / remplacements | 222 / 40 / 0 |
| Latence p50 / p95 | 39.1 s / 91.0 s (appels rejoués à leur durée enregistrée) |
| Coût par question livrée | 0.0021 $ |
| Coût génération / juge / total (comme sans cache) | 0.3765 $ / 0.0000 $ / 0.3765 $ |
| Dépense réelle de ce run | 0.3200 $ |
| Appels de modèle rejoués depuis le cache | 65 / 498 (13.1 %) |

Cache des réponses (DESIGN C-30) : un appel rejoué reprend le coût, les tokens et la durée de l'appel enregistré. Les coûts et latences ci-dessus sont donc ceux du produit sans cache ; seule la dépense réelle baisse.

## Par document

| Document | Langue | Livrées | Tentatives | Rejets 1re passe | Citations valides | Couverture | Coût | Latence | Partiel | Erreur |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-revolution-francaise | fr | 10 / 10 | 11 | 1 | 100.0 % | 90.0 % | 0.0229 $ | 33.7 s | - | - |
| mini-en-plate-tectonics | en | 10 / 10 | 14 | 3 | 100.0 % | 90.0 % | 0.0172 $ | 49.5 s | - | - |
| mini-fr-photosynthese | fr | 8 / 8 | 10 | 2 | 100.0 % | 100.0 % | 0.0141 $ | 34.3 s | - | - |
| mini-en-vaccines | en | 8 / 8 | 8 | 0 | 100.0 % | 75.0 % | 0.0136 $ | 15.7 s | - | - |
| fiction-fr-archipel-kerstal | fr | 10 / 10 | 11 | 1 | 100.0 % | 60.0 % | 0.0166 $ | 31.8 s | - | - |
| fiction-en-halvren-tide-clock | en | 10 / 10 | 10 | 0 | 100.0 % | 60.0 % | 0.0135 $ | 19.6 s | - | - |
| long-fr-maspero-egyptologie | fr | 20 / 20 | 22 | 2 | 100.0 % | 95.0 % | 0.0432 $ | 67.9 s | - | - |
| long-fr-thiers-revolution | fr | 20 / 20 | 24 | 3 | 100.0 % | 90.0 % | 0.0502 $ | 87.6 s | - | - |
| long-en-ball-great-astronomers | en | 20 / 20 | 28 | 6 | 100.0 % | 90.0 % | 0.0523 $ | 101.4 s | - | - |
| hal-fr-magnetostatique | fr | 10 / 10 | 13 | 3 | 100.0 % | 100.0 % | 0.0226 $ | 56.0 s | - | - |
| hal-fr-pensee-economique | fr | 8 / 8 | 13 | 3 | 100.0 % | 100.0 % | 0.0214 $ | 55.5 s | - | - |
| mdn-fr-redirections | fr | 8 / 8 | 10 | 2 | 100.0 % | 100.0 % | 0.0146 $ | 41.6 s | - | - |
| zenodo-en-metadata-guide | en | 8 / 8 | 10 | 2 | 100.0 % | 87.5 % | 0.0125 $ | 36.5 s | - | - |
| halshs-fr-sociologie-recherche | fr | 8 / 8 | 10 | 2 | 100.0 % | 100.0 % | 0.0172 $ | 30.7 s | - | - |
| anssi-fr-cybersecurite-startups | fr | 12 / 12 | 14 | 1 | 100.0 % | 91.7 % | 0.0233 $ | 50.5 s | - | - |
| dinum-fr-guide-ia-agents | fr | 12 / 12 | 14 | 2 | 100.0 % | 100.0 % | 0.0215 $ | 30.6 s | - | - |

## Rejets par raison

| Raison | Total | mini-fr-revolution-francaise | mini-en-plate-tectonics | mini-fr-photosynthese | mini-en-vaccines | fiction-fr-archipel-kerstal | fiction-en-halvren-tide-clock | long-fr-maspero-egyptologie | long-fr-thiers-revolution | long-en-ball-great-astronomers | hal-fr-magnetostatique | hal-fr-pensee-economique | mdn-fr-redirections | zenodo-en-metadata-guide | halshs-fr-sociologie-recherche | anssi-fr-cybersecurite-startups | dinum-fr-guide-ia-agents |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| difficulty_matches | 17 | 0 | 1 | 2 | 0 | 1 | 0 | 1 | 0 | 2 | 2 | 2 | 1 | 1 | 2 | 1 | 1 |
| distractors_plausible | 14 | 1 | 3 | 0 | 0 | 0 | 0 | 0 | 3 | 3 | 0 | 1 | 0 | 2 | 0 | 1 | 0 |
| key_exact | 6 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 1 | 0 | 1 | 0 | 0 | 0 |
| citation_not_found | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 1 | 1 | 0 | 0 | 0 | 0 |
| blind_defensible | 2 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| self_contained | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 1 |
| faithfulness | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| options_invalid | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| timeout | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## Rejet au premier passage par difficulté

| Difficulté | Slots initiaux | Rejetés | Taux |
|---|---|---|---|
| medium | 182 | 33 | 18.1 % |

## Rejets par motif et par difficulté

| Motif | medium | Total |
|---|---|---|
| blind_defensible | 2 | 2 |
| citation_not_found | 4 | 4 |
| difficulty_matches | 17 | 17 |
| distractors_plausible | 14 | 14 |
| faithfulness | 1 | 1 |
| key_exact | 6 | 6 |
| options_invalid | 1 | 1 |
| self_contained | 2 | 2 |
| timeout | 1 | 1 |

## Ancrage des bonnes réponses par difficulté

Une question est ancrée quand au moins la moitié des mots porteurs de sa bonne réponse figurent dans une de ses citations ; entièrement ancrée quand tous y figurent. Une question facile devrait l'être : elle reprend une phrase citée. Une question moyenne reformule, et l'est moins (QUALITY_PHASE §2.3).

| Difficulté | Questions | Ancrées | Entièrement ancrées |
|---|---|---|---|
| medium | 182 | 97 (53.3 %) | 15 (8.2 %) |

## Indicateurs de niveau (gratuits)

Une question moyenne s'établit avec un passage (son voisin qui le chevauche compte avec lui) ; une difficile en combine au moins deux distincts. « Reformulée » : l'énoncé et la bonne réponse ne copient pas plus de 4 mots qui se suivent dans les citations, noms et nombres à part (l'une des quatre voies d'une question moyenne). Les passages ne sont comptés que pour les runs qui les enregistrent (docs/research/DIFFICULTY_LEVELS.md).

| Difficulté | Questions | Un passage | Deux passages distincts ou plus | Reformulées |
|---|---|---|---|---|
| medium | 182 | 176 (96.7 %) | 6 (3.3 %) | 142 (78.0 %) |

## Position de la bonne réponse (réponse unique)

| Position | Questions | Part |
|---|---|---|
| A | 24 | 13.2 % |
| B | 66 | 36.3 % |
| C | 51 | 28.0 % |
| D | 41 | 22.5 % |

Bonne réponse la plus longue : 93 / 182 (51.1 %), égalités comprises.

## Juge (calibré : clé exacte, fidélité)

Juge non exécuté : désactivé par défaut (DESIGN C-30), `--judge` pour l'activer.

## Coût par tâche (génération)

| Tâche | Coût |
|---|---|
| blind | 0.0239 $ |
| embeddings | 0.0045 $ |
| generation | 0.2165 $ |
| ocr | 0.0006 $ |
| verification | 0.1309 $ |

## Tokens par tâche

| Tâche | Entrée | Sortie | Appels | Coût |
|---|---|---|---|---|
| blind | 105731 | 46499 | 58 | 0.0239 $ |
| embeddings | 226706 | 0 | 416 | 0.0045 $ |
| generation | 1123145 | 323925 | 222 | 0.2165 $ |
| ocr | 1863 | 97 | 1 | 0.0006 $ |
| verification | 535540 | 259674 | 217 | 0.1309 $ |
