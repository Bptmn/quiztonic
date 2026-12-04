# État du projet

> Page tenue à jour par chaque pull request qui change une version, un réglage par défaut, une mesure de référence ou une décision en attente. Dernière mise à jour : 2026-12-04.

## En bref

- **Le MVP est livré** (2026-11-27). L'itération 1 porte sur le coût et la qualité des questions, et sur les formats d'entrée.
- **Documents de référence** : [PRD](../PRD.md) 0.22 (quoi et pourquoi), [DESIGN](../DESIGN.md) 0.28 (comment), plus une version « 0.next » qui résume la revue du 2026-12-04, en cours de fusion.
- **Aucune mesure de référence n'est valide pour le code actuel.** L'OCR (DESIGN 0.27) a changé le texte lu de trois documents du banc qualité. La prochaine mesure `dev` doit être marquée comme référence.
- **Le travail en cours n'est pas écrit ici**, il serait périmé en une heure. Il est dans les pull requests ouvertes (`gh pr list`), les branches `claude/*` et le tableau de suivi de la session de coordination.

## Versions

| Document | Version | Dernier changement |
|---|---|---|
| [PRD.md](../PRD.md) | 0.22 | Questions tranchées séparées des questions ouvertes |
| [DESIGN.md](../DESIGN.md) | 0.28 | Suites d'évaluation retirées ; deux bancs de mesure, qualité et lecture |
| Banc qualité ([`evals/datasets/bench-v1/`](../evals/datasets/bench-v1/README.md)) | 1.0.0 | Figé depuis le 2026-12-03 : 33 documents, jeux `dev` et `test` |

L'historique détaillé est en fin de chaque document.

## Ce qui est livré

- **Le cœur du MVP** (exigences P0) : quiz vérifiés depuis un texte, un Markdown ou un PDF. Chaque question cite son passage, un second modèle d'une autre famille vérifie, et un rapport donne le coût, la couverture et les avertissements. Le tout passe par une API REST avec clés client et erreurs normalisées, dans une image Docker. Bilan dans [MVP.md](MVP.md).
- **Depuis le MVP** :
  - contrôle à l'aveugle des options que le vérifieur ne sait pas trancher (DESIGN 0.18) ;
  - page de test `/demo` ;
  - OCR des pages PDF sans texte exploitable (F-35, DESIGN 0.27) ;
  - banc qualité figé et banc lecture (F-38, DESIGN 0.28) ;
  - rapport de coût qui signale un coût incomplet ou estimé (F-26, revue du 2026-12-04).
- **Pas encore** :
  - images de texte (F-36), Word et PowerPoint (F-39) ;
  - flashcards (F-29) ;
  - instance publique (question Q-1, itération 3) ;
  - traitements asynchrones (Q-14, après la v1).

## Configuration par défaut

| Tâche | Modèle | Rôle |
|---|---|---|
| Génération | `anthropic/claude-haiku-5.5` | Écrit les questions |
| Vérification | `openai/gpt-oss-120b` | Revérifie chaque question (autre famille que la génération) |
| Contrôle à l'aveugle | `deepseek/deepseek-v4-flash-0731` (raisonnement `low`) | Cherche une autre option défendable sans connaître la réponse |
| OCR | `google/gemini-3.1-flash-lite` | Lit les pages PDF sans texte exploitable |
| Embeddings | `openai/text-embedding-3-small` | Recherche de passages et détection des doublons |
| Juge | `google/gemini-4-hydrogen` | Mesures seulement, jamais l'API |

Source : `src/quiztonic/config.py` et DESIGN §10.2 et §13 (tous les réglages).

## Mesures de référence

| Niveau du banc | Run de référence | Valide pour le code actuel ? |
|---|---|---|
| `smoke` | aucun | — |
| `dev` | aucun en propre ; `2026-12-03_full_4627ea8a_nojudge` couvre `dev` et `test` | **Non** : antérieur à l'OCR, qui a changé le texte lu de `dinum-fr-guide-ia-agents` |
| `test` | même run (`full`) | **Non** : même raison, pour `hal-fr-graphes-connaissances` et `zenodo-en-model-cards` |

En attendant, comparer à une mesure fraîche du même code, et marquer la prochaine mesure `dev` comme référence (`quiztonic quality reference`).
Les runs sont listés dans [`evals/results/bench-v1/HISTORY.md`](../evals/results/bench-v1/HISTORY.md) ; la procédure est dans le skill `.claude/skills/benchmark`.

## Décisions en attente

- **Bloquer la lecture de `.env` par Claude** dans `.claude/settings.json` : à faire par Baptiste, ou à demander directement dans une session. Ajouter `"deny": ["Read(./.env)", "Read(./.env.*)"]` sous `permissions` (revue du 2026-12-04, point 6).
- **Marquer la prochaine mesure `dev` comme référence** (voir plus haut).
- **Plus tard, décidé le 2026-12-04** :
  - sortir les commandes de mesure du paquet vers `evals/` (point 2, deuxième temps) ;
  - mesurer la couverture des tests (point 8).
- **Questions produit ouvertes** : tableau de [PRD §12](../PRD.md), par exemple l'hébergement (Q-1) ou les valeurs par défaut des limites (Q-7).

## Où trouver le reste

- Toute la documentation, classée : [docs/README.md](README.md).
- La revue du projet du 2026-12-04 et ses décisions : [docs/review/2026-12-REVIEW.md](review/2026-12-REVIEW.md).
- Les mesures et leurs conclusions : [`evals/results/README.md`](../evals/results/README.md).
