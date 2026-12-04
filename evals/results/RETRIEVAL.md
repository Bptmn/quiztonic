# Preuves du vérifieur : top-k ou document entier ? (2026-12-02)

> **État au 2026-12-04** : dépassé — l'escalade vers le document entier recommandée ici n'a pas été retenue : c'est la règle (b) qui traite les options indéterminables (DESIGN C-26, [`bench-v1/RULE_B.md`](bench-v1/RULE_B.md)). Les mesures sur les preuves top-3 restent un repère ; elles portent sur les suites `mini`, `fiction` et `long`, retirées depuis.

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
- **Le meilleur compromis est l'escalade.** On vérifie avec le top-3, puis on revérifie avec le document entier seulement les questions où une option reste « non déterminable ». Simulée sur les mêmes rejeux, cette stratégie revérifie 25 % des questions des documents longs. Elle obtient la même acceptation que le document entier partout (75,7 % contre 75,1 %), pour la moitié du coût par vérification (0,00125 $ contre 0,0025 $). C'est le schéma Self-Route de la littérature (Li et al., 2024).
- **Ce que font les autres.** Aucun projet open source de QCM ne choisit entre document entier et extraits selon la taille : tous lisent des fenêtres bornées. Aucun n'exige non plus que le document prouve qu'un distracteur est faux. QuizTonic est le plus strict sur ce point.
- **Recommandation :**
  - l'escalade pour tous les documents, qui rend le seuil de taille inutile (environ +11 % de coût par question livrée vers 40 pages, contre +65 % pour le document entier partout) ;
  - pas de k plus grand ni de recherche hybride pour le vérifieur.
  - La décision qui revient à Baptiste : escalade, seuil de taille (20 000 caractères, top-3 au-delà) ou document entier partout. La session sur la règle « indéterminable = rejet » peut rendre l'escalade inutile.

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
7. **Escalade** : simulée sans appel supplémentaire en combinant, élément par élément, les rejeux top-3 et document entier (section 7).
8. **Veille** : articles, documentation des outils de vérification d'ancrage, et code de 9 projets GitHub de QCM lu par `gh api`, sans clonage ni exécution.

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

### 7. Escalade vers le document entier (simulation)

Stratégie : vérifier avec le top-3. Si le vérifieur juge au moins une option `not_determinable`, revérifier une fois la question avec le document entier, et retenir ce second verdict.

Simulation sans appel supplémentaire, sur les rejeux top-3 et document entier déjà faits, pour chaque élément jugé dans les deux modes. Le verdict est celui du document entier si l'issue top-3 a une option indéterminable, sinon celui du top-3. Le coût est le coût top-3 plus la part escaladée fois le coût du document entier.

| Suite | Éléments | Escaladés | Acceptées : top-3 / document entier / escalade | Coût par vérification : top-3 / document entier / escalade |
|---|---|---|---|---|
| `long` | 169 | 43 (25 %) | 63,9 % / 75,1 % / 75,7 % | 0,00062 / 0,0025 / 0,00125 $ |
| `mini` | 47 | 7 (15 %) | 76,6 % / 83,0 % / 87,2 % | 0,00060 / 0,00073 / 0,00071 $ |
| `fiction` | 32 | 6 (19 %) | 65,6 % / 59,4 % / 75,0 % | 0,00059 / 0,00062 / 0,00071 $ |

Sur les documents longs, l'escalade donne les verdicts du document entier : même acceptation, et le même verdict sur 156 éléments sur 169. Elle coûte deux fois moins.

Elle ne peut pas laisser passer une erreur de clé que le top-3 attrape. Un défaut planté `wrong_key` ou `true_distractor` est rejeté par désaccord sur une option, pas par une option indéterminable : il n'est donc pas escaladé. Et le vérifieur en document entier attrape ces défauts à 100 % de toute façon.

La perte de contrôle de fidélité du document entier (section 4) ne touche que les questions escaladées.

Réserve : revérifier une question rejetée lui donne une seconde chance. Une part du gain peut donc venir du seul bruit du vérifieur. Sur `mini` et `fiction`, l'escalade accepte plus que le document entier lui-même, signe de cet effet ; sur `long`, les deux coïncident.

Coût par question livrée rapporté au top-3, avec le modèle de la section 6. L'escalade revérifie 17 à 25 % des questions selon la taille ; le rapport de tentatives est mesuré sur `long` et interpolé ailleurs.

