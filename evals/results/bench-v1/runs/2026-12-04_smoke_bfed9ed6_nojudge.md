# Benchmark bench-v1 1.2.0 : niveau smoke

## Épinglage

- Manifeste : `c9233c107604dd49`, cœur `f650c78e05de4895`, SHA256SUMS `450f055f4a31a899`
- Commit : `9dccb9560b60` (modifications non commitées)
- Configuration `bfed9ed6` : generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`
- Prompts : generation 8d6bcde1eb30, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 6984f819d42d
- Graine des plans : 12 ; juge : non (désactivé par défaut, `--judge` pour l'activer)
- Début : 2026-12-04T11:58:15+00:00 ; dépense 0.044 $ pour un budget de 0.15 $
- Cache des réponses : 2/48 appels de modèle rejoués (4%), coût produit 0.046 $ pour 0.044 $ dépensés
- Ingestion : texte lu `9666e3fa54d5dab4` (3 documents) ; `compare` refuse deux runs dont le texte lu diffère

## Résultats par strate

Livraison globale : 27/28 (96.4%, IC 95 % de Wilson 82.3%-99.4%). Les intervalles par strate ignorent la corrélation entre questions d'un même document : ils sont optimistes (docs/research/BENCHMARK_STRATEGY.md §4).

| Split | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| dev | 3 | 27/28 (96%, IC 82%-99%) | 11% | 97% |

| Langue | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| en | 1 | 8/8 (100%, IC 68%-100%) | 25% | 100% |
| fr | 2 | 19/20 (95%, IC 76%-99%) | 5% | 95% |

| Contamination | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| C0 | 3 | 27/28 (96%, IC 82%-99%) | 11% | 97% |

| Genre | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| course | 3 | 27/28 (96%, IC 82%-99%) | 11% | 97% |

# Évaluation QuizTonic, suite `bench-v1:smoke`

> **Juge non exécuté : il est désactivé par défaut (DESIGN C-30) et `--judge` l'active. Ce rapport ne mesure ni la clé exacte ni la fidélité des citations selon le juge.**

- Date : 2026-12-04
- Configuration : `bfed9ed6`
- Modèles : blind = `deepseek/deepseek-v4-flash-0731`, embeddings = `openai/text-embedding-3-small`, generation = `anthropic/claude-haiku-5.5`, judge = `google/gemini-4-hydrogen`, verification = `openai/gpt-oss-120b`
- Raisonnement : generation = défaut du modèle, verification = défaut du modèle, judge = défaut du modèle, blind = low
- Prompts : difficulty_rubric = `6984f819d42d`, generation = `8d6bcde1eb30`, judge = `03b91c2fe417`, verification = `d24dc2fa7f02`
- Juge : non exécuté (désactivé par défaut, `--judge` pour l'activer)

## Synthèse

| Indicateur | Valeur |
|---|---|
| Questions livrées / demandées | 27 / 28 |
| Taux de livraison (global) | 96.4 % |
| Citations valides (moyenne) | 100.0 % |
| Couverture (moyenne) | 96.7 % |
| Taux de rejet en première passe (moyenne) | 11.7 % |
| Tentatives / régénérations / remplacements | 32 / 4 / 0 |
| Latence p50 / p95 | 101.9 s / 118.2 s (appels rejoués à leur durée enregistrée) |
| Coût par question livrée | 0.0017 $ |
| Coût génération / juge / total (comme sans cache) | 0.0458 $ / 0.0000 $ / 0.0458 $ |
| Dépense réelle de ce run | 0.0443 $ |
| Appels de modèle rejoués depuis le cache | 2 / 48 (4.2 %) |

Cache des réponses (DESIGN C-30) : un appel rejoué reprend le coût, les tokens et la durée de l'appel enregistré. Les coûts et latences ci-dessus sont donc ceux du produit sans cache ; seule la dépense réelle baisse.

## Par document

| Document | Langue | Livrées | Tentatives | Rejets 1re passe | Citations valides | Couverture | Coût | Latence | Partiel | Erreur |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-revolution-francaise | fr | 9 / 10 | 12 | 1 | 100.0 % | 100.0 % | 0.0174 $ | 120.0 s | deadline_exceeded | - |
| mini-en-vaccines | en | 8 / 8 | 10 | 2 | 100.0 % | 100.0 % | 0.0142 $ | 101.9 s | - | - |
| fiction-fr-archipel-kerstal | fr | 10 / 10 | 10 | 0 | 100.0 % | 90.0 % | 0.0142 $ | 45.5 s | - | - |

## Rejets par raison

| Raison | Total | mini-fr-revolution-francaise | mini-en-vaccines | fiction-fr-archipel-kerstal |
|---|---|---|---|---|
| timeout | 2 | 1 | 1 | 0 |
| difficulty_matches | 1 | 0 | 1 | 0 |
| distractors_plausible | 1 | 1 | 0 | 0 |
| options_invalid | 1 | 1 | 0 | 0 |

## Rejet au premier passage par difficulté

| Difficulté | Slots initiaux | Rejetés | Taux |
|---|---|---|---|
| easy | 8 | 0 | 0.0 % |
| medium | 13 | 1 | 7.7 % |
| hard | 7 | 2 | 28.6 % |

## Rejets par motif et par difficulté

| Motif | medium | hard | Total |
|---|---|---|---|
| difficulty_matches | 0 | 1 | 1 |
| distractors_plausible | 0 | 1 | 1 |
| options_invalid | 0 | 1 | 1 |
| timeout | 1 | 1 | 2 |

## Position de la bonne réponse (réponse unique)

| Position | Questions | Part |
|---|---|---|
| A | 1 | 5.3 % |
| B | 7 | 36.8 % |
| C | 5 | 26.3 % |
| D | 6 | 31.6 % |

Bonne réponse la plus longue : 8 / 19 (42.1 %), égalités comprises.

## Juge (calibré : clé exacte, fidélité)

Juge non exécuté : désactivé par défaut (DESIGN C-30), `--judge` pour l'activer.

## Coût par tâche (génération)

| Tâche | Coût |
|---|---|
| blind | 0.0014 $ |
| embeddings | 0.0003 $ |
| generation | 0.0301 $ |
| verification | 0.0140 $ |

## Tokens par tâche

| Tâche | Entrée | Sortie | Appels | Coût |
|---|---|---|---|---|
| blind | 7091 | 2430 | 5 | 0.0014 $ |
| embeddings | 13317 | 0 | 61 | 0.0003 $ |
| generation | 61842 | 50005 | 12 | 0.0301 $ |
| verification | 58139 | 33073 | 29 | 0.0140 $ |
