# Phase qualité, étape 1 : les questions faciles à une seule bonne réponse

> **État au 2026-12-04** : proposition, rien n'est réglé. L'outil de mesure (`--profile easy-single`) est livré et vérifié par un test rapide ; la mesure de départ sur le jeu d'entraînement reste à programmer.

| | |
|---|---|
| **Date** | 2026-12-04 |
| **Base** | PRD 0.23 (F-10, F-13, N-3, N-7), DESIGN 0.32 (C-39), banc qualité `bench-v1` 1.2.0, configuration actuelle `f6d0da0a` ; référence `dev` : `2026-12-04_dev_f6d0da0a_nojudge-3`, profil mélangé |
| **Ordre de développement** | décidé le 2026-12-04 : les formats d'abord, puis la qualité pas à pas, en commençant par les questions faciles à une seule bonne réponse |
| **Dépense** | 0,028 $ (0,02 €) : un test rapide `easy-single`, juge éteint, sans trace |
| **Taux** | 1 $ = 0,86 €, comme dans [COST_LEVERS.md](COST_LEVERS.md) |
| **Calculs** | [`scripts/quality_phase_stats.py`](scripts/quality_phase_stats.py), gratuit et hors ligne |

## En bref

**Ce qui change.** Le banc qualité sait maintenant mesurer un seul genre de question. Avec `--profile easy-single`, chaque document du benchmark demande uniquement des questions faciles à une seule bonne réponse, sans toucher au dossier figé. Les mesures de genres différents ne se comparent jamais entre elles : l'outil refuse.

**Premier essai** (test rapide, 3 documents, 28 questions, un seul run, donc indicatif) : 28 questions livrées sur 28, environ 0,001 € par question, 23 s au pire par document. 5 questions sur 28 sont refaites après un premier refus, dont 2 doublons : en ne demandant que des faits simples, deux zones voisines tombent sur le même fait.

**Ce que je propose :**

- **Une définition ferme de « facile ».** Reconnaître un fait qu'une phrase du document énonce, la bonne réponse pouvant reprendre ses mots. C'est le niveau « se souvenir » de la taxonomie de Bloom. Reformuler, c'est déjà « comprendre », donc moyen (§2).
- **Des seuils chiffrés pour dire « c'est bon »** :
  - 98 % des questions livrées ;
  - au plus 3 % de bonnes réponses fausses et 3 % de citations qui ne prouvent rien ;
  - le vérifieur garde au moins 9 bonnes questions sur 10 ;
  - au plus 0,0018 € par question ;
  - 90 s au pire.

  La part de questions devinables sans le document reste suivie, sans seuil bloquant, puisque les choix produit qui la font baisser sont reportés (§3).
- **L'ordre des chantiers.** D'abord la mesure de départ, puis les mauvaises réponses trop faciles à écarter, puis les bonnes questions que le vérifieur refuse à tort, puis le contrôle des citations (§5).

**Aujourd'hui, un seuil bloquant est déjà manqué.** Le vérifieur refuse à tort environ 1 bonne question sur 8 : 13 % sur les questions publiques Belebele, 17 % sur les questions faciles relues de la référence. Le seuil du PRD est de 1 sur 10. La cible indicative de devinabilité est aussi dépassée : sur les documents aux faits inventés, une question à réponse unique sur deux se devine, contre 40 % visés. En profil mélangé, le pire temps dépasse aussi 90 s (106 et 120 s) ; le test rapide des seules questions faciles est à 23 s, mais sur des documents courts. Les autres seuils semblent atteints, et seule la mesure de départ dira où en sont les questions faciles.

**À décider (Baptiste) :**

1. Adopter la définition de « facile » (§2.3). Elle tranche, côté facile, la question ouverte du PRD sur la frontière entre facile et moyen (Q-13), et remplace « rappel » par « reconnaissance » dans F-10.
2. Valider les seuils (§3), en particulier :
   - la devinabilité, suivie sans bloquer ;
   - le vérifieur à 9 bonnes questions sur 10, qu'il n'atteint pas aujourd'hui.
