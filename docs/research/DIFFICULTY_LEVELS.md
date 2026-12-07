# Niveaux de difficulté : trois niveaux qu'on peut vérifier

> **État au 2026-12-07** : les deux parties sont mesurées. Les moyennes passent le nouveau plancher de niveau (55 % confirmées sur le run mélangé, pour 50 %, objectif 80 %), mais pas le seuil des citations (7 %). Les difficiles passent la livraison, la justesse, le coût et le temps, et échouent au niveau (8 % pour 80 %) et aux citations (16 % pour 3 % ; la règle « citer les mots qui décident », active par défaut depuis, les ramène de 30 % à 10 % dans une même relecture stricte, sans changer la part des vraiment difficiles : [CITATION_SUPPORT.md](CITATION_SUPPORT.md) §7) ; trois corrections essayées n'y changent rien, la dernière étant la grille des mauvaises réponses construite dans une sortie structurée (§7.7, réglage éteint), et elles sont livrées telles quelles, dites honnêtement : deux passages distincts cités, pas encore un vrai raisonnement en plusieurs étapes (§7.6, PRD Q-15). Le run mélangé final passe les seuils du banc ; son pire temps (97 s) dépasse les 90 s de N-7, comme les références (§8).

| | |
|---|---|
| **Date** | 2026-12-07 |
| **Base** | PRD 0.28 (F-10, Q-13 tranchée, D15) et 0.29 (Q-15, Q-16), DESIGN 0.41 (C-48) et 0.43, banc qualité `bench-v1` 1.2.0, configurations `44748ea0` (première consigne), `ec54b189` (définition stricte, abandonnée), `47c6db2c` (consigne resserrée du générateur, gardée), `cd2a34ce` (consigne croisée des difficiles, retirée) `67c733bb` (« nécessaire pour choisir » dans la définition des difficiles, retirée) et `a1e3387f` (grille des difficiles, réglage `HARD_GRID` éteint, §7.7) ; la règle 12 (aucune question sur le document lui-même) change encore l'empreinte, sans run payé ; références de comparaison : `2026-12-04_dev_f6d0da0a_nojudge-3` (profil mélangé) et `2026-12-04_dev-easy-single_f6d0da0a_nojudge_r1` (profil `easy-single`) |
| **Décisions** | prises le 2026-12-07 par délégation (Baptiste a délégué les décisions de qualité à Claude le 2026-12-07) et consignées par la session de coordination ; elles ne se rouvrent que si une mesure les contredit |
| **Dépense** | 2,22 $ (1,91 €) pour toute la tâche, sur un plafond de 2,40 € : 0,82 € pour la première partie (§6.1), 1,09 € pour la seconde (§7.1) ; puis 0,12 $ (0,10 €) pour la grille (§7.7), sur un plafond de 1,50 € ; juge éteint, sans trace |
| **Taux** | 1 $ = 0,86 €, comme dans [COST_LEVERS.md](COST_LEVERS.md) |
| **Calculs** | [`scripts/difficulty_levels.py`](scripts/difficulty_levels.py) et [`scripts/levels_reference.py`](scripts/levels_reference.py), gratuits et hors ligne |

## En bref

**Ce qui change pour le produit.**

- Les trois niveaux de difficulté sont définis par ce que l'élève doit faire : **reconnaître** un fait qu'une phrase énonce (facile), **comprendre ou appliquer** un passage (moyen), **combiner** des faits de deux endroits distincts du document (difficile). Le générateur, le vérifieur et le juge lisent le même texte.
- Une question difficile qui ne s'appuie que sur un seul endroit du document est refusée avant le vérifieur, sans coût. Un document trop court pour deux endroits distincts reçoit des questions moyennes à la place, et le quiz le signale.
- Pour les questions moyennes, le générateur vise plus haut que ce minimum : une réponse qu'aucune phrase ne donne toute faite.

**Ce que montrent les mesures des questions moyennes.**

- Le run d'entraînement (182 questions, première consigne) passe la livraison (100 %), la justesse (2 bonnes réponses fausses, 1 %) et le coût (0,0018 € la question, au seuil). Le pire temps, 91 s pour un seuil de 90, est à confirmer.
- Mais **une question « moyenne » sur trois seulement l'est vraiment** selon la référence (deux lectures à l'aveugle par Claude, puis un arbitrage) : les autres demandent un fait ou une cause qu'une phrase du texte donne, à peine reformulés. Les citations ne prouvent pas toute la réponse dans 4 % des cas, pour un seuil de 3 % : trop proche pour trancher.
- Deux corrections essayées sur le test rapide (28 questions) :
  - une définition plus stricte pour tous : le vérifieur refuse alors la plupart des essais, 82 % des questions sont livrées et le coût est multiplié par 2,5. Abandonnée ;
  - une consigne plus exigeante pour le générateur seul : livraison, temps et coût à peu près inchangés, et **57 % de moyennes confirmées au lieu de 29 %** sur les mêmes documents. Gardée.

**Décidé pour les moyennes** (2026-12-07) : la consigne resserrée reste par défaut ; le seuil de niveau devient un plancher bloquant de 50 % et un objectif de 80 %. Avec le générateur actuel, la part confirmée plafonne vers 55 % ; un générateur plus fort coûterait vingt fois plus (§6.6). Une règle s'ajoute pour tous les niveaux : aucune question sur le document lui-même (son genre, ses faits inventés ou réels, son auteur, son titre).

**Ce que montrent les questions difficiles** (182 demandées, §7) :

- 98 % livrées, 3 % de bonnes réponses fausses, 0,0031 € la question, 102 s au pire : ces seuils passent.
- Toutes s'appuient sur deux endroits distincts du document, mais **dans neuf cas sur dix, un seul endroit suffit à choisir la bonne réponse** : 8 % seulement sont difficiles pour de bon selon la référence.
- Trois corrections essayées sur le test rapide n'y changent rien : demander des mauvaises réponses « croisées » au générateur, puis écrire « nécessaire pour choisir » dans la définition que lit aussi le vérifieur, enfin faire construire au générateur une grille (les deux faits, puis le rôle de chaque mauvaise réponse) qu'un programme relit (§7.7 : 6 vraiment difficiles sur 28, contre 9 sans grille, et plus cher). Les deux premières sont retirées, la grille reste derrière un réglage éteint.
- **Leurs citations ne prouvent pas toute la réponse dans 16 % des cas** : elles donnent le contexte, pas la phrase décisive, que le vérifieur trouve dans le passage autour. Le défaut touche aussi les moyennes (7 % sur le run mélangé).

**Le run mélangé final** (le produit par défaut, §8) : 100 % livrées, moins de nouveaux essais, 0,0020 € la question (+15 %, signalé sans bloquer), pire temps 97 s, au-dessus des 90 s de N-7 comme les deux références (106 et 120 s).

**Décidé pour les difficiles** (§7.6) : elles sont livrées telles quelles, et le mot « difficile » est dit honnêtement : la bonne réponse cite deux passages distincts, ce qui est imposé ; le vrai raisonnement en plusieurs étapes n'est pas encore atteint (8 %). La question reste ouverte (PRD Q-15). Le rejeu des citations a été fait depuis (réglage éteint, [CITATION_SUPPORT.md](CITATION_SUPPORT.md)), la grille aussi (§7.7) : sans effet. Ce qui reste : faire vérifier chaque case de la grille par le vérifieur, ou un générateur plus fort pour les difficiles, au-dessus de la borne de coût (PRD Q-16).

**Dépense** : 1,91 € pour toute la tâche, sur un plafond de 2,40 € ; puis 0,10 € pour la grille (§7.7).

## 1. Pourquoi redéfinir les niveaux

Les trois niveaux existaient depuis le MVP, mais leurs définitions se chevauchaient :

- **facile** était le « rappel d'un fait explicite d'un seul passage », **moyen** la « compréhension ou application (reformulation, exemple) ». Une question qui reformule un seul fait explicite était les deux à la fois. Le vérifieur et le juge la classaient différemment, et le réglage de novembre a buté dessus (Q-13, [TUNING.md](../../evals/results/TUNING.md)) ;
- **difficile** était « inférence ou synthèse sur plusieurs passages ». Rien ne vérifiait que les passages étaient vraiment distincts : deux passages voisins se recouvrent de 150 caractères, et une question pouvait citer les deux sans rien combiner. Près de la moitié des questions refusées étaient des questions difficiles jugées trop simples, soit 11 à 13 % du coût ([COST_LEVERS.md](COST_LEVERS.md), point 2).

Le but : trois niveaux définis par ce que l'élève doit faire, avec, pour chacun, des marques qu'un programme ou un modèle peut vérifier.

## 2. Les décisions de départ

Prises par délégation le 2026-12-07, avec leur raison :

