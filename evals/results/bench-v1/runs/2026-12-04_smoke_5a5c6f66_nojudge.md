# Benchmark bench-v1 1.2.0 : niveau smoke

## Épinglage

- Manifeste : `c9233c107604dd49`, cœur `f650c78e05de4895`, SHA256SUMS `450f055f4a31a899`
- Commit : `9dccb9560b60` (modifications non commitées)
- Configuration `5a5c6f66` : generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`
- Prompts : generation 8d6bcde1eb30, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 6984f819d42d
- Graine des plans : 12 ; juge : non (désactivé par défaut, `--judge` pour l'activer)
- Début : 2026-12-04T12:03:05+00:00 ; dépense 0.033 $ pour un budget de 0.15 $
- Cache des réponses : 8/50 appels de modèle rejoués (16%), coût produit 0.036 $ pour 0.033 $ dépensés
- Ingestion : texte lu `9666e3fa54d5dab4` (3 documents) ; `compare` refuse deux runs dont le texte lu diffère

## Résultats par strate

Livraison globale : 28/28 (100.0%, IC 95 % de Wilson 87.9%-100.0%). Les intervalles par strate ignorent la corrélation entre questions d'un même document : ils sont optimistes (docs/research/BENCHMARK_STRATEGY.md §4).

| Split | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| dev | 3 | 28/28 (100%, IC 88%-100%) | 7% | 97% |

| Langue | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| en | 1 | 8/8 (100%, IC 68%-100%) | 12% | 100% |
| fr | 2 | 20/20 (100%, IC 84%-100%) | 5% | 95% |

| Contamination | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| C0 | 3 | 28/28 (100%, IC 88%-100%) | 7% | 97% |

| Genre | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| course | 3 | 28/28 (100%, IC 88%-100%) | 7% | 97% |

# Évaluation QuizTonic, suite `bench-v1:smoke`

> **Juge non exécuté : il est désactivé par défaut (DESIGN C-30) et `--judge` l'active. Ce rapport ne mesure ni la clé exacte ni la fidélité des citations selon le juge.**

- Date : 2026-12-04
- Configuration : `5a5c6f66`
- Modèles : blind = `deepseek/deepseek-v4-flash-0731`, embeddings = `openai/text-embedding-3-small`, generation = `anthropic/claude-haiku-5.5`, judge = `google/gemini-4-hydrogen`, verification = `openai/gpt-oss-120b`
- Raisonnement : generation = défaut du modèle, verification = défaut du modèle, judge = défaut du modèle, blind = low
- Prompts : difficulty_rubric = `6984f819d42d`, generation = `8d6bcde1eb30`, judge = `03b91c2fe417`, verification = `d24dc2fa7f02`
- Juge : non exécuté (désactivé par défaut, `--judge` pour l'activer)

## Synthèse

| Indicateur | Valeur |
|---|---|
| Questions livrées / demandées | 28 / 28 |
| Taux de livraison (global) | 100.0 % |
| Citations valides (moyenne) | 100.0 % |
| Couverture (moyenne) | 96.7 % |
| Taux de rejet en première passe (moyenne) | 7.5 % |
| Tentatives / régénérations / remplacements | 30 / 2 / 0 |
| Latence p50 / p95 | 32.2 s / 36.1 s (appels rejoués à leur durée enregistrée) |
| Coût par question livrée | 0.0013 $ |
| Coût génération / juge / total (comme sans cache) | 0.0364 $ / 0.0000 $ / 0.0364 $ |
| Dépense réelle de ce run | 0.0326 $ |
| Appels de modèle rejoués depuis le cache | 8 / 50 (16.0 %) |

Cache des réponses (DESIGN C-30) : un appel rejoué reprend le coût, les tokens et la durée de l'appel enregistré. Les coûts et latences ci-dessus sont donc ceux du produit sans cache ; seule la dépense réelle baisse.

## Par document

| Document | Langue | Livrées | Tentatives | Rejets 1re passe | Citations valides | Couverture | Coût | Latence | Partiel | Erreur |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-revolution-francaise | fr | 10 / 10 | 10 | 0 | 100.0 % | 100.0 % | 0.0120 $ | 32.2 s | - | - |
| mini-en-vaccines | en | 8 / 8 | 9 | 1 | 100.0 % | 100.0 % | 0.0096 $ | 26.7 s | - | - |
| fiction-fr-archipel-kerstal | fr | 10 / 10 | 11 | 1 | 100.0 % | 90.0 % | 0.0148 $ | 36.6 s | - | - |

## Rejets par raison

| Raison | Total | mini-fr-revolution-francaise | mini-en-vaccines | fiction-fr-archipel-kerstal |
|---|---|---|---|---|
| difficulty_matches | 1 | 0 | 1 | 0 |
| distractors_plausible | 1 | 0 | 1 | 0 |
| key_invalid | 1 | 0 | 0 | 1 |

## Rejet au premier passage par difficulté

| Difficulté | Slots initiaux | Rejetés | Taux |
|---|---|---|---|
| easy | 8 | 1 | 12.5 % |
| medium | 13 | 0 | 0.0 % |
| hard | 7 | 1 | 14.3 % |

## Rejets par motif et par difficulté

| Motif | easy | hard | Total |
|---|---|---|---|
| difficulty_matches | 0 | 1 | 1 |
| distractors_plausible | 0 | 1 | 1 |
| key_invalid | 1 | 0 | 1 |

## Position de la bonne réponse (réponse unique)

| Position | Questions | Part |
|---|---|---|
| A | 2 | 10.0 % |
| B | 5 | 25.0 % |
| C | 7 | 35.0 % |
| D | 6 | 30.0 % |

Bonne réponse la plus longue : 6 / 20 (30.0 %), égalités comprises.

## Juge (calibré : clé exacte, fidélité)

Juge non exécuté : désactivé par défaut (DESIGN C-30), `--judge` pour l'activer.

## Coût par tâche (génération)

| Tâche | Coût |
|---|---|
| blind | 0.0013 $ |
| embeddings | 0.0003 $ |
| generation | 0.0207 $ |
| verification | 0.0142 $ |

## Tokens par tâche

| Tâche | Entrée | Sortie | Appels | Coût |
|---|---|---|---|---|
| blind | 6941 | 2386 | 5 | 0.0013 $ |
| embeddings | 12883 | 0 | 60 | 0.0003 $ |
| generation | 69481 | 35211 | 16 | 0.0207 $ |
| verification | 61025 | 30848 | 29 | 0.0142 $ |
