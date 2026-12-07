# Benchmark bench-v1 1.2.0 : niveau dev

## Épinglage

- Profil de requête : `mixed` (options du manifeste telles quelles (difficultés et types mêlés)) ; `compare` et les rejeux refusent de mêler deux profils
- Manifeste : `c9233c107604dd49`, cœur `f650c78e05de4895`, SHA256SUMS `450f055f4a31a899`
- Commit : `fd66ca00ebce` (modifications non commitées)
- Configuration `801e2fcf` : generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`, ocr `google/gemini-3.1-flash-lite`
- Prompts : generation 7ab801fb1229, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 64212bacd2cd
- Graine des plans : 12 ; juge : non (désactivé par défaut, `--judge` pour l'activer)
- Début : 2026-12-07T18:44:43+00:00 ; dépense 0.361 $ pour un budget de 0.50 $
- Cache des réponses : non utilisé (`--no-cache`), chaque appel a été payé
- Ingestion : texte lu `2eb088c123fa3f4a` (16 documents) ; `compare` refuse deux runs dont le texte lu diffère

## Résultats par strate

Livraison globale : 182/182 (100.0%, IC 95 % de Wilson 97.9%-100.0%). Les intervalles par strate ignorent la corrélation entre questions d'un même document : ils sont optimistes (docs/research/BENCHMARK_STRATEGY.md §4).

| Split | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| dev | 16 | 182/182 (100%, IC 98%-100%) | 15% | 94% |

| Langue | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| en | 5 | 56/56 (100%, IC 94%-100%) | 18% | 97% |
| fr | 11 | 126/126 (100%, IC 97%-100%) | 13% | 92% |

| Contamination | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| C0 | 6 | 56/56 (100%, IC 94%-100%) | 11% | 93% |
| C1 | 1 | 8/8 (100%, IC 68%-100%) | 0% | 62% |
| C2 | 5 | 50/50 (100%, IC 93%-100%) | 18% | 100% |
| C3 | 4 | 68/68 (100%, IC 95%-100%) | 18% | 94% |

| Genre | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| course | 6 | 56/56 (100%, IC 94%-100%) | 11% | 93% |
| essay | 1 | 20/20 (100%, IC 84%-100%) | 30% | 95% |
| guide | 3 | 32/32 (100%, IC 89%-100%) | 16% | 100% |
| history_book | 1 | 20/20 (100%, IC 84%-100%) | 10% | 100% |
| lecture_notes | 2 | 18/18 (100%, IC 82%-100%) | 22% | 100% |
| popular_science | 1 | 20/20 (100%, IC 84%-100%) | 15% | 95% |
| slides | 1 | 8/8 (100%, IC 68%-100%) | 0% | 62% |
| web_page | 1 | 8/8 (100%, IC 68%-100%) | 12% | 88% |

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
| Couverture (moyenne) | 93.6 % |
| Taux de rejet en première passe (moyenne) | 14.1 % |
| Tentatives / régénérations / remplacements | 210 / 28 / 0 |
| Latence p50 / p95 | 41.8 s / 69.1 s |
| Coût par question livrée | 0.0020 $ |
| Coût génération / juge / total | 0.3613 $ / 0.0000 $ / 0.3613 $ |
| Cache des réponses | non utilisé : chaque appel a été payé |

## Par document

| Document | Langue | Livrées | Tentatives | Rejets 1re passe | Citations valides | Couverture | Coût | Latence | Partiel | Erreur |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-revolution-francaise | fr | 10 / 10 | 11 | 1 | 100.0 % | 90.0 % | 0.0171 $ | 41.9 s | - | - |
| mini-en-plate-tectonics | en | 10 / 10 | 13 | 3 | 100.0 % | 100.0 % | 0.0166 $ | 41.2 s | - | - |
| mini-fr-photosynthese | fr | 8 / 8 | 8 | 0 | 100.0 % | 87.5 % | 0.0120 $ | 25.4 s | - | - |
| mini-en-vaccines | en | 8 / 8 | 9 | 1 | 100.0 % | 100.0 % | 0.0107 $ | 46.9 s | - | - |
| fiction-fr-archipel-kerstal | fr | 10 / 10 | 10 | 0 | 100.0 % | 90.0 % | 0.0151 $ | 28.7 s | - | - |
| fiction-en-halvren-tide-clock | en | 10 / 10 | 11 | 1 | 100.0 % | 90.0 % | 0.0168 $ | 43.4 s | - | - |
| long-fr-maspero-egyptologie | fr | 20 / 20 | 27 | 6 | 100.0 % | 95.0 % | 0.0558 $ | 87.2 s | - | - |
| long-fr-thiers-revolution | fr | 20 / 20 | 22 | 2 | 100.0 % | 100.0 % | 0.0425 $ | 59.2 s | - | - |
| long-en-ball-great-astronomers | en | 20 / 20 | 23 | 3 | 100.0 % | 95.0 % | 0.0389 $ | 41.7 s | - | - |
| hal-fr-magnetostatique | fr | 10 / 10 | 12 | 2 | 100.0 % | 100.0 % | 0.0251 $ | 49.9 s | - | - |
| hal-fr-pensee-economique | fr | 8 / 8 | 10 | 2 | 100.0 % | 100.0 % | 0.0185 $ | 63.1 s | - | - |
| mdn-fr-redirections | fr | 8 / 8 | 9 | 1 | 100.0 % | 87.5 % | 0.0136 $ | 31.5 s | - | - |
| zenodo-en-metadata-guide | en | 8 / 8 | 10 | 2 | 100.0 % | 100.0 % | 0.0164 $ | 39.9 s | - | - |
| halshs-fr-sociologie-recherche | fr | 8 / 8 | 8 | 0 | 100.0 % | 62.5 % | 0.0128 $ | 22.1 s | - | - |
| anssi-fr-cybersecurite-startups | fr | 12 / 12 | 14 | 2 | 100.0 % | 100.0 % | 0.0283 $ | 44.2 s | - | - |
| dinum-fr-guide-ia-agents | fr | 12 / 12 | 13 | 1 | 100.0 % | 100.0 % | 0.0210 $ | 27.3 s | - | - |

## Rejets par raison

| Raison | Total | mini-fr-revolution-francaise | mini-en-plate-tectonics | mini-fr-photosynthese | mini-en-vaccines | fiction-fr-archipel-kerstal | fiction-en-halvren-tide-clock | long-fr-maspero-egyptologie | long-fr-thiers-revolution | long-en-ball-great-astronomers | hal-fr-magnetostatique | hal-fr-pensee-economique | mdn-fr-redirections | zenodo-en-metadata-guide | halshs-fr-sociologie-recherche | anssi-fr-cybersecurite-startups | dinum-fr-guide-ia-agents |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| difficulty_matches | 12 | 0 | 2 | 0 | 1 | 0 | 1 | 3 | 1 | 1 | 2 | 0 | 0 | 0 | 0 | 1 | 0 |
| citation_not_found | 6 | 0 | 1 | 0 | 0 | 0 | 0 | 2 | 1 | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 |
| hard_one_passage | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 1 | 0 | 0 | 0 |
| key_exact | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| distractors_plausible | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| blind_defensible | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| key_invalid | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| options_invalid | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## Rejet au premier passage par difficulté

| Difficulté | Slots initiaux | Rejetés | Taux |
|---|---|---|---|
| easy | 52 | 8 | 15.4 % |
| medium | 89 | 7 | 7.9 % |
| hard | 41 | 12 | 29.3 % |

## Rejets par motif et par difficulté

| Motif | easy | medium | hard | Total |
|---|---|---|---|---|
| blind_defensible | 0 | 1 | 0 | 1 |
| citation_not_found | 2 | 2 | 2 | 6 |
| difficulty_matches | 1 | 4 | 7 | 12 |
| distractors_plausible | 1 | 0 | 1 | 2 |
| hard_one_passage | 0 | 0 | 3 | 3 |
| key_exact | 2 | 1 | 0 | 3 |
| key_invalid | 1 | 0 | 0 | 1 |
| options_invalid | 1 | 0 | 0 | 1 |

## Ancrage des bonnes réponses par difficulté

Une question est ancrée quand au moins la moitié des mots porteurs de sa bonne réponse figurent dans une de ses citations ; entièrement ancrée quand tous y figurent. Une question facile devrait l'être : elle reprend une phrase citée. Une question moyenne reformule, et l'est moins (QUALITY_PHASE §2.3).

| Difficulté | Questions | Ancrées | Entièrement ancrées |
|---|---|---|---|
| easy | 52 | 51 (98.1 %) | 39 (75.0 %) |
| medium | 89 | 40 (44.9 %) | 7 (7.9 %) |
| hard | 41 | 10 (24.4 %) | 2 (4.9 %) |

## Indicateurs de niveau (gratuits)

Une question moyenne s'établit avec un passage (son voisin qui le chevauche compte avec lui) ; une difficile en combine au moins deux distincts. « Reformulée » : l'énoncé et la bonne réponse ne copient pas plus de 4 mots qui se suivent dans les citations, noms et nombres à part (l'une des quatre voies d'une question moyenne). Les passages ne sont comptés que pour les runs qui les enregistrent (docs/research/DIFFICULTY_LEVELS.md).

| Difficulté | Questions | Un passage | Deux passages distincts ou plus | Reformulées |
|---|---|---|---|---|
| easy | 52 | 48 (92.3 %) | 4 (7.7 %) | 15 (28.8 %) |
| medium | 89 | 85 (95.5 %) | 4 (4.5 %) | 74 (83.1 %) |
| hard | 41 | 0 (0.0 %) | 41 (100.0 %) | 30 (73.2 %) |

## Position de la bonne réponse (réponse unique)

| Position | Questions | Part |
|---|---|---|
| A | 21 | 15.9 % |
| B | 54 | 40.9 % |
| C | 35 | 26.5 % |
| D | 22 | 16.7 % |

Bonne réponse la plus longue : 49 / 132 (37.1 %), égalités comprises.

## Juge (calibré : clé exacte, fidélité)

Juge non exécuté : désactivé par défaut (DESIGN C-30), `--judge` pour l'activer.

## Coût par tâche (génération)

| Tâche | Coût |
|---|---|
| blind | 0.0132 $ |
| embeddings | 0.0045 $ |
| generation | 0.2436 $ |
| ocr | 0.0006 $ |
| verification | 0.0994 $ |

## Tokens par tâche

| Tâche | Entrée | Sortie | Appels | Coût |
|---|---|---|---|---|
| blind | 64312 | 26323 | 35 | 0.0132 $ |
| embeddings | 224112 | 0 | 398 | 0.0045 $ |
| generation | 1162575 | 385421 | 210 | 0.2436 $ |
| ocr | 1863 | 97 | 1 | 0.0006 $ |
| verification | 521793 | 225356 | 202 | 0.0994 $ |
