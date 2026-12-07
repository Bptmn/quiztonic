# Benchmark bench-v1 1.2.0 : niveau dev

## Épinglage

- Profil de requête : `mixed` (options du manifeste telles quelles (difficultés et types mêlés)) ; `compare` et les rejeux refusent de mêler deux profils
- Manifeste : `c9233c107604dd49`, cœur `f650c78e05de4895`, SHA256SUMS `450f055f4a31a899`
- Commit : `61e476f61074` (modifications non commitées)
- Configuration `801e2fcf` : generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`, ocr `google/gemini-3.1-flash-lite`
- Prompts : generation 7ab801fb1229, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 64212bacd2cd
- Graine des plans : 12 ; juge : non (désactivé par défaut, `--judge` pour l'activer)
- Début : 2026-12-07T17:48:05+00:00 ; dépense 0.399 $ pour un budget de 0.65 $
- Cache des réponses : non utilisé (`--no-cache`), chaque appel a été payé
- Ingestion : texte lu `2eb088c123fa3f4a` (16 documents) ; `compare` refuse deux runs dont le texte lu diffère

## Résultats par strate

Livraison globale : 181/182 (99.5%, IC 95 % de Wilson 97.0%-99.9%). Les intervalles par strate ignorent la corrélation entre questions d'un même document : ils sont optimistes (docs/research/BENCHMARK_STRATEGY.md §4).

| Split | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| dev | 16 | 181/182 (99%, IC 97%-100%) | 17% | 92% |

| Langue | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| en | 5 | 56/56 (100%, IC 94%-100%) | 20% | 89% |
| fr | 11 | 125/126 (99%, IC 96%-100%) | 16% | 93% |

| Contamination | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| C0 | 6 | 56/56 (100%, IC 94%-100%) | 21% | 85% |
| C1 | 1 | 8/8 (100%, IC 68%-100%) | 12% | 88% |
| C2 | 5 | 50/50 (100%, IC 93%-100%) | 14% | 98% |
| C3 | 4 | 67/68 (99%, IC 92%-100%) | 16% | 96% |

| Genre | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| course | 6 | 56/56 (100%, IC 94%-100%) | 21% | 85% |
| essay | 1 | 20/20 (100%, IC 84%-100%) | 10% | 100% |
| guide | 3 | 32/32 (100%, IC 89%-100%) | 16% | 100% |
| history_book | 1 | 20/20 (100%, IC 84%-100%) | 20% | 95% |
| lecture_notes | 2 | 18/18 (100%, IC 82%-100%) | 11% | 94% |
| popular_science | 1 | 20/20 (100%, IC 84%-100%) | 15% | 90% |
| slides | 1 | 8/8 (100%, IC 68%-100%) | 12% | 88% |
| web_page | 1 | 7/8 (88%, IC 53%-98%) | 25% | 100% |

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
| Questions livrées / demandées | 181 / 182 |
| Taux de livraison (global) | 99.5 % |
| Citations valides (moyenne) | 100.0 % |
| Couverture (moyenne) | 91.7 % |
| Taux de rejet en première passe (moyenne) | 18.2 % |
| Tentatives / régénérations / remplacements | 223 / 38 / 3 |
| Latence p50 / p95 | 45.4 s / 95.4 s |
| Coût par question livrée | 0.0022 $ |
| Coût génération / juge / total | 0.3995 $ / 0.0000 $ / 0.3995 $ |
| Cache des réponses | non utilisé : chaque appel a été payé |

## Par document

| Document | Langue | Livrées | Tentatives | Rejets 1re passe | Citations valides | Couverture | Coût | Latence | Partiel | Erreur |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-revolution-francaise | fr | 10 / 10 | 12 | 2 | 100.0 % | 80.0 % | 0.0232 $ | 49.0 s | - | - |
| mini-en-plate-tectonics | en | 10 / 10 | 12 | 2 | 100.0 % | 90.0 % | 0.0208 $ | 42.1 s | - | - |
| mini-fr-photosynthese | fr | 8 / 8 | 11 | 3 | 100.0 % | 100.0 % | 0.0150 $ | 37.6 s | - | - |
| mini-en-vaccines | en | 8 / 8 | 10 | 2 | 100.0 % | 87.5 % | 0.0131 $ | 27.9 s | - | - |
| fiction-fr-archipel-kerstal | fr | 10 / 10 | 14 | 2 | 100.0 % | 70.0 % | 0.0199 $ | 53.9 s | - | - |
| fiction-en-halvren-tide-clock | en | 10 / 10 | 11 | 1 | 100.0 % | 80.0 % | 0.0183 $ | 39.3 s | - | - |
| long-fr-maspero-egyptologie | fr | 20 / 20 | 22 | 2 | 100.0 % | 100.0 % | 0.0435 $ | 43.5 s | - | - |
| long-fr-thiers-revolution | fr | 20 / 20 | 26 | 4 | 100.0 % | 95.0 % | 0.0525 $ | 90.2 s | - | - |
| long-en-ball-great-astronomers | en | 20 / 20 | 24 | 3 | 100.0 % | 90.0 % | 0.0455 $ | 55.8 s | - | - |
| hal-fr-magnetostatique | fr | 10 / 10 | 12 | 1 | 100.0 % | 100.0 % | 0.0284 $ | 73.5 s | - | - |
| hal-fr-pensee-economique | fr | 8 / 8 | 9 | 1 | 100.0 % | 87.5 % | 0.0159 $ | 39.2 s | - | - |
| mdn-fr-redirections | fr | 7 / 8 | 14 | 2 | 100.0 % | 100.0 % | 0.0278 $ | 111.2 s | deadline_exceeded | - |
| zenodo-en-metadata-guide | en | 8 / 8 | 11 | 3 | 100.0 % | 100.0 % | 0.0156 $ | 33.9 s | - | - |
| halshs-fr-sociologie-recherche | fr | 8 / 8 | 9 | 1 | 100.0 % | 87.5 % | 0.0139 $ | 51.2 s | - | - |
| anssi-fr-cybersecurite-startups | fr | 12 / 12 | 12 | 0 | 100.0 % | 100.0 % | 0.0220 $ | 30.9 s | - | - |
| dinum-fr-guide-ia-agents | fr | 12 / 12 | 14 | 2 | 100.0 % | 100.0 % | 0.0239 $ | 47.3 s | - | - |

## Rejets par raison

| Raison | Total | mini-fr-revolution-francaise | mini-en-plate-tectonics | mini-fr-photosynthese | mini-en-vaccines | fiction-fr-archipel-kerstal | fiction-en-halvren-tide-clock | long-fr-maspero-egyptologie | long-fr-thiers-revolution | long-en-ball-great-astronomers | hal-fr-magnetostatique | hal-fr-pensee-economique | mdn-fr-redirections | zenodo-en-metadata-guide | halshs-fr-sociologie-recherche | anssi-fr-cybersecurite-startups | dinum-fr-guide-ia-agents |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| difficulty_matches | 14 | 1 | 1 | 1 | 0 | 1 | 1 | 2 | 1 | 1 | 1 | 1 | 2 | 1 | 0 | 0 | 0 |
| distractors_plausible | 12 | 1 | 1 | 2 | 1 | 0 | 0 | 0 | 2 | 3 | 0 | 0 | 1 | 0 | 0 | 0 | 1 |
| key_exact | 9 | 2 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 1 | 1 | 0 | 1 | 1 | 0 | 0 | 1 |
| hard_one_passage | 8 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 3 | 1 | 1 | 0 | 1 |
| options_invalid | 3 | 0 | 0 | 0 | 0 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| citation_not_found | 2 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| key_invalid | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 |

## Rejet au premier passage par difficulté

| Difficulté | Slots initiaux | Rejetés | Taux |
|---|---|---|---|
| easy | 52 | 5 | 9.6 % |
| medium | 89 | 13 | 14.6 % |
| hard | 41 | 13 | 31.7 % |

## Rejets par motif et par difficulté

| Motif | easy | medium | hard | Total |
|---|---|---|---|---|
| citation_not_found | 0 | 1 | 1 | 2 |
| difficulty_matches | 2 | 5 | 7 | 14 |
| distractors_plausible | 2 | 9 | 1 | 12 |
| hard_one_passage | 0 | 0 | 8 | 8 |
| key_exact | 3 | 4 | 2 | 9 |
| key_invalid | 1 | 0 | 0 | 1 |
| options_invalid | 0 | 3 | 0 | 3 |

## Ancrage des bonnes réponses par difficulté

Une question est ancrée quand au moins la moitié des mots porteurs de sa bonne réponse figurent dans une de ses citations ; entièrement ancrée quand tous y figurent. Une question facile devrait l'être : elle reprend une phrase citée. Une question moyenne reformule, et l'est moins (QUALITY_PHASE §2.3).

| Difficulté | Questions | Ancrées | Entièrement ancrées |
|---|---|---|---|
| easy | 52 | 49 (94.2 %) | 37 (71.2 %) |
| medium | 89 | 42 (47.2 %) | 5 (5.6 %) |
| hard | 40 | 7 (17.5 %) | 2 (5.0 %) |

## Indicateurs de niveau (gratuits)

Une question moyenne s'établit avec un passage (son voisin qui le chevauche compte avec lui) ; une difficile en combine au moins deux distincts. « Reformulée » : l'énoncé et la bonne réponse ne copient pas plus de 4 mots qui se suivent dans les citations, noms et nombres à part (l'une des quatre voies d'une question moyenne). Les passages ne sont comptés que pour les runs qui les enregistrent (docs/research/DIFFICULTY_LEVELS.md).

| Difficulté | Questions | Un passage | Deux passages distincts ou plus | Reformulées |
|---|---|---|---|---|
| easy | 52 | 48 (92.3 %) | 4 (7.7 %) | 13 (25.0 %) |
| medium | 89 | 81 (91.0 %) | 8 (9.0 %) | 71 (79.8 %) |
| hard | 40 | 0 (0.0 %) | 40 (100.0 %) | 26 (65.0 %) |

## Position de la bonne réponse (réponse unique)

| Position | Questions | Part |
|---|---|---|
| A | 24 | 18.3 % |
| B | 52 | 39.7 % |
| C | 33 | 25.2 % |
| D | 22 | 16.8 % |

Bonne réponse la plus longue : 52 / 131 (39.7 %), égalités comprises.

## Juge (calibré : clé exacte, fidélité)

Juge non exécuté : désactivé par défaut (DESIGN C-30), `--judge` pour l'activer.

## Coût par tâche (génération)

| Tâche | Coût |
|---|---|
| blind | 0.0147 $ |
| embeddings | 0.0045 $ |
| generation | 0.2710 $ |
| ocr | 0.0006 $ |
| verification | 0.1086 $ |

## Tokens par tâche

| Tâche | Entrée | Sortie | Appels | Coût |
|---|---|---|---|---|
| blind | 65480 | 28350 | 37 | 0.0147 $ |
| embeddings | 227059 | 0 | 407 | 0.0045 $ |
| generation | 1232761 | 418401 | 223 | 0.2710 $ |
| ocr | 1863 | 97 | 1 | 0.0006 $ |
| verification | 558525 | 233300 | 210 | 0.1086 $ |
