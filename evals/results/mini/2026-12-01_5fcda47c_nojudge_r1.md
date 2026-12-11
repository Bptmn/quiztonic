# Évaluation QuizTonic, suite `mini`

> **Juge non calibré : aucun jeu d'étiquettes humaines ne l'a encore validé, ses taux sont indicatifs et ne constituent pas un critère de sortie.**

- Date : 2026-12-01
- Configuration : `5fcda47c`
- Modèles : embeddings = `openai/text-embedding-3-small`, generation = `anthropic/claude-haiku-5.5`, judge = `google/gemini-4-hydrogen`, verification = `openai/gpt-6-luna`
- Raisonnement : generation = défaut du modèle, verification = défaut du modèle, judge = défaut du modèle
- Prompts : difficulty_rubric = `6984f819d42d`, generation = `18ac5c99a5c0`, judge = `03b91c2fe417`, verification = `d24dc2fa7f02`
- Juge calibré : non

## Synthèse

| Indicateur | Valeur |
|---|---|
| Questions livrées / demandées | 34 / 36 |
| Taux de livraison (global) | 94.4 % |
| Citations valides (moyenne) | 100.0 % |
| Couverture (moyenne) | 82.5 % |
| Taux de rejet en première passe (moyenne) | 38.8 % |
| Tentatives / régénérations / remplacements | 58 / 19 / 3 |
| Latence p50 / p95 | 73.4 s / 82.4 s |
| Coût par question livrée | 0.0030 $ |
| Coût génération / juge / total | 0.1037 $ / 0.0000 $ / 0.1037 $ |

## Par document

| Document | Langue | Livrées | Tentatives | Rejets 1re passe | Citations valides | Couverture | Coût | Latence | Partiel | Erreur |
|---|---|---|---|---|---|---|---|---|---|---|
| revolution-francaise | fr | 10 / 10 | 13 | 2 | 100.0 % | 80.0 % | 0.0233 $ | 65.3 s | - | - |
| plate-tectonics | en | 8 / 10 | 20 | 6 | 100.0 % | 75.0 % | 0.0354 $ | 82.5 s | budget_exhausted | - |
| photosynthese | fr | 8 / 8 | 12 | 3 | 100.0 % | 87.5 % | 0.0221 $ | 55.3 s | - | - |
| how-vaccines-work | en | 8 / 8 | 13 | 3 | 100.0 % | 87.5 % | 0.0229 $ | 81.4 s | - | - |

## Rejets par raison

| Raison | Total | revolution-francaise | plate-tectonics | photosynthese | how-vaccines-work |
|---|---|---|---|---|---|
| difficulty_matches | 16 | 2 | 8 | 1 | 5 |
| distractors_plausible | 12 | 1 | 6 | 3 | 2 |
| key_exact | 2 | 1 | 1 | 0 | 0 |
| faithfulness | 1 | 1 | 0 | 0 | 0 |

## Rejet au premier passage par difficulté

| Difficulté | Slots initiaux | Rejetés | Taux |
|---|---|---|---|
| easy | 9 | 1 | 11.1 % |
| medium | 18 | 7 | 38.9 % |
| hard | 9 | 6 | 66.7 % |

## Rejets par motif et par difficulté

| Motif | easy | medium | hard | Total |
|---|---|---|---|---|
| difficulty_matches | 0 | 4 | 12 | 16 |
| distractors_plausible | 1 | 6 | 5 | 12 |
| faithfulness | 0 | 1 | 0 | 1 |
| key_exact | 0 | 1 | 1 | 2 |

## Juge (non calibré)

Juge non exécuté (--no-judge).

## Coût par tâche (génération)

| Tâche | Coût |
|---|---|
| embeddings | 0.0005 $ |
| generation | 0.0607 $ |
| verification | 0.0425 $ |

## Tokens par tâche

| Tâche | Entrée | Sortie | Appels | Coût |
|---|---|---|---|---|
| embeddings | 23885 | 0 | 96 | 0.0005 $ |
| generation | 182025 | 85027 | 58 | 0.0607 $ |
| verification | 122514 | 54388 | 58 | 0.0425 $ |
