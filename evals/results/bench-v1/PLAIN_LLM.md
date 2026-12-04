# QuizTonic face à un modèle seul (benchmark bench-v1, jeu d'entraînement)

> **État au 2026-12-04** : à jour — seule comparaison avec un modèle seul (DESIGN C-35), faite avant l'OCR sur le run `243cce92_nojudge-3`. À refaire seulement si les règles ou les modèles de génération changent.

*Mesure du 2026-12-04 : 16 documents, 182 questions, un passage par système, juge sur 20 questions par système.*

## En bref

On a donné à trois modèles, seuls, chaque document du jeu d'entraînement en entier, avec les consignes de QuizTonic résumées : nombre de questions, difficultés, citations mot pour mot, pas de « laquelle n'est pas ». Un seul appel par document, sans aucune vérification. Les trois modèles sont Claude Haiku 5.5 (le générateur de QuizTonic lui-même), GPT-6 Luna d'OpenAI (même prix) et Gemini 3.8 Flash de Google (environ 8 fois plus cher).

- **Les réponses sont justes partout, à la précision près de cette mesure.** Le juge confirme la bonne réponse sur 19 ou 20 questions sur 20 pour chacun des quatre systèmes : 95 % pour QuizTonic, 100 % pour Haiku seul et GPT-6 Luna, 95 % pour Gemini Flash. Avec 20 questions, la marge d'erreur est d'environ ±15 points : la mesure ne montre que les gros écarts, et il n'y en a pas. Si la vérification de QuizTonic rend les réponses plus justes, le gain est inférieur à une quinzaine de points sur ce jeu, peut-être bien plus petit. Cette mesure ne peut pas le voir.
- **Les citations tiennent, sauf avec Gemini Flash.** Haiku seul et GPT-6 Luna retrouvent 99 % de leurs citations mot pour mot, et le juge les trouve fidèles. Gemini Flash en invente davantage : 94 % retrouvées, 85 % jugées fidèles. Seules 85 % de ses questions passent les contrôles automatiques du produit, et un document sur 16 est revenu illisible.
- **Seul, un modèle laisse des indices.** GPT-6 Luna met la bonne réponse en première position 87 fois sur 100, Haiku 39 fois (hasard : 25 ; QuizTonic : 14, parce qu'il mélange les options). Avec Haiku seul, la bonne réponse est la plus longue 62 fois sur 100, contre 42 avec QuizTonic. Le mélange s'ajouterait sans frais à un modèle seul ; la longueur, non. Pourtant, un modèle qui devine en voyant seulement les options (mélangées) réussit à peu près autant partout : 78 % pour QuizTonic, de 81 à 85 % pour les modèles seuls, un écart dans le bruit.
- **QuizTonic couvre mieux le document** : 88 % des parties du document ont une question, contre 72 à 84 % pour les modèles seuls. Seul, un modèle s'attarde sur certaines parties et en oublie d'autres.
- **Prix par question livrée** : Haiku seul (0,0007 $, moins d'un millième d'euro) et GPT-6 Luna (0,0003 $) coûtent 3 à 8 fois moins que QuizTonic (0,0025 $). Gemini Flash coûte deux fois plus (0,0048 $) pour un résultat moins bon. Les temps d'attente sont comparables : 39 à 71 s en moyenne par quiz, 57 s pour QuizTonic.

**Ce que ça veut dire pour QuizTonic.** On ne peut pas vendre QuizTonic avec l'idée qu'« un LLM seul se trompe souvent » : avec de bonnes consignes, un bon petit modèle produit des questions justes et bien citées, pour bien moins cher. Ce qui est mesuré en faveur de QuizTonic :
- la couverture de tout le document ;
- l'absence d'indices de position et de longueur ;
- la garantie que chaque citation existe ;
- la tenue face à un modèle moins fiable (Gemini Flash), dont les erreurs le pipeline aurait filtrées.

La valeur de la vérification sur la justesse des réponses reste à prouver avec une mesure plus fine.

**À décider (Baptiste).**
1. Faut-il prouver le gain de la vérification ? Il faudrait juger toutes les questions : environ 4,4 $ par système, soit ~17 $ pour les quatre. Une autre voie serait de mesurer sur des documents plus difficiles, où un modèle seul se trompe davantage.
2. Faut-il revoir le discours produit vers la couverture, les garanties et l'absence d'indices ?
3. Faut-il revoir le coût du pipeline ? Il est 3 à 8 fois plus cher qu'un appel unique bien guidé.

## Tableau complet

| Mesure | QuizTonic (run `243cce92_nojudge-3`) | Haiku 5.5 seul | GPT-6 Luna seul | Gemini 3.8 Flash seul |
|---|---|---|---|---|
| Documents en échec | 0/16 | 0/16 | 0/16 | 1/16 (réponse illisible) |
| Questions livrées | 180/182 (99 %) | 181/182 (99 %) | 181/182 (99 %) | 172/182 (95 %) |
| Conformes aux contrôles automatiques du produit | 180/182 (99 %) | 180/182 (99 %) | 174/182 (96 %) | 154/182 (85 %) |
| Citations retrouvées mot pour mot | 100 % | 99,6 % | 99,0 % | 93,8 % |
| **Clé exacte (juge calibré, 20 q.)** | 95 % (19/20, IC 76-99 %) | 100 % (20/20, IC 84-100 %) | 100 % (20/20, IC 84-100 %) | 95 % (19/20, IC 76-99 %) |
| **Fidélité des citations (juge calibré, 20 q.)** | 100 % (IC 84-100 %) | 100 % (IC 84-100 %) | 100 % (IC 84-100 %) | 85 % (17/20, IC 64-95 %) |
| Couverture du document (Coverage@N) | 88 % | 74 % | 84 % | 72 % |
| Énoncés inversés | 0 % | 0 % | 0,6 % (1) | 0 % |
| Bonne réponse en 1re position (hasard : 25 %) | 14 % | 39 % | 87 % | 24 % |
| Bonne réponse = option la plus longue | 42 % | 62 % | 53 % | 38 % |
| Répartition des difficultés et types respectée | (garantie par le plan) | 14/16 documents | 16/16 | 13/16 |
| Devinable avec les seules options (gpt-oss-120b, options mélangées) | 78 % | 81 % | 85 % | 81 % |
| Coût par question livrée | 0,0025 $ | 0,0007 $ | 0,0003 $ | 0,0048 $ |
| Coût du jeu (16 quiz) | 0,45 $ | 0,13 $ | 0,06 $ | 0,82 $ |
| Temps moyen / p95 par quiz | 57 s / 116 s | 53 s / 112 s | 39 s / 58 s | 71 s / 117 s |

IC : intervalle de confiance à 95 % (Wilson). Un seul passage par système : les écarts de quelques points sont dans le bruit. Le test « devinable » a une marge d'environ ±6 points. Les écarts de position, de longueur, de couverture et de citations de Gemini Flash, eux, sont nets.

Détail :
- **Échecs aux contrôles automatiques**
  - Haiku seul : une question à 3 options, une citation introuvable.
  - GPT-6 Luna : 6 citations introuvables, une clé invalide, un énoncé inversé.
  - Gemini Flash : 18 citations introuvables.
- **Questions refusées par le juge**
  - QuizTonic : une clé jugée inexacte (`dinum-fr-guide-ia-agents`).
  - Gemini Flash : deux citations infidèles (`mdn-fr-redirections`) et une question fausse et mal citée (`anssi-fr-cybersecurite-startups`).

Fichiers, dans `baselines/` :
- les trois mesures de modèle seul : `2026-12-04_dev_*.json` et `.md` ;
- les tests « devinable » : `2026-12-04_answer_*` ;
- les échantillons jugés : `*_judge20_s0.json`, tirés avec la graine 0 et répartis sur les documents ;
- le tableau brut : `2026-12-04_dev_comparison.md`, produit par `quiztonic bench baseline-compare`.

## Méthode

- **Commande** : `quiztonic bench baseline --tier dev --model … --budget-usd …` (DESIGN §15.1, C-35). Un appel par document : le texte extrait entier, le même que lit QuizTonic, avec l'empreinte `c0b903afcfd4`. Les options du document : nombre, difficultés, types, langue. Le prompt `evals/bench/baseline_prompt.md` reprend en condensé les règles de `generation.md`. Température 0,7, comme la génération du produit, raisonnement par défaut du modèle, au plus 32 000 jetons de sortie. Aucune vérification, aucun nouvel essai.
- **Notation** : les contrôles déterministes du produit (`precheck`), avec les citations cherchées dans tout le texte. Une question aux options ou à la clé invalides n'est pas livrée. Une citation introuvable, une bonne option sans citation, un énoncé inversé ou une mauvaise langue comptent contre le contrat. Les métriques gratuites (couverture, position et longueur de la clé) sont calculées comme pour QuizTonic.
- **QuizTonic** : le run enregistré `2026-12-04_dev_243cce92_nojudge-3`, sans nouveau run. Son test « devinable » a été refait sur ce run (`2026-12-04_answer_openai-gpt-oss-120b_44e2c9e6`, 78 %, comme les 78,5 % du run `-2`).
- **Juge** : `quiztonic bench baseline-judge --sample 20 --seed 0`, configuration calibrée (Gemini 4 Hydrogen, `judge.md` 03b91c2fe417), avec les mêmes preuves que dans un run (passages cités et trois passages proches par option). Il n'est calibré que pour la clé exacte et la fidélité des citations (C-28).
- **Dépense réelle** : génération 0,13 $ (Haiku seul), 0,06 $ (GPT-6 Luna) et 0,82 $ (Gemini Flash) ; tests « devinable » 0,10 $ ; juge 1,60 $ (0,34 à 0,45 $ par système). **Total : 2,71 $.** Il faut peut-être y ajouter l'appel Gemini illisible, dont le coût n'a pas été remonté (de l'ordre de 0,05 $). Aucun appel de modèle n'a été rejoué depuis le cache, seulement quelques calculs de proximité de texte.

## Réserves

- **Texte lu** : le run QuizTonic date d'avant le changement de structure des lignes du texte brut (commit `d074e19`, DESIGN C-33). Pour les 3 documents en texte brut sur 16 (`mini-fr-revolution-francaise`, `fiction-en-halvren-tide-clock`, `long-fr-maspero-egyptologie`), il a lu un texte aux retours à la ligne légèrement différents de celui des modèles seuls. Le contenu est le même, la comparaison reste indicative pour ces trois documents.
- **Prompt fort** : le modèle seul reçoit les règles de QuizTonic, résumées. Un utilisateur qui écrirait « fais-moi un quiz » obtiendrait sans doute moins bien. On mesure ici ce que le pipeline ajoute à un modèle déjà bien guidé.
- **Un passage par système**, pas de répétition. Les conclusions portent sur les grands écarts seulement.
- **Haiku seul et le plafond de sortie** : sur les deux plus longs documents (20 questions), Haiku a produit environ 29 000 jetons, raisonnement compris, près du plafond de 32 000. Aucune réponse n'a été coupée.
- **Juge sur 20 questions** : ±15 points environ. Il ne voit que les gros écarts. « Pas d'écart vu » ne veut pas dire « pas d'écart ».
- **Juge et Gemini Flash** : le juge (Gemini 4 Hydrogen) a jugé un modèle de sa propre famille, avec un risque de complaisance. Malgré cela, Gemini Flash est le moins bon sur les citations.
- **Gemini Flash et le mélange des options** : sa bonne réponse n'est en première position que 24 fois sur 100, sans mélange de notre part.
