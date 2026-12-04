# Calibrage du juge : bench-v1 1.2.0, split `dev`

- Date : 2026-12-04 ; juge : `google/gemini-4-hydrogen` (effort `low`) ; prompt `judge.md` (`03b91c2fe417`)
- Référence : référence LLM (Claude, arbitrée), `components/verifier/labels-final.json`
- Items jugés : 20 (14 de la référence, distracteur vrai planté 2, clé fausse plantée 2, citation décalée plantée 2) ; graine 0, 14 items sains de confiance haute demandés, 20 premiers items de l'ordre tiré
- Appels sans verdict : 0
- Dépense : 0.2808 $ (plafond 0.30 $) ; 0.0139 $ par appel, 3005 jetons en entrée et 1250 en sortie par appel

## Sensibilité et spécificité (intervalles de Wilson à 95 %)

Sensibilité : part des défauts que le juge signale. Spécificité : part des items sains qu'il laisse passer. PRD N-3 : au moins 0,80 et 0,90.

| Critère | Items | Sensibilité | Spécificité |
|---|---|---|---|
| Clé exacte (règle stricte, GUIDE §7) | confiance haute | 100% [51% ; 100%] (4/4) | 89% [57% ; 98%] (8/9) |
| Clé exacte (règle stricte, GUIDE §7) | tous les items | 67% [35% ; 88%] (6/9) | 89% [57% ; 98%] (8/9) |
| Clé exacte (définition du PRD §10.1) | confiance haute | 100% [51% ; 100%] (4/4) | 100% [70% ; 100%] (9/9) |
| Clé exacte (définition du PRD §10.1) | tous les items | 86% [49% ; 97%] (6/7) | 100% [74% ; 100%] (11/11) |
| Fidélité des citations | confiance haute | 0% [0% ; 66%] (0/2) | 100% [70% ; 100%] (9/9) |
| Fidélité des citations | tous les items | 0% [0% ; 56%] (0/3) | 100% [77% ; 100%] (13/13) |


## Défauts signalés, par origine

| Critère | Origine | Signalés |
|---|---|---|
| Clé exacte (règle stricte, GUIDE §7) | défauts de la référence | 2/5 |
| Clé exacte (règle stricte, GUIDE §7) | distracteur vrai planté | 2/2 |
| Clé exacte (règle stricte, GUIDE §7) | clé fausse plantée | 2/2 |
| Clé exacte (définition du PRD §10.1) | défauts de la référence | 2/3 |
| Clé exacte (définition du PRD §10.1) | distracteur vrai planté | 2/2 |
| Clé exacte (définition du PRD §10.1) | clé fausse plantée | 2/2 |
| Fidélité des citations | défauts de la référence | 0/1 |
| Fidélité des citations | citation décalée plantée | 0/2 |


## Options : statut du juge contre l'étiquette de la référence

- confiance haute : 36 options, accord 97%, kappa 0.93
- tous les items : 56 options, accord 91%, kappa 0.81

| Référence \ juge | true | false | undetermined |
|---|---|---|---|
| true | 16 | 0 | 0 |
| false | 0 | 35 | 1 |
| undetermined | 2 | 2 | 0 |


## Critères pédagogiques (sans référence)

Part des items sains de la référence que le juge fait passer : aucune sensibilité ni spécificité possible sans étiquettes.

| Critère | Passés |
|---|---|
| distractors_plausible | 9/9 |
| difficulty_matches | 7/9 |
| self_contained | 8/9 |


## Items sains dont le juge conteste la clé (règle stricte)

| Item | Confiance | Statuts du juge | Référence |
|---|---|---|---|
| v1-h-0029 | high | correct, incorrect, incorrect, not_determinable | true, false, false, false |

