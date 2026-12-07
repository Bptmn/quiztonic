# Benchmark bench-v1 1.2.0 : niveau smoke, profil medium-single

## Épinglage

- Profil de requête : `medium-single` (toutes les questions moyennes, à réponse unique) ; `compare` et les rejeux refusent de mêler deux profils
- Manifeste : `c9233c107604dd49`, cœur `f650c78e05de4895`, SHA256SUMS `450f055f4a31a899`
- Commit : `0afb4ef37144` (modifications non commitées)
- Configuration `47c6db2c` : generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`, ocr `google/gemini-3.1-flash-lite`
- Prompts : generation da6d4e1a612c, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 64212bacd2cd
- Graine des plans : 12 ; juge : non (désactivé par défaut, `--judge` pour l'activer)
- Début : 2026-12-07T12:45:44+00:00 ; dépense 0.060 $ pour un budget de 0.15 $
- Cache des réponses : 0/67 appels de modèle rejoués (0%), coût produit 0.060 $ pour 0.060 $ dépensés
- Ingestion : texte lu `9666e3fa54d5dab4` (3 documents) ; `compare` refuse deux runs dont le texte lu diffère

## Résultats par strate

Livraison globale : 28/28 (100.0%, IC 95 % de Wilson 87.9%-100.0%). Les intervalles par strate ignorent la corrélation entre questions d'un même document : ils sont optimistes (docs/research/BENCHMARK_STRATEGY.md §4).

| Split | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| dev | 3 | 28/28 (100%, IC 88%-100%) | 7% | 87% |

| Langue | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| en | 1 | 8/8 (100%, IC 68%-100%) | 12% | 100% |
| fr | 2 | 20/20 (100%, IC 84%-100%) | 5% | 80% |

| Contamination | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| C0 | 3 | 28/28 (100%, IC 88%-100%) | 7% | 87% |

| Genre | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| course | 3 | 28/28 (100%, IC 88%-100%) | 7% | 87% |

# Évaluation QuizTonic, suite `bench-v1:smoke`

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
| Questions livrées / demandées | 28 / 28 |
| Taux de livraison (global) | 100.0 % |
| Citations valides (moyenne) | 100.0 % |
| Couverture (moyenne) | 86.7 % |
| Taux de rejet en première passe (moyenne) | 7.5 % |
| Tentatives / régénérations / remplacements | 31 / 3 / 0 |
| Latence p50 / p95 | 64.8 s / 80.0 s |
| Coût par question livrée | 0.0021 $ |
| Coût génération / juge / total (comme sans cache) | 0.0602 $ / 0.0000 $ / 0.0602 $ |
| Dépense réelle de ce run | 0.0600 $ |
| Appels de modèle rejoués depuis le cache | 0 / 67 (0.0 %) |

Cache des réponses (DESIGN C-30) : un appel rejoué reprend le coût, les tokens et la durée de l'appel enregistré. Les coûts et latences ci-dessus sont donc ceux du produit sans cache ; seule la dépense réelle baisse.

## Par document

| Document | Langue | Livrées | Tentatives | Rejets 1re passe | Citations valides | Couverture | Coût | Latence | Partiel | Erreur |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-revolution-francaise | fr | 10 / 10 | 10 | 0 | 100.0 % | 100.0 % | 0.0225 $ | 25.9 s | - | - |
| mini-en-vaccines | en | 8 / 8 | 9 | 1 | 100.0 % | 100.0 % | 0.0149 $ | 81.7 s | - | - |
| fiction-fr-archipel-kerstal | fr | 10 / 10 | 12 | 1 | 100.0 % | 60.0 % | 0.0228 $ | 64.8 s | - | - |

## Rejets par raison

| Raison | Total | mini-fr-revolution-francaise | mini-en-vaccines | fiction-fr-archipel-kerstal |
|---|---|---|---|---|
| distractors_plausible | 1 | 0 | 0 | 1 |
| faithfulness | 1 | 0 | 0 | 1 |
| key_exact | 1 | 0 | 0 | 1 |
| timeout | 1 | 0 | 1 | 0 |

## Rejet au premier passage par difficulté

| Difficulté | Slots initiaux | Rejetés | Taux |
|---|---|---|---|
| medium | 28 | 2 | 7.1 % |

## Rejets par motif et par difficulté

| Motif | medium | Total |
|---|---|---|
| distractors_plausible | 1 | 1 |
| faithfulness | 1 | 1 |
| key_exact | 1 | 1 |
| timeout | 1 | 1 |

## Ancrage des bonnes réponses par difficulté

Une question est ancrée quand au moins la moitié des mots porteurs de sa bonne réponse figurent dans une de ses citations ; entièrement ancrée quand tous y figurent. Une question facile devrait l'être : elle reprend une phrase citée. Une question moyenne reformule, et l'est moins (QUALITY_PHASE §2.3).

| Difficulté | Questions | Ancrées | Entièrement ancrées |
|---|---|---|---|
| medium | 28 | 16 (57.1 %) | 5 (17.9 %) |

## Indicateurs de niveau (gratuits)

Une question moyenne s'établit avec un passage (son voisin qui le chevauche compte avec lui) ; une difficile en combine au moins deux distincts. « Reformulée » : l'énoncé et la bonne réponse ne copient pas plus de 4 mots qui se suivent dans les citations, noms et nombres à part (exigé d'une question moyenne, sans suffire : aucune phrase ne doit donner sa réponse). Les passages ne sont comptés que pour les runs qui les enregistrent (docs/research/DIFFICULTY_LEVELS.md).

| Difficulté | Questions | Un passage | Deux passages distincts ou plus | Reformulées |
|---|---|---|---|---|
| medium | 28 | 28 (100.0 %) | 0 (0.0 %) | 23 (82.1 %) |

## Position de la bonne réponse (réponse unique)

| Position | Questions | Part |
|---|---|---|
| A | 4 | 14.3 % |
| B | 12 | 42.9 % |
| C | 4 | 14.3 % |
| D | 8 | 28.6 % |

Bonne réponse la plus longue : 7 / 28 (25.0 %), égalités comprises.

## Juge (calibré : clé exacte, fidélité)

Juge non exécuté : désactivé par défaut (DESIGN C-30), `--judge` pour l'activer.

## Coût par tâche (génération)

| Tâche | Coût |
|---|---|
| blind | 0.0019 $ |
| embeddings | 0.0003 $ |
| generation | 0.0398 $ |
| verification | 0.0182 $ |

## Tokens par tâche

| Tâche | Entrée | Sortie | Appels | Coût |
|---|---|---|---|---|
| blind | 8081 | 3692 | 5 | 0.0019 $ |
| embeddings | 15021 | 0 | 62 | 0.0003 $ |
| generation | 127159 | 59020 | 31 | 0.0398 $ |
| verification | 63529 | 34076 | 31 | 0.0182 $ |
