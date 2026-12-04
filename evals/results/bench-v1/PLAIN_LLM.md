# QuizTonic face à un modèle seul (benchmark bench-v1, jeu d'entraînement)

*Mesure du 2026-12-04. Première partie : contrôles automatiques et test « devinable ». La justesse des réponses selon le juge attend l'accord sur son coût (voir la fin).*

## En bref

On a donné à deux modèles, seuls, chaque document du jeu d'entraînement en entier (16 documents, 182 questions), avec les mêmes consignes que QuizTonic, résumées : nombre de questions, difficultés, citations mot pour mot, pas de « laquelle n'est pas ». Un seul appel par document, sans aucune vérification. Les deux modèles sont Claude Haiku 5.5, le générateur de QuizTonic lui-même, et GPT-6 Luna d'OpenAI, au même prix.

- **Sur la forme, un bon modèle seul fait presque aussi bien.** Presque toutes les questions sont livrées et respectent les règles automatiques : 99 % pour Haiku seul, 96 % pour GPT-6 Luna, 99 % pour QuizTonic. Plus de 99 % des citations se retrouvent mot pour mot dans le document.
- **Seul, un modèle laisse des indices qui trahissent la bonne réponse.** GPT-6 Luna met la bonne réponse en première position 87 fois sur 100, Haiku 39 fois, pour 25 attendues au hasard. QuizTonic est à 14 %, parce qu'il mélange les options. La bonne réponse est aussi plus souvent la plus longue : 62 % avec Haiku seul contre 42 % avec QuizTonic. Le mélange s'ajouterait sans frais à un modèle seul ; la longueur, non.
- **QuizTonic couvre mieux le document** : 88 % des parties du document ont une question, contre 74 % avec Haiku seul et 84 % avec GPT-6 Luna. Seul, le modèle s'attarde sur certaines parties et en oublie d'autres, surtout dans les longs documents.
- **Un modèle seul coûte 3 à 8 fois moins cher**, avec un temps d'attente comparable : 0,07 centime par question avec Haiku seul et 0,03 avec GPT-6 Luna, contre 0,25 centime avec QuizTonic. Le temps moyen par quiz est de 53 s, 39 s et 57 s.
- **Ce que ces chiffres ne disent pas encore : les réponses sont-elles justes ?** C'est l'argument central de QuizTonic : une bonne réponse vraiment bonne, des mauvaises réponses vraiment fausses, vérifiées par un second modèle. Seul le juge peut le mesurer, et il coûte environ 0,024 $ par question.

**Ce que ça veut dire pour QuizTonic.** La valeur du produit ne peut pas reposer sur « des questions bien formées avec des citations » : un modèle seul y arrive à un coût 3 à 8 fois plus faible. Elle tient à deux choses : la couverture du document, qui est mesurée et meilleure, et la justesse vérifiée des réponses, qui n'est pas encore mesurée ici. La réponse du juge dira si l'écart de prix se justifie.

**À décider (Baptiste).** Faut-il lancer le juge ? Sur 40 questions par système, avec Gemini Flash en troisième modèle, le plafond est d'environ 5 $ (dépense probable ~4,4 $). La version économique, sur 20 questions, revient à environ 3,4 $ au plafond, avec des résultats moins précis (±15 points).

## Tableau complet

| Mesure | QuizTonic (run `243cce92_nojudge-3`) | Haiku 5.5 seul | GPT-6 Luna seul |
|---|---|---|---|
| Questions livrées | 180/182 (99 %) | 181/182 (99 %) | 181/182 (99 %) |
| Conformes aux contrôles automatiques du produit | 180/182 (99 %) | 180/182 (99 %) | 174/182 (96 %) |
| Citations retrouvées mot pour mot | 100 % | 99,6 % | 99,0 % |
| Couverture du document (Coverage@N) | 88 % | 74 % | 84 % |
| Énoncés inversés | 0 % | 0 % | 0,6 % (1) |
| Bonne réponse en 1re position (hasard : 25 %) | 14 % | 39 % | 87 % |
| Bonne réponse = option la plus longue | 42 % | 62 % | 53 % |
| Répartition des difficultés et types respectée | (garantie par le plan) | 14/16 documents | 16/16 documents |
| Devinable avec les seules options (gpt-oss-120b, options mélangées) | 78 % | 81 % | 85 % |
| Coût par question livrée | 0,0025 $ | 0,0007 $ | 0,0003 $ |
| Coût du jeu (16 quiz) | 0,45 $ | 0,13 $ | 0,06 $ |
| Temps moyen / p95 par quiz | 57 s / 116 s | 53 s / 112 s | 39 s / 58 s |
| Clé exacte, fidélité (juge calibré) | en attente | en attente | en attente |

