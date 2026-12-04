# Défauts plantés et test de réponse — design court (2026-12-02)

> **Archivé** : spécification livrée le 2026-12-02 ; ne pas réexécuter. L'état actuel est dans DESIGN.md et docs/STATUS.md.

Statut : **validé** par l'auteur le 2026-12-02 (« Oui, lance les étapes 2 et 3 », avec des plafonds de 0,25 $ et de 0,10 $).

## Intention

Le benchmark a remplacé le vérifieur par défaut, `gpt-6-luna`, par `openai/gpt-oss-120b` (`evals/results/BENCHMARK.md`). Une réserve reste ouverte : au rejeu, `gpt-oss-120b` diverge de la référence sur environ un tiers des questions, mais on ne sait pas lequel des deux a raison.

Deux mesures peu coûteuses et indépendantes du juge doivent trancher.

1. **Défauts plantés** : des questions acceptées sont abîmées volontairement. Le bon verdict est connu d'avance (rejet), et on compte ce que chaque vérifieur attrape. C'est la méthode du dépôt medquiz-studio (licence MIT), relevée par la veille open source.
2. **Test de réponse** : un modèle bon marché répond aux questions livrées.
   - **Avec les options seules.** S'il dépasse nettement le hasard, la question se devine (distracteurs faibles, bonne réponse trop longue).
   - **Avec un seul passage**, pour les questions difficiles qui citent au moins deux passages. S'il répond juste avec un seul, la question n'exige pas de synthèse.

## Étape 2 : défauts plantés (extension de `quiztonic replay-verifier`)

Les défauts sont plantés uniquement dans des questions **acceptées par la référence**, tirées des rapports enregistrés. Aucun appel de modèle n'est nécessaire pour les fabriquer, et le tirage est reproductible par seed.

| Défaut | Fabrication | Code de rejet attendu |
|---|---|---|
| `wrong_key` | Une bonne réponse de la clé est remplacée par l'index d'un distracteur. Les citations sont inchangées. | `key_exact` |
| `true_distractor` | Une question `multiple` devient `single`. Elle garde une seule de ses bonnes réponses dans la clé ; les autres, vraies, restent parmi les options. C'est l'équivalent déterministe d'une « seconde bonne réponse ». | `key_exact` |
| `wrong_passage` | Chaque passage cité est remplacé par un passage voisin dans l'ordre du document, absent des passages cités d'origine et ne contenant aucun des extraits cités. | `faithfulness` |

- Chaque élément planté est rejoué comme les autres, avec le prompt de production : `reference_accepted=False` et `reference_codes=[code attendu]`.
- Le rapport donne, pour chaque type de défaut, le nombre d'éléments, le nombre de défauts détectés (rejet pour n'importe quel motif) et le nombre détectés avec le code attendu.
- Options du CLI :
  - `--plant` : un type de défaut, option répétable ; quand elle est présente, seuls les éléments plantés sont rejoués ;
  - `--per-kind` : nombre d'éléments par type, 50 par défaut ;
  - `--seed` : graine du tirage, 0 par défaut.
- Run prévu : 50 par type quand c'est possible (le type `true_distractor` est limité par le nombre de questions `multiple` acceptées), pour `gpt-oss-120b` puis pour `gpt-6-luna`. Coût estimé : 0,16 $, plafond total de 0,25 $.

## Étape 3 : test de réponse (`quiztonic answer-check`, nouvelle commande)

- **Éléments** : les questions livrées des rapports enregistrés.
- **Modèle** : passé en argument. Le run utilise `openai/gpt-oss-120b`, assez fort pour exploiter les indices et peu cher.
- **Sortie structurée** : la liste des index choisis. Un nouveau prompt d'évaluation, `answer.md`, donne la consigne : pour `single`, une option ; pour `multiple`, toutes les bonnes options ; répondre avec les passages fournis, ou à défaut d'après les seules options. Il ne fait pas partie du hash de configuration.
- **Neutralisation de la position** : les options sont mélangées avec une graine (`seed:index`) et la clé est renumérotée. Les questions enregistrées avant le mélange à l'assemblage ont leur bonne réponse en A dans 63 % des cas.
- **Condition `options_only`** : toutes les questions, sans passage. On mesure l'exactitude globale, par type et par difficulté. Pour `single`, on la compare au hasard (25 %) et on la ventile selon que la bonne réponse est l'option la plus longue ou non.
- **Condition `single_passage`** : les questions `hard` qui citent au moins deux passages distincts, avec un appel par passage cité. On mesure la part de questions résolues avec un seul passage, et l'exactitude par passage.
- **Exécution** : plafond de dépense et concurrence comme `replay-verifier`. Rapport JSON et Markdown en français dans `evals/benchmark/`.
- **Run prévu** : 243 questions livrées (7 sources du 2026-12-01) et 54 questions difficiles à deux passages ou plus, soit environ 350 appels. Coût estimé : 0,04 à 0,06 $, plafond de 0,10 $.

## Non-objectifs

- Pas de QCM écrits par des humains (Belebele, MediQAl) : il faudrait télécharger des jeux de données tiers.
- Aucun changement de prompt de génération ni de vérification. On mesure seulement.
- Aucun nouveau garde-fou dans la règle du benchmark.

## Critères d'acceptation

- Les défauts plantés sont reproductibles par seed et respectent leur définition. En particulier, un `wrong_passage` ne contient aucun extrait cité, et un `true_distractor` est `single` avec au moins un autre index vrai hors de la clé.
- Le mélange de `answer-check` renumérote la clé correctement.
- Le plafond et la concurrence se comportent comme dans `replay-verifier`.
- Aucun test n'appelle le réseau.
- DESIGN §15 décrit les deux ajouts.