3. Programmer la mesure de départ : environ 0,80 €, 1,10 € au plus (§4). Pour la justesse des réponses, je recommande la référence faite par des modèles (environ 0,22 €) plutôt que le juge sur tout le jeu (3,78 €). Le juge reste pour le jalon de sortie.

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

Coûts d'un run d'entraînement (182 questions). « Gratuit » veut dire lu dans le rapport du run.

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
- **Le vérifieur (#4, #5).** Le PRD (N-3) demande qu'il garde au moins 9 bonnes questions sur 10, et Belebele est la mesure la plus proche d'une vérité humaine qu'on ait : 100 passages, chaque question en français et en anglais, des clés corrigées par des personnes. Ses questions affirmatives ressemblent à nos faciles et moyennes, et on n'y lit que le verdict sur la clé. Belebele ne suit pas nos règles de style, donc l'acceptation entière ne compte pas. Aujourd'hui, avec la règle (b) simulée, le vérifieur confirme 87 % des bonnes clés : c'est sous le seuil, mais l'intervalle (80 à 92 %) le chevauche. Sur les questions faciles relues de la référence, il en garde 44 sur 53 (83 %). Les 9 qu'il refuse sont refusées sur une clé contestée, que la règle (b) ne rattrape pas. Belebele a été mesuré avant la règle (b) : il faut le relancer avec le code actuel (0,14 €).
- **Coût et délai (#6, #7).** Pas de nouvelle exigence : ne pas faire pire que le mélange actuel, et tenir la cible du PRD.
- **Refus au premier essai (#8).** C'est un coût, pas un défaut visible : un refus coûte un nouvel essai. Ce seuil n'est pas bloquant, comme dans le manifeste.
- **Devinabilité (#9, #10).** C'est le plus grand écart de qualité connu : 74 % des questions faciles se devinent sans lire. Mais pour une question facile, c'est surtout le savoir du domaine qui permet de deviner, et seules les deux décisions produit reportées le 2026-12-04 le réduiraient : des questions sur ce que seul le document dit, et une part de questions à plusieurs bonnes réponses. Un seuil bloquant serait donc impossible à atteindre par du réglage. Je propose plutôt :
  - de suivre le taux sur tous les documents, sans seuil ;
  - de mettre un seuil indicatif sur les **documents aux faits inventés**, où aucun savoir n'aide. Au-dessus du hasard (25 %), ce qui se devine y vient de défauts d'écriture : des indices dans l'énoncé, des mauvaises réponses qu'on écarte par bon sens. C'est la mesure de « devinabilité » de Säuberli et Clematide (2024). Balepur et al. (2024) montrent que des modèles battent le hasard à partir des seules réponses proposées.

  Avec 20 questions de ces documents par run, il faut trois runs pour un intervalle de ±11 points. La cible de 40 % est celle des jeux écrits avec soin par des personnes : sans le texte, on y trouve 37 % (OneStopQA) à 47 % (RACE) des réponses ([GUESSABILITY.md](GUESSABILITY.md), §4). Nos questions à réponse unique en sont à 50 à 59 % : c'est la cible du chantier 2 (§5).

## 4. La mesure de départ

C'est la première chose à faire, avant tout réglage. Elle n'est pas lancée ici : Baptiste la programmera.

| Étape | Commande | Coût |
|---|---|---|
| Deux runs d'entraînement `easy-single` | `make quality-dev BUDGET=0.8 ARGS="--profile easy-single --repeat 2"` | 0,42 $ (0,36 €) selon l'estimation (`make quality-estimate TIER=dev ARGS="--profile easy-single --repeat 2"`), qui part du prix par question du test rapide ; 0,78 $ (0,67 €) au plus, si une question facile coûtait autant que le mélange actuel |
| Devinabilité des deux runs | `quiztonic answer-check --from <run> --model openai/gpt-oss-120b --budget-usd 0.1`, une fois par run | 0,07 $ (0,06 €) |
| Le vérifieur sur Belebele, code actuel | `quiztonic quality belebele --budget-usd 0.2` | 0,16 $ (0,14 €) |
| Justesse et citations d'un run | référence faite par des modèles sur les 182 questions livrées : Claude à l'aveugle, Mistral Large en second avis (`quality annotate-llm`), arbitrage | 0,25 $ (0,22 €) |
| **Total** | | **~0,90 $ (0,77 €)** ; 1,26 $ (1,08 €) au plus |

Elle dit, pour chaque seuil, « passe », « échoue » ou « à confirmer », et elle devient la référence `easy-single` de la configuration actuelle (`quiztonic quality reference`).

Juge en option, au jalon de sortie seulement : `--judge` sur un run d'entraînement coûte 4,4 $ (3,78 €). C'est au-delà du plafond de 5 € de la période partagé par toutes les sessions : à décider le moment venu.

## 5. L'ordre des chantiers

Chaque chantier se mesure d'abord par la voie la moins chère : rejeu des questions enregistrées (quelques centimes), puis test rapide (0,03 €), puis jeu d'entraînement (0,20 à 0,35 € le run). Sa réussite se lit sur les seuils du §3.

1. **Mesure de départ et définition (§2.3, §4).** Sans elles, « c'est bon » n'a pas de sens. Coût : environ 0,80 € une fois, plus deux indicateurs à coder (ancrage, gratuit ; réponse avec la phrase seule, quelques centimes).
2. **Des mauvaises réponses moins faciles à écarter.** C'est le premier motif de refus des questions faciles : mauvaises réponses jugées trop faciles à écarter (7 motifs sur 15 dans les trois runs ci-dessus). C'est aussi ce qui reste devinable par défaut d'écriture : une question à réponse unique sur deux se résout par le bon sens ([GUESSABILITY.md](GUESSABILITY.md)), et la consigne « réponses rivales » n'a gagné que 7 points ([PROMPT_A.md](../../evals/results/bench-v1/PROMPT_A.md)).
   - **La piste** : pour une question facile, des mauvaises réponses prises dans le document, des valeurs, noms ou termes qu'il attache à autre chose, comme le demande la définition. Haladyna et al. (2002) recommandent des mauvaises réponses plausibles tirées des erreurs typiques des élèves, et sans indice de forme.
   - **Mesure** : devinabilité sur les documents aux faits inventés, et refus au premier essai.
   - **Coût** : un test rapide, puis un run d'entraînement (moins de 0,40 €).
3. **Les bonnes questions que le vérifieur refuse à tort.** C'est le seul seuil manqué aujourd'hui (#4). Ces refus coûtent un nouvel essai et du délai, et peuvent faire manquer une zone du document.
   - **La piste** : comprendre pourquoi il conteste des clés justes sur des faits énoncés en toutes lettres (9 des 53 bonnes questions faciles de la référence).
   - **Mesure** : rejeu du vérifieur sur Belebele et sur les questions enregistrées, pour quelques centimes avant tout run.
4. **Le contrôle des citations.** Le vérifieur ne repère que 9 citations décalées exprès sur 38.
   - **La piste** : pour une question facile, un contrôle automatique et gratuit, qui vérifie que les mots de la bonne réponse sont dans une phrase citée. C'est l'indicateur d'ancrage du §2.3, utilisé comme contrôle.
   - **Mesure** : rejeu avec des citations décalées exprès (`replay-verifier --plant wrong_passage`, quelques centimes).
   - **Priorité basse** : les défauts naturels de citation sont rares, et le juge les voit.
5. **Les doublons**, s'ils se confirment sur la mesure de départ (2 refus sur 5 dans le test rapide). Les questions faciles convergent vers les faits les plus saillants. La piste serait de signaler au générateur les faits déjà pris dans les zones voisines. Rien à faire tant que ce n'est pas confirmé.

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
| Mesure de départ (§4) | La programmer avant tout réglage | ~0,80 € (1,10 € au plus) |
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
