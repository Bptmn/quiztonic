# Benchmark bench-v1 1.2.0 : niveau smoke, profil hard-single

## Épinglage

- Profil de requête : `hard-single` (toutes les questions difficiles, à réponse unique) ; `compare` et les rejeux refusent de mêler deux profils
- Manifeste : `c9233c107604dd49`, cœur `f650c78e05de4895`, SHA256SUMS `450f055f4a31a899`
- Commit : `fd66ca00ebce` (modifications non commitées)
- Configuration `fb1649a4` : generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`, ocr `google/gemini-3.1-flash-lite`
- Prompts : generation 7ab801fb1229, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 64212bacd2cd
- Graine des plans : 12 ; juge : non (désactivé par défaut, `--judge` pour l'activer)
- Début : 2026-12-07T18:34:42+00:00 ; dépense 0.091 $ pour un budget de 0.15 $
- Cache des réponses : 0/80 appels de modèle rejoués (0%), coût produit 0.091 $ pour 0.091 $ dépensés
- Ingestion : texte lu `9666e3fa54d5dab4` (3 documents) ; `compare` refuse deux runs dont le texte lu diffère

## Résultats par strate

Livraison globale : 25/28 (89.3%, IC 95 % de Wilson 72.8%-96.3%). Les intervalles par strate ignorent la corrélation entre questions d'un même document : ils sont optimistes (docs/research/BENCHMARK_STRATEGY.md §4).

| Split | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| dev | 3 | 25/28 (89%, IC 73%-96%) | 25% | 85% |

| Langue | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| en | 1 | 8/8 (100%, IC 68%-100%) | 25% | 100% |
| fr | 2 | 17/20 (85%, IC 64%-95%) | 25% | 77% |

| Contamination | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| C0 | 3 | 25/28 (89%, IC 73%-96%) | 25% | 85% |

| Genre | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| course | 3 | 25/28 (89%, IC 73%-96%) | 25% | 85% |

# Évaluation QuizTonic, suite `bench-v1:smoke`

> **Juge non exécuté : il est désactivé par défaut (DESIGN C-30) et `--judge` l'active. Ce rapport ne mesure ni la clé exacte ni la fidélité des citations selon le juge.**

- Date : 2026-12-07
- Configuration : `fb1649a4`
- Modèles : blind = `deepseek/deepseek-v4-flash-0731`, embeddings = `openai/text-embedding-3-small`, generation = `anthropic/claude-haiku-5.5`, judge = `google/gemini-4-hydrogen`, ocr = `google/gemini-3.1-flash-lite`, verification = `openai/gpt-oss-120b`
- Raisonnement : generation = défaut du modèle, verification = défaut du modèle, judge = défaut du modèle, blind = low, ocr = défaut du modèle
- Prompts : difficulty_rubric = `64212bacd2cd`, generation = `7ab801fb1229`, judge = `03b91c2fe417`, verification = `d24dc2fa7f02`
- Juge : non exécuté (désactivé par défaut, `--judge` pour l'activer)

## Synthèse

| Indicateur | Valeur |
|---|---|
| Questions livrées / demandées | 25 / 28 |
| Taux de livraison (global) | 89.3 % |
| Citations valides (moyenne) | 100.0 % |
| Couverture (moyenne) | 84.7 % |
| Taux de rejet en première passe (moyenne) | 25.0 % |
| Tentatives / régénérations / remplacements | 38 / 10 / 0 |
| Latence p50 / p95 | 120.0 s / 120.0 s |
| Coût par question livrée | 0.0037 $ |
| Coût génération / juge / total (comme sans cache) | 0.0913 $ / 0.0000 $ / 0.0913 $ |
| Dépense réelle de ce run | 0.0911 $ |
| Appels de modèle rejoués depuis le cache | 0 / 80 (0.0 %) |

Cache des réponses (DESIGN C-30) : un appel rejoué reprend le coût, les tokens et la durée de l'appel enregistré. Les coûts et latences ci-dessus sont donc ceux du produit sans cache ; seule la dépense réelle baisse.

## Par document

| Document | Langue | Livrées | Tentatives | Rejets 1re passe | Citations valides | Couverture | Coût | Latence | Partiel | Erreur |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-revolution-francaise | fr | 8 / 10 | 14 | 3 | 100.0 % | 87.5 % | 0.0365 $ | 120.0 s | deadline_exceeded | - |
| mini-en-vaccines | en | 8 / 8 | 10 | 2 | 100.0 % | 100.0 % | 0.0225 $ | 86.6 s | - | - |
| fiction-fr-archipel-kerstal | fr | 9 / 10 | 14 | 2 | 100.0 % | 66.7 % | 0.0323 $ | 120.0 s | deadline_exceeded | - |

## Rejets par raison

| Raison | Total | mini-fr-revolution-francaise | mini-en-vaccines | fiction-fr-archipel-kerstal |
|---|---|---|---|---|
| timeout | 5 | 3 | 1 | 1 |
| citation_not_found | 3 | 1 | 0 | 2 |
| difficulty_matches | 2 | 2 | 0 | 0 |
| distractors_plausible | 2 | 0 | 1 | 1 |
| duplicate | 1 | 0 | 0 | 1 |

## Rejet au premier passage par difficulté

| Difficulté | Slots initiaux | Rejetés | Taux |
|---|---|---|---|
| hard | 28 | 7 | 25.0 % |

## Rejets par motif et par difficulté

| Motif | hard | Total |
|---|---|---|
| citation_not_found | 3 | 3 |
| difficulty_matches | 2 | 2 |
| distractors_plausible | 2 | 2 |
| duplicate | 1 | 1 |
| timeout | 5 | 5 |

## Ancrage des bonnes réponses par difficulté

Une question est ancrée quand au moins la moitié des mots porteurs de sa bonne réponse figurent dans une de ses citations ; entièrement ancrée quand tous y figurent. Une question facile devrait l'être : elle reprend une phrase citée. Une question moyenne reformule, et l'est moins (QUALITY_PHASE §2.3).

| Difficulté | Questions | Ancrées | Entièrement ancrées |
|---|---|---|---|
| hard | 25 | 9 (36.0 %) | 1 (4.0 %) |

## Indicateurs de niveau (gratuits)

Une question moyenne s'établit avec un passage (son voisin qui le chevauche compte avec lui) ; une difficile en combine au moins deux distincts. « Reformulée » : l'énoncé et la bonne réponse ne copient pas plus de 4 mots qui se suivent dans les citations, noms et nombres à part (l'une des quatre voies d'une question moyenne). Les passages ne sont comptés que pour les runs qui les enregistrent (docs/research/DIFFICULTY_LEVELS.md).

| Difficulté | Questions | Un passage | Deux passages distincts ou plus | Reformulées |
|---|---|---|---|---|
| hard | 25 | 0 (0.0 %) | 25 (100.0 %) | 15 (60.0 %) |

## Position de la bonne réponse (réponse unique)

| Position | Questions | Part |
|---|---|---|
| A | 2 | 8.0 % |
| B | 14 | 56.0 % |
| C | 3 | 12.0 % |
| D | 6 | 24.0 % |

Bonne réponse la plus longue : 8 / 25 (32.0 %), égalités comprises.

## Juge (calibré : clé exacte, fidélité)

Juge non exécuté : désactivé par défaut (DESIGN C-30), `--judge` pour l'activer.

## Coût par tâche (génération)

| Tâche | Coût |
|---|---|
| blind | 0.0019 $ |
| embeddings | 0.0004 $ |
| generation | 0.0733 $ |
| verification | 0.0157 $ |

## Tokens par tâche

| Tâche | Entrée | Sortie | Appels | Coût |
|---|---|---|---|---|
| blind | 8077 | 3830 | 7 | 0.0019 $ |
| embeddings | 17683 | 0 | 64 | 0.0004 $ |
| generation | 217544 | 113723 | 38 | 0.0733 $ |
| verification | 75289 | 38639 | 35 | 0.0157 $ |
