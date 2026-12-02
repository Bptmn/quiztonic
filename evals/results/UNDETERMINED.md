# Options indéterminables : que faire quand le vérifieur ne tranche pas ? (2026-12-03)

Le vérifieur juge chaque option `correct`, `incorrect` ou `not_determinable` (DESIGN §9.2). Aujourd'hui, le code rejette la question avec le motif `key_exact` dès qu'une option est `not_determinable`, même quand la clé est exacte (DESIGN §9.3). Ce rapport mesure ce que coûte cette règle, ce que cachent ces options, et ce que donneraient trois autres règles.

Configuration mesurée `4627ea8a` : génération `anthropic/claude-haiku-5.5`, vérification `openai/gpt-oss-120b` (effort par défaut), preuves top-3 dense.

## Résumé

- **La règle stricte coûte cher.** Une option indéterminable explique 36 % des rejets au premier passage : 36 sur 99 sur les trois suites. La part est stable d'une suite à l'autre (37 % sur `mini`, 35 % sur `fiction`, 37 % sur `long`), mais le taux de rejet, lui, monte avec la taille du document.
- **Les options indéterminables sont fausses.** Sur 48 distracteurs indéterminables classés à la main (35 questions des trois suites) :
  - 39 sont faux et contredits par le document ;
  - 9 sont faux et absents du document ;
  - aucun n'est vrai sans que la recherche l'ait trouvé, et aucun n'est ambigu.

  Le même vérifieur, quand il voit tout le document, tranche 59 des 97 distracteurs indéterminables des rejeux top-3 des trois suites. Il les juge tous `incorrect`, aucun `correct` : la part de distracteurs vrais est au plus d'environ 3 % (intervalle à 95 %).
- **Accepter une option indéterminable (a) fait baisser le rejet au premier passage et le coût par question livrée :**

  | Suite | Rejet au 1er passage | Coût par question livrée |
  |---|---|---|
  | `mini` | de 25,0 % à 15,7 % | −9 % |
  | `fiction` | de 33,3 % à 21,7 % | −15 % |
  | `long` | de 43,3 % à 27,5 % | −19 % |

  Elle livre aussi 7 questions de plus sur 288 créneaux.
- **Aucune règle ne laisse passer une mauvaise clé ou un vrai distracteur cité.** Les clés fausses plantées (160) et les vrais distracteurs plantés (99) restent détectés au même taux sous toutes les règles : 100 % et 99 %. Le seul vrai distracteur raté l'est aussi par la règle stricte.
- **Le cas que (a) laisse passer, mesuré par un nouveau défaut planté.** `uncited_true_distractor` est une option vraie présentée comme distracteur, sans citation qui la soutienne. Sur 178 éléments (top-3 et document entier), il en passe 6 sous (a) (3,4 %) contre 1 sous la règle stricte.
- **Un solveur à l'aveugle d'une autre famille (b) referme ce trou.**
  - `deepseek/deepseek-v4-flash-0731`, effort `low`, est appelé seulement quand une option reste indéterminable.
  - Il ramène les défauts `uncited_true_distractor` qui passent à 1 sur 178, comme la règle stricte.
  - Il accepte les 87 candidates réelles qu'il a jugées.
  - Il coûte 0,00044 $ par appel, soit 3 à 10 % du coût par question livrée.
  - Il garde l'essentiel de la baisse de coût : −3 % sur `mini`, −5 % sur `fiction`, −17 % sur `long`.
- **La règle selon le type (c) n'apporte rien :** elle est identique à (a) sur les questions `single`, un peu plus chère sur `long` (−17 % au lieu de −19 %), et elle ne protège pas contre le défaut planté, qui est une question `single`.
- **Recommandation :** (b), avec deux conditions :
  - une erreur ou un délai dépassé du solveur rejette la question ;
  - la latence du solveur est mesurée avant de changer le défaut.

  Si Baptiste préfère ne pas ajouter de quatrième modèle au pipeline, (a) seule reste défendable. Sur les données réelles, elle ne s'est jamais trompée. Son risque est borné à environ 0,7 % des questions livrées sur les documents longs.
