# Journal du benchmark des modèles (2026-12-02)

> **État au 2026-12-04** : historique — journal du choix des modèles du 2026-12-02, mesuré sur la suite `mini`, retirée depuis. Le choix tient (Claude Haiku 5.5 génère, gpt-oss-120b vérifie : DESIGN §10.2), mais ses chiffres ne se comparent pas au banc qualité, dont les mesures sont dans [`bench-v1/HISTORY.md`](bench-v1/HISTORY.md).

Suite `mini` : 4 documents, 36 questions demandées. Cible de coût du PRD 0.7 : **0,001 $ par question livrée**.

Références :
- Design : [docs/superpowers/specs/2026-12-02-model-benchmark-design.md](../../docs/superpowers/specs/2026-12-02-model-benchmark-design.md).
- Plan : [docs/superpowers/plans/2026-12-02-model-benchmark.md](../../docs/superpowers/plans/2026-12-02-model-benchmark.md).
- Commandes : `quiztonic benchmark` et `quiztonic replay-verifier` (DESIGN §15, C-21).

Configuration de référence `9630741d` :
- génération `anthropic/claude-haiku-5.5` ;
- vérification `openai/gpt-6-luna` ;
- juge `google/gemini-4-hydrogen` ;
- embeddings `openai/text-embedding-3-small`.