| Décision | Raison |
|---|---|
| **Questions faciles** : la proposition de [QUALITY_PHASE.md](QUALITY_PHASE.md) §6 est adoptée. « Reconnaissance d'un fait énoncé dans une phrase, deux phrases qui se suivent au plus » ; dans le PRD, « rappel » devient « reconnaissance » et « un seul passage » devient « une phrase d'un passage » ; les seuils du §3 de ce document sont adoptés | Ses deux indicateurs, mesurés le 2026-12-04, ne demandaient pas de la changer |
| Le seuil du vérifieur (#4 des faciles) se lit **sur la bonne réponse seule** (99 %). Ses refus pour mauvaises réponses trop faciles sont suivis à part et ne bloquent pas | C'est la lecture de Belebele, la mesure la plus proche d'une vérité humaine ; les refus sur les mauvaises réponses coûtent un nouvel essai, pas une question fausse |
| La **justesse** se mesure par la référence faite par des modèles ; le juge ne sert qu'au jalon de sortie | Quinze fois moins cher, et la référence a servi à calibrer le juge |
| **Devinabilité** : les questions portent sur le contenu important du document, sans exiger qu'il lui soit propre, et la génération ne teste pas qu'une question se devine (PRD D15) | Un quiz vérifie qu'on a retenu l'essentiel ; les guides de rédaction de QCM demandent d'éviter les détails anecdotiques (Haladyna, Downing et Rodriguez, 2002). Un test sans le document réécrirait les trois quarts des questions des documents réels |
| La devinabilité sur les **faits inventés** reste un seuil indicatif : elle y vient de défauts d'écriture | Aucun savoir n'aide sur un document inventé |
| Le chantier des **mauvaises réponses** reste en pause | Son premier levier n'a rien apporté (QUALITY_PHASE.md §4.6) |
| **Formats F-41** : les réglages par défaut sont confirmés tels quels (diapositive d'images d'un ODP ignorée ; sous-titres coupés en paragraphes d'environ 500 caractères ; champ `chapter` réservé à l'EPUB ; génération groupée en option, éteinte) | Aucune mesure ne demandait de les changer |
| **Trois niveaux par la demande cognitive** (taxonomie de Bloom révisée, niveaux 1 à 3 de Webb), avec des marques vérifiables (MAFIG, 2026). La difficulté ne vient jamais d'une formulation piège, d'une clé ambiguë ou d'un détail obscur | Voir §3 |
| **Après mesure** : la consigne de génération des questions moyennes vise une réponse qu'aucune phrase ne donne, même reformulée ; la définition partagée, que contrôle le vérifieur, reste le texte convenu | La référence rangeait en facile deux questions moyennes sur trois ; une définition partagée aussi stricte faisait refuser au vérifieur la plupart des essais (§6.4, §6.6) |

## 3. Les trois niveaux

### 3.1 Ce que disent les références

- **La taxonomie de Bloom révisée** (Anderson et Krathwohl, 2001 ; Krathwohl, 2002) range les objectifs par processus : se souvenir (reconnaître, rappeler), comprendre (reformuler, expliquer, comparer, inférer), appliquer, analyser. Elle sert de vocabulaire, pas de mesure : elle ne dit pas comment reconnaître le niveau d'une question donnée.
- **Les niveaux de profondeur de Webb** (Webb, 1997 et 2002) décrivent ce qu'une tâche demande : niveau 1, rappeler ou reconnaître ; niveau 2, une étape de traitement de plus (relier, classer, expliquer une relation) ; niveau 3, un raisonnement sur plusieurs éléments, avec des preuves. Le guide de l'université de Floride (Brophy, module 3e) insiste sur un point qui compte ici : **la complexité cognitive d'une question n'est pas sa difficulté**. La complexité est ce que la question demande ; la difficulté est la part des élèves qui se trompent, et elle dépend aussi de ce qu'ils savent.
- **Les marques vérifiables viennent de la lecture.** Sugawara et al. (2018) montrent qu'une bonne part des questions des jeux de lecture se résolvent avec la seule phrase du texte la plus proche de la question : ce sont les questions faciles. Hwang, Kim et Lee (2025) décrivent la complexité d'une question de lecture sur deux axes mesurables : l'étendue des preuves (une phrase, plusieurs phrases) et le degré de transformation (reprise des mots, reformulation, inférence). MAFIG (Hwang et al., ACL 2026) contraint la génération par de tels traits et vérifie chacun par un évaluateur dédié.
- **La difficulté contrôlée** : Gao et al. (2019) définissent une question facile comme une question qu'un lecteur automatique résout, et une difficile comme une question où il échoue ; Tomikawa et Uto (2025) entraînent un générateur à viser un niveau. Les jeux RACE (Lai et al., 2017) opposent questions de repérage et questions de raisonnement.
- **Estimer la difficulté réelle.** Demander à un modèle « cette question est-elle difficile ? » marche mal ; simuler des élèves qui répondent marche mieux (Acquaye et al., 2026). D'où l'indicateur d'ordre du §5.3 : un petit modèle qui répond, plutôt qu'un modèle qui note.

### 3.2 Les définitions

Le texte exact est dans `DIFFICULTY_DEFINITIONS` (`src/quiztonic/generation/generator.py`), seule source pour le générateur, le vérifieur et le juge. En français :

| Niveau | Ce que l'élève fait | Marques |
|---|---|---|
| **Facile** (Webb 1) | Il **reconnaît un fait** énoncé dans une phrase (deux qui se suivent au plus). L'énoncé demande ce fait directement ; la bonne réponse peut reprendre les mots de la phrase ; les mauvaises réponses sont du même type, prises dans le document | Ancrage : la bonne réponse reprend l'essentiel des mots d'une phrase citée ; un seul passage cité |
| **Moyen** (Webb 2) | Il **comprend un passage**, au lieu de repérer ses mots, par au moins un de : (a) le fait dit autrement, au plus 4 mots consécutifs repris (noms et termes techniques à part) ; (b) une relation que le passage explique : cause, conséquence, but, comparaison, ordre ; (c) un exemple nouveau, ou l'application d'une règle ou d'une définition ; (d) le lien entre deux phrases ou plus du passage | Un seul passage établit la réponse (un second ne peut être que son voisin qui le chevauche) ; part des questions reformulées ; le niveau donné par la référence n'est pas « facile » |
| **Difficile** (Webb 3) | Il **combine au moins deux faits** situés dans au moins deux passages distincts : une chaîne de faits, une conclusion qu'aucune phrase n'énonce, ou une distinction fine entre notions proches. Une conclusion tirée d'un seul passage est moyenne. La bonne réponse ne reprend jamais une seule phrase ; les mauvaises réponses sont des conclusions presque justes | Au moins deux passages cités qui ne se chevauchent pas, chacun nécessaire ; indicateur de nécessité : un petit modèle avec un seul passage échoue plus souvent qu'avec tous ; ancrage faible |

Pour le niveau moyen, cette définition est le plancher que contrôle le vérifieur ; la consigne du générateur vise plus haut, une réponse qu'aucune phrase ne donne toute faite (§6.6).

Deux règles de rédaction tiennent pour les trois : aucune définition ne nomme un autre niveau (le vérifieur ne voit que celle du niveau visé, DESIGN C-12), et la difficulté vient du raisonnement, jamais d'une formulation piège.

## 4. Les contrôles

### 4.1 Gratuits, pendant la génération

- **Une question difficile doit citer, à l'appui de sa bonne réponse, au moins deux passages qui ne se chevauchent pas** (`hard_one_passage`). Sinon elle est refusée avant le vérifieur, et le générateur reçoit un message qui lui dit quoi faire : combiner un fait d'un passage lié, ou d'un passage principal qui n'est pas son voisin, et citer les deux.
- **Les passages liés offerts aux questions difficiles excluent les voisins de la zone** qui la chevauchent, sinon le générateur recevait souvent comme « autre passage » le bord de sa propre zone.
- **Document trop court** : quand la zone ciblée n'a pas deux passages distincts, les questions difficiles demandées deviennent moyennes, avec l'avertissement `hard_as_medium`. Une question difficile y serait impossible ; mieux vaut le dire que d'échouer.

### 4.2 Gratuits, dans le rapport de chaque run

- **Passages derrière la bonne réponse**, par niveau : un seul passage, ou deux distincts ou plus.
- **Questions reformulées**, par niveau : l'énoncé et la bonne réponse ne copient pas plus de 4 mots consécutifs des extraits cités, noms propres et nombres à part. Les termes techniques en minuscules comptent comme des mots copiés : l'indicateur est un peu plus sévère que la définition.
- **Ancrage** (depuis le 2026-12-04) : la bonne réponse reprend au moins la moitié des mots porteurs d'une citation.

La reformulation reste un indicateur, pas un contrôle : elle n'est qu'une des quatre voies d'une question moyenne, et une question qui explique une cause peut légitimement reprendre les mots du texte. En faire un pré-contrôle refuserait de bonnes questions (§6).

### 4.3 Par le vérifieur

Le critère (d) du vérifieur juge le niveau avec la nouvelle définition. Il ne voit pas les frontières des passages : il juge le raisonnement, le pré-contrôle juge la structure.

### 4.4 À la demande, quelques centimes

- **Indicateur d'ordre** (`answer-check --condition retrieved_passage`) : voir §5.3.
- **Indicateur de nécessité** (`--condition single_passage --condition cited_passages`) : pour chaque question difficile, un petit modèle répond avec tous les passages cités, puis avec chacun seul. Une question dont chaque passage est nécessaire se résout avec tous et avec aucun seul.

## 5. Les seuils

### 5.1 Questions moyennes à réponse unique (`medium-single`, jeu d'entraînement)

| # | Seuil | Valeur | Bloquant |
|---|---|---|---|
| 1 | Questions livrées | ≥ 98 % | oui |
| 2 | Bonne réponse fausse (référence) | ≤ 3 % | oui |
| 3 | Citation qui ne prouve pas la réponse (référence) | ≤ 3 % | oui |
| 4 | Niveau confirmé par la référence (moyen ou plus) | ≥ 50 %, objectif 80 % (85 % avant mesure, §6.6) | oui pour le plancher |
| 5 | Coût par question livrée | ≤ 0,0018 € | oui |
| 6 | Pire temps (p95 par document) | ≤ 90 s | oui |
| 7 | Refus au premier essai | ≤ 20 % | non |
| 8 | Devinable sans le document, faits inventés | ≤ 40 % | indicatif |

### 5.2 Questions difficiles à réponse unique (`hard-single`)

Les mêmes, sauf : livrées ≥ 95 %, niveau confirmé ≥ 80 %, coût ≤ 0,0035 €, refus au premier essai ≤ 30 % (non bloquant), et pire temps ≤ 120 s, le délai par document (décidé le 2026-12-07 : une question difficile lit plus de texte ; le profil mélangé garde les 90 s de N-7). Une question difficile demande plus de travail au générateur et au vérifieur : elle coûte plus, et plus de premiers essais échouent.

### 5.3 L'indicateur d'ordre

Si les niveaux mesurent bien une demande croissante, un élève pressé doit réussir moins souvent du facile au moyen, puis au difficile. On le simule par un **lecteur pressé** : un petit modèle reçoit la question et le **seul passage du document le plus proche de l'énoncé**, trouvé par les embeddings du produit, comme un élève qui cherche le mot-clé et lit le paragraphe autour.

Pourquoi ce lecteur :

- c'est la stratégie de lecture rapide qu'étudie QuALITY (Pang et al., 2022), où des lecteurs pressés réussissent les questions de repérage et ratent celles qui demandent tout le texte ;
- c'est la définition de la difficulté de Gao et al. (2019) : facile si un lecteur automatique la résout ;
- il répond au lieu de noter, ce que recommandent Acquaye et al. (2026) ;
- il coûte moins de 0,0002 € la question, quand un élève qui lit tout le document coûterait cent fois plus et réussirait presque tout.

**Le modèle retenu est faible : Llama 3.1 8B**, sans raisonnement. Le premier essai, avec le modèle du vérifieur (gpt-oss-120b), résolvait presque tout à tous les niveaux (§6.5) : un lecteur trop fort ne sépare rien.

**La mesure retenue** : parmi les questions à réponse unique que ce lecteur **ne devine pas** avec les seules options, la part qu'il résout avec le passage le plus proche. Les questions qui demandent « pourquoi » se devinent souvent par le bon sens, et la culture générale masquerait la lecture : c'est la distinction du guide de Floride entre complexité et difficulté.

Le résultat se lit par niveau, sans seuil : c'est une vérification de cohérence, pas une note.

## 6. Mesures : les questions moyennes

### 6.1 Ce qui a été lancé

Dans l'ordre, du moins cher au plus cher. Dépense réelle, juge éteint, sans trace :

| Mesure | Ce qu'elle dit | Dépense |
|---|---|---|
| Chiffres gratuits sur les runs enregistrés ([`scripts/difficulty_levels.py`](scripts/difficulty_levels.py) `stored`) | Ce que les nouveaux contrôles auraient changé aux runs mélangés du 2026-12-04 | 0 € |
| Rejeu du vérifieur avec les nouvelles définitions, sur les 224 questions du run mélangé de référence | Ce qu'il refuse maintenant pour le niveau, avant de payer un run | 0,13 $ (0,11 €) |
| Test rapide `medium-single` (3 documents, 28 questions) | La plomberie | 0,05 $ (0,05 €) |
| Run d'entraînement `medium-single` (16 documents, 182 questions) | Les seuils du §5.1 | 0,32 $ (0,28 €) ; 13 % des appels rejoués depuis le cache (le test rapide) |
| Tests de réponse : devinabilité (gpt-oss-120b, options seules) et lecteur pressé (gpt-oss-120b, puis Llama 3.1 8B) sur les runs facile, mélangé et moyen | Seuil #8 et indicateur d'ordre (§6.5) | 0,20 $ (0,17 €) |
| Référence faite par des modèles sur les 182 questions moyennes (§6.4) | Seuils #2, #3 et #4 | 0 € (hors crédits OpenRouter) |
| Test rapide `hard-single`, configuration `44748ea0` (§7) | La plomberie des questions difficiles | 0,09 $ (0,07 €) |
| Test rapide `medium-single`, définition stricte (`ec54b189`, §6.6) | Première correction du niveau | 0,10 $ (0,09 €) |
| Test rapide `medium-single`, consigne resserrée du générateur (`47c6db2c`, §6.6), et sa référence | Seconde correction du niveau | 0,06 $ (0,05 €) |
| **Total** | | **0,95 $ (0,82 €)** |

### 6.2 Avant le run : ce que disaient les runs enregistrés

- **Questions difficiles** : dans les trois runs mélangés du 2026-12-04, 69 à 82 % des questions difficiles livrées appuient leur bonne réponse sur deux passages distincts. Le nouveau contrôle aurait donc refusé 18 à 31 % des questions difficiles livrées ce jour-là : un coût de nouveaux essais à surveiller en PR 2, mais c'est exactement ce que la définition exclut.
- **Questions moyennes** : 51 à 61 % étaient reformulées (au plus 4 mots copiés). En pré-contrôle, la reformulation aurait refusé 4 questions moyennes sur 10, dont beaucoup expliquent une cause ou appliquent une règle avec les mots du texte. Elle reste un indicateur.
- **Le vérifieur rejoué avec les nouvelles définitions** refuse pour le niveau 10 des 88 questions moyennes livrées ce jour-là. Huit de ces dix copient plus de 4 mots du texte, alors qu'il ne refuse que 2 des 46 questions reformulées : il applique la nouvelle frontière entre facile et moyen. Il refuse aussi 12 des 40 questions difficiles livrées, sans lien net avec le nombre de passages (il ne voit pas leurs frontières) : d'où le contrôle gratuit du §4.1. Ses autres refus en plus portent surtout sur une mauvaise réponse qu'il ne sait pas trancher, un cas que le contrôle à l'aveugle rattrape dans le produit, sans rapport avec les définitions.

### 6.3 Les seuils

Run `2026-12-07_dev-medium-single_44748ea0_nojudge` (configuration `44748ea0`, première consigne). Intervalles de Wilson à 95 %, qui comptent les questions comme indépendantes : un peu optimistes (QUALITY_PHASE.md §3.2).

| # | Seuil | Mesure | Intervalle | Verdict |
|---|---|---|---|---|
| 1 | Questions livrées ≥ 98 % | **100 %** (182 sur 182) | 97,9 à 100 % | passe |
| 2 | Bonne réponse fausse ≤ 3 % (référence) | **1,1 %** (2 sur 182) | 0,3 à 3,9 % | passe |
| 3 | Citation qui ne prouve pas la réponse ≤ 3 % (référence) | **3,9 %** (7 sur 180) | 1,9 à 7,8 % | **à confirmer** |
| 4 | Niveau confirmé par la référence ≥ 85 % (plancher de 50 % depuis, §6.6) | **32 %** (59 sur 182) | 26 à 40 % | **échoue** |
| 5 | Coût par question livrée ≤ 0,0018 € | **0,00178 €** (0,0021 $) | un run | passe, au seuil |
| 6 | Pire temps (p95 par document) ≤ 90 s | **91 s** | environ ±20 s d'un run à l'autre | **à confirmer** |
| 7 | Refus au premier essai ≤ 20 % (non bloquant) | **18,1 %** | | passe |
| 8 | Devinable sans le document, faits inventés ≤ 40 % (indicatif) | **65 %** (13 sur 20) | 43 à 82 % | au-dessus (faciles : 50 %) |

- **Les deux bonnes réponses fausses** : une attribution ambiguë (deux options défendables) et une question dont aucune option n'est vraie.
- **Les sept citations insuffisantes** sont propres aux questions moyennes : la bonne réponse réunit deux éléments et la citation n'en couvre qu'un (moitié d'une option double, interprétation d'une observation), une formule coupée par la lecture du PDF, et trois questions sur un plan de cours (une liste de titres que la citation ne relie pas). La consigne resserrée demande de citer chaque phrase dont la réponse a besoin (§6.6).
- **Le pire temps** est à une seconde du seuil, dans le bruit d'un run à l'autre ; un second run n'a pas été payé, le budget allant à la correction du niveau.
- **La devinabilité des faits inventés** (65 %) est au-dessus du seuil indicatif, comme celle des faciles (50 %) : une question qui demande « pourquoi » se devine plus souvent par le bon sens. Ce seuil reste indicatif (§2).

Comparaison avec les questions moyennes des deux runs mélangés de référence (même jeu, même cœur, anciennes définitions ; le profil diffère, donc `quality compare` ne s'applique pas) :

| | Run `medium-single` | Moyennes du run mélangé `-3` | Moyennes du run mélangé `-2` |
|---|---|---|---|
| Refus au premier essai | 18,1 % | 18,0 % | 21,3 % |
| Reformulées (au plus 4 mots copiés) | 78 % | 57 % | 61 % |
| Ancrées (la moitié des mots de la bonne réponse dans une citation) | 53 % | 68 % (mesure du §4.8 de QUALITY_PHASE) | — |
| Bonne réponse sur un seul passage | 97 % | 91 % | 93 % |

Les nouvelles définitions déplacent les questions moyennes là où on les attendait : plus de reformulation, moins de reprise du texte, un seul passage, sans plus de refus au premier essai.

### 6.4 La référence faite par des modèles

Le protocole des faciles ([QUALITY_PHASE.md](QUALITY_PHASE.md) §4.3), avec une étiquette de plus : le niveau que la question demande vraiment ([INSTRUCTIONS.md](../../evals/results/bench-v1/components/levels-reference/INSTRUCTIONS.md)). Deux passes à l'aveugle de Claude Opus 5.5 au raisonnement poussé, sur des lots découpés autrement (6 puis 5), puis un arbitrage de Claude au raisonnement maximal sur les 36 questions dont le verdict ou le niveau diffère. L'annotateur choisit **le niveau le plus bas dont la définition convient entièrement**, et le plus bas quand il hésite. Fichiers et biais : [`levels-reference/`](../../evals/results/bench-v1/components/levels-reference/README.md).

**Ce qu'elle dit des 182 questions moyennes :**

| Niveau selon la référence | Questions | Part |
|---|---|---|
| facile | 122 | 67 % |
| moyen | 59 | 32 % |
| difficile | 1 | 1 % |

- Les deux passes s'accordent sur le niveau de 147 questions sur 182 (81 %) ; 34 des 35 désaccords opposaient facile et moyen, et l'arbitrage en a tranché 31 pour facile.
- **Ce que la référence range en facile** : la question demande un fait ou une cause qu'une phrase énonce (« parce que », « c'est pourquoi », une définition), et la bonne réponse partage avec cette phrase ses mots distinctifs, même légèrement reformulée ou habillée d'un cas. 93 de ces 122 questions passent pourtant l'indicateur « reformulée » du rapport (au plus 4 mots copiés à la suite) : un seul mot distinctif suffit à repérer la phrase.
- **Ce qu'elle confirme comme moyen** : un lien entre plusieurs phrases du passage (36 fois), le fait vraiment dit autrement (29), une relation que le passage explique sans la donner toute faite (25), une règle appliquée à un cas nouveau (16).

La définition partagée laissait passer ces questions : un fait « dit autrement » ou une relation « que le passage explique » est moyen pour le vérifieur, alors qu'un lecteur le reconnaît dans une phrase. C'est la mesure qui contredit la décision de départ sur ce point (§2) ; les deux corrections essayées sont au §6.6.

### 6.5 L'indicateur d'ordre

**Premier essai, avec gpt-oss-120b : il sature.** Avec le passage le plus proche de l'énoncé, il trouve la bonne réponse de 94 % des questions faciles à réponse unique, 98 % des moyennes et 96 % des difficiles (run mélangé de référence). Un modèle de raisonnement qui connaît le monde résout presque tout, quel que soit le niveau : il ne sépare rien.

**Second essai, avec un « élève » plus faible, Llama 3.1 8B**, un petit modèle sans raisonnement, qui sait moins de choses. Brut, il ne sépare pas non plus les niveaux, parce qu'il devine sans lire beaucoup de questions moyennes et difficiles : 83 % des moyennes et 84 % des difficiles du run mélangé, contre 69 % des faciles. Une question qui demande « pourquoi » se devine souvent par le bon sens, une question qui demande une date tirée du texte, non. C'est la distinction du guide de Floride : la complexité d'une question n'est pas sa difficulté.

**L'indicateur retenu** : parmi les questions que l'élève faible **ne devine pas** sans le document, la part qu'il résout avec le passage le plus proche. On retire ainsi ce que la culture générale résout, et il reste la lecture. Questions à réponse unique :

| Run | Niveau | Pas devinées | Résolues avec le passage |
|---|---|---|---|
| Mélangé `-3` (anciennes définitions) | facile | 11 | 64 % (35 à 85) |
| | moyen | 11 | 45 % (21 à 72) |
| | difficile | 4 | 25 % (5 à 70) |
| `easy-single` `_r1` | facile | 60 | 53 % (41 à 65) |
| `medium-single` (nouvelles définitions) | moyen | 38 | 47 % (32 à 63) |
| `hard-single` (`47c6db2c`, §7.4) | difficile | 53 | 25 % (15 à 38) |

Le sens est le bon. Entre facile et moyen, l'écart reste dans le bruit : il faudrait environ trois fois plus de questions non devinées pour les séparer ; les difficiles se séparent des faciles (§7.4). L'indicateur coûte environ 0,04 € par run (deux appels par question).

### 6.6 Corriger le niveau moyen : deux essais

Sur le jeu rapide (3 documents, 28 questions, mêmes créneaux), comparés aux 28 questions de la première consigne sur ces documents (le run d'entraînement a rejoué celles du test rapide, 27 identiques sur 28) :

| | Première consigne (`44748ea0`) | Essai 1 : définition stricte (`ec54b189`) | Essai 2 : consigne resserrée du générateur (`47c6db2c`) |
|---|---|---|---|
| Ce qui change | — | La définition partagée : aucune phrase ne doit donner la réponse, même reformulée | La définition partagée revient au texte convenu ; seule la consigne du générateur vise plus haut |
| Questions livrées | 28 sur 28 | **23 sur 28** | 28 sur 28 |
| Refus au premier essai | 10,7 % | **57,1 %** | 7,1 % |
| Coût par question livrée | 0,0016 € | **0,0039 €** | 0,0018 € (0,00185 €) |
| Pire temps (p95) | 79 s | **119 s** | 80 s |
| Bonne réponse fausse, citation insuffisante (référence) | 0, 0 | non mesuré | 0, 0 |
| **Moyennes confirmées (référence)** | **29 %** (8 sur 28) | non mesuré | **57 %** (16 sur 28 ; 39 à 74 %) |

**Essai 1, la définition stricte, abandonné.** Le vérifieur, qui lit la même définition, a refusé 25 essais pour le niveau, avec le motif attendu : « une phrase énonce la réponse », y compris quand la question habille la phrase d'un cas, ce que la référence range aussi en facile. Le vérifieur suit donc la frontière ; c'est le générateur qui ne sait pas, sur des textes courts et explicites, écrire assez de questions dont aucune phrase ne donne la réponse. Après trois essais, 9 créneaux sur 32 (dont 4 remplacements) ont échoué : 5 questions manquent, et le coût est multiplié par 2,5.

**Essai 2, la consigne du générateur seule, gardé.** La définition, que contrôle le vérifieur, est le plancher convenu au départ. La consigne de génération (`generation.md`, `generation_batch.md`) vise plus haut :

- viser une réponse qu'aucune phrase ne donne, même reformulée ;
- de préférence, dans cet ordre : un cas ou un exemple qui diffère de ce que décrit le passage (autres personnes, lieu, nombres ou objets) ; ce que plusieurs phrases distinctes établissent ensemble ; une relation qui découle du passage sans qu'une phrase l'énonce ;
- ne jamais redemander une cause, une conséquence ou un fait qu'une phrase donne déjà (« parce que », « c'est pourquoi », « afin de », une définition), même reformulé ;
- citer chaque phrase dont la réponse a besoin.

Livraison, temps et refus restent ceux de la première consigne, et la part de moyennes confirmées double. Le gain (28 points sur les mêmes créneaux) dépasse ce qu'un test rapide détecte (environ 15 points), mais l'intervalle reste large : le run mélangé de la deuxième PR le mesurera sur davantage de questions. Le coût monte un peu (0,00185 € contre 0,00164 € sur le même test), sans doute par des citations plus nombreuses : à surveiller face au seuil de 0,0018 €.

**Ce qui reste facile avec l'essai 2** (12 questions sur 28) : une cause, un but ou une conséquence qu'une phrase donne, redemandés malgré la consigne (5) ; un cas qui reprend la situation que le texte décrit déjà (4) ; un enchaînement qu'une seule phrase énonce (1) ; et deux questions sur l'avertissement du document inventé (« ces faits sont imaginaires »), un défaut à part : une question ne devrait pas porter sur la notice d'un document.

**Le run mélangé final le confirme sur le jeu complet** (§8) : 55 % des 89 questions moyennes sont confirmées (45 à 65 %), contre 32 % avec la première consigne. La part qui reste facile a les mêmes causes ; les deux questions sur l'avertissement du document inventé ont désormais une règle de génération à part (règle 12 : ne jamais interroger sur le document lui-même, son genre, ses faits inventés ou réels, son auteur, son titre).

**Décidé le 2026-12-07** (session de coordination, par délégation) : la consigne resserrée reste la configuration par défaut, et le seuil de niveau des moyennes devient

- **un plancher bloquant : au moins 50 %** des questions moyennes livrées confirmées moyennes ou plus par la référence, c'est-à-dire « plus que reconnaître une phrase » pour la moitié au moins ;
- **un objectif de 80 %**, suivi à chaque étape.

**La limite, dite honnêtement** : avec le générateur actuel (Claude Haiku 5.5), la part confirmée plafonne autour de 55 à 57 %. Les deux voies pour aller plus haut coûtent plus que le seuil de coût : faire contrôler l'exigence par le vérifieur (essai 1 : 82 % de questions livrées, coût multiplié par 2,5), ou un générateur plus fort.

**L'essai avec Claude Sonnet 5.5 n'a pas été lancé** (décidé le 2026-12-07 par la session de coordination). Il était prévu sur les mêmes 28 créneaux, avec une règle fixée d'avance : router les moyennes vers lui s'il atteint 80 % de moyennes confirmées et au plus 3 % de bonnes réponses fausses, pour au plus 0,005 € la question. Le calcul, fait sur les tokens (morceaux de mots) que le test rapide de la consigne resserrée a fait lire et écrire au générateur (127 000 en entrée, 59 000 en sortie), aux prix de Sonnet (2 $ et 10 $ le million, vingt fois Haiku) : environ 0,85 $ de génération, soit **0,03 $ (0,027 €) la question** et 0,86 $ (0,74 €) pour le test. C'est plus de cinq fois la borne de 0,005 €, et quinze fois le coût actuel d'une question moyenne (0,00185 €) : quel que soit le niveau atteint, la règle ne pouvait pas mener au routage. **Un générateur par niveau reste une question ouverte** (PRD Q-16), à revoir si un modèle fort moins cher paraît ou si la borne de coût change.

## 7. Mesures : les questions difficiles

### 7.1 Ce qui a été lancé

Dans l'ordre, du moins cher au plus cher. Dépense réelle, juge éteint, sans trace :

| Mesure | Ce qu'elle dit | Dépense |
|---|---|---|
| Test rapide `hard-single`, première consigne (`44748ea0`, déjà compté au §6.1) | La plomberie | 0,09 $ (0,07 €) |
| Run d'entraînement `hard-single` (16 documents, 182 questions, configuration `47c6db2c`) | Les seuils du §5.2 | 0,65 $ (0,56 €) |
| Test de réponse de Llama 3.1 8B sur ce run : options seules, chaque passage cité seul, tous les passages cités ensemble, passage le plus proche | Indicateurs de nécessité et d'ordre (§7.4) | 0,14 $ (0,12 €) |
| Référence faite par des modèles sur les 179 questions livrées, puis relecture stricte de celles que les deux passes classent difficiles (§7.3) | Seuils #2, #3 et #4 | 0 € (hors crédits OpenRouter) |
| Run mélangé final (§8) et référence de ses 89 questions moyennes | Le produit par défaut face à la référence du 2026-12-04 | 0,30 $ (0,26 €) ; 25 % des appels rejoués depuis le cache |
| Test rapide `hard-single` avec une consigne croisée (`cd2a34ce`, §7.5) et sa référence | Une correction du niveau difficile | 0,08 $ (0,07 €) |
| Test rapide `hard-single` avec « nécessaire pour choisir » dans la définition partagée (`67c733bb`, §7.5) et sa référence | Une seconde correction, autorisée par la session de coordination (un seul test rapide, moins de 0,15 €) | 0,09 $ (0,08 €) |
| **Total de la deuxième partie** | | **1,26 $ (1,09 €)** |

**Total de la tâche : 2,22 $ (1,91 €)**, sur un plafond de 2,40 € (porté de 2,00 à 2,40 € par la session de coordination le 2026-12-07).

### 7.2 Les seuils

Run `2026-12-07_dev-hard-single_47c6db2c_nojudge`. Intervalles de Wilson à 95 %, un peu optimistes (§6.3).

| # | Seuil | Mesure | Intervalle | Verdict |
|---|---|---|---|---|
| 1 | Questions livrées ≥ 95 % | **98,4 %** (179 sur 182) | 95,3 à 99,4 % | passe |
| 2 | Bonne réponse fausse ≤ 3 % (référence) | **2,8 %** (5 sur 179) | 1,2 à 6,4 % | passe, au seuil |
| 3 | Citation qui ne prouve pas la réponse ≤ 3 % (référence) | **16 %** (28 sur 174) | 11 à 22 % | **échoue** |
| 4 | Niveau confirmé difficile par la référence ≥ 80 % | **8 %** (14 sur 179) | 5 à 13 % | **échoue** |
| 5 | Coût par question livrée ≤ 0,0035 € | **0,0031 €** (0,0037 $) | un run | passe |
| 6 | Pire temps (p95 par document) ≤ 120 s | **102 s** | environ ±20 s d'un run à l'autre | passe |
| 7 | Refus au premier essai ≤ 30 % (non bloquant) | **32 %** | moyenne par document | au-dessus, non bloquant |
| 8 | Devinable sans le document, faits inventés ≤ 40 % (indicatif) | **30 %** (6 sur 20, Llama 3.1 8B) | 15 à 52 % | passe |

- **Les cinq bonnes réponses fausses** : trois où le document ne donne pas la réponse attendue (le texte dit que le roi est jugé pour trahison, jamais en quoi elle consiste), deux dans la biographie de Maspero, où la bonne réponse prête un rôle ou une date à la mauvaise personne ou à la mauvaise période.
- **Les citations insuffisantes** sont le défaut nouveau : les deux passes s'accordent sur 24 des 28. La citation reprend le contexte ou un fragment, pas la phrase qui décide de la réponse. Par exemple, une question demande quoi faire quand les données recueillies diffèrent de celles attendues : la citation rappelle que l'enquête recueille des données et qu'il faut rester attentif aux écarts, mais pas la phrase qui dit d'ajuster la méthode et de contrôler la qualité des données. Le vérifieur lit le passage entier autour de la citation (1 200 caractères), où la preuve se trouve : il accepte. L'élève, lui, ne voit que la citation. Le défaut existe aussi chez les moyennes (4 % puis 7 %, §6.3 et §8) ; il est plus fréquent chez les difficiles, qui ont besoin de plus de faits. 8 des 28 viennent d'un même livre anglais (Ball).
- **Le pire temps** passe le seuil de 120 s ; il dépasserait les 90 s de N-7, qui s'appliquent au profil mélangé (§8).
- **La devinabilité des faits inventés** est mesurée avec Llama 3.1 8B, plus faible que le modèle du vérifieur qui servait aux moyennes (sur les moyennes, Llama en devine 55 %, gpt-oss-120b 65 %) : c'est une borne basse.

### 7.3 La référence faite par des modèles

Le protocole des moyennes (§6.4) sur les 179 questions livrées : deux passes à l'aveugle de Claude Opus 5.5 au raisonnement poussé, sur des lots découpés autrement (6 puis 5), puis un arbitrage au raisonnement maximal des 39 questions dont le verdict ou le niveau diffère (avis A et B dans un ordre tiré au hasard, graine 20261209). Une étape s'ajoute : la relecture stricte.

**Les deux passes lisent « difficile » de deux façons.** Elles s'accordent sur le niveau de 140 questions sur 179 (78 %) : 38 difficiles, 79 moyennes, 23 faciles. 28 des 39 désaccords opposent difficile et moyen. Les justifications montrent pourquoi :

- certains lots jugent le niveau d'après ce qu'il faut pour **prouver** la bonne réponse telle qu'elle est écrite : elle réunit deux faits de deux endroits, donc difficile ;
- les autres d'après ce qu'il faut pour **la choisir** parmi les quatre options : si un seul endroit du texte, ou l'énoncé lui-même, écarte déjà toutes les mauvaises réponses, l'élève n'a rien à combiner, donc moyen.

La consigne demande le niveau le plus bas qui convient entièrement : c'est la seconde lecture qui s'en déduit. C'est aussi le raccourci que décrivent Min et al. (2019) et Jiang et Bansal (2019) : une question qui combine deux faits se résout souvent avec un seul, quand les mauvaises réponses ne l'empêchent pas.

**L'arbitrage** rend cette lecture explicite (« nécessaire pour choisir ») : aucune des 39 questions disputées n'est difficile.

**La relecture stricte.** Les 38 questions que les deux passes classent difficiles ont été relues une par une par le même arbitre, au raisonnement maximal, avec la même lecture explicite (graine 20261212) : 14 restent difficiles, 24 deviennent moyennes. Les deux passes n'étaient pas fausses : elles appliquaient la lecture « prouver ».

**La référence** : 14 difficiles sur 179 (8 %), 129 moyennes, 36 faciles. Ce qui reste difficile pour de bon, ce sont des grilles « deux faits, deux mauvaises réponses chacun » : chaque mauvaise réponse est juste sur un fait et fausse sur l'autre, et il faut lire les deux endroits pour l'écarter. Les fichiers sont dans [`levels-reference/hard/`](../../evals/results/bench-v1/components/levels-reference/README.md), avec la relecture stricte (`labels-strict-check.json`).

### 7.4 Nécessité et ordre : le petit modèle

**L'indicateur de nécessité.** Pour chaque question difficile qui cite au moins deux passages distincts (177), Llama 3.1 8B répond trois fois de suite : avec chaque passage cité seul, puis avec tous ensemble. Une question où chaque passage est nécessaire se résout avec tous et avec aucun seul.

| | Toutes les questions | Celles qu'il ne devine pas sans le document (52) |
|---|---|---|
| Résolues avec tous les passages cités | 79 % | 42 % |
| Résolues avec un seul passage (par appel) | 73 % | 28 % |
| Chaque passage nécessaire | 6 sur 136 | 4 sur 52 |

Le sens est le bon (un passage seul aide moins que tous), mais l'indicateur mesure peu : le petit modèle échoue souvent même avec tous les passages, et il devine sans lire 69 % des questions difficiles. La référence (§7.3) reste le contrôle du niveau ; cet indicateur reste à la demande.

**L'indicateur d'ordre** (§5.3), parmi les questions que le petit modèle ne devine pas :

| Run | Niveau | Pas devinées | Résolues avec le passage le plus proche |
|---|---|---|---|
| `easy-single` `_r1` | facile | 60 | 53 % (41 à 65) |
| `medium-single` (`44748ea0`) | moyen | 38 | 47 % (32 à 63) |
| `hard-single` (`47c6db2c`) | difficile | 53 | **25 %** (15 à 38) |

Les questions difficiles se séparent nettement des faciles : un lecteur qui ne lit que le paragraphe trouvé par le mot-clé en résout deux fois moins. Entre facile et moyen, l'écart reste dans le bruit.

### 7.5 Corriger le niveau difficile : deux essais

Les difficiles écartées par la référence ne sont pas mal construites : leur bonne réponse réunit bien deux faits de deux endroits du document, mais **un seul de ces endroits suffit à écarter toutes les mauvaises réponses**. C'est le raccourci que décrivent Min et al. (2019) et Jiang et Bansal (2019) pour les questions « à plusieurs sauts » : une question qui combine deux faits se résout souvent avec un seul quand les mauvaises réponses ne l'empêchent pas.

**L'essai** (configuration `cd2a34ce`, test rapide `2026-12-07_smoke-hard-single_cd2a34ce_nojudge`, 0,07 €) : la consigne de génération des difficiles demande que chaque passage soit nécessaire pour **choisir**, pas seulement pour confirmer ; des mauvaises réponses « croisées » (une juste sur le premier fait et fausse sur le second, une autre l'inverse) ; aucun des deux faits dans l'énoncé. Comparé aux 28 questions du run d'entraînement sur les mêmes trois documents, avec la même référence (deux passes, arbitrage, relecture stricte par le même arbitre, les deux séries mêlées document par document) :

