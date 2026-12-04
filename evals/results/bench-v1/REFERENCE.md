# Référence du benchmark v1 (2026-12-03)

> **État au 2026-12-04** : dépassé — ces chiffres ne servent plus de base de comparaison : la lecture des PDF a changé deux fois depuis (structure des lignes, puis OCR). La référence `dev` actuelle est [`runs/2026-12-04_dev_f6d0da0a_nojudge-3.md`](runs/2026-12-04_dev_f6d0da0a_nojudge-3.md), marquée « Réf. » dans [`HISTORY.md`](HISTORY.md) (encadré ci-dessous). La description de la référence d'annotation et les ordres de grandeur du bruit (§2) restent valables.

Première mesure sur le benchmark figé `bench-v1` 1.0.0 (33 documents, 364 questions demandées), avec la configuration par défaut `4627ea8a` : génération `anthropic/claude-haiku-5.5`, vérification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`. Le juge n'a pas tourné : il n'est pas encore calibré.

> **Référence `dev` actuelle (2026-12-04)** : `2026-12-04_dev_f6d0da0a_nojudge-3`, configuration `f6d0da0a` (OCR des pages sans texte, cache de prompt de la génération actif par défaut). Elle remplace, pour les comparaisons `dev`, tous les runs faits avant l'OCR, dont ceux de cette page et `243cce92`, car le texte lu de `dinum-fr-guide-ia-agents` a changé. `quality compare` refuse le premier run `f6d0da0a` ; pour les runs plus anciens, qui n'épinglent pas leur texte, il ne fait qu'avertir : ne pas les comparer quand même. Résumé et comparaison avec le run du cache de prompt : en tête de `runs/2026-12-04_dev_f6d0da0a_nojudge-3.md`. Le run `full` de cette page reste dans l'historique, mais ne sert plus de base pour le code actuel.

> **Ingestion modifiée le 2026-12-04** : les PDF gardent désormais leurs retours à la ligne (listes, titres, paragraphes ; DESIGN 0.23, §4.3). Les runs de cette page lisent l'ancien texte, aplati : un run fait après ce changement ne se compare pas à eux. Refaire une référence avant. Premier run `dev` sur le nouveau texte : `2026-12-04_dev_243cce92_nojudge-3` (configuration `243cce92`), base des prochaines comparaisons `dev` de cette configuration.

## En bref

- **Ce que ça change pour le produit** : QuizTonic a désormais une base fixe. Un changement de prompt, de modèle ou de réglage se mesure contre ces chiffres, sur les mêmes documents. Et on sait quelle taille d'écart n'est que du hasard.
- **Le résultat** :
  - 359 questions livrées sur 364 demandées (99 %), chacune avec une citation retrouvée dans le document ;
  - une question sur trois est refaite après un premier refus du vérifieur ;
  - environ 0,003 $ par question, soit 1 $ pour tout le benchmark.
- **Aucune différence visible** entre les documents qui ont servi au réglage et ceux jamais vus (99 % et 98 % livrés), ni entre le français et l'anglais.
- **Les questions manquantes viennent toutes du délai de 2 minutes par document.** Il est atteint au hasard sur 2 à 4 documents par run, d'un run à l'autre pas les mêmes. Le pire temps courant (p95) est d'environ 115 s par document, au-dessus de la cible de 90 s du PRD. Mais les documents du benchmark demandent jusqu'à 20 questions, contre 10 pour le quiz de référence de la cible.
- **Le bruit d'un run à l'autre**, mesuré sur trois runs identiques du jeu `dev` :
  - la livraison varie de 96 à 99 % ;
  - le rejet au premier essai de 31 à 37 %.
  
  Un écart plus petit que ça, sur un seul run, ne prouve rien.
- **Composants** : le vérifieur attrape toutes les erreurs de clé plantées (38 sur 38) et tous les distracteurs vrais (76 sur 76), mais presque aucun passage cité remplacé par son voisin (9 sur 38). Sans lire le document, un modèle trouve la bonne réponse de 4 questions sur 5 (38 % sur les cours aux faits inventés) : les questions testent souvent le bon sens plus que la lecture.
- **Le vérifieur sur des questions corrigées par des humains** (Belebele, 200 questions publiques) : avec la règle actuelle, il rejette plus d'une bonne question sur trois, surtout parce qu'une mauvaise réponse reste « indéterminable » ; avec la règle (b), 13 % seulement. Les mauvaises clés glissées exprès restent presque toutes attrapées (99 % puis 98 %).
- **La référence d'annotation, faite par des modèles, sans contrôle humain** : Claude au raisonnement poussé et Mistral Large étiquettent les 220 questions à annoter ; un arbitrage tranche les 14 désaccords, marqués « confiance basse ». Selon cette référence, les questions livrées sont presque toutes saines (2 % de défauts). La règle (b) livrerait une soixantaine de questions de plus avec le même taux (1 sur 60), avec son garde-fou : le solveur à l'aveugle, d'une autre famille, qui relit la question sans la clé (§3.3).
- **À quel point s'y fier** : sur 200 questions Belebele corrigées par des personnes, Claude trouve la bonne réponse 97,5 % du temps. Mais il est sévère : il verrait un défaut dans près d'une bonne question sur cinq (une sur quinze avec la règle b). L'arbitrage a donné raison à Claude 14 fois sur 14, et c'est lui-même un Claude.
- **Dépense** : 2,74 $ en tout : 2,44 $ pour les runs et les composants, 0,30 $ pour Mistral Large. Les étiquettes de Claude passent par Claude Code, hors OpenRouter.
- **Ce qui reste à décider** : la règle (b), qui a maintenant des chiffres pour elle (§3.6) ; les questions inversées (« Laquelle n'est pas… », §3.5) ; le critère du vérifieur et du juge (stratégie, §6), puis le calibrage du juge sur la référence, environ 2 $ ; facultatif, une dizaine de questions vérifiées par une personne.

## 1. Les runs

| Run | Niveau | Livrées | Rejet au 1er essai | Couverture | $/question | p95 | Dépense |
|---|---|---|---|---|---|---|---|
| `2026-12-03_full_4627ea8a_nojudge` (référence) | `full` (33 documents) | 359/364 (98,6 %) | 30,2 % | 91,7 % | 0,0029 | 114 s | 1,043 $ |
| `2026-12-03_dev_4627ea8a_nojudge_r1` | `dev` (16 documents) | 180/182 (98,9 %) | 33,8 % | 88,6 % | 0,0028 | 111 s | 0,512 $ |
| `2026-12-03_dev_4627ea8a_nojudge_r2` | `dev` | 174/182 (95,6 %) | 34,7 % | 88,5 % | 0,0029 | 115 s | 0,505 $ |

Le rejet au premier essai de ce tableau est la moyenne par document ; compté sur l'ensemble des questions, il vaut 32,7 %, 34,6 % et 36,8 % (c'est ce compte qu'utilisent les sections 2 et 3.3).

Le run de référence lit le jeu `test` une fois (raison : « Référence v1 : configuration par défaut (4627ea8a), avant annotation ») : il en reste 2 pour la version 1.0.0. Détail par document et par motif de rejet : les rapports dans `runs/`.

Taux par strate du run de référence (intervalles de Wilson, optimistes car ils ignorent la corrélation entre questions d'un même document) :

| Strate | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| `dev` | 16 | 180/182 (99 %, 96-100 %) | 31 % | 93 % |
| `test` | 17 | 179/182 (98 %, 95-99 %) | 34 % | 91 % |
| français | 25 | 270/272 (99 %, 97-100 %) | 33 % | 93 % |
| anglais | 8 | 89/92 (97 %, 91-99 %) | 33 % | 88 % |
| C0 (connu des modèles) à C3 (postérieur) | 7 / 8 / 11 / 7 | 98 / 99 / 100 / 97 % | 20 / 35 / 31 / 41 % | 87 / 91 / 95 / 93 % |

Le rejet au premier essai monte avec la difficulté : 24 % en facile, 32 % en moyen, 48 % en difficile. En difficile, plus de la moitié des refus (50 sur 85) portent sur la difficulté elle-même (`difficulty_matches`).

## 2. Le bruit d'un run à l'autre

Le jeu `dev` a tourné trois fois avec la même configuration et les mêmes plans (graine 12) : dans le run de référence, puis seul deux fois.

| Observation du jeu `dev` | Livrées | Rejet au 1er essai (toutes questions) | Couverture moyenne | Documents incomplets (délai) |
|---|---|---|---|---|
| run de référence | 180/182 | 31,3 % | 92,8 % | 2 |
| `dev_r1` | 180/182 | 34,6 % | 88,6 % | 2 |
| `dev_r2` | 174/182 | 36,8 % | 88,5 % | 4 |

Comparaison appariée par document de `dev_r1` et `dev_r2` (`quiztonic bench compare`, 16 documents) :

| Métrique | Écart | IC 95 % (t) | Seuil du manifeste | Verdict |
|---|---|---|---|---|
| Livraison | -2,0 pt | -6,1 à +2,1 pt | 3 pt | stable |
| Couverture | -0,1 pt | -6,1 à +5,9 pt | 5 pt | stable |
| Rejet au 1er essai | +1,0 pt | -9,1 à +11,1 pt | 5 pt | stable |
| Coût par question | 0,0000 $ | ±0,0004 $ | 0,0003 $ | stable |
| Latence | +17,9 s | -3,5 à +39,4 s | 13,6 s | à confirmer |

Lecture :
- **Deux runs identiques ne passent pas toujours les mêmes seuils.** `dev_r2` livre 95,6 %, juste au-dessus du seuil dur de 95 %. Il compte 17 appels refusés pour délai dépassé, contre 2 dans `dev_r1` : c'est la lenteur du fournisseur, pas le contenu.
- **Le rejet au premier essai est la métrique la plus bruitée** : un intervalle de ±10 points sur 16 documents. Pour conclure sur un écart de 5 points, il faut trois runs par côté (stratégie, §4).
- **La latence varie d'un run à l'autre** : le seuil de 13,6 s est franchi entre deux runs identiques.

## 3. Composants

Rejeux sur les questions du run de référence, sans nouvelle génération. Rapports : `components/`.

### 3.1 Les questions se devinent-elles sans le document ?

`openai/gpt-oss-120b` répond à chacune des 359 questions livrées sans le document, avec seulement l'énoncé et les options mélangées (`quiztonic answer-check`, 0,065 $).

| Documents | Questions | Bonnes réponses sans le document |
|---|---|---|
| Réels (30 documents) | 330 | 80 % |
| Aux faits inventés (3 cours `fiction`) | 29 | 38 % |
| Jeu `dev` / jeu `test` | 180 / 179 | 77 % / 77 % |
| C0 (connus des modèles) / C1 / C2 / C3 (postérieurs) | 65 / 79 / 108 / 107 | 66 % / 75 % / 85 % / 77 % |
| Réponse unique / réponses multiples | 253 / 106 | 83 % / 61 % |

Le hasard donne 25 % pour une réponse unique à 4 options, et moins pour les réponses multiples.

Lecture :
- **Quatre questions sur cinq se résolvent sans lire le document.** Ce n'est pas que de la mémoire : les documents postérieurs aux modèles (C3) se devinent presque autant (77 %) que les autres. Le bon sens et la vraisemblance des options suffisent souvent.
- **Les faits inventés donnent le plancher** : 38 %, au-dessus du hasard. Même là, une partie des questions se devine aux indices de formulation.
- **Une piste, pas une conclusion** : le vérifieur exige que le document prouve chaque distracteur faux. Il pousse donc vers des distracteurs faciles à écarter. Le juge, une fois calibré, et l'annotation diront si c'est un défaut de qualité ou le prix de la fiabilité.
- **La bonne réponse la plus longue n'aide pas** : 78 % de réussite quand elle l'est, 88 % quand elle ne l'est pas.
- **Les questions difficiles à plusieurs passages** se résolvent avec un seul passage dans 60 cas sur 69, comme sur `mini`.

### 3.2 Les preuves que reçoit le vérifieur

Pour chaque option, le vérifieur reçoit les 3 passages les plus proches de « énoncé + option », en plus des passages cités (`quiztonic retrieval-check`, 0,013 $).

| Méthode | k | Passages cités retrouvés | Questions dont toutes les citations sont retrouvées |
|---|---|---|---|
| dense (production) | 3 | 87 % | 83 % |
| dense | 8 | 97 % | 94 % |
| hybride | 3 | 93 % | 89 % |

Même constat que sur les suites longues le 2026-12-02 (`evals/results/RETRIEVAL.md`) : la recherche seule rate une citation sur huit, mais le vérifieur reçoit toujours les passages cités à part. Les citations des candidates rejetées sur la clé sont à peine moins bien retrouvées que celles des questions livrées (85 % contre 87 %) : les preuves manquées n'expliquent pas l'essentiel des rejets.

### 3.3 La règle des options indéterminables

65 candidates ont été rejetées uniquement parce qu'une option était indéterminable d'après les preuves. Un solveur à l'aveugle d'une autre famille (`deepseek/deepseek-v4-flash-0731`, `quiztonic blind-solve`, 0,035 $) les relit sans le verdict du vérifieur : pour 60 sur 64 jugées (94 %), il ne trouve aucune option défendable hors de la clé. Avec la règle (b) de `evals/results/UNDETERMINED.md`, ces 60 questions seraient livrées. C'est cohérent avec la mesure faite sur les suites `mini` et `long` (même rapport).

Sur les mêmes verdicts, recalcul hors ligne des règles (`quiztonic key-rules`, gratuit) :

| Règle | Rejet au 1er essai | Livrées | Coût par question livrée |
|---|---|---|---|
| actuelle (stricte) | 32,7 % | 359 | 0,00291 $ |
| (a) indéterminable accepté | 20,9 % | 363 | 0,00248 $ |
| (b) (a) + solveur à l'aveugle | 21,7 % | 363 | 0,00256 $ |

Sur le benchmark, la règle (b) ferait donc baisser le rejet au premier essai de 11 points et le coût par question de 12 %, comme sur les suites `mini`, `fiction` et `long`. La décision appartient au rapport `UNDETERMINED.md` ; le benchmark la confirme sur des documents plus variés.

### 3.4 Le vérifieur attrape-t-il les défauts graves ?

On plante des défauts connus dans 160 questions livrées, puis on les fait revérifier par le vérifieur de production (`quiztonic replay-verifier --plant`, 0,096 $, 8 appels en erreur de délai).

| Défaut planté | Questions jugées | Rejetées |
|---|---|---|
| La clé désigne un distracteur | 38 | 38 (100 %) |
| Une seconde option vraie, citée | 39 | 39 (100 %) |
| Une seconde option vraie, non citée | 37 | 37 (100 %) |
| Le passage cité remplacé par son voisin | 38 | 9 (24 %) |

Lecture :
- **Les erreurs de clé et les distracteurs vrais sont tous attrapés**, sur des documents de droit, de médecine ou de mathématiques comme sur `mini`.
- **Un passage cité remplacé par son voisin passe presque toujours**, comme le 2026-12-02 (`evals/results/BENCHMARK.md`). C'est une borne basse : le voisin chevauche le passage d'origine et dit souvent la même chose. En production, un extrait absent de son passage est rejeté avant le vérifieur (`citation_not_found`, 24 cas dans le run de référence). Le cas restant, un extrait présent mais insuffisant, n'est mesuré par rien ; l'annotation humaine le couvrira (« les passages cités justifient-ils la clé ? »).

### 3.5 Le vérifieur sur des questions corrigées par des humains (Belebele)

200 questions de lecture publiques (100 en français, les mêmes en anglais), dont la bonne réponse a été vérifiée par des humains. Chacune est vérifiée telle quelle, puis avec une mauvaise clé glissée exprès (`quiztonic bench belebele`, 400 vérifications, 0,16 $ ; rapport `components/2026-12-03_belebele_bench-v1_openai-gpt-oss-120b_c85f3220.md`). Le vérifieur reçoit le passage entier : la mesure porte sur sa lecture, pas sur la recherche des preuves.

| Sur les questions affirmatives | Règle actuelle | Règle (b) |
|---|---|---|
| Bonne clé confirmée (139 questions) | 64 % [56 ; 72] | 87 % [80 ; 92] |
| Mauvaise clé détectée (141 questions) | 99 % [96 ; 100] | 98 % [94 ; 99] |

- **La règle actuelle rejette plus d'une bonne question sur trois.** La cause principale : une mauvaise réponse reste « indéterminable » (29 % des questions), parce qu'un passage court ne dit pas toujours en toutes lettres qu'elle est fausse. La règle (b) récupère 23 points de bonnes clés et ne laisse passer que 2 mauvaises clés de plus sur 192. C'est la confirmation, sur des questions écrites par des humains, de la mesure faite sur les suites (§3.3).
- **Restent 13 % de bonnes clés rejetées avec la règle (b)** : la clé jugée fausse (5 %) ou indéterminable (3 %), ou une autre option jugée vraie (9 %).
- **Le français fait un peu moins bien que l'anglais** sur les mêmes questions (78 % contre 86 % avec la règle b ; clé jugée fausse 12 % contre 4 %). Les intervalles se recouvrent, et les traductions de Belebele reformulent parfois : à confirmer.
- **Les questions inversées n'ont pas de règle.** Pour « Laquelle n'est pas… » ou « le moins probable » (26 questions sur 100), la bonne réponse est une affirmation fausse. Le vérifieur, qui juge si chaque option est vraie, n'en confirme que 48 % (68 % avec la règle b), et donne parfois des verdicts opposés en français et en anglais sur la même question. Le guide d'annotation, lui, en ferait des défauts (§4 et §7 du guide). Le générateur en écrit rarement (2 des 359 questions livrées du run de référence), mais rien ne l'interdit. **À décider** : interdire ces questions à la génération, ou définir « correcte » comme « bonne réponse à la question » dans le vérifieur et le guide.
- 19 vérifications sur 400 (5 %) ont dépassé le délai d'un appel et sont exclues des taux.

### 3.6 La référence d'annotation : Claude, Mistral et un arbitrage

Depuis la version 1.2.0, la référence du vérifieur est faite par des modèles, sans contrôle humain (décision du 2026-12-03 ; guide d'annotation, §10). Sur les 220 questions du composant vérifieur :

1. **Claude** (Opus 5.5, raisonnement poussé) étiquette chaque option à l'aveugle, sans la clé ni le verdict, une instance par lot de documents, avec une justification qui cite les lignes du document (`components/verifier/labels-claude-high.json`). Il confirme sa première passe de 1.1.0 (`labels-claude.json`) sur 99 % des options ; sur le verdict de défaut, kappa 0,80.
2. **Mistral Large** (`mistralai/mistral-large-2512`, autre famille) fait de même, un appel par document (`labels-mistral-large.json`, `quiztonic bench annotate-llm`, 0,30 $).
3. **Les 14 questions où leurs verdicts divergent** sont arbitrées par Claude au raisonnement maximal, qui relit le document et les deux justifications sous les noms A et B, dans un ordre tiré au hasard (`labels-arbitration.json`).
4. **`labels-final.json`** applique la règle fixée d'avance (`evals.bench.annotate.reference_labels`) : 204 questions en confiance haute, 2 en confiance moyenne, 14 en confiance basse.

| Claude et Mistral, sur 220 questions | Valeur |
|---|---|
| Étiquettes d'options identiques | 98 % (kappa 0,96) |
| Même verdict de défaut | 94 %, mais kappa 0,19 |
| Défauts vus | Claude 12, Mistral 6, dont 2 en commun |
| Arbitrage | du côté de Claude 14 fois sur 14 |

- **Les deux modèles lisent presque pareil, mais ne signalent pas les mêmes défauts.** Les défauts sont rares (5 %) : une option lue différemment suffit à faire diverger le verdict, d'où un kappa faible malgré 94 % d'accord. Claude est le plus sévère.
- **L'arbitrage a toujours donné raison à Claude.** Il ne savait pas quelle justification venait de qui, mais c'est un Claude : il a pu reconnaître sa façon de raisonner. Là où l'arbitre l'a noté, la justification retenue était celle qui citait les lignes exactes du document ; Mistral a au moins une fois cité un passage qui n'existe pas (`v1-h-0094`). Conséquence : le second avis n'a changé aucun verdict final ; il désigne les 14 cas discutables, à vérifier en premier si une personne relit un jour.

| Verdict du vérifieur | Questions | Défauts selon la référence |
|---|---|---|
| Livrées | 115 | 2 (2 %) |
| Rejetées seulement pour une option indéterminable (cas de la règle b) | 65 | 6 (9 %) |
| Rejetées sur la clé, option contestée | 39 | 4 (10 %) |
| Rejetées sur un autre critère | 1 | 0 |

- **Le vérifieur arrête 10 des 12 défauts** (83 % [55 ; 95]), **mais ne garde que 54 % des questions saines** [48 ; 61] de l'échantillon. Le tirage sur-représente les rejets (la moitié des questions) : ces taux ne sont pas ceux du produit. Par lot : lot « humain » 7 défauts sur 110, 6 arrêtés, 57 % des saines gardées ; lot LLM 5 défauts, 4 arrêtés, 51 %.
- **Le coût de la règle (b) est faible.** Sur les 65 cas, le solveur à l'aveugle en laisse passer 60, dont 1 défectueuse (2 %) : le même taux que les questions livrées aujourd'hui. Il arrête 4 des 6 défauts, en laisse passer 1, et le dernier n'a pas pu être évalué. La première passe de Claude en comptait 4 sur 60 (7 %).
- **35 des 39 questions rejetées pour une clé contestée paraissent saines à la référence.** Le vérifieur est sans doute trop sévère sur ces cas ; le biais de famille (Claude juge des questions écrites par un Claude) peut aussi jouer.

### 3.7 À quel point se fier à Claude : Belebele

Claude a étiqueté à l'aveugle, avec le même guide, les 200 questions Belebele dont la réponse a été vérifiée par des personnes (`quiztonic bench belebele-labels` ; rapport `components/2026-12-03_belebele-labels_bench-v1_claude-opus-5.5@high_c85f3220.md`).

- **Il trouve la bonne réponse 195 fois sur 200** (97,5 % [94 ; 99]) : 98 % sur les questions affirmatives, 96 % sur les inversées.
- **Il est sévère.** Sur les 148 questions affirmatives, il ne voit aucun défaut dans 82 % [75 ; 87] des cas : le reste, il le signalerait à tort, surtout pour une mauvaise réponse qu'il juge indéterminable. Avec la règle (b) : 93 % [88 ; 96]. Il juge fausse la clé humaine 7 fois (5 %).
- **Ce que ça dit de la référence** : Claude se trompe rarement sur la bonne réponse, et ses erreurs vont surtout dans le sens de la sévérité. La référence compte donc plus probablement quelques faux défauts qu'elle n'en oublie. Belebele a des passages courts, publics depuis 2023 : c'est une indication, pas une garantie sur un document de 80 pages.
- Mistral n'a pas été mesuré sur Belebele (environ 0,3 $ de plus, hors budget).

## 4. Autres constats

- **Page de garde de HAL** : aucune des 126 questions livrées sur les 12 PDF de HAL et DUMAS ne cite la première page. Aucune question sur `ec-fr-etat-union-2026` ne cite les contacts presse. Détail : `docs/research/AUDIT_BENCHMARK_V1.md`, §5.1.
- **Position de la bonne réponse** : dans le benchmark, la bonne réponse unique est en B dans 35 % des cas, au lieu de 25 %. C'est un effet de la graine fixe : l'assemblage mélange les options avec `seed:options:<créneau>`, et tous les documents partagent la graine 12, donc les mêmes créneaux. En production, la graine est tirée au hasard à chaque requête. La métrique « position » du benchmark ne mesure donc pas le produit ; la métrique « bonne réponse la plus longue » (43 %), si.
- **LangSmith** : la limite mensuelle de traces du compte (5 371) est dépassée pendant les runs `dev`. Les rapports versionnés sont complets ; les expériences LangSmith de ces deux runs ne le sont pas.

## 5. Dépense

| Mesure | Commande | Dépense |
|---|---|---|
| Run de référence `full` | `bench run --tier full` | 1,043 $ |
| Deux runs `dev` | `bench run --tier dev --repeat 2` | 1,017 $ |
| Défauts plantés | `replay-verifier --plant …` | 0,096 $ |
| Test de réponse | `answer-check` | 0,065 $ |
| Solveur à l'aveugle | `blind-solve` | 0,035 $ |
| Rappel des preuves | `retrieval-check` | 0,013 $ |
| Règles de clé | `key-rules` | 0 $ |
| Belebele (essai de 20 vérifications, puis 400) | `bench belebele` | 0,168 $ |
| Étiquettes de Claude (deux passes, arbitrage, Belebele) | sous-agents Claude Code, hors OpenRouter | 0 $ |
| Second avis Mistral Large | `bench annotate-llm` | 0,298 $ |
| **Total** | | **2,74 $** |

Budget approuvé : option A, environ 2,2 $ (2,5 $ au plus), puis environ 2,85 $ avec la référence d'annotation (nouvel accord au-delà de 3 $). Le calibrage du juge (environ 2 $) attend un nouvel accord. Les sous-agents Claude ont consommé environ 2,4 millions de jetons du forfait Claude Code de Baptiste (11 pour l'étiquetage, 3 pour l'arbitrage).
