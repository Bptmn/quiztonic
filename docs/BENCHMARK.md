# Le benchmark de QuizTonic, expliqué simplement

QuizTonic transforme un cours, un article ou un rapport en quiz à choix multiples. Chaque question cite le passage qui la justifie, et un second modèle vérifie les réponses avant la livraison. Ce document explique comment on mesure la qualité de ces quiz, et pourquoi on peut croire les chiffres.

Pour le détail : la méthode et ses sources sont dans [la note de stratégie](research/BENCHMARK_STRATEGY.md), la fiche technique du jeu de documents dans [`evals/datasets/bench-v1/README.md`](../evals/datasets/bench-v1/README.md) et la première mesure dans [`evals/results/bench-v1/REFERENCE.md`](../evals/results/bench-v1/REFERENCE.md).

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

Le juge de qualité ajoute environ 0,02 $ par question, soit 7 $ pour le niveau complet : il ne tourne pas tant qu'il n'est pas calibré (section 5). Chaque commande payante exige un plafond de dépense et s'arrête quand il est atteint.

## 5. La référence : qui dit qu'une question est bonne ?

Pour savoir si le vérifieur fait bien son travail, il faut une référence : pour chaque question, un avis sûr sur chaque réponse proposée. 220 questions écrites par QuizTonic, acceptées ou refusées par le vérifieur, ont été annotées ainsi.

**Pas de vérification humaine dans cette version.** Annoter 220 questions demandait des heures de lecture. La référence est donc faite par des modèles plus puissants que ceux du produit, avec des garde-fous :

1. **Claude, avec un raisonnement poussé**, lit chaque document en entier et juge chaque réponse : vraie, fausse ou impossible à trancher d'après le document. Il ne voit ni la bonne réponse prévue, ni l'avis du vérifieur.
2. **Mistral Large**, d'une autre famille de modèles, fait le même travail de son côté. C'est un second avis indépendant : Claude et le générateur du produit sont tous deux des modèles d'Anthropic, et pourraient partager les mêmes angles morts.
3. **Quand les deux ne concluent pas la même chose**, une passe d'arbitrage relit le document et les deux raisonnements, sans savoir lequel vient de qui. Ces questions sont marquées « confiance basse ».
4. **La fiabilité de Claude est mesurée** sur 200 questions de lecture publiques (Belebele, publiées par Meta) dont la bonne réponse a été vérifiée par des personnes. Claude trouve la bonne réponse 195 fois sur 200 (97,5 %). Il est en revanche sévère : il verrait un défaut dans près d'une bonne question sur cinq.

**Résultat.** Claude et Mistral donnent la même étiquette à 98 % des réponses proposées, mais ne signalent pas les mêmes questions comme défectueuses : Claude en voit 12, Mistral 6, dont 2 en commun. Les 14 désaccords ont été arbitrés, toujours en faveur de Claude. La référence compte donc 12 questions défectueuses sur 220 ; 204 sont en confiance haute, 14 en confiance basse.

**Ce qu'elle montre.** Le vérifieur laisse passer peu de défauts : 2 % des questions livrées. Mais il refuse beaucoup de bonnes questions, surtout quand une mauvaise réponse reste « impossible à trancher ».

**Les limites, honnêtement :**

- C'est une **référence de modèles**, pas une vérité humaine. Le score sur Belebele dit à quel point s'y fier, sur des textes courts.
- **Biais de famille** : Claude juge des questions écrites par un autre modèle Claude. Mistral sert de contrepoids, mais une erreur partagée par les deux passerait. Et l'arbitre est lui aussi un Claude : le second avis désigne les cas discutables plus qu'il ne corrige Claude.
- **Recommandation** : faire vérifier une dizaine de questions par une personne, plus tard, pour consolider. C'est facultatif ; la page d'annotation reste disponible.

## 6. Lire un résultat sans se tromper

