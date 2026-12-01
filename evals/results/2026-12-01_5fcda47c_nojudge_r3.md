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
| Couverture (moyenne) | 87.7 % |
| Taux de rejet en première passe (moyenne) | 43.8 % |
| Tentatives / régénérations / remplacements | 62 / 23 / 3 |
| Latence p50 / p95 | 82.6 s / 87.5 s |
| Coût par question livrée | 0.0032 $ |
| Coût génération / juge / total | 0.1077 $ / 0.0000 $ / 0.1077 $ |

## Par document

| Document | Langue | Livrées | Tentatives | Rejets 1re passe | Citations valides | Couverture | Coût | Latence | Partiel | Erreur |
|---|---|---|---|---|---|---|---|---|---|---|
| revolution-francaise | fr | 9 / 10 | 20 | 7 | 100.0 % | 77.8 % | 0.0372 $ | 77.8 s | budget_exhausted | - |
| plate-tectonics | en | 10 / 10 | 15 | 3 | 100.0 % | 100.0 % | 0.0234 $ | 58.1 s | - | - |
| photosynthese | fr | 8 / 8 | 11 | 2 | 100.0 % | 87.5 % | 0.0196 $ | 87.4 s | - | - |
| how-vaccines-work | en | 7 / 8 | 16 | 4 | 100.0 % | 85.7 % | 0.0275 $ | 87.5 s | budget_exhausted | - |

## Rejets par raison

| Raison | Total | revolution-francaise | plate-tectonics | photosynthese | how-vaccines-work |
|---|---|---|---|---|---|
| difficulty_matches | 15 | 6 | 2 | 1 | 6 |
| distractors_plausible | 8 | 3 | 2 | 0 | 3 |
| key_exact | 8 | 5 | 1 | 1 | 1 |
| faithfulness | 2 | 0 | 0 | 1 | 1 |
| citation_not_found | 1 | 0 | 0 | 1 | 0 |
| self_contained | 1 | 0 | 0 | 0 | 1 |

## Rejet au premier passage par difficulté

| Difficulté | Slots initiaux | Rejetés | Taux |
|---|---|---|---|
| easy | 9 | 4 | 44.4 % |
| medium | 18 | 7 | 38.9 % |
| hard | 9 | 5 | 55.6 % |

## Rejets par motif et par difficulté

| Motif | easy | medium | hard | Total |
|---|---|---|---|---|
| citation_not_found | 1 | 0 | 0 | 1 |
| difficulty_matches | 0 | 7 | 8 | 15 |
| distractors_plausible | 1 | 3 | 4 | 8 |
| faithfulness | 0 | 0 | 2 | 2 |
| key_exact | 1 | 4 | 3 | 8 |
| self_contained | 1 | 0 | 0 | 1 |

## Juge (non calibré)

Juge non exécuté (--no-judge).

## Coût par tâche (génération)

| Tâche | Coût |
|---|---|
| embeddings | 0.0005 $ |
| generation | 0.0638 $ |
| verification | 0.0435 $ |

## Tokens par tâche

| Tâche | Entrée | Sortie | Appels | Coût |
|---|---|---|---|---|
| embeddings | 24435 | 0 | 99 | 0.0005 $ |
| generation | 195882 | 88434 | 62 | 0.0638 $ |
| verification | 129869 | 54445 | 61 | 0.0435 $ |
