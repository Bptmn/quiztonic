# Journal de réduction du coût par question (2026-12-01)

> **État au 2026-12-04** : historique — tour de réduction du coût du 2026-12-01, mesuré sur la suite `mini`, retirée depuis. Ses conclusions sont dans DESIGN (C-17 à C-20 : aucun réglage ne bat le bruit, le coût dépend surtout des modèles) ; les coûts actuels sont dans [`bench-v1/HISTORY.md`](bench-v1/HISTORY.md).

Suite `mini` (4 documents, 36 questions demandées). Modèles inchangés :
- génération : `anthropic/claude-haiku-5.5` ;
- vérification : `openai/gpt-6-luna` ;
- juge : `google/gemini-4-hydrogen` ;
- embeddings : `openai/text-embedding-3-small`.

Design : [docs/superpowers/specs/2026-12-01-cost-levers-design.md](../../docs/superpowers/specs/2026-12-01-cost-levers-design.md). Plan : [docs/superpowers/plans/2026-12-01-cost-levers.md](../../docs/superpowers/plans/2026-12-01-cost-levers.md).

**Protocole.**
- Chaque configuration est mesurée par 3 runs sans juge (`quiztonic eval --suite mini --no-judge --repeat 3`). On donne la moyenne et l'étendue min–max des 3 runs.
- La configuration retenue est ensuite mesurée une fois avec le juge.
- Un changement n'est gardé que s'il améliore une métrique au-delà de l'étendue observée sur la référence, en respectant les garde-fous du design.
- Limite : un document qui échoue en entier (chemin d'erreur) n'ajoute aucun coût à `generation_cost_usd` ni à `cost_per_delivered_usd` du rapport. Aucun des 16 runs de ce tour n'a eu de document en échec.

**Bruit de mesure.**
- Sur la configuration de référence, le rejet au premier passage varie de 22,5 % à 42,5 % d'un run à l'autre.
- Entre deux séries de 3 runs, l'acceptation au premier essai varie de 6 points alors que rien de ce qui l'influence n'a changé : 0,66 en C1, 0,60 en C2'.
- Ni le chiffre de la tâche 12b (47,5 %, sur un run unique avec juge) ni ce journal ne permettent de conclure sur un écart de moins de 10 points.
- Les taux du juge, sur 35 à 36 questions, ont un écart-type d'environ 7 points.

## Mesures

Colonnes :
- **coût / question** : coût de génération par question livrée, juge exclu ;
- **tentatives / question** : tentatives par question livrée ;
- **rejet 1re passe** : moyenne par document ;
- **acceptation** : part des premiers essais acceptés, et part des régénérations acceptées ;
- **sortie / appel** : tokens de sortie par appel, raisonnement compris.

| # | Config. | Changement | Coût / question | Tentatives / question | Livraison | Rejet 1re passe | Acceptation 1er essai / régén. | Sortie / appel (gén. / vérif.) | p50 / p95 | Retenue |
|---|---|---|---|---|---|---|---|---|---|---|
| C1 | `9630741d` | Référence (code après l'instrumentation 1f, comportement inchangé) | 0,0028 $ (0,0026–0,0031) | 1,60 (1,50–1,71) | 97,2 % | 33,5 % (22,5–42,5) | 0,66 / 0,56 | 1 439 / 895 | 69 s / 113 s | — |
| C3-A | `2be39812` | 1a (retour enrichi) + 2b (justifications courtes) | 0,0035 $ (0,0032–0,0037) | 1,97 (1,82–2,16) | 89,8 % | 38,3 % (35,6–41,3) | 0,56 / 0,42 | 1 492 / 881 | 88 s / 116 s | Non : 2b annulé |
| C3-B | `3ab6efb1` | C3-A + effort `low` pour la génération et la vérification | 0,0032 $ (0,0027–0,0040) | 2,76 (2,22–3,43) | 74,1 % | 57,7 % (45,6–71,3) | 0,39 / 0,34 | 633 / 485 | 46 s / 62 s | Non |
| C2' | `5fcda47c` | 1a seul (2b annulé) | 0,0031 $ (0,0030–0,0032) | 1,75 (1,71–1,82) | 95,4 % | 39,0 % (34,4–43,8) | 0,60 / 0,52 | 1 481 / 927 | 82 s / 95 s | Non : aucun gain (voir C5) |
| C3-C | `c7ab54a1` | 1a + effort `low` pour la vérification seule | 0,0035 $ (0,0027–0,0044) | 2,04 (1,71–2,54) | 88,0 % | 38,5 % (28,1–48,8) | 0,57 / 0,38 | 1 661 / 515 | 76 s / 104 s | Non |
| C5 | `5fcda47c` | Run unique **avec juge** de C2' (1a) | 0,0027 $ | 1,60 | 97,2 % | 39,4 % | — | 1 453 / 854 | 52 s / 109 s | Non : difficulté selon le juge 80 % (garde-fou ≥ 85 %), voir ci-dessous |

C5, juge (non calibré) :
- fidélité : 100 % ;
- exactitude de la clé : 100 % ;
- justesse de difficulté : 80 % ;
- plausibilité des distracteurs : 80 % ;
- autonomie : 100 %.

Coût du juge : 0,588 $. Rapport : `2026-12-01_5fcda47c.{json,md}`.

Après l'annulation de 1a et de 2b, le code revient exactement à la configuration de référence `9630741d` (même hash). Il garde :
- l'instrumentation des evals ;
- l'historique des tentatives par slot ;
- le réglage du raisonnement, vide par défaut.

Rejets au premier passage par difficulté sur la référence C1, sur les 3 runs cumulés :
- facile : 7 sur 27 ;
- moyen : 16 sur 54 ;
- difficile : 13 sur 27.

Rejets `difficulty_matches`, sur toutes les tentatives : 25 en difficile, 12 en moyen. Sur les questions difficiles, les justifications du vérifieur disent presque toujours que la réponse se trouve dans un seul passage, même quand deux passages sont cités. C'est une erreur du générateur, et le vérifieur a raison.

## Ce que chaque levier a donné

- **1f, instrumentation : retenue.** Le JSON d'évaluation garde maintenant :
  - l'historique complet de chaque slot (questions rejetées, motifs et justifications) ;
  - les questions livrées ;
  - les tokens par tâche.

  Le rapport ventile les rejets par motif et par difficulté, et donne le coût par question livrée. `--repeat N` écrit une synthèse moyenne / min / max. C'est ce qui a permis de voir le bruit et chaque effet ci-dessous.
- **1b, pré-contrôle de recopie : abandonné avant implémentation, sans dépense.** La calibration sur les 3 runs de référence ne sépare pas les questions rejetées des questions acceptées :
  - Le critère était d'attraper au moins la moitié des rejets de difficulté (moyen et difficile) avec au plus un faux positif. Aucun seuil de mots consécutifs recopiés n'y arrive :
    - à 4 mots : 25 rejets sur 37 attrapés, mais 39 faux positifs ;
    - à 8 mots : 6 sur 37, avec 8 faux positifs ;
    - à 11 mots : 3 sur 37, avec 1 faux positif.
  - Deux autres indices échouent aussi :
    - la part de l'option recopiée ;
    - le nombre de passages cités, ou de passages qui soutiennent la bonne réponse : seuls 5 rejets difficiles sur 25 n'ont qu'un passage, contre 2 acceptés sur 24.
  - Les rejets des questions difficiles sont sémantiques : une seule phrase suffit à répondre, alors que deux passages sont cités. Ce ne sont pas des recopies littérales.
- **2b, justifications courtes : annulée (C3-A).**
  - Le texte visible a bien raccourci : 16,3 mots en moyenne par justification du vérifieur au lieu de 30,5, et 38,3 mots par explication du générateur au lieu de 47,9.
  - Mais la sortie totale du vérifieur n'a pas baissé (881 tokens par appel contre 895) : ce qui disparaît du texte visible passe dans le raisonnement invisible.
  - En même temps, l'acceptation tombe, de 0,66 à 0,56 au premier essai et de 0,56 à 0,42 en régénération. Les rejets de difficulté des questions moyennes passent de 12 à 29.
  - Face à C2' (1a seul, la base la plus propre), C3-A reste moins bon : acceptation au premier essai 0,56 contre 0,60, acceptation en régénération 0,42 contre 0,52, et `difficulty_matches` des questions moyennes 29 contre 15.
- **2a, effort de raisonnement réduit : réglage gardé, valeur `low` écartée pour ces modèles.**
  - C3-B : `low` pour les deux rôles divise la sortie par deux à peu près. Mais la qualité s'effondre : 24 premiers essais difficiles rejetés sur 27, 31 moyens sur 54, et 74 % de livraison. Le coût par question livrée ne baisse pas.
  - C3-C : `low` pour le vérifieur seul réduit sa sortie de 44 %. Mais il rejette davantage de questions difficiles (21 sur 27), ne réussit que 0,38 des régénérations, et livre 88 %.
  - Le raisonnement de ces deux modèles porte la qualité. Le réglage `QUIZTONIC_REASONING__*` reste disponible, vide par défaut, et validé contre le catalogue. Le benchmark le traitera comme une dimension par modèle.
- **1a, retour enrichi : annulé (C2' et C5).**
  - Ce qu'il changeait : à chaque régénération, le générateur recevait les motifs de toutes les tentatives rejetées, et pour `key_exact`, l'option contestée avec la justification du vérifieur.
  - Coût par question et tentatives restent dans le bruit, légèrement au-dessus de la référence. Les régénérations ne réussissent pas mieux (0,52 contre 0,56).
  - Son run avec juge manque le garde-fou de difficulté (80 % contre ≥ 85 %). Cet écart est probablement du bruit, mais la règle du protocole est de ne garder qu'un changement qui améliore une métrique au-delà du bruit.
  - L'historique des tentatives par slot, introduit pour lui, reste en place : les evals l'enregistrent.
- **1c, rubrique « moyen » opérationnelle : reportée.**
  - Les rejets de difficulté viennent surtout des questions difficiles.
  - 1c ne vise que le niveau moyen. Dans le meilleur cas, il gagnerait environ 4 points de rejet au premier passage, sous le bruit mesuré, même avec 6 runs.
  - Il modifierait aussi la définition utilisée par le juge.
  - Q-13 reste ouverte jusqu'à l'annotation humaine (N-2).

## Conclusion

- Avec ces deux modèles, aucun levier testé ne baisse le coût par question livrée au-delà du bruit. Le raisonnement invisible et le texte visible font partie du travail du modèle : les comprimer déplace les tokens ou dégrade l'acceptation, et chaque rejet supplémentaire coûte plus que ce qu'on a économisé.
- Le rejet au premier passage de la configuration actuelle est d'environ 33 à 39 % sur 3 runs, plutôt que les 47,5 % du run unique de la tâche 12b. Les questions difficiles ont le taux de rejet au premier passage le plus élevé (13 sur 27, contre 16 sur 54 pour les moyennes) et concentrent 25 des 37 rejets de difficulté.
- La justesse de difficulté selon le juge sur le code actuel n'est pas connue avec précision. Elle était de 88,9 % le 2026-11-27, sur un prompt de génération antérieur, et de 80 % en C5 avec 1a. Un run avec juge de la référence `9630741d` ouvrira le benchmark.
- Le levier principal du coût est donc le choix des modèles. L'instrumentation de ce tour en est l'outil : coût par question livrée, ventilation des rejets, répétitions, réglage du raisonnement par modèle.
- Coût de ce tour : environ 2,20 $ de crédits OpenRouter, soit environ 1,51 $ pour les 15 runs sans juge et 0,68 $ pour le run avec juge (génération 0,096 $, juge 0,588 $).
