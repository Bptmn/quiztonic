# Benchmark bench-v1 1.2.0 : niveau smoke

## Épinglage

- Profil de requête : `mixed` (options du manifeste telles quelles (difficultés et types mêlés)) ; `compare` et les rejeux refusent de mêler deux profils
- Manifeste : `c9233c107604dd49`, cœur `f650c78e05de4895`, SHA256SUMS `450f055f4a31a899`
- Commit : `f70bfaf470c8`
- Configuration `3349b5aa` : generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`, ocr `google/gemini-3.1-flash-lite`
- Prompts : generation 7ab801fb1229, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 64212bacd2cd
- Graine des plans : 12 ; juge : non (désactivé par défaut, `--judge` pour l'activer)
- Début : 2026-12-07T17:25:23+00:00 ; dépense 0.055 $ pour un budget de 0.15 $
- Cache des réponses : 0/73 appels de modèle rejoués (0%), coût produit 0.055 $ pour 0.055 $ dépensés
- Ingestion : texte lu `9666e3fa54d5dab4` (3 documents) ; `compare` refuse deux runs dont le texte lu diffère

## Résultats par strate

Livraison globale : 28/28 (100.0%, IC 95 % de Wilson 87.9%-100.0%). Les intervalles par strate ignorent la corrélation entre questions d'un même document : ils sont optimistes (docs/research/BENCHMARK_STRATEGY.md §4).

| Split | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| dev | 3 | 28/28 (100%, IC 88%-100%) | 14% | 87% |

| Langue | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| en | 1 | 8/8 (100%, IC 68%-100%) | 0% | 100% |
| fr | 2 | 20/20 (100%, IC 84%-100%) | 20% | 80% |

| Contamination | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| C0 | 3 | 28/28 (100%, IC 88%-100%) | 14% | 87% |

| Genre | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| course | 3 | 28/28 (100%, IC 88%-100%) | 14% | 87% |

# Évaluation QuizTonic, suite `bench-v1:smoke`

> **Juge non exécuté : il est désactivé par défaut (DESIGN C-30) et `--judge` l'active. Ce rapport ne mesure ni la clé exacte ni la fidélité des citations selon le juge.**

- Date : 2026-12-07
- Configuration : `3349b5aa`
- Modèles : blind = `deepseek/deepseek-v4-flash-0731`, embeddings = `openai/text-embedding-3-small`, generation = `anthropic/claude-haiku-5.5`, judge = `google/gemini-4-hydrogen`, ocr = `google/gemini-3.1-flash-lite`, verification = `openai/gpt-oss-120b`
- Raisonnement : generation = défaut du modèle, verification = défaut du modèle, judge = défaut du modèle, blind = low, ocr = défaut du modèle
- Prompts : difficulty_rubric = `64212bacd2cd`, generation = `7ab801fb1229`, judge = `03b91c2fe417`, verification = `d24dc2fa7f02`
- Juge : non exécuté (désactivé par défaut, `--judge` pour l'activer)

## Synthèse

| Indicateur | Valeur |
|---|---|
| Questions livrées / demandées | 28 / 28 |
| Taux de livraison (global) | 100.0 % |
| Citations valides (moyenne) | 100.0 % |
| Couverture (moyenne) | 86.7 % |
| Taux de rejet en première passe (moyenne) | 13.3 % |
| Tentatives / régénérations / remplacements | 35 / 6 / 1 |
| Latence p50 / p95 | 30.9 s / 53.8 s |
| Coût par question livrée | 0.0020 $ |
| Coût génération / juge / total (comme sans cache) | 0.0553 $ / 0.0000 $ / 0.0553 $ |
| Dépense réelle de ce run | 0.0551 $ |
| Appels de modèle rejoués depuis le cache | 0 / 73 (0.0 %) |

Cache des réponses (DESIGN C-30) : un appel rejoué reprend le coût, les tokens et la durée de l'appel enregistré. Les coûts et latences ci-dessus sont donc ceux du produit sans cache ; seule la dépense réelle baisse.

## Par document

| Document | Langue | Livrées | Tentatives | Rejets 1re passe | Citations valides | Couverture | Coût | Latence | Partiel | Erreur |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-revolution-francaise | fr | 10 / 10 | 13 | 3 | 100.0 % | 80.0 % | 0.0224 $ | 30.9 s | - | - |
| mini-en-vaccines | en | 8 / 8 | 8 | 0 | 100.0 % | 100.0 % | 0.0141 $ | 19.4 s | - | - |
| fiction-fr-archipel-kerstal | fr | 10 / 10 | 14 | 1 | 100.0 % | 80.0 % | 0.0188 $ | 56.3 s | - | - |

## Rejets par raison

| Raison | Total | mini-fr-revolution-francaise | mini-en-vaccines | fiction-fr-archipel-kerstal |
|---|---|---|---|---|
| options_invalid | 3 | 0 | 0 | 3 |
| difficulty_matches | 2 | 2 | 0 | 0 |
| distractors_plausible | 1 | 1 | 0 | 0 |
| self_contained | 1 | 0 | 0 | 1 |

## Rejet au premier passage par difficulté

| Difficulté | Slots initiaux | Rejetés | Taux |
|---|---|---|---|
| easy | 8 | 1 | 12.5 % |
| medium | 13 | 3 | 23.1 % |
| hard | 7 | 0 | 0.0 % |

## Rejets par motif et par difficulté

| Motif | easy | medium | Total |
|---|---|---|---|
| difficulty_matches | 0 | 2 | 2 |
| distractors_plausible | 1 | 0 | 1 |
| options_invalid | 0 | 3 | 3 |
| self_contained | 0 | 1 | 1 |

## Ancrage des bonnes réponses par difficulté

Une question est ancrée quand au moins la moitié des mots porteurs de sa bonne réponse figurent dans une de ses citations ; entièrement ancrée quand tous y figurent. Une question facile devrait l'être : elle reprend une phrase citée. Une question moyenne reformule, et l'est moins (QUALITY_PHASE §2.3).

| Difficulté | Questions | Ancrées | Entièrement ancrées |
|---|---|---|---|
| easy | 8 | 8 (100.0 %) | 6 (75.0 %) |
| medium | 13 | 7 (53.8 %) | 2 (15.4 %) |
| hard | 7 | 1 (14.3 %) | 0 (0.0 %) |

## Indicateurs de niveau (gratuits)

Une question moyenne s'établit avec un passage (son voisin qui le chevauche compte avec lui) ; une difficile en combine au moins deux distincts. « Reformulée » : l'énoncé et la bonne réponse ne copient pas plus de 4 mots qui se suivent dans les citations, noms et nombres à part (l'une des quatre voies d'une question moyenne). Les passages ne sont comptés que pour les runs qui les enregistrent (docs/research/DIFFICULTY_LEVELS.md).

| Difficulté | Questions | Un passage | Deux passages distincts ou plus | Reformulées |
|---|---|---|---|---|
| easy | 8 | 8 (100.0 %) | 0 (0.0 %) | 0 (0.0 %) |
| medium | 13 | 13 (100.0 %) | 0 (0.0 %) | 13 (100.0 %) |
| hard | 7 | 0 (0.0 %) | 7 (100.0 %) | 5 (71.4 %) |

## Position de la bonne réponse (réponse unique)

| Position | Questions | Part |
|---|---|---|
| A | 4 | 20.0 % |
| B | 4 | 20.0 % |
| C | 7 | 35.0 % |
| D | 5 | 25.0 % |

Bonne réponse la plus longue : 8 / 20 (40.0 %), égalités comprises.

## Juge (calibré : clé exacte, fidélité)

Juge non exécuté : désactivé par défaut (DESIGN C-30), `--judge` pour l'activer.

## Coût par tâche (génération)

| Tâche | Coût |
|---|---|
| blind | 0.0020 $ |
| embeddings | 0.0003 $ |
| generation | 0.0362 $ |
| verification | 0.0168 $ |

## Tokens par tâche

| Tâche | Entrée | Sortie | Appels | Coût |
|---|---|---|---|---|
| blind | 8958 | 3445 | 6 | 0.0020 $ |
| embeddings | 14621 | 0 | 63 | 0.0003 $ |
| generation | 152587 | 49408 | 35 | 0.0362 $ |
| verification | 71683 | 37320 | 32 | 0.0168 $ |