- **Une mesure varie toute seule.** Deux passages identiques ne donnent pas le même résultat, car les modèles ne répondent jamais deux fois pareil. Entre trois passages identiques, les questions livrées ont varié d'environ 3 points et les refus au premier essai de 6 points.
- **Un intervalle de confiance** encadre la vraie valeur : « 98 % [95 ; 99] » veut dire que la vraie valeur est très probablement entre 95 et 99 %. Plus il y a de questions, plus l'intervalle est étroit.
- **On ne compare que des mesures de même version** du benchmark et de même niveau. L'outil de comparaison refuse les autres.
- **On compare document par document**, pas des moyennes globales : chaque document sert de témoin à lui-même, ce qui élimine une grande partie du hasard.
- **On ne conclut jamais sur quelques points d'un seul passage.** Si l'écart est petit, on répète la mesure (3 fois au plus de chaque côté, décidé à l'avance).

## 7. Faire évoluer le benchmark

- **Une version figée ne change jamais.** Chaque fichier est identifié par son empreinte : modifier un seul caractère fait échouer les tests automatiques.
- **Ajouter sans changer ce qu'on mesure** (des étiquettes, de la documentation, un composant) donne une version mineure : 1.0.0, puis 1.1.0, puis 1.2.0. Les mesures anciennes restent comparables.
- **Changer les documents, les questions demandées ou les seuils** donne un nouveau dossier, `bench-v2`, mesuré une fois avec l'ancienne référence pour faire le pont.
- **Copie de sauvegarde** : les fichiers téléchargés (environ 40 Mo de PDF et de documents) sont aussi déposés dans la release GitHub `bench-v1`, car un lien peut mourir. Si le dépôt est recréé, il faut recopier cette release.

## 8. Les commandes

| Commande | Ce qu'elle fait | Coût |
|---|---|---|
| `make test` | Tous les tests automatiques, dont l'intégrité du benchmark | 0 $ |
| `make bench-fetch` | Télécharge les documents et vérifie leurs empreintes | 0 $ |
| `make bench-verify` | Vérifie que rien n'a changé dans le benchmark | 0 $ |
| `make bench-check` | Montre ce que la lecture des documents a changé | 0 $ |
| `make bench-estimate TIER=dev` | Estime le coût d'une mesure | 0 $ |
| `make bench-smoke` | Test rapide, 3 documents | ≈ 0,08 $ |
| `make bench-dev` | Jeu d'entraînement | ≈ 0,55 $ |
| `make bench-test REASON="…"` | Jeu d'examen, aux grandes étapes | ≈ 0,55 $ |
| `make bench-compare BASE=… CAND=…` | Dit si l'écart entre deux mesures dépasse le hasard | 0 $ |
| `quiztonic bench belebele` | Le vérifieur sur les 200 questions Belebele | ≈ 0,16 $ |
| `quiztonic bench annotate-llm` | Annotation par un modèle d'une autre famille | ≈ 0,30 $ |
| `quiztonic bench belebele-labels` | Score d'un annotateur sur Belebele | 0 $ |
| `quiztonic bench agreement` | Accord entre annotateurs, qualité du vérifieur | 0 $ |

## 9. Résultats de référence (version 1)

Configuration mesurée le 2026-12-03 : génération par Claude Haiku 5.5, vérification par gpt-oss-120b (OpenAI). Juge non calibré, donc non lancé.

| Mesure | Résultat |
|---|---|
| Questions livrées | 359 sur 364 (99 %). Les 5 manquantes viennent du délai de 2 minutes. |
| Citations retrouvées dans le document | 100 % |
| Couverture du document | 92 % |
| Refus au premier essai | environ 1 question sur 3 |
| Coût par question | environ 0,003 $, soit 1 $ pour tout le benchmark |
| Pire temps courant | environ 115 s par document (10 à 20 questions) |
| Questions devinables sans lire | 4 sur 5 ; 38 % sur les textes aux faits inventés |
| Erreurs plantées exprès et attrapées | 38 clés fausses sur 38, 76 mauvaises réponses vraies sur 76, mais 9 citations décalées sur 38 |
| Défauts parmi les questions livrées, selon la référence | 2 % |
| Bonnes questions Belebele refusées par le vérifieur | plus d'1 sur 3 ; 1 sur 8 avec la règle (b) |
| Fiabilité de Claude, la référence (Belebele) | bonne réponse dans 97,5 % des cas |
| Accord entre Claude et Mistral | 98 % des étiquettes ; 14 désaccords sur le verdict, arbitrés |

Entre deux mesures identiques, la livraison a varié d'environ 3 points et le refus au premier essai de 6 points (section 6). Synthèse complète : [`evals/results/bench-v1/REFERENCE.md`](../evals/results/bench-v1/REFERENCE.md).

L'historique de toutes les mesures est dans [`evals/results/bench-v1/HISTORY.md`](../evals/results/bench-v1/HISTORY.md).

## 10. Limites connues

- **Des questions trop faciles à deviner** : sans lire le document, un modèle trouve la bonne réponse de 4 questions sur 5 (38 % sur les textes aux faits inventés).
- **Le délai de 2 minutes par document** fait manquer quelques questions sur les longs documents.
- **Le vérifieur refuse trop de bonnes questions**, surtout quand une mauvaise réponse reste impossible à trancher, et il ne sait pas juger les questions « Laquelle n'est pas… ».
- **Le juge de qualité n'est pas encore calibré** : ses notes ne sont pas publiées comme des mesures.
- **La référence est faite par des modèles**, sans contrôle humain (section 5).
- **Le fournisseur exact qui sert chaque modèle** n'est pas encore enregistré avec chaque mesure.

## 11. Petit glossaire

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
| Règle (b) | Une variante du vérifieur, à décider : accepter une question quand une mauvaise réponse est seulement « impossible à trancher » d'après le document, au lieu de la refuser. |
