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
| Questions livrées / demandées | 35 / 36 |
| Taux de livraison (global) | 97.2 % |
| Citations valides (moyenne) | 100.0 % |
| Couverture (moyenne) | 95.0 % |
| Taux de rejet en première passe (moyenne) | 34.4 % |
| Tentatives / régénérations / remplacements | 60 / 21 / 3 |
| Latence p50 / p95 | 90.7 s / 116.2 s |
| Coût par question livrée | 0.0031 $ |
| Coût génération / juge / total | 0.1101 $ / 0.0000 $ / 0.1101 $ |

## Par document

| Document | Langue | Livrées | Tentatives | Rejets 1re passe | Citations valides | Couverture | Coût | Latence | Partiel | Erreur |
|---|---|---|---|---|---|---|---|---|---|---|
| revolution-francaise | fr | 10 / 10 | 19 | 6 | 100.0 % | 80.0 % | 0.0369 $ | 86.9 s | - | - |
| plate-tectonics | en | 9 / 10 | 19 | 4 | 100.0 % | 100.0 % | 0.0346 $ | 120.0 s | deadline_exceeded | - |
| photosynthese | fr | 8 / 8 | 10 | 1 | 100.0 % | 100.0 % | 0.0176 $ | 54.2 s | - | - |
| how-vaccines-work | en | 8 / 8 | 12 | 2 | 100.0 % | 100.0 % | 0.0210 $ | 94.4 s | - | - |

## Rejets par raison

| Raison | Total | revolution-francaise | plate-tectonics | photosynthese | how-vaccines-work |
|---|---|---|---|---|---|
| difficulty_matches | 14 | 4 | 6 | 2 | 2 |
| distractors_plausible | 14 | 5 | 5 | 1 | 3 |
| key_exact | 2 | 1 | 0 | 0 | 1 |
| faithfulness | 1 | 0 | 0 | 0 | 1 |
| timeout | 1 | 0 | 1 | 0 | 0 |

## Rejet au premier passage par difficulté

| Difficulté | Slots initiaux | Rejetés | Taux |
|---|---|---|---|
| easy | 9 | 2 | 22.2 % |
| medium | 18 | 5 | 27.8 % |
| hard | 9 | 6 | 66.7 % |

## Rejets par motif et par difficulté

| Motif | easy | medium | hard | Total |
|---|---|---|---|---|
| difficulty_matches | 0 | 4 | 10 | 14 |
| distractors_plausible | 2 | 5 | 7 | 14 |
| faithfulness | 0 | 0 | 1 | 1 |
| key_exact | 0 | 0 | 2 | 2 |
| timeout | 0 | 0 | 1 | 1 |

## Juge (non calibré)

Juge non exécuté (--no-judge).

## Coût par tâche (génération)

| Tâche | Coût |
|---|---|
| embeddings | 0.0005 $ |
| generation | 0.0656 $ |
| verification | 0.0440 $ |

## Tokens par tâche

| Tâche | Entrée | Sortie | Appels | Coût |
|---|---|---|---|---|
| embeddings | 25419 | 0 | 99 | 0.0005 $ |
| generation | 190831 | 93090 | 60 | 0.0656 $ |
| verification | 127179 | 56162 | 59 | 0.0440 $ |
