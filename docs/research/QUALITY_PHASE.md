# Phase qualité, étape 1 : les questions faciles à une seule bonne réponse

> **État au 2026-12-04** : mesure de départ faite (deux runs du jeu d'entraînement, référence faite par des modèles sur un run). La définition de « facile » et les seuils restent à valider par Baptiste ; aucun réglage n'est lancé.

| | |
|---|---|
| **Date** | 2026-12-04 |
| **Base** | PRD 0.23 (F-10, F-13, N-3, N-7), DESIGN 0.32 (C-39), banc qualité `bench-v1` 1.2.0, configuration actuelle `f6d0da0a` ; références `dev` : `2026-12-04_dev_f6d0da0a_nojudge-3` (profil mélangé) et `2026-12-04_dev-easy-single_f6d0da0a_nojudge_r1` (profil `easy-single`) |
| **Ordre de développement** | décidé le 2026-12-04 : les formats d'abord, puis la qualité pas à pas, en commençant par les questions faciles à une seule bonne réponse |
| **Dépense** | 0,64 $ (0,55 €) : test rapide `easy-single` 0,03 $, puis mesure de départ 0,62 $ (détail au §4.1) ; juge éteint, sans trace |
| **Taux** | 1 $ = 0,86 €, comme dans [COST_LEVERS.md](COST_LEVERS.md) |
| **Calculs** | [`scripts/quality_phase_stats.py`](scripts/quality_phase_stats.py) et [`scripts/easy_reference_items.py`](scripts/easy_reference_items.py), gratuits et hors ligne |

## En bref

**Ce qui est fait.** La mesure de départ des questions faciles à une seule bonne réponse est faite. Elle comprend :

- deux runs du jeu d'entraînement, chacun de 182 questions ;
- un test de réponse sans le document ;
- le vérifieur sur les questions publiques Belebele ;
- une référence faite par des modèles (Claude, puis Mistral en second avis, puis un arbitrage) sur les 182 questions d'un run.

Coût réel : 0,62 $ (0,53 €). Aucun réglage n'a été lancé.

**Ce qu'elle dit :**

- **Les questions faciles sont presque toutes justes.** La référence trouve 3 défauts sur 182 (2 %) :
  - une bonne réponse que le document n'établit pas ;
  - une question à deux bonnes réponses, parce que le même institut y apparaît sous deux noms ;
  - une mauvaise réponse que le document ne permet pas d'écarter.

  Les trois viennent de longs textes historiques. 2 citations sur 182 ne prouvent pas assez la réponse.
- **Le service suit** :
  - 100 % des questions livrées ;
  - 0,0009 € par question, la moitié du profil mélangé ;
  - 45 s au pire par document, contre 106 à 120 s en profil mélangé.
- **Le point faible est la devinabilité.**
  - 8 questions sur 10 se devinent sans lire le document, et toutes sur les petits textes de culture générale.
  - Sur les documents aux faits inventés, 1 sur 2 se devine, contre 40 % visés.
  - 4 bonnes réponses sur 10 sont l'option la plus longue, alors que le hasard en donnerait 2,5.
- **Le vérifieur reste à trancher.** Sur Belebele, il garde 86 % des bonnes questions (fourchette de 80 à 91), sous le seuil de 90 %. Mais Belebele reformule, ce que nos questions faciles ne font pas. Sur nos questions, il ne refuse que 9 % des premiers essais, toutes raisons confondues : ses refus à tort sont donc au plus de cet ordre.

| Seuil | Résultat | Verdict |
|---|---|---|
| Questions livrées ≥ 98 % | 100 % (2 runs) | **passe** |
| Bonnes réponses fausses ≤ 3 % | 3 défauts sur 182, vrai taux au plus 4,2 % | **passe** |
| Citations qui ne prouvent pas ≤ 3 % | 2 sur 182, au plus 3,4 % | **passe** |
| Le vérifieur garde ≥ 90 % des bonnes questions | 86 % sur Belebele (80 à 91) | **à confirmer**, penche vers manqué |
| Le vérifieur attrape une mauvaise clé ≥ 95 % | 99 % | **passe** |
| Coût ≤ 0,0018 € par question | 0,0009 € | **passe** |
| Pire temps ≤ 90 s | 44 et 48 s | **passe** |
| Refus au premier essai ≤ 15 % (non bloquant) | 14 % (10 à 20) | **à confirmer** |
| Devinable, faits inventés ≤ 40 % (indicatif) | 50 % (35 à 65) | **au-dessus**, à confirmer |

**À décider (Baptiste) :**

1. **La définition de « facile » et les seuils** (§2.3, §3), inchangés depuis la proposition.
2. **Mesurer le vérifieur sur nos propres questions** avant d'y toucher. On annoterait de la même façon les 32 premiers essais qu'il a refusés, pour environ 0,02 €. C'est la mesure directe du seuil manquant ; Belebele n'est qu'un substitut.
3. **Le premier chantier : les mauvaises réponses** (§5, point 2). Elles sont le premier motif de refus, et elles expliquent la devinabilité et l'indice de la réponse la plus longue.

La proposition elle-même (définition, seuils, ordre des chantiers) n'a pas changé. Les §2 et §3 la détaillent, le §4 donne les résultats de la mesure de départ et le §5 l'ordre des chantiers, mis à jour.

## 1. Le point de départ

### 1.1 Ce que le benchmark demandait

Le manifeste figé fixe, pour chaque document, le nombre de questions et leur mélange. Sur 31 documents sur 33, c'est environ 30 % de faciles, 50 % de moyennes et 20 % de difficiles, avec 30 % de questions à plusieurs bonnes réponses. Une mesure du produit entier mêle donc tous les genres de question. Une amélioration des questions faciles s'y noierait : elles ne pèsent qu'environ 50 questions sur 182 dans le jeu d'entraînement, dont 37 à une seule bonne réponse.

Le profil `easy-single` garde le nombre de questions, la zone éventuelle et la graine de chaque document, et ne change que le genre demandé. Les 182 questions du jeu d'entraînement deviennent toutes faciles et à une seule bonne réponse. La règle de comparaison reste la même : même version du benchmark, même niveau, même texte lu, et maintenant même profil.

### 1.2 Ce qu'on sait déjà des questions faciles

Dans les deux runs d'entraînement de la configuration actuelle qui lisent le texte d'aujourd'hui (`f6d0da0a`, profil `mixed` : `nojudge-2` et la référence `nojudge-3`) :

- **refus au premier essai** : 4 et 5 questions faciles à réponse unique sur 37 (11 et 14 %), contre 18 à 24 % pour les moyennes et 36 à 46 % pour les difficiles, toujours à réponse unique. Motifs : mauvaises réponses jugées trop faciles à écarter (4), bonne réponse contestée (2), options invalides (1), difficulté jugée non conforme (1), délai dépassé (1) ;
- **devinables sans le document** : 74 % des questions faciles, contre 84 % des moyennes et 80 % des difficiles. Le hasard donne 25 %. Pour les faciles, c'est surtout le savoir du domaine qui permet de deviner : 46 % des questions devinées, contre 53 % de bon sens pour les moyennes ([GUESSABILITY.md](GUESSABILITY.md), §3) ;
- **défauts selon la référence** : 2 questions faciles à réponse unique sur 55 relues (4 %). Toutes deux ont une mauvaise réponse que le document ne permet pas d'écarter.

Le test rapide `easy-single` (3 documents, `2026-12-04_smoke-easy-single_f6d0da0a_nojudge`) :

| Mesure | Résultat |
|---|---|
| Questions livrées | 28 sur 28 |
| Refus au premier essai | 5 questions sur 28 (17,5 % en moyenne par document). Motifs : mauvaises réponses trop faciles à écarter (3), doublon (2), bonne réponse contestée (1) |
| Couverture | 82,5 % |
| Coût par question livrée | 0,0012 $ (0,0010 €) |
| Pire temps (p95) | 23 s par document |

Un test rapide ne voit que les écarts de plus de 15 points ([BENCHMARK_STRATEGY.md](BENCHMARK_STRATEGY.md), §4.3) : ces chiffres montrent que l'outil marche, pas un niveau de qualité. Deux signaux à surveiller sur la mesure de départ, sans conclure :

- les **doublons**, qui n'apparaissaient pas en profil mélangé ;
- la **couverture**, plus basse que celle du dernier test rapide mélangé (97 %). Mais ce test date d'une autre configuration, et le hasard du test rapide est trop grand pour comparer.

## 2. Une définition ferme de « facile »

### 2.1 Ce qui est écrit aujourd'hui

| Où | Texte |
|---|---|
| PRD F-10 | « rappel d'un fait explicite d'un seul passage » |
| Consigne du générateur | demander un fait qu'**une phrase** des passages principaux énonce ; la bonne réponse peut reprendre ses mots |
| Vérifieur, critère (d) | la question correspond à « rappel d'un fait explicite d'un seul passage », « ni plus simple, ni plus exigeante », jugé sur le raisonnement nécessaire pour établir la bonne réponse |
| Juge, critère difficulté | même définition ; **non calibré** : il ne trouve la difficulté conforme que pour 6 bonnes questions sur 10 ([JUDGE_CALIBRATION.md](../../evals/results/bench-v1/JUDGE_CALIBRATION.md)) |
| PRD Q-13 (question ouverte) | les définitions de facile et de moyen se chevauchent sur le rappel reformulé ; piste notée : « moyen » exige d'autres mots, « facile » accepte la reprise quasi littérale |

Deux flous :

- **« Passage » n'est pas « phrase ».** Pour le produit, un passage est un morceau de 1 200 caractères, soit plusieurs phrases. Le générateur vise une phrase, le vérifieur un passage : une question qui combine deux phrases d'un même passage est « facile » pour le vérifieur, et pas pour le générateur.
- **« Rappel » n'existe pas dans un QCM.** Un QCM montre les réponses : l'élève reconnaît la bonne, il ne la retrouve pas de mémoire.

### 2.2 Ce que disent les références

- **Bloom révisé** (Anderson et Krathwohl 2001 ; Krathwohl 2002) : le niveau « se souvenir » regroupe **reconnaître** et **se rappeler**. Le niveau « comprendre » commence avec **interpréter**, dont la reformulation est un synonyme. La taxonomie classe le travail de l'élève, pas l'écriture de la question. Il en découle (c'est une lecture, pas une citation) que repérer une affirmation écrite comme dans le document relève de « se souvenir », et faire le lien avec une reformulation relève de « comprendre ». C'est exactement la frontière actuelle entre facile et moyen dans la consigne du générateur.
- **Les jeux de données publics ne définissent pas la difficulté par la question elle-même, mais par qui échoue** :
  - ARC (Clark et al. 2018) : une question est « Challenge » si un moteur de recherche et un modèle de cooccurrence de mots échouent tous les deux ;
  - Gao et al. (2019) : facile si deux modèles de lecture répondent, difficile si les deux échouent ;
  - QuALITY (Pang et al. 2022) : difficile si au moins 3 lecteurs pressés sur 5 se trompent ;
  - Sugawara et al. (2018) : **facile si la réponse se trouve dans la phrase du texte la plus proche de la question**.
- **Les niveaux de RACE** (Lai et al. 2017) suivent l'âge de l'examen, pas une difficulté mesurée. Mais ses auteurs classent les questions de la plus simple à la plus dure : correspondance de mots, reformulation, raisonnement sur une phrase, raisonnement sur plusieurs phrases.
- **Belebele** (Bandarkar et al. 2024) n'a pas de niveaux. Ses consignes demandent l'inverse de notre « facile » : reformuler, et retirer les questions qu'un modèle de recoupement de mots résout.
- **La théorie classique des tests** définit la difficulté d'une question par la part d'élèves qui la réussissent : « facile » à partir de 85 % de réussite (Université de Washington).

Notre « facile » correspond donc au plus bas échelon de ces échelles : la correspondance de mots de RACE, le « facile » de Sugawara. C'est assumé : ces questions vérifient qu'on a lu et retenu, pas qu'on a compris.

### 2.3 Définition proposée

> **Facile** : l'élève **reconnaît un fait que le document énonce explicitement dans une phrase** (deux phrases qui se suivent au plus).
>
> - **L'énoncé** demande ce fait directement : qui, quoi, quand, combien, quel terme.
> - **La bonne réponse** peut reprendre les mots de cette phrase.
> - **Les trois mauvaises réponses** sont du même type et viennent du document : des valeurs, noms ou termes qu'il attache à autre chose. Seul celui qui a repéré la phrase peut trancher.
> - **Ni combinaison de deux faits, ni conclusion, ni reformulation nécessaire** : avec une reformulation, la question devient moyenne.
>
> **Test opérationnel** : un lecteur à qui l'on donne **la seule phrase citée** trouve la bonne réponse, et les mots porteurs de la bonne réponse figurent dans cette phrase.

Ce test rend la définition mesurable sans juge non calibré :

- **Ancrage** (gratuit, à coder) : la part des questions faciles dont la bonne réponse reprend l'essentiel des mots porteurs d'une seule phrase citée. C'est la définition de Sugawara appliquée à nos citations.
- **Réponse avec la phrase seule** (quelques centimes, à coder) : un petit modèle reçoit la question et la seule phrase citée, et doit trouver la bonne réponse. `answer-check` le fait déjà pour les questions difficiles, avec un passage ; l'étendre aux faciles est un petit changement. C'est la mesure de « réponse possible avec le texte » de Säuberli et Clematide (2024), et elle contrôle aussi la clé : si le modèle choisit une autre option avec la bonne phrase sous les yeux, la question est ambiguë.

Changements à faire si la définition est adoptée (pas dans cette PR, puisque rien n'est réglé ici) :

- dans le PRD (F-10), « rappel » devient « reconnaissance » et « un seul passage » devient « une phrase d'un passage » ;
- le vérifieur et le juge reçoivent le même texte (`DIFFICULTY_DEFINITIONS`) ;
- les deux indicateurs ci-dessus sont ajoutés au rapport.

### 2.4 Ce que le vérifieur contrôle, et ce qu'il ne contrôle pas

Pour chaque question, le vérifieur (gpt-oss-120b) juge chaque option, vraie, fausse ou indécidable, contre les meilleurs passages du document entier. Puis il juge cinq critères :

- **(a) fidélité** : les passages cités soutiennent les bonnes réponses ;
- **(b) clé exacte** : exactement une option vraie ;
- **(c) mauvaises réponses plausibles** ;
- **(d) difficulté conforme** ;
- **(e) énoncé compréhensible sans le document**.

Avant lui, des contrôles automatiques et gratuits vérifient :

- quatre options distinctes et une clé valide ;
- les citations retrouvées mot pour mot ;
- chaque bonne réponse soutenue par une citation ;
- la langue ;
- pas de « laquelle n'est pas » ;
- pas de doublon d'une question déjà acceptée.

Si une mauvaise réponse reste indécidable, un troisième modèle relit la question sans la clé (règle (b)).

Il ne contrôle pas :

- **que la bonne réponse tient dans une phrase citée.** Pour une question facile, c'est pourtant la définition. Quand on remplace exprès le passage cité par son voisin, le vérifieur ne s'en aperçoit que 9 fois sur 38 ([REFERENCE.md](../../evals/results/bench-v1/REFERENCE.md)) ;
- **qu'on ne peut pas deviner sans lire.** Son critère (c) écarte les mauvaises réponses absurdes, pas celles qu'un lecteur cultivé élimine ;
- **les indices de forme**, comme la longueur des options ou les mots repris de l'énoncé : la consigne du générateur les interdit, mais rien ne les mesure.

## 3. Les seuils de sortie

« La qualité est bonne sur les questions faciles à réponse unique » veut dire : sur le jeu d'entraînement en profil `easy-single`, avec la configuration candidate, **tous les seuils bloquants passent**. Le jeu d'examen ne sert qu'à la fin, pour confirmer une fois (au plus 3 lectures par version du benchmark).

### 3.1 Tableau

Coûts d'un run d'entraînement (182 questions). « Gratuit » veut dire lu dans le rapport du run. La colonne « Aujourd'hui » donne l'état avant la mesure de départ ; ses résultats sont au §4.2.

| # | Seuil | Valeur | Comment on le mesure | Coût par run | Runs pour décider | Aujourd'hui |
|---|---|---|---|---|---|---|
| 1 | Questions livrées | **≥ 98 %**, plancher bloquant 95 % (manifeste) | rapport du run | gratuit (le run lui-même : 0,21 à 0,39 $, soit 0,18 à 0,34 €) | 1 si 181 ou 182 sur 182 ; sinon 2 | 100 % (smoke) ; 98 et 100 % (dev mélangé, 2 runs ; la référence en livre 178 sur 182) |
| 2 | Bonne réponse exacte | **≤ 3 %** de questions livrées fausses : au plus 5 sur 182 | référence faite par des modèles, ou juge calibré | 0,25 $ (0,22 €) en référence ; 4,4 $ (3,78 €) au juge | 1 run annoté ; 2 pour une borne plus serrée | ~2 % (référence, profil mélangé) |
| 3 | Citation qui prouve la réponse | **≤ 3 %** : au plus 5 sur 182 | idem | inclus dans le #2 | idem | ~1 défaut naturel sur 220 (référence) |
| 4 | Le vérifieur garde les bonnes questions | **≥ 90 %** (PRD N-3) | Belebele, 139 questions affirmatives à clé humaine ; en appoint, les questions faciles relues de la référence | 0,16 $ (0,14 €) ; référence gratuite | 1 (l'échantillon est fixe) | **87 %** (80 à 92) Belebele ; **83 %** (71 à 91) référence : **manqué** |
| 5 | Le vérifieur attrape une mauvaise clé | **≥ 95 %** | Belebele, clé fausse glissée exprès | inclus dans le #4 | 1 | 98 % |
| 6 | Coût par question livrée | **≤ 0,0021 $ (0,0018 €)**, soit pas plus que le mélange actuel | rapport du run | gratuit | 1 | 0,0012 $ (smoke) |
| 7 | Pire temps (p95 par document) | **≤ 90 s** (PRD N-7) | rapport du run | gratuit | 1 si ≤ 70 s ; sinon 2 (±20 s selon la charge du fournisseur) | 23 s (smoke, documents courts) ; 106 et 120 s (dev mélangé, 2 runs) : **au-dessus** en profil mélangé |
| 8 | Refus au premier essai | **≤ 15 %**, non bloquant (coût et délai) | rapport du run | gratuit | 2 (un run : ±7 points) | 18 % (smoke, 28 questions) ; 11 et 14 % (faciles à réponse unique du dev mélangé) |
| 9 | Devinable sans le document, documents aux faits inventés | **≤ 40 %** (hasard : 25 %), **indicatif** | `answer-check` sur les 2 documents `fiction-*` du jeu d'entraînement (20 questions par run) | 0,035 $ (0,03 €) pour tout le run | 3 (60 questions : ±11 points) | **50 %** des réponses uniques (10 sur 20, référence) ; 59 % en regroupant 61 questions ([GUESSABILITY.md](GUESSABILITY.md)) : **au-dessus** |
| 10 | Devinable sans le document, tous documents | **suivi seulement**, sans seuil | `answer-check` | inclus dans le #9 | — | 74 % des faciles (référence) |

Garde-fous déjà dans le manifeste, inchangés :

- 100 % de citations retrouvées ;
- aucune erreur de document ;
- couverture qui ne recule pas de plus de 5 points contre la mesure de départ `easy-single`.

### 3.2 Comment lire un seuil

Chaque mesure a un intervalle. Les questions d'un même document se ressemblent : les intervalles ci-dessous comptent donc 182 questions comme 91 indépendantes, une hypothèse prudente ([BENCHMARK_STRATEGY.md](BENCHMARK_STRATEGY.md), §4.3 ; Miller 2024, qui recommande de regrouper les erreurs par passage).

- **Passe** : tout l'intervalle est du bon côté du seuil.
- **Échoue** : tout l'intervalle est du mauvais côté.
- **À confirmer** : l'intervalle chevauche le seuil. On ajoute un run, au plus 3 au total, nombre décidé avant de regarder. On ne relance pas jusqu'à ce que ça passe.

Pour les seuils de défauts (#2 et #3), l'intervalle se lit autrement : on compte les défauts et on vérifie que la borne haute reste raisonnable.

| Défauts trouvés sur 182 questions | Vrai taux de défaut au plus (95 %) |
|---|---|
| 0 | 1,6 % |
| 2 | 3,4 % |
| 5 | 5,7 % |
| 8 | 7,8 % |

La règle « au plus 5 sur 182 » :

- passe 84 fois sur 100 quand le vrai taux est de 2 % ;
- passe 53 fois sur 100 quand il est de 3 % ;
- ne passe que 10 fois sur 100 quand il est de 5 %.

Avec deux runs annotés (364 questions, au plus 9 défauts), la borne descend à 4,3 %. Prouver un taux de défaut bas demande beaucoup de questions. Un échantillon de 100 questions jugées (2,06 €) ne suffit pas : avec 2 % de vrais défauts, il ne passerait la règle « au plus 1 défaut » que 40 fois sur 100.

### 3.3 Pourquoi ces seuils, et pas d'autres

- **Livraison (#1).** Les questions faciles sont les plus rapides à écrire et à vérifier : 98 % est atteignable et laisse une marge sous le plancher de 95 % du manifeste. Un run suffit, car 182 sur 182 donne déjà un intervalle de 96 à 100 %.
- **Justesse et citations (#2, #3).** C'est la promesse du produit : chaque question est juste et prouvée. Le juge n'est calibré que sur ces deux points ([JUDGE_CALIBRATION.md](../../evals/results/bench-v1/JUDGE_CALIBRATION.md)). Il a trouvé 8 questions fausses sur 8 et n'a accusé à tort aucune des 22 bonnes. On ne le sort donc qu'aux jalons. Entre deux jalons, la référence faite par des modèles coûte quinze fois moins cher :
  - Claude avec un raisonnement poussé, à l'aveugle, hors crédits OpenRouter ;
  - Mistral Large en second avis, environ 0,22 € pour 182 questions ;
  - un arbitrage des désaccords.

  Elle a servi à calibrer le juge, et Claude y trouve la bonne réponse de 97,5 % des questions Belebele corrigées par des personnes.
- **Le vérifieur (#4, #5).** Le PRD (N-3) demande qu'il garde au moins 9 bonnes questions sur 10, et Belebele est la mesure la plus proche d'une vérité humaine qu'on ait : 100 passages, chaque question en français et en anglais, des clés corrigées par des personnes. Ses questions affirmatives ressemblent à nos faciles et moyennes, et on n'y lit que le verdict sur la clé. Belebele ne suit pas nos règles de style, donc l'acceptation entière ne compte pas. Aujourd'hui, avec la règle (b) simulée, le vérifieur confirme 87 % des bonnes clés : c'est sous le seuil, mais l'intervalle (80 à 92 %) le chevauche. Sur les questions faciles relues de la référence, il en garde 44 sur 53 (83 %). Les 9 qu'il refuse sont refusées sur une clé contestée, que la règle (b) ne rattrape pas. Relancé sur le code actuel le 2026-12-04 : 86,4 % (§4.2).
- **Coût et délai (#6, #7).** Pas de nouvelle exigence : ne pas faire pire que le mélange actuel, et tenir la cible du PRD.
- **Refus au premier essai (#8).** C'est un coût, pas un défaut visible : un refus coûte un nouvel essai. Ce seuil n'est pas bloquant, comme dans le manifeste.
- **Devinabilité (#9, #10).** C'est le plus grand écart de qualité connu : 74 % des questions faciles se devinent sans lire. Mais pour une question facile, c'est surtout le savoir du domaine qui permet de deviner, et seules les deux décisions produit reportées le 2026-12-04 le réduiraient : des questions sur ce que seul le document dit, et une part de questions à plusieurs bonnes réponses. Un seuil bloquant serait donc impossible à atteindre par du réglage. Je propose plutôt :
  - de suivre le taux sur tous les documents, sans seuil ;
  - de mettre un seuil indicatif sur les **documents aux faits inventés**, où aucun savoir n'aide. Au-dessus du hasard (25 %), ce qui se devine y vient de défauts d'écriture : des indices dans l'énoncé, des mauvaises réponses qu'on écarte par bon sens. C'est la mesure de « devinabilité » de Säuberli et Clematide (2024). Balepur et al. (2024) montrent que des modèles battent le hasard à partir des seules réponses proposées.

  Avec 20 questions de ces documents par run, il faut trois runs pour un intervalle de ±11 points. La cible de 40 % est celle des jeux écrits avec soin par des personnes : sans le texte, on y trouve 37 % (OneStopQA) à 47 % (RACE) des réponses ([GUESSABILITY.md](GUESSABILITY.md), §4). Nos questions à réponse unique en sont à 50 à 59 % : c'est la cible du chantier 2 (§5).

## 4. La mesure de départ (faite le 2026-12-04)

### 4.1 Ce qui a été lancé

| Étape | Commande | Coût réel |
|---|---|---|
| Deux runs d'entraînement `easy-single` | `quiztonic quality run --tier dev --profile easy-single --repeat 2 --budget-usd 0.8` | 0,325 $ (estimation 0,42 $) |
| Devinabilité des deux runs | `quiztonic answer-check --model openai/gpt-oss-120b --budget-usd 0.1`, une fois par run | 0,033 $ |
| Le vérifieur sur Belebele, code actuel | `quiztonic quality belebele --budget-usd 0.2` | 0,142 $ |
| Justesse et citations du run 1 | Claude (Opus 5.5, raisonnement poussé) à l'aveugle, 6 lots ; Mistral Large en second avis (`quality annotate-llm`, trois documents relancés après des refus « service saturé ») ; arbitrage des 4 désaccords par Claude au raisonnement maximal | 0,116 $ (Mistral) ; Claude hors crédits OpenRouter |
| **Total** | | **0,615 $ (0,53 €)**, sous le plafond de 1,26 $ |

Résultats versionnés :

- **runs** : `evals/results/bench-v1/runs/2026-12-04_dev-easy-single_f6d0da0a_nojudge_r1` et `_r2`. Le run 1 est la référence `easy-single` du jeu d'entraînement ; le run 2 sert de second échantillon, à passer avec lui comme base de `quality compare`.
- **tests de réponse** : `components/2026-12-04_answer_openai-gpt-oss-120b_44cf8c2e` et `_4da7f586`.
- **Belebele** : `components/2026-12-04_belebele_bench-v1_openai-gpt-oss-120b_c85f3220`.
- **référence** : [`components/easy-single-reference/`](../../evals/results/bench-v1/components/easy-single-reference/README.md).

### 4.2 Les seuils

Intervalles à 95 %. Pour les taux par run, les questions d'un même document comptent pour moitié (effet de grappe de 2, §3.2). Pour les défauts, on donne la borne haute du vrai taux.

| # | Seuil | Résultat | Intervalle | Runs | Verdict |
|---|---|---|---|---|---|
| 1 | Questions livrées ≥ 98 % | 182 sur 182, deux fois | 97,9 à 100 % | 2 | **passe** (règle du §3.1 : 181 ou 182 sur 182) |
| 2 | Bonne réponse exacte : au plus 5 défauts sur 182 | **3 sur 182** (1,6 %) | vrai taux au plus 4,2 % | 1 run annoté | **passe** |
| 3 | Citation qui prouve : au plus 5 sur 182 | **2 sur 182** (1,1 %) | au plus 3,4 % | 1 run annoté | **passe** |
| 4 | Le vérifieur garde ≥ 90 % des bonnes questions | Belebele, 147 questions affirmatives : **86,4 %** (règle b simulée) ; 63,9 % avec la règle stricte | 80 à 91 % | 2 mesures du vérifieur (87 % le 2026-12-03) | **à confirmer**, penche vers manqué |
| 5 | Le vérifieur attrape une mauvaise clé ≥ 95 % | 98,6 % (règle b) ; 99,3 % (règle stricte) | 95 à 100 % | 1 | **passe** |
| 6 | Coût par question livrée ≤ 0,0021 $ | 0,0011 et 0,0010 $ (0,0009 €) | — | 2 | **passe** |
| 7 | Pire temps (p95) ≤ 90 s | 48 et 44 s | — | 2 | **passe** (sous 70 s) |
| 8 | Refus au premier essai ≤ 15 % (non bloquant) | 10,8 et 16,2 % par document ; 51 questions sur 364 (14 %) | 10 à 20 % | 2 | **à confirmer** |
| 9 | Devinable, faits inventés ≤ 40 % (indicatif) | 10 sur 20, deux fois : **50 %** | 35 à 65 % | 2 (3 prévus) | **au-dessus**, à confirmer |
| 10 | Devinable, tous documents (suivi) | 297 sur 364 : **82 %** ; petits textes de culture générale 72 sur 72, documents réels 81 %, faits inventés 50 % | 75 à 86 % | 2 | suivi |

Garde-fous : 100 % des citations retrouvées mot pour mot, aucune erreur de document. La couverture est de 89,6 et 91,2 %, contre 92,5 % pour la référence en profil mélangé ; c'est la base de non-régression du profil `easy-single`.

**Verdict.** Tous les seuils bloquants mesurés sur les questions passent, sauf un : celui du vérifieur (#4). Il n'est mesuré que sur Belebele, et sa fourchette chevauche le seuil.

On ne peut pas trancher #4 en relançant Belebele : l'échantillon est fixe, 147 questions, et deux mesures donnent déjà 86 et 87 %. Il faut une mesure sur nos propres questions faciles :

- **indirecte, gratuite.** Le vérifieur ne refuse que 32 premiers essais sur 364 (9 %, de 6 à 14 %), dont 6 sur la bonne réponse. Même si toutes ces questions étaient bonnes, il en garderait 91 %.
- **directe, environ 0,02 €.** Il faut annoter ces 32 questions refusées, comme le run 1 : Claude à l'aveugle, Mistral en second avis, puis un arbitrage. La part de bonnes questions parmi elles donne le vrai taux de refus à tort.

### 4.3 Ce que montrent les questions

- **Les 3 défauts** (référence, confiance basse : chacun est passé par l'arbitrage) :
  - *Égyptologie (Maspero)* : « Quel volume ouvre la série en 1900 ? ». Le document ne nomme pas le volume d'ouverture, et la bonne réponse proposée fait partie des volumes suivants. La citation ne prouve rien.
  - *Égyptologie* : « Quelle fonction exerce Foucart depuis 1915 ? ». Le document appelle le même institut de trois noms, et une mauvaise réponse en reprend un. Il y a donc deux bonnes réponses.
  - *Révolution (Thiers)* : « Quel ministre renvoyé déclencha la colère des Parisiens ? ». Montmorin est renvoyé dans la même nouvelle que Necker ; le document ne permet donc pas de l'écarter.

  Les trois défauts tiennent à la longueur et au style des textes du 19ᵉ siècle : noms qui varient, listes d'ouvrages. Aucun ne vient d'une question qui combinerait plusieurs faits.
- **Les refus au premier essai** (51 questions sur 364) :
  - mauvaises réponses jugées trop faciles à écarter : 23 motifs ;
  - doublons d'une question déjà acceptée : 9 ;
  - citations introuvables mot pour mot : 6 ;
  - bonne réponse contestée : 6 ;
  - difficulté jugée non conforme : 4 ;
  - autres : 8.

  Les doublons se confirment (2,5 % des premiers essais), mais ils coûtent peu : chacun n'exige qu'un nouvel essai.
- **La devinabilité vient de deux sources.**
  - **Le savoir général.** Les quatre petits textes de culture générale (Révolution, vaccins, photosynthèse, tectonique) se devinent à 100 % : ces questions ne vérifient pas la lecture.
  - **Des défauts d'écriture.** Sur les faits inventés, 1 question sur 2 se devine. Et 39 % des bonnes réponses sont l'option la plus longue, contre 25 % attendus : c'est un indice de forme que les guides d'écriture déconseillent (Haladyna et al. 2002, règle 24). Le modèle du test ne s'en sert pourtant pas : il devine moins bien quand la bonne réponse est la plus longue (75 %) que quand elle ne l'est pas (86 %).
- **Accord des annotateurs.** Claude et Mistral donnent les mêmes étiquettes sur 178 questions sur 182 (99 % des options). Mistral ne voit presque aucun défaut : sur les 4 désaccords, l'arbitrage confirme les 3 défauts vus par Claude et corrige une étiquette décalée de Mistral.

### 4.4 Limites

- **Une référence de modèles, pas une vérité humaine** :
  - Claude annote des questions écrites par un autre modèle Claude ;
  - Mistral, d'une autre famille, sert de contrepoids, mais il voit moins de défauts ;
  - l'arbitre est aussi un Claude.

  Une erreur partagée par Claude et Mistral passerait inaperçue.
- **Un seul run annoté.** Avec 182 questions, la borne haute du taux de défauts reste à 4,2 % : c'est assez pour le seuil de 3 % tel qu'il est écrit (au plus 5 défauts), pas pour prouver un taux sous 2 %.
- **Un arbitrage partiel.** Pour la question sur Thiers, l'arbitre a jugé sur des extraits mot pour mot du document, relevés par un agent limité au fichier d'arbitrage : le texte entier ne tenait plus dans son contexte. Son verdict rejoint celui de Claude.
- **Trois documents rejoués.** Pour les trois documents du test rapide, le run 1 rejoue tel quel l'échantillon du test rapide (cache des réponses). Ce n'est pas un problème pour cette mesure, mais le test rapide et le run 1 ne sont pas indépendants sur ces 28 questions.
- **Belebele mesure des passages courts**, écrits par des personnes qui reformulent : c'est un substitut pour le seuil #4, pas la mesure du produit.

## 5. L'ordre des chantiers

Chaque chantier se mesure d'abord par la voie la moins chère : rejeu des questions enregistrées (quelques centimes), puis test rapide (0,03 €), puis jeu d'entraînement (0,20 à 0,35 € le run). Sa réussite se lit sur les seuils du §3.

1. **Mesure de départ et définition (§2.3, §4).** La mesure de départ est faite (0,53 €). Restent la définition, à valider, et ses deux indicateurs, à coder : l'ancrage (gratuit) et la réponse avec la phrase seule (quelques centimes).
2. **Des mauvaises réponses moins faciles à écarter.** La mesure de départ le confirme comme premier chantier :
   - c'est le premier motif de refus au premier essai (23 motifs sur 51 questions refusées) ;
   - 1 question sur 2 se devine sur les faits inventés ;
   - 39 % des bonnes réponses sont l'option la plus longue.

   Ce constat rejoint les trois runs mélangés du §1.2 (7 motifs sur 15). C'est aussi ce qui reste devinable par défaut d'écriture : une question à réponse unique sur deux se résout par le bon sens ([GUESSABILITY.md](GUESSABILITY.md)), et la consigne « réponses rivales » n'a gagné que 7 points ([PROMPT_A.md](../../evals/results/bench-v1/PROMPT_A.md)).
   - **La piste** : pour une question facile, des mauvaises réponses prises dans le document, des valeurs, noms ou termes qu'il attache à autre chose, comme le demande la définition. Haladyna et al. (2002) recommandent des mauvaises réponses plausibles tirées des erreurs typiques des élèves, et sans indice de forme.
   - **Mesure** : devinabilité sur les documents aux faits inventés, refus au premier essai, et part des bonnes réponses qui sont l'option la plus longue (gratuit, dans le rapport du test de réponse).
   - **Coût** : un test rapide, puis un run d'entraînement (moins de 0,40 €).
3. **Les bonnes questions que le vérifieur refuse à tort.** C'est le seul seuil bloquant non tranché (#4). Ces refus coûtent un nouvel essai et du délai, et peuvent faire manquer une zone du document.
   - **D'abord mesurer** : annoter les 32 premiers essais qu'il a refusés dans les deux runs, environ 0,02 €. Si moins de 10 % des bonnes questions sont refusées, le seuil passe et le chantier tombe.
   - **Sinon, la piste** : comprendre pourquoi il conteste des clés justes sur des faits énoncés en toutes lettres (9 des 53 bonnes questions faciles de l'ancienne référence).
   - **Mesure** : rejeu du vérifieur sur ces questions et sur Belebele, pour quelques centimes, avant tout run.
4. **Le contrôle des citations.** Le vérifieur ne repère que 9 citations décalées exprès sur 38.
   - **La piste** : pour une question facile, un contrôle automatique et gratuit, qui vérifie que les mots de la bonne réponse sont dans une phrase citée. C'est l'indicateur d'ancrage du §2.3, utilisé comme contrôle.
   - **Mesure** : rejeu avec des citations décalées exprès (`replay-verifier --plant wrong_passage`, quelques centimes).
   - **Priorité basse** : la mesure de départ trouve 2 citations insuffisantes sur 182.
5. **Les doublons.** Ils se confirment sur la mesure de départ (9 refus sur 364 premiers essais), et la couverture est d'environ 2 points sous le profil mélangé. Les questions faciles convergent vers les faits les plus saillants. La piste serait de signaler au générateur les faits déjà pris dans les zones voisines. Priorité basse : un doublon ne coûte qu'un nouvel essai.

Hors de cette étape :

- les **décisions produit sur la devinabilité**, reportées par Baptiste ;
- la **définition d'une question difficile** ([COST_LEVERS.md](COST_LEVERS.md), point 2), qui attend la fin des faciles ;
- les **leviers de coût** : une question facile coûte déjà moins cher que la moyenne.

Après les faciles, le même outil servira pour les moyennes : un profil `medium-single` s'ajoute en une ligne (skill `benchmark`).

## 6. Ce qui reste à décider

| Décision | Recommandation | Coût |
|---|---|---|
| Définition de « facile » (§2.3), mot « reconnaissance » dans le PRD, Q-13 tranchée côté facile | Adopter | 0 € |
| Seuils de sortie (§3) | Valider, avec la devinabilité en suivi et le vérifieur à 90 % | 0 € |
| Mesurer le vérifieur sur nos questions faciles refusées (§4.2) | Le faire avant tout réglage du vérifieur | ~0,02 € |
| Premier chantier (§5) | Les mauvaises réponses (point 2) | un test rapide puis un run, moins de 0,40 € |
| Justesse des réponses : référence faite par des modèles ou juge ? | La référence pour la mesure de départ et les étapes ; le juge au jalon de sortie, si le budget le permet | 0,22 € contre 3,78 € par run |

## 7. Sources

Vérifiées en ligne le 2026-12-04 (résumé ou section lus).

- Anderson, L. W. et Krathwohl, D. R. (dir.) (2001). *A Taxonomy for Learning, Teaching, and Assessing*. Longman. Résumé : Heer, R. (2012), *A Model of Learning Objectives*, Iowa State University, https://www.bu.edu/provost/files/2013/10/Anderson-Krathwohl-Revision-to-Blooms-Taxonomy-of-Educational-Objectives.pdf
- Krathwohl, D. R. (2002). *A Revision of Bloom's Taxonomy: An Overview*. Theory Into Practice 41(4), 212-218. https://doi.org/10.1207/s15430421tip4104_2
- Clark, P. et al. (2018). *Think you have Solved Question Answering? Try ARC*. https://arxiv.org/abs/1803.05457
- Lai, G. et al. (2017). *RACE: Large-scale ReAding Comprehension Dataset From Examinations*. EMNLP. https://arxiv.org/abs/1704.04683
- Pang, R. Y. et al. (2022). *QuALITY: Question Answering with Long Input Texts, Yes!* NAACL. https://arxiv.org/abs/2112.08608
- Sugawara, S. et al. (2018). *What Makes Reading Comprehension Questions Easier?* EMNLP. https://arxiv.org/abs/1808.09384
- Gao, Y. et al. (2019). *Difficulty Controllable Generation of Reading Comprehension Questions*. IJCAI. https://arxiv.org/abs/1807.03586
- Bandarkar, L. et al. (2024). *The Belebele Benchmark*. ACL. https://arxiv.org/abs/2308.16884
- University of Washington, Office of Educational Assessment. *Understanding Item Analyses*. https://www.washington.edu/assessment/scanning-scoring/scoring/item-analysis/
- Haladyna, T. M., Downing, S. M. et Rodriguez, M. C. (2002). *A Review of Multiple-Choice Item-Writing Guidelines for Classroom Assessment*. Applied Measurement in Education 15(3), 309-333. https://doi.org/10.1207/s15324818ame1503_5
- Moore, S. et al. (2023). *Assessing the Quality of Multiple-Choice Questions Using GPT-4 and Rule-Based Methods*. EC-TEL. https://arxiv.org/abs/2307.08161 : des règles automatiques trouvent 91 % des défauts d'écriture relevés par des personnes, GPT-4 79 %.
- Kaushik, D. et Lipton, Z. C. (2018). *How Much Reading Does Reading Comprehension Require?* EMNLP. https://arxiv.org/abs/1808.04926
- Säuberli, A. et Clematide, S. (2024). *Automatic Generation and Evaluation of Reading Comprehension Test Items with Large Language Models*. READI, LREC-COLING. https://arxiv.org/abs/2404.07720 : réponse possible avec le texte, devinabilité sans le texte, et leur différence.
- Balepur, N. et al. (2024). *Artifacts or Abduction: How Do LLMs Answer Multiple-Choice Questions Without the Question?* ACL. https://arxiv.org/abs/2402.12483
- Zheng, L. et al. (2023). *Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena*. NeurIPS. https://arxiv.org/abs/2306.05685
- Thakur, A. S. et al. (2025). *Judging the Judges: Evaluating Alignment and Vulnerabilities in LLMs-as-Judges*. https://arxiv.org/abs/2406.12624 : un fort taux d'accord peut cacher des notes très différentes, d'où un calibrage critère par critère.
- Miller, E. (2024). *Adding Error Bars to Evals: A Statistical Approach to Language Model Evaluations*. Anthropic. https://arxiv.org/abs/2411.00640 : erreurs regroupées par passage, différences appariées, calcul de puissance.

## Annexe : calculs

`PYTHONPATH=. uv run python docs/research/scripts/quality_phase_stats.py` (gratuit, hors ligne) donne :

- les bornes exactes des seuils de défauts (Clopper-Pearson, unilatéral 95 %) ;
- les probabilités de passer selon le vrai taux ;
- les intervalles de Wilson avec un effet de grappe de 2 ;
- le vérifieur sur les questions de la référence, par difficulté et par type ;
- les refus au premier essai des questions faciles à réponse unique dans les runs enregistrés.

La référence tire autant de questions acceptées que refusées : ses taux décrivent le vérifieur sur ces questions, pas la fréquence des défauts dans un quiz livré.

| Mesure | Intervalle à 95 % (effet de grappe 2) |
|---|---|
| Livraison 182 sur 182 | 95,9 à 100 % |
| Livraison 180 sur 182 | 94,0 à 99,8 % |
| Refus au premier essai 12 % | 6,9 à 20,4 % |
| Refus au premier essai 15 % | 9,4 à 24,2 % |
| Devinables 74 % (tous documents) | 63,7 à 81,6 % |
| Devinables 7 sur 20 (faits inventés, un run) | 18 à 57 % |
| Devinables 21 sur 60 (faits inventés, trois runs) | 24 à 48 % |
| Belebele, bonne clé confirmée 87,1 % (139 questions) | 80 à 92 % |
| Référence, bonnes questions faciles gardées 44 sur 53 | 71 à 91 % |
