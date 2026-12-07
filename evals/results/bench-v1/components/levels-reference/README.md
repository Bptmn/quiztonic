# Référence des niveaux moyen et difficile (2026-12-07)

> **État au 2026-12-07** : à jour pour les questions moyennes (`medium/`, `medium-smoke/`, `medium-mixed/`) et difficiles (`hard/`, `hard-smoke/`, `hard-smoke-pick/`, `hard-grid-smoke/`), détail dans [DIFFICULTY_LEVELS.md](../../../../../docs/research/DIFFICULTY_LEVELS.md) (§6 et §7, §7.7 pour la grille) ; et pour la règle des citations qui décident (`deciding-quotes-smoke/`, `deciding-quotes-dev/`, `deciding-quotes-medium-smoke/`), détail dans [CITATION_SUPPORT.md](../../../../../docs/research/CITATION_SUPPORT.md) §7. Elle est faite par des modèles ; aucune étiquette n'a été vérifiée par une personne.

**Ce que c'est.** Les questions livrées d'un run ont été étiquetées d'après le document seul, selon la consigne [INSTRUCTIONS.md](INSTRUCTIONS.md) : chaque option vraie, fausse ou indéterminable, la force des citations, et **le niveau que la question demande vraiment** (facile, moyen, difficile). L'annotateur choisit le niveau le plus bas dont la définition convient entièrement, et le plus bas quand il hésite.

**Ce qu'elle dit** (détail aux §6.4, §7.3 et §8 de DIFFICULTY_LEVELS.md) :

| Dossier | Run | Questions | Bonne réponse fausse | Citation qui ne prouve pas | Niveau visé confirmé |
|---|---|---|---|---|---|
| `medium/` | `2026-12-07_dev-medium-single_44748ea0_nojudge` (première consigne) | 182 | 2 (1,1 %) | 7 (3,9 %) | moyen : 59 (32 %) |
| `medium-smoke/` | `2026-12-07_smoke-medium-single_47c6db2c_nojudge` (consigne resserrée du générateur) | 28 | 0 | 0 | moyen : 16 (57 %) |
| `medium-mixed/` | les 89 questions moyennes de `2026-12-07_dev_47c6db2c_nojudge` (run mélangé) | 89 | 0 | 6 (6,7 %) | moyen : 49 (55 %) |
| `hard/` | `2026-12-07_dev-hard-single_47c6db2c_nojudge` | 179 | 5 (2,8 %) | 28 (16 %) | difficile : 14 (8 %) |
| `hard-smoke/` | `2026-12-07_smoke-hard-single_cd2a34ce_nojudge` (consigne croisée, retirée) | 28 | 2 | 3 | difficile : 5 (18 %) |
| `hard-smoke-pick/` | `2026-12-07_smoke-hard-single_67c733bb_nojudge` (« nécessaire pour choisir » dans la définition, retiré), mêlé aux 28 questions de `hard/` sur les mêmes documents ; une seule lecture stricte, `labels-strict.json`, et `mapping.json` pour la source de chaque numéro neutre | 28 + 28 | 0 et 1 | 1 et 5 | difficile : 6 (21 %) contre 5 (18 %) |
| `hard-grid-smoke/` | `2026-12-07_smoke-hard-single_a1e3387f_nojudge` (grille des difficiles, réglage éteint), mêlé aux 28 questions de `hard/` sur les mêmes documents ; une seule lecture stricte, `labels-strict.json`, et `mapping.json` (§7.7) | 28 + 28 | 0 et 0 | 4 et 5 | difficile : 6 (21 %) contre 9 (32 %) |
| `deciding-quotes-smoke/` | `2026-12-07_smoke-hard-single_fb1649a4_nojudge` (citations qui décident), mêlé aux 28 questions de `hard/` sur les mêmes documents ; une seule lecture stricte, `labels-strict.json`, et `mapping.json` (CITATION_SUPPORT.md §7.1) | 25 + 28 | 0 et 1 | 2 et 7 | difficile : 4 (16 %) contre 7 (25 %) |
| `deciding-quotes-dev/` | `2026-12-07_dev-hard-single_fb1649a4_nojudge` (citations qui décident), mêlé aux 179 questions de `hard/` ; une seule lecture stricte, un lot par document (CITATION_SUPPORT.md §7.2) | 180 + 179 | 4 et 7 | 18 et 52 | difficile : 22 (12 %) contre 21 (12 %) |
| `deciding-quotes-medium-smoke/` | `2026-12-07_smoke-medium-single_fb1649a4_nojudge` (citations qui décident), mêlé aux 28 questions de `medium-smoke/` (CITATION_SUPPORT.md §7.3) | 28 + 28 | 1 et 0 | 0 et 3 | moyen : 20 (71 %) contre 15 (54 %) |