| Mêmes 3 documents, 28 questions | Consigne du run d'entraînement (`47c6db2c`) | Consigne croisée (`cd2a34ce`) |
|---|---|---|
| Refus au premier essai | 36 % (10 sur 28) | **7 %** (2 sur 28) |
| Coût par question livrée | 0,0031 € | **0,0024 €** |
| Temps par document (le plus long) | 67 s | 60 s |
| Difficiles selon les deux passes, avant relecture stricte | 11 | 21 |
| **Difficiles confirmées, lecture stricte** | **5** | **5** |
| Bonne réponse fausse | 1 | 2 |
| Citation qui ne prouve pas toute la réponse | 4 | 3 |

Le générateur écrit des questions qui **ont l'air** plus difficiles (les deux passes en classent deux fois plus difficiles), et le vérifieur les accepte plus souvent du premier coup ; mais un seul endroit suffit toujours à choisir dans les mêmes proportions. **La consigne n'atteint pas son but : elle est retirée**, et le run reste dans l'historique comme résultat négatif. Ce qui reste difficile pour de bon, dans les deux séries, ce sont des grilles « deux faits, deux mauvaises réponses chacun » (un seuil de salinité et une règle d'interdiction, par exemple) : le générateur sait en écrire, mais pas sur commande.

**Avant le second essai, une vérification gratuite.** Les questions écartées par la relecture stricte s'expliquent de trois façons, d'après les justifications de l'arbitre : les deux endroits se suivent et se lisent comme un seul (« dans la même section ») ; l'énoncé donne lui-même l'un des deux faits ; ou un seul paragraphe écarte toutes les mauvaises réponses, le second fait étant vrai mais inutile pour choisir. Les deux premières causes auraient pu se contrôler sans coût. Mais ni la distance entre les citations (600, 1 200 ou 2 000 caractères) ni le fait de citer deux sections différentes ne séparent les questions vraiment difficiles des autres : la cause tient au sens des options, pas à la place des citations.