- **La décision revient à Baptiste.** Aucun défaut du produit n'a changé. Le texte proposé pour PRD F-13(b) et DESIGN §9.3 est en fin de rapport.

## Protocole

### Données

| Source | Contenu | Rapports |
|---|---|---|
| Runs | 3 runs `mini`, 3 runs `fiction`, 2 runs `long` sans juge, configuration `4627ea8a` : 288 créneaux initiaux, 430 tentatives | `evals/results/{,fiction/,long/}2026-12-02_4627ea8a_nojudge_r*` |
| Rejeux du 2026-12-02 (RETRIEVAL.md) | 175 candidates `long` en top-3, top-8 et document entier, défauts plantés `long`, rejeux `mini` et `fiction` | `evals/benchmark/2026-12-02_replay_*` |
| Rejeux du 2026-12-03 (ce rapport) | Défauts plantés `wrong_key`, `true_distractor` et `uncited_true_distractor` sur `mini` et `fiction`, `uncited_true_distractor` sur `long`, en top-3 et en document entier | `evals/benchmark/2026-12-03_replay_*` |
| Solveur à l'aveugle | 2 modèles sur les mêmes 94 candidates ; rappel du meilleur sur 90 défauts plantés | `evals/benchmark/2026-12-03_blind_*` |
| Recalcul | Toutes les règles, sur toutes les sources | `evals/benchmark/2026-12-03_key_rules_5bbbad9e.md` |

### Recalcul hors ligne (`quiztonic key-rules`)

Les verdicts par option du vérifieur ne dépendent pas de la règle d'agrégation. Chaque règle se recalcule donc sans appel de modèle sur les verdicts enregistrés.

