# Pourquoi les questions de QuizTonic se devinent sans lire le document

> **État au 2026-12-04** : à jour — le constat tient (4 questions sur 5 se devinent sans le document) ; la piste A est en production (DESIGN C-31, mesure dans [`PROMPT_A.md`](../../evals/results/bench-v1/PROMPT_A.md)) et la piste B est écartée. Les deux décisions produit (questions sur ce que seul le document dit, part de questions à réponses multiples) restent à trancher.

| | |
|---|---|
| **Date** | 2026-12-03 et 2026-12-04 |
| **Base** | PRD 0.16 (O1, F-13 c), DESIGN 0.17, benchmark `bench-v1` 1.2.0, configuration de référence `4627ea8a` ([REFERENCE.md](../../evals/results/bench-v1/REFERENCE.md)) |
| **Périmètre** | Étude seule : aucun changement du code du produit. Les variantes mesurées vivent dans `docs/research/prompts/` et `docs/research/scripts/` |
| **Coût** | ≈ 1,20 $ de crédits OpenRouter (plafond de l'étude 1,70 $), détail en annexe A ; les annotations par Claude ne consomment pas de crédits |

## 1. En bref

**Le constat.**

- Sans lire le document, un modèle trouve la bonne réponse à environ 8 questions sur 10. C'est l'ordre de grandeur publié pour les QCM écrits par un modèle.
- Une partie vient de ce que le modèle sait déjà : un cours enseigne surtout des choses connues, même quand le document est récent.
- L'autre partie vient de défauts d'écriture. Des mauvaises réponses s'écartent par simple bon sens, le plus souvent parce qu'elles ne répondent pas vraiment à la question posée. Ou l'énoncé souffle la réponse.
- Sur les documents réels, **une question à réponse unique sur deux se résout avec certitude par le bon sens seul**, sans rien connaître du sujet.
- Ce n'est plus la longueur des réponses (déjà corrigée), ni le vérifieur, qui écarte plutôt les pires questions, ni l'ancienneté du document.

**Deux corrections mesurées.**

- **A, une consigne réécrite pour le générateur.** Les mauvaises réponses doivent être de vraies réponses rivales à la question exacte. Résultat : un tiers de mauvaises réponses « hors sujet » en moins et 10 points de questions faibles en moins. Livraison, coût et délai inchangés.
- **B, un relecteur qui lit la question sans le document, puis une réécriture des mauvaises réponses faibles.** Un gain du même ordre, mais seulement sur les deux tiers de questions qu'il signale, pour +45 % de coût et 15 à 25 s de plus par question touchée.
- **Aucune des deux ne fait baisser le score du modèle qui devine.** Ce qui reste devinable, c'est le savoir du domaine, et seules des décisions produit le réduisent.

**Recommandation.**

- Adopter A, après l'avoir recalée sur la règle (b) et remesurée une fois.
- Ne pas adopter B.
- Ajouter la devinabilité au benchmark.

**À décider par Baptiste.**

1. Faire porter une partie des questions sur ce que seul le document dit (ses chiffres, exemples, cas), au prix d'un quiz qui vérifie la lecture plus que les notions.
2. Proposer par défaut une part de questions à réponses multiples, qui résistent bien mieux à la devinette.
3. Valider environ 0,55 $ (un run) à 1,10 $ (deux runs) pour confirmer A recalée.

**Coût et périmètre.** L'étude a coûté environ 1,20 $ de crédits OpenRouter, sur 1,70 $ autorisés. Aucun changement du code du produit ; l'architecture est inchangée.

## 2. Le problème et comment on le mesure

`quiztonic answer-check` donne à un modèle bon marché (`openai/gpt-oss-120b`, celui du vérifieur) l'énoncé et les quatre options mélangées, sans le document, et compte les bonnes réponses. Le hasard donne 25 % pour une réponse unique et environ 10 % pour une réponse multiple (10 ensembles possibles de 2 ou 3 bonnes options).

Ce score mêle deux choses :

- **la culture du modèle** : il connaît la Révolution française ou la photosynthèse. Un étudiant qui n'a pas lu le cours ne la partage pas forcément ;
- **les défauts des questions** : un distracteur qu'on écarte par bon sens, un énoncé qui souffle la réponse, une bonne réponse qui se distingue par sa forme.

Les trois cours aux faits inventés (`fiction-*`) isolent la deuxième part, puisque rien de leur contenu n'existe ailleurs. Pour séparer les deux sur les vrais documents, cette étude ajoute une **annotation à l'aveugle par Claude** (§3.4).

## 3. Diagnostic

Sources : les questions livrées du run de référence `2026-12-03_full_4627ea8a_nojudge` (359 questions, 33 documents) et son test de réponse `components/2026-12-03_answer_openai-gpt-oss-120b_dcb2f3dd`, déjà payés ; les deux runs `dev` de la même configuration ; et des mesures nouvelles (§3.3, §3.4, §5). Tableaux recalculés par question ; scripts et données en annexe A.

### 3.1 Où se trouvent les questions devinables

Taux de bonnes réponses sans le document (`gpt-oss-120b`), intervalles de Wilson à 95 % (optimistes : ils ignorent la corrélation entre questions d'un même document).

| Documents | Réponse unique | Réponse multiple | Ensemble |
|---|---|---|---|
| Faits inventés (3 cours `fiction`) | 50 % (10/20) [30 ; 70] | 11 % (1/9) | 38 % (11/29) |
| Cours originaux sur des sujets connus (`mini`, C0) | 93 % (27/29) | 71 % (5/7) | 89 % |
| Documents réels C1 (déposés après juin 2026) | 79 % (44/56) | 65 % (15/23) | 75 % |
| Documents réels C2 | 91 % (67/74) | 74 % (25/34) | 85 % |
| Documents réels C3 (très repris en ligne) | 85 % (63/74) | 58 % (19/33) | 77 % |
| **Tous** | **83 %** (211/253) | **61 %** (65/106) | **77 %** (276/359) |

- **La nouveauté du document ne protège pas.** Les documents déposés après la date de fin d'entraînement des modèles (C1) se devinent autant que les anciens. Le document est nouveau, les faits qu'il enseigne ne le sont pas : un polycopié de finance de 2026 enseigne la finance que le modèle connaît déjà.
- **Les questions à réponse multiple résistent bien mieux.** Sur la fiction, 1 sur 9 est devinée, au niveau du hasard. Une seule bonne combinaison parmi dix casse le jeu de l'élimination.
- **Le niveau moyen est le plus devinable** (84 % hors fiction, contre 74 % en facile et 80 % en difficile). Le prompt y demande souvent une cause ou une conséquence : les distracteurs qui ne répondent pas au « pourquoi » s'écartent seuls (§3.4).
- **Le type de document compte plus que sa date** : rapports, diaporamas, guides et polycopiés se devinent à 86-100 %, thèses, articles et livres d'histoire à 60-63 %. Les premiers enseignent des notions générales, les seconds racontent des faits propres.
- **Le français et l'anglais se valent** (76 % et 80 %), comme `dev` et `test` (77 % et 77 %).
- **Le bruit de la mesure est faible** : les questions livrées des deux runs `dev` de la même configuration se devinent à 79 % et 78 % (composants `…_084bec91` et `…_c3522c31`, 0,09 $), contre 77 % pour la partie `dev` du run de référence.
- **L'écart entre les 38 % de la fiction et les 56 % mesurés le 2026-12-02 est du bruit.** Même configuration `4627ea8a`, mais 29 questions d'un côté et 59 de l'autre (suite `fiction`, trois runs) : les intervalles se recouvrent. En regroupant les deux mesures : 59 % des réponses uniques (36/61) et 30 % des multiples (8/27).

### 3.2 La forme des options : ce n'est plus la longueur

| Indice (réponse unique, 253 questions) | Fréquence | Devinées quand l'indice est présent | Quand il est absent |
|---|---|---|---|
| La bonne réponse est l'option la plus longue | 43 % | 78 % | 88 % |
| La bonne réponse partage le plus de mots avec l'énoncé | 13 % | **97 %** | 81 % |
| La bonne réponse est l'option « centrale » (le plus de mots en commun avec les autres) | 14 % | 89 % | 83 % |
| Un distracteur contient un absolu (« toujours », « seul », « jamais »…) | 20 % (toutes questions) | 86 % | 75 % |
| La bonne réponse contient un nombre | 19 % | **66 %** | 87 % |

- **La longueur n'aide plus.** Le modèle choisit l'option la plus longue dans 41 % des cas, à peu près aussi souvent qu'elle est la bonne (43 %, égalités comprises) : le correctif bd371f3 a neutralisé ce biais.
- **L'écho de l'énoncé est un indice fort mais rare** : quand la bonne réponse reprend les mots de l'énoncé, elle est devinée 97 fois sur 100.
- **Les absolus restent** dans un cinquième des questions, malgré la règle 7 du prompt qui les interdit.
- **Les nombres, dates et valeurs propres au document protègent.** Sur la fiction, toutes les questions de date ou de montant ont résisté.

### 3.3 Le vérifieur n'est pas la cause

L'hypothèse de la référence (§3.1) était que le vérifieur, qui exige que le document réfute chaque distracteur, pousse vers des distracteurs faciles à écarter. Test : on rejoue `answer-check` sur les **373 candidates que le vérifieur ou les contrôles ont refusées** dans les trois runs de la configuration (`docs/research/scripts/guess_pools.py`, 0,06 $).

| Candidates | Questions | Devinées sans le document |
|---|---|---|
| Livrées (run de référence) | 359 | 77 % (réponse unique 83 %) |
| Refusées, toutes | 373 | **84 %** (réponse unique 90 %) |
| Refusées seulement pour une option indéterminable (cas de la règle b) | 177 | 86 % (réponse unique 89 %) |
| Refusées pour la difficulté | 92 | 79 % |
| Refusées sur la clé (option contestée) | 18 | 94 % |
| Refusées par un contrôle (citation introuvable…) | 58 | 81 % |

- **Les candidates refusées se devinent davantage que les livrées.** Le tri du vérifieur réduit un peu la devinabilité : elle naît à la génération.
- **Une question refaite après un refus n'est pas plus devinable** que celle acceptée du premier coup (79 % contre 76 %).
- **La règle (b) n'aggraverait pas la devinabilité** : les questions qu'elle repêcherait se devinent comme les autres (89 % contre 86 % pour les réponses uniques livrées des documents réels). Ce n'est pas un argument pour ou contre elle.

### 3.4 Les mécanismes : annotation à l'aveugle

Six instances de Claude (Opus 5.5) ont lu chacune un sixième des 359 questions, **sans le document ni la clé** (fichiers à l'aveugle, guide `GUIDE.md` en annexe B ; 356 annotées, 3 oubliées). Pour chaque question, deux passes :

1. **un lecteur profane** (adulte cultivé, sans formation dans la matière) : quelles options il écarte par le seul bon sens, l'énoncé ou la forme, avec un code d'indice ; ce qu'il choisirait, pourquoi, et s'il en serait sûr ;
2. **Claude avec toutes ses connaissances** : sa réponse, sa confiance, et le niveau de savoir nécessaire (culture générale, savoir du domaine, détail propre au document, aucun).

On croise ensuite avec la clé et avec la réponse de `gpt-oss-120b`.

| Lecteur sans le document | Fiction, réponse unique | `mini`, réponse unique | Réels, réponse unique | Réels, réponse multiple |
|---|---|---|---|---|
| `gpt-oss-120b` (test de réponse) | 50 % | 93 % | 85 % | 66 % |
| Claude, toutes connaissances | **85 %** | 100 % | 96 % | 97 % |
| Claude en profane | 85 % | 93 % | 87 % | 89 % |
| Claude en profane, sûr de lui et juste | 25 % | 62 % | **52 %** | n. c. |

- **Un lecteur fort devine presque tout, même sur la fiction** : 17 réponses uniques sur 20 sans aucun savoir possible. `gpt-oss-120b` sous-estime donc les défauts de forme. Biais à garder en tête : Claude lit des questions écrites par Claude Haiku, de la même famille ; il peut reconnaître des tournures.
- **Sur les documents réels, une question à réponse unique sur deux se résout avec certitude par le seul bon sens**, sans rien connaître du sujet. C'est la part qui compte pour le produit : un élève qui n'a pas lu la trouverait aussi.
- **Les distracteurs faibles sont fréquents** : dans 70 % des réponses uniques réelles, le profane écarte au moins un distracteur sans savoir, au moins deux dans 50 %, les trois dans 30 %. La devinabilité de `gpt-oss-120b` monte avec ce nombre : 69 % sans distracteur faible, 81 % avec un, 94 % avec deux ou trois.

**Pourquoi un distracteur s'écarte** (441 éliminations par le profane, hors fiction) :

| Indice | Part | Exemple type |
|---|---|---|
| L'énoncé l'exclut : il ne répond pas à la question posée, ou contredit les mots de l'énoncé | **40 %** | À « Pourquoi la paroi a-t-elle dû être deux fois plus épaisse ? », trois options parlent d'autre chose que de la solidité |
| Incohérent, cause et effet inversés | 21 % | « Les ouvriers consacraient moins d'un quart de leur salaire au pain, ce qui limitait les révoltes », au milieu d'une crise |
| Absurde, contraire au bon sens | 21 % | « La Bastille est un palais royal ouvert aux visiteurs » |
| Absolu (« toujours », « seul ») | 12 % | |
| Différent des autres (catégorie, registre) | 6 % | |

**Ce qui permet de deviner**, parmi les 263 questions des documents réels et `mini` que `gpt-oss-120b` réussit sans le document (attribution à partir des deux passes de Claude) :

| Mécanisme | Part | Corrigeable ? |
|---|---|---|
| **Élimination par le bon sens** : il ne reste qu'une option sensée | **42 %** | Oui : c'est un défaut d'écriture des distracteurs |
| **Savoir du domaine** : il faut connaître la matière, sans indice de forme | **35 %** | Peu : c'est ce que le cours enseigne |
| **L'énoncé souffle la réponse** (mots ou idées repris) | **14 %** | Oui |
| Culture générale | 3 % | Peu |
| Forme de la bonne réponse (la plus précise, la plus « centrale ») | 2 % | Déjà presque réglé |
| Autre ou incertain | 5 % | |

- **Le bon sens domine en niveau moyen** (53 % des questions devinées), **le savoir du domaine en facile** (46 %). En difficile, moitié-moitié.
- **Sur la fiction, les indices sont les mêmes**, plus un : les questions difficiles qui combinent deux faits par option (« la verrine survit, et la récolte peut être interdite ») se trahissent par **convergence** : la bonne combinaison est celle dont chaque moitié revient le plus souvent dans les autres options. Le guide du NBME décrit exactement ce défaut (§4).
- **Recoupement avec les indices mesurés automatiquement (§3.2)** : l'écho de l'énoncé et les absolus ressortent aussi ; la longueur, non.

### 3.5 Synthèse du diagnostic

1. **Le mécanisme principal est l'élimination par le bon sens**, surtout parce que des distracteurs ne répondent pas vraiment à la question posée. Le générateur les tire bien des passages (règle 7), mais une notion du document rattachée à une autre question reste une mauvaise réponse évidente.
2. **Le deuxième est le savoir du domaine**, inévitable tant que les questions portent sur ce qu'un cours enseigne. Il ne se réduit qu'en interrogeant ce que seul le document dit (ses chiffres, ses exemples, ses positions), ce qui est un choix de produit (§6).
3. **L'énoncé qui souffle la réponse** vient ensuite. **La longueur et la précision de la bonne réponse** ne jouent presque plus.
4. **Le générateur a lu les passages** : il ne peut pas juger lui-même ce qu'un lecteur sans le document écarterait. Le correctif bd371f3 le lui demandait déjà (« none may be eliminated by logic, common sense or its length alone ») sans effet mesurable sur la devinabilité. Le vérifieur, qui lit aussi le document, ne le voit pas davantage, alors que le PRD lui confie la plausibilité des distracteurs (F-13 c).

## 4. Ce que dit la recherche

Revue faite le 2026-12-03 (recherche web, sources vérifiées sauf mention). Trois enseignements.

**1. Nos chiffres sont ceux des QCM écrits par un modèle.**

- Karch et al. (2025, arXiv:2502.13691) : des QCM générés par GPT-4o sur des documents peu connus se résolvent à 70-73 % sans le texte (environ 83 % sur Wikipédia). Nos 77-80 % sur documents réels sont du même ordre.
- Les jeux humains soignés restent aussi au-dessus du hasard sans le texte : OneStopQA 37 %, RACE 47 % (Berzak, Malmaud et Levy, ACL 2020, « STARC ») ; RACE++ 57 %, ReClor 52 % (Liusie, Raina et Gales, FEVER 2023). Nos 38 % sur la fiction sont de cet ordre.
- Les modèles devinent mieux que les humains, et les deux vont dans le même sens (Berzak 2020 ; Liusie 2023 ; Säuberli et Clematide, READI 2024, où GPT-4 surestime la devinabilité). **Un lecteur aveugle LLM donne une borne haute**, utile pour classer et signaler, pas comme mesure de ce que devinerait un élève.

**2. Les défauts sont connus et ont un nom.**

- Haladyna, Downing et Rodriguez (2002, *Applied Measurement in Education* 15(3)) : règles 23 à 30, options semblables en forme et en longueur, aucun indice (absolus, mots repris de l'énoncé, option manifestement juste, options absurdes), distracteurs plausibles tirés des erreurs typiques des apprenants (source secondaire).
- NBME (2016, *Constructing Written Test Questions*, 4e éd.) : liste des défauts de « testwiseness » : indices grammaticaux, absolus, bonne réponse plus longue ou plus complète, mots repris de l'énoncé, **convergence**. La convergence apparaît quand l'auteur « part de la bonne réponse et écrit les distracteurs comme des permutations » : c'est exactement ce que fait un générateur qui écrit la clé d'abord, et ce que montrent nos questions difficiles à deux faits.
- Les QCM écrits par un modèle ont plus de ces défauts que les questions humaines : plus d'options manifestement fausses (Doughty et al., ACE 2024, arXiv:2312.03173) ; plus d'indices logiques et de mots repris de l'énoncé (6 contre 0 chacun), questions plus faciles et moins discriminantes (Law et al., *BMC Medical Education* 2025). Les modèles écrivent des distracteurs valides mais anticipent mal les erreurs réelles des apprenants (Feng et al., Findings NAACL 2024).
- Ces défauts se détectent automatiquement : la boîte à outils SAQUET (Moore et al., AIED 2024, arXiv:2405.20529) atteint 94 % de justesse par critère (plus longue option, convergence, mots repris, indices logiques, absolus, distracteurs invraisemblables).

**3. Ce qui marche pour les réduire.**

- **Filtrer avec un lecteur aveugle** est la pratique standard des benchmarks : MMLU-Pro retire les questions que plus de 4 petits modèles sur 8 résolvent (Wang et al. 2024, arXiv:2406.01574) ; MMMU-Pro exclut une question si au moins 3 modèles sur 4 la résolvent sans l'image dans plus de 5 essais sur 10 (Yue et al., ACL 2025) ; STARC révise les questions devinées par plus de 60 % des lecteurs pilotes. Ces filtres **suppriment** des questions d'un stock ; aucun travail publié ne mesure l'effet ni le coût d'une boucle « refuser puis régénérer » à la génération.
- **Construire les distracteurs depuis des types d'erreur ancrés dans le texte**, indépendamment de la clé : mauvaise lecture du passage clé, fait d'un autre passage, affirmation plausible mais non soutenue (STARC) ; erreurs ou idées fausses explicites (DiVERT, Fernandez et al., EMNLP 2024 ; Lee, Kim et Jo, ACL 2025). Garder au moins un distracteur proche de la clé : une règle qui exige des distracteurs nettement réfutables échange la plausibilité contre la vérifiabilité (Karch et al. 2025).
- **Contrôles déterministes des indices** avant le vérifieur (longueur, mots repris, absolus, convergence), car ils sont mécaniques (Haladyna ; NBME ; SAQUET).
- **Trois bonnes options valent mieux qu'une quatrième faible** : passer de 4-5 à 3 options change peu la difficulté et la fiabilité (Rodriguez, 2005, méta-analyse de 27 études, source secondaire) ; la moitié environ des distracteurs ne sont choisis par presque personne (Tarrant, Ware et Mohammed, *BMC Medical Education* 2009).
- **La part de savoir du domaine ne se supprime qu'en interrogeant ce que seul le document dit** (Karch 2025 ; règle du NBME « cover the options » : l'énoncé doit être une vraie question sur le contenu).

Sources non vérifiées en texte intégral : Haladyna 2002, Rodriguez 2005, Tarrant et Ware 2008 (résumés secondaires). Liste complète en annexe C.

## 5. Pistes de correction

Chaque piste avec son effet attendu, son coût par question (référence : 0,0029 $ par question livrée) et son risque pour la livraison et l'échéance de 120 s (p95 actuel : environ 115 s par document). « Mesurée » renvoie au §5.2 (piste A) ou au §5.3 (piste B).

### 5.1 Les pistes

| Piste | Ce que c'est | Effet attendu | Coût par question | Risque livraison et délai | Statut |
|---|---|---|---|---|---|
| **A. Prompt « réponses rivales »** | Règles 2 et 7 du générateur : chaque distracteur répond à la question exacte, comme la clé, et respecte chaque mot de l'énoncé ; pas d'écho de l'énoncé dans la clé ; options à deux faits équilibrées ; relecture finale « sans les passages » (`docs/research/prompts/generation_guess.md`) | Moins de distracteurs écartables par bon sens ; peu d'effet sur la devinabilité par le savoir. bd371f3, de la même nature, n'avait rien changé à la devinabilité | 0 (mesuré : 0,0029 $ contre 0,0028 $, dans le bruit) | Aucun appel en plus ; livraison et rejet au premier essai stables | Mesurée (§5.2) : un tiers d'éliminations « hors sujet » en moins ; devinabilité par un modèle inchangée |
| **B. Lecteur aveugle et réécriture des distracteurs** | Après acceptation, un modèle d'une autre famille lit la question sans le document, dit ce qu'il écarte et pourquoi ; si la question est devinée par élimination, le générateur réécrit seulement les distracteurs faibles, puis le vérifieur revérifie | Mesuré : voir §5.3 | +0,0013 $ en moyenne (+45 %) ; 0,0016 $ par question signalée | +15 s en médiane par question signalée (+25 s en queue), en série ; à sauter près de l'échéance | Mesurée : effet modeste, sauf en réponse multiple |
| **C. Lecteur aveugle qui refuse et régénère** | Même lecteur ; une question devinée est refusée et le créneau régénéré | Très faible sur documents réels : 84 % des candidates refusées se devinent déjà (§3.3) et une question refaite n'est pas moins devinable (79 % contre 76 %). Sur 10 créneaux, 7 à 8 seraient refaits pour revenir au même taux | +80 % ou plus | Élevé : un cycle complet de plus pour 3 créneaux sur 4, avec un p95 déjà à 115 s | Écartée sur les données existantes |
| **D. Signaler sans corriger** | Le même lecteur aveugle (un appel bon marché, en parallèle du vérifieur) note chaque question livrée : devinée ou non, et par quel indice ; le rapport de génération donne la part de questions devinables et chaque question son indicateur | Aucun sur les questions ; rend la qualité visible pour l'intégrateur et pour le suivi | ≈ 0,0003 $ (+9 %) | Nul si l'appel tourne en parallèle du vérifieur et n'est jamais bloquant (environ 3 s, 6 % de délais dépassés ignorés) | Coût et latence mesurés (appel du lecteur aveugle, §5.3) |
| **E. Contrôles déterministes des indices** | Avant le vérifieur : clé qui reprend les mots de l'énoncé, absolus dans les options, convergence des options à deux faits | Ciblé : ces indices touchent 38 % des réponses uniques, devinées à 91 % contre 79 % pour les autres (§3.2, mesure lexicale grossière) | 0 | Faible, mais un refus de plus pour un contrôle trop strict ; à régler en signal plutôt qu'en refus | Estimée hors ligne |
| **F. Distracteurs tirés de tout le document** | Donner au générateur des passages liés pour toutes les difficultés (aujourd'hui seulement en difficile, `generator.py`), pour qu'il trouve des confusions plausibles ailleurs dans le document | Distracteurs plus proches de la clé ; effet sur la devinabilité inconnu | Entrée plus longue (+10 à 20 % du coût de génération) | Faible | Non mesurée (changement de code) |
| **G. Interroger ce que seul le document dit** | Faire porter une part des questions sur les chiffres, exemples, cas et positions propres au document plutôt que sur les notions du cours | Fort sur la part « savoir du domaine » : les questions à nombre se devinent à 66 % contre 87 % ; sur la fiction, aucune question de date ou de montant devinée | 0 | Faible ; mais **change ce que le quiz évalue** : la lecture du document plutôt que la maîtrise des notions | Décision produit |
| **H. Plus de questions à réponses multiples** | La part par défaut est 0 (F-37) | Fort par question : 11 % devinées sur la fiction, 66 % sur documents réels, contre 50 % et 85 % en réponse unique | 0 | Faible ; le NBME déconseille ce format pour la fiabilité ; c'est un choix de l'intégrateur | Décision produit |

### 5.2 Piste A mesurée : prompt « réponses rivales »

**Protocole.**

- **Le run** : un run `dev` (16 documents, 177 questions livrées) avec `docs/research/prompts/generation_guess.md` à la place du prompt de génération. Il est lancé par `bench_with_prompts.py`, sous la configuration `73ad1c02` (génération `d2bb335d2f7a`).
- **La référence** : les deux runs `dev` de la configuration de référence `4627ea8a` (`_r1`, `_r2`).
- **Ce qui change** : seul le prompt de génération. Entre les commits des runs, le code du chemin de génération est identique ; seul l'outillage d'annotation a changé.
- **Trois mesures** :
  - `quiztonic bench compare` pour les métriques du produit ;
  - le test de réponse avec `gpt-oss-120b` ;
  - l'annotation à l'aveugle de Claude, avec les questions de A et de `_r1` mélangées sans marque (357 questions, 6 lots).

| Mesure | Référence `4627ea8a` | Piste A `73ad1c02` | Écart apparié par document, IC 95 % |
|---|---|---|---|
| Livraison | 97,7 % | 96,7 % | −1,0 pt [−6,7 ; +4,7], stable |
| Couverture | 88,5 % | 90,9 % | +2,4 pts [−2,9 ; +7,7], stable |
| Rejet au premier essai | 34,2 % | 36,3 % | +2,1 pts [−6,4 ; +10,5], stable |
| Coût par question livrée | 0,0028 $ | 0,0029 $ | stable |
| Devinées par `gpt-oss-120b` | 79 % et 78 % | 82 % | +1,5 pt [−6,5 ; +9,5] |
| Devinées, réponse unique | 84 % et 85 % | 88 % | |
| Devinées, réponse multiple | 68 % et 59 % | 67 % | |
| Claude profane : distracteurs écartés par question (`_r1` seul) | 1,35 | 1,17 | **−0,19** [−0,37 ; −0,01] |
| Claude profane : au moins deux distracteurs écartés | 48 % | 38 % | **−8 pts** [−16 ; −0,4] |
| Même mesure, documents réels, réponse unique | 54 % | 39 % | |
| Claude profane : sûr de lui et juste | 58 % | 49 % | −10 pts [−21 ; +1] |
| Éliminations parce que l'option ne répond pas à l'énoncé | 113 | 80 | |
| Claude avec ses connaissances : juste | 95 % | 97 % | |

La latence baisse de 21 s, mais c'est l'ordre de la dérive connue du fournisseur entre deux jours (environ 20 s) : on ne la compte pas comme un effet.

**Ce que ça montre**

- **A fait ce qu'il vise.** Les distracteurs qui ne répondent pas à la question posée reculent d'un tiers. La part de questions avec au moins deux distracteurs faibles baisse de 10 points, et de 15 points sur les documents réels en réponse unique.
- **L'effet a la même taille que celui de la piste B**, mais sur toutes les questions, sans appel en plus, sans coût ni délai.
- **Comme pour B, la devinabilité par un modèle ne bouge pas** : quand le bon sens ne suffit plus, le savoir du domaine prend le relais.
- **Le produit ne se dégrade pas** : livraison, couverture, rejets et coût restent dans le bruit.
- **L'annotation est fiable d'une instance à l'autre.** Les 121 questions de `_r1` annotées deux fois, par des instances différentes (rejeu B, puis ce rejeu), donnent les mêmes moyennes : 1,55 et 1,56 distracteur écarté. L'accord est fort : kappa 0,73 sur « au moins deux distracteurs écartés » et 0,83 sur « sûr de lui et juste ».

**Limites.**

- **Un seul run de A.** Un second aurait dépassé le plafond de l'étude (+0,56 $). Les intervalles par document excluent zéro de peu pour les deux premières mesures de Claude.
- **Un seul annotateur, Claude**, de la même famille que le générateur.
- **Le prompt doit être recalé.** Il part du prompt de génération d'avant la règle (b) (PR #4, 854da76). Il faut reporter ses règles 2 et 7 sur le prompt actuel, ce qui est mécanique. Dans le prompt de génération, la règle (b) ajoute seulement une règle 11 (pas d'énoncé inversé) ; son contrôle à l'aveugle est du côté du vérifieur. Le prompt recalé aura un nouveau hash et doit être remesuré.
- **Sur la fiction, rien ne s'améliore** (19 et 20 questions seulement) : les distracteurs écartés passent de 0,79 à 1,00 par question.

### 5.3 Piste B mesurée : lecteur aveugle et réécriture des distracteurs

**Protocole**, sans toucher au produit (`docs/research/scripts/guess_revise.py`), sur les 180 questions livrées du run `dev` `2026-12-03_dev_4627ea8a_nojudge_r1` (configuration `4627ea8a`) :

1. **Le lecteur aveugle** (`gpt-oss-120b`, la famille du vérifieur, prompt `docs/research/prompts/guess_critic.md`) lit chaque question sans le document. Il répond et liste les options qu'il écarte, avec un code d'indice. 170 réponses, 10 délais de 60 s dépassés (6 %).
2. **Signalement** : la question est signalée si le lecteur trouve la clé exacte et écarte au moins un distracteur, ou s'il nomme un indice de forme (écho de l'énoncé, option la plus précise, convergence). 121 questions signalées, soit 67 % des questions livrées.
3. **Réécriture** : le générateur (Claude Haiku 5.5, prompt `guess_revise.md`) reçoit la question, la clé, les reproches du lecteur, les passages cités et leurs voisins. Il réécrit seulement les distracteurs faibles. Les bonnes options sont gardées mot pour mot (le script les a restaurées 2 fois).
4. **Mesure**, avec les mêmes outils sur les originales et les réécritures :
   - le vérifieur du produit (`replay-verifier`) ;
   - le test de réponse, avec `gpt-oss-120b` et un second modèle, `deepseek-v4-flash` ;
   - un second passage du lecteur aveugle ;
   - l'annotation à l'aveugle de Claude du §3.4, originales et réécritures mélangées sans marque.

| Mesure, sur les 121 questions signalées | Originales | Réécrites |
|---|---|---|
| Acceptées par le vérifieur du produit | 87 % (102/117) | 86 % (103/120) |
| Devinées par `gpt-oss-120b`, réponse unique (93) | 98 % | 97 % |
| Devinées par `gpt-oss-120b`, réponse multiple (28) | 86 % | **75 %** |
| Devinées par `deepseek-v4-flash`, toutes (114 lues) | 98 % | 95 % |
| Claude profane : distracteurs écartés par question | 1,55 | 1,35 |
| Claude profane : au moins deux distracteurs écartés | 53 % | **42 %** |
| Claude profane : sûr de lui et juste | 65 % | **55 %** |
| Claude avec ses connaissances : juste | 100 % | 100 % |
| Lecteur aveugle, second passage (90 paires lues) : distracteurs écartés par question | 2,59 | 2,53 |
| Lecteur aveugle, second passage : dont « ne répond pas à l'énoncé » | 98 | 87 |
| Lecteur aveugle, second passage : question signalée de nouveau | 91 % | 92 % |

Les questions signalées sont celles que le lecteur a devinées : leur taux de départ est donc très haut (95 % pour `gpt-oss-120b`). Les deux versions sont mesurées par des appels neufs, indépendants du signalement, et la comparaison est appariée question par question.

**Ce que ça montre**

- **La réécriture améliore un peu les distracteurs.** Le profane en écarte moins par bon sens : 39 questions s'améliorent, 22 se dégradent, 60 ne changent pas. Il est sûr de lui dans 10 points de cas en moins. Sur les 9 questions de fiction, la part avec au moins deux distracteurs faibles passe de 67 % à 22 %.
- **Mais la devinabilité par un modèle bouge à peine en réponse unique** (−1 point). Quand un distracteur faible disparaît, le savoir du domaine suffit encore : Claude avec ses connaissances trouve toujours la clé. C'est la limite du §3.5 : la piste B traite le bon sens, pas le savoir.
- **En réponse multiple, la devinabilité baisse nettement** : −11 points avec `gpt-oss-120b`, −12 avec `deepseek-v4-flash`. Sur 28 questions seulement.
- **Le lecteur aveugle `gpt-oss-120b` ne voit presque pas la différence.** Il écarte toujours deux à trois distracteurs par question, surtout par ses connaissances (« culture générale », 101 éliminations sur 233) et parce qu'un distracteur ne répond pas à l'énoncé (98, puis 87 après réécriture). Il signale de nouveau 92 % des réécritures. Deux conséquences :
  - une boucle « relire, réécrire, relire » ne convergerait pas : on paierait un cycle de plus sans sortir du signalement ;
  - un modèle qui sait beaucoup est un mauvais juge du bon sens. Il écarte par son savoir ce qu'un élève devrait apprendre du cours. Le signalement doit donc ne compter que les indices de bon sens et de forme, pas la « culture générale ». Dans ce rejeu, il les comptait. Sans elles, 92 questions sur 180 auraient été signalées (51 %) au lieu de 121, ce qui ramène le surcoût moyen à environ +0,0011 $ par question (+37 %).
- **La réécriture ne casse pas les questions** : le vérifieur accepte les réécritures aussi souvent que les originales. Il y a un peu plus de refus sur la clé (14 contre 11) : une réécriture qui rend un distracteur défendable est refusée, et l'original reste livré.

**Coût et délai**

- **Coût par question signalée** : réécriture 0,0011 $ et nouvelle vérification 0,0005 $, soit 0,0016 $. Le lecteur coûte 0,0003 $ sur chaque question. Avec 67 % de questions signalées, cela fait **+0,0013 $ par question livrée, soit +45 %** sur 0,0029 $.
- **Délai par question signalée, en série après l'acceptation** : lecteur 3 s, réécriture 8 s (12 s pour les 10 % les plus lents), nouvelle vérification 4 s (9 s en queue). Cela donne **environ +15 s en médiane et +25 s en queue**. Avec un p95 déjà proche de 115 s par document, la piste n'est tenable que si on la saute quand l'échéance approche : on livre alors l'original, sans perte.

## 6. Recommandation

**1. Adopter la piste A, après recalage et une mesure de confirmation.**

- **Le recalage** : reporter les règles 2 et 7 de `generation_guess.md` sur le prompt de génération actuel, qui contient la règle 11 de la règle (b).
- **La mesure** : un ou deux runs `dev` du prompt recalé, avec le test de réponse et l'annotation à l'aveugle mélangée à une référence. Coût : environ 0,55 $ par run, test de réponse compris.
- **Les critères, fixés d'avance** :
  - livraison et rejet au premier essai stables (`bench compare`) ;
  - part de questions avec au moins deux distracteurs écartables par le bon sens plus basse que la référence.
- **Pourquoi** : c'est gratuit à l'usage, sans appel ni délai en plus, et le gain sur les distracteurs égale celui de la piste B.

**2. Ne pas adopter la piste B par défaut.**

- **Le bilan** : même gain que A sur les distracteurs, pour +45 % de coût et 15 à 25 s de plus sur les questions touchées, avec une échéance déjà serrée.
- **La suite possible** : on pourra la reconsidérer après A, comme mode « qualité » optionnel, si les distracteurs restent un problème. Son lecteur aveugle ne devra alors compter que les indices de bon sens et de forme. B par-dessus A n'est pas mesuré.
- **La piste C** (refuser et régénérer) reste écartée.

**3. Mesurer la devinabilité dans le benchmark.** Aujourd'hui, aucune métrique de `bench compare` ne la suit. Les mesures de cette étude ont été montées à la main. Deux mesures suffiraient :

- **le test de réponse** sur chaque run `dev` : environ 0,045 $ par run. Lu surtout sur la fiction et les réponses multiples, où il reflète les défauts plutôt que le savoir ;
- **un taux de distracteurs écartables par le bon sens.** L'annotation par Claude est fiable (kappa 0,73 à 0,83 d'une instance à l'autre) mais faite à la main. Une version automatique serait le lecteur aveugle limité aux indices de bon sens. Elle reste à valider contre les quelque 950 questions déjà annotées par Claude dans cette étude, versionnées dans `docs/research/results/guessability/`.

**4. Deux décisions produit pour Baptiste.** Ce sont les deux leviers les plus forts sur ce qui reste devinable, le savoir du domaine. Mais ils changent ce que le quiz évalue.

- **G, interroger ce que seul le document dit** : ses chiffres, exemples, cas et positions. Les questions à nombre se devinent à 66 % contre 87 % ; sur la fiction, aucune question de date ou de montant n'a été devinée. Le quiz vérifie alors qu'on a lu le document plutôt qu'on maîtrise les notions. Mise en œuvre possible : une part des créneaux du plan, ou une option de la requête.
- **H, plus de questions à réponses multiples** : elles se devinent bien moins (66 % contre 85 % sur documents réels, 11 % contre 50 % sur la fiction). La part par défaut est 0 (F-37). Le NBME déconseille ce format pour la fiabilité de la note, et l'intégrateur peut déjà la régler. Une part par défaut non nulle est un choix produit.

**5. Plus tard, en signal seulement.** Les contrôles déterministes (piste E : écho de l'énoncé, absolus, convergence) et le signalement sans correction (piste D) peuvent alimenter le rapport de génération. Ce n'est pas prioritaire tant que A n'est pas en place. Les absolus restent dans 18 % des questions avec ou sans A.

## Annexes

### A. Données et scripts

Fichiers versionnés avec cette étude :

| Fichier | Rôle |
|---|---|
| `docs/research/scripts/guess_pools.py` | Fait des candidates refusées d'un run un rapport lisible par `answer-check` (§3.3), avec la catégorie de refus de chacune |
| `docs/research/scripts/guess_revise.py` | Rejeu de la piste B : lecteur aveugle, signalement, réécriture des distracteurs ; écrit les originaux et les réécritures en rapports lisibles par `replay-verifier` et `answer-check` |
| `docs/research/scripts/bench_with_prompts.py` | Lance la CLI avec un prompt de recherche à la place du prompt du produit ; le hash de configuration suit le prompt réellement utilisé |
| `docs/research/prompts/guess_critic.md`, `guess_revise.md` | Prompts du lecteur aveugle et de la réécriture (piste B) |
| `docs/research/prompts/generation_guess.md` | Prompt de génération de la piste A (diff avec `src/quiztonic/llm/prompts/generation.md` : règles 2 et 7) |
| `docs/research/results/guessability/rejected/` | Test de réponse sur les candidates refusées (§3.3) et catégorie de refus de chacune |
| `docs/research/results/guessability/revise_b/` | Rejeu B (§5.3) : lecteur aveugle, originales et réécritures, rejeu du vérifieur, tests de réponse (`gpt-oss-120b`, `deepseek-v4-flash`), second passage du lecteur (`critic2/`) |
| `docs/research/results/guessability/cue_reference/`, `cue_revise_b/`, `cue_prompt_a/` | Annotations à l'aveugle de Claude : lots tels que lus, étiquettes (`*_labels.jsonl`) et clés (`keys.json`), pour le run de référence (§3.4), le rejeu B et la piste A |
| `docs/research/results/guessability/compare_prompt_a_dev.md` | Sortie de `quiztonic bench compare` pour la piste A |
| `evals/results/bench-v1/runs/2026-12-04_dev_73ad1c02_nojudge.*` | Run `dev` de la piste A (ajouté à `history.jsonl` et `HISTORY.md`) |
| `evals/results/bench-v1/components/2026-12-03_answer_openai-gpt-oss-120b_084bec91.*`, `…_c3522c31.*`, `2026-12-04_answer_openai-gpt-oss-120b_2924e276.*` | Test de réponse sur les deux runs `dev` de la référence et sur le run de la piste A |

Les tableaux viennent de petits scripts d'analyse ad hoc, non versionnés. Toutes leurs entrées sont versionnées et suffisent à les recalculer : runs, tests de réponse, rejeux, étiquettes et clés.

**Configuration de chaque chiffre.**

- **§3** : configuration de référence `4627ea8a` (génération `2a1524afa9e1`).
- **§5.2** : la piste A tourne sous `73ad1c02` (génération `d2bb335d2f7a`, prompt de recherche), comparée aux deux runs `dev` `4627ea8a`.
- **§5.3** : rejeu sur les questions du run `dev` `4627ea8a` `_r1`.
- Le test de réponse, le lecteur aveugle et la réécriture n'entrent pas dans le hash de configuration.

**Dépense** : environ 1,20 $ de crédits OpenRouter.

| Poste | Coût |
|---|---|
| Run `dev` de la piste A | 0,514 $ |
| Rejeu B : lecteur aveugle et réécriture (dont un essai coupé par une panne réseau et un essai arrêté) | 0,23 $ |
| Rejeu B : vérifieur sur originales et réécritures | 0,117 $ |
| Rejeu B : tests de réponse (deux modèles) et second passage du lecteur | 0,151 $ |
| Tests de réponse : runs `dev` de la référence, piste A, candidates refusées | 0,183 $ |

L'annotation par Claude ne consomme pas de crédits.

### B. Guide de l'annotation à l'aveugle

Le guide donné aux instances de Claude est copié dans `docs/research/results/guessability/cue_guide.md`. Chaque instance ne lisait que son lot (énoncé, options mélangées, titre du document, type) et ce guide, sans le document, la clé, ni aucun fichier du dépôt. Pour le rejeu B, originaux et réécritures étaient mélangés sans marque, et une même instance ne voyait jamais les deux versions d'une question.

Attribution du mécanisme (§3.4), dans cet ordre : le profane trouve la clé et en est sûr → élimination par le bon sens (ou écho de l'énoncé, ou forme, selon l'indice qu'il nomme) ; sinon Claude la trouve avec ses connaissances → culture générale ou savoir du domaine selon le niveau qu'il déclare ; sinon autre.

Pour la piste A, les questions du run de la piste A et celles de `_r1` étaient mélangées de la même façon.

Limites : un seul annotateur (Claude), de la même famille que le générateur ; pas de contrôle humain ; une instance par lot de 60 questions. La stabilité d'une instance à l'autre est bonne : sur les 121 questions annotées deux fois, les moyennes sont identiques, avec un kappa de 0,73 sur « au moins deux distracteurs écartés » et de 0,83 sur « sûr de lui et juste ».

### C. Sources

- Balepur, Ravichander, Rudinger (2024). *Artifacts or Abduction: How Do LLMs Answer Multiple-Choice Questions Without the Question?* ACL. doi:10.18653/v1/2024.acl-long.555
- Bandarkar et al. (2024). *The Belebele Benchmark.* ACL. https://aclanthology.org/2024.acl-long.44
- Berzak, Malmaud, Levy (2020). *STARC: Structured Annotations for Reading Comprehension.* ACL. https://aclanthology.org/2020.acl-main.507
- Doughty et al. (2024). *A Comparative Study of AI-Generated (GPT-4) and Human-crafted MCQs in Programming Education.* ACE. arXiv:2312.03173
- Feng et al. (2024). *Exploring Automated Distractor Generation for Math Multiple-choice Questions via Large Language Models.* Findings of NAACL. doi:10.18653/v1/2024.findings-naacl.193
- Fernandez et al. (2024). *DiVERT: Distractor Generation with Variational Errors Represented as Text.* EMNLP. https://aclanthology.org/2024.emnlp-main.512
- Haladyna, Downing, Rodriguez (2002). *A Review of Multiple-Choice Item-Writing Guidelines for Classroom Assessment.* Applied Measurement in Education 15(3):309-333. doi:10.1207/S15324818AME1503_5 (source secondaire)
- Kaushik, Lipton (2018). *How Much Reading Does Reading Comprehension Require?* EMNLP. https://aclanthology.org/D18-1546
- Karch et al. (2025). arXiv:2502.13691 (QCM générés par GPT-4o, réponse sans contexte)
- Law et al. (2025). *BMC Medical Education* 25:208. https://pmc.ncbi.nlm.nih.gov/articles/PMC11806894/
- Lee, Kim, Jo (2025). ACL. doi:10.18653/v1/2025.acl-long.1154
- Liusie, Raina, Gales (2023). *"World Knowledge" in Multiple Choice Reading Comprehension.* FEVER workshop. https://aclanthology.org/2023.fever-1.5
- Moore, Costello, Nguyen, Stamper (2024). *An Automatic Question Usability Evaluation Toolkit* (SAQUET). AIED. arXiv:2405.20529
- NBME (2016). *Constructing Written Test Questions for the Basic and Clinical Sciences*, 4e éd., Paniagua et Swygert (dir.)
- Rodriguez (2005). *Three Options Are Optimal for Multiple-Choice Items.* Educational Measurement: Issues and Practice 24(2):3-13. doi:10.1111/j.1745-3992.2005.00006.x (source secondaire)
- Säuberli, Clematide (2024). READI@LREC-COLING. https://aclanthology.org/2024.readi-1.3
- Tarrant, Ware, Mohammed (2009). *An assessment of functioning and non-functioning distractors.* BMC Medical Education 9:40. doi:10.1186/1472-6920-9-40
- Wang et al. (2024). *MMLU-Pro.* arXiv:2406.01574
- Yue et al. (2025). *MMMU-Pro.* ACL. https://aclanthology.org/2025.acl-long.736
