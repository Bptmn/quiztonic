# Fiabilité d'un annotateur sur Belebele, benchmark `bench-v1` 1.2.0

- Date : 2026-12-03
- Annotateur : claude-opus-5.5@high
- Questions : 200, soit 100 questions posées en français et en anglais, dont 26 inversées ; fichier `c85f3220f136`
- Étiquetées : 200

L'annotateur reçoit chaque passage, la question et ses quatre options, sans la réponse. Il juge chaque option vraie, fausse ou indéterminable, avec le guide d'annotation du vérifieur, puis donne la réponse que la question demande. La réponse de Belebele a été vérifiée par des personnes : elle sert d'étalon. Intervalles de Wilson à 95 % entre crochets.

## En bref

- **Bonne réponse trouvée** : 97.5 % [94 ; 99] ; questions affirmatives 98.0 % [94 ; 99], inversées 96.2 % [87 ; 99].
- **Questions affirmatives jugées sans défaut** (clé vraie, toutes les autres options fausses) : 81.8 % [75 ; 87]. Le reste serait signalé à tort comme défectueux par cet annotateur. Si une autre option indéterminable n'est pas un défaut (règle b) : 93.2 % [88 ; 96].
- **Clé humaine jugée fausse**, questions affirmatives : 7 (5 %) ; indéterminable : 1 (1 %).

## Détail

| Questions | Étiquetées | Bonne réponse | Clé jugée vraie | Clé jugée fausse | Clé indéterminable | Autre option jugée vraie | Autre option indéterminable | Aucun défaut vu | Aucun défaut vu (règle b) |
|---|---|---|---|---|---|---|---|---|---|
| français | 100 | 96.0 % [90 ; 98] | 76 (76 %) | 17 (17 %) | 7 (7 %) | 24 (24 %) | 15 (15 %) | 64.0 % [54 ; 73] | 75.0 % [66 ; 82] |
| anglais | 100 | 99.0 % [95 ; 100] | 75 (75 %) | 23 (23 %) | 2 (2 %) | 26 (26 %) | 14 (14 %) | 64.0 % [54 ; 73] | 74.0 % [65 ; 82] |
| affirmatives | 148 | 98.0 % [94 ; 99] | 140 (95 %) | 7 (5 %) | 1 (1 %) | 9 (6 %) | 18 (12 %) | 81.8 % [75 ; 87] | 93.2 % [88 ; 96] |
| inversées | 52 | 96.2 % [87 ; 99] | 11 (21 %) | 33 (63 %) | 8 (15 %) | 41 (79 %) | 11 (21 %) | 13.5 % [7 ; 25] | 21.2 % [12 ; 34] |
| toutes | 200 | 97.5 % [94 ; 99] | 151 (76 %) | 40 (20 %) | 9 (4 %) | 50 (25 %) | 29 (14 %) | 64.0 % [57 ; 70] | 74.5 % [68 ; 80] |

Sur les questions inversées, le guide fait juger l'option elle-même : la bonne réponse est alors « fausse » et les colonnes « Aucun défaut vu » ne s'appliquent pas. Le motif attendu (clé fausse, autres options vraies) apparaît sur 25 (48 %) d'entre elles.

## Limites

- Belebele est public depuis 2023 : l'annotateur a pu en voir des questions à l'entraînement, ce qui peut flatter son score.
- Passages courts et questions écrites par des personnes : les documents longs et les ambiguïtés des questions de QuizTonic sont plus difficiles. Ce score est un plafond de fiabilité, pas une garantie.
- Questions inversées repérées sur la version anglaise par une liste de mots.