Fichiers de chaque dossier :

| Fichier | Contenu |
|---|---|
| `items.jsonl` | Les questions livrées, avec la bonne réponse voulue : pour le calcul, jamais montrée aux annotateurs |
| `labels-claude-high-pass1.json`, `labels-claude-high-pass2.json` | Deux passes à l'aveugle de Claude Opus 5.5, raisonnement poussé, sur des lots découpés autrement (pour `medium/` : 6 lots puis 5) ; justification par question avec les numéros de ligne |
| `labels-arbitration.json` | Les questions dont le verdict ou le niveau diffère entre les deux passes, tranchées par Claude au raisonnement maximal, qui voit les deux avis en A et B dans un ordre tiré au hasard (champ `order`) |
| `labels-strict-check.json` | `hard/` et `hard-smoke/` seulement : les questions que les deux passes classent difficiles, relues une par une par le même arbitre, au raisonnement maximal, avec la lecture explicite « nécessaire pour **choisir** la bonne réponse » (§7.3 de DIFFICULTY_LEVELS.md) ; les deux séries ont été mêlées document par document dans les mêmes lots |
| `labels-final.json` | La référence (`levels_reference.py final`) : options et citations selon la règle du guide du vérifieur (§10), niveau commun aux deux passes (confiance `high`) ou celui de l'arbitrage (`low`) ; pour les difficiles, le niveau de la relecture stricte remplace celui des deux passes (`level_source: strict-check`, l'ancien gardé dans `level_before_strict_check`) |

**Comment la refaire**, gratuitement, avec [`docs/research/scripts/levels_reference.py`](../../../../../docs/research/scripts/levels_reference.py) : `items` (avec un niveau en dernier argument, seules les questions de ce niveau, pour un run mélangé), `batches` (lots à l'aveugle, hors du dépôt, jamais commités : ils contiennent le texte des documents), `disputes`, `strict` (lots de relecture stricte), `mix` et `unmix` (une lecture stricte à l'aveugle qui mêle un essai aux anciennes questions des mêmes documents), `final` (avec, en quatrième fichier facultatif, la relecture stricte), `score`.

**Contrôles d'accès.** Chaque annotateur n'a reçu que la consigne et son lot (ou le lot d'arbitrage), avec l'interdiction d'ouvrir tout autre fichier, et n'a écrit que son fichier d'étiquettes.

**Biais à rappeler :**

- **Famille Anthropic.** Claude annote des questions écrites par un modèle Claude (Haiku), et l'arbitre est aussi un Claude. Il n'y a pas de second avis d'une autre famille pour ces dossiers : le budget est allé aux runs, et la seconde passe est une seconde lecture à l'aveugle de Claude.
- **Un annotateur sévère par construction.** « Le niveau le plus bas qui convient, le plus bas en cas de doute » range en facile une question dont la bonne réponse partage un mot distinctif avec la phrase qui la donne, même habillée d'un cas. Les deux passes s'accordent sur le niveau de 81 % des questions de `medium/` (147 sur 182) ; les arbitrages ont presque tous tranché pour « facile ».
- **Deux lectures de « difficile ».** Les passes ont tantôt jugé ce qu'il faut pour prouver la bonne réponse telle qu'écrite, tantôt ce qu'il faut pour la choisir parmi les options. L'arbitrage et la relecture stricte appliquent la seconde, qui découle de « le niveau le plus bas qui convient » : la référence est donc plus sévère que chaque passe seule sur ce point (accord des deux passes sur le niveau : 78 % pour `hard/`).
- **Politique de citation.** L'arbitre a lu « les citations prouvent » un peu plus largement que les deux passes : un détail de l'option qui ne fait que nommer ce que la citation désigne ne compte pas comme manquant. La référence garde la lecture des passes, sauf sur les questions arbitrées.
