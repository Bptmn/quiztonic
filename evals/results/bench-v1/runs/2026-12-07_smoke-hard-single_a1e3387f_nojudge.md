# Benchmark bench-v1 1.2.0 : niveau smoke, profil hard-single

## Épinglage

- Profil de requête : `hard-single` (toutes les questions difficiles, à réponse unique) ; `compare` et les rejeux refusent de mêler deux profils
- Manifeste : `c9233c107604dd49`, cœur `f650c78e05de4895`, SHA256SUMS `450f055f4a31a899`
- Commit : `12e936a8400e` (modifications non commitées)
- Configuration `a1e3387f` : generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`, ocr `google/gemini-3.1-flash-lite`
- Prompts : generation 7ab801fb1229, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 64212bacd2cd
- Graine des plans : 12 ; juge : non (désactivé par défaut, `--judge` pour l'activer)
- Début : 2026-12-07T17:19:47+00:00 ; dépense 0.122 $ pour un budget de 0.20 $
- Cache des réponses : 0/69 appels de modèle rejoués (0%), coût produit 0.122 $ pour 0.122 $ dépensés
- Ingestion : texte lu `9666e3fa54d5dab4` (3 documents) ; `compare` refuse deux runs dont le texte lu diffère

## Résultats par strate

Livraison globale : 28/28 (100.0%, IC 95 % de Wilson 87.9%-100.0%). Les intervalles par strate ignorent la corrélation entre questions d'un même document : ils sont optimistes (docs/research/BENCHMARK_STRATEGY.md §4).

| Split | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| dev | 3 | 28/28 (100%, IC 88%-100%) | 21% | 79% |

| Langue | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| en | 1 | 8/8 (100%, IC 68%-100%) | 12% | 88% |
| fr | 2 | 20/20 (100%, IC 84%-100%) | 25% | 75% |

| Contamination | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| C0 | 3 | 28/28 (100%, IC 88%-100%) | 21% | 79% |

| Genre | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| course | 3 | 28/28 (100%, IC 88%-100%) | 21% | 79% |

# Évaluation QuizTonic, suite `bench-v1:smoke`

> **Juge non exécuté : il est désactivé par défaut (DESIGN C-30) et `--judge` l'active. Ce rapport ne mesure ni la clé exacte ni la fidélité des citations selon le juge.**

- Date : 2026-12-07
- Configuration : `a1e3387f`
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
| Couverture (moyenne) | 79.2 % |
| Taux de rejet en première passe (moyenne) | 20.8 % |
| Tentatives / régénérations / remplacements | 35 / 7 / 0 |
| Latence p50 / p95 | 62.9 s / 94.9 s |
| Coût par question livrée | 0.0044 $ |
| Coût génération / juge / total (comme sans cache) | 0.1220 $ / 0.0000 $ / 0.1220 $ |
| Dépense réelle de ce run | 0.1218 $ |
| Appels de modèle rejoués depuis le cache | 0 / 69 (0.0 %) |

Cache des réponses (DESIGN C-30) : un appel rejoué reprend le coût, les tokens et la durée de l'appel enregistré. Les coûts et latences ci-dessus sont donc ceux du produit sans cache ; seule la dépense réelle baisse.

## Par document

| Document | Langue | Livrées | Tentatives | Rejets 1re passe | Citations valides | Couverture | Coût | Latence | Partiel | Erreur |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-revolution-francaise | fr | 10 / 10 | 12 | 2 | 100.0 % | 90.0 % | 0.0474 $ | 62.9 s | - | - |
| mini-en-vaccines | en | 8 / 8 | 9 | 1 | 100.0 % | 87.5 % | 0.0275 $ | 32.5 s | - | - |
| fiction-fr-archipel-kerstal | fr | 10 / 10 | 14 | 3 | 100.0 % | 60.0 % | 0.0471 $ | 98.5 s | - | - |

## Rejets par raison

| Raison | Total | mini-fr-revolution-francaise | mini-en-vaccines | fiction-fr-archipel-kerstal |
|---|---|---|---|---|
| hard_grid | 5 | 1 | 1 | 3 |
| citation_not_found | 1 | 1 | 0 | 0 |
| distractors_plausible | 1 | 0 | 0 | 1 |

## Rejet au premier passage par difficulté

| Difficulté | Slots initiaux | Rejetés | Taux |
|---|---|---|---|
| hard | 28 | 6 | 21.4 % |

## Rejets par motif et par difficulté

| Motif | hard | Total |
|---|---|---|
| citation_not_found | 1 | 1 |
| distractors_plausible | 1 | 1 |
| hard_grid | 5 | 5 |

## Ancrage des bonnes réponses par difficulté

Une question est ancrée quand au moins la moitié des mots porteurs de sa bonne réponse figurent dans une de ses citations ; entièrement ancrée quand tous y figurent. Une question facile devrait l'être : elle reprend une phrase citée. Une question moyenne reformule, et l'est moins (QUALITY_PHASE §2.3).

| Difficulté | Questions | Ancrées | Entièrement ancrées |
|---|---|---|---|
| hard | 28 | 12 (42.9 %) | 1 (3.6 %) |

## Indicateurs de niveau (gratuits)

Une question moyenne s'établit avec un passage (son voisin qui le chevauche compte avec lui) ; une difficile en combine au moins deux distincts. « Reformulée » : l'énoncé et la bonne réponse ne copient pas plus de 4 mots qui se suivent dans les citations, noms et nombres à part (l'une des quatre voies d'une question moyenne). Les passages ne sont comptés que pour les runs qui les enregistrent (docs/research/DIFFICULTY_LEVELS.md).

| Difficulté | Questions | Un passage | Deux passages distincts ou plus | Reformulées |
|---|---|---|---|---|
| hard | 28 | 0 (0.0 %) | 28 (100.0 %) | 18 (64.3 %) |

## Position de la bonne réponse (réponse unique)

| Position | Questions | Part |
|---|---|---|
| A | 3 | 10.7 % |
| B | 11 | 39.3 % |
| C | 8 | 28.6 % |
| D | 6 | 21.4 % |

Bonne réponse la plus longue : 9 / 28 (32.1 %), égalités comprises.

## Juge (calibré : clé exacte, fidélité)

Juge non exécuté : désactivé par défaut (DESIGN C-30), `--judge` pour l'activer.

## Coût par tâche (génération)

| Tâche | Coût |
|---|---|
| blind | 0.0017 $ |
| embeddings | 0.0003 $ |
| generation | 0.1032 $ |
| verification | 0.0168 $ |

## Tokens par tâche

| Tâche | Entrée | Sortie | Appels | Coût |
|---|---|---|---|---|
| blind | 8340 | 3698 | 5 | 0.0017 $ |
| embeddings | 15028 | 0 | 60 | 0.0003 $ |
| generation | 236573 | 169498 | 35 | 0.1032 $ |
| verification | 67413 | 38065 | 29 | 0.0168 $ |
