# Où part le temps d'un quiz, et comment baisser le pire temps

> **État au 2026-12-07** : le plafond de questions traitées en parallèle passe de 10 à 20, et le doublement des vérifications bloquées est **allumé par défaut** (20 s). Sur trois runs `dev` payés, le pire temps moyen est de 81 s, sous les 90 s de N-7, contre 97 et 107 s sans le doublement. Un run sur trois dépasse encore 90 s (95 s), à cause de questions refusées plusieurs fois de suite (§6).

| | |
|---|---|
| **Date** | 2026-12-07 |
| **Exigence** | N-7 : au plus 90 s par document ; mesurée par le pire temps du banc qualité (p95 par document, jeu `dev`, profil mélangé) |
| **Référence** | `2026-12-07_dev_47c6db2c_nojudge` : p50 44 s, p95 97 s (références précédentes 106 s et 120 s ; bruit d'un run à l'autre d'environ ±20 s) |
| **Base** | DESIGN 0.44, benchmark `bench-v1` 1.2.0, niveau `dev` (16 documents, 182 questions) |
| **Dépense** | 1,61 $ (1,39 €) en deux temps : 0,78 $ (0,67 €) pour le diagnostic et les deux leviers (un test rapide, deux runs `dev`), puis 0,83 $ (0,71 €) pour la confirmation du doublement (deux runs `dev` et un test de réponse) ; les rejeux ont coûté moins d'un centime |
| **Taux** | 1 $ = 0,86 € pour toutes les conversions de ce document |

## 1. En bref

- **Où part le temps.** La lecture du document, l'index et les contrôles comptent pour quelques secondes. Le reste, c'est la rédaction (deux tiers d'une tentative) et la vérification (un tiers). Un document dépasse 90 s pour l'une de trois raisons :
  - **la file d'attente** : avec 10 questions à la fois, les dix dernières d'un quiz de 20 attendent environ 26 s ;
  - **les vérifications bloquées** : environ 1 % des appels de vérification ne répondent jamais ; la question attend le délai de 60 s, puis elle est jetée et réécrite ;
  - **les refus en chaîne** : une question refusée trois fois, puis sa remplaçante refusée à son tour.
- **Le pire temps du banc, c'est le deuxième document le plus lent.** Avec 16 documents, il suffit que deux d'entre eux tombent sur l'un de ces cas.
- **Adopté : 20 questions à la fois au lieu de 10.** Un quiz de 20 questions démarre d'un seul coup. Sur un rejeu exact et gratuit de la référence, le pire temps passe de 80 à 72 s, sans aucun autre changement : mêmes questions, même coût.
- **Adopté après confirmation : doubler une vérification qui ne répond pas après 20 s.** C'est la pratique de référence contre les appels bloqués. Un premier run payé ne gagnait que 1 s (95 s) : ses deux documents les plus lents avaient été ralentis par des refus en chaîne. Deux runs de plus, fixés d'avance avec leur règle, donnent 79 et 69 s. **Moyenne des trois : 81 s**, contre 97 s (référence) et 107 s (20 à la fois, sans doublement). Le doublement s'est déclenché 15 fois en trois runs ; la copie a répondu 12 fois avant l'original. La simulation sur les 16 runs enregistrés prédisait 81 s.
- **Qualité et coût tenus.** 544 questions livrées sur 545 (99,8 %). Questions refusées au premier essai : 16,5 % en moyenne, contre 17,6 et 19,2 % sans le doublement. Bonnes réponses retrouvées avec la seule phrase citée : 97,9 %, contre 97,5 %. Coût par question : 0,0020 $, 7 % de moins que la référence.
- **Ce qui reste.** Le pire temps dépend maintenant surtout des refus en chaîne, donc de la qualité du premier jet des questions difficiles. Un run sur trois dépasse encore 90 s pour cette raison.
- **À faire chez Baptiste.** Le fichier `.env` local fixe encore `QUIZTONIC_GENERATION__MAX_CONCURRENCY=10`, recopié de l'ancien `.env.example`. Tant que cette ligne y reste, le nouveau défaut ne s'applique ni à `make run`, ni aux runs du banc, ni à Docker. Il faut la passer à 20 ou la supprimer.

## 2. Méthode : rejouer un run, gratuitement, avec un chronomètre

Le cache des réponses (DESIGN C-30) garde chaque appel de modèle d'un run avec sa durée, et un rejeu attend cette durée avant de rendre la réponse : l'horloge, l'échéance et la concurrence se comportent comme en direct. Le run de référence a été fait sur un code identique au commit `098ed7b` (même empreinte du cœur que le run `dev-hard-single` du même jour, fait sur ce commit propre). Ce code, plus une instrumentation qui note le début et la fin de chaque nœud du graphe par question ([`latency_replay_timing.patch`](scripts/latency_replay_timing.patch), jamais commitée dans `src/`), a rejoué le run complet :

- **454 appels de modèle sur 455 servis par le cache**, 0,0008 $ dépensés ;
- **15 documents sur 16 retrouvent leur durée d'origine au dixième de seconde près** ;
- le seizième, `long-en-ball-great-astronomers`, passe de 97,5 s à 74,9 s : son appel bloqué (dépassement de délai à 60 s) n'avait pas de réponse en cache et a été renvoyé en direct, où il a répondu en 5 s.

Le script [`latency_timeline.py`](scripts/latency_timeline.py) lit la chronologie et donne, par document, le chemin critique : la question qui finit la dernière, et le temps passé dans chaque étape. Le rejeu mesure aussi, sans rien payer, un changement d'ordonnancement : relancé avec un autre réglage, il rend les mêmes réponses avec les mêmes durées, seul l'ordre de passage change.

Les durées d'appel par modèle viennent de toutes les entrées du cache (7 600 réponses depuis le 2026-12-04), les dépassements de délai des 26 runs enregistrés depuis le 2026-12-04 (un appel qui échoue n'est jamais mis en cache, mais il est compté dans l'historique des questions).

## 3. Où part le temps

### 3.1 Le pire temps, c'est le deuxième document le plus lent

Avec 16 documents, le p95 se lit presque entièrement sur les deux plus lents : c'est le deuxième, plus le quart de l'écart avec le premier. Sur la référence, `long-en-ball` (97,5 s) et `mdn-fr-redirections` (96,2 s) donnent 97 s ; le troisième est à 59 s. Baisser le p95, c'est donc empêcher que **deux** documents dépassent 90 s, pas accélérer la moyenne.

### 3.2 Ce qui ne compte pas

Sur le rejeu de la référence :

| Étape | Temps sur le chemin critique |
|---|---|
| Lecture du document (y compris OCR d'une page sur un PDF) | 0 à 1,7 s |
| Index des passages (embeddings) | 0,4 à 2,1 s |
| Contrôles déterministes (`precheck`) | moins de 0,01 s par tentative |
| Contrôle de doublon (`accept`, un appel d'embeddings) | 0,3 à 0,7 s |
| Contrôle à l'aveugle, quand il a lieu | 2 à 5 s |

### 3.3 Ce qui compte : la rédaction, et trois façons de s'allonger

Une tentative sur le chemin critique, c'est une rédaction puis une vérification. **La rédaction pèse les deux tiers** (Haiku : 9 s au milieu, 19 s pour les 5 % les plus lents), la vérification un tiers (gpt-oss : 5 s et 10 s). Une question qui réussit du premier coup prend 15 à 30 s ; un document de 8 à 12 questions où tout passe finit en 20 à 45 s.

La durée d'une rédaction suit presque exactement sa longueur de réponse, à environ 200 jetons par seconde, et la plus grande partie de ces jetons est un raisonnement caché : une question de 400 jetons visibles en coûte 1 500 au milieu. Les rédactions lentes ne sont donc pas des appels « coincés chez le fournisseur » ; les appels coincés sont des vérifications (§3.3.2).

Trois mécanismes poussent un document au-delà de 90 s :

#### 3.3.1 La file d'attente des documents de 20 questions

Le graphe traite au plus `max_concurrency` questions à la fois, 10 par défaut. Ce plafond avait été fixé pour que la première vague du quiz de référence de 10 questions parte d'un coup (DESIGN §7.5) ; un quiz peut avoir jusqu'à 20 questions. Sur les documents de 20 questions, les dix dernières attendent qu'une place se libère :

| Document (rejeu de la référence) | Questions | Attente de la dernière question avant son premier appel | Durée totale |
|---|---|---|---|
| `long-en-ball-great-astronomers` | 20 | 25,6 s | 74,9 s |
| `long-fr-maspero-egyptologie` | 20 | 27,9 s | 58,7 s |
| `long-fr-thiers-revolution` | 20 | 26,2 s | 48,4 s |
| `anssi-fr-cybersecurite-startups` | 12 | 11,5 s | 33,9 s |
| `dinum-fr-guide-ia-agents` | 12 | 9,7 s | 28,1 s |

Une question qui démarre avec 26 s de retard et a besoin de deux tentatives difficiles (50 s) finit à 76 s. Les documents de 20 questions sont parmi les deux plus lents dans 14 des 32 cas des 16 runs `dev` enregistrés (§3.4).

#### 3.3.2 Les appels de vérification qui ne répondent jamais

Environ 1 % des appels de vérification (gpt-oss) ne répondent jamais : ils tournent jusqu'au délai de 60 s, puis la question est jetée et réécrite, ce qui coûte une tentative de plus. Les vérifications qui répondent, elles, répondent vite :

| Vérifications réussies (cache, depuis le 2026-12-04) | |
|---|---|
| Appels réussis | environ 2 100 |
| Durée au milieu, 95 %, 99 % | 4,6 s, 10,2 s, 16,6 s |
| Réussis au-delà de 20 s | 11 (0,5 %) |
| **Appels coupés à 60 s** (historique des 26 runs) | **51 sur 4 123 tentatives (1,2 %)** |

Une vérification qui n'a pas répondu après 20 s ne répondra presque jamais avant 60 s. Chacune coûte environ 60 s perdues, puis une réécriture de la question. Ces blocages arrivent parfois en rafale, lors d'un incident du fournisseur (13 dans un seul run du 2026-12-04, 8 dans un autre). **La moitié des documents qui font le pire temps (15 sur 32) en ont eu un.**

Les appels coupés ne sont pas des rédactions. L'historique ne dit pas quel appel a été coupé, mais le cache le montre : après un échec, la question est réécrite avec exactement la même demande, et le cache numérote les demandes identiques. Sur les 103 réécritures identiques trouvées, la rédaction précédente avait toujours répondu (elle est en cache, et un appel qui échoue n'y entre jamais). C'est donc la vérification qui a bloqué. La durée des rédactions le confirme : elle suit leur longueur, sans seconde bosse (0,3 % au-delà de 30 s). Un premier essai de doublement sur les rédactions, en run payé, ne s'est déclenché aucune fois malgré trois appels coupés (§5).

#### 3.3.3 Les chaînes de régénération et la vague de remplacement

Une question a droit à trois tentatives ; si elle échoue, une question de remplacement part, mais seulement quand toute la vague est terminée (`replan`). Sur `mdn-fr-redirections` (référence, 96,2 s), la question `s-08` (difficile) échoue trois fois (44 s, elle finit la vague), puis sa remplaçante en fait trois de plus (51,5 s) : six tentatives difficiles à la suite. Ici l'attente de la fin de vague ne coûte rien, `s-08` est la dernière question de la vague ; le temps vient du nombre de refus, donc de la qualité du premier jet. C'est l'autre moitié des pires documents : trois tentatives et souvent un remplacement.

### 3.4 Sur les 16 runs `dev` enregistrés

Pour chaque run, les deux documents les plus lents (ceux qui font le p95) : 15 sur 32 ont eu un appel coupé à 60 s ; 14 sur 32 sont des documents de 20 questions ; presque tous les autres ont une question à trois tentatives, souvent suivie d'un remplacement. Les documents qui atteignent 120 s touchent l'échéance et rendent un quiz incomplet.

## 4. Les leviers retenus

Un levier par mécanisme, en commençant par le moins cher et le plus éprouvé. Le troisième mécanisme (les régénérations) relève de la qualité du premier jet, pas de l'ordonnancement : il n'est pas traité ici (§6).

### 4.1 Toute la première vague d'un coup (adopté)

Le plafond de questions traitées en même temps passe de 10 à 20, la taille du plus grand quiz (`QUIZTONIC_GENERATION__MAX_CONCURRENCY`, DESIGN C-52). Les questions d'un quiz de 20 ne font plus la queue. Rien d'autre ne change : mêmes appels, mêmes réponses, même coût. Le seul risque est la limite de débit du fournisseur, qui n'a donné aucune erreur sur les deux runs payés ; le réglage reste ajustable.

### 4.2 Doubler une vérification qui ne répond pas (adopté après confirmation)

C'est la « requête doublée » décrite par Google (Dean et Barroso, *The Tail at Scale*, 2013), la pratique de référence contre une queue de latence faite de rares appels coincés : si un appel n'a pas répondu après un délai choisi au-delà des appels normaux, on envoie la même demande une seconde fois, on garde la première réponse et on annule l'autre. Ici, une vérification qui n'a pas répondu après 20 s (99,5 % répondent avant) est renvoyée ; la copie répond en 5 s environ, au lieu de laisser la question attendre 60 s puis être réécrite.

- Le surcoût est faible par construction : la copie ne part que sur 1 à 2 % des vérifications, qui pèsent 30 % du coût d'un quiz ; au pire, moins de 1 % de plus. Une copie annulée peut quand même être facturée par le fournisseur, comme un appel coupé par le délai aujourd'hui.
- Le délai global ne change pas : la copie reçoit le temps qui reste avant les 60 s, et n'est pas envoyée s'il reste moins de 5 s.
- Les appels de rédaction ne sont pas doublés : ils sont lents parce qu'ils écrivent beaucoup, pas parce qu'ils sont coincés (§3.3.2), et une copie coûterait autant que l'original.
- Réglage : `QUIZTONIC_GENERATION__VERIFICATION_HEDGE_S`, 20 par défaut ; 0 l'éteint.
- Limite connue, côté mesures seulement : un rejeu depuis le cache ne reproduit pas exactement un appel doublé. La copie est rangée dans le cache sous un second numéro, et l'original bloqué n'y est jamais. Au rejeu, l'original repart donc en direct, et il est payé : environ 2 % des vérifications.

Autres pistes écartées pour cette étape : baisser le délai de 60 s (une vérification lente mais saine serait perdue, et la question réécrite) ; changer de modèle de vérification (une décision de qualité, pas de latence) ; le remplacement en continu prévu par DESIGN C-8 (le rejeu montre que l'attente de fin de vague ne coûte presque rien : la question qui échoue est en général la dernière de sa vague, §3.3.3).

## 5. Mesures

| Run | Réglages | Médiane | Pire temps (p95) | Livrées | Refusées au 1er essai | Refus pour mauvaise réponse marquée juste | Appels coupés à 60 s | Coût par question |
|---|---|---|---|---|---|---|---|---|
| Référence `2026-12-07_dev_47c6db2c_nojudge` | 10 à la fois | 44 s | 97 s | 182/182 | 17,6 % | 6 | 1 | 0,0023 $ |
| Rejeu de la référence (gratuit) | 10 à la fois | 44 s | 80 s | identique | identique | identique | 0 (§2) | identique |
| Rejeu de la référence (gratuit) | **20 à la fois** | 43 s | **72 s** | identique | identique | identique | 0 | identique |
| `2026-12-07_dev_3349b5aa_nojudge` (payé, sans cache) | 20 à la fois | 45 s | 107 s | 181/182 | 19,2 % | 6 | 4 | 0,0021 $ |
| `2026-12-07_dev_801e2fcf_nojudge` (payé, sans cache) | 20 à la fois + doublement à 20 s | 45 s | 95 s | 181/182 | 18,2 % | 10 | **0** | 0,0022 $ |

### 5.1 Vingt questions à la fois

Le rejeu mesure ce changement seul, sans bruit : mêmes réponses, mêmes durées, seul l'ordre de passage change. Le pire temps baisse de 8 s, de 80 à 72 s, sous les 90 s de la règle. La médiane ne bouge pas : les documents de 8 à 12 questions n'attendaient pas. `long-en-ball-great-astronomers` passe de 75 à 64 s. Sur les deux runs payés, aucun document de 20 questions n'est le plus lent. `long-fr-thiers-revolution` (90 s) est le deuxième d'un des deux runs, ralenti par une question refusée trois fois puis remplacée, pas par la file d'attente.

### 5.2 Le doublement des vérifications

Le premier run payé (`3349b5aa`) doublait les appels de *rédaction* après 20 s : le doublement ne s'est jamais déclenché, alors que 4 appels ont été coupés à 60 s. Deux documents en ont souffert : `mini-fr-photosynthese` (103 s) et `hal-fr-magnetostatique` (120 s, l'échéance, 9 questions sur 10). C'est ce run qui a fait chercher et trouver la vraie source des blocages, les vérifications (§3.3.2). Ce run vaut donc pour le plafond de 20 seul.

Le second run payé (`801e2fcf`) double les *vérifications* après 20 s. Le doublement s'est déclenché une fois. La copie a répondu 6 s plus tard, et la question a été acceptée du premier coup, au lieu d'attendre 60 s puis d'être réécrite. Il n'y a eu aucun appel coupé. Les deux documents les plus lents viennent tous deux des refus en chaîne :

- `mdn-fr-redirections` : 111 s, 14 tentatives pour 8 questions, deux questions difficiles abandonnées puis remplacées ; l'échéance arrive avant la dernière, 7 questions sur 8 ;
- `long-fr-thiers-revolution` : 90 s, 26 tentatives pour 20 questions.

Le pire temps mesuré, 95 s, ne gagne que 1 s sur la référence. La règle fixée d'avance demande 90 s ou 10 s de mieux : sur ce seul run, **le doublement restait en réglage, éteint**. Deux runs de plus l'ont fait adopter (§5.4). La simulation sur les 16 runs enregistrés ([`latency_hedge_sim.py`](scripts/latency_hedge_sim.py)) suppose qu'une question doublée finit `60 − 20 − 5 = 35 s` plus tôt par appel coupé. Elle prédit un pire temps moyen de 81 s au lieu de 97 s, et 10 runs sur 16 sous les 90 s au lieu de 4. Sur la référence elle-même, elle prédit 71 s.

### 5.3 Garde-fous de qualité et de coût

- **Livraison** : 181 sur 182 dans les deux runs payés (99,5 %), contre 182 sur 182. La question manquante est chaque fois coupée par l'échéance, après des refus en chaîne ou des blocages. Elle ne vient ni de la file d'attente ni du doublement.
- **Refus au premier essai** : 18,2 % contre 17,6 %, dans le bruit.
- **Refus pour mauvaise réponse marquée juste** (motifs `key_exact` et `key_invalid` du vérifieur) : 10 contre 6. Ce sont des questions refusées et réécrites, pas des questions livrées. Aucun des deux leviers ne touche à la rédaction ni à la vérification d'une question : le doublement s'est déclenché une seule fois, sur une question acceptée. L'écart vient du générateur, d'un run à l'autre : sur 220 tentatives, 6 et 10 restent compatibles avec le même taux.
- **Coût par question** : 0,0022 $ contre 0,0023 $, soit −4 %. Le doublement ajoute au plus un appel de vérification sur cent.


### 5.4 Confirmation du doublement : trois runs

Un run de chaque configuration ne suffisait pas à trancher, avec environ ±20 s de bruit d'un run à l'autre. Deux runs `dev` payés de plus ont donc été faits avec le doublement, sans cache, pour que les blocages soient réels et non rejoués. La règle a été fixée avant les runs : adopter si la moyenne des trois pires temps est d'au plus 90 s, avec au moins 98 % de questions livrées, des refus au premier essai et des mauvaises réponses livrées dans le bruit, et au plus 5 % de coût en plus.

| Run (même configuration, `801e2fcf`) | Médiane | Pire temps (p95) | Livrées | Refusées au 1er essai | Bonne réponse retrouvée avec la phrase citée | Doublements (copie gagnante) | Appels coupés à 60 s | Coût par question |
|---|---|---|---|---|---|---|---|---|
| `2026-12-07_dev_801e2fcf_nojudge` | 45 s | 95 s | 181/182 | 18,2 % | 179/181 | 1 (1) | 0 | 0,0022 $ |
| `2026-12-07_dev_801e2fcf_nojudge-2` | 41 s | 79 s | 182/182 | 17,3 % | 176/182 | 11 (8) | 1 | 0,0020 $ |
| `2026-12-07_dev_801e2fcf_nojudge-3` | 42 s | 69 s | 182/182 | 14,1 % | 177/182 | 3 (3) | 0 | 0,0019 $ |
| **Moyenne, doublement allumé** | 43 s | **81 s** | 99,8 % | 16,5 % | 97,9 % | 5 | 0,3 | 0,0020 $ |
| Référence `47c6db2c` (10 à la fois) | 44 s | 97 s | 182/182 | 17,6 % | 177/182 | — | 1 | 0,0023 $ |
| `3349b5aa` (20 à la fois, sans doublement) | 45 s | 107 s | 181/182 | 19,2 % | 177/181 | — | 4 | 0,0021 $ |

- **Pire temps** : 81 s en moyenne, sous les 90 s. Le doublement est adopté par défaut. Deux runs sur trois sont sous 90 s. Le troisième (95 s) doit son pire temps à des refus en chaîne, pas à un blocage.
- **Ce qui s'est passé pendant les blocages** : le run 2 est tombé sur une rafale, avec 11 vérifications sans réponse après 20 s. La copie a répondu la première 8 fois, entre 23 et 30 s après le début de l'appel ; l'original a fini par répondre 2 fois. Une seule fois les deux requêtes sont restées bloquées jusqu'à 60 s, et la question a été réécrite. Sans le doublement, ces 10 questions auraient chacune attendu 60 s, puis été réécrites.
- **Mauvaises réponses livrées** : le banc ne les compte pas sans juge. On a mesuré à la place, pour quelques centimes ([rapport `answer-check`](../../evals/results/bench-v1/components/2026-12-07_answer_openai-gpt-oss-120b_95b87a92_cited-sentence.md), condition « phrase citée seule »), si un modèle retrouve la bonne réponse en ne lisant que la phrase citée : 97,9 % avec le doublement, 97,5 % sans, donc pas d'écart. C'est attendu : la copie est la même demande au même vérifieur, à température 0, et elle ne change que le moment de la réponse. Les refus du vérifieur pour une mauvaise réponse marquée juste (10, 7 et 4, contre 6 et 6) sont des questions réécrites, pas livrées.
- **Coût** : 0,0020 $ par question, contre 0,0023 $ (référence) et 0,0021 $. Les 15 copies représentent environ 2 % des vérifications. Le coût baisse quand même, parce qu'une question qui n'est pas réécrite après un blocage économise une rédaction.
- **Comparaison appariée par document** (`quiztonic quality compare`, trois runs avec le doublement contre la référence et `3349b5aa`, gratuite) : aucun échec bloquant. Livraison stable (+0,1 point) ; refus au premier essai −1,9 point (intervalle à 95 % de −7,9 à +4,2) ; coût par question −0,0002 $ (de −0,0003 à −0,0001 $) ; temps moyen d'un document −3,8 s (de −13 à +5,5 s). Le doublement agit sur les rares documents bloqués, donc sur le pire temps, pas sur la moyenne.
- **À lire avec prudence** : l'écart avec les runs sans doublement mêle le doublement, le plafond de 20 et le bruit. Il n'y a qu'un run à 20 sans doublement (107 s, avec 4 blocages). La règle portait sur la moyenne des runs avec doublement, qui la passe nettement.

## 6. Ce qui reste

- **Les refus en chaîne** font maintenant le pire temps. Sur le seul des trois runs avec doublement qui dépasse 90 s, les deux documents les plus lents ont tous deux eu une question difficile refusée trois fois. Ce mécanisme dépend de la qualité du premier jet des questions difficiles ; la grille des mauvaises réponses essayée dans une autre session est restée éteinte (DESIGN C-53). Chaque refus évité au premier essai rapproche des 90 s.
- **Doublement par défaut** : fait (§5.4). À suivre dans les runs suivants : le nombre de doublements et leur issue sont dans les logs (`hedge_fired`, `hedge_settled`), pas encore dans le rapport du run.
- **Le remplacement en continu** (DESIGN C-8) n'est pas utile pour l'instant : la question qui échoue est en général la dernière de sa vague, et attendre la fin de la vague ne coûte presque rien (§3.3.3).
- **Le `.env` local** de Baptiste fixe encore 10 (§1).


## Annexe : reproduire

- Rejeu chronométré : créer un worktree au commit du run, y appliquer [`latency_replay_timing.patch`](scripts/latency_replay_timing.patch) (il lève aussi le contrôle de l'estimation de coût, pour pouvoir plafonner la dépense à quelques centimes), copier `evals/datasets/bench-v1/downloads/` depuis le checkout principal, puis `QT_TIMING=timing.jsonl uv run --env-file <.env du checkout principal> quiztonic quality run --tier dev --budget-usd 0.05`. Un réglage se change par variable d'environnement (`QUIZTONIC_GENERATION__MAX_CONCURRENCY=20`).
- Chemin critique : `python docs/research/scripts/latency_timeline.py timing.jsonl`.
- Simulation du doublement sur les runs enregistrés : `python docs/research/scripts/latency_hedge_sim.py`.
