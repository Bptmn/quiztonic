# Niveaux de difficulté : trois niveaux qu'on peut vérifier

> **État au 2026-12-07** : première partie faite (définitions, contrôles, questions moyennes). Les questions moyennes passent la livraison, la justesse et le coût, mais pas le niveau : la consigne resserrée du générateur porte les moyennes confirmées de 29 % à 57 % sur le test rapide, loin des 85 % visés ; la suite est une décision (§6.6). Les questions difficiles et le run mélangé final viennent avec la deuxième PR (§7).

| | |
|---|---|
| **Date** | 2026-12-07 |
| **Base** | PRD 0.next (F-10, Q-13 tranchée, D-new), DESIGN 0.next (C-new), banc qualité `bench-v1` 1.2.0, configurations `44748ea0` (première consigne), `ec54b189` (définition stricte, abandonnée) et `47c6db2c` (consigne resserrée du générateur, gardée) ; références de comparaison : `2026-12-04_dev_f6d0da0a_nojudge-3` (profil mélangé) et `2026-12-04_dev-easy-single_f6d0da0a_nojudge_r1` (profil `easy-single`) |
| **Décisions** | prises le 2026-12-07 par délégation (Baptiste a délégué les décisions de qualité à Claude le 2026-12-07) et consignées par la session de coordination ; elles ne se rouvrent que si une mesure les contredit |
| **Dépense** | 0,95 $ (0,82 €) pour cette première partie (§6.1) ; juge éteint, sans trace |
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

**Ce qu'il faut décider.** Le seuil de 85 % de questions moyennes confirmées n'est pas atteint : 57 % au mieux, sur un test rapide. Trois voies (§6.6) : abaisser ce seuil en lisant « moyen » comme « plus que repérer une phrase » ; faire contrôler l'exigence par le vérifieur, ce qui coûte cher tant que le générateur ne la suit pas ; ou un générateur plus fort, au-dessus du seuil de coût. Recommandation : la première pour la version que Baptiste testera, avec la part de moyennes confirmées suivie à chaque étape.

**Dépense** : 0,82 € pour cette partie, sur un plafond de 2,00 € pour toute la tâche.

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
| **Devinabilité** : les questions portent sur le contenu important du document, sans exiger qu'il lui soit propre, et la génération ne teste pas qu'une question se devine (PRD D-new) | Un quiz vérifie qu'on a retenu l'essentiel ; les guides de rédaction de QCM demandent d'éviter les détails anecdotiques (Haladyna, Downing et Rodriguez, 2002). Un test sans le document réécrirait les trois quarts des questions des documents réels |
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
| 4 | Niveau confirmé par la référence | ≥ 85 % | oui |
| 5 | Coût par question livrée | ≤ 0,0018 € | oui |
| 6 | Pire temps (p95 par document) | ≤ 90 s | oui |
| 7 | Refus au premier essai | ≤ 20 % | non |
| 8 | Devinable sans le document, faits inventés | ≤ 40 % | indicatif |

### 5.2 Questions difficiles à réponse unique (`hard-single`)

Les mêmes, sauf : livrées ≥ 95 %, niveau confirmé ≥ 80 %, coût ≤ 0,0035 €, refus au premier essai ≤ 30 % (non bloquant). Une question difficile demande plus de travail au générateur et au vérifieur : elle coûte plus, et plus de premiers essais échouent.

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
| 4 | Niveau confirmé par la référence ≥ 85 % | **32 %** (59 sur 182) | 26 à 40 % | **échoue** |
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
| `hard-single` | difficile | PR 2 | |

Le sens est le bon, mais les écarts restent dans le bruit : il faudrait environ trois fois plus de questions non devinées pour les séparer. L'indicateur coûte environ 0,04 € par run (deux appels par question).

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

**La décision qui reste.** Le seuil de 85 % a été fixé avant toute mesure. Avec un annotateur qui range en facile toute réponse qu'un mot distinctif rattache à une phrase, le générateur actuel en confirme 57 % au mieux :

| Voie | Ce qu'on en sait | Coût |
|---|---|---|
| 1. Garder la consigne resserrée et abaisser le seuil de niveau des moyennes, par exemple à 50 % sur le jeu d'entraînement, la part confirmée restant suivie à chaque étape | Mesuré sur le test rapide : 57 % (39 à 74) ; à confirmer par le run mélangé de la deuxième PR | 0 € de plus |
| 2. Faire contrôler l'exigence par le vérifieur (essai 1) | Mesuré : 82 % de questions livrées et coût multiplié par 2,5 ; un essai de plus par créneau livrerait davantage, au prix d'un coût encore plus haut | au-dessus du seuil de coût |
| 3. Un générateur plus fort pour les moyennes et les difficiles | Non mesuré ; un modèle de la gamme au-dessus coûte plusieurs fois plus par appel | au-dessus du seuil de coût, sauf surprise |

Recommandation : la voie 1 pour la version que Baptiste testera. Les voies 2 et 3 ne se justifient que si ses tests trouvent les questions moyennes trop faciles.

## 7. Mesures : les questions difficiles

**Premier test rapide** (`2026-12-07_smoke-hard-single_44748ea0_nojudge`, première consigne, 0,07 €) : 28 questions livrées sur 28, 14 % de refus au premier essai, 0,0026 € la question, toutes appuyées sur deux passages distincts, 57 % reformulées et 36 % ancrées. Le pire temps (115 s) dépasse le seuil de 90 s : une question difficile lit plus de texte. La configuration a changé depuis (consigne des moyennes), et la mesure complète, sur le jeu d'entraînement avec l'indicateur de nécessité, vient avec la deuxième PR.

## 8. Sources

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