**Le second essai** (configuration `67c733bb`, test rapide `2026-12-07_smoke-hard-single_67c733bb_nojudge`, 0,08 €) vise donc la cause elle-même : la définition partagée du niveau difficile, que lisent le générateur et le vérifieur, précise que chaque passage est nécessaire **pour choisir** la bonne réponse (« avec l'énoncé et un seul de ces passages, au moins une mauvaise réponse ne peut pas être écartée »). Le vérifieur jugeait jusque-là le niveau d'après le raisonnement qui établit la bonne réponse. Règle fixée avant le run : garder ce changement seulement si au moins la moitié des questions livrées sont vraiment difficiles, avec au moins 26 questions sur 28 et au plus 0,0035 € la question.

Pour comparer à protocole égal, les 28 nouvelles questions et les 28 du run d'entraînement sur les mêmes documents ont été mêlées document par document, sous des numéros neutres, et étiquetées en une seule lecture stricte par trois annotateurs Claude au raisonnement maximal, un par document ([`levels-reference/hard-smoke-pick/`](../../evals/results/bench-v1/components/levels-reference/README.md)) :

| Mêmes 3 documents, 28 questions, même lecture à l'aveugle | Définition actuelle (`47c6db2c`) | « Nécessaire pour choisir » (`67c733bb`) |
|---|---|---|
| Questions livrées | 28 sur 28 | 28 sur 28 |
| Refus au premier essai | 36 % | 37 % |
| Coût par question livrée | 0,0031 € | 0,0029 € |
| Temps par document (le plus long) | 67 s | 92 s |
| **Vraiment difficiles** | **5** (18 %) | **6** (21 %) |
| Moyennes, faciles | 18, 5 | 18, 4 |
| Bonne réponse fausse | 1 | 0 |
| Citation qui ne prouve pas toute la réponse | 5 | 1 |

La lecture des anciennes questions retrouve les 5 difficiles de la référence complète : la lecture unique est fidèle au protocole long. **Le changement ne déplace pas le niveau** (une question de plus, dans le bruit) : le vérifieur refuse 7 essais pour le niveau, autant qu'avant, et les questions qu'il accepte ensuite restent moyennes. **Il est retiré** ; le run reste dans l'historique comme second résultat négatif. Les citations plus complètes (1 sur 28 contre 5) sont un signal à suivre, pas une preuve sur si peu de questions.

### 7.6 Ce qui est décidé, ce qui reste ouvert

**Le bilan.** Les questions difficiles passent la livraison, la justesse, le coût et le temps. Elles échouent à deux seuils bloquants : le niveau (8 % pour 80 %) et les citations (16 % pour 3 %). Deux corrections ont été essayées, l'une côté générateur, l'autre côté définition partagée et vérifieur : aucune ne déplace le niveau (§7.5).

**Décidé le 2026-12-07** (session de coordination) : les questions difficiles sont livrées telles quelles, et dites honnêtement. **« Difficile » veut dire aujourd'hui : la bonne réponse cite deux passages distincts du document, ce qu'un contrôle gratuit impose ; le vrai raisonnement en plusieurs étapes n'est pas encore atteint (8 % des questions difficiles selon la référence).** Dans neuf cas sur dix, un seul endroit du document suffit à écarter les mauvaises réponses : la question est une bonne question moyenne, rarement une facile. La question reste ouverte dans le PRD (Q-15).

**Ce qu'on sait des voies pour aller plus loin :**

| Voie | Ce qu'on en sait | Coût |
|---|---|---|
| Demander au générateur des mauvaises réponses « croisées » | Essayé (§7.5) : les questions ont l'air plus difficiles, elles ne le sont pas plus (5 sur 28 dans les deux cas) | retiré |
| Écrire « nécessaire pour choisir » dans la définition que lisent le générateur et le vérifieur | Essayé (§7.5) : 6 sur 28 contre 5 ; le vérifieur ne refuse pas plus d'essais, et ne voit donc pas mieux la différence que le générateur | retiré |
| Un générateur plus fort pour les difficiles | Non mesuré. Claude Sonnet 5.5 coûte vingt fois Haiku par token : environ 0,05 € la question d'après les tokens de ce run, pour un seuil de 0,0035 € (PRD Q-16) | hors seuil |
| Construire la grille au lieu de la demander : le générateur énonce d'abord les deux faits, puis bâtit les quatre options comme une grille (chaque mauvaise réponse juste sur un fait, fausse sur l'autre) dans une sortie structurée, qu'un programme peut relire | Essayé (§7.7) : 6 vraiment difficiles sur 28, contre 9 pour les anciennes questions dans la même lecture ; le générateur remplit la grille sans la respecter, et coûte 20 % de plus | réglage éteint |