Un seul passage par système : les écarts de quelques points sont dans le bruit. Le test « devinable » a une marge d'environ ±6 points sur 180 questions, donc les trois systèmes ne s'y distinguent pas. Les écarts de position (14 % contre 39 % et 87 %), de longueur et de couverture, eux, sont nets.

Détail des échecs aux contrôles :
- Haiku seul : une question à 3 options, une citation introuvable.
- GPT-6 Luna : 6 citations introuvables, une clé invalide, un énoncé inversé.

Fichiers :
- les deux mesures de modèle seul : `baselines/2026-12-04_dev_*.json` et `.md` ;
- les tests « devinable » : `baselines/2026-12-04_answer_*.json` ;
- le tableau a été produit par `quiztonic bench baseline-compare`.

## Méthode

- **Commande** : `quiztonic bench baseline --tier dev --model … --budget-usd …` (DESIGN §15.1, C-35). Un appel par document : le texte extrait entier, le même que lit QuizTonic, avec l'empreinte `c0b903afcfd4`. Les options du document : nombre, difficultés, types, langue. Le prompt `evals/bench/baseline_prompt.md` reprend en condensé les règles de `generation.md`. Température 0,7, comme la génération du produit, raisonnement par défaut du modèle, au plus 32 000 jetons de sortie. Aucune vérification, aucun nouvel essai.
- **Notation** : les contrôles déterministes du produit (`precheck`), avec les citations cherchées dans tout le texte. Une question aux options ou à la clé invalides n'est pas livrée. Une citation introuvable, une bonne option sans citation, un énoncé inversé ou une mauvaise langue comptent contre le contrat. Les métriques gratuites (couverture, position et longueur de la clé) sont calculées comme pour QuizTonic.
- **QuizTonic** : le run enregistré `2026-12-04_dev_243cce92_nojudge-3`, sans nouveau run. Son test « devinable » a été refait sur ce run (`2026-12-04_answer_openai-gpt-oss-120b_44e2c9e6`, 78 %, comme les 78,5 % du run `-2`).
- **Dépense réelle** : 0,13 $ pour Haiku seul, 0,06 $ pour GPT-6 Luna, 0,08 $ pour les trois tests « devinable », soit **0,27 $ en tout**. Aucun appel n'a été rejoué depuis le cache.

## Réserves

- **Texte lu** : le run QuizTonic date d'avant le changement de structure des lignes du texte brut (commit `d074e19`, DESIGN C-33). Pour les 3 documents en texte brut sur 16 (`mini-fr-revolution-francaise`, `fiction-en-halvren-tide-clock`, `long-fr-maspero-egyptologie`), il a lu un texte aux retours à la ligne légèrement différents de celui des modèles seuls. Le contenu est le même, la comparaison reste indicative pour ces trois documents.
- **Prompt fort** : le modèle seul reçoit les règles de QuizTonic, résumées. Un utilisateur qui écrirait « fais-moi un quiz » obtiendrait sans doute moins bien. On mesure ici ce que le pipeline ajoute à un modèle déjà bien guidé.
- **Un passage par système**, pas de répétition. Les conclusions portent sur les grands écarts seulement.
- **Haiku seul et le plafond de sortie** : sur les deux plus longs documents (20 questions), Haiku a produit environ 29 000 jetons, raisonnement compris, près du plafond de 32 000. Aucune réponse n'a été coupée.
- **Juge** : quand il tournera, il faudra savoir que le juge (Gemini 4 Hydrogen) jugera Gemini Flash, un modèle de sa propre famille, avec un risque de complaisance. Il est calibré pour la clé exacte et la fidélité des citations seulement (C-28).
