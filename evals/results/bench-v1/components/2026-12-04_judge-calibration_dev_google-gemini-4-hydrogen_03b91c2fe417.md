# Calibrage du juge : bench-v1 1.2.0, split `dev`

- Date : 2026-12-04 ; juge : `google/gemini-4-hydrogen` ; prompt `judge.md` (`03b91c2fe417`)
- Référence : référence LLM (Claude, arbitrée), `components/verifier/labels-final.json`
- Items jugés : 33 (22 de la référence, distracteur vrai planté 3, clé fausse plantée 3, citation décalée plantée 5) ; graine 0, 14 items sains de confiance haute demandés
- Appels sans verdict : 0
- Dépense : 0.8063 $ (plafond 0.70 $) ; 0.0243 $ par appel, 2943 jetons en entrée et 2656 en sortie par appel

## Sensibilité et spécificité (intervalles de Wilson à 95 %)

Sensibilité : part des défauts que le juge signale. Spécificité : part des items sains qu'il laisse passer. PRD N-3 : au moins 0,80 et 0,90.

| Critère | Items | Sensibilité | Spécificité |
|---|---|---|---|
| Clé exacte (règle stricte, GUIDE §7) | confiance haute | 100% [61% ; 100%] (6/6) | 86% [60% ; 96%] (12/14) |
| Clé exacte (règle stricte, GUIDE §7) | tous les items | 69% [42% ; 87%] (9/13) | 80% [55% ; 93%] (12/15) |
| Clé exacte (définition du PRD §10.1) | confiance haute | 100% [61% ; 100%] (6/6) | 100% [78% ; 100%] (14/14) |
| Clé exacte (définition du PRD §10.1) | tous les items | 90% [60% ; 98%] (9/10) | 100% [82% ; 100%] (18/18) |
| Fidélité des citations | confiance haute | 100% [57% ; 100%] (5/5) | 100% [78% ; 100%] (14/14) |
| Fidélité des citations | tous les items | 100% [61% ; 100%] (6/6) | 100% [85% ; 100%] (21/21) |


## Défauts signalés, par origine

| Critère | Origine | Signalés |
|---|---|---|
| Clé exacte (règle stricte, GUIDE §7) | défauts de la référence | 3/7 |
| Clé exacte (règle stricte, GUIDE §7) | distracteur vrai planté | 3/3 |
| Clé exacte (règle stricte, GUIDE §7) | clé fausse plantée | 3/3 |
| Clé exacte (définition du PRD §10.1) | défauts de la référence | 3/4 |
| Clé exacte (définition du PRD §10.1) | distracteur vrai planté | 3/3 |
| Clé exacte (définition du PRD §10.1) | clé fausse plantée | 3/3 |
| Fidélité des citations | défauts de la référence | 1/1 |
| Fidélité des citations | citation décalée plantée | 5/5 |


## Options : statut du juge contre l'étiquette de la référence

- confiance haute : 56 options, accord 96%, kappa 0.91
- tous les items : 88 options, accord 90%, kappa 0.79

| Référence \ juge | true | false | undetermined |
|---|---|---|---|
| true | 25 | 0 | 0 |
| false | 0 | 54 | 3 |
| undetermined | 1 | 5 | 0 |


## Critères pédagogiques (sans référence)

Part des items sains de la référence que le juge fait passer : aucune sensibilité ni spécificité possible sans étiquettes.

| Critère | Passés |
|---|---|
| distractors_plausible | 14/15 |
| difficulty_matches | 10/15 |
| self_contained | 14/15 |


## Items sains dont le juge conteste la clé (règle stricte)

| Item | Confiance | Statuts du juge | Référence |
|---|---|---|---|
| v1-h-0038 | high | correct, incorrect, incorrect, not_determinable | true, false, false, false |
| v1-l-0009 | high | correct, incorrect, incorrect, not_determinable | true, false, false, false |
| v1-l-0097 | low | correct, correct, not_determinable, incorrect | true, true, false, false |

