# Benchmark bench-v1 1.2.0 : niveau smoke, profil hard-single

## Épinglage

- Profil de requête : `hard-single` (toutes les questions difficiles, à réponse unique) ; `compare` et les rejeux refusent de mêler deux profils
- Manifeste : `c9233c107604dd49`, cœur `f650c78e05de4895`, SHA256SUMS `450f055f4a31a899`
- Commit : `3da2a20d5d8e` (modifications non commitées)
- Configuration `44748ea0` : generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`, ocr `google/gemini-3.1-flash-lite`
- Prompts : generation e0316dd957a7, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 64212bacd2cd
- Graine des plans : 12 ; juge : non (désactivé par défaut, `--judge` pour l'activer)
- Début : 2026-12-07T12:29:11+00:00 ; dépense 0.085 $ pour un budget de 0.20 $
- Cache des réponses : 0/71 appels de modèle rejoués (0%), coût produit 0.085 $ pour 0.085 $ dépensés
- Ingestion : texte lu `9666e3fa54d5dab4` (3 documents) ; `compare` refuse deux runs dont le texte lu diffère

## Résultats par strate

Livraison globale : 28/28 (100.0%, IC 95 % de Wilson 87.9%-100.0%). Les intervalles par strate ignorent la corrélation entre questions d'un même document : ils sont optimistes (docs/research/BENCHMARK_STRATEGY.md §4).

| Split | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| dev | 3 | 28/28 (100%, IC 88%-100%) | 14% | 83% |

| Langue | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| en | 1 | 8/8 (100%, IC 68%-100%) | 12% | 100% |
| fr | 2 | 20/20 (100%, IC 84%-100%) | 15% | 75% |

| Contamination | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| C0 | 3 | 28/28 (100%, IC 88%-100%) | 14% | 83% |

| Genre | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| course | 3 | 28/28 (100%, IC 88%-100%) | 14% | 83% |

# Évaluation QuizTonic, suite `bench-v1:smoke`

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
| Questions livrées / demandées | 28 / 28 |
| Taux de livraison (global) | 100.0 % |
| Citations valides (moyenne) | 100.0 % |
| Couverture (moyenne) | 83.3 % |
| Taux de rejet en première passe (moyenne) | 14.2 % |
| Tentatives / régénérations / remplacements | 33 / 5 / 0 |
| Latence p50 / p95 | 69.6 s / 114.8 s |
| Coût par question livrée | 0.0030 $ |
| Coût génération / juge / total (comme sans cache) | 0.0853 $ / 0.0000 $ / 0.0853 $ |
| Dépense réelle de ce run | 0.0852 $ |
| Appels de modèle rejoués depuis le cache | 0 / 71 (0.0 %) |

Cache des réponses (DESIGN C-30) : un appel rejoué reprend le coût, les tokens et la durée de l'appel enregistré. Les coûts et latences ci-dessus sont donc ceux du produit sans cache ; seule la dépense réelle baisse.

## Par document

| Document | Langue | Livrées | Tentatives | Rejets 1re passe | Citations valides | Couverture | Coût | Latence | Partiel | Erreur |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-revolution-francaise | fr | 10 / 10 | 14 | 3 | 100.0 % | 90.0 % | 0.0409 $ | 119.8 s | - | - |
| mini-en-vaccines | en | 8 / 8 | 9 | 1 | 100.0 % | 100.0 % | 0.0215 $ | 40.4 s | - | - |
| fiction-fr-archipel-kerstal | fr | 10 / 10 | 10 | 0 | 100.0 % | 60.0 % | 0.0229 $ | 69.6 s | - | - |

## Rejets par raison

| Raison | Total | mini-fr-revolution-francaise | mini-en-vaccines | fiction-fr-archipel-kerstal |
|---|---|---|---|---|
| citation_not_found | 1 | 0 | 1 | 0 |
| difficulty_matches | 1 | 1 | 0 | 0 |
| distractors_plausible | 1 | 1 | 0 | 0 |
| key_exact | 1 | 1 | 0 | 0 |
| options_invalid | 1 | 1 | 0 | 0 |

## Rejet au premier passage par difficulté

| Difficulté | Slots initiaux | Rejetés | Taux |
|---|---|---|---|
| hard | 28 | 4 | 14.3 % |

## Rejets par motif et par difficulté

| Motif | hard | Total |
|---|---|---|
| citation_not_found | 1 | 1 |
| difficulty_matches | 1 | 1 |
| distractors_plausible | 1 | 1 |
| key_exact | 1 | 1 |
| options_invalid | 1 | 1 |

## Ancrage des bonnes réponses par difficulté

Une question est ancrée quand au moins la moitié des mots porteurs de sa bonne réponse figurent dans une de ses citations ; entièrement ancrée quand tous y figurent. Une question facile devrait l'être : elle reprend une phrase citée. Une question moyenne reformule, et l'est moins (QUALITY_PHASE §2.3).

| Difficulté | Questions | Ancrées | Entièrement ancrées |
|---|---|---|---|
| hard | 28 | 10 (35.7 %) | 0 (0.0 %) |

## Indicateurs de niveau (gratuits)

Une question moyenne s'établit avec un passage (son voisin qui le chevauche compte avec lui) ; une difficile en combine au moins deux distincts. « Reformulée » : l'énoncé et la bonne réponse ne copient pas plus de 4 mots qui se suivent dans les citations, noms et nombres à part (l'une des quatre voies d'une question moyenne). Les passages ne sont comptés que pour les runs qui les enregistrent (docs/research/DIFFICULTY_LEVELS.md).

| Difficulté | Questions | Un passage | Deux passages distincts ou plus | Reformulées |
|---|---|---|---|---|
| hard | 28 | 0 (0.0 %) | 28 (100.0 %) | 16 (57.1 %) |

## Position de la bonne réponse (réponse unique)

| Position | Questions | Part |
|---|---|---|
| A | 5 | 17.9 % |
| B | 7 | 25.0 % |
| C | 7 | 25.0 % |
| D | 9 | 32.1 % |

Bonne réponse la plus longue : 14 / 28 (50.0 %), égalités comprises.

## Juge (calibré : clé exacte, fidélité)

Juge non exécuté : désactivé par défaut (DESIGN C-30), `--judge` pour l'activer.

## Coût par tâche (génération)

| Tâche | Coût |
|---|---|
| blind | 0.0023 $ |
| embeddings | 0.0003 $ |
| generation | 0.0626 $ |
| verification | 0.0200 $ |

## Tokens par tâche

| Tâche | Entrée | Sortie | Appels | Coût |
|---|---|---|---|---|
| blind | 10873 | 4600 | 7 | 0.0023 $ |
| embeddings | 16962 | 0 | 62 | 0.0003 $ |
| generation | 165262 | 98035 | 33 | 0.0626 $ |
| verification | 72354 | 41237 | 31 | 0.0200 $ |
