# Calibrage du juge : bench-v1 1.2.0, split `test`

- Date : 2026-12-04 ; juge : `google/gemini-4-hydrogen` ; prompt `judge.md` (`03b91c2fe417`)
- Référence : référence LLM (Claude, arbitrée), `components/verifier/labels-final.json`
- Lecture du split `test` : Mesure finale du juge retenu sur dev (gemini-4-hydrogen, effort par défaut, clé exacte selon le PRD §10.1)
- Items jugés : 35 (24 de la référence, distracteur vrai planté 3, clé fausse plantée 3, citation décalée plantée 5) ; graine 0, 16 items sains de confiance haute demandés
- Appels sans verdict : 0
- Dépense : 0.8429 $ (plafond 0.88 $) ; 0.0239 $ par appel, 3064 jetons en entrée et 2572 en sortie par appel

## Sensibilité et spécificité (intervalles de Wilson à 95 %)

Sensibilité : part des défauts que le juge signale. Spécificité : part des items sains qu'il laisse passer. PRD N-3 : au moins 0,80 et 0,90.

| Critère | Items | Sensibilité | Spécificité |
|---|---|---|---|
| Clé exacte (règle stricte, GUIDE §7) | confiance haute | 100% [61% ; 100%] (6/6) | 81% [57% ; 93%] (13/16) |
| Clé exacte (règle stricte, GUIDE §7) | tous les items | 82% [52% ; 95%] (9/11) | 84% [62% ; 94%] (16/19) |
| Clé exacte (définition du PRD §10.1) | confiance haute | 100% [61% ; 100%] (6/6) | 100% [81% ; 100%] (16/16) |
| Clé exacte (définition du PRD §10.1) | tous les items | 100% [68% ; 100%] (8/8) | 100% [85% ; 100%] (22/22) |
| Fidélité des citations | confiance haute | 100% [57% ; 100%] (5/5) | 94% [72% ; 99%] (15/16) |
| Fidélité des citations | tous les items | 100% [57% ; 100%] (5/5) | 96% [80% ; 99%] (23/24) |


## Défauts signalés, par origine

| Critère | Origine | Signalés |
|---|---|---|
| Clé exacte (règle stricte, GUIDE §7) | défauts de la référence | 3/5 |
| Clé exacte (règle stricte, GUIDE §7) | distracteur vrai planté | 3/3 |
| Clé exacte (règle stricte, GUIDE §7) | clé fausse plantée | 3/3 |
| Clé exacte (définition du PRD §10.1) | défauts de la référence | 2/2 |
| Clé exacte (définition du PRD §10.1) | distracteur vrai planté | 3/3 |
| Clé exacte (définition du PRD §10.1) | clé fausse plantée | 3/3 |
| Fidélité des citations | citation décalée plantée | 5/5 |


## Options : statut du juge contre l'étiquette de la référence

- confiance haute : 64 options, accord 94%, kappa 0.87
- tous les items : 96 options, accord 91%, kappa 0.82

| Référence \ juge | true | false | undetermined |
|---|---|---|---|
| true | 33 | 0 | 0 |
| false | 0 | 53 | 6 |
| undetermined | 0 | 3 | 1 |


## Critères pédagogiques (sans référence)

Part des items sains de la référence que le juge fait passer : aucune sensibilité ni spécificité possible sans étiquettes.

| Critère | Passés |
|---|---|
| distractors_plausible | 16/19 |
| difficulty_matches | 11/19 |
| self_contained | 17/19 |


## Items sains dont le juge conteste la clé (règle stricte)

| Item | Confiance | Statuts du juge | Référence |
|---|---|---|---|
| v1-h-0085 | high | correct, incorrect, correct, not_determinable | true, false, true, false |
| v1-h-0076 | high | incorrect, not_determinable, correct, not_determinable | false, false, true, false |
| v1-h-0025 | high | correct, correct, incorrect, not_determinable | true, true, false, false |