**Pour les citations** (mesuré depuis, voir [CITATION_SUPPORT.md](CITATION_SUPPORT.md) : le rejeu ne trouve pas de formulation du vérifieur actuel qui repère ces citations sans refuser trop de bonnes questions ; le réglage reste éteint), indépendamment du niveau : le défaut touche aussi les moyennes (7 % sur le run mélangé). La mesure la moins chère est un rejeu du vérifieur sur le run d'entraînement, en lui faisant juger la fidélité sur les citations seules plutôt que sur le passage entier (environ 0,10 €) ; s'il les repère, une règle de génération (« la citation contient la phrase qui donne chaque partie de la bonne réponse, pas seulement son contexte ») suivrait.

**Recommandation pour la suite** : d'abord le rejeu des citations, bon marché et utile à tous les niveaux ; puis, si le niveau difficile reste une priorité, la grille construite, qui demande un travail de conception avant tout test.

### 7.7 Troisième essai : la grille construite

> **État au 2026-12-07** : mesuré sur un test rapide ; la grille ne rend pas les questions plus difficiles et coûte plus. Le réglage `QUIZTONIC_GENERATION__HARD_GRID` reste éteint ; le run d'entraînement n'a pas été payé (DESIGN 0.47, C-53 ; PRD 0.30, Q-15).

