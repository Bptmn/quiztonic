# Benchmark bench-v1 1.2.0 : niveau smoke, profil hard-single

## Épinglage

- Profil de requête : `hard-single` (toutes les questions difficiles, à réponse unique) ; `compare` et les rejeux refusent de mêler deux profils
- Manifeste : `c9233c107604dd49`, cœur `f650c78e05de4895`, SHA256SUMS `450f055f4a31a899`
- Commit : `a841d792199a` (modifications non commitées)
- Configuration `67c733bb` : generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`, ocr `google/gemini-3.1-flash-lite`
- Prompts : generation 7ab801fb1229, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric a59729bf53da
- Graine des plans : 12 ; juge : non (désactivé par défaut, `--judge` pour l'activer)
- Début : 2026-12-07T15:50:48+00:00 ; dépense 0.095 $ pour un budget de 0.17 $
- Cache des réponses : 0/80 appels de modèle rejoués (0%), coût produit 0.095 $ pour 0.095 $ dépensés
- Ingestion : texte lu `9666e3fa54d5dab4` (3 documents) ; `compare` refuse deux runs dont le texte lu diffère

## Résultats par strate

Livraison globale : 28/28 (100.0%, IC 95 % de Wilson 87.9%-100.0%). Les intervalles par strate ignorent la corrélation entre questions d'un même document : ils sont optimistes (docs/research/BENCHMARK_STRATEGY.md §4).

| Split | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| dev | 3 | 28/28 (100%, IC 88%-100%) | 36% | 83% |

| Langue | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| en | 1 | 8/8 (100%, IC 68%-100%) | 50% | 100% |
| fr | 2 | 20/20 (100%, IC 84%-100%) | 30% | 75% |

| Contamination | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| C0 | 3 | 28/28 (100%, IC 88%-100%) | 36% | 83% |

| Genre | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| course | 3 | 28/28 (100%, IC 88%-100%) | 36% | 83% |

# Évaluation QuizTonic, suite `bench-v1:smoke`

> **Juge non exécuté : il est désactivé par défaut (DESIGN C-30) et `--judge` l'active. Ce rapport ne mesure ni la clé exacte ni la fidélité des citations selon le juge.**

- Date : 2026-12-07
- Configuration : `67c733bb`
- Modèles : blind = `deepseek/deepseek-v4-flash-0731`, embeddings = `openai/text-embedding-3-small`, generation = `anthropic/claude-haiku-5.5`, judge = `google/gemini-4-hydrogen`, ocr = `google/gemini-3.1-flash-lite`, verification = `openai/gpt-oss-120b`
- Raisonnement : generation = défaut du modèle, verification = défaut du modèle, judge = défaut du modèle, blind = low, ocr = défaut du modèle
- Prompts : difficulty_rubric = `a59729bf53da`, generation = `7ab801fb1229`, judge = `03b91c2fe417`, verification = `d24dc2fa7f02`
- Juge : non exécuté (désactivé par défaut, `--judge` pour l'activer)

## Synthèse

| Indicateur | Valeur |
|---|---|
| Questions livrées / demandées | 28 / 28 |
| Taux de livraison (global) | 100.0 % |
| Citations valides (moyenne) | 100.0 % |
| Couverture (moyenne) | 83.3 % |
| Taux de rejet en première passe (moyenne) | 36.7 % |
| Tentatives / régénérations / remplacements | 39 / 11 / 0 |
| Latence p50 / p95 | 76.0 s / 90.6 s |
| Coût par question livrée | 0.0034 $ |
| Coût génération / juge / total (comme sans cache) | 0.0949 $ / 0.0000 $ / 0.0949 $ |
| Dépense réelle de ce run | 0.0947 $ |
| Appels de modèle rejoués depuis le cache | 0 / 80 (0.0 %) |

Cache des réponses (DESIGN C-30) : un appel rejoué reprend le coût, les tokens et la durée de l'appel enregistré. Les coûts et latences ci-dessus sont donc ceux du produit sans cache ; seule la dépense réelle baisse.

## Par document

| Document | Langue | Livrées | Tentatives | Rejets 1re passe | Citations valides | Couverture | Coût | Latence | Partiel | Erreur |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-revolution-francaise | fr | 10 / 10 | 14 | 4 | 100.0 % | 80.0 % | 0.0353 $ | 92.3 s | - | - |
| mini-en-vaccines | en | 8 / 8 | 13 | 4 | 100.0 % | 100.0 % | 0.0308 $ | 76.0 s | - | - |
| fiction-fr-archipel-kerstal | fr | 10 / 10 | 12 | 2 | 100.0 % | 70.0 % | 0.0288 $ | 64.1 s | - | - |

## Rejets par raison

| Raison | Total | mini-fr-revolution-francaise | mini-en-vaccines | fiction-fr-archipel-kerstal |
|---|---|---|---|---|
| difficulty_matches | 7 | 2 | 4 | 1 |
| duplicate | 1 | 0 | 0 | 1 |
| hard_one_passage | 1 | 0 | 1 | 0 |
| options_invalid | 1 | 1 | 0 | 0 |
| timeout | 1 | 1 | 0 | 0 |

## Rejet au premier passage par difficulté

| Difficulté | Slots initiaux | Rejetés | Taux |
|---|---|---|---|
| hard | 28 | 10 | 35.7 % |

## Rejets par motif et par difficulté

| Motif | hard | Total |
|---|---|---|
| difficulty_matches | 7 | 7 |
| duplicate | 1 | 1 |
| hard_one_passage | 1 | 1 |
| options_invalid | 1 | 1 |
| timeout | 1 | 1 |

## Ancrage des bonnes réponses par difficulté

Une question est ancrée quand au moins la moitié des mots porteurs de sa bonne réponse figurent dans une de ses citations ; entièrement ancrée quand tous y figurent. Une question facile devrait l'être : elle reprend une phrase citée. Une question moyenne reformule, et l'est moins (QUALITY_PHASE §2.3).

| Difficulté | Questions | Ancrées | Entièrement ancrées |
|---|---|---|---|
| hard | 28 | 11 (39.3 %) | 0 (0.0 %) |

## Indicateurs de niveau (gratuits)

Une question moyenne s'établit avec un passage (son voisin qui le chevauche compte avec lui) ; une difficile en combine au moins deux distincts. « Reformulée » : l'énoncé et la bonne réponse ne copient pas plus de 4 mots qui se suivent dans les citations, noms et nombres à part (l'une des quatre voies d'une question moyenne). Les passages ne sont comptés que pour les runs qui les enregistrent (docs/research/DIFFICULTY_LEVELS.md).

| Difficulté | Questions | Un passage | Deux passages distincts ou plus | Reformulées |
|---|---|---|---|---|
| hard | 28 | 0 (0.0 %) | 28 (100.0 %) | 19 (67.9 %) |

## Position de la bonne réponse (réponse unique)

| Position | Questions | Part |
|---|---|---|
| A | 5 | 17.9 % |
| B | 9 | 32.1 % |
| C | 4 | 14.3 % |
| D | 10 | 35.7 % |

Bonne réponse la plus longue : 11 / 28 (39.3 %), égalités comprises.

## Juge (calibré : clé exacte, fidélité)

Juge non exécuté : désactivé par défaut (DESIGN C-30), `--judge` pour l'activer.

## Coût par tâche (génération)

| Tâche | Coût |
|---|---|
| blind | 0.0011 $ |
| embeddings | 0.0004 $ |
| generation | 0.0702 $ |
| verification | 0.0232 $ |

## Tokens par tâche

| Tâche | Entrée | Sortie | Appels | Coût |
|---|---|---|---|---|
| blind | 5412 | 2437 | 4 | 0.0011 $ |
| embeddings | 18413 | 0 | 69 | 0.0004 $ |
| generation | 209147 | 108619 | 39 | 0.0702 $ |
| verification | 84872 | 51104 | 37 | 0.0232 $ |
