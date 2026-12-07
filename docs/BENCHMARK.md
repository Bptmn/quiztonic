# Le benchmark de QuizTonic, expliqué simplement

QuizTonic transforme un cours, un article ou un rapport en quiz à choix multiples. Chaque question cite le passage qui la justifie, et un second modèle vérifie les réponses avant la livraison. Ce document explique comment on mesure la qualité de ces quiz, et pourquoi on peut croire les chiffres.

Depuis le 2026-12-04, ce benchmark s'appelle le **banc qualité** : il fabrique des quiz et mesure leur qualité. Il a un voisin, le **banc lecture**, qui vérifie seulement comment les fichiers sont lus, sans modèle et gratuitement (voir [section 8](#8-les-commandes)). Le dossier garde son nom, `bench-v1`, et les anciennes suites d'essai `mini`, `fiction` et `long` sont retirées : leurs documents font partie du banc qualité.

Pour le détail : la méthode et ses sources sont dans [la note de stratégie](research/BENCHMARK_STRATEGY.md), la fiche technique du jeu de documents dans [`evals/datasets/bench-v1/README.md`](../evals/datasets/bench-v1/README.md) et la première mesure dans [`evals/results/bench-v1/REFERENCE.md`](../evals/results/bench-v1/REFERENCE.md).