**Règle de décision** (design §5, approuvée par l'auteur) : la configuration éligible la moins chère en coût par question livrée.

Garde-fous :

| Garde-fou | Seuil |
|---|---|
| Fidélité | ≥ 95 % |
| Clé exacte | ≥ 95 % |
| Justesse de difficulté | ≥ 75 % |
| Distracteurs | au plus 7 points sous la référence |
| Livraison moyenne | ≥ 95 % |
| Latence p95 moyenne | au plus le maximum de 90 s et de la p95 de la référence |
| Citations valides | 100 % |

Le seuil de latence a été ajouté par la revue finale (décision R6) : la configuration actuelle rate elle-même la cible PRD de 90 s.

## Étape 1 : référence avec juge

`2026-12-02_9630741d` : run unique avec juge, 0,70 $ (génération 0,11 $, juge 0,59 $).

| Mesure | Valeur |
|---|---|
| Livraison | 33 / 36 (91,7 %) |
| Coût par question livrée | 0,0034 $ |
| Latence p95 | 87 s |
| Fidélité | 100 % |
| Clé exacte | 97,0 % |
| Difficulté | 84,8 % |
| Distracteurs | 69,7 % |
| Autonomie | 97,0 % |

Avec les 3 runs sans juge du 2026-12-01, la ligne de référence du benchmark porte sur 4 runs :

| Mesure (moyenne sur 4 runs) | Valeur |
|---|---|
| Coût par question livrée | 0,00292 $ (0,00260 à 0,00340) |
| Livraison | 95,8 % |
| Latence p95 | 106,2 s |

**Ventilation du coût de la référence** : la vérification par `gpt-6-luna` coûte à elle seule 0,0012 à 0,0014 $ par question livrée, au-dessus de la cible de 0,001 $. La cible est donc hors d'atteinte sans changer de vérifieur.

## Étape 2 : tri des générateurs

1 run sans juge par candidat, vérifieur `gpt-6-luna`, effort de raisonnement par défaut. Rapport : `evals/benchmark/2026-12-02_generation_cf5fad65_nojudge_x0.md`, reconstruit avec le code revu à partir des runs enregistrés. Dépense : 0,63 $.

| Générateur | Coût / question | Livraison | Rejet 1re passe | Tentatives / question | p95 | Cause principale |
|---|---|---|---|---|---|---|
| `upstage/solar-mini-4-5` | 0,00228 $ | 66,7 % | 53,8 % | 2,88 | 109 s | rejets (difficulté, clé, fidélité) |
| `deepseek/deepseek-v4-flash-0731` | 0,00235 $ | 88,9 % | 38,8 % | 1,72 | 120 s | échéance de 120 s (raisonnement long) |
| `upstage/solar-mini4` | 0,00262 $ | 66,7 % | 52,5 % | 3,00 | 95 s | rejets |
| `inclusionai/ling-3.0-flash` | 0,00280 $ | 75,0 % | 55,6 % | 2,59 | 120 s | rejets et échéance |
| référence (Haiku 5.5) | 0,00292 $ | 95,8 % | 34,7 % | 1,67 | 106 s | — |
| `thinkingmachines/inkling-2-mini` | 0,00297 $ | 97,2 % | 26,9 % | 1,46 | 114 s | raisonnement coûteux |
| `deepseek/deepseek-v4.1-flash-1017` | 0,00299 $ | 88,9 % | 34,4 % | 1,62 | 120 s | échéance (7 appels hors délai) |
| `mistralai/mistral-small-3.2-24b-instruct` | 0,00312 $ | 52,8 % | 67,5 % | 3,79 | 71 s | rejets |
| `nvidia/nemotron-3-nano-30b-a3b` | 0,00470 $ | 58,3 % | 60,0 % | 3,29 | 120 s | rejets et échéance |

Constats :
- **Aucun générateur ne passe tous les garde-fous** avec son effort par défaut. Les modèles les moins chers au token produisent plus de rejets. Chaque rejet coûte une vérification par `gpt-6-luna`, si bien que le coût par question livrée ne baisse presque pas.
- **`inkling-2-mini` est le seul candidat de qualité égale ou supérieure à Haiku** : meilleure livraison, moins de rejets au premier passage. Son coût vient de son raisonnement (effort `high` par défaut).
- **Les deux DeepSeek coûtent moins cher**, mais l'échéance de 120 s les coupe avant la fin.

## Étape 3a : effort de raisonnement réduit

Les deux modèles freinés par leur raisonnement sont repris avec un effort plus bas : 1 run sans juge chacun. Rapport : `evals/benchmark/2026-12-02_generation_ce82e8e4_nojudge_x1.md`. Dépense : 0,25 $.

| Configuration | Coût / question | Livraison | Rejet 1re passe | Tentatives / question | p95 |
|---|---|---|---|---|---|
| `inkling-2-mini@medium` | 0,00241 $ | 100 % | 27,5 % | 1,36 | 81 s |
| `deepseek-v4-flash-0731@low` | 0,00232 $ | 91,7 % | 30,6 % | 1,58 | 120 s |
| `inkling-2-mini@low` | 0,00266 $ | 94,4 % | 41,2 % | 1,85 | 76 s |

Constats :
- **`inkling-2-mini@medium` est le meilleur générateur mesuré** : 17 % de moins que la référence, toutes les questions livrées, p95 sous la cible PRD de 90 s.
- **L'effort `low` dégrade Inkling** : plus de rejets, donc un coût par question plus élevé qu'en `medium`. C'est le même effet que pour Haiku dans le tour du 2026-12-01.
- **DeepSeek reste coupé par l'échéance de 120 s**, même avec l'effort `low`.

## Étape 3b : confirmation d'`inkling-2-mini@medium`

2 runs de plus, fusionnés avec le run de l'étape 3a (`--prior`). Rapport : `evals/benchmark/2026-12-02_generation_82e3d670_nojudge_x2.md`. Dépense : 0,23 $.

| Configuration (3 runs) | Coût / question | Livraison | Rejet 1re passe | Tentatives / question | p95 |
|---|---|---|---|---|---|
| `inkling-2-mini@medium` | 0,00292 $ (0,00241 à 0,00332) | 99,1 % | 26,7 % | 1,48 | 88,6 s |
| référence (4 runs) | 0,00292 $ (0,00260 à 0,00340) | 95,8 % | 34,7 % | 1,67 | 106,2 s |

Le premier run d'Inkling était un tirage bas. Sur 3 runs, il coûte exactement autant que Haiku :
- il est meilleur en livraison, en rejet au premier passage et en latence ;
- son raisonnement reste plus coûteux par appel.

La règle exige un coût strictement inférieur à la référence, donc **le générateur reste `claude-haiku-5.5`**. Inkling est l'alternative à retenir si la qualité ou la latence priment.

## Étape 4 : rejeu des vérifieurs

Les 398 questions candidates enregistrées le 2026-12-01 (243 acceptées, 155 rejetées par le vérifieur, dont 31 pour la fidélité ou la clé) sont soumises à chaque vérifieur. Les questions sont exactement les mêmes. Les rapports sont `evals/benchmark/2026-12-02_replay_*_b18b24ba.md`. Dépense : 0,88 $.

| Vérifieur | Coût / vérification | Accord avec la référence | Rejets critiques manqués (sur 31) | Fidélité rattrapée | Clé rattrapée | Difficulté rattrapée | Rejets en plus |
|---|---|---|---|---|---|---|---|
| `gpt-6-luna` (contrôle : la référence contre elle-même) | 0,00071 $ | 78,4 % | 6 | 6 / 6 | 24 / 30 | 72 / 95 | 39 |
| `deepseek-v4-flash-0731@low` | 0,00058 $ | 70,9 % | 17 | 1 / 5 | 11 / 27 | 37 / 93 | 11 |
| `gpt-oss-120b` | 0,00044 $ | 66,3 % | 14 | 2 / 6 | 17 / 30 | 32 / 95 | 26 |
| `mistral-small-3.2-24b-instruct` | 0,00025 $ | 61,6 % | 30 | 0 / 6 | 1 / 30 | 1 / 95 | 0 |
| `solar-mini4` | 0,00022 $ | 61,1 % | 30 | 0 / 6 | — | — | 1 |

Constats :
- **Le vérifieur de référence n'est pas stable.** Rejoué sur les mêmes questions, `gpt-6-luna` change de verdict sur 21,6 % d'entre elles. C'est le plancher de bruit de tout accord mesuré ici.
- **`mistral-small-3.2` et `solar-mini4` valident presque tout.** Ils sont écartés.
- **`gpt-oss-120b` et `deepseek-v4-flash@low` sont nettement plus permissifs que le plancher de bruit** :
  - ils laissent passer 14 et 17 rejets critiques, contre 6 pour la référence rejouée ;
  - ils ne rattrapent qu'une ou deux des 6 questions infidèles.
- **`gpt-oss-120b` est le seul gain notable** : 38 % de moins par vérification. Il passe à l'étape 5. DeepSeek `low` est écarté, moins avantageux sur les deux axes.

## Étape 5 : `gpt-oss-120b` en conditions réelles

Générateur `claude-haiku-5.5`, vérifieur `gpt-oss-120b`, 3 runs sans juge. Rapport : `evals/benchmark/2026-12-02_verification_dd14b220_nojudge_x3.md`. Dépense : 0,20 $.

| Configuration (3 runs) | Coût / question | Livraison | Rejet 1re passe | Tentatives / question | p95 |
|---|---|---|---|---|---|
| Haiku + `gpt-oss-120b` | 0,00189 $ (0,00177 à 0,00203) | 99,1 % | 26,9 % | 1,35 | 84 s |
| référence (Haiku + `gpt-6-luna`) | 0,00292 $ (0,00260 à 0,00340) | 95,8 % | 34,7 % | 1,67 | 106 s |

Les étendues ne se chevauchent pas : la baisse de 35 % dépasse le bruit. Elle a deux sources :
- chaque vérification coûte moins cher ;
- le vérifieur, plus permissif, rejette moins, ce qui économise aussi des générations.

## Étape 6 : run avec juge

Un run avec juge, fusionné avec les 3 runs de l'étape 5 (4 runs). Rapport : `evals/benchmark/2026-12-02_verification_dd14b220_x1.md`. Dépense : 0,66 $.

| Configuration (4 runs) | Coût / question | Livraison | p95 | Fidélité | Clé | Difficulté | Distracteurs | Qualité jugée (moyenne des 4) |
|---|---|---|---|---|---|---|---|---|
| Haiku + `gpt-oss-120b` | 0,00193 $ | 99,3 % | 84 s | 100 % | 97,1 % | 82,4 % | 73,5 % | 88,3 % |
| référence | 0,00292 $ | 95,8 % | 106 s | 100 % | 97,0 % | 84,8 % | 69,7 % | 87,9 % |

Tous les garde-fous passent. Sur les questions livrées, le juge ne voit pas de baisse de qualité : les écarts restent dans son bruit d'environ 7 points sur 34 à 36 questions.

Le rejeu de l'étape 4 montre pourtant que ce vérifieur laisse passer plus de défauts critiques que la référence. Les deux mesures ne se contredisent pas : les défauts critiques sont rares (31 sur 398 candidates), et un run de 36 questions a peu de chances d'en livrer un.

## Révision du critère (PRD 0.8)

Après l'étape 6, l'auteur a abandonné la cible de 0,001 $ par question. Le critère devient le **meilleur rapport prix/qualité** :
- la fidélité et la clé exacte (≥ 95 %) restent des limites dures ;
- au-dessus de ces limites, le choix est argumenté sur la frontière entre le coût par question livrée et la qualité jugée (moyenne de la fidélité, de la clé, de la difficulté et des distracteurs).

Pour compléter la frontière, les deux configurations avec `inkling-2-mini@medium` ont été mesurées à leur tour.

## Étape 7 : configurations Inkling

- **Avec `gpt-oss-120b`** (base de génération fixée par l'environnement) : 3 runs sans juge puis 1 run avec juge. Rapports : `evals/benchmark/2026-12-02_verification_c212f64f_nojudge_x3.md` et `…_x1.md`.
- **Avec `gpt-6-luna`** : 1 run avec juge, fusionné avec les 3 runs des étapes 3a et 3b. Rapport : `evals/benchmark/2026-12-02_generation_82e3d670_x1.md`.
  - La génération est complète.
  - Pendant la notation, la clé OpenRouter a atteint sa **limite de crédit** : les 36 appels au juge ont échoué (`CreditLimitReached`), et cette configuration n'a donc pas de notes du juge.
- Dépense : 1,02 $.

## Frontière prix/qualité

4 runs par configuration, dont 1 avec juge. La qualité jugée est la moyenne des 4 critères du juge. La dernière colonne donne les points de qualité par millième de dollar.

| Configuration | Coût / question (min à max) | Livraison | Rejet 1re passe | p95 | Fidélité | Clé | Difficulté | Distracteurs | Qualité jugée | Qualité / 0,001 $ |
|---|---|---|---|---|---|---|---|---|---|---|
| **Haiku + `gpt-oss-120b`** | **0,00193 $** (0,00177 à 0,00207) | 99,3 % | 27,3 % | 84 s | 100 % | 97,1 % | 82,4 % | 73,5 % | **88,3 %** | **45,7** |
| Inkling `medium` + `gpt-oss-120b` | 0,00202 $ (0,00174 à 0,00238) | 99,3 % | 25,6 % | 67 s | 100 % | 100 % | 85,3 % | 58,8 % | 86,0 % | 42,6 |
| Inkling `medium` + `gpt-6-luna` | 0,00285 $ (0,00241 à 0,00332) | 99,3 % | 29,1 % | 87 s | — | — | — | — | non noté (limite de crédit) | — |
| Haiku + `gpt-6-luna` (MVP) | 0,00292 $ (0,00260 à 0,00340) | 95,8 % | 34,7 % | 106 s | 100 % | 97,0 % | 84,8 % | 69,7 % | 87,9 % | 30,1 |

Lecture :
- **Haiku + `gpt-oss-120b` domine la configuration du MVP** : 34 % moins cher, même qualité jugée, meilleure livraison, p95 sous les 90 s.
- **Inkling + `gpt-oss-120b` est à égalité de coût** (étendues confondues). Il est plus rapide et a une clé parfaite, mais ses distracteurs sont plus faibles sur son run noté (58,8 %). Il tombe ainsi sous le garde-fou des distracteurs du design (69,7 − 7 = 62,7 %).
- **Inkling + `gpt-6-luna` ne peut pas gagner sur le rapport, quelle que soit sa note.** À 0,00285 $, il lui faudrait plus de 100 % de qualité jugée pour égaler 45,7 points par millième de dollar.

## Décision et réserves

**Configuration par défaut retenue : `anthropic/claude-haiku-5.5` en génération, `openai/gpt-oss-120b` en vérification** (commit `222aff3`). L'auteur a confirmé ce choix le 2026-12-02, en connaissance de la réserve sur la permissivité du vérifieur. Le gain se résume ainsi :
- de 0,0029 à 0,0019 $ par question livrée, soit environ 0,029 à 0,019 $ pour un quiz de 10 questions ;
- 52 % de qualité par dollar en plus ;
- aucune baisse mesurable par le juge.

Réserves :
- **Le nouveau vérifieur est plus permissif.** Au rejeu (étape 4), il laisse passer 14 des 31 défauts critiques repérés par la référence, contre 6 pour `gpt-6-luna` rejoué contre lui-même. Il ne rattrape que 2 des 6 questions infidèles. Le juge n'en voit pas la trace sur 34 questions livrées, mais 36 questions ne suffisent pas à mesurer un taux de défauts de quelques pour cent. L'annotation humaine (N-2) et un corpus plus large (N-1) devront le confirmer.
- **Chaque configuration n'a été notée qu'une fois par le juge.** Les écarts de difficulté et de distracteurs entre configurations restent dans son bruit (environ 7 points).
- **Inkling + `gpt-6-luna` n'a pas de notes du juge.** Un run avec juge (environ 0,60 $) les donnerait une fois la limite de crédit relevée, sans changer la décision.

Coût total du benchmark : environ 4,58 $ de crédits OpenRouter.

| Poste | Coût |
|---|---|
| Test rapide | 0,01 $ |
| Étape 1 | 0,70 $ |
| Étape 2 | 0,63 $ |
| Étape 3 | 0,48 $ |
| Étape 4 | 0,88 $ |
| Étape 5 | 0,20 $ |
| Étape 6 | 0,66 $ |
| Étape 7 | 1,02 $ |

## Contrôle sur défauts plantés (après la décision)

Le rejeu de l'étape 4 ne disait pas lequel des deux vérifieurs avait raison quand ils divergeaient. On plante donc des défauts connus dans des questions acceptées par la référence (`quiztonic replay-verifier --plant`, design `docs/superpowers/specs/2026-12-02-verifier-ground-truth-design.md`), puis on compte ce que chaque vérifieur rejette. Rapports : `evals/benchmark/2026-12-02_replay_*_plant-true_distractor+wrong_key+wrong_passage_b18b24ba.md`. Dépense : 0,20 $.

| Défaut planté | Éléments | `gpt-oss-120b` : rejetés (motif attendu) | `gpt-6-luna` : rejetés (motif attendu) |
|---|---|---|---|
| `wrong_key` : la clé désigne un distracteur | 50 | 50 (50) | 50 (50) |
| `true_distractor` : une seconde option vraie hors de la clé | 48 | 48 (48) | 48 (48) |
| `wrong_passage` : le passage cité est remplacé par son voisin | 50 | 12 (0) | 10 (4) |
| Coût par vérification | | 0,00055 $ | 0,00077 $ |

Lecture :
- **Les erreurs de clé sont toutes attrapées par les deux vérifieurs**, soit 98 sur 98 chacun. C'est le défaut le plus grave : une mauvaise réponse présentée comme bonne. `gpt-oss-120b` le détecte aussi bien que `gpt-6-luna`. La réserve de l'étape 4 sur les clés est levée.
- **Les rejets critiques « manqués » de l'étape 4 relevaient donc surtout du bruit de la référence.** `gpt-6-luna` rejoué contre lui-même en manquait déjà 6.
- **Le passage voisin n'est presque jamais détecté**, par aucun des deux vérifieurs. Ce taux est une borne basse :
  - le voisin (distance moyenne de 1,06 passage) chevauche le passage d'origine de 150 caractères ;
  - les preuves récupérées dans tout le document contiennent souvent le passage d'origine.

  En production, ce cas est en grande partie couvert avant le vérifieur : un extrait cité qui ne figure pas dans son passage est rejeté de façon déterministe (`citation_not_found`). La faiblesse commune aux deux vérifieurs porte sur un cas plus subtil, qu'aucune mesure ne couvre encore : un extrait présent dans le passage mais insuffisant pour justifier la réponse.

## Test de réponse

`openai/gpt-oss-120b` répond aux 243 questions livrées le 2026-12-01 (`quiztonic answer-check`). Les options sont mélangées et la clé n'est pas montrée. Rapport : `evals/benchmark/2026-12-02_answer_openai-gpt-oss-120b_b18b24ba.md`. Dépense : 0,05 $.

| Condition | Résultat |
|---|---|
| Options seules, sans aucun passage | 98,4 % de réponses justes (`single` : 195 / 195 ; `multiple` : 44 / 48). Le hasard donne 25 %. |
| Réponse unique, bonne réponse la plus longue ou non | 100 % dans les deux cas |
| Questions difficiles à deux passages ou plus, un seul passage fourni | 53 sur 54 résolues avec un passage seul (96,6 % des appels) |

Lecture :
- **Sur la suite `mini`, le modèle connaît les réponses sans lire le document.** Les quatre textes portent sur des sujets de manuel scolaire : photosynthèse, Révolution française, tectonique des plaques, vaccins. Ce test ne peut donc mesurer ici ni la devinabilité des questions, ni le besoin de synthèse des questions difficiles : la culture générale du modèle masque les deux.
- **La longueur de la bonne réponse n'est pas l'indice utilisé** : le score est le même quand elle n'est pas la plus longue.
- **Le résultat sur un passage seul va dans le même sens que le constat du 2026-12-01** (les questions difficiles tiennent dans un seul passage), mais il ne le prouve pas, pour la même raison.
- **Pour que ces mesures aient un sens**, la suite d'évaluation doit contenir au moins un document aux faits inventés, que le modèle ne peut pas connaître. Sur des questions vraiment fondées sur ce document, la condition « options seules » devrait retomber près du hasard.

## Suite `fiction` : un test de réponse qui a un sens

Deux documents originaux aux faits inventés forment la suite `evals/datasets/fiction/` : l'archipel de Kerstal en français, l'horloge à marée de Halvren en anglais. Un modèle ne peut pas en connaître les faits.

On génère 20 questions avec la configuration par défaut (Haiku + `gpt-oss-120b`, 1 run sans juge, `2026-12-02_d89695ff_nojudge`) : 20 sur 20 sont livrées, pour 0,00081 $ par question. `gpt-oss-120b` y répond ensuite (rapport `evals/benchmark/2026-12-02_answer_openai-gpt-oss-120b_81da4525.md`). Dépense : 0,02 $.

| Condition | Justes | Lecture |
|---|---|---|
| Options seules, ensemble | 11 / 20 (55 %) | Le hasard donne 25 %. La probabilité d'obtenir au moins 11 bonnes réponses en devinant au hasard est de 0,4 %. |
| Options seules, `easy` | 1 / 6 | Questions bien ancrées dans le document |
| Options seules, `medium` | 5 / 8 | Devinables |
| Options seules, `hard` | 5 / 6 | Très devinables |
| Options seules, bonne réponse la plus longue | 5 / 6 | |
| Options seules, bonne réponse qui n'est pas la plus longue | 3 / 8 | |
| Questions difficiles, un seul passage fourni | 4 sur 6 résolues | |

Lecture :
- **Plus de la moitié des questions se devinent sans le document** quand le modèle ne peut pas s'appuyer sur sa culture générale. Il s'agit surtout des questions moyennes et difficiles.
- **Deux indices expliquent l'essentiel** :
  - la bonne réponse est souvent l'option la plus longue (5 sur 6 trouvées dans ce cas, contre 3 sur 8 sinon) ;
  - les distracteurs des questions de raisonnement s'éliminent par la logique.
- **C'est la mesure qui manquait au juge, dont les 70 % de distracteurs plausibles étaient peu fiables.**
- **L'échantillon est petit** : 20 questions, soit 14 à réponse unique. L'écart avec le hasard est net, mais les taux par difficulté restent indicatifs.
- **La mesure ne coûte presque rien** : moins de 0,03 $ par configuration pour 20 questions, sans juge. Elle peut servir à évaluer une correction des distracteurs (étape 4) à moindre coût.

## Étape 4 : correction des distracteurs et des longueurs (retenue)

**Changement testé.** Trois consignes du prompt de génération sont précisées :
- **Règle 2** : la bonne réponse ne doit être ni la plus longue, ni la plus détaillée, ni la plus nuancée ; si elle porte une précision, chaque distracteur en reçoit une comparable.
- **Règle 7** : avant d'écrire chaque distracteur, le générateur choisit la confusion précise qu'il représente. Aucun distracteur ne doit pouvoir être éliminé par la logique, le bon sens ou sa longueur.
- **Règle 10** : les distracteurs d'une question difficile sont de fausses conclusions construites comme la bonne.

**Mesure.** Suite `fiction`, 3 runs pour chaque version, et test de réponse avec les options seules. Rapports :
- `evals/benchmark/2026-12-02_answer_openai-gpt-oss-120b_07803699.md` pour le prompt actuel (`d89695ff`) ;
- `…_ada56fef.md` pour la variante (`4627ea8a`).

Une vérification sur `mini` (3 runs sans juge, `2026-12-02_4627ea8a_nojudge_x3`) complète la mesure.

| Mesure | Prompt actuel | Variante |
|---|---|---|
| Questions devinées avec les options seules (59 questions) | 57,6 % | 55,9 % |
| Questions faciles / moyennes / difficiles devinées | 33 % / 71 % / 65 % | 22 % / 79 % / 59 % |
| `mini` : bonne réponse = option la plus longue | 58,4 % (historique, 1 015 questions) | 35 % (3 runs) |
| `mini` : livraison / rejet au premier passage / tentatives par question | 99,3 % / 27,3 % / 1,36 | 100 % / 24,4 % / 1,36 |

Lecture :
- **La variante ne rend pas les questions moins devinables.** L'écart reste dans le bruit sur 59 questions. Le modèle devine par le raisonnement, pas seulement par la longueur.
- **Elle réduit nettement le biais de longueur sur `mini`.** La bonne réponse n'est plus la plus longue que dans 35 % des cas, au lieu de 58 %. Pour quatre options, le hasard donne environ 25 %, un peu plus avec les égalités.
- **Elle ne dégrade ni l'acceptation par le vérifieur ni la livraison.** La qualité jugée n'a pas été mesurée, faute de run avec juge.

**Anomalie de coût.** À partir des runs `fiction`, vers 15 h, OpenRouter renvoie un coût nul pour chaque appel à `claude-haiku-5.5` ; un test rapide le confirme (`cost_present=yes cost=0.0`). Le coût de génération manque donc dans ces runs, et leur coût par question est sous-estimé. Les runs du benchmark (étapes 1 à 7) ne sont pas touchés. Un coût nul renvoyé par OpenRouter correspond en général à un appel passé par une clé de fournisseur de l'utilisateur (BYOK), facturé directement par le fournisseur.

Dépense enregistrée pour cette étape : environ 0,17 $, sans la génération par Haiku.

**Décision de l'auteur (2026-12-02) :** la variante est retenue telle qu'elle a été mesurée (les trois règles ensemble), pour la réduction du biais de longueur. La devinabilité reste un problème ouvert.