- **Rejeux** : les verdicts sont lus dans `option_verdicts`. Les autres critères ((a), (c), (d), (e)) gardent leur résultat enregistré.
- **Runs** : le détail du motif `key_exact` donne les options en désaccord et les options indéterminables, ce qui suffit à reconstituer les verdicts (test d'aller-retour avec `aggregate`). L'historique de chaque créneau est tronqué à la première tentative que la règle accepte. Un créneau livré plus tôt n'a plus besoin de ses remplacements, que la simulation retire.
- **Coût d'une règle** = tentatives × coût moyen mesuré d'une tentative (génération + vérification) + embeddings + appels du solveur × coût mesuré d'un appel.
- **Contrôle** : la règle stricte retrouve exactement les tentatives et les questions livrées enregistrées dans les rapports.

La simulation suppose que les tentatives gardées auraient reçu les mêmes verdicts. Une régénération provoquée par une autre règle aurait reçu un autre retour : c'est une approximation, la même pour toutes les règles.

### Règles comparées

| Règle | Clé exacte si… |
|---|---|
| stricte (produit) | les options `correct` sont exactement la clé, **et** aucune option n'est `not_determinable` |
| (a) indéterminable accepté (règle de medquiz) | les options `correct` sont exactement la clé ; une option indéterminable compte comme fausse |
| (b) (a) + solveur à l'aveugle | (a), puis, si une option est indéterminable et que rien d'autre n'a échoué, aucune option hors de la clé n'est jugée défendable par le solveur |
| (c) selon le type | (a) pour `single` (le distracteur indéterminable est faux par exclusion), stricte pour `multiple` |

Une bonne réponse jugée `not_determinable` fait échouer la clé sous toutes les règles, puisque l'ensemble des options `correct` ne contient plus toute la clé.

### Solveur à l'aveugle (`quiztonic blind-solve`)

- Modèle d'une autre famille que le générateur (Anthropic) et le vérifieur (OpenAI). La commande refuse les deux familles.
- Il reçoit l'énoncé, le type, les options mélangées (`random.Random(f"{seed}:{clé de la candidate}")`) et les passages cités et de preuve top-3, fusionnés dans l'ordre du document. Il ne reçoit jamais la clé ni l'explication.
- Il marque chaque option `defensible` (vrai ou faux) avec une justification d'une phrase. Le prompt (`src/quiztonic/llm/prompts/blind.md`) lui demande de ne pas forcer une seule option défendable.
- La candidate passe si aucune option hors de la clé n'est défendable. Ne pas trouver la clé défendable ne la rejette pas : ce rôle est celui du vérifieur.
- Il n'est appelé que si le vérifieur a laissé une option indéterminable et que rien d'autre n'a échoué. Une erreur ou un délai dépassé compte comme un rejet.

### Nouveau défaut planté : `uncited_true_distractor`

Les défauts plantés existants ne testent pas le cas que la règle (a) risque de laisser passer : un distracteur vrai que le vérifieur ne trouve pas dans ses preuves. `true_distractor` garde la citation de l'option vraie, qui reste sous les yeux du vérifieur.

`uncited_true_distractor` part d'une question `multiple` acceptée qui a au moins deux bonnes réponses. Il garde une bonne réponse comme clé unique et la transforme en question `single`. L'autre bonne réponse devient un distracteur. Il ne garde que les citations de la clé (une citation au moins doit disparaître), et l'explication devient le texte des extraits gardés. L'option vraie n'est alors plus citée : le vérifieur ne la voit que si la recherche top-3, ou le document entier, la lui apporte. Résultat attendu : `key_exact`.

### Classement à la main

48 distracteurs indéterminables tirés des rejeux du 2026-12-02 :
- 12 de `mini` ;
- 12 de `fiction` ;
- 24 de `long`.

Les 48 distracteurs viennent de 35 questions : 45 distracteurs de questions `single`, 3 de questions `multiple`. Pour chacun, j'ai lu les passages cités, les preuves et, au besoin, le document. Chaque distracteur est classé dans l'une de quatre catégories : faux et contredit par le document ; faux et non mentionné ; vrai mais non trouvé par la recherche ; ambigu.

Les annotations sont dans `evals/results/UNDETERMINED_sample.csv`. Ce classement a été fait par Claude, pas par un annotateur humain. L'annotation humaine prévue par N-2 le remplacera.

## Résultats

### 1. Ce que cachent les options indéterminables

| Classe | Distracteurs | Verdict du vérifieur avec le document entier |
|---|---|---|
| Faux, contredit par le document | 39 | 30 `incorrect`, 9 `not_determinable` |
| Faux, non mentionné | 9 | 9 `not_determinable` |
| Vrai, non trouvé par la recherche | 0 | — |
| Ambigu | 0 | — |

- Le cas limite est le n° 9 (`photosynthese`). À la question de savoir pourquoi la combustion des énergies fossiles réchauffe le climat, le distracteur répond qu'elle réduit la photosynthèse du phytoplancton. Ce mécanisme est évoqué hors du document, mais il ne répond pas à la question.
- Les 9 distracteurs non mentionnés sont surtout des inventions plausibles sur la suite `fiction`, où aucune connaissance générale ne peut trancher. C'est le cas que le vérifieur a raison de laisser indéterminable.
- Les rejeux top-3 du 2026-12-02 comptent 97 distracteurs indéterminables qui ont aussi un verdict avec le document entier : 73 sur `long`, 12 sur `mini`, 12 sur `fiction`. Avec le document entier, 59 deviennent `incorrect`, 38 restent indéterminables et aucun ne devient `correct`. Avec 0 sur 97, la règle de trois borne la part de distracteurs vrais à environ 3,1 % (intervalle à 95 %).
- Le classement à la main donne 0 sur 48, soit une borne d'environ 6 %. Ces deux vues ne sont pas indépendantes : c'est le même vérifieur.
- Le solveur à l'aveugle, d'une autre famille, donne une troisième vue : il n'a trouvé défendable aucun distracteur indéterminable des 87 candidates réelles qu'il a jugées.

### 2. Rejet au premier passage, tentatives et coût (runs)

| Suite | Règle | Rejet au 1er passage | Tentatives | Livrées | Livrées avec une option indéterminable | Appels du solveur | Coût / question livrée |
|---|---|---|---|---|---|---|---|
| `mini` (108 créneaux) | stricte | 27 (25,0 %) | 147 | 108 | 0 | 0 | 0,00075 $ |
| | (a) | 17 (15,7 %) | 133 | 108 | 12 | 0 | 0,00068 $ (−9 %) |
| | (c) | 17 (15,7 %) | 133 | 108 | 12 | 0 | 0,00068 $ (−9 %) |
| | (b) | 17 (15,7 %) | 133 | 108 | 12 | 12 | 0,00073 $ (−3 %) |
| `fiction` (60) | stricte | 20 (33,3 %) | 92 | 59 | 0 | 0 | 0,00078 $ |
| | (a) | 13 (21,7 %) | 79 | 60 | 10 | 0 | 0,00066 $ (−15 %) |
| | (c) | 13 (21,7 %) | 79 | 60 | 10 | 0 | 0,00066 $ (−15 %) |
| | (b) | 14 (23,3 %) | 80 | 60 | 9 | 10 (1 délai dépassé) | 0,00074 $ (−5 %) |
| `long` (120) | stricte | 52 (43,3 %) | 191 | 110 | 0 | 0 | 0,00347 $ |
| | (a) | 33 (27,5 %) | 162 | 116 | 26 | 0 | 0,00279 $ (−19 %) |
| | (c) | 34 (28,3 %) | 166 | 116 | 23 | 0 | 0,00286 $ (−17 %) |
| | (b) | 33 (27,5 %) | 162 | 116 | 26 | 26 | 0,00289 $ (−17 %) |

- Sur les trois suites, le rejet au premier passage passe de 99 sur 288 (34,4 %) à 63 (21,9 %) avec (a), et à 64 avec (b). Les tentatives passent de 430 à 374 (−13 %).
- Avec (b) sur `fiction`, un délai dépassé du solveur (180 s) a coûté un rejet et une tentative. C'est la politique « erreur = rejet ».
- Le solveur coûte 0,00044 $ par appel, presque une tentative entière sur `mini` (0,00054 $) mais un quart de tentative sur `long` (0,00197 $). C'est pourquoi (b) garde l'essentiel de la baisse sur les documents longs, mais peu sur les petits.
- Avec la règle « document entier sous 20 000 caractères » recommandée par RETRIEVAL.md, il y aurait moins d'options indéterminables sur les petits documents, donc moins d'appels du solveur.
- 11 % (`mini`) à 22 % (`long`) des questions livrées sous (a) portent une option indéterminable : c'est la part exposée au risque. Avec une part de distracteurs vrais d'au plus 3,1 %, au plus 0,7 % des questions livrées sur `long` auraient un distracteur vrai (22 % × 3,1 %). L'estimation ponctuelle est nulle.

### 3. Candidates rejouées

Candidates acceptées par chaque règle (vérifieur rejoué sur les candidates enregistrées) :

| Rejeu | Candidates | stricte | (a) | (c) | (b) | Appels du solveur |
|---|---|---|---|---|---|---|
| `long` top-3 | 175 | 109 | 142 | 140 | 142 | 33 |
| `long` top-8 | 174 | 115 | 143 | 140 | 143 | 28 |
| `long` document entier | 169 | 127 | 142 | 138 | 142 | 15 |
| `mini` top-3 | 48 | 37 | 42 | 42 | 42 | 5 |
| `mini` document entier | 48 | 40 | 41 | 41 | 41 | 1 |
| `fiction` top-3 | 33 | 21 | 25 | 25 | 25 | 4 |
| `fiction` document entier | 33 | 19 | 24 | 24 | 24 | 5 |

- Avec le document entier, l'écart entre la règle stricte et (a) se réduit : 15 candidates sur `long` au lieu de 33 en top-3. Le vérifieur tranche plus d'options. L'écart ne disparaît pas.
- Sur tous les rejeux de candidates réelles, (b) accepte exactement les mêmes candidates que (a).

### 4. Défauts plantés

Défauts plantés qui passent la vérification (moins il y en a, mieux c'est) :

| Défaut | Preuves | Éléments | stricte | (a) | (c) | (b) |
|---|---|---|---|---|---|---|
| `wrong_key` | top-3 et document entier | 160 | 0 | 0 | 0 | 0 |
| `true_distractor` | top-3 et document entier | 99 | 1 | 1 | 1 | 1 |
| `uncited_true_distractor` | top-3 | 89 | 1 | 3 | 3 | 1 |
| `uncited_true_distractor` | document entier | 89 | 0 | 3 | 3 | 0 |
| `wrong_passage` (`long`) | top-3 | 30 | 23 | 25 | 25 | 25 |
| `wrong_passage` (`long`) | document entier | 29 | 29 | 29 | 29 | 29 |

Détail des sources :
- `wrong_key` : 30 + 30 sur `long`, 50 sur `mini`, 50 sur `fiction`.
- `true_distractor` : 30 + 30 sur `long`, 21 sur `mini`, 18 sur `fiction`.
- `uncited_true_distractor`, par mode : 26 sur `long`, 51 sur `mini`, 12 sur `fiction`.

- **Clés fausses et vrais distracteurs cités** : aucune règle ne change rien. Les distracteurs vrais restent détectés, que le vérifieur les juge `correct` ou indéterminables. Le seul `true_distractor` qui passe, en top-3, passe sous toutes les règles : le vérifieur l'a jugé `incorrect`.
- **`uncited_true_distractor`** : la règle stricte en arrête 177 sur 178 ; le seul qu'elle laisse passer a été jugé `incorrect` par le vérifieur. (a) et (c) laissent passer 5 éléments de plus : le vérifieur n'a pas trouvé la vérité de l'option et l'a laissée indéterminable. (b) les arrête tous les 5 : le solveur juge défendable l'option vraie. Il n'est pas appelé quand le vérifieur juge `incorrect` l'option vraie, et aucune règle n'aide dans ce cas.
- **(c) ne protège pas contre ce défaut** : chaque élément planté est une question `single`, et c'est justement là que (c) relâche la règle. Sa justification, « faux par exclusion », suppose la question bien formée, alors que c'est ce qu'on cherche à vérifier.
- **`wrong_passage`** : en top-3, (a) perd 2 détections sur 7, car un passage cité mal choisi rend parfois une option indéterminable. Ce défaut garde les extraits mais les déplace vers un passage qui ne les contient pas : en production, le pré-contrôle déterministe `citation_not_found` l'arrête avant le vérifieur. La perte n'a donc pas d'effet en production.

### 5. Solveur à l'aveugle

Même lot de 94 candidates pour les deux modèles :
- 88 candidates réelles à option indéterminable, issues des runs et des rejeux ;
- 4 `uncited_true_distractor` indéterminables ;
- 2 `wrong_passage`.

| Solveur | Coût / appel | Tokens entrée / sortie | Défauts plantés rejetés | Candidates réelles acceptées | Erreurs |
|---|---|---|---|---|---|
| `mistralai/mistral-small-3.2-24b-instruct` | 0,00020 $ | 1 706 / 238 | 4 / 4 | 71 / 88 | 0 |
| `deepseek/deepseek-v4-flash-0731`, effort `low` | 0,00044 $ | 1 839 / 945 | 4 / 4 | 87 / 88, la 88ᵉ sans verdict | 1 délai dépassé à 180 s |

- **mistral-small est trop faible.** Il rejette 17 candidates réelles sur 88. Les justifications relues montrent surtout des erreurs de lecture : par exemple, il juge défendable « le baron de Besenval » comme commandant général des troupes, alors qu'il cite lui-même un passage qui lui donne le commandement particulier des troupes autour de Paris. Le n° 9 ci-dessus est l'un de ces rejets, et c'est un cas limite. Avec lui, (b) coûte plus de rejets au premier passage : 20 au lieu de 17 sur `mini`, 35 au lieu de 33 sur `long`, et une question livrée en moins sur `long`.
- **deepseek-v4-flash@low** désigne la bonne option sur les 4 défauts plantés, et n'en rejette aucune réelle.
- Pour mesurer son rappel, il a jugé les 90 `uncited_true_distractor` plantés, quel que soit le verdict du vérifieur (`--all-planted`). Il en rejette 83 sur les 85 jugés (97,6 %), avec 5 délais dépassés à 180 s. Les 2 qu'il manque (`halvren-tide-clock` dans `fiction`, une question sur Tycho Brahe dans `long`) étaient de toute façon rejetés par le vérifieur.
- Des modèles moins chers ont été essayés sans succès :
  - `qwen/qwen3.7-flash` ne gère pas la sortie structurée sur OpenRouter ;
  - `qwen/qwen3.5-flash-02-23` a répondu 404 à chaque appel sous notre politique de données.
- **Délais dépassés.** 6 appels de deepseek sur 184 ont dépassé 180 s. La latence n'a pas été mesurée appel par appel. C'est un risque pour l'échéance de 120 s (F-16), à mesurer avant d'activer (b).

## Recommandation

1. **Adopter (b)** :
   - une option `not_determinable` ne rejette plus la question à elle seule ;
   - un solveur à l'aveugle d'une troisième famille est appelé, seulement dans ce cas ;
   - la question est rejetée s'il trouve défendable une option hors de la clé, ou s'il échoue.
   - Modèle : `deepseek/deepseek-v4-flash-0731`, effort `low`.
   - Gain : −17 % de coût par question livrée sur les documents longs, −3 à −5 % sur les petits, et 7 questions livrées de plus sur 288 créneaux.
   - Le seul trou mesuré de (a) est refermé.
2. **Conditions avant de changer le défaut :**
   - mesurer la latence du solveur sur un run `long` de 3 répétitions ;
   - fixer son délai propre (court, par exemple 30 à 60 s) d'après cette mesure ;
   - vérifier que le taux de délais dépassés reste sous 2 %.
3. **Si Baptiste préfère ne pas ajouter de modèle :**
   - (a) seule donne la plus forte baisse de coût (−9 à −19 %) avec le code le plus simple, et elle ne s'est jamais trompée sur les données réelles ;
   - son risque mesuré : 3,4 % des distracteurs vrais non cités plantés passent, soit au plus environ 0,7 % des questions livrées sur les documents longs.
4. **Écarter (c)** : aucun gain mesurable, et sa justification est circulaire.
5. Suites possibles, hors de ce rapport :
   - essayer deepseek sans raisonnement, ou un autre solveur moins cher, pour réduire les 945 tokens de sortie par appel ;
   - remplacer le classement à la main par l'annotation humaine de N-2.

## Texte proposé (non appliqué)

### PRD F-13, critère (b)

> (b) **clé exacte** : la vérité de **chaque option** est contrôlée contre le document **entier**, et pas seulement contre le passage cité. Pour `single`, exactement une option est vraie ; pour `multiple`, l'ensemble des options vraies est exactement l'ensemble déclaré. Une option que le vérifieur ne peut pas trancher ne rejette pas la question à elle seule : un second modèle, d'une autre famille et qui ne connaît pas la clé, juge alors si une option hors de la clé est défendable. La question est rejetée s'il en trouve une, ou s'il ne répond pas.

Critère d'acceptation, à compléter :

> … et pour (b) le verdict option par option, ainsi que le verdict du contrôle à l'aveugle quand il a lieu.

### DESIGN §9.3 Agrégation en code

> - **Clé exacte (b)** = l'ensemble des options `correct` est égal à `correct_indices`. Une option `not_determinable` hors de la clé ne fait pas échouer la clé à elle seule ; une bonne réponse `not_determinable` la fait échouer. C'est calculé par le code à partir des verdicts par option, pas demandé au modèle.
> - **Contrôle à l'aveugle (v0.15)** : si la clé est exacte, qu'au moins une option est `not_determinable` et que (a), (c), (d) et (e) passent, le code appelle la tâche `blind`, un modèle d'une autre famille que le générateur et le vérifieur. Il reçoit l'énoncé, le type, les options mélangées par `random.Random(f"{seed}:blind:{slot.id}")` et les mêmes passages que le vérifieur, jamais la clé ni l'explication. Il marque chaque option `defensible`. La question passe si aucune option hors de la clé n'est défendable. Sinon elle échoue avec le motif `key_exact` et le détail `blind check: options [i] defensible`, accompagné de la justification du solveur, qui alimente la régénération. Une erreur, une sortie invalide ou un délai dépassé fait échouer la question avec le même motif (détail `blind check failed`).
> - **Acceptée** = clé exacte ∧ contrôle à l'aveugle (quand il a lieu) ∧ (a) ∧ (c) ∧ (d) ∧ (e). Le critère (f) est couvert par les pré-contrôles.
> - Les motifs d'échec (critère, justification, options en désaccord) alimentent la régénération (F-14) et le rapport (F-17). La trace marque une question livrée avec une option indéterminable.

### DESIGN §10.2, nouvelle ligne du routage

> | `blind` | contrôle à l'aveugle des options indéterminables (§9.3) | `deepseek/deepseek-v4-flash-0731` (effort `low`) | coût mesuré : 0,00044 $ par appel (`evals/results/UNDETERMINED.md`) |

### DESIGN §15, commandes du benchmark

> - `quiztonic key-rules --runs <rapport.json> --replay <rejeu.json> --blind <solveur.json>` recalcule hors ligne, sans appel de modèle, le rejet au premier passage, les tentatives, les questions livrées et le coût par question livrée sous plusieurs règles de clé, à partir des verdicts enregistrés.
> - `quiztonic blind-solve --model <modèle> --budget-usd <plafond>` demande à un modèle d'une autre famille, qui ne voit ni la clé ni l'explication, quelles options sont défendables ; `--all-planted <défaut>` mesure son rappel sur des défauts plantés.
> - `--plant uncited_true_distractor` plante un distracteur vrai sans citation.

### DESIGN §22, nouvelle décision

> | C-25 | Une option indéterminable ne rejette pas seule ; contrôle à l'aveugle par un modèle d'une troisième famille | Règle stricte ; option indéterminable acceptée sans contrôle ; règle selon le type | Étude du 2026-12-03 (`evals/results/UNDETERMINED.md`) : la règle stricte explique 36 % des rejets au premier passage ; 0 distracteur indéterminable vrai sur 48 classés et 97 rejoués ; le contrôle à l'aveugle arrête les distracteurs vrais non cités que l'acceptation seule laisse passer, pour 3 à 10 % du coût par question livrée |

## Limites

- **Taille des échantillons.** Le classement à la main porte sur 48 distracteurs. L'écart entre (a) et (c) tient à 3 livraisons sur `long`, et l'écart entre (a) et (b) à 5 défauts plantés. Un run unique varie d'environ 10 points sur le rejet au premier passage (DESIGN §15) ; les tendances sont nettes, mais les petits écarts ne le sont pas.
- **Défaut synthétique.** `uncited_true_distractor` est construit à partir de questions `multiple` : l'option vraie vient du même document, souvent d'un passage voisin. Un distracteur vrai par la seule connaissance générale n'est pas testé. Le solveur, qui accepte les faits bien établis, devrait mieux le repérer que le vérifieur, mais ce n'est pas mesuré.
- **Simulation des runs.** Elle suppose que les tentatives gardées auraient reçu les mêmes verdicts et que les régénérations n'auraient pas changé (voir le protocole).
- **Solveur.** Il n'a pas été rejoué plusieurs fois : son bruit d'un appel à l'autre n'est pas mesuré. Sa latence ne l'est pas non plus. Son coût est mesuré sur des candidates d'évaluation, avec environ 1 800 tokens d'entrée par appel ; en production, avec le document entier pour les petits documents, l'entrée serait plus longue.
- **Classement fait par Claude**, pas par un humain.

## Dépenses

| Poste | Coût |
|---|---|
| Rejeux du vérifieur (7 runs, 317 éléments) | 0,241 $ |
| Solveur à l'aveugle (mistral-small, 2 runs de deepseek, 1 essai qwen raté) | 0,110 $ |
| Recalculs `key-rules` | 0 $ |
| **Total** | **0,35 $** |

Aucun run n'a dépassé 0,10 $.

## Reproduire

Les commandes s'exécutent depuis la racine du repo, en zsh. Délai par appel porté à 180 s :

```bash
export QUIZTONIC_GENERATION__LLM_TIMEOUT_S=180
```

Défauts plantés sur `mini` et `fiction` (top-3), et `uncited_true_distractor` sur `long` :

```bash
uv run --env-file .env quiztonic replay-verifier --model openai/gpt-oss-120b --budget-usd 0.10 --from evals/results/2026-12-02_4627ea8a_nojudge_r1.json --from evals/results/2026-12-02_4627ea8a_nojudge_r2.json --from evals/results/2026-12-02_4627ea8a_nojudge_r3.json --plant wrong_key --plant true_distractor --plant uncited_true_distractor --per-kind 50
```

```bash
uv run --env-file .env quiztonic replay-verifier --suite fiction --model openai/gpt-oss-120b --budget-usd 0.10 --from evals/results/fiction/2026-12-02_4627ea8a_nojudge_r1.json --from evals/results/fiction/2026-12-02_4627ea8a_nojudge_r2.json --from evals/results/fiction/2026-12-02_4627ea8a_nojudge_r3.json --plant wrong_key --plant true_distractor --plant uncited_true_distractor --per-kind 50
```

```bash
uv run --env-file .env quiztonic replay-verifier --suite long --model openai/gpt-oss-120b --budget-usd 0.05 --from evals/results/long/2026-12-02_4627ea8a_nojudge_r1.json --from evals/results/long/2026-12-02_4627ea8a_nojudge_r2.json --plant uncited_true_distractor --per-kind 30
```

Les mêmes avec `--full-document` donnent les rejeux en document entier. Sur `mini`, il y a deux différences :
- le rejeu en document entier porte sur les 6 runs plus anciens et les 3 runs `4627ea8a`, avec `--per-kind 60` ;
- le rejeu `ae17f0ae` porte sur les seuls runs plus anciens (`evals/results/2026-12-0[12]_*_nojudge_r[123].json`, hors `4627ea8a`).

Solveur à l'aveugle (les variables `RUNS` et `REPS` listent les 8 runs et les rejeux du tableau « Données ») :

```bash
uv run --env-file .env quiztonic blind-solve --model deepseek/deepseek-v4-flash-0731 --reasoning low --budget-usd 0.10 ${=RUNS} ${=REPS}
```

```bash
uv run --env-file .env quiztonic blind-solve --model deepseek/deepseek-v4-flash-0731 --reasoning low --budget-usd 0.08 $(for f in evals/benchmark/2026-12-03_replay_*uncited*.json; do echo --replay $f; done) --all-planted uncited_true_distractor
```

Recalcul de toutes les règles, hors ligne :

```bash
uv run quiztonic key-rules ${=RUNS} ${=REPS} --blind evals/benchmark/2026-12-03_blind_deepseek-deepseek-v4-flash-0731@low_c07361bb.json
```

`--dry-run` sur `blind-solve` compte les éléments sans appeler de modèle.

## Décision attendue de Baptiste

1. **Règle de clé** :
   - (b), le contrôle à l'aveugle (recommandé) ;
   - (a), l'option indéterminable acceptée sans contrôle ;
   - ou la règle stricte actuelle.
2. **Si (b)** :
   - accord pour une quatrième tâche de modèle en production (`blind`, deepseek, effort `low`) ;
   - accord pour une mesure de latence sur `long` avant d'en faire le défaut.
3. **Ordre avec RETRIEVAL.md** : appliquer d'abord le document entier sous 20 000 caractères, qui réduit le nombre d'options indéterminables, puis cette règle ; ou les deux ensemble.
