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
| Questions livrées / demandées | 21 / 36 |
| Taux de livraison (global) | 58.3 % |
| Citations valides (moyenne) | 100.0 % |
| Couverture (moyenne) | 77.7 % |
| Taux de rejet en première passe (moyenne) | 71.2 % |
| Tentatives / régénérations / remplacements | 72 / 34 / 4 |
| Latence p50 / p95 | 37.5 s / 60.6 s |
| Coût par question livrée | 0.0040 $ |
| Coût génération / juge / total | 0.0832 $ / 0.0000 $ / 0.0832 $ |

## Par document

| Document | Langue | Livrées | Tentatives | Rejets 1re passe | Citations valides | Couverture | Coût | Latence | Partiel | Erreur |
|---|---|---|---|---|---|---|---|---|---|---|
| revolution-francaise | fr | 2 / 10 | 20 | 10 | 100.0 % | 50.0 % | 0.0230 $ | 23.2 s | budget_exhausted | - |
| plate-tectonics | en | 7 / 10 | 20 | 6 | 100.0 % | 85.7 % | 0.0218 $ | 43.8 s | budget_exhausted | - |
| photosynthese | fr | 4 / 8 | 16 | 6 | 100.0 % | 75.0 % | 0.0191 $ | 31.2 s | budget_exhausted | - |
| how-vaccines-work | en | 8 / 8 | 16 | 4 | 100.0 % | 100.0 % | 0.0193 $ | 63.6 s | - | - |

## Rejets par raison

| Raison | Total | revolution-francaise | plate-tectonics | photosynthese | how-vaccines-work |
|---|---|---|---|---|---|
| difficulty_matches | 27 | 9 | 10 | 5 | 3 |
| key_exact | 20 | 7 | 3 | 6 | 4 |
| distractors_plausible | 19 | 5 | 6 | 5 | 3 |
| faithfulness | 5 | 1 | 0 | 2 | 2 |
| self_contained | 4 | 3 | 1 | 0 | 0 |

## Rejet au premier passage par difficulté

| Difficulté | Slots initiaux | Rejetés | Taux |
|---|---|---|---|
| easy | 9 | 4 | 44.4 % |
| medium | 18 | 14 | 77.8 % |
| hard | 9 | 8 | 88.9 % |

## Rejets par motif et par difficulté

| Motif | easy | medium | hard | Total |
|---|---|---|---|---|
| difficulty_matches | 0 | 10 | 17 | 27 |
| distractors_plausible | 3 | 8 | 8 | 19 |
| faithfulness | 0 | 2 | 3 | 5 |
| key_exact | 4 | 9 | 7 | 20 |
| self_contained | 1 | 2 | 1 | 4 |

## Juge (non calibré)

Juge non exécuté (--no-judge).

## Coût par tâche (génération)

| Tâche | Coût |
|---|---|
| embeddings | 0.0005 $ |
| generation | 0.0453 $ |
| verification | 0.0373 $ |

## Tokens par tâche

| Tâche | Entrée | Sortie | Appels | Coût |
|---|---|---|---|---|
| embeddings | 27237 | 0 | 97 | 0.0005 $ |
| generation | 231206 | 44447 | 72 | 0.0453 $ |
| verification | 152136 | 36907 | 72 | 0.0373 $ |
