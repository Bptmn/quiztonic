# Évaluation QuizTonic, suite `mini`

> **Juge non calibré : aucun jeu d'étiquettes humaines ne l'a encore validé, ses taux sont indicatifs et ne constituent pas un critère de sortie.**

- Date : 2026-12-02
- Configuration : `8ccfed6d`
- Modèles : embeddings = `openai/text-embedding-3-small`, generation = `deepseek/deepseek-v4-flash-0731`, judge = `google/gemini-4-hydrogen`, verification = `openai/gpt-6-luna`
- Raisonnement : generation = défaut du modèle, verification = défaut du modèle, judge = défaut du modèle
- Prompts : difficulty_rubric = `6984f819d42d`, generation = `036b1da10990`, judge = `03b91c2fe417`, verification = `d24dc2fa7f02`
- Juge calibré : non

## Synthèse

| Indicateur | Valeur |
|---|---|
| Questions livrées / demandées | 32 / 36 |
| Taux de livraison (global) | 88.9 % |
| Citations valides (moyenne) | 100.0 % |
| Couverture (moyenne) | 90.5 % |
| Taux de rejet en première passe (moyenne) | 38.8 % |
| Tentatives / régénérations / remplacements | 55 / 19 / 0 |
| Latence p50 / p95 | 111.6 s / 119.7 s |
| Coût par question livrée | 0.0024 $ |
| Coût génération / juge / total | 0.0753 $ / 0.0000 $ / 0.0753 $ |

## Par document

| Document | Langue | Livrées | Tentatives | Rejets 1re passe | Citations valides | Couverture | Coût | Latence | Partiel | Erreur |
|---|---|---|---|---|---|---|---|---|---|---|
| revolution-francaise | fr | 8 / 10 | 16 | 4 | 100.0 % | 87.5 % | 0.0233 $ | 120.0 s | deadline_exceeded | - |
| plate-tectonics | en | 9 / 10 | 16 | 4 | 100.0 % | 88.9 % | 0.0186 $ | 105.2 s | deadline_exceeded | - |
| photosynthese | fr | 7 / 8 | 13 | 4 | 100.0 % | 85.7 % | 0.0214 $ | 118.0 s | deadline_exceeded | - |
| how-vaccines-work | en | 8 / 8 | 10 | 2 | 100.0 % | 100.0 % | 0.0120 $ | 66.8 s | - | - |

## Rejets par raison

| Raison | Total | revolution-francaise | plate-tectonics | photosynthese | how-vaccines-work |
|---|---|---|---|---|---|
| difficulty_matches | 10 | 4 | 2 | 4 | 0 |
| distractors_plausible | 7 | 3 | 3 | 1 | 0 |
| key_exact | 7 | 2 | 2 | 3 | 0 |
| key_invalid | 4 | 0 | 2 | 1 | 1 |
| citation_not_found | 3 | 1 | 1 | 0 | 1 |
| faithfulness | 2 | 1 | 0 | 1 | 0 |
| timeout | 2 | 2 | 0 | 0 | 0 |

## Rejet au premier passage par difficulté

| Difficulté | Slots initiaux | Rejetés | Taux |
|---|---|---|---|
| easy | 9 | 1 | 11.1 % |
| medium | 18 | 7 | 38.9 % |
| hard | 9 | 6 | 66.7 % |

## Rejets par motif et par difficulté

| Motif | easy | medium | hard | Total |
|---|---|---|---|---|
| citation_not_found | 0 | 0 | 3 | 3 |
| difficulty_matches | 1 | 5 | 4 | 10 |
| distractors_plausible | 0 | 5 | 2 | 7 |
| faithfulness | 0 | 0 | 2 | 2 |
| key_exact | 1 | 3 | 3 | 7 |
| key_invalid | 0 | 3 | 1 | 4 |
| timeout | 0 | 1 | 1 | 2 |

## Juge (non calibré)

Juge non exécuté (--no-judge).

## Coût par tâche (génération)

| Tâche | Coût |
|---|---|
| embeddings | 0.0004 $ |
| generation | 0.0413 $ |
| verification | 0.0336 $ |

## Tokens par tâche

| Tâche | Entrée | Sortie | Appels | Coût |
|---|---|---|---|---|
| embeddings | 20040 | 0 | 83 | 0.0004 $ |
| generation | 97851 | 129342 | 54 | 0.0413 $ |
| verification | 98577 | 42469 | 46 | 0.0336 $ |
