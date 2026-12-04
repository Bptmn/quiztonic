# Prompt « réponses rivales » (piste A) : mesure sur bench-v1 (2026-12-04)

> **État au 2026-12-04** : à jour — le prompt « réponses rivales » mesuré ici est celui du produit (DESIGN C-31). Ses runs lisent le texte d'avant les changements de lecture des PDF (structure des lignes, OCR) : ils ne servent plus de base de comparaison.

## En bref

- **Ce qui change.** Le générateur reçoit une consigne réécrite pour ses mauvaises réponses :
  - chacune doit être une vraie réponse concurrente à la question exacte (une cause pour un « pourquoi », une valeur pour un « combien ») ;
  - avant de rendre sa question, il relit les quatre options comme s'il n'avait pas lu le document ;
  - la bonne réponse ne reprend plus les mots de l'énoncé.

  Le vérifieur, les contrôles automatiques et la règle (b) ne changent pas (DESIGN 0.22, C-31). C'est la piste A de l'étude de devinabilité (`docs/research/GUESSABILITY.md`, PR #6), recalée sur la règle (b).
- **Qualité : un peu moins de mauvaises réponses qu'on écarte par simple bon sens.**
  - Questions où un lecteur sans le document écarte au moins deux mauvaises réponses : 46 % → 38 % sur ce run.
  - En cumulant avec le run de l'étude, la baisse est d'environ 7 points (intervalle à 95 % : −12 à −2).
  - Le gain est modeste et inégal : cette fois il porte surtout sur les questions à réponses multiples, dans l'étude sur les questions à réponse unique.
- **Ce qui ne change pas.**
  - Sans le document, un modèle trouve toujours environ 8 bonnes réponses sur 10 (80 % avant, 80 % après). Ce qui reste devinable, c'est le savoir du domaine.
  - Toutes les questions sont livrées (182 sur 182 dans les trois runs), et le refus au premier essai reste stable (21 % → 23 %).
- **Le prix.** Le générateur écrit environ 15 % de texte en plus à chaque appel.
  - Le coût par question monte d'environ 8 % (0,0024 $ → 0,0025 $), soit 0,002 $ de plus pour un quiz de 10 questions.
  - Un document est servi en 59 s en moyenne au lieu de 47 s. Une partie de cet écart vient de la charge du fournisseur : il n'y a qu'un run de référence, mesuré plus tôt le matin, et deux runs identiques diffèrent déjà de ±20 s par document. Le texte en plus explique sans doute quelques secondes.
  - Le p95 passe de 90 s à 103-104 s. La cible du PRD est de 90 s (N-7), à la limite déjà avant ; les configurations d'avant la règle (b) étaient à 111-115 s.
- **Ce que Baptiste doit décider.** Fusionner ou non. Je recommande de fusionner : le gain de qualité est réel et va dans le sens du PRD (distracteurs plausibles, F-13 c), pour un surcoût faible. Les leviers forts sur la devinabilité restent les décisions produit G et H de l'étude (questions sur ce que seul le document dit, part de questions à réponses multiples).

Dépense de la mesure : **1,04 $** de crédits OpenRouter (plafond 1,10 $) : deux runs `dev` (0,44 $ et 0,48 $) et trois tests de devinabilité (0,11 $). L'annotation à l'aveugle par Claude ne consomme pas de crédits. Pas de juge. Architecture inchangée : seul le texte du prompt de génération change.

## 1. Configurations comparées

| | Référence | Candidat |
|---|---|---|
| Configuration | `6d19ee12` (règle b, DESIGN 0.18) | `243cce92` |
| Runs | `2026-12-04_dev_6d19ee12_nojudge` | `2026-12-04_dev_243cce92_nojudge`, `…_nojudge-2` |
| Prompt `generation` | `0946f1cb666e` | `42d101490d62` : règles 2 et 7 de la piste A, règle 11 gardée |
| Autres prompts, modèles, rubrique | identiques (vérification `d24dc2fa7f02`, rubrique `6984f819d42d`, Haiku 5.5, gpt-oss-120b, DeepSeek v4 flash pour le contrôle à l'aveugle) | identiques |

Même cœur de benchmark (`f650c78e05de4895`), même niveau `dev` (16 documents, 182 questions), même graine des plans (12). Seul le prompt de génération change.

- **Commits.** Le premier run candidat tourne sur le commit `fa73a89`, sans modification locale. Le second est marqué « modifications non commitées » : il s'agit seulement des scripts d'annotation de `docs/research/scripts/` et de leurs données, rien sous `src/`.
- **Traces.** Le second run et les tests de devinabilité tournent sans trace LangSmith (`LANGSMITH_TRACING=false`, `--no-langsmith`). Le premier run a démarré avant cette consigne ; LangSmith a refusé ses traces (quota épuisé, réponses 429).

**Ce qui a changé dans le prompt** (diff complet : `git show fa73a89`) :

- **Règle 2.** La bonne réponse ne reprend pas un mot ou une expression distinctive de l'énoncé, sauf si toutes les options le reprennent. Quand les options combinent deux faits, chaque moitié apparaît dans exactement deux options, pour que compter les moitiés ne trahisse pas la réponse.
- **Règle 7, plausibilité.** Un distracteur est une réponse rivale à la question exacte : il donne le même genre de réponse que la bonne, respecte chaque mot et chaque présupposé de l'énoncé, et un apprenant qui connaît le sujet en général sans avoir lu ces passages pourrait y croire. « Une affirmation vraie qui ne répond pas à la question n'est pas un distracteur. »
- **Règle 7, relecture.** Avant de rendre la question, le générateur relit l'énoncé et les options comme s'il n'avait jamais vu les passages, et réécrit les options faibles.
- **Inchangé.** Un distracteur reste faux d'après les passages : il contredit un fait énoncé, ou attribue à la mauvaise chose une notion du document ; jamais une affirmation que les passages ne tranchent pas. La règle 11 (pas d'énoncé inversé) reste en place.

## 2. Comparaison appariée (`quiztonic bench compare`)

16 documents, candidat = moyenne des deux runs `243cce92`.

| Métrique | Référence | Candidat | Écart | IC 95 % (t) | IC 95 % (bootstrap) | Verdict |
|---|---|---|---|---|---|---|
| Livraison | 100,0 % | 100,0 % | +0,0 pt | 0 à 0 | 0 à 0 | stable |
| Couverture | 92,7 % | 90,3 % | −2,4 pt | −7,2 à +2,4 pt | −6,7 à +1,8 pt | stable |
| Rejet au 1er essai | 20,8 % | 23,5 % | +2,7 pt | −4,8 à +10,2 pt | −4,2 à +9,1 pt | stable (non bloquant) |
| Coût par question livrée | 0,0022 $ | 0,0025 $ | +0,0002 $ | −0,0000 à +0,0005 $ | +0,0000 à +0,0004 $ | à confirmer (non bloquant) |
| Latence par document | 46,5 s | 59,1 s | +12,6 s | +3,0 à +22,2 s | +4,3 à +21,1 s | régression (non bloquant) |

Seuils durs du candidat : citations valides 100 %, livraison 100 %, aucune erreur de document. Avec le premier run seul, la latence était « à confirmer » (+13,3 s, IC −0,4 à +27,1 s) : c'est ce qui a déclenché le second run, conformément au critère fixé avant la mesure.

| Run | Livrées | Tentatives | Rejet 1er essai | p50 / p95 (s) | Coût total | Coût par question | Délais dépassés |
|---|---|---|---|---|---|---|---|
| `6d19ee12` | 182/182 | 238 | 39 | 37 / 90 | 0,428 $ | 0,00235 $ | 0 |
| `243cce92` | 182/182 | 235 | 41 | 53 / 104 | 0,444 $ | 0,00244 $ | 3 |
| `243cce92-2` | 182/182 | 247 | 46 | 55 / 103 | 0,481 $ | 0,00264 $ | 1 |

## 3. Coût et latence : d'où vient l'écart

Tokens par appel (moyenne sur toutes les tentatives) :

| Tâche | `6d19ee12` | `243cce92` | `243cce92-2` |
|---|---|---|---|
| Génération, entrée | 4 608 | 4 803 | 4 839 |
| Génération, sortie | 1 591 | 1 823 | 1 843 |
| Génération, coût par appel | 0,00126 $ | 0,00139 $ | 0,00141 $ |
| Vérification, sortie | 1 080 | 1 078 | 1 103 |
| Contrôle à l'aveugle, sortie | 1 030 | 681 | 679 |

- **Le surcoût vient du générateur.** Le prompt est plus long (+200 tokens d'entrée) et, surtout, le générateur écrit 15 % de plus (relecture des options). L'appel de génération coûte 10 à 12 % de plus. Le run de la piste A dans l'étude montrait le même écart contre ses deux références (1 805 tokens de sortie contre 1 643 et 1 699). C'est donc un effet du prompt, pas du hasard : environ +8 % par question livrée, puisque la génération pèse les deux tiers du coût.
- **La latence est surtout du bruit, avec un petit effet réel.**
  - Les 15 % de texte en plus allongent chaque appel de génération de 1 à 2 s. Un créneau enchaîne au plus 2 à 4 tentatives, donc l'effet attendu est de quelques secondes par document.
  - L'écart par document est très bruité. Entre les deux runs candidats, identiques, il vaut −1,4 s en moyenne avec un intervalle de −23 à +20 s. Par exemple, `hal-fr-magnetostatique` passe de 120 s à 37 s d'un run à l'autre.
  - Seuls 9 documents sur 16 sont plus lents dans les deux runs candidats.
  - Le run de référence est unique et plus rapide que tous les runs antérieurs (p95 de 90 s contre 111 à 115 s le 2026-12-03).
  - Sans un run de référence relancé à la même heure, on ne peut pas séparer l'effet du prompt de la charge du fournisseur. Ce run aurait coûté 0,43 $ de plus, au-delà du plafond.

## 4. Rejets et contrôle à l'aveugle

Motifs de rejet sur tout le run (toutes tentatives) :

| Motif | `6d19ee12` | `243cce92` | `243cce92-2` |
|---|---|---|---|
| `difficulty_matches` | 32 | 32 | 30 |
| `distractors_plausible` | 9 | 8 | 15 |
| `key_exact` | 5 | 4 | 4 |
| `citation_not_found` | 3 | 2 | 6 |
| `key_invalid` | 2 | 3 | 4 |
| `self_contained` | 4 | 0 | 3 |
| `options_invalid` | 2 | 2 | 3 |
| `blind_defensible` | 1 | 0 | 1 |
| `answer_unsupported` | 1 | 0 | 0 |
| `timeout` | 0 | 3 | 1 |

- **Contrôle à l'aveugle (règle b).** 37 appels pour la référence, 31 et 33 pour le candidat ; 1, 0 et 1 rejet. La crainte était que des distracteurs « plausibles pour qui connaît le sujet » restent plus souvent indéterminables ou deviennent défendables. Elle ne se vérifie pas.
- **Pas de nouveau motif de rejet.** Le second run a plus de rejets « distracteurs peu plausibles » (15 contre 9 et 8) et de citations introuvables (6 contre 3 et 2). Le premier run n'en a pas plus : ces écarts restent dans le bruit d'un run (rejet au premier essai stable, §2).

## 5. Qualité des distracteurs : annotation à l'aveugle

**Protocole** (le même que l'étude, §3.4 et §5.2 de `docs/research/GUESSABILITY.md`) :

- **Les questions.** Les 182 questions livrées de la référence et les 182 du premier run candidat, mélangées sans marque en 6 lots.
- **Les lots.** Chaque lot contient les deux versions, mais jamais les deux versions d'un même créneau (`docs/research/scripts/cue_batches.py`).
- **Les annotateurs.** Six instances de Claude (Opus 5.5) ne lisent que le guide (`docs/research/results/guessability/cue_guide.md`) et leur lot, sans le document ni la clé.
- **Deux passes.** Un lecteur profane écarte ce que le bon sens, l'énoncé ou la forme permettent d'écarter. Puis Claude répond avec toutes ses connaissances.
- **Le calcul.** `docs/research/scripts/cue_stats.py` fait les comptes. Il retrouve exactement les chiffres publiés par l'étude à partir de ses étiquettes (1,35 → 1,17 distracteur écarté par question, 48 % → 38 %).

**Le critère fixé avant la mesure** : la part de questions avec au moins deux distracteurs écartables par le bon sens doit être plus basse ou égale.

| Mesure (écart apparié par document, IC 95 %) | Toutes (182 / 182) | Réels, réponse unique (89 / 89) | Réels, réponses multiples (37 / 37) |
|---|---|---|---|
| Distracteurs écartés par le profane, par question | 1,35 → 1,25 ; −0,08 [−0,32 ; +0,16] | 1,51 → 1,45 ; −0,03 [−0,44 ; +0,38] | 1,19 → 0,84 ; −0,36 [−0,75 ; +0,03] |
| Au moins deux distracteurs écartés | 46 % → 38 % ; −6 pts [−15 ; +3] | 52 % → 51 % ; +0 pt [−14 ; +14] | 46 % → 22 % ; −25 pts [−43 ; −7] |
| Profane sûr de lui et juste | 54 % → 51 % ; −2 pts [−11 ; +7] | 58 % → 58 % | 43 % → 24 % ; −22 pts [−38 ; −6] |
| Claude avec ses connaissances : juste | 96 % → 94 % | 98 % → 100 % | 95 % → 78 % ; −18 pts [−33 ; −3] |

Détail complet, avec les indices et les documents de fiction : `docs/research/results/guessability/cue_prompt_a_rule_b/stats.md`.

**Avec le run de l'étude.**

- **La méthode.** Chaque mesure compare la piste A à sa propre référence, prise au même moment : `4627ea8a` avant la règle (b) pour l'étude, `6d19ee12` ici. On moyenne les deux écarts par document, puis on calcule l'intervalle sur les 16 documents.
- **L'approximation.** Les deux références et les deux prompts ne sont pas identiques (la règle 11 en plus ici).

| Mesure | Étude | Ce run | Cumul, IC 95 % (t) |
|---|---|---|---|
| Distracteurs écartés par question | −0,19 | −0,08 | **−0,13** [−0,27 ; −0,00] |
| Au moins deux distracteurs écartés | −8 pts | −6 pts | **−7 pts** [−12 ; −2] |
| Profane sûr de lui et juste | −10 pts | −2 pts | −6 pts [−14 ; +2] |
| Réels, réponse unique : au moins deux écartés | −15 pts | +0 pt | −7,5 pts [−15 ; −0,4] |

**Ce que ça montre.**

- **Le critère est tenu**, sur ce run (46 % → 38 %) et en cumul (−7 pts, l'intervalle exclut zéro). Le gain est plus petit que dans l'étude et ne se place pas au même endroit : réponses multiples ici, réponse unique dans l'étude. Il faut le lire comme un effet modeste et réel, pas comme un chiffre précis.
- **Les éliminations pour un absolu** (« toujours », « seul ») reculent de 34 à 20. Les éliminations parce que l'option ne répond pas à l'énoncé ne reculent pas cette fois (79 → 87). Elles étaient déjà plus rares dans la référence règle (b) (79) que dans celle de l'étude (113).
- **Claude « expert » se trompe plus souvent sur les réponses multiples du candidat (95 % → 78 %). Ce ne sont pas des clés fausses.**
  - J'ai relu les 8 cas avec leurs citations, et le document confirme la clé à chaque fois. Le MDN en français place les redirections JavaScript avant celles de `<meta>`. Le livre de Ball dit que Galilée réside à Florence en 1616. Le guide de l'ANSSI cite 28 fiches thématiques et non 17. Le cours de sociologie appelle « indicateur » ce que l'option nomme « variable ».
  - Ces questions portent davantage sur ce que dit ce document précis. Elles se devinent moins, ce qui va dans le sens de la décision G de l'étude.
- **Fiction** (2 documents, 20 questions par version) : pas d'effet lisible (0,95 → 0,95 distracteur écarté), comme dans l'étude.

**Limites.**

- Un seul annotateur, Claude, de la même famille que le générateur, sans contrôle humain.
- Un seul run candidat annoté. La stabilité d'une instance à l'autre mesurée par l'étude est bonne (kappa 0,73 à 0,83).
- Dans un lot, des questions du même document peuvent se renseigner entre elles. Un annotateur l'a signalé pour 3 questions de fiction (passe expert seulement). C'était déjà le cas dans l'étude et cela touche les deux versions de la même façon.

## 6. Devinabilité par un modèle (`quiztonic answer-check`)

`openai/gpt-oss-120b` reçoit l'énoncé et les options mélangées, sans le document.

| Questions | `6d19ee12` | `243cce92` | `243cce92-2` | Écart apparié (moyenne des deux runs), IC 95 % |
|---|---|---|---|---|
| Toutes | 80,2 % | 81,8 % | 78,5 % | −0,9 pt [−8,2 ; +6,4] |
| Réponse unique | 87,1 % | 89,3 % | 84,0 % | −0,0 pt [−6,2 ; +6,2] |
| Réponses multiples | 62,0 % | 62,0 % | 64,0 % | −3,6 pts [−20,0 ; +12,8] |
| Fiction | 9/20 | 13/20 | 10/20 | trop peu de questions |

Aucun effet, comme dans l'étude : quand le bon sens ne suffit plus, le savoir du domaine prend le relais. Composants : `components/2026-12-04_answer_openai-gpt-oss-120b_9ba51940` (référence), `_d495145a` et `_e5dd0a9c` (candidat).

## 7. Conclusion

Les critères avaient été fixés avant la mesure.

| Critère | Résultat |
|---|---|
| Livraison, rejet au 1er essai, coût par question : pas de « régression » dans `compare` | tenu : stable, stable, « à confirmer » |
| p95 dans la dérive connue du fournisseur (environ 20 s) | tenu : +13-14 s |
| Distracteurs écartables par le bon sens : en baisse ou stables | tenu : −6 pts sur ce run, −7 pts [−12 ; −2] en cumul |

**Recommandation : adopter le prompt.**

- **Le gain.** Le gain de qualité est modeste mais constant sur deux mesures indépendantes, sans appel de modèle en plus.
- **Le prix.** Environ +8 % de coût par question, réel et expliqué. La latence monte de quelques secondes par document, plus le bruit du fournisseur.
- **La cible N-7.** Le p95 de 90 s du PRD n'est tenu par aucun run candidat. Il ne l'était qu'au ras par la référence, et jamais avant la règle (b). Si N-7 doit devenir un critère de sortie, il faudra le traiter à part : échéance, parallélisme ou modèle de génération plus rapide.

**Suites possibles** (non lancées) :

- **Un run de référence relancé à la même heure qu'un run candidat** (environ 0,9 $) pour mesurer l'effet du prompt sur la latence ;
- **Une nouvelle référence du benchmark.** La configuration de référence (`REFERENCE.md`, `4627ea8a`) date d'avant la règle (b) et ce prompt. Un run `full` compte comme une lecture du jeu `test`.
- **Les décisions produit G et H** de l'étude, seuls leviers forts sur la devinabilité.

## Annexe : fichiers, commandes et dépense

| Fichier | Contenu |
|---|---|
| `src/quiztonic/llm/prompts/generation.md` | Prompt de génération `42d101490d62` |
| `runs/2026-12-04_dev_243cce92_nojudge.*`, `runs/2026-12-04_dev_243cce92_nojudge-2.*` | Les deux runs candidats (dans `history.jsonl` et `HISTORY.md`) |
| `components/2026-12-04_answer_openai-gpt-oss-120b_{9ba51940,d495145a,e5dd0a9c}.*` | Tests de devinabilité de la référence et des deux runs candidats |
| `docs/research/results/guessability/cue_prompt_a_rule_b/` | Lots à l'aveugle, étiquettes de Claude, clés (`keys.json`) et `stats.md` |
| `docs/research/scripts/cue_batches.py`, `cue_stats.py` | Construction des lots et calcul des écarts appariés |

Commandes (les commandes payantes sans trace LangSmith) :

```bash
LANGSMITH_TRACING=false LANGCHAIN_TRACING_V2=false uv run --env-file <checkout>/.env quiztonic bench run --tier dev --budget-usd 0.50 --no-judge --no-langsmith
uv run quiztonic bench compare --baseline runs/2026-12-04_dev_6d19ee12_nojudge.json --candidate runs/2026-12-04_dev_243cce92_nojudge.json --candidate runs/2026-12-04_dev_243cce92_nojudge-2.json
LANGSMITH_TRACING=false LANGCHAIN_TRACING_V2=false uv run --env-file <checkout>/.env quiztonic answer-check --suite bench-v1 --from runs/<run>.json --model openai/gpt-oss-120b --budget-usd 0.05 --out evals/results/bench-v1/components
PYTHONPATH=. uv run python docs/research/scripts/cue_batches.py --run base=runs/2026-12-04_dev_6d19ee12_nojudge.json --run cand=runs/2026-12-04_dev_243cce92_nojudge.json --out <dossier des annotateurs> --keys docs/research/results/guessability/cue_prompt_a_rule_b/keys.json --seed 7
PYTHONPATH=. uv run python docs/research/scripts/cue_stats.py --keys docs/research/results/guessability/cue_prompt_a_rule_b/keys.json --labels docs/research/results/guessability/cue_prompt_a_rule_b --base base --cand cand
```

(chemins `runs/` et `components/` relatifs à `evals/results/bench-v1/`)

| Poste | Coût |
|---|---|
| Run `dev` `243cce92` | 0,444 $ |
| Run `dev` `243cce92-2` | 0,481 $ |
| Tests de devinabilité (référence et deux runs candidats) | 0,110 $ |
| **Total** | **1,035 $** |