**En bref.** Les deux premiers essais demandaient en texte libre des mauvaises réponses « croisées ». Celui-ci les fait **construire** : pour une question difficile, le générateur remplit d'abord une grille, puis écrit la question, et un programme relit la grille sans coût. Sur 28 questions, 6 sont vraiment difficiles, contre 9 pour les anciennes questions des mêmes documents relues à l'aveugle dans les mêmes lots, et le coût passe à 0,0038 € la question, au-dessus du seuil de 0,0035 €. Le générateur déclare des mauvaises réponses « justes sur un fait, fausses sur l'autre » qu'en réalité un seul passage, ou l'énoncé, écarte. Le réglage reste éteint.

**Ce qui a été construit** (configuration `a1e3387f`, test rapide `2026-12-07_smoke-hard-single_a1e3387f_nojudge`, 0,12 $, soit 0,10 €). Avec le réglage, la réponse du générateur pour un slot difficile commence par quatre champs, avant la question elle-même :

| Champ | Ce que le générateur y écrit |
|---|---|
| `fact_a` | un fait d'un passage principal, avec son numéro de passage |
| `fact_b` | un second fait, d'un passage qui ne chevauche pas le premier |
| `bridge` | la conclusion que les deux faits donnent ensemble, et aucun seul : la bonne réponse |
| `distractor_plan` | pour chaque mauvaise réponse, son texte, et si le fait A seul l'écarte, si le fait B seul l'écarte |