> **En bref**
>
> - **À quoi il sert** : dire si un changement de prompt, de modèle ou de réglage rend QuizTonic meilleur, pire, ou ne change rien, sur 33 documents qui ne bougent jamais.
> - **Au quotidien** : les tests gratuits à chaque changement ; le test rapide (environ 0,08 $) pour vérifier que rien ne casse ; le jeu d'entraînement (environ 0,55 $) pour mesurer ; puis la comparaison, qui dit si l'écart dépasse le hasard.
> - **Ce que dit la version 1** : 99 % des questions demandées sont livrées, et 2 % des questions livrées ont un défaut selon la référence. Mais 4 questions sur 5 se devinent sans lire le document, quand le hasard en donnerait 1 sur 4.
> - **À quel point se fier à la référence** : elle est faite par des modèles (Claude, contrôlé par Mistral), pas par des personnes. Claude se trompe rarement sur la bonne réponse, mais il est sévère : une partie des défauts qu'il signale sont sans doute de fausses alertes.
> - **Pour aller plus loin** : les chiffres clés en [section 9](#9-résultats-de-référence-version-1), les décisions à prendre en [section 10](#10-ce-qui-reste-à-décider).

## 1. Pourquoi un benchmark

Changer un prompt ou un modèle peut améliorer une chose et en abîmer une autre. Pour le savoir, il faut une **règle graduée qui ne bouge pas** : les mêmes documents, les mêmes questions demandées, les mêmes calculs, à chaque mesure. Le benchmark est cette règle.

Il répond à une seule question : **ce changement rend-il QuizTonic meilleur, pire, ou ne change-t-il rien de visible ?** Il ne sert pas à comparer QuizTonic à d'autres outils.

## 2. Ce qu'on mesure

Pour chaque question livrée :

- **La bonne réponse est-elle juste ?** Le document l'établit-il vraiment ?
- **Les mauvaises réponses sont-elles vraiment fausses ?** Une mauvaise réponse que le document confirme, ou qu'il ne permet pas d'écarter, rend la question injuste.
- **La citation prouve-t-elle la réponse ?** Le passage cité doit exister dans le document (vérifié à 100 %, sans exception) et suffire à justifier la réponse.

Pour chaque quiz :

| Mesure | En clair |
|---|---|
| Couverture | La part des parties du document qui ont au moins une question. |
| Questions devinables | La part des questions qu'un modèle réussit **sans lire le document**. Trop haute, le quiz teste le bon sens plus que la lecture. |
| Questions livrées | La part des questions demandées qui arrivent. Une question refusée par le vérifieur est refaite ; si le temps manque, elle manque. |
| Refus au premier essai | La part des questions que le vérifieur refuse la première fois. Chaque refus coûte un nouvel essai. |
| Coût par question | En dollars, tout compris : génération, vérification, recherche des passages. |
| Durée | Le temps pour un document entier, et surtout le pire temps courant (95 % des documents font mieux). |

Et pour le vérifieur lui-même, **des erreurs plantées exprès** : on prend des questions qu'il a acceptées, on les abîme volontairement, puis on les lui fait relire. Trois sortes d'erreurs : la bonne réponse prévue remplacée par une mauvaise ; une mauvaise réponse remplacée par une affirmation vraie ; le passage cité remplacé par son voisin dans le document (« citation décalée »). On compte combien il en attrape.

## 3. Les documents

- **33 documents, 364 questions demandées.** 25 en français, 8 en anglais, de 2 à 86 pages.
- **Des domaines variés** : droit, médecine et pharmacie, chimie, physique, économie, gestion, histoire, sociologie, informatique, cybersécurité, intelligence artificielle, plus des cours d'école et des textes officiels.
- **Plusieurs formats** : texte, Markdown et PDF aujourd'hui ; le même contenu existe aussi en Word, PowerPoint, HTML, PDF scanné, OpenDocument et EPUB, pour mesurer l'effet du format quand ces entrées arriveront.
- **Des licences libres seulement**, notées pour chaque fichier : domaine public, CC0, CC BY, Licence Ouverte, et CC BY-SA pour des données. Jamais de document personnel.

Deux choix comptent particulièrement :

- **Des documents récents.** La plupart des documents ajoutés ont été publiés en 2025 ou 2026, après la période d'entraînement des modèles. Un modèle qui les aurait déjà lus pourrait répondre de mémoire et fausser la mesure.
- **Des textes aux faits inventés.** Trois cours décrivent des lieux, des lois et des dates qui n'existent pas. Sur eux, impossible de deviner : seule la lecture permet de répondre. Ils montrent ce qui se devine ailleurs.

Les documents sont partagés en deux jeux, comme un élève qui révise sur des exercices puis passe un examen :

- **Le jeu d'entraînement** (`dev`, 16 documents) sert à régler les prompts et les modèles, autant de fois que nécessaire. Il contient tous les documents déjà vus pendant les réglages précédents.
- **Le jeu d'examen** (`test`, 17 documents) n'est jamais vu pendant les réglages. On ne le lit qu'aux grandes étapes, **3 fois au plus par version**. Sinon, à force de regarder ses résultats, on finirait par régler QuizTonic pour lui, et il ne dirait plus rien de nouveau.

## 4. Les niveaux de mesure

```mermaid
flowchart LR
    A["Gratuit<br/>tests, lecture des documents<br/>à chaque changement"] --> B["Test rapide<br/>3 documents<br/>≈ 0,08 $"]
    B --> C["Entraînement<br/>16 documents<br/>≈ 0,55 $"]
    C --> D["Complet<br/>33 documents<br/>≈ 1,10 $"]
    C -.-> E["Examen<br/>17 documents<br/>≈ 0,55 $, 3 fois par version"]
```

| Niveau | Quand le lancer | Coût |
|---|---|---|
| **Gratuit** : tests automatiques, intégrité des fichiers, lecture des documents | À chaque changement de code | 0 $ |
| **Test rapide** (3 documents) | Pour vérifier qu'un changement ne casse rien avant de mesurer | ≈ 0,08 $ |
| **Entraînement** (16 documents) | Pour comparer deux réglages | ≈ 0,55 $ |
| **Complet** (33 documents) | Pour une nouvelle référence | ≈ 1,10 $ |
| **Examen** (17 documents) | Aux grandes étapes seulement, avec une raison écrite | ≈ 0,55 $ |

Ces coûts sont des ordres de grandeur, sans le juge. Avant une mesure, `make quality-estimate TIER=dev` (gratuit) donne l'estimation à jour : il part du coût par question du dernier run de la même configuration.

### Mesurer un seul genre de question : les profils

Le benchmark fixe, document par document, les questions demandées : leur nombre, et un mélange de difficultés (20 à 30 % de faciles) et de types (environ 30 % de questions à plusieurs bonnes réponses). Ce mélange ne bouge jamais, puisque le dossier est figé.

Or la phase qualité commence par les **questions faciles à une seule bonne réponse**, et ne passe aux autres qu'une fois celles-ci bonnes. Pour les mesurer seules sans toucher au dossier, une mesure peut prendre un **profil** :

- `mixed` (par défaut) : le mélange du benchmark, tel quel ;
- `easy-single` : toutes les questions faciles, à une seule bonne réponse. Chaque document garde son nombre de questions, sa zone éventuelle et sa graine : seul le genre de question change.
- `medium-single` et `hard-single` : de même, toutes les questions moyennes, ou toutes difficiles, à une seule bonne réponse ([DIFFICULTY_LEVELS.md](research/DIFFICULTY_LEVELS.md)).

Exemple : `make quality-smoke ARGS="--profile easy-single"`. La mesure note son profil (dans son nom de fichier, son en-tête et l'historique), et l'outil de comparaison **refuse deux mesures de profils différents**, comme il refuse deux mesures qui n'ont pas lu le même texte : elles n'ont pas posé les mêmes questions. Les mesures faites avant les profils comptent comme `mixed`. D'autres profils pourront suivre (questions moyennes, par exemple), chacun sous un nouveau nom : un profil déjà utilisé ne change jamais de définition.

Le juge de qualité ajoute environ 0,024 $ par question : 4,4 $ pour le jeu d'entraînement, 8,7 $ pour le niveau complet, soit environ 8 fois le coût de la génération. Il ne tourne donc pas par défaut (section 5). Chaque commande payante exige un plafond de dépense et s'arrête quand il est atteint.

## 5. La référence : qui dit qu'une question est bonne ?

Pour savoir si le vérifieur fait bien son travail, il faut une référence : pour chaque question, un avis sûr sur chaque réponse proposée. 220 questions écrites par QuizTonic, acceptées ou refusées par le vérifieur, ont été annotées ainsi.

**Pas de vérification humaine dans cette version.** Annoter 220 questions demandait des heures de lecture. La référence est donc faite par des modèles plus puissants que ceux du produit, avec des garde-fous :

1. **Claude, avec un raisonnement poussé**, lit chaque document en entier et juge chaque réponse : vraie, fausse ou impossible à trancher d'après le document. Il ne voit ni la bonne réponse prévue, ni l'avis du vérifieur.
2. **Mistral Large**, d'une autre famille de modèles, fait le même travail de son côté. C'est un second avis indépendant : Claude et le générateur du produit sont tous deux des modèles d'Anthropic, et pourraient partager les mêmes angles morts.
3. **Quand les deux ne concluent pas la même chose**, une passe d'arbitrage relit le document et les deux raisonnements, sans savoir lequel vient de qui. Ces questions sont marquées « confiance basse ».
4. **La fiabilité de Claude est mesurée** sur 200 questions de lecture publiques (Belebele, publiées par Meta) dont la bonne réponse a été vérifiée par des personnes. Claude trouve la bonne réponse 195 fois sur 200 (97,5 %). Mais il est sévère. Sur les 148 questions affirmatives, toutes justes (les autres sont des « Laquelle n'est pas… », comptées à part), il en marque presque 1 sur 5 comme défectueuse, le plus souvent parce qu'il juge une mauvaise réponse impossible à trancher d'après le texte. S'il tolérait ce cas, il n'en marquerait plus que 1 sur 15.

**Résultat.** Claude et Mistral donnent la même étiquette à 98 % des réponses proposées, mais ne signalent pas les mêmes questions comme défectueuses : Claude en voit 12, Mistral 6, dont 2 en commun. Les 14 désaccords ont été arbitrés, toujours en faveur de Claude : le second avis n'a changé aucun verdict. La référence compte donc 12 questions défectueuses sur 220 ; 204 questions sont en confiance haute, 14 en confiance basse, 2 entre les deux.

Vu la sévérité de Claude sur Belebele, **une partie de ces 12 défauts peut être de fausses alertes** : 6 d'entre eux ne tiennent qu'à une mauvaise réponse jugée impossible à trancher, et 10 sont en confiance basse.

**Ce qu'elle montre.** Le vérifieur laisse passer peu de défauts : 2 % des questions livrées. Mais il refuse beaucoup de bonnes questions, surtout quand une mauvaise réponse reste « impossible à trancher » : le document ne dit ni qu'elle est vraie, ni qu'elle est fausse.

D'où la **règle (b)**, adoptée le 2026-12-04 : dans ce cas, la question n'est plus refusée d'office. Un troisième modèle, d'une autre famille que les deux premiers, relit la question et ses passages sans connaître la bonne réponse ; s'il trouve une autre réponse défendable, la question est refusée et régénérée. Sur les 220 questions relues, le vérifieur garde alors 83 % des bonnes questions au lieu de 54 %, et il arrête 9 défauts sur 12 au lieu de 10. Le défaut qui passe en plus est un cas limite : une mauvaise réponse que la référence elle-même ne sait pas trancher, en confiance basse.

**Les limites, honnêtement :**

- C'est une **référence de modèles**, pas une vérité humaine. Le score sur Belebele dit à quel point s'y fier, sur des textes courts.
- **Biais de famille** : Claude juge des questions écrites par un autre modèle Claude. Mistral sert de contrepoids, mais une erreur partagée par les deux passerait. Et l'arbitre est lui aussi un Claude : le second avis désigne les cas discutables plus qu'il ne corrige Claude.
- **Recommandation** : faire vérifier une dizaine de questions par une personne, plus tard, pour consolider. C'est facultatif ; la page d'annotation reste disponible.

**Le juge, noté à son tour (2026-12-04).** Le juge est un modèle de Google qui note les questions livrées, pour l'évaluation seulement. On l'a comparé à cette référence, et à des erreurs glissées exprès dans de bonnes questions :

- **Bonne réponse exacte** : fiable. Sur le jeu d'examen, il repère 8 questions fausses sur 8 et n'accuse à tort aucune des 22 bonnes.
- **Citation qui prouve la réponse** : fiable, avec une réserve. Il repère les 11 citations décalées sur 11 et n'accuse à tort qu'une bonne question sur 45, mais presque tous ces défauts étaient grossiers.
- **Mauvaises réponses plausibles, difficulté, énoncé compréhensible seul** : la référence ne couvre pas ces points. Les notes du juge restent indicatives.

Le juge ne compte plus comme une erreur une mauvaise réponse seulement « impossible à trancher » : c'est la règle (b) du produit qui traite ce cas. Avec l'ancienne règle, il accusait à tort 15 à 20 % des bonnes questions. Détail : [`evals/results/bench-v1/JUDGE_CALIBRATION.md`](../evals/results/bench-v1/JUDGE_CALIBRATION.md).

**Quand le lancer** : pas par défaut. On l'active (`--judge`) sur le jeu d'entraînement quand un changement peut toucher la justesse des réponses (modèle ou prompt de génération ou de vérification), et sur la mesure complète de référence d'une version.

## 6. Lire un résultat sans se tromper

- **Une mesure varie toute seule.** Deux passages identiques ne donnent pas le même résultat, car les modèles ne répondent jamais deux fois pareil. Entre trois passages identiques, les questions livrées ont varié d'environ 3 points et les refus au premier essai de 6 points.
- **Un intervalle de confiance** encadre la vraie valeur : « 98 % [95 ; 99] » veut dire que la vraie valeur est très probablement entre 95 et 99 %. Plus il y a de questions, plus l'intervalle est étroit.
- **On ne compare que des mesures de même version** du benchmark et de même niveau, **qui ont lu le même texte**. Quand on change la façon de lire les documents (un PDF découpé autrement, par exemple), les mesures d'avant et d'après ne portent plus sur le même texte. Chaque mesure note donc une empreinte du texte qu'elle a lu, et l'outil de comparaison refuse deux mesures dont les empreintes diffèrent. Les mesures plus anciennes, dont la référence actuelle, n'ont pas cette empreinte : l'outil les compare quand même, mais avec un avertissement.
- **On ne compare que des mesures de même profil** (section 4) : une mesure de questions faciles et une mesure du mélange habituel n'ont pas posé les mêmes questions. L'outil de comparaison et les rejeux refusent de les mêler.
- **On compare document par document**, pas des moyennes globales : chaque document sert de témoin à lui-même, ce qui élimine une grande partie du hasard.
- **On ne conclut jamais sur quelques points d'un seul passage.** Si l'écart est petit, on répète la mesure (3 fois au plus de chaque côté, décidé à l'avance).

## 6 bis. Comparer avec un modèle seul

Que gagne-t-on à passer par QuizTonic plutôt que de donner le document entier à un modèle et de lui demander un quiz ? La commande `bench baseline` le mesure : un seul appel par document, le même texte que celui que lit QuizTonic, le même nombre de questions, les mêmes difficultés et les mêmes règles de rédaction, résumées. Personne ne vérifie ni ne corrige la réponse : c'est ce que recevrait un utilisateur.

Les questions obtenues passent ensuite par les contrôles automatiques de QuizTonic (la citation existe-t-elle mot pour mot dans le document ? la bonne réponse est-elle justifiée ? l'énoncé demande-t-il « laquelle n'est pas » ?), puis, sur un échantillon, par le juge. Ces résultats sont rangés à part (`evals/results/bench-v1/baselines/`) : ce n'est pas QuizTonic, on ne les compare pas avec l'outil de comparaison habituel.

## 7. Faire évoluer le benchmark

- **Une version figée ne change jamais.** Chaque fichier est identifié par son empreinte : modifier un seul caractère fait échouer les tests automatiques.
- **Ajouter sans changer ce qu'on mesure** (des étiquettes, de la documentation, un composant) donne une version mineure : 1.0.0, puis 1.1.0, puis 1.2.0. Les mesures anciennes restent comparables.
- **Changer les documents, les questions demandées ou les seuils** donne un nouveau dossier, `bench-v2`, mesuré une fois avec l'ancienne référence pour faire le pont.
- **Copie de sauvegarde** : les fichiers téléchargés (environ 40 Mo de PDF et de documents) sont aussi déposés dans la release GitHub `bench-v1`, car un lien peut mourir. Si le dépôt est recréé, il faut recopier cette release.

## 8. Les commandes

| Commande | Ce qu'elle fait | Coût |
|---|---|---|
| `make test` | Tous les tests automatiques, dont l'intégrité du benchmark | 0 $ |
| `make quality-fetch` | Télécharge les documents et vérifie leurs empreintes | 0 $ |
| `make quality-verify` | Vérifie que rien n'a changé dans le benchmark | 0 $ |
| `make quality-estimate TIER=dev` | Estime le coût d'une mesure (`ARGS="--profile easy-single"` pour un profil) | 0 $ |
| `make quality-smoke` | Test rapide, 3 documents (`ARGS="--profile easy-single"` : questions faciles à une seule bonne réponse) | ≈ 0,08 $ |
| `make quality-dev` | Jeu d'entraînement | ≈ 0,55 $ |
| `make quality-test REASON="…"` | Jeu d'examen, aux grandes étapes | ≈ 0,55 $ |
| `make quality-compare BASE=… CAND=…` | Dit si l'écart entre deux mesures dépasse le hasard | 0 $ |
| `quiztonic quality belebele` | Le vérifieur sur les 200 questions Belebele | ≈ 0,16 $ |
| `quiztonic quality annotate-llm` | Annotation par un modèle d'une autre famille | ≈ 0,30 $ |
| `quiztonic quality belebele-labels` | Score d'un annotateur sur Belebele | 0 $ |
| `quiztonic quality agreement` | Accord entre annotateurs, qualité du vérifieur | 0 $ |
| `quiztonic quality judge-calibrate` | Note le juge contre la référence et des erreurs plantées | ≈ 0,85 $ par jeu |
| `quiztonic quality judge-report` | Réécrit le rapport lisible d'un calibrage du juge | 0 $ |
| `quiztonic quality baseline --dry-run` | Estime ce que coûterait la comparaison avec un modèle seul | 0 $ |
| `quiztonic quality baseline` | Ce qu'un modèle seul produit en lisant chaque document en entier, sans vérification (§6 bis) | ≈ 0,05 $ à 0,5 $ par modèle |
| `quiztonic quality baseline-judge` | Le juge sur un échantillon de questions d'une mesure | ≈ 0,024 $ par question |
| `quiztonic quality baseline-compare` | Tableau côte à côte de QuizTonic et des modèles seuls | 0 $ |

Le **banc lecture**, gratuit et hors ligne, complète ces commandes :

| Commande | Ce qu'elle fait | Coût |
|---|---|---|
| `make reading-bench-check` | Montre ce que la lecture des documents du banc qualité a changé | 0 $ |
| `make reading-fetch` | Télécharge le corpus multi-format (environ 150 fichiers de tous formats) et fabrique ses fichiers synthétiques | 0 $ |
| `make reading-check` | Fait lire tout le corpus et compare au résultat attendu | 0 $ |

Les anciens noms (`make bench-…`, `quiztonic bench …`, `make corpus`, `make corpus-check`) marchent encore pendant une version, avec un avertissement.

## 9. Résultats de référence (version 1)

Configuration mesurée le 2026-12-03 : génération par Claude Haiku 5.5, vérification par gpt-oss-120b (OpenAI). Juge non lancé : il n'était pas encore calibré.

| Mesure | Résultat |
|---|---|
| Questions livrées | 359 sur 364 (99 %). Les 5 manquantes viennent du délai de 2 minutes. |
| Citations retrouvées dans le document | 100 % |
| Couverture du document | 92 % |
| Refus au premier essai | environ 1 question sur 3, contre environ 1 sur 4 sur la petite suite `mini`, dont les quatre textes de manuel scolaire sont bien connus des modèles. Ici, les documents connus des modèles sont refusés 20 % du temps, les plus récents 41 %, et les questions difficiles 48 %. |
| Coût par question | environ 0,003 $, soit 1 $ pour tout le benchmark |
| Pire temps courant | environ 115 s par document : au-dessus de la cible de 90 s du PRD, mais les documents du benchmark demandent jusqu'à 20 questions, contre 10 pour le quiz de la cible (la suite `mini`, 8 à 10 questions par document, est à 84 s). |
| Questions devinables sans lire | 4 sur 5, quand le hasard en donne 1 sur 4 ; 38 % sur les textes aux faits inventés. Une mesure plus ancienne donnait 56 % sur deux de ces textes : d'autres questions (59 sur trois runs, contre 29 ici sur un seul), et des échantillons trop petits pour départager les deux chiffres. |
| Erreurs plantées exprès et attrapées (section 2) | 38 bonnes réponses remplacées sur 38, 76 mauvaises réponses rendues vraies sur 76, mais seulement 9 citations décalées sur 38 : le vérifieur ne contrôle presque pas que le passage cité est le bon. |
| Défauts parmi les questions livrées, selon la référence | 2 % |
| Bonnes questions Belebele refusées par le vérifieur | plus d'1 sur 3 ; 1 sur 8 avec la règle (b) |
| Fiabilité de Claude, la référence (Belebele) | bonne réponse dans 97,5 % des cas |
| Accord entre Claude et Mistral | 98 % des étiquettes ; 14 désaccords sur le verdict, arbitrés |

Entre deux mesures identiques, la livraison a varié d'environ 3 points et le refus au premier essai de 6 points (section 6). Synthèse complète : [`evals/results/bench-v1/REFERENCE.md`](../evals/results/bench-v1/REFERENCE.md).

**Depuis le 2026-12-04 (règle (b) et questions « Laquelle n'est pas… » interdites)**, sur le jeu d'entraînement : toutes les questions livrées (182 sur 182), environ 1 refus au premier essai sur 5 au lieu de 1 sur 3, un coût par question en baisse d'environ 20 % (0,0022 $) et des documents servis plus vite. Un seul run, mais les écarts dépassent nettement le bruit. Détail : [`evals/results/bench-v1/RULE_B.md`](../evals/results/bench-v1/RULE_B.md).

L'historique de toutes les mesures est dans [`evals/results/bench-v1/HISTORY.md`](../evals/results/bench-v1/HISTORY.md).

## 10. Ce qui reste à décider

| Décision | Recommandation | Coût |
|---|---|---|
| **Le juge dans le benchmark** | Pas par défaut ; l'activer sur le jeu d'entraînement quand un changement touche la justesse des réponses, et sur la mesure complète de référence d'une version (section 5). | ≈ 4,4 $ par jeu d'entraînement, ≈ 8,7 $ en complet |
| **Vérifier les critères pédagogiques du juge** (mauvaises réponses plausibles, difficulté) | Réutiliser les étiquettes de l'étude de devinabilité pour les mauvaises réponses, et étiqueter un petit échantillon pour la difficulté, une fois la frontière facile/moyen tranchée. | ≈ 1,5 à 2 $, puis ≈ 1 à 1,5 $ |
| **Facultatif** : une dizaine de questions vérifiées par une personne | Les prendre parmi les 14 en confiance basse. | 0 $, environ une demi-heure |

## 11. Limites connues

- **Des questions trop faciles à deviner** : sans lire le document, un modèle trouve la bonne réponse de 4 questions sur 5, quand le hasard en donne 1 sur 4 (38 % sur les textes aux faits inventés ; voir la section 9 pour l'ancien chiffre de 56 %).
- **Le délai de 2 minutes par document** fait manquer quelques questions sur les longs documents.
- **Le vérifieur refuse encore des bonnes questions** : avec la règle (b), il en garde 83 % sur l'échantillon de la référence, sous le seuil de 90 % du PRD. Les questions « Laquelle n'est pas… » ne sont plus produites : la génération les interdit et un contrôle automatique les refuse.
- **Le juge n'est calibré que pour la bonne réponse et la citation** : ses notes sur les mauvaises réponses, la difficulté et l'énoncé ne sont pas publiées comme des mesures. Il est aussi cher : environ 8 fois le coût de la génération.
- **La référence est faite par des modèles**, sans contrôle humain (section 5).
- **Le fournisseur exact qui sert chaque modèle** n'est pas encore enregistré avec chaque mesure.

## 12. Petit glossaire

| Terme | Sens |
|---|---|
| Clé | La ou les bonnes réponses prévues d'une question. |
| Distracteur | Une mauvaise réponse proposée. |
| Vérifieur | Le modèle qui relit chaque question avant la livraison et peut la refuser. |
| Juge | Le modèle qui note les questions livrées, pour l'évaluation seulement. |
| `dev` / `test` | Le jeu d'entraînement et le jeu d'examen. |
| Version figée | Un état du benchmark qui ne change plus ; toute modification crée une nouvelle version. |
| Empreinte | Une suite de caractères calculée à partir d'un fichier ; elle change si le fichier change d'un octet. |
| Intervalle de confiance | La fourchette où se trouve très probablement la vraie valeur. |
| Belebele | Un jeu public de questions de lecture, en plusieurs langues, corrigées par des personnes. |
| Référence | L'avis jugé sûr sur chaque réponse proposée, qui sert à noter le vérifieur et le juge. Ici, faite par des modèles. |
| Confiance basse | Une question où Claude et Mistral ne concluent pas la même chose ; un arbitrage a tranché. |
| Règle (b) | La règle du vérifieur depuis le 2026-12-04 : une mauvaise réponse seulement « impossible à trancher » d'après le document ne fait plus refuser la question ; un troisième modèle, sans connaître la bonne réponse, vérifie alors qu'aucune autre réponse n'est défendable. |
| Sensibilité / spécificité | La part des questions défectueuses qu'un contrôle arrête, et la part des bonnes questions qu'il laisse passer. Le PRD demande au moins 0,80 et 0,90. |
