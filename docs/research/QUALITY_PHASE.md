# Phase qualité, étape 1 : les questions faciles à une seule bonne réponse

> **État au 2026-12-07** : mesure de départ faite (deux runs du jeu d'entraînement, référence faite par des modèles sur un run). Le vérifieur est mesuré sur nos propres questions refusées (§4.5). Un premier levier sur les mauvaises réponses a été essayé, sans gain : il reste éteint et la configuration par défaut n'a pas changé (§4.6). Un écho de sens entre l'énoncé et la bonne réponse, mesuré ensuite sur les questions enregistrées, n'explique pas la devinabilité : elle vient surtout de documents inventés qui suivent le monde réel (§4.7). Le chantier des mauvaises réponses est en pause. Les deux indicateurs de la définition sont mesurés (§4.8) : l'ancrage sépare les niveaux de difficulté et entre dans le rapport de chaque run ; la réponse avec la phrase citée seule ne les sépare pas et reste une mesure à la demande. Aucun des deux ne repère les défauts. Les décisions du §6 ont été prises le 2026-12-07, par délégation de Baptiste : la définition de « facile » et les seuils sont adoptés, et la phase continue avec les niveaux moyen et difficile (DIFFICULTY_LEVELS.md), où le seuil de niveau des moyennes est devenu, après mesure, un plancher de 50 % et un objectif de 80 %.

| | |
|---|---|
| **Date** | 2026-12-04 |
| **Base** | PRD 0.23 (F-10, F-13, N-3, N-7), DESIGN 0.32 (C-39), 0.36 (C-43, le levier du §4.6) et 0.38 (C-45, les indicateurs du §4.8), banc qualité `bench-v1` 1.2.0, configuration actuelle `f6d0da0a` ; références `dev` : `2026-12-04_dev_f6d0da0a_nojudge-3` (profil mélangé) et `2026-12-04_dev-easy-single_f6d0da0a_nojudge_r1` (profil `easy-single`) |
| **Ordre de développement** | décidé le 2026-12-04 : les formats d'abord, puis la qualité pas à pas, en commençant par les questions faciles à une seule bonne réponse |
| **Dépense** | 1,21 $ (1,04 €) : test rapide `easy-single` 0,03 $, mesure de départ 0,62 $ (détail au §4.1), puis le vérifieur sur nos questions refusées et le premier levier 0,40 $ (§4.5, §4.6), la mesure de l'écho 0,06 $ (§4.7) et les indicateurs de la définition 0,10 $ (§4.8) ; juge éteint, sans trace |
| **Taux** | 1 $ = 0,86 €, comme dans [COST_LEVERS.md](COST_LEVERS.md) |
| **Calculs** | [`scripts/quality_phase_stats.py`](scripts/quality_phase_stats.py), [`scripts/easy_reference_items.py`](scripts/easy_reference_items.py), [`scripts/echo_stats.py`](scripts/echo_stats.py) et [`scripts/easy_indicators.py`](scripts/easy_indicators.py), gratuits et hors ligne (sauf `echo_stats.py similarities`, une fraction de centime, et `easy_indicators.py sentence-items`, 0,03 $) |

## En bref

**Ce qui est fait.** La mesure de départ des questions faciles à une seule bonne réponse est faite. Elle comprend :

- deux runs du jeu d'entraînement, chacun de 182 questions ;
- un test de réponse sans le document ;
- le vérifieur sur les questions publiques Belebele ;
- une référence faite par des modèles (Claude, puis Mistral en second avis, puis un arbitrage) sur les 182 questions d'un run.

Coût réel : 0,62 $ (0,53 €). Depuis, quatre mesures de plus, pour 0,56 $ (0,48 €) :

- les 32 questions que le vérifieur a refusées au premier essai, relues de la même façon (§4.5) ;
- un premier levier sur les mauvaises réponses, essayé sur un test rapide puis un run (§4.6) ;
- l'écho de sens entre l'énoncé et la bonne réponse, mesuré sur les questions enregistrées, sans run (§4.7) ;
- les deux indicateurs de la définition de « facile », mesurés sur les questions enregistrées (§4.8).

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
  - Quand une option est nettement plus longue que les autres, c'est la bonne réponse 6 fois sur 10, contre 1 sur 4 au hasard (30 cas sur 53). Sur l'ensemble des questions, la bonne réponse n'est l'option la plus longue qu'un peu plus souvent que le hasard : 39 % contre 36 %, égalités comprises.
- **Le vérifieur garde nos bonnes questions.** Sur les 32 questions faciles qu'il a refusées au premier essai, 26 étaient justes.
  - Sur la bonne réponse, il ne se trompe presque jamais : il garde 99 % des bonnes questions (96 à 100), loin des 86 % mesurés sur Belebele, qui reformule.
  - Ses refus à tort viennent surtout de son jugement sur les mauvaises réponses. En comptant tous ses motifs, il garde 92 % des bonnes questions (87 à 96). Ces refus coûtent un nouvel essai, pas une question fausse.
- **Le premier levier n'apporte rien.** On a demandé au générateur de prendre les mauvaises réponses dans le document, et ajouté un contrôle gratuit qui refuse une bonne réponse nettement plus longue que les autres.
  - L'indice de longueur disparaît, comme prévu.
  - La devinabilité ne baisse pas : sur les faits inventés, 12 questions devinées sur 19, contre 10 sur 20 deux fois ; l'écart est dans le bruit.
  - Le générateur écrit deux fois plus de texte à chaque essai. Le coût par question passe de 0,0009 à 0,0012 € (+35 %, toujours sous le seuil), et le pire temps de 45 à 120 s, au-dessus du seuil de 90 s.
  - La justesse ne bouge pas : sur 90 questions relues de la même façon, 1 défaut, comme le run de référence sur les mêmes documents.

  Les deux réglages restent donc éteints : la configuration par défaut ne change pas.
- **Sur les faits inventés, la devinabilité vient du monde réel, pas d'un écho.** On soupçonnait un écho de sens entre l'énoncé et la bonne réponse (« blanche » appelle « cendre de lune »). Mesuré sur les questions enregistrées, il n'explique qu'un quart de la devinabilité au plus.
  - Ce n'est pas de la chance : avec les options dans un autre ordre, la moitié des questions sont devinées les deux fois.
  - Sur 29 de ces questions, 16 se devinent parce que la bonne réponse est la seule réaliste : les documents inventés suivent le monde réel (une salinité proche de l'eau de mer, le cuivre qui verdit dans l'eau saumâtre). 4 se devinent par un nom inventé qui a un sens, 4 ou 5 par la forme des options, 3 parce qu'elles demandent si le document est réel.
  - Aucun réglage n'a donc été essayé.
- **Les deux indicateurs de la définition ne jouent pas le même rôle** (§4.8).
  - **L'ancrage** compte les mots de la bonne réponse présents dans sa citation. Il range les niveaux dans l'ordre : dans le run mélangé, 86 % des faciles sont ancrées, 68 % des moyennes et 36 % des difficiles. Il est gratuit et entre dans le rapport de chaque run. Mais il ne voit aucun des défauts de la référence : une question fausse reprend bien les mots de sa citation.
  - **La réponse avec la phrase seule** montre que les citations portent la réponse : 107 des 108 questions faciles que le modèle ne devine pas se résolvent avec leur seule citation. Mais les moyennes et les difficiles aussi (99 et 97 %) : elle vérifie la citation, pas le niveau. Elle reste une mesure à la demande, pour 0,0001 € par question.

| Seuil | Résultat | Verdict |
|---|---|---|
| Questions livrées ≥ 98 % | 100 % (2 runs) | **passe** |
| Bonnes réponses fausses ≤ 3 % | 3 défauts sur 182, vrai taux au plus 4,2 % | **passe** |
| Citations qui ne prouvent pas ≤ 3 % | 2 sur 182, au plus 3,4 % | **passe** |
| Le vérifieur garde ≥ 90 % des bonnes questions | Nos questions : 99 % sur la bonne réponse (96 à 100), 92 % tous motifs (87 à 96). Belebele : 86 % (80 à 91) | **passe** sur la bonne réponse, comme on lit Belebele ; **à confirmer** tous motifs |
| Le vérifieur attrape une mauvaise clé ≥ 95 % | 99 % | **passe** |
| Coût ≤ 0,0018 € par question | 0,0009 € | **passe** |
| Pire temps ≤ 90 s | 44 et 48 s | **passe** |
| Refus au premier essai ≤ 15 % (non bloquant) | 14 % (10 à 20) | **à confirmer** |
| Devinable, faits inventés ≤ 40 % (indicatif) | 50 % (35 à 65) | **au-dessus**, à confirmer |

Ce tableau décrit la configuration par défaut, inchangée. Le levier essayé ferait manquer le pire temps (120 s) sans faire baisser la devinabilité (§4.6).

**Décidé le 2026-12-07 (par délégation de Baptiste, §6) :**

1. **La définition de « facile » et les seuils** sont adoptés tels que proposés (§2.3, §3).
2. **Le seuil du vérifieur** (#4) se lit sur la bonne réponse seule (99 %, passe) ; ses refus pour des mauvaises réponses trop faciles sont suivis à part.
3. **La décision produit reportée** : les questions portent sur le contenu important du document ; pas de test de devinabilité pendant la génération. La devinabilité des fictions reste un seuil indicatif, et le chantier des mauvaises réponses reste en pause.

La suite, les niveaux moyen et difficile, est dans [DIFFICULTY_LEVELS.md](DIFFICULTY_LEVELS.md). Ce qui en revient à cette phase :

4. **Le seuil de niveau des moyennes** (décidé le 2026-12-07, après mesure) : un plancher bloquant de 50 % de questions moyennes confirmées par la référence, et un objectif de 80 %, suivi à chaque étape. Le seuil d'avant, 85 %, n'est pas atteignable avec le générateur actuel : la part confirmée plafonne vers 55 % (57 % sur le test rapide, 55 % sur le run mélangé). Les deux voies pour aller plus haut, un vérifieur plus strict ou un générateur plus fort, coûtent plus que le seuil de coût.
5. **Le niveau des difficiles** est en attente de décision : un seul endroit du document suffit le plus souvent à choisir la bonne réponse (DIFFICULTY_LEVELS.md §7.6).

La proposition elle-même (définition, seuils, ordre des chantiers) n'a pas changé. Les §2 et §3 la détaillent, le §4 donne les résultats des mesures et le §5 l'ordre des chantiers, mis à jour.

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

- **Ancrage** (gratuit, codé et mesuré au §4.8) : la part des questions faciles dont la bonne réponse reprend l'essentiel des mots porteurs d'une seule phrase citée (au moins la moitié de ses mots). C'est la définition de Sugawara appliquée à nos citations. Il est dans le rapport de chaque run depuis le 2026-12-04, pour chaque niveau de difficulté.
- **Réponse avec la phrase seule** (quelques centimes, codée et mesurée au §4.8) : un petit modèle reçoit la question et les seules phrases citées, et doit trouver la bonne réponse (`answer-check --condition cited_sentence`). C'est la mesure de « réponse possible avec le texte » de Säuberli et Clematide (2024). On attendait qu'elle contrôle aussi la clé : si le modèle choisit une autre option avec la bonne phrase sous les yeux, la question est ambiguë. En pratique, elle ne signale qu'un défaut sur 16.

Mesurés le 2026-12-04 (§4.8), les deux critères du test ne jouent pas le même rôle. Le second (les mots de la bonne réponse dans la phrase citée) distingue le niveau facile : c'est l'ancrage. Le premier (la phrase suffit à répondre) est vrai de toute bonne question, quel que soit son niveau : il vérifie la citation. Le test peut rester tel quel.

Changements à faire si la définition est adoptée (pas dans cette PR, puisque rien n'est réglé ici) :

- dans le PRD (F-10), « rappel » devient « reconnaissance » et « un seul passage » devient « une phrase d'un passage » ;
- le vérifieur et le juge reçoivent le même texte (`DIFFICULTY_DEFINITIONS`) ;
- les deux indicateurs ci-dessus sont ajoutés au rapport. C'est fait pour l'ancrage, sans attendre l'adoption, car il ne change rien au produit ; la phrase seule reste une mesure à la demande (§4.8).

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
| 4 | Le vérifieur garde ≥ 90 % des bonnes questions | Belebele, 147 questions affirmatives : **86,4 %** (règle b simulée) ; 63,9 % avec la règle stricte. Nos questions faciles (§4.5) : **98,8 %** sur la bonne réponse, 92,4 % tous motifs | Belebele 80 à 91 % ; nos questions 95,8 à 99,7 % (bonne réponse), 87,4 à 95,5 % (tous motifs) | 2 mesures sur Belebele (87 % le 2026-12-03), 1 sur nos questions | **passe** sur la bonne réponse, comme on lit Belebele ; **à confirmer** tous motifs (lecture à décider, §6) |
| 5 | Le vérifieur attrape une mauvaise clé ≥ 95 % | 98,6 % (règle b) ; 99,3 % (règle stricte) | 95 à 100 % | 1 | **passe** |
| 6 | Coût par question livrée ≤ 0,0021 $ | 0,0011 et 0,0010 $ (0,0009 €) | — | 2 | **passe** |
| 7 | Pire temps (p95) ≤ 90 s | 48 et 44 s | — | 2 | **passe** (sous 70 s) |
| 8 | Refus au premier essai ≤ 15 % (non bloquant) | 10,8 et 16,2 % par document ; 51 questions sur 364 (14 %) | 10 à 20 % | 2 | **à confirmer** |
| 9 | Devinable, faits inventés ≤ 40 % (indicatif) | 10 sur 20, deux fois : **50 %** | 35 à 65 % | 2 (3 prévus) | **au-dessus**, à confirmer |
| 10 | Devinable, tous documents (suivi) | 297 sur 364 : **82 %** ; petits textes de culture générale 72 sur 72, documents réels 81 %, faits inventés 50 % | 75 à 86 % | 2 | suivi |

Garde-fous : 100 % des citations retrouvées mot pour mot, aucune erreur de document. La couverture est de 89,6 et 91,2 %, contre 92,5 % pour la référence en profil mélangé ; c'est la base de non-régression du profil `easy-single`.

**Verdict.** Tous les seuils bloquants mesurés sur les questions passent. Le seuil du vérifieur (#4) n'était d'abord mesuré que sur Belebele, dont la fourchette chevauche le seuil ; mesuré depuis sur nos propres questions (§4.5), il passe si on lit, comme sur Belebele, le seul verdict sur la bonne réponse.

On ne pouvait pas trancher #4 en relançant Belebele : l'échantillon est fixe, 147 questions, et deux mesures donnent déjà 86 et 87 %. Il fallait une mesure sur nos propres questions faciles :

- **indirecte, gratuite.** Le vérifieur ne refuse que 32 premiers essais sur 364 (9 %, de 6 à 14 %), dont 6 sur la bonne réponse. Même si toutes ces questions étaient bonnes, il en garderait 91 %.
- **directe, 0,07 € (§4.5).** On a annoté ces 32 questions refusées, comme le run 1 : Claude à l'aveugle, Mistral en second avis, puis un arbitrage. La part de bonnes questions parmi elles donne le vrai taux de refus à tort.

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
  - **Des défauts d'écriture.** Sur les faits inventés, 1 question sur 2 se devine. Et quand une option est nettement plus longue que les trois autres (au moins 10 caractères et 10 % de plus), c'est la bonne réponse 30 fois sur 53 (57 %, contre 25 % au hasard) : c'est un indice de forme que les guides d'écriture déconseillent (Haladyna et al. 2002, règles 24 et 28). Sur l'ensemble des questions, l'écart est faible : la bonne réponse est l'option la plus longue dans 39 % des questions, contre 36 % attendus au hasard en comptant les égalités. Une première version de ce document comparait ces 39 % à 25 %, sans compter les égalités, ce qui exagérait l'indice. Le modèle du test ne s'en sert pas : il devine moins bien quand la bonne réponse est la plus longue (75 %) que quand elle ne l'est pas (86 %).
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

### 4.5 Le vérifieur sur nos questions refusées (2026-12-04)

**Ce qui a été fait.** Les 32 premiers essais que le vérifieur a refusés dans les deux runs, pour l'un de ses cinq critères, ont été relus option par option avec le protocole de la référence : Claude à l'aveugle, Mistral en second avis (0,08 $), puis l'arbitrage des 3 désaccords. Rien n'a changé dans le vérifieur. Détail et fichiers : [`components/easy-single-rejected/`](../../evals/results/bench-v1/components/easy-single-rejected/README.md).

**26 des 32 questions refusées sont justes.** Les 6 autres ont un vrai défaut, et le refus était mérité.

| Motif du refus | Questions | Justes (refus à tort) | Défauts (refus mérité) |
|---|---|---|---|
| La bonne réponse ou sa citation | 8 | 4 | 4 |
| Mauvaises réponses trop faciles seulement | 21 | 19 | 2 |
| Difficulté ou énoncé seulement | 3 | 3 | 0 |
| **Total** | **32** | **26** | **6** |

**Le seuil #4.** Parmi les premiers essais que le vérifieur a jugés, il y a environ 343 bonnes questions : 26 refusées à tort, et environ 317 acceptées (322 acceptées, dont 1,6 % de défauts comme dans la référence du run 1). Intervalles à 95 %, effet de grappe de 2 :

| Lecture | Bonnes questions gardées | Intervalle | Verdict |
|---|---|---|---|
| Verdict sur la bonne réponse seulement, comme on lit Belebele | **98,8 %** (4 refus à tort) | 95,8 à 99,7 % | **passe** |
| Tous les motifs de refus | **92,4 %** (26 refus à tort) | 87,4 à 95,5 % | **à confirmer** |
| Tous les motifs, sauf les 7 refus où Claude voit aussi une mauvaise réponse faible | 94,3 % | 89 à 97 % | à confirmer |

- **Sur la bonne réponse, le vérifieur se trompe peu** : 4 clés justes contestées sur environ 340, loin des 14 % que suggérait Belebele. Belebele reformule ; nos questions faciles reprennent les mots du document.
- **Ses refus à tort viennent surtout du critère « mauvaises réponses plausibles »** : 19 bonnes questions. La référence ne juge pas la plausibilité ; Claude, à qui l'on a demandé de signaler les mauvaises réponses faibles, en voit au moins une dans 7 de ces 19 questions. Un tel refus coûte un nouvel essai, jamais une question fausse.
- **Dans les deux lectures, moins de 10 % des bonnes questions sont refusées**, le critère que le §5 (point 3) s'était fixé. Seul l'intervalle de la lecture « tous motifs » chevauche le seuil de 90 %. Quelle lecture compte est une décision (§6) ; je recommande la première, celle du seuil tel qu'il est mesuré sur Belebele.
- **En passant** : le vérifieur arrête 6 défauts au premier essai, contre environ 5 qui passent (3 sur 182 livrées dans la référence du run 1). Sur ces petits nombres, il arrête environ un défaut naturel sur deux.

**Limites** : 32 questions seulement ; les essais refusés ne sont jamais mélangés, si bien que la bonne réponse y est souvent la première option (les annotateurs ne le savaient pas) ; le taux de défauts parmi les acceptés vient du run 1, pas des premiers essais du run 2.

### 4.6 Premier levier sur les mauvaises réponses : pas de gain (2026-12-04)

**Ce qui a été essayé.** Deux réglages, éteints par défaut (DESIGN C-43), allumés ensemble pour la mesure :

- **Des mauvaises réponses prises dans le document** (`QUIZTONIC_GENERATION__EASY_DISTRACTORS`). Une section ajoutée à la consigne du générateur ([`easy_distractors.md`](../../src/quiztonic/llm/prompts/easy_distractors.md)) demande, pour une question facile, trois mauvaises réponses du même type que la bonne, que le document attache à autre chose : une autre date, un autre nom, un autre terme qu'il cite. Elle demande aussi de vérifier que le document ne les rend pas vraies, et quatre options de même forme et de même longueur. Elle n'ajoute aucun indice de forme. C'est la définition du §2.3, et la règle 29 de Haladyna et al. (2002) : des mauvaises réponses plausibles.
- **Un contrôle gratuit de la longueur** (`QUIZTONIC_GENERATION__KEY_LENGTH_CHECK`). Avant le vérifieur, il refuse une question à réponse unique dont la bonne réponse dépasse chaque mauvaise réponse d'au moins 10 caractères et 10 %, et demande au générateur de rééquilibrer. Haladyna et al. (2002) demandent des options de longueur à peu près égale (règle 24) et pas de bonne réponse qui se remarque (règle 28). Le contrôle ne regarde que la bonne réponse : c'est elle qui donne l'indice, et exiger quatre longueurs égales forcerait du remplissage.

Mesure la moins chère d'abord : un test rapide (0,04 $), puis un run d'entraînement (0,22 $), comparé aux deux runs de référence avec `quiztonic quality compare`, même profil et même texte lu. La comparaison ne rend aucun « à confirmer » : pas de second run. Détail : [`components/easy-single-levers/`](../../evals/results/bench-v1/components/easy-single-levers/README.md).

| Mesure | Référence (r1, r2) | Avec le levier | Lecture |
|---|---|---|---|
| Questions livrées | 182 et 182 sur 182 | 180 sur 182 | stable (−0,9 point, −2,4 à +0,5) |
| Couverture | 89,6 et 91,2 % | 86,3 % | stable (−4,1 points, −10,3 à +2,1), sous la limite de 5 points |
| Refus au premier essai, par document | 10,8 et 16,2 % | 16,2 % | stable (+2,7 points, −3,0 à +8,5) |
| dont mauvaises réponses trop faciles | 9 et 14 | 6 | dans le bruit |
| dont longueur (nouveau contrôle) | — | 10 | — |
| dont délai dépassé | 1 et 1 | 7 | **pire** |
| Coût par question livrée | 0,0011 et 0,0010 $ | 0,0014 $ | +35 à 40 % (+0,0002 à +0,0005 $), régression non bloquante ; sous le seuil #6 |
| Pire temps (p95 par document) | 48 et 44 s | **120 s** | **seuil #7 manqué** |
| Devinable, tous documents | 82 % (297 sur 364) | 76 % (132 sur 173) | −4,8 points apparié (−11,8 à +2,3) : bruit |
| Devinable, faits inventés | 10 sur 20, deux fois (50 %) | 12 sur 19 (63 %, 33 à 86) | **pas de gain** |
| Bonne réponse = option la plus longue, égalités comprises | 39 % (hasard 36 %) | 35 % (hasard 38 %) | dans le bruit |
| Option nettement plus longue qui est la bonne réponse | 30 sur 53 | 0 sur 16 | supprimé, par construction |
| Défauts, référence de modèles sur 8 documents | 1 sur 90 (run 1) | 1 sur 90 | identique ; aucune citation insuffisante de part et d'autre |

**La justesse.** 8 documents sur 16, tirés au hasard par genre (les 2 aux faits inventés, 2 petits textes, 3 documents réels, 1 long texte historique), soit 90 questions, ont été relus avec le protocole de la référence : Claude à l'aveugle, Mistral en second avis (0,05 $), arbitrage du seul désaccord. Résultat : 1 défaut sur 90, comme le run 1 sur les mêmes documents. Le défaut vient du levier lui-même : à « Que rejette une plante le jour ? », la mauvaise réponse « De l'eau » est prise de ce que le document attache à la respiration, mais il dit aussi que les feuilles laissent sortir de la vapeur d'eau. C'est le risque que la consigne nomme (« vérifier que le document ne rend pas la mauvaise réponse vraie »), réalisé une fois.

**Pourquoi c'est plus lent.** Avec la nouvelle consigne, le générateur écrit en moyenne 1 050 tokens (des morceaux de mots) par essai, contre 450 : il cherche trois alternatives dans le texte. Le coût de génération passe de 0,09 à 0,17 $ par run, et 13 essais dépassent le délai, contre 1 par run. Le délai de 120 s par document est alors atteint, et 2 questions manquent.

**Pourquoi la devinabilité ne baisse pas.** Les mauvaises réponses viennent bien du document, mais l'origine des mauvaises réponses ne suffit pas. En lisant les questions devinées, on a d'abord vu un écho de sens avec l'énoncé : une matière décrite comme « blanche » appelle « cendre de lune », et les noms du récit portent leur sens (l'île « Ténu », la première capitale « Port-Hélice »). La mesure qui a suivi (§4.7) montre que cet écho ne concerne que quelques questions : la cause principale est que les documents inventés suivent le monde réel.

**Un effet de bord.** Avec le contrôle, une option nettement plus longue n'est jamais la bonne réponse : un élève rusé pourrait l'écarter. Cela touche 16 questions sur 180 (9 %), un indice faible.

**Verdict : pas de gain.** Ni la devinabilité ni la part des bonnes réponses les plus longues ne bougent au-delà du bruit, et le pire temps dépasse le seuil. Les deux réglages restent éteints ; la configuration par défaut ne change pas. Le contrôle de longueur seul n'a pas été mesuré à part : il retire un indice que des élèves exploitent mais que le modèle du test n'utilise pas, pour environ 6 % d'essais en plus, sans le surcoût de la consigne. Il pourra être réessayé seul si l'on vise des élèves rusés plutôt que la devinabilité mesurée.

### 4.7 L'écho entre l'énoncé et la bonne réponse : n'explique pas la devinabilité (2026-12-04)

**Ce qui a été fait.** Sur les questions déjà enregistrées des trois runs `easy-single` (r1, r2 et le levier), sans nouveau run, on a mesuré deux signaux d'écho entre l'énoncé et chaque option :
- la proximité de sens, calculée par les vecteurs de mots du produit (`text-embedding-3-small`, 0,0007 $) ;
- les mots partagés.

On les a comparés aux questions devinées par le test de réponse. Le test a aussi été relancé avec les options dans un autre ordre (0,058 $), pour séparer la chance des vrais indices. La règle de décision a été fixée avant tout calcul : l'écho devait expliquer au moins la moitié de la devinabilité au-dessus du hasard sur les faits inventés, avec un écart net. Détail et fichiers : [`components/easy-single-echo/`](../../evals/results/bench-v1/components/easy-single-echo/README.md).

**Résultat : non.** Sur les 59 questions des deux documents aux faits inventés :

| Mesure | Proximité de sens | Mots partagés |
|---|---|---|
| La bonne réponse est l'option la plus proche de l'énoncé | 19 % (hasard : 25 %) | 2 % |
| Devinées quand elle l'est / sinon | 64 % / 52 %, dans le bruit | — |
| Part de la devinabilité au-dessus du hasard expliquée | 25 % | 4 % |

- **Ce n'est pas de la chance.** Avec un second ordre des options, 29 questions sur 58 sont devinées les deux fois. La chance seule en donnerait environ 4.
- **Pourquoi elles se devinent.** Deux Claude ont classé l'indice de chacune des 29 questions, chacun à l'aveugle de l'autre. Ils sont d'accord sur 28 :
  - **16 par le monde réel** : la bonne réponse est la seule réaliste. Une salinité proche de celle de l'eau de mer, le cuivre qui verdit dans l'eau saumâtre, une vieille horloge aujourd'hui au musée.
  - **4 par un nom inventé qui a un sens** : l'île « Ténu », l'alliage « pewterine », « Port-Hélice ». C'est l'écho soupçonné, mais il est rare.
  - **4 ou 5 par la forme des options** : la seule option du bon genre, ou une bonne réponse qui partage un élément avec chaque mauvaise réponse.
  - **3 parce qu'elles demandent si le document est réel.**
  - **1 ou 2 sans indice visible.**
- **Les questions jamais devinées** demandent une valeur arbitraire, avec des mauvaises réponses aussi vraisemblables : une année parmi des années proches. Le même fait bascule selon ce qu'on demande. « En quelle année le Conseil classe-t-il les lagunes en réserve ? » n'est jamais devinée ; « Que décide le Conseil en 1964 ? » l'est toujours.
- **Le contrôle gratuit envisagé viserait mal.** Refuser une bonne réponse nettement plus proche de l'énoncé que les mauvaises toucherait 12 à 28 % des questions, mais seulement 1 ou 2 des 59 questions des faits inventés. Sur les documents réels, la bonne réponse est plus souvent la plus proche (42 %), et ces questions se devinent davantage, mais par le savoir général : les vecteurs de mots rapprochent une question connue de sa réponse connue.
- **Deux indices de forme mineurs.** Quand les options sont des nombres, la bonne réponse est au milieu des valeurs 68 % du temps, contre 50 % au hasard ; le modèle du test ne s'en sert pas. Et 6 questions sur 544 portent sur la licence ou le caractère fictif d'un document dont le texte le mentionne.

**Verdict : l'écho n'explique pas la devinabilité, et aucun réglage n'a été essayé.** La cause principale, des documents inventés qui suivent le monde réel, appellerait des mauvaises réponses aussi réalistes que la bonne. Deux consignes l'ont déjà demandé sans gain net : la règle « réponses rivales » (+7 points) et le levier du §4.6. Le levier qui viserait directement la mesure serait un test de devinabilité pendant la génération ; il rejoint la décision produit reportée (§5, point 2, et §6).

**Limites** : 59 questions dans deux documents ; un seul modèle devine ; le classement des indices dit ce qui est plausible, pas ce que le modèle a réellement utilisé.

### 4.8 Les deux indicateurs de la définition : l'ancrage sépare les niveaux, la phrase seule vérifie la citation (2026-12-04)

**Ce qui a été fait.** Les deux critères du test opérationnel (§2.3) ont été codés, puis mesurés sur les questions déjà enregistrées, sans nouveau run :

- **l'ancrage**, gratuit (`evals/anchoring.py`) : la part des mots porteurs de chaque bonne réponse (mots d'au moins trois lettres hors mots outils, comparés sur leurs cinq premières lettres, et nombres) qui figurent dans une de ses citations. Une question est ancrée à partir de la moitié, entièrement ancrée quand tous y sont ;
- **la réponse avec la phrase seule** : `answer-check --condition cited_sentence` donne à gpt-oss-120b l'énoncé, les options mélangées et les seules citations de la question (0,10 $ pour 942 questions).

Les runs mesurés sont les trois runs `easy-single` et, en contraste, le run de référence en profil mélangé. Les défauts viennent des trois références faites par des modèles : le run 1, l'échantillon du levier et la référence du vérifieur, soit 16 défauts, dont 6 sur des questions faciles. La règle de décision a été fixée avant le calcul : un indicateur entre dans le rapport s'il sépare les faciles des moyennes (au moins 15 points, test de Fisher sous 5 %) ou s'il repère les défauts (deux fois plus de défauts parmi les questions qu'il signale), et s'il est gratuit. Détail et fichiers : [`components/easy-single-indicators/`](../../evals/results/bench-v1/components/easy-single-indicators/README.md).

| | Ancrage | Phrase citée seule |
|---|---|---|
| Faciles des runs `easy-single` | 91 %, 91 % et 93 % ancrées | 99 % résolues |
| Run mélangé : faciles, moyennes, difficiles | 86 %, 68 %, 36 % (entièrement : 55 %, 15 %, 3 %) | 92 %, 99 %, 97 % |
| Sépare les faciles des moyennes | **oui** : +18 points, p = 0,025 | **non** |
| Repère les défauts | **non** : les 6 défauts faciles sont tous ancrés | **non montré** : 1 défaut sur 16 |
| Verdict | **dans le rapport de chaque run**, gratuit | **à la demande**, 0,0001 € par question |

- **L'ancrage mesure la difficulté, pas la justesse.** Il range les trois niveaux dans l'ordre, et la référence du vérifieur, tirée d'un autre run, donne le même ordre (92 %, 71 %, 47 %). Mais une question fausse reprend bien les mots de sa citation : une question à deux bonnes réponses, ou dont une mauvaise réponse ne peut pas être écartée, reste ancrée. Même les deux citations « qui ne prouvent pas » de la référence des faciles contiennent les mots de la bonne réponse.
- **Ce que signalent les questions faciles non ancrées.** Sur les 17 du run 1, lues une par une :
  - 5 ont la réponse hors de la citation : la phrase citée dit le fait, mais nomme la réponse par un pronom ;
  - 7 reformulent ou déduisent la bonne réponse, et sont en fait moyennes (« le principe du moindre privilège », que la phrase décrit sans le nommer) ;
  - 5 sont des artefacts du calcul : prénoms ajoutés, symboles.

  L'ancrage signale donc assez bien les questions qui ne sont pas faciles au sens proposé. Mais il n'en fait pas un contrôle : refuser ces questions écarterait 9 % des questions faciles, toutes justes selon la référence.
- **La phrase seule vérifie la citation.** Sur les 108 questions faciles que le modèle ne devine pas sans le document, 107 se résolvent avec la seule citation : les citations portent la réponse, comme le dit la référence (2 citations insuffisantes sur 182). Mais les moyennes et les difficiles se résolvent aussi avec leurs citations : c'est une propriété de toute bonne question, pas une marque des faciles. Et une question ambiguë se résout avec sa citation, puisque celle-ci soutient la bonne réponse proposée : sur 491 questions annotées, le test n'en signale que 2, dont un défaut.

**Verdict.** L'ancrage entre dans le rapport de chaque run (`quality run`, section « Ancrage des bonnes réponses par difficulté », et `totals.anchoring_by_difficulty` dans le JSON) ; c'est un indicateur, pas un contrôle du produit. La phrase seule reste une condition d'`answer-check`, à lancer quand une modification peut toucher les citations. La définition n'a pas besoin de changer.

**Limites** : 16 défauts seulement, dont 6 faciles ; l'ancrage compte des mots et ne voit pas un synonyme ; le modèle de la phrase seule connaît le monde, d'où la lecture sur les questions qu'il ne devine pas ; 51 questions faciles dans le run mélangé, et un écart avec les moyennes qui dépasse de peu le seuil fixé ; le classement des 17 questions est une lecture de Claude, indicative.

## 5. L'ordre des chantiers

Chaque chantier se mesure d'abord par la voie la moins chère : rejeu des questions enregistrées (quelques centimes), puis test rapide (0,03 €), puis jeu d'entraînement (0,20 à 0,35 € le run). Sa réussite se lit sur les seuils du §3.

1. **Mesure de départ et définition (§2.3, §4).** La mesure de départ est faite (0,53 €), et les deux indicateurs de la définition aussi (§4.8, 0,09 €) : l'ancrage sépare les niveaux et entre dans le rapport de chaque run ; la phrase seule vérifie la citation et reste une mesure à la demande. Reste la définition, à valider.
2. **Des mauvaises réponses moins faciles à écarter.** La mesure de départ le confirme comme premier chantier :
   - c'est le premier motif de refus au premier essai (23 motifs sur 51 questions refusées) ;
   - 1 question sur 2 se devine sur les faits inventés ;
   - une option nettement plus longue que les autres est la bonne réponse 30 fois sur 53 (sur l'ensemble, 39 % contre 36 % au hasard).

   Ce constat rejoint les trois runs mélangés du §1.2 (7 motifs sur 15). C'est aussi ce qui reste devinable par défaut d'écriture : une question à réponse unique sur deux se résout par le bon sens ([GUESSABILITY.md](GUESSABILITY.md)), et la consigne « réponses rivales » n'a gagné que 7 points ([PROMPT_A.md](../../evals/results/bench-v1/PROMPT_A.md)).
   - **Première piste, essayée le 2026-12-04 : pas de gain (§4.6).** Des mauvaises réponses prises dans le document, plus un contrôle gratuit de la longueur de la bonne réponse. La devinabilité ne baisse pas, le pire temps passe à 120 s. Les deux réglages restent éteints.
   - **Deuxième piste, mesurée le 2026-12-04 sans run : l'écho de sens n'explique pas la devinabilité (§4.7).** Sur les faits inventés, elle vient surtout de documents qui suivent le monde réel : la bonne réponse est souvent la seule réaliste.
   - **Ce qui resterait** : un test de devinabilité pendant la génération. Un petit modèle répond à chaque question facile sans le document, deux fois, options mélangées, pour environ 0,0001 € par question. Une question qu'il devine les deux fois est réécrite avec ce retour.
     - Il viserait directement la mesure. Mais il toucherait aussi les trois quarts des questions des documents réels, devinées par le savoir général : il rejoint la décision produit reportée.
     - **Mesure** : test rapide puis run, environ 0,35 € ; devinabilité sur les faits inventés, refus au premier essai, coût par question, pire temps.
   - **En pause depuis le 2026-12-04**, comme recommandé. La devinabilité reste suivie, avec son seuil indicatif ; le test de devinabilité pendant la génération attend la décision produit reportée.
3. **Les bonnes questions que le vérifieur refuse à tort.** Ces refus coûtent un nouvel essai et du délai, et peuvent faire manquer une zone du document.
   - **Mesuré le 2026-12-04 (§4.5)** : il refuse à tort 1 % des bonnes questions sur la bonne réponse, 8 % en comptant tous ses motifs. Les deux sont sous les 10 % que ce point s'était fixés : le chantier tombe, sauf si Baptiste retient la lecture « tous motifs » du seuil #4, dont l'intervalle chevauche 90 %.
   - **Si un réglage venait plus tard**, il porterait sur le critère « mauvaises réponses plausibles », pas sur la clé : 19 des 26 refus à tort viennent de lui.
4. **Le contrôle des citations.** Le vérifieur ne repère que 9 citations décalées exprès sur 38.
   - **La piste** : pour une question facile, un contrôle automatique et gratuit, qui vérifie que les mots de la bonne réponse sont dans une phrase citée. C'est l'indicateur d'ancrage du §2.3, utilisé comme contrôle.
   - **Affaiblie par le §4.8** : l'ancrage refuserait 9 % des questions faciles, toutes justes selon la référence, et laisserait passer les deux citations insuffisantes de la référence, qui contiennent les mots de la bonne réponse. Il ne resterait utile que contre une citation décalée vers un autre passage, un défaut que la référence n'a pas trouvé dans nos questions faciles.
   - **Mesure, si on la reprend** : rejeu avec des citations décalées exprès (`replay-verifier --plant wrong_passage`, quelques centimes).
   - **Priorité basse** : la mesure de départ trouve 2 citations insuffisantes sur 182, et la phrase seule confirme que les citations portent la réponse (§4.8).
5. **Les doublons.** Ils se confirment sur la mesure de départ (9 refus sur 364 premiers essais), et la couverture est d'environ 2 points sous le profil mélangé. Les questions faciles convergent vers les faits les plus saillants. La piste serait de signaler au générateur les faits déjà pris dans les zones voisines. Priorité basse : un doublon ne coûte qu'un nouvel essai.

Hors de cette étape :

- les **décisions produit sur la devinabilité**, reportées par Baptiste ;
- la **définition d'une question difficile** ([COST_LEVERS.md](COST_LEVERS.md), point 2), qui attend la fin des faciles ;
- les **leviers de coût** : une question facile coûte déjà moins cher que la moyenne.

Après les faciles, le même outil servira pour les moyennes : un profil `medium-single` s'ajoute en une ligne (skill `benchmark`).

## 6. Les décisions (prises le 2026-12-07)

Baptiste a délégué ces décisions le 2026-12-07 (bonne pratique d'abord, il teste une version stable). Elles ont été prises ce jour-là, avec leurs raisons, dans [DIFFICULTY_LEVELS.md](DIFFICULTY_LEVELS.md) §2 ; la colonne « Proposé » garde la recommandation d'origine.

| Décision | Proposé | Décidé le 2026-12-07 | Coût |
|---|---|---|---|
| Définition de « facile » (§2.3), mot « reconnaissance » dans le PRD, Q-13 tranchée côté facile | Adopter | Adoptée : PRD F-10 dit « reconnaissance » et « une phrase d'un passage » ; Q-13 est close, avec les niveaux moyen et difficile (DIFFICULTY_LEVELS.md §3) | 0 € ; 0,09 € dépensés pour les indicateurs |
| Seuils de sortie (§3) | Valider, avec la devinabilité en suivi et le vérifieur à 90 % | Adoptés tels quels | 0 € |
| Mesurer le vérifieur sur nos questions faciles refusées (§4.2) | Fait le 2026-12-04 (§4.5) : 26 refus à tort sur 32 | Fait | 0,07 € dépensés |
| Lecture du seuil du vérifieur (#4) : la bonne réponse seule, ou tous ses motifs (§4.5) | La bonne réponse seule | La bonne réponse seule (99 %) ; les refus pour mauvaises réponses trop faciles sont suivis à part et ne bloquent pas | 0 € |
| Premier chantier (§5) | Les mauvaises réponses (point 2), en pause depuis le 2026-12-04 | Reste en pause ; la suite de la phase qualité porte sur les niveaux moyen et difficile (DIFFICULTY_LEVELS.md) | 0,28 € pour le levier, 0,05 € pour l'écho |
| Test de devinabilité pendant la génération (§4.7, §5 point 2) | À décider avec la décision produit reportée | Pas de test pendant la génération : les questions portent sur le contenu important du document, pas sur ce que seul le document dit (Haladyna et al., 2002 : éviter l'anecdote). La devinabilité des fictions reste un seuil indicatif | 0 € |
| Justesse des réponses : référence faite par des modèles ou juge ? | La référence pour les étapes ; le juge au jalon de sortie | Adopté : la référence faite par des modèles mesure chaque étape, le juge le seul jalon de sortie | 0,22 € contre 3,78 € par run |
| Seuil de niveau des questions moyennes, après mesure (DIFFICULTY_LEVELS.md §6.6) | 85 % avant mesure | Un plancher bloquant de 50 % et un objectif de 80 % : la part confirmée plafonne vers 55 % avec le générateur actuel | 0 € |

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
- les refus au premier essai des questions faciles à réponse unique dans les runs enregistrés ;
- la longueur des options des questions livrées : bonne réponse la plus longue (égalités comprises) contre le hasard, et options nettement plus longues que les autres (au moins 10 caractères et 10 % de plus que la suivante). Les runs se passent en arguments, par exemple les deux runs `easy-single` et celui du levier.

`docs/research/scripts/easy_indicators.py` donne les indicateurs de la définition (§4.8) : `anchoring` l'ancrage des questions livrées par run et par difficulté, `reference` l'ancrage contre les défauts des trois références, `sentence` les résultats de la phrase seule (gratuits) ; `sentence-items` passe la phrase seule sur les questions de la référence du vérifieur, refusées comprises (0,03 $).

`docs/research/scripts/echo_stats.py` donne la mesure de l'écho (§4.7) : `similarities` calcule la proximité de sens et les mots partagés entre l'énoncé et chaque option (une fraction de centime), `analyze` les compare aux questions devinées et compte les questions devinées avec deux ordres des options (gratuit).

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
