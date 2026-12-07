# Documentation de QuizTonic

Par où commencer, selon ce que vous cherchez. Les documents sont en français ; le code, ses commentaires et les messages de commit sont en anglais.

## Pour comprendre le projet

| Document | Ce qu'il dit |
|---|---|
| [README](../README.md) (anglais) et [README.fr](../README.fr.md) | Ce que fait QuizTonic, démarrage rapide, où vont vos données |
| [TESTER.md](TESTER.md) ([English](TESTER.en.md)) | Guide pas à pas pour essayer QuizTonic avec sa propre clé OpenRouter, et envoyer son avis sans partager ses documents |
| [STATUS.md](STATUS.md) | Où en est le projet : versions, ce qui est livré, modèles par défaut, mesures de référence, décisions en attente |
| [PRD.md](../PRD.md) | Le produit : exigences (F-n, N-n), décisions produit (D-n), questions ouvertes (Q-n) |
| [DESIGN.md](../DESIGN.md) | L'architecture : déroulé d'une requête, ingestion, graphe, vérification, API, configuration ; choix de conception (C-n, §22) |
| [GLOSSAIRE.md](GLOSSAIRE.md) | Les termes du projet expliqués simplement (passage, zone, vérifieur, banc qualité…) |

## Pour faire tourner le service

| Document | Ce qu'il dit |
|---|---|
| [EXPLOITATION.md](EXPLOITATION.md) | Démarrer, clés client et leur rotation, plafond de crédit OpenRouter, traces LangSmith, journaux, limites, cache |
| [README.fr § Démarrage rapide](../README.fr.md#démarrage-rapide) | Lancer l'API en local ou dans Docker, et la page de test `/demo` |
| `/docs` sur le serveur lancé | Contrat de l'API, interactif (schéma brut : `/openapi.json`) |

## Pour mesurer la qualité

| Document | Ce qu'il dit |
|---|---|
| [BENCHMARK.md](BENCHMARK.md) | Le banc qualité expliqué simplement : pourquoi un jeu figé, comment lire une comparaison |
| [`evals/datasets/bench-v1/README.md`](../evals/datasets/bench-v1/README.md) | Fiche du banc qualité : documents, licences, niveaux `smoke`, `dev` et `test` |
| [`evals/results/README.md`](../evals/results/README.md) | Les résultats de mesure et les documents de conclusion, avec leur état |
| [`evals/datasets/corpus/README.md`](../evals/datasets/corpus/README.md) | Le banc lecture : corpus multi-format lu sans modèle |

## Études et décisions passées

| Dossier | Contenu |
|---|---|
| [review/](review/) | Revue complète du projet du 2026-12-04 : constats, corrections, décisions |
| [research/](research/) | Études (formats d'entrée, OCR libre, stratégie de benchmark, devinabilité, leviers de coût, phase qualité des questions faciles, niveaux de difficulté, citations qui prouvent la réponse, temps de réponse, usage de LangSmith…) ; chaque fichier commence par une ligne d'état |
| [MVP.md](MVP.md) | Bilan du MVP au 2026-11-27 et premières mesures (historique) |
| [superpowers/](superpowers/) | Plans et spécifications de chantiers déjà livrés (archivés, à ne pas réexécuter) |

## Publication et essais

| Document | Ce qu'il dit |
|---|---|
| [OPEN_SOURCE.md](OPEN_SOURCE.md) | Publication du dépôt : audit, décisions prises, réglages GitHub, liste d'actions |
| [CONTRIBUTING.md](../CONTRIBUTING.md), [SECURITY.md](../SECURITY.md) | Contribuer (en anglais) ; signaler une faille |

## Pour les sessions Claude

[`CLAUDE.md`](../CLAUDE.md) donne les règles de travail, les commandes et les erreurs à ne pas répéter ; le skill `.claude/skills/benchmark` donne la procédure de mesure. Les deux renvoient ici et à [STATUS.md](STATUS.md).
