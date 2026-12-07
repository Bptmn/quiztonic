# Résultats des mesures

Ce dossier garde ce que les mesures de QuizTonic ont produit : les rapports bruts de chaque run et les documents de conclusion, qui répondent chacun à une question. Il ne contient pas de code : le code des mesures est dans `evals/`.

**Où en est la référence.** Le jeu `dev` a une référence valide pour le code actuel : [`bench-v1/runs/2026-12-04_dev_f6d0da0a_nojudge-3.md`](bench-v1/runs/2026-12-04_dev_f6d0da0a_nojudge-3.md), marquée « Réf. » dans [`bench-v1/HISTORY.md`](bench-v1/HISTORY.md). Les runs plus anciens lisent un autre texte (l'OCR, DESIGN C-36, a changé un document du jeu `dev` et deux du jeu `test`) : ne pas les comparer à elle. Le jeu `test` n'a pas encore de référence valide. L'état du projet est tenu dans [`docs/status.md`](../../docs/status.md).

## Ce que contient le dossier

- **Les documents de conclusion** : les fichiers en majuscules (`COST.md`, `OCR.md`…), ici et dans `bench-v1/`. Chacun commence par une ligne « État au … » qui dit s'il est encore valable (tableau ci-dessous).
- **Le banc qualité**, dans `bench-v1/` :
  - `runs/` : un rapport par run, lisible (`.md`) et complet (`.json`) ;
  - `components/` : les mesures de pièces séparées, sans générer de quiz : vérifieur rejoué sur des erreurs glissées exprès, questions publiques Belebele, contrôle à l'aveugle, test de réponse sans le document, calibrage du juge ; et les références faites par des modèles sur des runs entiers : `easy-single-reference/` (questions faciles) et `levels-reference/` (questions moyennes et difficiles, avec le niveau de chaque question ; conclusions dans [`docs/research/DIFFICULTY_LEVELS.md`](../../docs/research/DIFFICULTY_LEVELS.md)) ; les rejeux du vérifieur jugeant la fidélité sur les citations seules (`*_quotes_delivered*`, conclusions dans [`docs/research/CITATION_SUPPORT.md`](../../docs/research/CITATION_SUPPORT.md)) ; `quote-extension/` (citations élargies à leurs phrases entières, jugées par Claude, même document) ;
  - `baselines/` : la comparaison avec un modèle seul (voir `PLAIN_LLM.md`) ;
  - `HISTORY.md` : une ligne par run, la colonne « Réf. » marque les références. Il est généré depuis `history.jsonl` : ne pas l'éditer à la main ;
  - `ingestion.json` : l'empreinte du texte lu dans chaque document, pour voir si la lecture des fichiers a changé (`make reading-bench-check`).
- **Les rapports des anciennes suites**, gardés comme historique : les fichiers `2026-*.md` et `.json` à la racine (suite `mini`), et les dossiers `fiction/` et `long/`. Ce sont les runs de `quiztonic eval`, du 2026-11-27 au 2026-12-02. Ces suites sont retirées depuis le 2026-12-04 et leurs documents font partie du jeu `dev` du banc qualité. Leurs chiffres ne se comparent pas aux runs du banc.
- **`ocr/`** : les rapports bruts des mesures de l'OCR (`quiztonic ocr-check`), résumés dans `OCR.md`.
- **`UNDETERMINED_sample.csv`** : l'échantillon de réponses classées une par une pour `UNDETERMINED.md`.

## Les documents de conclusion

Ce que veut dire l'état :

- **à jour** : décrit le produit actuel, on peut s'y fier ;
- **historique** : la décision qui en est sortie tient, mais les chiffres, les commandes ou les suites ont changé depuis. À lire pour comprendre pourquoi ;
- **dépassé** : sa conclusion a été remplacée. Ne pas l'appliquer ; la ligne d'état dit où regarder.

| Document | La question | État |
|---|---|---|
| [`OCR.md`](OCR.md) | Quel modèle lit les pages PDF sans texte, avec quelle qualité, pour quel coût ? | à jour |
| [`bench-v1/JUDGE_CALIBRATION.md`](bench-v1/JUDGE_CALIBRATION.md) | Peut-on croire le juge qui note les questions livrées ? | à jour |
| [`bench-v1/PLAIN_LLM.md`](bench-v1/PLAIN_LLM.md) | Qu'apporte QuizTonic par rapport à un modèle seul qui lit tout le document ? | à jour |
| [`bench-v1/PROMPT_A.md`](bench-v1/PROMPT_A.md) | Des mauvaises réponses écrites comme de vraies réponses rivales sont-elles plus dures à écarter ? | à jour |
| [`bench-v1/RULE_B.md`](bench-v1/RULE_B.md) | Que gagne-t-on à ne plus refuser d'office une question quand le vérifieur ne tranche pas une mauvaise réponse ? | à jour |
| [`bench-v1/REFERENCE.md`](bench-v1/REFERENCE.md) | Que donne la première mesure du banc qualité, et quel écart n'est que du hasard ? | dépassé |
| [`RETRIEVAL.md`](RETRIEVAL.md) | Le vérifieur doit-il voir tout le document ou quelques passages ? | dépassé |
| [`BENCHMARK.md`](BENCHMARK.md) | Quels modèles choisir pour générer et pour vérifier ? | historique |
| [`COST.md`](COST.md) | Peut-on baisser le coût par question sans changer de modèle ? | historique |
| [`TUNING.md`](TUNING.md) | Comment faire accepter les questions difficiles sans relâcher le vérifieur ? | historique |
| [`UNDETERMINED.md`](UNDETERMINED.md) | Que faire quand le vérifieur ne peut pas trancher une mauvaise réponse ? | historique |

## Comment les fichiers sont nommés

- **Runs du banc qualité** : `bench-v1/runs/<date>_<niveau>_<config>[_nojudge][_rN][-N]`.
  - Le niveau est `smoke`, `dev`, `test` ou `full`.
  - `<config>` est l'empreinte de la configuration (modèles, prompts, réglages) sur 8 caractères : deux runs de même empreinte mesurent le même système.
  - `_nojudge` : le juge n'a pas tourné.
  - `_rN` : N-ième run d'une même commande lancée avec `--repeat`.
  - `-2`, `-3` : un nouveau run qui aurait eu le même nom qu'un run existant.
- **Anciennes suites** : `<date>_<config>[_nojudge][_rN | _xN]`, où `_xN` est la synthèse de N répétitions.
- **Composants et lignes de base** : la date, la mesure (`answer` pour le test de réponse, `replay` pour le vérifieur rejoué, `judge-calibration`…), le plus souvent le modèle, puis une empreinte des entrées.
- Chaque rapport existe en `.md`, à lire, et en `.json`, complet, que relisent les commandes de comparaison et de rejeu.

## Par où commencer

1. [`docs/BENCHMARK.md`](../../docs/BENCHMARK.md) : comment on mesure la qualité, en langage simple.
2. [`bench-v1/HISTORY.md`](bench-v1/HISTORY.md) : tous les runs du banc qualité, d'un coup d'œil.
3. Les documents à jour, du plus utile au plus spécialisé : `RULE_B.md` et `PROMPT_A.md` (les deux derniers changements de la génération), `PLAIN_LLM.md`, `OCR.md`, puis `JUDGE_CALIBRATION.md` avant d'utiliser le juge.

Les documents historiques et dépassés ne servent qu'à retrouver pourquoi une décision a été prise.

## Quatre choses s'appellent « benchmark »

- [`docs/BENCHMARK.md`](../../docs/BENCHMARK.md) : l'explication simple du banc qualité (méthode, niveaux, commandes, coûts). C'est celui à lire.
- [`evals/results/BENCHMARK.md`](BENCHMARK.md) : le journal du choix des modèles du 2026-12-02, mesuré sur l'ancienne suite `mini`. Historique.
- `evals/benchmark/` : un dossier de rapports bruts. Il garde ceux de l'ancienne commande `quiztonic benchmark` (listes de modèles candidats, runs par candidat), et reçoit par défaut ceux des commandes de rejeu (`replay-verifier`, `retrieval-check`, `answer-check`, `key-rules`, `blind-solve`).
- `evals/bench/` : le code Python du banc qualité (manifeste, intégrité, runs, comparaison, statistiques, annotation, calibrage du juge, ligne de base). Les documents figés qu'il mesure sont dans `evals/datasets/bench-v1/`.
