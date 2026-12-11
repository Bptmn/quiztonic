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
| Questions livrées / demandées | 27 / 36 |
| Taux de livraison (global) | 75.0 % |
| Citations valides (moyenne) | 100.0 % |
| Couverture (moyenne) | 81.7 % |
| Taux de rejet en première passe (moyenne) | 56.2 % |
| Tentatives / régénérations / remplacements | 71 / 32 / 4 |
| Latence p50 / p95 | 40.5 s / 57.6 s |
| Coût par question livrée | 0.0030 $ |
| Coût génération / juge / total | 0.0798 $ / 0.0000 $ / 0.0798 $ |

## Par document

| Document | Langue | Livrées | Tentatives | Rejets 1re passe | Citations valides | Couverture | Coût | Latence | Partiel | Erreur |
|---|---|---|---|---|---|---|---|---|---|---|
| revolution-francaise | fr | 5 / 10 | 20 | 7 | 100.0 % | 80.0 % | 0.0222 $ | 28.2 s | budget_exhausted | - |
| plate-tectonics | en | 10 / 10 | 19 | 3 | 100.0 % | 80.0 % | 0.0199 $ | 59.3 s | - | - |
| photosynthese | fr | 6 / 8 | 16 | 5 | 100.0 % | 83.3 % | 0.0206 $ | 47.8 s | budget_exhausted | - |
| how-vaccines-work | en | 6 / 8 | 16 | 5 | 100.0 % | 83.3 % | 0.0171 $ | 33.1 s | budget_exhausted | - |

## Rejets par raison

| Raison | Total | revolution-francaise | plate-tectonics | photosynthese | how-vaccines-work |
|---|---|---|---|---|---|
| difficulty_matches | 34 | 10 | 7 | 9 | 8 |
| distractors_plausible | 12 | 5 | 3 | 1 | 3 |
| key_exact | 10 | 3 | 2 | 1 | 4 |
| faithfulness | 2 | 0 | 1 | 1 | 0 |

## Rejet au premier passage par difficulté

| Difficulté | Slots initiaux | Rejetés | Taux |
|---|---|---|---|
| easy | 9 | 1 | 11.1 % |
| medium | 18 | 11 | 61.1 % |
| hard | 9 | 8 | 88.9 % |

## Rejets par motif et par difficulté

| Motif | easy | medium | hard | Total |
|---|---|---|---|---|
| difficulty_matches | 0 | 13 | 21 | 34 |
| distractors_plausible | 1 | 6 | 5 | 12 |
| faithfulness | 0 | 1 | 1 | 2 |
| key_exact | 0 | 5 | 5 | 10 |

## Juge (non calibré)

Juge non exécuté (--no-judge).

## Coût par tâche (génération)

| Tâche | Coût |
|---|---|
| embeddings | 0.0006 $ |
| generation | 0.0438 $ |
| verification | 0.0354 $ |

## Tokens par tâche

| Tâche | Entrée | Sortie | Appels | Coût |
|---|---|---|---|---|
| embeddings | 28395 | 0 | 102 | 0.0006 $ |
| generation | 232673 | 41135 | 71 | 0.0438 $ |
| verification | 152188 | 32726 | 71 | 0.0354 $ |
