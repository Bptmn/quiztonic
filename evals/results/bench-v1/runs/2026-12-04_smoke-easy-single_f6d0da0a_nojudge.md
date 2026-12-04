# Benchmark bench-v1 1.2.0 : niveau smoke, profil easy-single

## Épinglage

- Profil de requête : `easy-single` (toutes les questions faciles, à réponse unique) ; `compare` et les rejeux refusent de mêler deux profils
- Manifeste : `c9233c107604dd49`, cœur `f650c78e05de4895`, SHA256SUMS `450f055f4a31a899`
- Commit : `63d50cde1e55`
- Configuration `f6d0da0a` : generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`, ocr `google/gemini-3.1-flash-lite`
- Prompts : generation 8d6bcde1eb30, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 6984f819d42d
- Graine des plans : 12 ; juge : non (désactivé par défaut, `--judge` pour l'activer)
- Début : 2026-12-04T16:05:40+00:00 ; dépense 0.028 $ pour un budget de 0.15 $
- Cache des réponses : 12/71 appels de modèle rejoués (17%), coût produit 0.032 $ pour 0.028 $ dépensés
- Ingestion : texte lu `9666e3fa54d5dab4` (3 documents) ; `compare` refuse deux runs dont le texte lu diffère

## Résultats par strate

Livraison globale : 28/28 (100.0%, IC 95 % de Wilson 87.9%-100.0%). Les intervalles par strate ignorent la corrélation entre questions d'un même document : ils sont optimistes (docs/research/BENCHMARK_STRATEGY.md §4).

| Split | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| dev | 3 | 28/28 (100%, IC 88%-100%) | 18% | 82% |

| Langue | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| en | 1 | 8/8 (100%, IC 68%-100%) | 12% | 88% |
| fr | 2 | 20/20 (100%, IC 84%-100%) | 20% | 80% |

| Contamination | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| C0 | 3 | 28/28 (100%, IC 88%-100%) | 18% | 82% |

| Genre | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| course | 3 | 28/28 (100%, IC 88%-100%) | 18% | 82% |

# Évaluation QuizTonic, suite `bench-v1:smoke`

> **Juge non exécuté : il est désactivé par défaut (DESIGN C-30) et `--judge` l'active. Ce rapport ne mesure ni la clé exacte ni la fidélité des citations selon le juge.**

- Date : 2026-12-04
- Configuration : `f6d0da0a`
- Modèles : blind = `deepseek/deepseek-v4-flash-0731`, embeddings = `openai/text-embedding-3-small`, generation = `anthropic/claude-haiku-5.5`, judge = `google/gemini-4-hydrogen`, ocr = `google/gemini-3.1-flash-lite`, verification = `openai/gpt-oss-120b`
- Raisonnement : generation = défaut du modèle, verification = défaut du modèle, judge = défaut du modèle, blind = low, ocr = défaut du modèle
- Prompts : difficulty_rubric = `6984f819d42d`, generation = `8d6bcde1eb30`, judge = `03b91c2fe417`, verification = `d24dc2fa7f02`
- Juge : non exécuté (désactivé par défaut, `--judge` pour l'activer)

## Synthèse

| Indicateur | Valeur |
|---|---|
| Questions livrées / demandées | 28 / 28 |
| Taux de livraison (global) | 100.0 % |
| Citations valides (moyenne) | 100.0 % |
| Couverture (moyenne) | 82.5 % |
| Taux de rejet en première passe (moyenne) | 17.5 % |
| Tentatives / régénérations / remplacements | 33 / 5 / 0 |
| Latence p50 / p95 | 20.6 s / 23.3 s (appels rejoués à leur durée enregistrée) |
| Coût par question livrée | 0.0012 $ |
| Coût génération / juge / total (comme sans cache) | 0.0322 $ / 0.0000 $ / 0.0322 $ |
| Dépense réelle de ce run | 0.0282 $ |
| Appels de modèle rejoués depuis le cache | 12 / 71 (16.9 %) |

Cache des réponses (DESIGN C-30) : un appel rejoué reprend le coût, les tokens et la durée de l'appel enregistré. Les coûts et latences ci-dessus sont donc ceux du produit sans cache ; seule la dépense réelle baisse.

## Par document

| Document | Langue | Livrées | Tentatives | Rejets 1re passe | Citations valides | Couverture | Coût | Latence | Partiel | Erreur |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-revolution-francaise | fr | 10 / 10 | 11 | 1 | 100.0 % | 90.0 % | 0.0122 $ | 20.6 s | - | - |
| mini-en-vaccines | en | 8 / 8 | 9 | 1 | 100.0 % | 87.5 % | 0.0083 $ | 13.8 s | - | - |
| fiction-fr-archipel-kerstal | fr | 10 / 10 | 13 | 3 | 100.0 % | 70.0 % | 0.0118 $ | 23.6 s | - | - |

## Rejets par raison

| Raison | Total | mini-fr-revolution-francaise | mini-en-vaccines | fiction-fr-archipel-kerstal |
|---|---|---|---|---|
| distractors_plausible | 3 | 1 | 1 | 1 |
| duplicate | 2 | 0 | 0 | 2 |
| key_exact | 1 | 0 | 1 | 0 |

## Rejet au premier passage par difficulté

| Difficulté | Slots initiaux | Rejetés | Taux |
|---|---|---|---|
| easy | 28 | 5 | 17.9 % |

## Rejets par motif et par difficulté

| Motif | easy | Total |
|---|---|---|
| distractors_plausible | 3 | 3 |
| duplicate | 2 | 2 |
| key_exact | 1 | 1 |

## Position de la bonne réponse (réponse unique)

| Position | Questions | Part |
|---|---|---|
| A | 4 | 14.3 % |
| B | 6 | 21.4 % |
| C | 8 | 28.6 % |
| D | 10 | 35.7 % |

Bonne réponse la plus longue : 10 / 28 (35.7 %), égalités comprises.

## Juge (calibré : clé exacte, fidélité)

Juge non exécuté : désactivé par défaut (DESIGN C-30), `--judge` pour l'activer.

## Coût par tâche (génération)

| Tâche | Coût |
|---|---|
| blind | 0.0010 $ |
| embeddings | 0.0002 $ |
| generation | 0.0154 $ |
| verification | 0.0156 $ |

## Tokens par tâche

| Tâche | Entrée | Sortie | Appels | Coût |
|---|---|---|---|---|
| blind | 7020 | 2118 | 5 | 0.0010 $ |
| embeddings | 11945 | 0 | 66 | 0.0002 $ |
| generation | 107176 | 14753 | 33 | 0.0154 $ |
| verification | 61130 | 32417 | 33 | 0.0156 $ |