| Taille des passages | Document entier partout | Escalade |
|---|---|---|
| 10 000 car. (4 p.) | ≈ 1,00 × | ≈ 1,01 × |
| 20 000 car. (8 p.) | ≈ 1,06 × | ≈ 1,00 × |
| 50 000 car. (20 p.) | ≈ 1,28 × | ≈ 1,05 × |
| 100 000 car. (40 p.) | ≈ 1,65 × | ≈ 1,11 × |
| 250 000 car. (plafond F-4) | ≈ 2,9 × | ≈ 1,4 × |

Latence : un appel de vérification de plus (environ 5 s en médiane) pour 15 à 25 % des tentatives, mais moins de régénérations, qui coûtent chacune une génération et une vérification.

## État de l'art (veille du 2026-12-02)

### Document entier ou extraits

- **Anthropic** conseille de mettre tout le document dans le prompt sous 200 000 tokens, avec le cache de prompts pour en réduire le coût ([Contextual Retrieval](https://www.anthropic.com/engineering/contextual-retrieval)). Le cache ne joue pas ici : la plupart des fournisseurs de `gpt-oss-120b` facturent la lecture en cache au prix normal (section 6).
- **Li et al., EMNLP 2024** ([Retrieval Augmented Generation or Long-Context LLMs?](https://aclanthology.org/2024.emnlp-industry.66)) : le contexte long fait mieux que la recherche quand on y met les moyens, la recherche coûte beaucoup moins. Leur **Self-Route** répond d'abord avec les extraits, et ne passe au document entier que si le modèle se déclare incapable de répondre. Qualité comparable au contexte long pour 39 à 65 % de coût en moins. L'escalade de la section 7 transpose ce schéma, avec l'option indéterminable pour signal.
- **LaRA, ICML 2025** ([No Silver Bullet for LC or RAG Routing](https://proceedings.mlr.press/v267/li25dv.html)) : aucune méthode ne gagne partout. Le contexte long l'emporte à 32 000 tokens, la recherche à 128 000 ; il faut router selon le cas.
- **Vérification sur contexte long** ([Context Shapes LLMs' Retrieval-Augmented Fact-Checking, 2026](https://arxiv.org/html/2602.14044v2)) : l'exactitude baisse quand le contexte s'allonge, et une preuve placée au milieu du prompt est moins bien exploitée. Argument pour ne donner le document entier qu'aux questions qui en ont besoin.
- **Outils industriels de vérification d'ancrage** : la source vérifiée est bornée à 55 000 caractères chez Azure ([groundedness detection](https://learn.microsoft.com/en-gb/azure/ai-services/content-safety/concepts/groundedness)) et à 100 000 chez AWS ([contextual grounding check](https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails-contextual-grounding-check.html)). Le banc FACTS Grounding de DeepMind juge avec le document entier, jusqu'à 32 000 tokens ([Jacovi et al., 2025](https://arxiv.org/abs/2501.03200)).

### « Pas assez d'information »

- **En vérification de faits**, on distingue toujours trois verdicts : soutenu, réfuté, pas assez d'information ([FEVER](https://ar5iv.arxiv.org/html/1803.05355)). Le troisième n'est pas un « faux ».
- **Projets de QCM open source, code lu le 2026-12-02** :
  - [medquiz-studio](https://github.com/Sarthak261-rgb/medquiz-studio) (MIT) a les mêmes trois verdicts que QuizTonic (`supported`, `contradicted`, `not_in_passage`). La bonne réponse doit être soutenue ; la question n'échoue que si un distracteur est lui aussi soutenu ([`judge.py`](https://github.com/Sarthak261-rgb/medquiz-studio/blob/main/src/medquiz/checks/judge.py#L129-L158)). Un distracteur « pas dans le passage » est accepté.
  - [EthioLearn](https://github.com/Solomonaz/EthioLearn) (MIT) dit à son vérifieur que l'absence d'un fait dans les extraits est une preuve faible, et recoupe les « absent de la source » avec le texte complet ([`quality-pipeline.ts`](https://github.com/Solomonaz/EthioLearn/blob/main/src/lib/quality-pipeline.ts#L496)). Un solveur à l'aveugle, d'une autre famille de modèles, compte les options défendables : s'il n'y en a pas exactement une, la question est rejetée.
  - [aula](https://github.com/luumlabs/aula) (AGPL, idées seulement) garde une question indécidable en la signalant à l'élève, ou la répare.
  - Skill-Anything, knight-mcq, autoquizzer, BenchMarker, MDCB_Study et Ed4All ne vérifient pas les distracteurs contre la source.
- **Aucun projet n'exige que la preuve démontre qu'un distracteur est faux.** Seul un banc scientifique d'abstention, ArcticQA ([Wilcox et al., 2026](https://arxiv.org/pdf/2610.09446)), exige qu'une source contredise chaque distracteur, parce que l'absence de bonne réponse doit y être sans ambiguïté.
- **Aucun projet ne choisit entre document entier et extraits selon la taille** : tous lisent des fenêtres bornées, de 220 mots (medquiz) à 12 000 caractères (aula). Le seuil de taille de cette étude serait une première : seules les mesures ci-dessus le fondent.

## Recommandation

1. **Escalade, pour tous les documents.** Vérifier avec le top-3 actuel ; si une option reste `not_determinable`, revérifier une fois la question avec le document entier, et retenir ce second verdict.
   - Sur les documents longs, elle donne l'acceptation du document entier (75,7 % contre 75,1 %) pour la moitié de son coût par vérification. Elle revient à environ +11 % par question livrée vers 40 pages, contre +65 % pour le document entier partout.
   - Sur les documents courts, elle coûte autant que le document entier (0,00071 $ contre 0,00073 $ sur `mini`). Le seuil de taille devient donc inutile : un seul mécanisme, mesuré sur les trois suites.
   - C'est le schéma reconnu (Self-Route) et celui qu'EthioLearn applique aux « absent de la source ».
2. **Garder le top-3 dense (`EVIDENCE_K = 3`).** Le top-8 coûte 45 % de plus par vérification sans changer les verdicts : 80 options indéterminables au lieu de 82, et une acceptation dans le bruit. Plus de passages ne donne pas la vue fermée qui fait la différence.
3. **Recherche hybride : non pour le vérifieur.** Elle retrouve mieux les citations (94,2 % contre 88,4 % au top-3, jusqu'à +10 points sur les textes français) et les preuves de l'oracle (70 % contre 65 %). Mais le top-8 dense fait mieux sur l'oracle (83 %) et n'a pas bougé les verdicts. Le prototype reste dans `evals/retrieval.py` si un autre usage de la recherche en a besoin un jour.
4. **Accompagner le passage au document entier de deux ajustements du prompt de vérification**, à mesurer avec le changement (ils changent la version du prompt) :
   - nommer le bloc « document entier » au lieu de « preuves récupérées par option » ;
   - rappeler que la fidélité (a) se juge sur le seul bloc des passages cités, même si le document soutient l'option ailleurs. C'est la parade à la perte de détection de `wrong_passage`.
5. **À valider avant de changer le défaut** : un run de `mini`, `fiction` et `long` avec l'escalade en place. Il mesurera de bout en bout le coût par question livrée, le rejet au premier passage et la part due à la seconde chance, plutôt que par simulation.

### Lien avec la règle « indéterminable = rejet »

L'escalade et l'assouplissement de cette règle répondent au même problème : les rejets pour distracteur indéterminable.
- L'escalade garde la règle stricte et la rend juste, en donnant au vérifieur la vue fermée dont il a besoin. Elle coûte environ +11 % par question sur les documents longs.
- L'assouplissement (à la manière de medquiz : un distracteur bloque seulement s'il est soutenu) ne coûte rien. Il demande un autre filet contre les distracteurs vrais, par exemple une résolution à l'aveugle.

Une session dédiée mesure l'assouplissement. Si elle le recommande, l'escalade perd l'essentiel de son intérêt : décider des deux ensemble.

### Décision attendue de Baptiste

- **(a) Escalade pour tous les documents** (recommandé) : environ +11 % par question livrée vers 40 pages, rien sur les documents courts ; moitié moins de rejets indéterminables.
- **(b) Seuil de 20 000 caractères, top-3 au-delà** : la recommandation précédente. Coût inchangé, mais les documents longs gardent 25 % de rejets indéterminables.
- **(c) Document entier partout** jusqu'au plafond de 250 000 caractères : c'est l'application littérale de F-13(b). Environ +65 % par question vers 40 pages et ×2,9 au plafond, sans gain mesuré sur (a). Quelques appels bloqués sur les gros documents (2,6 %) et une fidélité moins bien contrôlée sans l'ajustement du prompt.

Dans tous les cas, les questions livrées ne sont pas meilleures sur la clé (défauts plantés détectés à 100 % en top-3 comme en document entier). Ce qui change, ce sont les faux rejets et donc les régénérations, la latence et la couverture.

## Constat hors périmètre : la règle « indéterminable = rejet »

Une option `not_determinable` fait rejeter la question (DESIGN §9.3). Dans les runs de la configuration `4627ea8a`, c'est le premier motif de rejet :
- 25,7 % des tentatives sur `long` (49 sur 191) ;
- 15,0 % sur `mini` ;
- 18,5 % sur `fiction`.

L'option indéterminable est un distracteur dans 159 cas sur 160. Le document entier en supprime environ la moitié. Le reste vient de distracteurs dont le document ne dit rien du tout : la règle actuelle les rejette, alors qu'un distracteur n'a pas à être réfuté mot pour mot. C'est un levier de coût distinct (la sémantique de F-13b pour les distracteurs), mesuré dans une session dédiée.

## Limites

- Deux runs de génération, 175 éléments et un seul rejeu par mode : les écarts d'accord de quelques points sont dans le bruit, seules les tendances nettes comptent (options indéterminables, sens des bascules, défauts plantés).
- Le rejeu ne mesure pas l'effet sur un quiz réel (régénérations, remplacements, couverture) : d'où l'étape 5 de la recommandation.
- L'escalade est simulée en combinant deux rejeux, pas exécutée : elle ne capte ni l'effet d'un second appel sur le même vérifieur, ni la latence réelle.
- Les `evidence_passage_ids` sont déclarés par le vérifieur, sans contrôle.
- Une seule famille de documents : prose historique et scientifique ancienne. Pas de cours moderne en Markdown à sections nombreuses, pas de PDF réel à mise en page complexe.
- Délai porté à 180 s pour les rejeux. Les 7 appels bloqués du mode document entier l'auraient été aussi à 60 s.

## Changements proposés (texte, non appliqués)

Textes pour l'option (a), l'escalade. Pour l'option (b), remplacer l'escalade par « tout le document quand ses passages font au plus 20 000 caractères ».

### DESIGN.md §5.3, ligne « Preuves »

> | Preuves pour la vérification de chaque option | énoncé + option | document entier | 3 par option, dédoublonnés ; **si une option reste indéterminable, revérification avec le document entier (§9.2)** |

Remplacer le paragraphe sous le tableau par :

> Recherche dense seule. Mesuré le 2026-12-02 (`evals/results/RETRIEVAL.md`) : le top-3 dense ne contient que 65 % des passages, hors citations, dont un vérifieur qui voit tout le document se sert ; le top-8 (83 %) ne change pas les verdicts. Ce qui réduit les options indéterminables, c'est la vue du document entier. D'où l'escalade (schéma Self-Route), réservée aux questions où le top-3 ne suffit pas. La recherche hybride (BM25 + dense, RRF) retrouve mieux les citations, surtout en français, mais pas assez pour changer les verdicts : elle n'est pas retenue pour le vérifieur.

### DESIGN.md §9.2, première phrase

> Entrée : la question, les passages cités et les preuves par option (§5.3). Si le vérifieur juge une option `not_determinable`, la question est revérifiée une fois avec tous les passages du document à la place des preuves, et ce second verdict est seul retenu (un seul appel de plus, compté dans le coût de la tentative). La fidélité (a) se juge sur les seuls passages cités, même quand le document entier est fourni.

### DESIGN.md §11.2

Ajouter une ligne sous le tableau :

> Escalade vers le document entier : 15 à 25 % des vérifications sont refaites avec tout le document. Le coût par vérification passe d'environ 0,0006 $ à 0,0007 $ sur un document de 10 000 caractères et à 0,00125 $ sur un document de 100 000 caractères. Avec les régénérations évitées, cela fait environ +11 % par question livrée à 40 pages (`evals/results/RETRIEVAL.md`).

### DESIGN.md §22, nouvelle décision

> | C-22 | Vérification en top-3, revérifiée sur le document entier quand une option reste indéterminable (escalade) | Top-3 seul ; top-8 ; recherche hybride ; seuil de taille ; document entier partout | Mesuré (RETRIEVAL.md) : la vue du document entier divise par deux les options indéterminables, ce que ni le top-8 ni l'hybride ne font ; l'escalade obtient l'acceptation du document entier pour la moitié de son coût par vérification (+11 % par question à 40 pages, contre +65 %) |

### DESIGN.md §9.3, agrégation

Ajouter avant la règle « Clé exacte » :

> Une option `not_determinable` déclenche d'abord l'escalade (§9.2). La question n'échoue sur `key_exact` pour indétermination que si une option reste `not_determinable` avec le document entier.

### DESIGN.md §15, outillage ajouté par cette étude (indépendant de la décision)

Ajouter à la liste des commandes :

> - `quiztonic replay-verifier … --full-document` donne au vérifieur tous les passages du document au lieu des preuves récupérées (même prompt) ; `--evidence-k N` change le nombre de passages par option (3 par défaut, comme le produit). Le rapport enregistre le mode de preuve, les tokens d'entrée et de sortie par appel, la latence de chaque appel (p50 et p95, appels en échec compris) et le délai ; chaque issue garde les passages envoyés en mode top-k et, par option, le verdict et les passages que le vérifieur cite. Les fichiers portent `_full` ou `_top<N>` hors du mode par défaut, et le nom de la suite quand ce n'est pas `mini`.
> - `quiztonic retrieval-check --from <rapport.json> [--oracle <rejeu --full-document>] [--k N]` mesure, avec les seuls embeddings, la part des passages cités que les k premiers passages des requêtes « énoncé + option » contiennent, pour la recherche dense, BM25 et leur fusion RRF, sur les documents réels et sur des fenêtres de 12 à 100 passages. Avec `--oracle`, il mesure aussi la part des passages cités par un vérifieur qui a vu tout le document, hors citations, que la recherche aurait envoyée. Il écrit `evals/benchmark/<date>_retrieval_<suite>_<empreinte>.json` et `.md`.
> - **Suite `long`** : trois textes du domaine public de 23 à 51 pages (63 à 152 passages), FR et EN, texte, PDF et Markdown, pour mesurer la recherche ; les suites `mini` et `fiction` tiennent presque entières dans les preuves.

### PRD.md, F-13 (b)

Ajouter au critère d'acceptation :

> Le vérifieur lit les passages cités et les passages les plus proches de chaque option. Quand ils ne lui permettent pas de trancher une option, il relit la question avec le document entier.

### PRD.md, D3

Compléter la colonne « Conséquences » :

> Quand les passages récupérés ne suffisent pas, la vérification relit le document entier, car la recherche top-k ne permet pas de conclure qu'un fait est absent du document (`evals/results/RETRIEVAL.md`).

## Reproduire

```bash
uv run --env-file .env quiztonic eval --suite long --no-judge --no-langsmith --out evals/results/long
uv run --env-file .env quiztonic retrieval-check --from evals/results/long/2026-12-02_4627ea8a_nojudge_r1.json --from evals/results/long/2026-12-02_4627ea8a_nojudge_r2.json --oracle evals/benchmark/2026-12-02_replay_long_openai-gpt-oss-120b_full_5c400405.json
QUIZTONIC_GENERATION__LLM_TIMEOUT_S=180 uv run --env-file .env quiztonic replay-verifier --suite long --model openai/gpt-oss-120b --budget-usd 0.55 --from evals/results/long/2026-12-02_4627ea8a_nojudge_r1.json --from evals/results/long/2026-12-02_4627ea8a_nojudge_r2.json --full-document
```

Les autres rejeux changent `--full-document` en `--evidence-k 8`, ou ajoutent `--plant … --per-kind 30`.

Simulation de l'escalade (section 7), à partir de deux rapports de rejeu de la même suite :

```python
import json

def outcomes(path):
    return {o["item_index"]: o for o in json.load(open(path))["outcomes"]}

top3 = outcomes("evals/benchmark/2026-12-02_replay_long_openai-gpt-oss-120b_5c400405.json")
full = outcomes("evals/benchmark/2026-12-02_replay_long_openai-gpt-oss-120b_full_5c400405.json")
both = [i for i in top3 if i in full and None not in (top3[i]["accepted"], full[i]["accepted"])]
undecided = {i for i in both if any(v["status"] == "not_determinable" for v in top3[i]["option_verdicts"])}
accepted = sum(full[i]["accepted"] if i in undecided else top3[i]["accepted"] for i in both)
print(len(both), len(undecided), accepted / len(both))
```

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
