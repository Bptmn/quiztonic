# Benchmark bench-v1 1.2.0 : niveau smoke, profil easy-single

## Épinglage

- Profil de requête : `easy-single` (toutes les questions faciles, à réponse unique) ; `compare` et les rejeux refusent de mêler deux profils
- Manifeste : `c9233c107604dd49`, cœur `f650c78e05de4895`, SHA256SUMS `450f055f4a31a899`
- Commit : `f1881641c94b` (modifications non commitées)
- Configuration `e8401df7` : generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`, ocr `google/gemini-3.1-flash-lite`
- Prompts : generation 8d6bcde1eb30, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 6984f819d42d
- Graine des plans : 12 ; juge : non (désactivé par défaut, `--judge` pour l'activer)
- Début : 2026-12-04T18:39:55+00:00 ; dépense 0.039 $ pour un budget de 0.12 $
- Cache des réponses : 0/75 appels de modèle rejoués (0%), coût produit 0.039 $ pour 0.039 $ dépensés
- Ingestion : texte lu `9666e3fa54d5dab4` (3 documents) ; `compare` refuse deux runs dont le texte lu diffère

## Résultats par strate

Livraison globale : 28/28 (100.0%, IC 95 % de Wilson 87.9%-100.0%). Les intervalles par strate ignorent la corrélation entre questions d'un même document : ils sont optimistes (docs/research/BENCHMARK_STRATEGY.md §4).

| Split | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| dev | 3 | 28/28 (100%, IC 88%-100%) | 21% | 80% |

| Langue | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| en | 1 | 8/8 (100%, IC 68%-100%) | 25% | 100% |
| fr | 2 | 20/20 (100%, IC 84%-100%) | 20% | 70% |

| Contamination | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| C0 | 3 | 28/28 (100%, IC 88%-100%) | 21% | 80% |

| Genre | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| course | 3 | 28/28 (100%, IC 88%-100%) | 21% | 80% |

# Évaluation QuizTonic, suite `bench-v1:smoke`

> **Juge non exécuté : il est désactivé par défaut (DESIGN C-30) et `--judge` l'active. Ce rapport ne mesure ni la clé exacte ni la fidélité des citations selon le juge.**

- Date : 2026-12-04
- Configuration : `e8401df7`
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
| Couverture (moyenne) | 80.0 % |
| Taux de rejet en première passe (moyenne) | 21.7 % |
| Tentatives / régénérations / remplacements | 36 / 8 / 0 |
| Latence p50 / p95 | 82.3 s / 90.5 s |
| Coût par question livrée | 0.0014 $ |
| Coût génération / juge / total (comme sans cache) | 0.0393 $ / 0.0000 $ / 0.0393 $ |
| Dépense réelle de ce run | 0.0392 $ |
| Appels de modèle rejoués depuis le cache | 0 / 75 (0.0 %) |

Cache des réponses (DESIGN C-30) : un appel rejoué reprend le coût, les tokens et la durée de l'appel enregistré. Les coûts et latences ci-dessus sont donc ceux du produit sans cache ; seule la dépense réelle baisse.

## Par document

| Document | Langue | Livrées | Tentatives | Rejets 1re passe | Citations valides | Couverture | Coût | Latence | Partiel | Erreur |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-revolution-francaise | fr | 10 / 10 | 14 | 2 | 100.0 % | 80.0 % | 0.0167 $ | 91.5 s | - | - |
| mini-en-vaccines | en | 8 / 8 | 10 | 2 | 100.0 % | 100.0 % | 0.0096 $ | 74.5 s | - | - |
| fiction-fr-archipel-kerstal | fr | 10 / 10 | 12 | 2 | 100.0 % | 60.0 % | 0.0131 $ | 82.3 s | - | - |

## Rejets par raison

| Raison | Total | mini-fr-revolution-francaise | mini-en-vaccines | fiction-fr-archipel-kerstal |
|---|---|---|---|---|
| timeout | 4 | 1 | 2 | 1 |
| distractors_plausible | 2 | 2 | 0 | 0 |
| citation_not_found | 1 | 1 | 0 | 0 |
| duplicate | 1 | 0 | 0 | 1 |

## Rejet au premier passage par difficulté

| Difficulté | Slots initiaux | Rejetés | Taux |
|---|---|---|---|
| easy | 28 | 6 | 21.4 % |

## Rejets par motif et par difficulté

| Motif | easy | Total |
|---|---|---|
| citation_not_found | 1 | 1 |
| distractors_plausible | 2 | 2 |
| duplicate | 1 | 1 |
| timeout | 4 | 4 |

## Position de la bonne réponse (réponse unique)

| Position | Questions | Part |
|---|---|---|
| A | 6 | 21.4 % |
| B | 10 | 35.7 % |
| C | 3 | 10.7 % |
| D | 9 | 32.1 % |

Bonne réponse la plus longue : 8 / 28 (28.6 %), égalités comprises.

## Juge (calibré : clé exacte, fidélité)

Juge non exécuté : désactivé par défaut (DESIGN C-30), `--judge` pour l'activer.

## Coût par tâche (génération)

| Tâche | Coût |
|---|---|
| blind | 0.0011 $ |
| embeddings | 0.0002 $ |
| generation | 0.0278 $ |
| verification | 0.0102 $ |

## Tokens par tâche

| Tâche | Entrée | Sortie | Appels | Coût |
|---|---|---|---|---|
| blind | 5266 | 1877 | 4 | 0.0011 $ |
| embeddings | 12331 | 0 | 67 | 0.0002 $ |
| generation | 130374 | 36660 | 36 | 0.0278 $ |
| verification | 58043 | 29240 | 35 | 0.0102 $ |
