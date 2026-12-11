# Évaluation QuizTonic, suite `mini`

> **Juge non calibré : aucun jeu d'étiquettes humaines ne l'a encore validé, ses taux sont indicatifs et ne constituent pas un critère de sortie.**

- Date : 2026-12-01
- Configuration : `3ab6efb1`
- Modèles : embeddings = `openai/text-embedding-3-small`, generation = `anthropic/claude-haiku-5.5`, judge = `google/gemini-4-hydrogen`, verification = `openai/gpt-6-luna`
- Raisonnement : generation = low, verification = low, judge = défaut du modèle
- Prompts : difficulty_rubric = `6984f819d42d`, generation = `4fbaecae816e`, judge = `03b91c2fe417`, verification = `e44aab8df2f7`
- Juge calibré : non

## Synthèse

| Indicateur | Valeur |
|---|---|
| Questions livrées / demandées | 32 / 36 |
| Taux de livraison (global) | 88.9 % |
| Citations valides (moyenne) | 100.0 % |
| Couverture (moyenne) | 88.3 % |
| Taux de rejet en première passe (moyenne) | 45.6 % |
| Tentatives / régénérations / remplacements | 71 / 29 / 6 |
| Latence p50 / p95 | 59.7 s / 66.3 s |
| Coût par question livrée | 0.0027 $ |
| Coût génération / juge / total | 0.0854 $ / 0.0000 $ / 0.0854 $ |

## Par document

| Document | Langue | Livrées | Tentatives | Rejets 1re passe | Citations valides | Couverture | Coût | Latence | Partiel | Erreur |
|---|---|---|---|---|---|---|---|---|---|---|
| revolution-francaise | fr | 10 / 10 | 19 | 4 | 100.0 % | 80.0 % | 0.0233 $ | 57.3 s | - | - |
| plate-tectonics | en | 8 / 10 | 20 | 3 | 100.0 % | 87.5 % | 0.0221 $ | 62.1 s | budget_exhausted | - |
| photosynthese | fr | 7 / 8 | 16 | 4 | 100.0 % | 100.0 % | 0.0219 $ | 67.0 s | budget_exhausted | - |
| how-vaccines-work | en | 7 / 8 | 16 | 5 | 100.0 % | 85.7 % | 0.0180 $ | 46.0 s | budget_exhausted | - |

## Rejets par raison

| Raison | Total | revolution-francaise | plate-tectonics | photosynthese | how-vaccines-work |
|---|---|---|---|---|---|
| difficulty_matches | 29 | 8 | 8 | 6 | 7 |
| distractors_plausible | 10 | 1 | 4 | 3 | 2 |
| key_exact | 10 | 4 | 0 | 3 | 3 |
| faithfulness | 2 | 1 | 0 | 1 | 0 |

## Rejet au premier passage par difficulté

| Difficulté | Slots initiaux | Rejetés | Taux |
|---|---|---|---|
| easy | 9 | 2 | 22.2 % |
| medium | 18 | 6 | 33.3 % |
| hard | 9 | 8 | 88.9 % |

## Rejets par motif et par difficulté

| Motif | easy | medium | hard | Total |
|---|---|---|---|---|
| difficulty_matches | 0 | 8 | 21 | 29 |
| distractors_plausible | 1 | 1 | 8 | 10 |
| faithfulness | 0 | 1 | 1 | 2 |
| key_exact | 1 | 3 | 6 | 10 |

## Juge (non calibré)

Juge non exécuté (--no-judge).

## Coût par tâche (génération)

| Tâche | Coût |
|---|---|
| embeddings | 0.0006 $ |
| generation | 0.0486 $ |
| verification | 0.0362 $ |

## Tokens par tâche

| Tâche | Entrée | Sortie | Appels | Coût |
|---|---|---|---|---|
| embeddings | 27990 | 0 | 107 | 0.0006 $ |
| generation | 237155 | 49813 | 71 | 0.0486 $ |
| verification | 153107 | 34128 | 71 | 0.0362 $ |