La consigne demande au moins une mauvaise réponse juste sur le fait A et fausse par le fait B, une autre l'inverse, et un énoncé qui ne donne aucun des deux faits. Le programme refuse, avant le vérifieur, une grille dont les deux faits viennent du même passage (ou de deux voisins qui se recouvrent), dont un passage n'est pas cité pour la bonne réponse, dont le plan ne reprend pas exactement les mauvaises réponses, ou dans laquelle un des faits écarte seul toutes les mauvaises réponses. C'est exactement le critère de la référence (« avec l'énoncé et un seul des passages, au moins une mauvaise réponse ne peut pas être écartée ») ; mais ce sont les déclarations du générateur, qu'un programme ne peut pas vérifier.

**La règle, fixée avant l'étiquetage** : payer le run d'entraînement (environ 0,55 €) seulement si au moins 9 des 28 questions du test rapide sont vraiment difficiles (environ 30 %, le seuil d'adoption fixé pour le run d'entraînement), contre 5 sur 28 dans la référence complète de ces documents.

**La mesure.** Même protocole que pour le second essai (§7.5) : les 28 nouvelles questions et les 28 du run d'entraînement sur les mêmes trois documents, mêlées document par document sous des numéros neutres, une seule lecture stricte par trois annotateurs Claude au raisonnement maximal, un par document, avec la même consigne ([`levels-reference/hard-grid-smoke/`](../../evals/results/bench-v1/components/levels-reference/README.md), graine 20261215) :

| Mêmes 3 documents, 28 questions, même lecture à l'aveugle | Sans grille (`47c6db2c`) | Avec grille (`a1e3387f`) |
|---|---|---|
| Questions livrées | 28 sur 28 | 28 sur 28 |
| Refus au premier essai | 36 % (10) | **21 %** (6), dont 5 par le contrôle de la grille |
| Coût par question livrée | 0,0031 € | **0,0038 €** |
| Temps par document (le plus long) | 67 s | 99 s |
| **Vraiment difficiles** | **9** (32 %) | **6** (21 %, intervalle 10 à 40 %) |
| Moyennes, faciles | 17, 2 | 22, 0 |
| Bonne réponse fausse | 0 | 0 |
| Citation qui ne prouve pas toute la réponse | 5 | 4 |

La règle n'est pas remplie (6 pour 9) : **le run d'entraînement n'est pas lancé**, et le réglage reste éteint.

- **Cette lecture est plus large que la précédente.** Les mêmes 28 anciennes questions y comptent 9 difficiles, contre 5 dans la lecture du second essai et dans la référence complète ; ces 5 sont parmi les 9, et les deux lectures s'accordent sur 21 questions sur 28. D'où la comparaison dans une même lecture : la grille fait moins bien que sans elle, pas mieux.
- **Pourquoi la grille échoue**, d'après les justifications des annotateurs sur les 22 nouvelles questions jugées moyennes : l'énoncé donne lui-même l'un des deux faits (8 questions), malgré la consigne ; les deux faits se suivent dans la même section et se lisent comme un seul endroit (7), alors que le programme les voit dans deux passages distincts ; un seul passage écarte toutes les mauvaises réponses (7), y compris celle que le générateur déclarait « juste sur le fait A ». Ce sont les trois causes déjà vues (§7.5) : la grille ne les fait pas reculer.
- **Ce qui reste difficile** a la même forme qu'avant : un seuil chiffré et une règle (une lagune à 39 grammes par litre, une couverture vaccinale pour un taux de reproduction donné). Quatre des six questions difficiles forment d'ailleurs deux paires sur un même cas.
- **Le coût monte** de 20 % : le générateur écrit la grille, et surtout raisonne plus longtemps (environ 50 % de mots produits en plus par question). Le contrôle de la grille fait gagner des refus du vérifieur, mais pas assez pour compenser.

