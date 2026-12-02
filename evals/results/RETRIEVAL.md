# Preuves du vérifieur : top-k ou document entier ? (2026-12-02)

Le vérifieur reçoit la question, ses passages cités et, comme preuves, les k meilleurs passages du document entier pour chaque requête « énoncé + option », dédoublonnés (DESIGN §5.3, `EVIDENCE_K = 3`). Aucune éval n'avait mesuré cette recherche, et le risque nommé par DESIGN §5.3 (des preuves manquées sur des noms, des dates ou des nombres) n'était pas chiffré.

Trois questions :

1. À partir de quelle taille donner tout le document au vérifieur plutôt que des preuves top-k ?
2. Quel k garder au-delà ?
3. La recherche hybride (BM25 + dense, fusion RRF) vaut-elle son code ?

Configuration mesurée `4627ea8a` : génération `anthropic/claude-haiku-5.5`, vérification `openai/gpt-oss-120b` (effort par défaut), embeddings `openai/text-embedding-3-small`.

## Résumé

- **Les preuves top-3 sont plus petites que prévu.** Elles font en moyenne 4,8 passages et 5 200 caractères par question, et non 12 passages et 13 000 caractères : les requêtes des 4 options ramènent surtout les mêmes passages. Même sur un document `mini` d'environ 10 000 caractères, le vérifieur n'en voit qu'environ 40 % (1 976 tokens d'entrée en top-3, 3 498 avec le document entier).
- **La recherche rate une part notable des preuves utiles.** Quand le vérifieur voit tout le document, 16 % de ses verdicts d'option s'appuient sur un passage que la question ne cite pas. Le top-3 dense n'en contient que 65 % (63 % pour les distracteurs), le top-8 dense 83 %, l'hybride top-8 89 %.
- **Ajouter des passages ne change pas les verdicts ; montrer tout le document, si.** Sur 175 candidates de documents longs, les options jugées « non déterminables » sont 82 en top-3, 80 en top-8 et 42 avec le document entier. Avec des extraits, le vérifieur ne peut pas distinguer « le document ne le dit pas » de « la recherche ne l'a pas trouvé ». Avec tout le document, il peut conclure qu'un distracteur est faux parce que le document dit autre chose.
- **Le document entier ne relâche pas la clé.** Il détecte les défauts plantés sur la clé (30 sur 30) et les vrais distracteurs (30 sur 30, contre 29 sur 30 en top-3). Sur 7 cas vérifiés à la main où il tranche une option que le top-3 jugeait indéterminable, il a raison dans 6 cas nets.
- **Ce que le document entier coûte :**
  - un appel de vérification passe de 0,00062 $ à 0,0025 $ sur un document de 100 000 caractères ;
  - le vérifieur ne repère plus une citation déplacée vers le passage voisin (0 sur 29, contre 7 sur 30 en top-3). Le pré-contrôle déterministe `citation_not_found` couvre l'essentiel de ce cas en production ;
  - sur les documents longs, 2,6 % des appels restent bloqués jusqu'au délai, contre 0,2 % avec des extraits.
- **Recommandation :**
  - document entier sous **20 000 caractères** de passages (environ 8 pages), à coût par question livrée quasi constant ;
  - au-delà, top-3 dense inchangé pour le MVP ;
  - pas de k plus grand ni de recherche hybride pour le vérifieur.
  - La décision qui revient à Baptiste est le seuil : 20 000 caractères, plus haut, ou le document entier partout (+27 % de coût par question livrée vers 20 pages, +65 % vers 40 pages).

## Protocole

### Suite `long`

Trois documents du domaine public, coupés et nettoyés comme le décrit `evals/datasets/long/manifest.yaml` :

