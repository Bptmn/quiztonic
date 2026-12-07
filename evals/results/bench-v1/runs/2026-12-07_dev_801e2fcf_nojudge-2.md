# Benchmark bench-v1 1.2.0 : niveau dev

## Épinglage

- Profil de requête : `mixed` (options du manifeste telles quelles (difficultés et types mêlés)) ; `compare` et les rejeux refusent de mêler deux profils
- Manifeste : `c9233c107604dd49`, cœur `f650c78e05de4895`, SHA256SUMS `450f055f4a31a899`
- Commit : `fd66ca00ebce`
- Configuration `801e2fcf` : generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`, ocr `google/gemini-3.1-flash-lite`
- Prompts : generation 7ab801fb1229, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 64212bacd2cd
- Graine des plans : 12 ; juge : non (désactivé par défaut, `--judge` pour l'activer)
- Début : 2026-12-07T18:32:31+00:00 ; dépense 0.366 $ pour un budget de 0.50 $
- Cache des réponses : non utilisé (`--no-cache`), chaque appel a été payé
- Ingestion : texte lu `2eb088c123fa3f4a` (16 documents) ; `compare` refuse deux runs dont le texte lu diffère

## Résultats par strate

Livraison globale : 182/182 (100.0%, IC 95 % de Wilson 97.9%-100.0%). Les intervalles par strate ignorent la corrélation entre questions d'un même document : ils sont optimistes (docs/research/BENCHMARK_STRATEGY.md §4).

| Split | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| dev | 16 | 182/182 (100%, IC 98%-100%) | 16% | 89% |

| Langue | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| en | 5 | 56/56 (100%, IC 94%-100%) | 18% | 86% |
| fr | 11 | 126/126 (100%, IC 97%-100%) | 16% | 91% |

| Contamination | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| C0 | 6 | 56/56 (100%, IC 94%-100%) | 20% | 88% |
| C1 | 1 | 8/8 (100%, IC 68%-100%) | 25% | 75% |
| C2 | 5 | 50/50 (100%, IC 93%-100%) | 14% | 91% |
| C3 | 4 | 68/68 (100%, IC 95%-100%) | 15% | 93% |

| Genre | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| course | 6 | 56/56 (100%, IC 94%-100%) | 20% | 88% |
| essay | 1 | 20/20 (100%, IC 84%-100%) | 10% | 95% |
| guide | 3 | 32/32 (100%, IC 89%-100%) | 19% | 89% |
| history_book | 1 | 20/20 (100%, IC 84%-100%) | 15% | 100% |
| lecture_notes | 2 | 18/18 (100%, IC 82%-100%) | 6% | 95% |
| popular_science | 1 | 20/20 (100%, IC 84%-100%) | 15% | 90% |
| slides | 1 | 8/8 (100%, IC 68%-100%) | 25% | 75% |
| web_page | 1 | 8/8 (100%, IC 68%-100%) | 25% | 88% |

# Évaluation QuizTonic, suite `bench-v1:dev`

> **Juge non exécuté : il est désactivé par défaut (DESIGN C-30) et `--judge` l'active. Ce rapport ne mesure ni la clé exacte ni la fidélité des citations selon le juge.**

- Date : 2026-12-07
- Configuration : `801e2fcf`
- Modèles : blind = `deepseek/deepseek-v4-flash-0731`, embeddings = `openai/text-embedding-3-small`, generation = `anthropic/claude-haiku-5.5`, judge = `google/gemini-4-hydrogen`, ocr = `google/gemini-3.1-flash-lite`, verification = `openai/gpt-oss-120b`
- Raisonnement : generation = défaut du modèle, verification = défaut du modèle, judge = défaut du modèle, blind = low, ocr = défaut du modèle
- Prompts : difficulty_rubric = `64212bacd2cd`, generation = `7ab801fb1229`, judge = `03b91c2fe417`, verification = `d24dc2fa7f02`
- Juge : non exécuté (désactivé par défaut, `--judge` pour l'activer)

## Synthèse

| Indicateur | Valeur |
|---|---|
| Questions livrées / demandées | 182 / 182 |
| Taux de livraison (global) | 100.0 % |
| Citations valides (moyenne) | 100.0 % |
| Couverture (moyenne) | 89.5 % |
| Taux de rejet en première passe (moyenne) | 17.3 % |
| Tentatives / régénérations / remplacements | 218 / 35 / 1 |
| Latence p50 / p95 | 41.4 s / 79.2 s |
| Coût par question livrée | 0.0020 $ |
| Coût génération / juge / total | 0.3663 $ / 0.0000 $ / 0.3663 $ |
| Cache des réponses | non utilisé : chaque appel a été payé |

## Par document

| Document | Langue | Livrées | Tentatives | Rejets 1re passe | Citations valides | Couverture | Coût | Latence | Partiel | Erreur |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-revolution-francaise | fr | 10 / 10 | 16 | 3 | 100.0 % | 80.0 % | 0.0272 $ | 80.9 s | - | - |
| mini-en-plate-tectonics | en | 10 / 10 | 13 | 3 | 100.0 % | 90.0 % | 0.0232 $ | 48.3 s | - | - |
| mini-fr-photosynthese | fr | 8 / 8 | 9 | 1 | 100.0 % | 100.0 % | 0.0126 $ | 28.7 s | - | - |
| mini-en-vaccines | en | 8 / 8 | 9 | 1 | 100.0 % | 87.5 % | 0.0107 $ | 22.3 s | - | - |
| fiction-fr-archipel-kerstal | fr | 10 / 10 | 14 | 3 | 100.0 % | 80.0 % | 0.0177 $ | 78.6 s | - | - |
| fiction-en-halvren-tide-clock | en | 10 / 10 | 10 | 0 | 100.0 % | 90.0 % | 0.0142 $ | 43.5 s | - | - |
| long-fr-maspero-egyptologie | fr | 20 / 20 | 23 | 2 | 100.0 % | 95.0 % | 0.0450 $ | 64.3 s | - | - |
| long-fr-thiers-revolution | fr | 20 / 20 | 23 | 3 | 100.0 % | 100.0 % | 0.0446 $ | 50.2 s | - | - |
| long-en-ball-great-astronomers | en | 20 / 20 | 23 | 3 | 100.0 % | 90.0 % | 0.0423 $ | 51.7 s | - | - |
| hal-fr-magnetostatique | fr | 10 / 10 | 11 | 1 | 100.0 % | 90.0 % | 0.0200 $ | 30.8 s | - | - |
| hal-fr-pensee-economique | fr | 8 / 8 | 8 | 0 | 100.0 % | 100.0 % | 0.0142 $ | 22.7 s | - | - |
| mdn-fr-redirections | fr | 8 / 8 | 11 | 2 | 100.0 % | 87.5 % | 0.0189 $ | 60.6 s | - | - |
| zenodo-en-metadata-guide | en | 8 / 8 | 11 | 3 | 100.0 % | 75.0 % | 0.0168 $ | 31.1 s | - | - |
| halshs-fr-sociologie-recherche | fr | 8 / 8 | 10 | 2 | 100.0 % | 75.0 % | 0.0155 $ | 39.3 s | - | - |
| anssi-fr-cybersecurite-startups | fr | 12 / 12 | 14 | 2 | 100.0 % | 100.0 % | 0.0236 $ | 22.9 s | - | - |
| dinum-fr-guide-ia-agents | fr | 12 / 12 | 13 | 1 | 100.0 % | 91.7 % | 0.0197 $ | 29.1 s | - | - |

## Rejets par raison

| Raison | Total | mini-fr-revolution-francaise | mini-en-plate-tectonics | mini-fr-photosynthese | mini-en-vaccines | fiction-fr-archipel-kerstal | fiction-en-halvren-tide-clock | long-fr-maspero-egyptologie | long-fr-thiers-revolution | long-en-ball-great-astronomers | hal-fr-magnetostatique | hal-fr-pensee-economique | mdn-fr-redirections | zenodo-en-metadata-guide | halshs-fr-sociologie-recherche | anssi-fr-cybersecurite-startups | dinum-fr-guide-ia-agents |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| difficulty_matches | 16 | 2 | 2 | 1 | 0 | 1 | 0 | 2 | 2 | 2 | 1 | 0 | 2 | 0 | 1 | 0 | 0 |
| distractors_plausible | 5 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 0 | 1 | 0 |
| key_exact | 5 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| hard_one_passage | 4 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 2 | 0 | 0 | 0 |
| citation_not_found | 3 | 0 | 0 | 0 | 1 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| key_invalid | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| options_invalid | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| self_contained | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| timeout | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## Rejet au premier passage par difficulté

| Difficulté | Slots initiaux | Rejetés | Taux |
|---|---|---|---|
| easy | 52 | 7 | 13.5 % |
| medium | 89 | 13 | 14.6 % |
| hard | 41 | 10 | 24.4 % |

## Rejets par motif et par difficulté

| Motif | easy | medium | hard | Total |
|---|---|---|---|---|
| citation_not_found | 1 | 2 | 0 | 3 |
| difficulty_matches | 2 | 6 | 8 | 16 |
| distractors_plausible | 2 | 3 | 0 | 5 |
| hard_one_passage | 0 | 0 | 4 | 4 |
| key_exact | 2 | 3 | 0 | 5 |
| key_invalid | 0 | 2 | 0 | 2 |
| options_invalid | 0 | 1 | 0 | 1 |
| self_contained | 0 | 1 | 0 | 1 |
| timeout | 1 | 0 | 0 | 1 |

## Ancrage des bonnes réponses par difficulté

Une question est ancrée quand au moins la moitié des mots porteurs de sa bonne réponse figurent dans une de ses citations ; entièrement ancrée quand tous y figurent. Une question facile devrait l'être : elle reprend une phrase citée. Une question moyenne reformule, et l'est moins (QUALITY_PHASE §2.3).

| Difficulté | Questions | Ancrées | Entièrement ancrées |
|---|---|---|---|
| easy | 52 | 45 (86.5 %) | 30 (57.7 %) |
| medium | 89 | 37 (41.6 %) | 7 (7.9 %) |
| hard | 41 | 11 (26.8 %) | 1 (2.4 %) |

## Indicateurs de niveau (gratuits)

Une question moyenne s'établit avec un passage (son voisin qui le chevauche compte avec lui) ; une difficile en combine au moins deux distincts. « Reformulée » : l'énoncé et la bonne réponse ne copient pas plus de 4 mots qui se suivent dans les citations, noms et nombres à part (l'une des quatre voies d'une question moyenne). Les passages ne sont comptés que pour les runs qui les enregistrent (docs/research/DIFFICULTY_LEVELS.md).

| Difficulté | Questions | Un passage | Deux passages distincts ou plus | Reformulées |
|---|---|---|---|---|
| easy | 52 | 46 (88.5 %) | 6 (11.5 %) | 20 (38.5 %) |
| medium | 89 | 80 (89.9 %) | 9 (10.1 %) | 65 (73.0 %) |
| hard | 41 | 0 (0.0 %) | 41 (100.0 %) | 27 (65.9 %) |

## Position de la bonne réponse (réponse unique)

| Position | Questions | Part |
|---|---|---|
| A | 23 | 17.4 % |
| B | 48 | 36.4 % |
| C | 35 | 26.5 % |
| D | 26 | 19.7 % |

Bonne réponse la plus longue : 57 / 132 (43.2 %), égalités comprises.

## Juge (calibré : clé exacte, fidélité)

Juge non exécuté : désactivé par défaut (DESIGN C-30), `--judge` pour l'activer.

## Coût par tâche (génération)

| Tâche | Coût |
|---|---|
| blind | 0.0133 $ |
| embeddings | 0.0045 $ |
| generation | 0.2544 $ |
| ocr | 0.0006 $ |
| verification | 0.0935 $ |

## Tokens par tâche

| Tâche | Entrée | Sortie | Appels | Coût |
|---|---|---|---|---|
| blind | 62768 | 22425 | 33 | 0.0133 $ |
| embeddings | 226555 | 0 | 407 | 0.0045 $ |
| generation | 1192036 | 390984 | 218 | 0.2544 $ |
| ocr | 1863 | 97 | 1 | 0.0006 $ |
| verification | 537815 | 233622 | 219 | 0.0935 $ |