**Ce qu'on en retient.** Le petit modèle de génération sait remplir une grille, mais il ne sait pas juger si un passage seul écarte une mauvaise réponse : il déclare la grille croisée sans qu'elle le soit. Un contrôle gratuit ne peut relire que ses déclarations. Les pistes qui restent passent par un second avis : faire vérifier chaque case de la grille par le vérifieur (une question précise par mauvaise réponse, plus facile à juger que « nécessaire pour choisir », qui n'avait rien donné au §7.5 ; de l'ordre de 0,0003 € de plus par question, estimé d'après le coût actuel du vérifieur), ou un générateur plus fort pour les difficiles, au-dessus de la borne de coût (PRD Q-16).

## 8. Le run mélangé final

Run `2026-12-07_dev_47c6db2c_nojudge` : le profil par défaut (le manifeste tel quel, environ 30 % de faciles, 50 % de moyennes, 20 % de difficiles, un tiers à plusieurs bonnes réponses), configuration `47c6db2c`, celle de la PR 1 ; la consigne croisée du §7.5 n'y est pas. Comparé avec `quality compare` aux deux runs de référence du 2026-12-04 (`f6d0da0a_nojudge-3` et `-2`, même texte lu, même profil), document par document :

| | Référence (moyenne des deux runs) | Run final | Écart (IC 95 %) | Verdict du banc |
|---|---|---|---|---|
| Questions livrées | 98,8 % (178 et 182 sur 182) | **100 %** (182 sur 182) | +1,2 pt (−0,4 à +2,7) | stable |
| Couverture du document | 92,7 % | 93,0 % | +0,4 pt (−4,2 à +5,0) | stable |
| Refus au premier essai | 21,5 % | 17,6 % | −3,9 pts (−11,0 à +3,1) | stable |
| Coût par question livrée | 0,0017 € (0,0020 $) | **0,0020 €** (0,0023 $) | +15 % (+0,0001 à +0,0005 $) | **hausse** (seuil 0,0002 $, non bloquant) |
| Temps moyen par document | 59 s | 48 s | −11 s (−24 à +2) | stable |
| Pire temps (p95 par document) | 120 s et 106 s | **97 s** | | |

Les seuils durs du manifeste (livraison ≥ 95 %, citations toutes valides, aucune erreur de document) passent.

**Ce que les nouveaux niveaux changent, niveau par niveau :**

| | Faciles | Moyennes | Difficiles |
|---|---|---|---|
| Questions livrées | 52 | 89 | 41 |
| Refus au premier essai, run final | 17 % | **7 %** | 39 % |
| Refus au premier essai, références | 19 % et 12 % | 18 % et 21 % | 39 % et 29 % |
| Appuyées sur deux passages distincts | 8 % | 7 % | **100 %** (69 % le 2026-12-04) |
| Reformulées (au plus 4 mots copiés) | 29 % | **75 %** (57 %) | 71 % (67 %) |

- **Les moyennes** sont presque toujours acceptées du premier coup, reformulées trois fois sur quatre, et **55 % sont confirmées moyennes** par la référence (49 sur 89 ; 45 à 65 %, à réponse unique comme à plusieurs réponses), contre 32 % avec la première consigne sur le run d'entraînement : sur le jeu complet, la consigne resserrée tient ce que montrait le test rapide (57 %). Aucune bonne réponse fausse. En revanche, leurs citations ne prouvent pas toute la réponse dans 7 % des cas (6 sur 89 ; 3 à 14 %), au-dessus du seuil de 3 % : un nom d'œuvre, de programme ou une valeur resté dans la phrase d'avant, hors de la citation. La référence (deux passes, arbitrage des 14 désaccords, tous tranchés pour « facile ») est dans [`levels-reference/medium-mixed/`](../../evals/results/bench-v1/components/levels-reference/README.md).
- **Les difficiles** reposent toutes sur deux passages distincts, au prix d'autant de refus au premier essai qu'avant : le contrôle gratuit en refuse une partie, que le générateur corrige.
- **Le coût monte de 15 %** alors que le run fait moins d'essais (221 contre 238) : le générateur écrit 40 % de texte de plus par appel, surtout des citations plus nombreuses, comme la consigne des moyennes le demande. Le vérifieur coûte autant qu'avant. 0,0020 € la question reste dans l'ordre de grandeur de la référence ; c'est le seul écart que le banc signale.
- **Le pire temps baisse** (97 s contre 106 à 120 s) : moins de nouveaux essais, et aucun document ne touche le délai de 2 minutes.

## 9. Sources

Vérifiées en ligne le 2026-12-07 (résumé, page ou fiche lus), sauf mention contraire ; celles déjà vérifiées le 2026-12-04 pour [QUALITY_PHASE.md](QUALITY_PHASE.md) sont marquées (QP).

- Anderson, L. W. et Krathwohl, D. R. (dir.) (2001). *A Taxonomy for Learning, Teaching, and Assessing*. Longman. (QP)
- Krathwohl, D. R. (2002). *A Revision of Bloom's Taxonomy: An Overview*. Theory Into Practice 41(4), 212-218. https://doi.org/10.1207/s15430421tip4104_2 (QP)
- Webb, N. L. (1997). *Criteria for Alignment of Expectations and Assessments in Mathematics and Science Education*. Research Monograph 6, National Institute for Science Education et CCSSO. ERIC ED414305, https://files.eric.ed.gov/fulltext/ED414305.pdf
- Webb, N. L. (2002). *Depth-of-Knowledge Levels for Four Content Areas*. Document non publié, Wisconsin Center for Education Research, 28 mars 2002 (copies scolaires seulement, pas d'adresse officielle stable).
- Brophy, T. S. *Difficulty and Cognitive Complexity*, module 3e, University of Florida, Office of Assessment. https://www.assessment.aa.ufl.edu/media/assessmentaaufledu/practical-guide-materials/Module-3e---Difficulty-and-Cognitive-Complexity.pdf
- Haladyna, T. M., Downing, S. M. et Rodriguez, M. C. (2002). *A Review of Multiple-Choice Item-Writing Guidelines for Classroom Assessment*. Applied Measurement in Education 15(3), 309-333. https://doi.org/10.1207/s15324818ame1503_5 (QP)
- Sugawara, S. et al. (2018). *What Makes Reading Comprehension Questions Easier?* EMNLP. https://arxiv.org/abs/1808.09384 (QP)
- Lai, G. et al. (2017). *RACE: Large-scale ReAding Comprehension Dataset From Examinations*. EMNLP. https://arxiv.org/abs/1704.04683 (QP)
- Gao, Y. et al. (2019). *Difficulty Controllable Generation of Reading Comprehension Questions*. IJCAI. https://arxiv.org/abs/1807.03586 (QP)
- Pang, R. Y. et al. (2022). *QuALITY: Question Answering with Long Input Texts, Yes!* NAACL. https://arxiv.org/abs/2112.08608 (QP)
- Hwang, S., Seo, J., Kim, H. et Lee, G. (2026). *A Multi-Agent Framework for Feature-Constrained Difficulty Control in Reading Comprehension Item Generation* (MAFIG). ACL 2026, p. 27466-27488. https://aclanthology.org/2026.acl-long.1267/ : génération de questions de lecture sous contraintes de traits liés à la difficulté, chaque trait vérifié par un évaluateur dédié, et des ensembles de contraintes ordonnés pour une difficulté croissante.
- Hwang, S., Kim, H. et Lee, G. G. (2025). *Can LLMs Estimate Cognitive Complexity of Reading Comprehension Items?* https://arxiv.org/abs/2510.25064 : deux axes, l'étendue des preuves (une phrase, plusieurs phrases) et le degré de transformation (reprise des mots, reformulation, inférence).
- Tomikawa, Y. et Uto, M. (2025). *Difficulty-Controllable Multiple-Choice Question Generation Using Large Language Models and Direct Preference Optimization*. https://arxiv.org/abs/2510.19265 (IEEE Access, 2026).
- Acquaye, C., Huang, Y. T., Carpuat, M. et Rudinger, R. (2026). *Take Out Your Calculators: Estimating the Real Difficulty of Question Items with LLM Student Simulations*. https://arxiv.org/abs/2601.09953 : des classes simulées par des modèles, notées par la théorie de réponse à l'item, retrouvent la difficulté mesurée sur de vrais élèves, alors que les modèles jugent mal la difficulté quand on la leur demande directement.

## Annexe : calculs

Toutes ces commandes sont gratuites et hors ligne, sauf les runs et les tests de réponse (payants, budget passé en argument).

```bash
# Chiffres gratuits sur les runs enregistrés (§6.2) et indicateur d'ordre (§6.5)
PYTHONPATH=. uv run python docs/research/scripts/difficulty_levels.py stored evals/results/bench-v1/runs/2026-12-04_dev_f6d0da0a_nojudge-3.json
PYTHONPATH=. uv run python docs/research/scripts/difficulty_levels.py ordering evals/results/bench-v1/components/2026-12-07_answer_meta-llama-llama-3.1-8b-instruct_*_options-only+retrieved-passage.json

# Runs (payants)
uv run quiztonic quality run --tier smoke --profile medium-single --budget-usd 0.15
uv run quiztonic quality run --tier dev --profile medium-single --budget-usd 0.6

# Référence (§6.4, §6.6) : questions, lots à l'aveugle hors du dépôt, désaccords, référence, seuils
R=evals/results/bench-v1/components/levels-reference/medium
PYTHONPATH=. uv run python docs/research/scripts/levels_reference.py items evals/results/bench-v1/runs/2026-12-07_dev-medium-single_44748ea0_nojudge.json $R/items.jsonl ms
PYTHONPATH=. uv run python docs/research/scripts/levels_reference.py batches $R/items.jsonl <dossier hors dépôt> 6
PYTHONPATH=. uv run python docs/research/scripts/levels_reference.py disputes $R/items.jsonl $R/labels-claude-high-pass1.json $R/labels-claude-high-pass2.json <dossier hors dépôt> 20261207
PYTHONPATH=. uv run python docs/research/scripts/levels_reference.py final $R/items.jsonl $R/labels-claude-high-pass1.json $R/labels-claude-high-pass2.json $R/labels-arbitration.json $R/labels-final.json
PYTHONPATH=. uv run python docs/research/scripts/levels_reference.py score $R/items.jsonl $R/labels-final.json medium
```

Le dossier `medium-smoke/` se refait de même, avec le préfixe `m2`, 1 puis 2 lots et la graine 20261208.

```bash
# Questions difficiles (§7) : run, test de réponse de Llama, référence avec relecture stricte
uv run quiztonic quality run --tier dev --profile hard-single --budget-usd 0.8
uv run quiztonic answer-check --from evals/results/bench-v1/runs/2026-12-07_dev-hard-single_47c6db2c_nojudge.json --model meta-llama/llama-3.1-8b-instruct --condition options_only --condition single_passage --condition cited_passages --condition retrieved_passage --out evals/results/bench-v1/components --budget-usd 0.15
R=evals/results/bench-v1/components/levels-reference/hard
PYTHONPATH=. uv run python docs/research/scripts/levels_reference.py items evals/results/bench-v1/runs/2026-12-07_dev-hard-single_47c6db2c_nojudge.json $R/items.jsonl hs
PYTHONPATH=. uv run python docs/research/scripts/levels_reference.py disputes $R/items.jsonl $R/labels-claude-high-pass1.json $R/labels-claude-high-pass2.json <dossier hors dépôt> 20261209
PYTHONPATH=. uv run python docs/research/scripts/levels_reference.py strict $R/items.jsonl $R/labels-claude-high-pass1.json $R/labels-claude-high-pass2.json <dossier hors dépôt> 20261212
PYTHONPATH=. uv run python docs/research/scripts/levels_reference.py final $R/items.jsonl $R/labels-claude-high-pass1.json $R/labels-claude-high-pass2.json $R/labels-arbitration.json $R/labels-strict-check.json $R/labels-final.json
PYTHONPATH=. uv run python docs/research/scripts/levels_reference.py score $R/items.jsonl $R/labels-final.json hard

# Moyennes du run mélangé (§8) : seules les questions d'un niveau
R=evals/results/bench-v1/components/levels-reference/medium-mixed
PYTHONPATH=. uv run python docs/research/scripts/levels_reference.py items evals/results/bench-v1/runs/2026-12-07_dev_47c6db2c_nojudge.json $R/items.jsonl mm medium
```

Le dossier `hard-smoke/` (consigne croisée, §7.5) se refait de même, avec le préfixe `h2`, et sa relecture stricte a été faite dans les mêmes lots que celle de `hard/`, document par document.

```bash
# Grille des difficiles (§7.7) : test rapide, puis une lecture stricte à l'aveugle mêlée aux anciennes questions
QUIZTONIC_GENERATION__HARD_GRID=true uv run quiztonic quality run --tier smoke --profile hard-single --budget-usd 0.2
R=evals/results/bench-v1/components/levels-reference/hard-grid-smoke
PYTHONPATH=. uv run python docs/research/scripts/levels_reference.py items evals/results/bench-v1/runs/2026-12-07_smoke-hard-single_a1e3387f_nojudge.json <dossier hors dépôt>/items-g1.jsonl g1
PYTHONPATH=. uv run python docs/research/scripts/levels_reference.py mix <dossier hors dépôt>/items-g1.jsonl evals/results/bench-v1/components/levels-reference/hard/items.jsonl <dossier hors dépôt> 20261215
PYTHONPATH=. uv run python docs/research/scripts/levels_reference.py batches <dossier hors dépôt>/items-blind.jsonl <dossier hors dépôt>/batches 3
PYTHONPATH=. uv run python docs/research/scripts/levels_reference.py unmix $R/items.jsonl $R/mapping.json $R/labels-strict.json
```