| Document | Langue, format | Passages | Caractères | Pages (2 500 car./p.) |
|---|---|---|---|---|
| `maspero-egyptologie` : Maspero, *L'égyptologie* (1915), l'essai sans la bibliographie | fr, texte | 63 | 56 979 | 23 |
| `thiers-revolution` : Thiers, *Histoire de la Révolution française*, t. 1, chap. II | fr, PDF (21 pages réelles) | 97 | 90 263 | 36 |
| `ball-great-astronomers` : Ball, *Great Astronomers* (1895), de l'introduction à Galilée | en, Markdown (5 sections) | 152 | 127 675 | 51 |

Le choix favorise le cas difficile de DESIGN §5.3 : des noms et des dates qui reviennent dans des contextes voisins (égyptologues et leurs ouvrages, députés de 1789, un astronome par chapitre). OpenStax a été écarté : ses dépôts sont désormais sous CC BY-NC-SA.

### Mesures

1. **Questions** : 2 runs sans juge de la suite (`quiztonic eval --suite long --no-judge --no-langsmith`), rapports `evals/results/long/2026-12-02_4627ea8a_nojudge_r1`, `_r2` et la synthèse `_x2`. On obtient 110 questions acceptées et 65 candidates rejetées par le vérifieur, soit 175 éléments rejouables.
2. **Rappel hors ligne** (`quiztonic retrieval-check`, embeddings seulement) : pour chaque question, on cherche si l'union des k premiers passages des 4 requêtes contient ses passages cités. La méthode est dense (le produit), BM25 Okapi (k1 = 1,5, b = 0,75) ou la fusion RRF des deux (constante 60, celle de l'exemple hybride de la doc LangChain). On mesure aussi des fenêtres de 12 à 100 passages coupées autour des passages cités, qui simulent des documents plus courts. Rapport : `evals/benchmark/2026-12-02_retrieval_long_5c400405.md`.
3. **Oracle** : le même outil lit les passages que le vérifieur en mode document entier cite comme preuve pour chaque option (`evidence_passage_ids`). Il mesure la part de ces passages, hors passages cités, que la recherche top-k aurait envoyée.
4. **Verdicts** : `quiztonic replay-verifier` sur les 175 éléments, en top-3 (le produit), en top-8 (`--evidence-k 8`) et en document entier (`--full-document`, même prompt, tous les passages dans l'ordre). Le délai par appel est porté à 180 s pour ne perdre aucun verdict, et la latence de chaque appel est enregistrée. La référence (les verdicts des runs) a été produite par le même vérifieur en top-3 : le rejeu top-3 contre la référence donne donc le plancher de bruit.
5. **Défauts plantés** : `--plant wrong_key --plant true_distractor --plant wrong_passage --per-kind 30`, en top-3 et en document entier.
6. **Petits documents** : rejeu top-3 et document entier des runs `r1` de `mini` (49 éléments) et `fiction` (34 éléments) de la même configuration.

## Résultats

### 1. Rappel des passages cités

Questions acceptées (110), union des 4 requêtes :

| Méthode | k | Citations trouvées | Questions entièrement couvertes | Passages envoyés | Caractères envoyés |
|---|---|---|---|---|---|
| dense (produit) | 3 | 88,4 % | 84,5 % | 4,8 | 5 213 |
| dense | 5 | 93,7 % | 90,9 % | 7,7 | 8 410 |
| dense | 8 | 96,8 % | 95,5 % | 12,1 | 13 128 |
| BM25 | 3 | 93,1 % | 90,0 % | 5,2 | 5 565 |
| BM25 | 5 | 96,8 % | 95,5 % | 8,3 | 8 941 |
| BM25 | 8 | 99,5 % | 99,1 % | 13,1 | 14 132 |
| hybride RRF | 3 | 94,2 % | 91,8 % | 5,1 | 5 513 |
| hybride RRF | 5 | 97,4 % | 95,5 % | 7,9 | 8 594 |
| hybride RRF | 8 | 99,5 % | 99,1 % | 12,2 | 13 323 |

Par document, au top-3 (dense / BM25 / hybride) :
- Maspero : 85,7 / 94,6 / 96,4 % ;
- Thiers : 89,4 / 97,0 / 95,5 % ;
- Ball : 89,6 / 88,1 / 91,0 %.

BM25 apporte beaucoup sur les deux textes français, saturés de noms propres et d'années, et rien sur le texte anglais. L'hybride est le seul à ne perdre nulle part.

Les 65 candidates rejetées ont le même rappel dense que les acceptées (89,5 % au top-3). Les passages cités sont fournis au vérifieur à part, de toute façon : ce n'est pas leur absence des preuves qui fait rejeter.

Fenêtres (documents plus courts simulés), dense top-3 :

| Fenêtre | 12 passages | 25 | 50 | 100 | documents entiers (63 à 152) |
|---|---|---|---|---|---|
| Citations trouvées | 95,4 % | 93,0 % | 89,4 % | 89,6 % (37 questions) | 88,4 % |
| Caractères de la fenêtre | 11 776 | 24 439 | 48 588 | 85 585 | 99 087 |

Le rappel baisse vite jusqu'à 50 passages, puis se stabilise. Même sur une fenêtre de la taille de `mini`, le top-3 dense rate 4,6 % des citations.

### 2. Les preuves dont le vérifieur se sert

En mode document entier, le vérifieur rend 676 verdicts d'option. Dans 111 d'entre eux (16 %), il cite au moins un passage que la question ne cite pas (117 passages au total), surtout pour réfuter un distracteur (85 verdicts « incorrect »).

| Méthode | k = 3 | k = 5 | k = 8 |
|---|---|---|---|
| dense (produit) | 65,0 % | 73,5 % | 82,9 % |
| BM25 | 72,6 % | 82,9 % | 88,9 % |
| hybride RRF | 70,1 % | 79,5 % | 88,9 % |

Ce tableau donne la part de ces 117 passages présente dans les k premiers. Pour les verdicts « incorrect » seuls, le top-3 dense en a 62,6 %.

C'est une borne basse : un passage voisin peut porter le même fait, car les passages se recouvrent de 150 caractères.

### 3. Verdicts sur les documents longs

175 éléments, mêmes candidates dans les trois modes :

| | top-3 (produit) | top-8 | document entier |
|---|---|---|---|
| Accord avec la référence (top-3 d'origine) | 82,3 % | 80,5 % | 79,3 % |
| Acceptées / jugées | 109 / 175 | 115 / 174 | 127 / 169 |
| Options « non déterminables » | 82 | 80 | 42 |
| Rejets `key_exact` de la référence acceptés | 12 / 50 | 14 / 50 | 22 / 46 |
| Tokens d'entrée / de sortie par appel | 2 702 / 1 113 | 4 633 / 1 230 | 27 138 / 1 154 |
| Coût par vérification | 0,00062 $ | 0,00090 $ | 0,0025 $ |
| Latence p50 / p95 | 5,2 s / 8,4 s | 4,9 s / 7,0 s | 5,3 s / 11,1 s |
| Appels bloqués jusqu'au délai (180 s) | 0 | 1 | 6 |

Sur les mêmes éléments, le document entier change le verdict du top-3 sur 33 candidates sur 169 (19,5 %), à peine plus que le bruit du top-3 contre lui-même (17,7 %). Mais le changement a un sens : 26 rejets deviennent des acceptations, contre 7 acceptations qui deviennent des rejets. Le top-8 ne fait presque rien de plus que le top-3.

Sens de ces changements, vérifié à la main :
- **Rejet top-3 → acceptation en document entier.** Sur les 7 cas où le document entier tranche une option indéterminable en citant un passage que le top-3 n'a pas envoyé, le verdict est juste dans 6 cas nets. On y trouve des distracteurs qui attribuent à quelqu'un ce qu'un autre a fait : un ouvrage de Lefébure prêté à Maspero, des ouvrages de Pierret prêtés à Champollion ou Mariette. On y trouve aussi une date déplacée : le quadrant d'Augsburg, construit après 1572 selon un autre passage du chapitre sur Tycho. C'est le risque de DESIGN §5.3, et le top-3 répond « indéterminable », ce qui coûte une régénération.
- **Acceptation top-3 → rejet en document entier.** Les 7 cas sont des verdicts de difficulté ou de distracteurs, ou des distracteurs absents du document (les peines infligées à Galilée), qui varient d'un rejeu à l'autre. Aucun ne révèle une erreur de clé que le top-3 aurait laissée passer.

### 4. Défauts plantés

| Défaut planté (30 par type) | top-3 : détectés (motif attendu) | document entier : détectés (motif attendu) |
|---|---|---|
| `wrong_key` | 30 (30) | 30 (30) |
| `true_distractor` | 29 (29) | 30 (30) |
| `wrong_passage` | 7 (1) | 0 (0), sur 29 jugés |

Le document entier ne relâche rien sur la clé.

En revanche, il ne voit plus qu'une citation pointe sur le voisin du bon passage : le bon passage est dans le document, et le vérifieur juge la fidélité sur l'ensemble. Le taux top-3 était déjà une borne basse (7 sur 30 ; 12 sur 50 sur `mini`, `BENCHMARK.md`). En production, l'extrait cité doit figurer tel quel dans son passage (`citation_not_found`), ce qui couvre ce défaut planté ; le cas résiduel, un extrait présent mais insuffisant, n'est pas mesuré.

### 5. Petits documents

| | `mini` top-3 | `mini` document entier | `fiction` top-3 | `fiction` document entier |
|---|---|---|---|---|
| Tokens d'entrée par appel | 1 976 | 3 498 | 2 019 | 2 314 |
| Coût par vérification | 0,00060 $ | 0,00073 $ | 0,00059 $ | 0,00062 $ |
| Accord avec la référence | 83,3 % | 87,5 % | 75,8 % | 87,9 % |
| Options « non déterminables » | 12 | 3 | 12 | 9 |
| Acceptées (sur les éléments jugés dans les deux modes) | 36 / 47 | 39 / 47 | 21 / 32 | 19 / 32 |

Sous 10 000 caractères, le document entier coûte de 5 à 21 % de plus par vérification. Il ramène les options indéterminables de 24 à 12, sans dégrader l'accord. Les échantillons sont petits : les écarts d'acceptation sont dans le bruit.

### 6. Coût en fonction de la taille

Coût mesuré d'une vérification avec tout le document : 0,00062 $ (`fiction`, environ 4 500 caractères), 0,00073 $ (`mini`, environ 10 000) et 0,0025 $ (`long`, environ 101 000). Ces trois points s'alignent sur la droite suivante (D en caractères de passages, plus environ 1 500 caractères de passages cités) :

> coût ≈ 0,00049 $ + 1,97 × 10⁻⁸ $ × (D + 1 500)

Cela correspond à environ 0,078 $ par million de tokens d'entrée chez les fournisseurs retenus par OpenRouter, au-dessus du prix plancher de 0,03 $. Le cache de prompts n'aide pas ici : la plupart des fournisseurs de `gpt-oss-120b` facturent la lecture en cache au prix normal.

Le top-3 coûte environ 0,00061 $ quelle que soit la taille. Avec la génération (0,00138 $ par tentative sur `long`) et les tentatives évitées, on obtient le coût par question livrée du document entier rapporté au top-3 :

| Taille des passages | Coût d'une vérification | Tentatives par question (rapport supposé) | Coût par question livrée |
|---|---|---|---|
| 10 000 car. (4 p.) | 0,00072 $ | × 0,95 | ≈ 1,00 × |
| 20 000 car. (8 p.) | 0,00091 $ | × 0,92 | ≈ 1,06 × |
| 50 000 car. (20 p.) | 0,00151 $ | × 0,88 | ≈ 1,27 × |
| 100 000 car. (40 p.) | 0,00249 $ | × 0,85 (mesuré) | ≈ 1,65 × |
| 250 000 car. (plafond F-4) | 0,00545 $ | × 0,85 | ≈ 2,9 × |

Le rapport de tentatives n'est mesuré que sur `long` : il passe de 64 % à 75 % d'acceptation par vérification sur les mêmes candidates. Les autres lignes l'interpolent vers 1 à mesure que le top-3 voit une plus grande part du document. C'est une estimation à confirmer par un run complet.

Sur la suite `long`, le coût par question livrée est aujourd'hui de 0,0035 $. À 40 pages, le document entier coûterait environ 0,0023 $ de plus par question, soit environ 0,02 $ par quiz de 10 questions.

## Recommandation

1. **Seuil : document entier quand ses passages font au plus 20 000 caractères** (environ 5 000 tokens de passages, 6 000 tokens d'entrée par vérification, environ 8 pages).
   - En dessous, le coût par question livrée est quasi inchangé (+6 % au plus selon le modèle ci-dessus, de 5 à 21 % par vérification mesurés sur `fiction` et `mini`), et le rappel est de 100 % par construction.
   - Le vérifieur y juge sur une vue fermée : moitié moins d'options indéterminables, donc moins de régénérations.
   - Le seuil de 13 000 caractères de la consigne reposait sur une taille de preuves (12 passages) que le top-3 n'atteint pas en pratique (4,8 passages en moyenne). À 13 000 caractères, le document entier n'est donc pas « au même coût » : il envoie déjà 2,5 fois plus de texte de preuve. 20 000 est l'endroit où le surcoût par vérification reste compensé par les rejets évités.
2. **Au-delà du seuil : garder le top-3 dense (`EVIDENCE_K = 3`).** Le top-8 coûte 45 % de plus par vérification sans changer les verdicts : 80 options indéterminables au lieu de 82, et une acceptation dans le bruit. Plus de passages ne donne pas la vue fermée qui fait la différence.
3. **Recherche hybride : non pour le vérifieur.** Elle retrouve mieux les citations (94,2 % contre 88,4 % au top-3, jusqu'à +10 points sur les textes français) et les preuves de l'oracle (70 % contre 65 %). Mais le top-8 dense fait mieux sur l'oracle (83 %) et n'a pas bougé les verdicts. Le prototype reste dans `evals/retrieval.py` si un autre usage de la recherche en a besoin un jour.
4. **Accompagner le mode document entier de deux ajustements du prompt de vérification**, à mesurer avec le changement (ils changent la version du prompt) :
   - nommer le bloc « document entier » au lieu de « preuves récupérées par option » ;
   - rappeler que la fidélité (a) se juge sur le seul bloc des passages cités, même si le document soutient l'option ailleurs. C'est la parade à la perte de détection de `wrong_passage`.
5. **À valider avant de changer le défaut** : un run de `mini`, `fiction` et `long` avec la règle en place, pour mesurer le coût par question livrée et le rejet au premier passage de bout en bout plutôt que par rejeu.

### Décision attendue de Baptiste

- **(a) Seuil de 20 000 caractères** (recommandé) : coût inchangé sur les documents courts ; documents longs inchangés.
- **(b) Seuil plus haut, par exemple 50 000 caractères** (20 pages) : environ +27 % par question livrée à cette taille, moins de faux rejets.
- **(c) Document entier partout** jusqu'au plafond de 250 000 caractères : c'est l'application littérale de F-13(b), la vérité de chaque option contrôlée contre le document entier. Environ +65 % par question vers 40 pages et ×2,9 au plafond ; quelques appels bloqués sur les gros documents (2,6 %) et une fidélité moins bien contrôlée sans l'ajustement du prompt.

Dans les trois cas, les questions livrées ne sont pas meilleures sur la clé (défauts plantés détectés à 100 % dans les deux modes). Ce qui change, ce sont les faux rejets et donc les régénérations, la latence et la couverture.

## Constat hors périmètre : la règle « indéterminable = rejet »

Une option `not_determinable` fait rejeter la question (DESIGN §9.3). Dans les runs de la configuration `4627ea8a`, c'est le premier motif de rejet :
- 25,7 % des tentatives sur `long` (49 sur 191) ;
- 15,0 % sur `mini` ;
- 18,5 % sur `fiction`.

L'option indéterminable est un distracteur dans 159 cas sur 160. Le document entier en supprime environ la moitié. Le reste vient de distracteurs dont le document ne dit rien du tout : la règle actuelle les rejette, alors qu'un distracteur n'a pas à être réfuté mot pour mot. C'est un levier de coût distinct (la sémantique de F-13b pour les distracteurs), à traiter à part.

## Limites

- Deux runs de génération, 175 éléments et un seul rejeu par mode : les écarts d'accord de quelques points sont dans le bruit, seules les tendances nettes comptent (options indéterminables, sens des bascules, défauts plantés).
- Le rejeu ne mesure pas l'effet sur un quiz réel (régénérations, remplacements, couverture) : d'où l'étape 5 de la recommandation.
- Les `evidence_passage_ids` sont déclarés par le vérifieur, sans contrôle.
- Une seule famille de documents : prose historique et scientifique ancienne. Pas de cours moderne en Markdown à sections nombreuses, pas de PDF réel à mise en page complexe.
- Délai porté à 180 s pour les rejeux. Les 7 appels bloqués du mode document entier l'auraient été aussi à 60 s.

## Changements proposés (texte, non appliqués)

### DESIGN.md §5.3, ligne « Preuves »

> | Preuves pour la vérification de chaque option | énoncé + option | document entier | **tout le document quand ses passages font au plus 20 000 caractères ; sinon 3 par option, dédoublonnés** |

Remplacer le paragraphe sous le tableau par :

> Recherche dense seule. Mesuré le 2026-12-02 (`evals/results/RETRIEVAL.md`) : le top-3 dense ne contient que 65 % des passages, hors citations, dont un vérifieur qui voit tout le document se sert ; le top-8 (83 %) ne change pas les verdicts. Ce qui réduit les options indéterminables, c'est la vue du document entier. D'où la règle de taille. La recherche hybride (BM25 + dense, RRF) retrouve mieux les citations, surtout en français, mais pas assez pour changer les verdicts : elle n'est pas retenue pour le vérifieur.

### DESIGN.md §9.2, première phrase

> Entrée : la question, les passages cités et soit le document entier (passages de 20 000 caractères au plus, réglage `QUIZTONIC_GENERATION__FULL_DOCUMENT_CHARS`), soit les preuves par option (§5.3). La fidélité (a) se juge sur les seuls passages cités, même quand le document entier est fourni.

### DESIGN.md §11.2

Ajouter une ligne sous le tableau :

> Un document de moins de 20 000 caractères est vérifié en entier : jusqu'à environ 6 000 tokens d'entrée par vérification au lieu d'environ 2 700, soit au plus 0,0003 $ de plus par vérification, compensés par moins de régénérations (`evals/results/RETRIEVAL.md`).

### DESIGN.md §22, nouvelle décision

> | C-22 | Vérification sur le document entier sous 20 000 caractères de passages, top-3 dense au-delà | Top-3 partout ; top-8 ; recherche hybride ; document entier partout | Mesuré (RETRIEVAL.md) : le document entier divise par deux les options indéterminables au même coût sur les documents courts ; le top-8 et l'hybride ne changent pas les verdicts ; le document entier partout coûte +65 % par question à 40 pages |

### DESIGN.md §15, outillage ajouté par cette étude (indépendant de la décision)

Ajouter à la liste des commandes :

> - `quiztonic replay-verifier … --full-document` donne au vérifieur tous les passages du document au lieu des preuves récupérées (même prompt) ; `--evidence-k N` change le nombre de passages par option (3 par défaut, comme le produit). Le rapport enregistre le mode de preuve, les tokens d'entrée et de sortie par appel, la latence de chaque appel (p50 et p95, appels en échec compris) et le délai ; chaque issue garde les passages envoyés en mode top-k et, par option, le verdict et les passages que le vérifieur cite. Les fichiers portent `_full` ou `_top<N>` hors du mode par défaut, et le nom de la suite quand ce n'est pas `mini`.
> - `quiztonic retrieval-check --from <rapport.json> [--oracle <rejeu --full-document>] [--k N]` mesure, avec les seuls embeddings, la part des passages cités que les k premiers passages des requêtes « énoncé + option » contiennent, pour la recherche dense, BM25 et leur fusion RRF, sur les documents réels et sur des fenêtres de 12 à 100 passages. Avec `--oracle`, il mesure aussi la part des passages cités par un vérifieur qui a vu tout le document, hors citations, que la recherche aurait envoyée. Il écrit `evals/benchmark/<date>_retrieval_<suite>_<empreinte>.json` et `.md`.
> - **Suite `long`** : trois textes du domaine public de 23 à 51 pages (63 à 152 passages), FR et EN, texte, PDF et Markdown, pour mesurer la recherche ; les suites `mini` et `fiction` tiennent presque entières dans les preuves.

### PRD.md, F-13 (b)

Ajouter au critère d'acceptation :

> Sous un seuil de taille (défaut : 20 000 caractères), le vérifieur lit le document entier ; au-delà, il lit les passages cités et les passages les plus proches de chaque option.

### PRD.md, D3

Compléter la colonne « Conséquences » :

> La vérification lit le document entier sous un seuil de taille, car la recherche top-k ne permet pas de conclure qu'un fait est absent du document (`evals/results/RETRIEVAL.md`).

## Reproduire

```bash
uv run --env-file .env quiztonic eval --suite long --no-judge --no-langsmith --out evals/results/long
uv run --env-file .env quiztonic retrieval-check --from evals/results/long/2026-12-02_4627ea8a_nojudge_r1.json --from evals/results/long/2026-12-02_4627ea8a_nojudge_r2.json --oracle evals/benchmark/2026-12-02_replay_long_openai-gpt-oss-120b_full_5c400405.json
QUIZTONIC_GENERATION__LLM_TIMEOUT_S=180 uv run --env-file .env quiztonic replay-verifier --suite long --model openai/gpt-oss-120b --budget-usd 0.55 --from evals/results/long/2026-12-02_4627ea8a_nojudge_r1.json --from evals/results/long/2026-12-02_4627ea8a_nojudge_r2.json --full-document
```

Les autres rejeux changent `--full-document` en `--evidence-k 8`, ou ajoutent `--plant … --per-kind 30`.

Rapports dans `evals/benchmark/` :
- `2026-12-02_replay_long_openai-gpt-oss-120b{,_top8,_full}_5c400405` ;
- `…_plant-…_s0_n30_5c400405` et `…_full_plant-…_s0_n30_5c400405` ;
- `2026-12-02_replay{,_fiction}_openai-gpt-oss-120b{,_full}_6e81b206` ;
- `2026-12-02_retrieval_long_5c400405`.

## Dépense

| Étape | Dépense |
|---|---|
| Génération `long`, 2 runs sans juge | 0,381 $ |
| Rejeux `long` : top-3, top-8, document entier | 0,110 + 0,158 + 0,426 = 0,694 $ |
| Défauts plantés `long` : top-3, document entier | 0,058 + 0,222 = 0,280 $ |
| Rejeux `mini` et `fiction`, deux modes | 0,105 $ |
| Rejeux `mini` écrasés par ceux de `fiction`, puis refaits (nom de fichier corrigé) | 0,063 $ |
| Calibrage du mode document entier (12 éléments, non versionné) | 0,019 $ |
| Embeddings (`retrieval-check`, 4 passages) | 0,009 $ |
| **Total** | **1,55 $** |
