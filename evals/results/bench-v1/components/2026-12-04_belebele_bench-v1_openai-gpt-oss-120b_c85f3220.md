# Vérifieur sur Belebele, benchmark `bench-v1` 1.2.0

- Date : 2026-12-04
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Source : `facebook/belebele@c8e56b6fb6e58e7000e648ffb8828375ac7c059b` (jeu d'évaluation, CC BY-SA 4.0)
- Échantillon : 100 questions posées en français et en anglais, une par passage (graine 0), dont 26 inversées ; fichier `c85f3220f136`
- Vérifications : 400 sur 400
- Coût total : 0.1416 $ (plafond 0.20 $)
- Coût par vérification : 0.000354 $
- Latence p50 / p95 : 3.9 s / 7.1 s

Le vérifieur reçoit le passage entier et juge chaque option : vraie, fausse ou indéterminable. Belebele n'est pas écrit selon les critères de QuizTonic : beaucoup de questions commencent par « D'après l'extrait », ce que le critère « question autonome » refuse par construction, et la difficulté visée est arbitraire. La mesure porte donc sur le verdict du vérifieur sur la clé. Intervalles de Wilson à 95 % entre crochets.

Une question **inversée** demande l'option fausse, absente ou la moins probable (« Laquelle n'est pas… », « le moins »). Sa bonne réponse est une affirmation fausse : le vérifieur, qui juge si chaque option est vraie, n'a pas de règle pour elle. Ces questions sont comptées à part.

## En bref

- **Bonne clé confirmée, questions affirmatives** : 63.9 % [56 ; 71] avec la règle du produit ; 86.4 % [80 ; 91] si une option fausse indéterminable ne rejette plus (règle b).
- **Questions inversées** : bonne clé confirmée 48.1 % [35 ; 61] (règle b : 65.4 % [52 ; 77]) ; clé jugée fausse 9 (17 %).
- **Mauvaise clé détectée** : 99.5 % [97 ; 100] avec la règle du produit, 99.0 % [96 ; 100] avec la règle b ; sur les affirmatives, 98.6 % [95 ; 100] (règle b).

## Questions saines : la bonne clé est-elle confirmée ?

| Questions | Jugées | Clé confirmée (produit) | Clé confirmée (règle b) | Clé jugée fausse | Clé indéterminable | Autre option jugée vraie | Autre option indéterminable |
|---|---|---|---|---|---|---|---|
| français | 99 | 59.6 % [50 ; 69] | 76.8 % [68 ; 84] | 10 (10 %) | 6 (6 %) | 18 (18 %) | 26 (26 %) |
| anglais | 100 | 60.0 % [50 ; 69] | 85.0 % [77 ; 91] | 5 (5 %) | 7 (7 %) | 11 (11 %) | 27 (27 %) |
| affirmatives | 147 | 63.9 % [56 ; 71] | 86.4 % [80 ; 91] | 6 (4 %) | 4 (3 %) | 16 (11 %) | 41 (28 %) |
| inversées | 52 | 48.1 % [35 ; 61] | 65.4 % [52 ; 77] | 9 (17 %) | 9 (17 %) | 13 (25 %) | 12 (23 %) |
| toutes | 199 | 59.8 % [53 ; 66] | 80.9 % [75 ; 86] | 15 (8 %) | 13 (7 %) | 29 (15 %) | 53 (27 %) |

## Mauvaise clé glissée : est-elle détectée ?

| Questions | Jugées | Détectée (produit) | Détectée (règle b) | Clé glissée jugée fausse | Clé glissée indéterminable | Autre option jugée vraie |
|---|---|---|---|---|---|---|
| français | 100 | 100.0 % [96 ; 100] | 99.0 % [95 ; 100] | 74 (74 %) | 15 (15 %) | 86 (86 %) |
| anglais | 100 | 99.0 % [95 ; 100] | 99.0 % [95 ; 100] | 70 (70 %) | 18 (18 %) | 93 (93 %) |
| affirmatives | 148 | 99.3 % [96 ; 100] | 98.6 % [95 ; 100] | 108 (73 %) | 27 (18 %) | 139 (94 %) |
| inversées | 52 | 100.0 % [93 ; 100] | 100.0 % [93 ; 100] | 36 (69 %) | 6 (12 %) | 40 (77 %) |
| toutes | 200 | 99.5 % [97 ; 100] | 99.0 % [96 ; 100] | 144 (72 %) | 33 (16 %) | 179 (90 %) |

## Les autres critères, sur les questions saines

Le produit accepterait 103 (52 %) des questions saines ; 119 (60 %) passent les deux critères graves (fidélité et clé). Les échecs des critères de style mesurent l'écart entre Belebele et les consignes de QuizTonic, pas une erreur du vérifieur.

| Critère | Échecs |
|---|---|
| fidélité aux passages cités (a) | 1 (1 %) |
| clé exacte (b) | 80 (40 %) |
| distracteurs plausibles (c) | 15 (8 %) |
| difficulté visée (d) | 4 (2 %) |
| question autonome (e) | 27 (14 %) |

## Limites

- Appels sans verdict (échec ou sortie invalide) : 1, exclus des taux.
- Questions inversées repérées sur la version anglaise par une liste de mots (« not », « least », « except »…) : quelques questions peuvent être mal classées.
- Belebele est public depuis 2023 : le vérifieur a pu en voir des questions à l'entraînement, ce qui peut flatter la confirmation des bonnes clés.
- Un passage court suffit à trancher : la mesure porte sur la lecture du vérifieur, pas sur la recherche des preuves dans un long document.
- Questions écrites par des personnes pour un test de lecture : les ambiguïtés des questions écrites par le générateur de QuizTonic ne sont pas les mêmes.
