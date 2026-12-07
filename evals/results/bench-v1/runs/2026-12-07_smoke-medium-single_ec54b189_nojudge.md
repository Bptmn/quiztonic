# Benchmark bench-v1 1.2.0 : niveau smoke, profil medium-single

## Épinglage

- Profil de requête : `medium-single` (toutes les questions moyennes, à réponse unique) ; `compare` et les rejeux refusent de mêler deux profils
- Manifeste : `c9233c107604dd49`, cœur `f650c78e05de4895`, SHA256SUMS `450f055f4a31a899`
- Commit : `2a87e1062642` (modifications non commitées)
- Configuration `ec54b189` : generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`, ocr `google/gemini-3.1-flash-lite`
- Prompts : generation a1f4af7cce0f, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric c8f9a44eb61d
- Graine des plans : 12 ; juge : non (désactivé par défaut, `--judge` pour l'activer)
- Début : 2026-12-07T12:39:33+00:00 ; dépense 0.105 $ pour un budget de 0.15 $
- Cache des réponses : 0/114 appels de modèle rejoués (0%), coût produit 0.105 $ pour 0.105 $ dépensés
- Ingestion : texte lu `9666e3fa54d5dab4` (3 documents) ; `compare` refuse deux runs dont le texte lu diffère

## Résultats par strate

Livraison globale : 23/28 (82.1%, IC 95 % de Wilson 64.4%-92.1%). Les intervalles par strate ignorent la corrélation entre questions d'un même document : ils sont optimistes (docs/research/BENCHMARK_STRATEGY.md §4).

| Split | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| dev | 3 | 23/28 (82%, IC 64%-92%) | 57% | 79% |

| Langue | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| en | 1 | 5/8 (62%, IC 31%-86%) | 75% | 80% |
| fr | 2 | 18/20 (90%, IC 70%-97%) | 50% | 78% |

| Contamination | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| C0 | 3 | 23/28 (82%, IC 64%-92%) | 57% | 79% |

| Genre | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| course | 3 | 23/28 (82%, IC 64%-92%) | 57% | 79% |

# Évaluation QuizTonic, suite `bench-v1:smoke`

> **Juge non exécuté : il est désactivé par défaut (DESIGN C-30) et `--judge` l'active. Ce rapport ne mesure ni la clé exacte ni la fidélité des citations selon le juge.**

- Date : 2026-12-07
- Configuration : `ec54b189`
- Modèles : blind = `deepseek/deepseek-v4-flash-0731`, embeddings = `openai/text-embedding-3-small`, generation = `anthropic/claude-haiku-5.5`, judge = `google/gemini-4-hydrogen`, ocr = `google/gemini-3.1-flash-lite`, verification = `openai/gpt-oss-120b`
- Raisonnement : generation = défaut du modèle, verification = défaut du modèle, judge = défaut du modèle, blind = low, ocr = défaut du modèle
- Prompts : difficulty_rubric = `c8f9a44eb61d`, generation = `a1f4af7cce0f`, judge = `03b91c2fe417`, verification = `d24dc2fa7f02`
- Juge : non exécuté (désactivé par défaut, `--judge` pour l'activer)

## Synthèse

| Indicateur | Valeur |
|---|---|
| Questions livrées / demandées | 23 / 28 |
| Taux de livraison (global) | 82.1 % |
| Citations valides (moyenne) | 100.0 % |
| Couverture (moyenne) | 78.5 % |
| Taux de rejet en première passe (moyenne) | 58.3 % |
| Tentatives / régénérations / remplacements | 56 / 24 / 4 |
| Latence p50 / p95 | 112.9 s / 119.3 s |
| Coût par question livrée | 0.0046 $ |
| Coût génération / juge / total (comme sans cache) | 0.1050 $ / 0.0000 $ / 0.1050 $ |
| Dépense réelle de ce run | 0.1048 $ |
| Appels de modèle rejoués depuis le cache | 0 / 114 (0.0 %) |

Cache des réponses (DESIGN C-30) : un appel rejoué reprend le coût, les tokens et la durée de l'appel enregistré. Les coûts et latences ci-dessus sont donc ceux du produit sans cache ; seule la dépense réelle baisse.

## Par document

| Document | Langue | Livrées | Tentatives | Rejets 1re passe | Citations valides | Couverture | Coût | Latence | Partiel | Erreur |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-revolution-francaise | fr | 9 / 10 | 20 | 3 | 100.0 % | 77.8 % | 0.0423 $ | 120.0 s | deadline_exceeded | - |
| mini-en-vaccines | en | 5 / 8 | 16 | 6 | 100.0 % | 80.0 % | 0.0275 $ | 40.2 s | budget_exhausted | - |
| fiction-fr-archipel-kerstal | fr | 9 / 10 | 20 | 7 | 100.0 % | 77.8 % | 0.0352 $ | 112.9 s | deadline_exceeded | - |

## Rejets par raison

| Raison | Total | mini-fr-revolution-francaise | mini-en-vaccines | fiction-fr-archipel-kerstal |
|---|---|---|---|---|
| difficulty_matches | 25 | 6 | 11 | 8 |
| distractors_plausible | 3 | 3 | 0 | 0 |
| key_exact | 2 | 1 | 0 | 1 |
| timeout | 2 | 1 | 0 | 1 |
| citation_not_found | 1 | 0 | 0 | 1 |
| duplicate | 1 | 1 | 0 | 0 |

## Rejet au premier passage par difficulté

| Difficulté | Slots initiaux | Rejetés | Taux |
|---|---|---|---|
| medium | 28 | 16 | 57.1 % |

## Rejets par motif et par difficulté

| Motif | medium | Total |
|---|---|---|
| citation_not_found | 1 | 1 |
| difficulty_matches | 25 | 25 |
| distractors_plausible | 3 | 3 |
| duplicate | 1 | 1 |
| key_exact | 2 | 2 |
| timeout | 2 | 2 |

## Ancrage des bonnes réponses par difficulté

Une question est ancrée quand au moins la moitié des mots porteurs de sa bonne réponse figurent dans une de ses citations ; entièrement ancrée quand tous y figurent. Une question facile devrait l'être : elle reprend une phrase citée. Une question moyenne reformule, et l'est moins (QUALITY_PHASE §2.3).

| Difficulté | Questions | Ancrées | Entièrement ancrées |
|---|---|---|---|
| medium | 23 | 7 (30.4 %) | 0 (0.0 %) |

## Indicateurs de niveau (gratuits)

Une question moyenne s'établit avec un passage (son voisin qui le chevauche compte avec lui) ; une difficile en combine au moins deux distincts. « Reformulée » : l'énoncé et la bonne réponse ne copient pas plus de 4 mots qui se suivent dans les citations, noms et nombres à part (l'une des quatre voies d'une question moyenne). Les passages ne sont comptés que pour les runs qui les enregistrent (docs/research/DIFFICULTY_LEVELS.md).

| Difficulté | Questions | Un passage | Deux passages distincts ou plus | Reformulées |
|---|---|---|---|---|
| medium | 23 | 22 (95.7 %) | 1 (4.3 %) | 15 (65.2 %) |

## Position de la bonne réponse (réponse unique)

| Position | Questions | Part |
|---|---|---|
| A | 4 | 17.4 % |
| B | 7 | 30.4 % |
| C | 6 | 26.1 % |
| D | 6 | 26.1 % |

Bonne réponse la plus longue : 9 / 23 (39.1 %), égalités comprises.

## Juge (calibré : clé exacte, fidélité)

Juge non exécuté : désactivé par défaut (DESIGN C-30), `--judge` pour l'activer.

## Coût par tâche (génération)

| Tâche | Coût |
|---|---|
| blind | 0.0009 $ |
| embeddings | 0.0004 $ |
| generation | 0.0678 $ |
| verification | 0.0359 $ |

## Tokens par tâche

| Tâche | Entrée | Sortie | Appels | Coût |
|---|---|---|---|---|
| blind | 4382 | 1673 | 3 | 0.0009 $ |
| embeddings | 20503 | 0 | 82 | 0.0004 $ |
| generation | 245772 | 106849 | 56 | 0.0678 $ |
| verification | 116512 | 65745 | 55 | 0.0359 $ |
