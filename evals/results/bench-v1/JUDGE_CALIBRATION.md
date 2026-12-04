# Calibrage du juge d'évaluation (bench-v1 1.2.0)

> **État au 2026-12-04** : à jour — le juge est calibré pour la clé exacte et la fidélité des citations (DESIGN C-28), ses autres notes restent indicatives. À refaire seulement si le modèle, l'effort de raisonnement ou le prompt du juge changent.

Date : 2026-12-04. Juge : `google/gemini-4-hydrogen` (Google), effort de raisonnement par défaut, prompt `judge.md` (`03b91c2fe417`). Référence : référence d'annotation du vérifieur (Claude avec un raisonnement poussé, second avis de Mistral Large, désaccords arbitrés), `evals/datasets/bench-v1/components/verifier/labels-final.json`.

## En bref

**Ce qui a été fait.** Le juge est le modèle qui note les questions livrées, pour les évaluations seulement : il ne sert pas au produit. On a vérifié qu'on peut le croire. Pour ça, on l'a comparé à la référence (220 questions annotées une par une) et à des erreurs glissées exprès dans de bonnes questions. On a réglé sur la partie entraînement (`dev`), puis mesuré une seule fois sur la partie examen (`test`).

**Ce qu'on peut croire :**

- **La bonne réponse est-elle exacte ?** Oui, le juge est fiable sur ce point. Sur l'examen, il a repéré les 8 questions fausses sur 8, et n'a accusé à tort aucune des 22 bonnes. Sur l'entraînement : 9 sur 10, et 18 bonnes sur 18. Le seuil du PRD (8 défauts sur 10 attrapés, 9 bonnes questions sur 10 gardées) est atteint.
- **Les passages cités justifient-ils la réponse ?** Oui, avec une réserve. Le juge a repéré les 11 citations décalées sur 11, et n'a accusé à tort qu'une bonne question sur 45. Mais presque tous ces défauts étaient grossiers : une citation remplacée par le passage voisin. La référence ne contient qu'un seul défaut naturel de ce type, plus subtil, et le juge l'a vu.
- **Distracteurs plausibles, difficulté, énoncé compréhensible seul : non.** La référence ne couvre pas ces critères, on ne peut donc pas savoir si le juge a raison. Leurs notes restent indicatives. Un signe qu'il faut s'en méfier : le juge ne trouve la difficulté conforme que pour 6 bonnes questions sur 10.

**Un changement, gratuit.** Le juge comptait comme une erreur toute mauvaise réponse « impossible à trancher » d'après le document. Il suit maintenant la définition du PRD : les réponses vraies doivent être exactement les bonnes réponses annoncées. C'est la règle du produit depuis la règle (b). Avec l'ancienne règle, il accusait à tort 15 à 20 % des bonnes questions, au-dessus des 10 % tolérés. Et il les accusait justement sur les étiquettes les moins sûres de la référence.

**Un essai rejeté.** Un raisonnement plus court (effort `low`) coûte 43 % de moins, mais il a laissé passer les 3 citations décalées sur 3.

**Pour le benchmark.** Le juge coûte environ 0,024 $ par question, soit environ 4,4 $ pour un run d'entraînement et 8,7 $ pour un run complet. C'est environ 8 fois le coût de la génération. Recommandation :

- ne pas l'activer par défaut ;
- l'activer (`--judge`) sur un run d'entraînement quand un changement peut toucher la justesse des réponses : modèle ou prompt de génération ou de vérification ;
- l'activer aussi sur le run complet de référence d'une version.

Seules la clé exacte et la fidélité des citations sont publiées comme des mesures.

**À décider par Baptiste :**

1. Valider cette recommandation pour le benchmark.
2. Lancer, ou non, le contrôle des critères pédagogiques proposé en section 6 : environ 1,5 à 2 $.

**Dépense :** 1,93 $ pour un plafond de 2 $.

## 1. Ce que la référence couvre

