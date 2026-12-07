# Référence des niveaux moyen et difficile (2026-12-07)

> **État au 2026-12-07** : à jour pour les questions moyennes (`medium/`, `medium-smoke/`). La référence des questions difficiles viendra avec la deuxième PR ([DIFFICULTY_LEVELS.md](../../../../../docs/research/DIFFICULTY_LEVELS.md), §7). Elle est faite par des modèles ; aucune étiquette n'a été vérifiée par une personne.

**Ce que c'est.** Les questions livrées d'un run ont été étiquetées d'après le document seul, selon la consigne [INSTRUCTIONS.md](INSTRUCTIONS.md) : chaque option vraie, fausse ou indéterminable, la force des citations, et **le niveau que la question demande vraiment** (facile, moyen, difficile). L'annotateur choisit le niveau le plus bas dont la définition convient entièrement, et le plus bas quand il hésite.

**Ce qu'elle dit** (détail au §6.4 de DIFFICULTY_LEVELS.md) :

| Dossier | Run | Questions | Bonne réponse fausse | Citation qui ne prouve pas | Niveau moyen confirmé |
|---|---|---|---|---|---|
| `medium/` | `2026-12-07_dev-medium-single_44748ea0_nojudge` (première consigne) | 182 | 2 (1,1 %) | 7 (3,9 %) | 59 (32 %) |
| `medium-smoke/` | `2026-12-07_smoke-medium-single_47c6db2c_nojudge` (consigne resserrée du générateur) | 28 | 0 | 0 | voir `labels-final.json` et DIFFICULTY_LEVELS.md §6.6 |

Fichiers de chaque dossier :

| Fichier | Contenu |
|---|---|
| `items.jsonl` | Les questions livrées, avec la bonne réponse voulue : pour le calcul, jamais montrée aux annotateurs |
| `labels-claude-high-pass1.json`, `labels-claude-high-pass2.json` | Deux passes à l'aveugle de Claude Opus 5.5, raisonnement poussé, sur des lots découpés autrement (pour `medium/` : 6 lots puis 5) ; justification par question avec les numéros de ligne |
| `labels-arbitration.json` | Les questions dont le verdict ou le niveau diffère entre les deux passes, tranchées par Claude au raisonnement maximal, qui voit les deux avis en A et B dans un ordre tiré au hasard (champ `order`) |
| `labels-final.json` | La référence (`levels_reference.py final`) : options et citations selon la règle du guide du vérifieur (§10), niveau commun aux deux passes (confiance `high`) ou celui de l'arbitrage (`low`) |

**Comment la refaire**, gratuitement, avec [`docs/research/scripts/levels_reference.py`](../../../../../docs/research/scripts/levels_reference.py) : `items`, `batches` (lots à l'aveugle, hors du dépôt, jamais commités : ils contiennent le texte des documents), `disputes`, `final`, `score`.

**Contrôles d'accès.** Chaque annotateur n'a reçu que la consigne et son lot (ou le lot d'arbitrage), avec l'interdiction d'ouvrir tout autre fichier, et n'a écrit que son fichier d'étiquettes.

**Biais à rappeler :**

- **Famille Anthropic.** Claude annote des questions écrites par un modèle Claude (Haiku), et l'arbitre est aussi un Claude. Il n'y a pas de second avis d'une autre famille pour ces dossiers : le budget est allé aux runs, et la seconde passe est une seconde lecture à l'aveugle de Claude.
- **Un annotateur sévère par construction.** « Le niveau le plus bas qui convient, le plus bas en cas de doute » range en facile une question dont la bonne réponse partage un mot distinctif avec la phrase qui la donne, même habillée d'un cas. Les deux passes s'accordent sur le niveau de 81 % des questions de `medium/` (147 sur 182) ; les arbitrages ont presque tous tranché pour « facile ».
- **Politique de citation.** L'arbitre a lu « les citations prouvent » un peu plus largement que les deux passes : un détail de l'option qui ne fait que nommer ce que la citation désigne ne compte pas comme manquant. La référence garde la lecture des passes, sauf sur les questions arbitrées.
