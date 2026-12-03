# Vérifieur sur Belebele, benchmark `bench-v1` 1.1.0

- Date : 2026-12-03
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Source : `facebook/belebele@c8e56b6fb6e58e7000e648ffb8828375ac7c059b` (jeu d'évaluation, CC BY-SA 4.0)
- Échantillon : 100 questions posées en français et en anglais, une par passage (graine 0), dont 26 inversées ; fichier `c85f3220f136`
- Vérifications : 400 sur 400
- Coût total : 0.1588 $ (plafond 0.20 $)
- Coût par vérification : 0.000417 $
- Latence p50 / p95 : 5.2 s / 20.3 s

Le vérifieur reçoit le passage entier et juge chaque option : vraie, fausse ou indéterminable. Belebele n'est pas écrit selon les critères de QuizTonic : beaucoup de questions commencent par « D'après l'extrait », ce que le critère « question autonome » refuse par construction, et la difficulté visée est arbitraire. La mesure porte donc sur le verdict du vérifieur sur la clé. Intervalles de Wilson à 95 % entre crochets.

Une question **inversée** demande l'option fausse, absente ou la moins probable (« Laquelle n'est pas… », « le moins »). Sa bonne réponse est une affirmation fausse : le vérifieur, qui juge si chaque option est vraie, n'a pas de règle pour elle. Ces questions sont comptées à part.

## En bref

- **Bonne clé confirmée, questions affirmatives** : 64.0 % [56 ; 72] avec la règle du produit ; 87.1 % [80 ; 92] si une option fausse indéterminable ne rejette plus (règle b).
- **Questions inversées** : bonne clé confirmée 48.0 % [35 ; 61] (règle b : 68.0 % [54 ; 79]) ; clé jugée fausse 8 (16 %).
- **Mauvaise clé détectée** : 99.0 % [96 ; 100] avec la règle du produit, 97.9 % [95 ; 99] avec la règle b ; sur les affirmatives, 97.9 % [94 ; 99] (règle b).

## Questions saines : la bonne clé est-elle confirmée ?

| Questions | Jugées | Clé confirmée (produit) | Clé confirmée (règle b) | Clé jugée fausse | Clé indéterminable | Autre option jugée vraie | Autre option indéterminable |
|---|---|---|---|---|---|---|---|
| français | 95 | 56.8 % [47 ; 66] | 77.9 % [69 ; 85] | 11 (12 %) | 6 (6 %) | 15 (16 %) | 28 (29 %) |
| anglais | 94 | 62.8 % [53 ; 72] | 86.2 % [78 ; 92] | 4 (4 %) | 6 (6 %) | 10 (11 %) | 25 (27 %) |
| affirmatives | 139 | 64.0 % [56 ; 72] | 87.1 % [80 ; 92] | 7 (5 %) | 4 (3 %) | 13 (9 %) | 40 (29 %) |
| inversées | 50 | 48.0 % [35 ; 61] | 68.0 % [54 ; 79] | 8 (16 %) | 8 (16 %) | 12 (24 %) | 13 (26 %) |
| toutes | 189 | 59.8 % [53 ; 67] | 82.0 % [76 ; 87] | 15 (8 %) | 12 (6 %) | 25 (13 %) | 53 (28 %) |

## Mauvaise clé glissée : est-elle détectée ?

| Questions | Jugées | Détectée (produit) | Détectée (règle b) | Clé glissée jugée fausse | Clé glissée indéterminable | Autre option jugée vraie |
|---|---|---|---|---|---|---|
| français | 96 | 100.0 % [96 ; 100] | 99.0 % [94 ; 100] | 69 (72 %) | 12 (12 %) | 88 (92 %) |
| anglais | 96 | 97.9 % [93 ; 99] | 96.9 % [91 ; 99] | 75 (78 %) | 9 (9 %) | 88 (92 %) |
| affirmatives | 141 | 99.3 % [96 ; 100] | 97.9 % [94 ; 99] | 110 (78 %) | 17 (12 %) | 134 (95 %) |
| inversées | 51 | 98.0 % [90 ; 100] | 98.0 % [90 ; 100] | 34 (67 %) | 4 (8 %) | 42 (82 %) |
| toutes | 192 | 99.0 % [96 ; 100] | 97.9 % [95 ; 99] | 144 (75 %) | 21 (11 %) | 176 (92 %) |

## Les autres critères, sur les questions saines

Le produit accepterait 89 (47 %) des questions saines ; 113 (60 %) passent les deux critères graves (fidélité et clé). Les échecs des critères de style mesurent l'écart entre Belebele et les consignes de QuizTonic, pas une erreur du vérifieur.

| Critère | Échecs |
|---|---|
| fidélité aux passages cités (a) | 1 (1 %) |
| clé exacte (b) | 76 (40 %) |
| distracteurs plausibles (c) | 18 (10 %) |
| difficulté visée (d) | 7 (4 %) |
| question autonome (e) | 28 (15 %) |

## Limites

- Appels sans verdict (échec ou sortie invalide) : 19, exclus des taux.
- Questions inversées repérées sur la version anglaise par une liste de mots (« not », « least », « except »…) : quelques questions peuvent être mal classées.
- Belebele est public depuis 2023 : le vérifieur a pu en voir des questions à l'entraînement, ce qui peut flatter la confirmation des bonnes clés.
- Un passage court suffit à trancher : la mesure porte sur la lecture du vérifieur, pas sur la recherche des preuves dans un long document.
- Questions écrites par des personnes pour un test de lecture : les ambiguïtés des questions écrites par le générateur de QuizTonic ne sont pas les mêmes.