La référence étiquette chaque option (vraie, fausse, impossible à trancher d'après le document) et dit si les passages cités soutiennent la clé (`support`). Elle couvre donc la justesse, pas la pédagogie.

| Critère du juge (`judge.md`) | Couvert par la référence ? | Vérité utilisée |
|---|---|---|
| `key_exact`, clé exacte | Oui | Étiquettes des options contre la clé ; défauts plantés `wrong_key` et `true_distractor` |
| `faithfulness`, fidélité des citations | Oui, en partie | Champ `support` (1 seul « non » sur 220) ; défauts plantés `wrong_passage` |
| `distractors_plausible` | Non | Aucune |
| `difficulty_matches` | Non | Aucune |
| `self_contained` | Non | Aucune |

Deux lectures de la clé exacte sont calculées à partir des mêmes appels :

- **règle stricte** (GUIDE §7 de la référence) : toute option qui n'a pas le statut attendu est un défaut. Une mauvaise réponse impossible à trancher compte donc comme un défaut ;
- **définition du PRD §10.1** : les options vraies d'après le document sont exactement la clé. Une bonne réponse impossible à trancher reste un défaut, une mauvaise réponse impossible à trancher n'en est pas un.

## 2. Méthode

- **Items** (`quiztonic bench judge-calibrate`, `evals/bench/judge_calibration.py`), par split :
  - tous les items de la référence en confiance moyenne ou basse : 8 en `dev`, 8 en `test`. Ils portent les 12 défauts de la référence (7 en `dev`, 5 en `test`) ;
  - 14 (`dev`) ou 16 (`test`) items sains de confiance haute, tirés au hasard (graine 0) ;
  - des défauts plantés par `evals.replay.plant_defects` dans d'autres items sains de confiance haute : 3 clés fausses, 3 distracteurs rendus vrais, 5 citations décalées. En `test`, un item sain sert aussi de base à un défaut planté.
- **Ce que voit le juge** : comme dans `quiztonic eval`, la question, ses passages cités et les 3 passages les plus proches de chaque option dans tout le document (index d'embeddings par document).
- **Pourquoi planter des défauts** : les 204 items de confiance haute ne contiennent aucun défaut. Sans défauts plantés, la sensibilité ne serait mesurable que sur les items les moins sûrs. C'est ce que prévoit le PRD N-3.
- **Strates** : « confiance haute » (items sains de confiance haute et défauts plantés) et « tous les items ».
- **Dev puis test** : choix sur `dev`, une seule mesure sur `test` avec une raison écrite. Aucune question n'est régénérée : comme les autres commandes de composant, la mesure relit le run de référence `2026-12-03_full_4627ea8a_nojudge` et ne compte pas parmi les 3 lectures du `test` du benchmark.
- **Intervalles** : Wilson à 95 %.

## 3. Résultats

### 3.1 Clé exacte : avant et après le changement de règle

Mêmes appels (effort par défaut), deux lectures. « Avant » est la règle stricte, « après » la définition du PRD, adoptée.

| Split | Items | Avant : sensibilité | Avant : spécificité | Après : sensibilité | Après : spécificité |
|---|---|---|---|---|---|
| `dev` | confiance haute | 100 % [61 ; 100] (6/6) | 86 % [60 ; 96] (12/14) | 100 % [61 ; 100] (6/6) | 100 % [78 ; 100] (14/14) |
| `dev` | tous | 69 % [42 ; 87] (9/13) | 80 % [55 ; 93] (12/15) | 90 % [60 ; 98] (9/10) | 100 % [82 ; 100] (18/18) |
| `test` | confiance haute | 100 % [61 ; 100] (6/6) | 81 % [57 ; 93] (13/16) | 100 % [61 ; 100] (6/6) | 100 % [81 ; 100] (16/16) |
| `test` | tous | 82 % [52 ; 95] (9/11) | 84 % [62 ; 94] (16/19) | **100 % [68 ; 100] (8/8)** | **100 % [85 ; 100] (22/22)** |

- Tous les défauts plantés sont détectés : 6 clés fausses sur 6 et 6 distracteurs rendus vrais sur 6, sous les deux lectures.
- Défauts de la référence : selon le PRD, 3 sur 4 en `dev` et 2 sur 2 en `test`. Selon la règle stricte, 3 sur 7 et 3 sur 5. Sous la règle stricte, 5 des 6 défauts manqués sont des mauvaises réponses que la référence dit impossibles à trancher, et que le juge dit fausses. Le seul défaut manqué sous les deux lectures, `v1-h-0096` (`dev`, confiance basse), est une bonne réponse annoncée que la référence dit impossible à trancher, et que le juge dit vraie.
- Les 6 bonnes questions accusées à tort par la règle stricte (3 en `dev`, dont 2 en confiance haute, et 3 en `test`, toutes en confiance haute) le sont toutes pour la même raison : le juge dit « impossible à trancher » une mauvaise réponse que la référence dit fausse.
- `dev` et `test` réunis, selon le PRD : sensibilité 94 % [74 ; 99] (17/18), spécificité 100 % [91 ; 100] (40/40). Ce chiffre est un peu optimiste, car la règle a été choisie en voyant `dev`.

### 3.2 Fidélité des citations

| Split | Items | Sensibilité | Spécificité |
|---|---|---|---|
| `dev` | confiance haute | 100 % [57 ; 100] (5/5) | 100 % [78 ; 100] (14/14) |
| `dev` | tous | 100 % [61 ; 100] (6/6) | 100 % [85 ; 100] (21/21) |
| `test` | confiance haute | 100 % [57 ; 100] (5/5) | 94 % [72 ; 99] (15/16) |
| `test` | tous | **100 % [57 ; 100] (5/5)** | **96 % [80 ; 99] (23/24)** |

- `dev` et `test` réunis : sensibilité 100 % [74 ; 100] (11/11), spécificité 98 % [88 ; 100] (44/45).
- 10 des 11 défauts sont des citations décalées plantées (le passage cité remplacé par son voisin), que le vérifieur du produit, lui, ne voit que 9 fois sur 38. Le seul défaut naturel, `v1-l-0082` (`dev`), est détecté.
- La fausse alerte de `test` est `v1-h-0085`, une question saine de confiance haute.

### 3.3 Accord option par option

| Split | Items | Options | Accord | Kappa |
|---|---|---|---|---|
| `dev` | confiance haute | 56 | 96 % | 0,91 |
| `dev` | tous | 88 | 90 % | 0,79 |
| `test` | confiance haute | 64 | 94 % | 0,87 |
| `test` | tous | 96 | 91 % | 0,82 |

Le juge et la référence ne se contredisent jamais entre vrai et faux : tous les désaccords touchent l'étiquette « impossible à trancher ». Sur les deux splits, le juge dit « impossible à trancher » 9 options que la référence dit fausses, il dit fausses 8 options que la référence dit impossibles à trancher, et une fois (`v1-h-0096`) il dit vraie une option que la référence dit impossible à trancher.

### 3.4 Effort de raisonnement `low` (essai rejeté)

Essai sur les 20 premiers items de `dev` (dans l'ordre tiré), comparés aux mêmes items jugés avec l'effort par défaut. La règle de décision a été fixée avant l'essai : aucun défaut planté manqué, au plus 1 verdict changé sur 20 par critère, et au moins 30 % moins cher.

| | Effort par défaut | Effort `low` |
|---|---|---|
| Coût par appel | 0,0243 $ | 0,0139 $ (−43 %) |
| Latence médiane (tout le run) | 15 s | 9 s |
| Clé exacte (PRD) : verdicts identiques | | 19/20 |
| Fidélité : verdicts identiques | | 17/20 |
| Fidélité : citations décalées détectées | 2/2 | **0/2** |
| Défaut naturel `v1-l-0082` détecté | oui | **non** |

L'effort `low` manque les trois défauts de fidélité : il est rejeté. Sur les critères pédagogiques, les verdicts changent sur 2 items sur 20 (distracteurs), 1 (difficulté) et 0 (autonomie).

### 3.5 Critères pédagogiques (sans référence)

Part des items sains de la référence que le juge fait passer :

| Critère | `dev` | `test` | Ensemble |
|---|---|---|---|
| `distractors_plausible` | 14/15 | 16/19 | 88 % |
| `difficulty_matches` | 10/15 | 11/19 | 62 % |
| `self_contained` | 14/15 | 17/19 | 91 % |

Ces taux ne disent pas si le juge a raison. Le faible taux de la difficulté rejoint la frontière floue entre « facile » et « moyen » (PRD Q-13).

## 4. Décision par critère

| Critère | Décision | Pourquoi |
|---|---|---|
| Clé exacte, définition du PRD §10.1 | **Fiable** | N-3 atteint sur `dev` et sur `test`. Réunis : sensibilité 94 % [74 ; 99], spécificité 100 % [91 ; 100]. Tous les défauts plantés sont attrapés |
| Fidélité des citations | **Fiable, avec réserves** | Spécificité 96 à 100 %, sensibilité 100 %. Mais la sensibilité est mesurée presque seulement sur des citations décalées grossières : sur un défaut subtil (citation qui parle du sujet sans établir la réponse), elle n'est pas connue |
| Clé exacte, règle stricte | **Non fiable** | Spécificité 80 à 86 %, sous 0,90. Les désaccords portent tous sur « impossible à trancher », l'étiquette la moins sûre de la référence |
| Distracteurs plausibles | **Non fiable** (non mesuré) | Hors de la référence |
| Justesse de difficulté | **Non fiable** (non mesuré) | Hors de la référence ; seulement 62 % des questions saines passent |
| Énoncé autonome | **Non fiable** (non mesuré) | Hors de la référence |

La clé exacte du juge suit désormais la définition du PRD dans tous les rapports (`evals/judge.py`). Les rapports d'évaluation et de benchmark le disent dans leur bandeau. Les scores de clé exacte jugés avant le 2026-12-04 suivaient la règle stricte et ne se comparent pas aux suivants. L'historique du benchmark ne contient aucun run jugé.

## 5. Le juge dans le benchmark

| Niveau | Questions | Juge seul | Génération seule (mesurée) |
|---|---|---|---|
| `smoke` | 28 | ≈ 0,7 $ | ≈ 0,10 $ |
| `dev` | 182 | ≈ 4,4 $ | ≈ 0,51 $ |
| `full` | 364 | ≈ 8,7 $ | ≈ 1,04 $ |

Le coût mesuré est de 0,024 $ par question (environ 3 000 jetons en entrée et 2 600 en sortie, surtout du raisonnement). L'estimation de `bench estimate` l'utilise désormais (`DEFAULT_JUDGE_USD`).

**Recommandation** : le juge reste désactivé par défaut. On l'active avec `--judge` dans deux cas :

- sur un run d'entraînement, quand un changement peut faire bouger la justesse : modèle de génération ou de vérification, prompt de génération ou de vérification, règle de clé ;
- sur le run complet de référence d'une version.

Raisons :

- Les métriques gratuites (livraison, couverture, rejets, coût) suffisent à la plupart des réglages.
- Le vérifieur laisse passer peu de défauts (2 % des questions livrées selon la référence) : le juge ne fait bouger la décision que si un changement touche la justesse.
- 4,4 $ par run d'entraînement dépasse le seuil d'1 $ à partir duquel il faut demander à Baptiste : l'activer reste une décision explicite.

Les rapports publient la clé exacte et la fidélité comme des mesures, les trois autres critères comme des indications.

## 6. Critères pédagogiques : comment les vérifier plus tard

Proposition, sans dépense dans cette tâche :

- **Distracteurs plausibles** : réutiliser l'étude de devinabilité menée en parallèle (`docs/research/GUESSABILITY.md`, pas encore fusionnée). Un lecteur sans le document (Claude, à l'aveugle) y note, pour presque toutes les questions livrées du run de référence, quels distracteurs il élimine par le simple bon sens, et pourquoi (exclu par l'énoncé, incohérent, absurde, formulation absolue, de nature différente). Ces étiquettes servent de vérité pour `distractors_plausible` : on fait juger 60 à 80 de ces questions, tirées par strate, et on calcule sensibilité et spécificité comme ici. Coût : environ 1,5 à 2 $ de juge, 0 $ d'étiquetage.
- **Difficulté et énoncé autonome** : un petit échantillon (40 à 60 questions) étiqueté par Claude à l'aveugle selon les définitions de F-10, contre-vérifié comme la référence. Coût OpenRouter : 0 $ pour les étiquettes, environ 1 à 1,5 $ pour le juge. La frontière facile/moyen (Q-13) devra d'abord être tranchée, sinon le juge et la référence mesureront deux choses différentes.

## 7. Biais et limites

- **Référence de modèles**, pas une vérité humaine (Claude, contre-vérifié par Mistral). Sur Belebele, Claude se montre sévère sur les mauvaises réponses impossibles à trancher : c'est la raison de ne pas caler le juge sur la règle stricte.
- **Famille** : la référence (Claude) et le générateur (Claude Haiku) sont des modèles d'Anthropic. Le juge est d'une quatrième famille (Google), distincte du générateur, du vérifieur (OpenAI) et du solveur à l'aveugle (DeepSeek).
- **Petits échantillons** : 6 défauts de la référence selon le PRD sur 220 items. Les bornes basses des sensibilités sur un seul split sont de 57 à 68 %. Le respect de N-3 repose sur les estimations ponctuelles, avec les intervalles publiés à côté, comme le PRD le demande.
- **Citations décalées** : les défauts plantés `wrong_passage` sont plutôt visibles, car le passage voisin parle souvent d'autre chose. Leur taux de détection surestime sans doute celui de défauts plus fins (une citation sur le bon sujet qui n'établit pas la réponse). À l'inverse, un voisin peut encore soutenir la réponse (les passages se recouvrent de 150 caractères) : un défaut planté n'en est alors pas un, ce qui joue dans l'autre sens.
- **Questions candidates, pas livrées** : la référence contient des questions acceptées et rejetées par le vérifieur. Les questions livrées sont plus propres en moyenne : la spécificité y compte davantage que la sensibilité.
- **Un seul run par configuration** : la variance d'un appel à l'autre du juge n'est pas mesurée. Sur 20 items jugés deux fois à deux efforts différents, la clé exacte a donné 19 verdicts identiques.

## 8. Dépense

| Commande | Items | Plafond | Dépense | Par appel |
|---|---|---|---|---|
| `dev`, effort par défaut | 33 | 0,70 $ | 0,806 $ | 0,0243 $ |
| `dev`, effort `low` | 20 | 0,30 $ | 0,281 $ | 0,0139 $ |
| `test`, effort par défaut | 35 | 0,88 $ | 0,843 $ | 0,0239 $ |
| **Total** | | **2,00 $** | **1,930 $** | |

Le premier run a dépassé son plafond de 0,106 $ : le plafond n'était vérifié qu'au lancement de chaque appel, et les appels déjà partis se terminaient. `run_budgeted` compte maintenant les appels en cours au coût moyen (`reserve_in_flight`), et les deux runs suivants sont restés sous leur plafond. Le plafond global de 2 $ est respecté.

## 9. Reproduire

```bash
# gratuit : sélection et estimation
uv run quiztonic bench judge-calibrate --split dev --clean 14 --wrong-key 3 \
  --true-distractor 3 --wrong-passage 5 --dry-run
# payant (~0,85 $ par split avec ces tailles ; ajouter --reasoning low --limit 20 pour l'essai rejeté)
uv run --env-file .env quiztonic bench judge-calibrate --split dev --clean 14 --wrong-key 3 \
  --true-distractor 3 --wrong-passage 5 --budget-usd 0.9
uv run --env-file .env quiztonic bench judge-calibrate --split test --clean 16 --wrong-key 3 \
  --true-distractor 3 --wrong-passage 5 --budget-usd 0.9 --reason "…"
# gratuit : réécrire le Markdown d'un rapport depuis son JSON
uv run quiztonic bench judge-report --report evals/results/bench-v1/components/<rapport>.json
```

Options utiles : `--reasoning low|medium|high`, `--model <autre juge>` (refusé s'il est de la famille du générateur, du vérifieur ou du solveur), `--prompt-file <prompt candidat>`, `--limit N`.

## Fichiers

- Rapports : `components/2026-12-04_judge-calibration_dev_google-gemini-4-hydrogen_03b91c2fe417.{json,md}`, `…_dev_google-gemini-4-hydrogen@low_03b91c2fe417.{json,md}`, `…_test_google-gemini-4-hydrogen_03b91c2fe417.{json,md}`.
- Code : `evals/bench/judge_calibration.py`, `evals/judge.py`, commande `judge-calibrate` et `judge-report` dans `src/quiztonic/cli/measure/judge.py`, tests `tests/unit/test_judge_calibration.py`.
