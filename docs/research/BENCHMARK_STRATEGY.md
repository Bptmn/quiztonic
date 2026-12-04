# Stratégie de test et de benchmark

> **État au 2026-12-04** : historique — les principes tiennent et sont appliqués (jeu figé, `dev` et `test`, fourchettes plutôt que chiffres, juge calibré : DESIGN C-25 et C-28). Les commandes `bench` s'appellent désormais `quality` et les expériences LangSmith du §9 sont retirées (C-29) : le mode d'emploi actuel est [`docs/BENCHMARK.md`](../BENCHMARK.md).

| | |
|---|---|
| **Date** | 2026-12-03 |
| **Base** | PRD 0.14 (N-1, N-2, N-3, F-38), DESIGN 0.15 (C-25), [audit des documents](AUDIT_BENCHMARK_V1.md), [benchmark v1](../../evals/datasets/bench-v1/README.md) |
| **Question** | Comment mesurer QuizTonic pour que deux mesures, à des semaines d'écart, se comparent vraiment ? |
| **Méthode** | Veille sur les pratiques publiées (statistique des évaluations de LLM, gouvernance des jeux de données, contamination, juges LLM, dérive des modèles servis par API) et sur la documentation de LangSmith, puis confrontation avec l'outillage existant de `evals/` |
| **Coût** | Aucun appel payant |

## 1. En bref

**Ce qui change pour le produit.** QuizTonic a maintenant une mesure de qualité fixe : le même lot de documents, rangé une fois pour toutes, sert à chaque comparaison de modèles ou de prompts. Deux mesures prises à des semaines d'écart se comparent enfin.

1. **Le lot de documents ne bouge plus.** Chaque fichier a une empreinte, et un test bloque toute modification discrète. Pour corriger, on crée une nouvelle version, comme les benchmarks publics sérieux. Ceux qui ont corrigé en place ont rendu leurs anciens résultats inutilisables.
2. **Une partie du lot reste fermée.** On règle les prompts sur une moitié (`dev`). L'autre (`test`) ne s'ouvre qu'aux grandes étapes, trois fois au plus par version, avec une raison écrite. Sinon on finit par apprendre l'examen par cœur.
3. **Un résultat est une fourchette, pas un chiffre.** Le même modèle ne répond jamais deux fois pareil : sur une quarantaine de questions, un taux bouge d'environ 7 points d'une mesure à l'autre. On compare donc document par document, avec une marge d'erreur, et on ne conclut pas sur un écart de quelques points.
4. **Le correcteur automatique (le « juge ») et le vérifieur sont contrôlés par une référence faite par des modèles plus puissants** (décision du 2026-12-03, §6.4) : Claude avec un raisonnement poussé, Mistral Large en second avis, un arbitrage des désaccords, et le score de Claude sur des questions publiques corrigées par des humains pour savoir à quel point s'y fier. Le plan d'origine, une centaine de questions annotées par Baptiste, demandait trop de temps.
5. **Les modèles changent sans prévenir chez OpenRouter.** Chaque mesure note les modèles, les prompts et la version du code. Après un changement de modèle, on refait une mesure de référence.
6. **Les seuils d'alerte sont écrits à l'avance**, et une commande les applique. Quand le bruit empêche de trancher, elle répond « à confirmer » au lieu d'inventer un verdict.

**Décidé par Baptiste le 2026-12-03 :** les licences acceptées, la copie de secours des fichiers sur GitHub, le budget de la première mesure (environ 2,2 $, 2,5 $ au plus, puis environ 2,85 $ avec la référence d'annotation) et une référence d'annotation faite par des modèles, sans annotation humaine. **Reste à décider :** remplacer le critère du contrôle du juge, « 85 % d'accord avec l'humain », par « il repère au moins 8 mauvaises questions sur 10 et garde au moins 9 bonnes sur 10 » (§6.2 explique pourquoi l'accord seul trompe).

## 2. Un jeu de données versionné et immuable

**Le constat.** Les benchmarks publics corrigés en place deviennent incomparables d'une année sur l'autre. Les benchmarks maintenus durablement font l'inverse :

- **Versionnage sémantique.** TensorFlow Datasets et le format Croissant (MLCommons) numérotent les jeux en MAJEUR.MINEUR.CORRECTIF. Le MAJEUR change quand les résultats ne sont plus comparables. lm-evaluation-harness donne une version à chaque tâche et l'imprime avec chaque résultat. HELM (Liang et al., 2023) date chaque version de ses scénarios.
- **Erreurs : nouvelle version, jamais correction.** MMLU-Redux (Gema et al., 2024) estime à 6,5 % les questions erronées de MMLU. SWE-bench Verified a été construit parce que 38 % des tâches d'origine étaient mal spécifiées ; il a lui-même été abandonné en février 2026, 59 % de ses tâches étant jugées défectueuses. Dans les deux cas, la correction a pris la forme d'un nouveau jeu nommé, pas d'une modification de l'ancien.
- **Fiche technique.** *Datasheets for Datasets* (Gebru et al., 2021) et les *Data Cards* de Google : composition, provenance, licences, usages prévus et déconseillés, maintenance.
- **Les sources disparaissent.** 38 % des pages web de 2013 n'étaient plus accessibles en 2023 (Pew Research Center, 2024). Les données de recherche disparaissent d'environ 2,6 % par an (Briney, 2024). Un jeu qui ne garde que des URL perd des documents.

**Où garder la copie immuable :**

| Option | Limites | Verdict |
|---|---|---|
| Fichiers dans git | Chaque Mo reste à jamais dans l'historique | Pour les petits fichiers (textes, variantes générées : 3,3 Mo) |
| Git LFS | 10 Gio gratuits, mais chaque téléchargement en CI consomme de la bande passante facturée | Non |
| Release GitHub | Fichiers de moins de 2 Gio, pas de limite de bande passante, releases immuables depuis octobre 2025 | **Retenu** pour les 35 Mo de téléchargements |
| Zenodo | 50 Go par enregistrement, DOI pérenne | Plus tard, pour la vitrine publique |

**Ce que fait QuizTonic** (DESIGN C-25) : un dossier par version majeure (`evals/datasets/bench-v1/`), un manifeste qui épingle chaque fichier, un `SHA256SUMS` dont l'empreinte est épinglée par version dans `tests/unit/test_bench_freeze.py`, et l'empreinte du « cœur » (ce que mesure un run) épinglée par version majeure. Une fiche technique, un CHANGELOG, un `ERRATA.md` en cas d'erreur, et un run « pont » qui rejoue la configuration de référence sur l'ancienne et la nouvelle version majeure.

## 3. Garder un jeu de test à l'écart

**Le risque.** Chaque fois qu'une décision s'appuie sur le jeu de test, celui-ci perd un peu de sa valeur : à force de garder ce qui y marche, on apprend ses particularités.

- Dwork et al. (2015, *The reusable holdout*) le formalisent : la réutilisation adaptative d'un jeu de test biaise les estimations, et seul un accès limité et bruité le préserve. Blum et Hardt (2015, *The Ladder*) appliquent la même idée aux classements Kaggle.
- Recht et al. (2019) ont reconstruit un nouveau jeu de test pour ImageNet : tous les modèles perdent 11 à 14 points, mais leur classement est conservé. Roelofs et al. (2019) trouvent peu de sur-ajustement dans 120 compétitions Kaggle, parce que le jeu privé n'est lu qu'une fois.
- Le réglage automatique de prompts sur-ajuste vite : les gains d'OPRO et méthodes voisines sur le jeu de réglage dépassent de 5 à 20 points ceux du jeu tenu à l'écart.

**Ce que fait QuizTonic.** Les 9 documents vus pendant le réglage sont en `dev` ; le manifeste refuse de charger un document `tuning_exposed` en `test`. `quiztonic bench run --tier test` exige `--reason` et refuse au-delà de 3 lectures par version (`history.jsonl`). On règle sur `dev`, on confirme sur `test` une seule fois par jalon.

## 4. Le bruit : répétitions, intervalles, comparaisons appariées

### 4.1 Le même run ne donne pas deux fois le même résultat

- **Même à température nulle.** He et Thinking Machines (2025) obtiennent 80 réponses distinctes sur 1 000 appels identiques ; la cause est le calcul par lots du serveur, qui change l'ordre des additions flottantes. Atil et al. (2024) mesurent jusqu'à 15 points d'écart de précision entre runs « déterministes », Yuan et al. (2025) jusqu'à 9 points selon la précision numérique.
- **Chez QuizTonic,** les questions sont régénérées à chaque run : la variance vient du générateur, du vérifieur et du juge. Sur `mini` (36 questions), un taux de 27 % a un écart type de 7,4 points par run, et l'écart entre deux runs un écart type de 10,5 points (`TUNING.md`).
- **Répéter les runs** (Miller, 2024, *Adding error bars to evals*) réduit la variance due au tirage des réponses, pas celle due au choix des documents. Plus de documents vaut mieux que plus de répétitions, une fois deux ou trois répétitions faites.

### 4.2 Les bons intervalles pour de petits échantillons

- **Proportions : intervalle de Wilson**, pas l'approximation normale (Brown, Cai et DasGupta, 2001). Bowyer et al. (ICML 2025) le rappellent pour les évaluations de LLM : en dessous de quelques centaines de points, l'intervalle « ± 1,96 écart type » couvre mal, surtout près de 0 % ou 100 %.
- **Les questions d'un même document sont corrélées.** Si un document est difficile, toutes ses questions le sont. L'effet de grappe gonfle la variance d'un facteur DEFF = 1 + (m − 1) × ICC : avec 10 questions par document et une corrélation intra-document de 0,1, DEFF vaut 1,9. On calcule donc les intervalles **par document** : intervalle t à G − 1 degrés de liberté (G documents), et bootstrap en tirant des documents. Avec peu de grappes, les tests « robustes aux grappes » rejettent trop souvent (Cameron et Miller, 2015) : le verdict exige que **les deux** intervalles excluent zéro.
- **Comparer en appariant.** Le plan est déterministe et seedé : un document reçoit les mêmes zones dans les deux runs. On compare donc document par document (candidat − référence), ce qui retire la variance due aux documents. Pour des questions appariées une à une, le test de McNemar en mid-p (Fagerland et al., 2013) ; pour des métriques continues, le bootstrap apparié (Koehn, 2004). Dror et al. (2018) donnent le choix du test selon la métrique.

### 4.3 Ce qu'un run peut détecter (puissance)

Card et al. (2020) montrent que la plupart des comparaisons en TAL manquent de puissance. Écart minimal détectable entre deux runs, risque 5 %, puissance 80 % :

| Taux de base | Questions | Indépendants | Appariés (ρ = 0,5) | Indépendants, grappes (ICC 0,1) |
|---|---|---|---|---|
| 95 % (livraison) | 182 (`dev`) | 6,4 points | 4,5 points | 8,8 points |
| 95 % | 364 (`full`) | 4,5 points | 3,2 points | 6,2 points |
| 27 % (rejet au 1er passage) | 182 | 13,0 points | 9,2 points | 18,0 points |
| 27 % | 364 | 9,2 points | 6,5 points | 12,7 points |

**Conséquence.** Le niveau `smoke` (28 questions) ne voit que les pannes (plus de 15 points). Un écart de 3 points sur la livraison n'est visible qu'apparié sur `full`, ou avec des répétitions. On ne conclut pas sur un écart de quelques points mesuré une fois.

### 4.4 Plusieurs métriques, plusieurs chances de fausse alerte

Six métriques testées chacune à 5 % donnent 26,5 % de chances qu'au moins une sonne à tort. La correction de Holm règle ce problème sur des p-valeurs. QuizTonic retient une règle plus simple : une régression exige à la fois un intervalle qui exclut zéro **et** un écart au-delà d'un seuil fixé à l'avance. Seules 4 règles bloquent ; coût, latence et rejet au premier passage ne font qu'avertir. Le risque résiduel est accepté et écrit ici.

### 4.5 La latence

Le p95 de 25 requêtes ne se borne pas : c'est la deuxième plus lente. La latence se compare en médiane par document, avec un seuil relatif large (+20 %) et non bloquant.

## 5. Contamination : le modèle a-t-il déjà lu le document ?

- **Les modèles mémorisent.** Carlini et al. (2021, 2023) extraient des passages entiers des données d'entraînement ; Chang et al. (2023, *Speak, Memory*) montrent que GPT-4 connaît par cœur des livres du domaine public très diffusés ; Cooper et al. (2025) le confirment sur des modèles ouverts. Le canari de BIG-bench, chaîne censée exclure le jeu des corpus d'entraînement, a été retrouvé dans GPT-4.
- **Détecter la contamination est difficile.** Les attaques par inférence d'appartenance font à peine mieux que le hasard sur les LLM (Duan et al., 2024). La complétion guidée (Golchin et Surdeanu, 2024), le test TS-Guessing (Deng et al., 2024) ou Min-K% (Shi et al., 2024) donnent des indices, pas des preuves.
- **La parade la plus solide est la date.** LiveBench (White et al., 2025) n'utilise que des questions postérieures aux modèles évalués. Les tâches contrefactuelles (Wu et al., 2024) et les faits inventés empêchent de répondre de mémoire. Une référence « options seules » révèle les QCM devinables : Balepur et al. (2024) battent le hasard sur 11 des 12 jeux testés sans montrer la question.
- **Dates de fin d'entraînement** des modèles de référence : Claude Haiku 5.5, juin 2026 ; gpt-oss-120b, juin 2024 ; Gemini 4 Hydrogen, non publiée.

**Ce que fait QuizTonic.** Chaque document a un niveau, de C0 (écrit pour QuizTonic) à C3 (très repris en ligne), et les rapports présentent les résultats par niveau. 6 documents sont postérieurs à juin 2026 (C1). Les textes aux faits inventés mesurent la devinabilité. `acl-en-bert` sert de sonde : un bond sur ce seul document signale de la mémoire. Un écart entre C0/C1 et C3 est un signal à creuser, pas une preuve (Kaushik et Lipton, 2018 : un modèle peut réussir en lisant à peine).

## 6. Le juge LLM, calibré sur des étiquettes humaines

### 6.1 Les biais connus

- **Position** : un juge préfère souvent la première réponse présentée ; GPT-4 ne reste cohérent quand on inverse l'ordre que dans 65 % des cas (Zheng et al., 2023).
- **Auto-préférence** : un modèle reconnaît et favorise ses propres textes (Panickssery et al., 2024). D'où la règle de QuizTonic : générateur, vérifieur et juge de familles différentes.
- **Dérive des critères** : en regardant les sorties, les évaluateurs humains changent leurs critères (Shankar et al., 2024, *Who validates the validators?*). Il faut un guide figé et une trace des règles ajoutées.
- **Le pourcentage d'accord trompe** (Thakur et al., 2024, *Judging the judges*) : un juge peut atteindre un accord élevé avec des scores mal ordonnés.

### 6.2 Comment mesurer l'accord

- **Quand les défauts sont rares, le kappa s'effondre et le pourcentage d'accord flatte.** Avec 100 questions, un kappa mesuré à 0,75 a un intervalle de ± 0,15 si 27 % des questions sont défectueuses, et de ± 0,45 s'il n'y en a que 5 %. Un juge qui dit toujours « correct » obtient 95 % d'accord dans le second cas.
- **On rapporte donc** le pourcentage, le kappa de Cohen, l'AC1 de Gwet (plus stable quand une classe domine) et surtout **TPR** (part des défauts détectés, cible ≥ 0,80) et **TNR** (part des bonnes questions acceptées, cible ≥ 0,90), avec leur intervalle de Wilson.
- **Corriger les taux du juge.** Connaissant TPR et TNR, la correction de Rogan-Gladen (1978) estime le vrai taux de défauts à partir du taux observé. L'inférence « prediction-powered » (Angelopoulos et al., 2023 ; Boyeau et al., 2025) combine un petit jeu étiqueté et beaucoup de notes du juge pour un intervalle valide ; Lee et al. (2025) montrent comment répartir les étiquettes de calibration.

### 6.3 Comment annoter

- **À l'aveugle.** Montrer la suggestion d'un LLM ancre l'annotateur sur elle (Schroeder et al., 2025 ; Choi et al., 2024). La page d'annotation ne montre ni la clé, ni le verdict du vérifieur, ni la note du juge.
- **Combien.** Husain et Shankar recommandent 100 à 200 étiquettes par mode de défaut. 110 questions, moitié rejetées par le vérifieur, en surreprésentant les rejets sur la clé : environ 50 défauts attendus, de quoi estimer le TPR à ± 0,11.
- **Temps.** 2 à 3 minutes par question pour un annotateur qui découvre le document, environ 75 secondes avec la page de QuizTonic (document, recherche et passages cités à l'écran) : 2 h 15 pour 110 questions.
- **Deux annotateurs.** Claude annote les mêmes questions sans voir les étiquettes humaines ; Baptiste n'arbitre que les désaccords. On obtient l'accord inter-annotateurs sans doubler son temps.
- **Deux lots.** Baptiste a demandé des documents lisibles, dans des domaines qu'il connaît. Ses 110 questions viennent donc d'une liste de documents fixée avant le run (textes simples, informatique, IA grand public, cybersécurité, économie, entrepreneuriat, géopolitique). Claude annote aussi 110 questions des autres documents, marquées « annotateur LLM seul ». Deux biais à garder en tête : l'accord Baptiste-Claude mesure la fiabilité de Claude sur des textes faciles, pas sur le droit ou la médecine ; et Claude juge des questions écrites par un autre modèle Claude, ce qui peut le rendre indulgent. Les mesures du vérifieur se donnent par lot.

### 6.4 Depuis le benchmark 1.2.0 : une référence faite par des modèles

Baptiste ne fera pas d'annotation à la main. Le §6.3 reste la pratique recommandée ; voici ce qui la remplace, et ce qu'on perd.

- **Un annotateur plus fort que le système mesuré.** Claude, avec un raisonnement poussé et le document entier, annote les 220 questions écrites par Haiku et jugées par `gpt-oss-120b`. Un juge LLM fort atteint, avec des humains, un accord proche de celui des humains entre eux (Zheng et al., 2023), mais il garde ses biais (§6.1).
- **Un second avis d'une autre famille.** Mistral Large annote les mêmes questions : l'auto-préférence (Panickssery et al., 2024) touche Claude, qui juge un autre Claude, pas Mistral. Les désaccords sur le verdict de défaut sont arbitrés par une passe de Claude qui lit les deux justifications sans savoir laquelle vient de qui (biais de position, §6.1), et marqués « confiance basse ».
- **Un ancrage humain indirect.** Claude annote aussi, à l'aveugle, 200 questions Belebele dont la réponse a été vérifiée par des personnes. Son score y borne sa fiabilité, sur des passages courts.
- **Résultat** (`evals/results/bench-v1/REFERENCE.md`, §3.6 et §3.7). Claude et Mistral s'accordent sur 98 % des étiquettes d'options, mais presque pas sur les questions défectueuses (kappa 0,19 : Claude en voit 12, Mistral 6, 2 en commun). L'arbitrage a donné raison à Claude 14 fois sur 14 : le second avis désigne les cas discutables plus qu'il ne corrige. Sur Belebele, Claude trouve la bonne réponse 97,5 % du temps, mais signalerait à tort près d'une bonne question sur cinq : ses erreurs vont vers la sévérité.
- **Ce qu'on perd.** Aucun contrôle humain sur les questions de QuizTonic : une erreur partagée par Claude et Mistral passe. Les TPR et TNR du vérifieur se donnent donc « selon la référence LLM », par niveau de confiance. Une dizaine de questions vérifiées par une personne, prises parmi les cas de confiance basse, consolideraient la référence (facultatif).

## 7. Les modèles changent sous nos pieds

- **Même nom, autre modèle.** Chen, Zaharia et Zou (2023) mesurent GPT-4 passant de 84 % à 51 % de réussite sur une tâche entre mars et juin 2023, sous le même nom. OpenRouter a retiré plus de 70 modèles. Un modèle ouvert est servi par plusieurs fournisseurs, avec des quantifications et des réglages différents : sur AIME 2025, gpt-oss-120b obtient de 93,3 % à 36,7 % selon le fournisseur. Cai et al. (2025) détectent des substitutions de modèle chez certains fournisseurs. OpenRouter a lancé les points d'accès « Exacto » pour limiter cette variance sur les appels d'outils.
- **Les leviers d'OpenRouter** : `provider.order` (liste ordonnée de fournisseurs), `allow_fallbacks: false` (pas de repli silencieux), `require_parameters: true` (fournisseurs qui respectent tous les paramètres), `quantizations` (précisions acceptées). La réponse et l'API `/generation` indiquent le fournisseur qui a servi l'appel (`provider_name`).
- **Ce que fait QuizTonic aujourd'hui.** Chaque run enregistre les identifiants de modèles, le niveau de raisonnement, les versions des prompts, le hash de configuration et le commit. Ne sont **pas encore enregistrés** : le fournisseur qui a servi chaque appel et sa quantification. C'est la principale lacune de reproductibilité : un écart entre deux runs de gpt-oss-120b peut venir d'un changement de fournisseur. Suite proposée : enregistrer `provider_name` par tâche dans le rapport, puis, pour les runs de benchmark, épingler l'ordre des fournisseurs du vérifieur sans repli.
- **Règle de re-référence.** Un nouveau modèle, un nouveau fournisseur épinglé ou un modèle retiré : on refait une référence `full` (avec répétitions si le budget le permet) avant toute comparaison. Une comparaison n'a de sens qu'entre runs de même cœur et de même configuration, à la variable étudiée près.

## 8. Seuils de régression

| Règle | Type | Seuil | Bloque |
|---|---|---|---|
| Citations valides | absolu, sur le candidat | 100 % | oui |
| Taux de livraison | absolu, sur le candidat | au moins 95 % | oui |
| Erreurs de document | absolu, sur le candidat | 0 | oui |
| Livraison | apparié | − 3 points | oui |
| Couverture | apparié | − 5 points | oui |
| Clé exacte (juge) | apparié | − 3 points | oui |
| Fidélité (juge) | apparié | − 3 points | oui |
| Rejet au premier passage | apparié | + 5 points | non |
| Coût par question livrée | apparié, relatif | + 10 % | non |
| Latence | apparié, relatif | + 20 % | non |

- **Verdict.** « Régression » quand l'écart dépasse le seuil et que l'intervalle exclut zéro ; « à confirmer » quand il dépasse le seuil sans que l'intervalle exclue zéro. Dans ce cas, on ajoute des runs, au plus 3 de chaque côté, nombre décidé avant de regarder. On ne relance pas jusqu'à ce que ça passe.
- **Quand lancer quoi.** C'est la pratique d'Anthropic (*Demystifying evals for AI agents*, janvier 2026 ; *A statistical approach to model evaluations*, 2024) et de Braintrust :
  - les tests hors ligne gratuits à chaque modification ;
  - `smoke` sur une PR qui touche la génération ;
  - `dev` pour trancher entre deux réglages ;
  - `test` et `full` aux jalons.

## 9. LangSmith : ce qu'on utilise, ce qu'on n'utilise pas

| Fonction | Ce qu'elle fait | Usage dans QuizTonic |
|---|---|---|
| Datasets, versions et tags | Chaque modification crée une version ; un tag marque un jalon ; `as_of` lit une version passée | La source de vérité reste git (fichiers et empreintes). Le dataset LangSmith porte l'empreinte du manifeste et du niveau dans son nom (`quiztonic-bench-v1-<niveau>-<empreinte>`) : jamais modifié, un nouveau est créé si le manifeste change. |
| Splits | Sous-ensembles nommés d'un dataset | Remplacés par un dataset par niveau, pour que la règle des lectures du `test` passe par la CLI |
| Experiments, `num_repetitions` | Un run du système sur un dataset, répétable | Chaque `bench run` crée une expérience nommée `bench-v1-<niveau>-<config>` ; `--repeat` fait des runs distincts, chacun enregistré dans `history.jsonl` |
| Comparaison d'expériences | Tableau côte à côte, par exemple | Lecture humaine des traces ; le verdict statistique vient de `quiztonic bench compare` |
| Files d'annotation (simples et par paires, plusieurs relecteurs) | Relecture humaine des runs avec une grille | Écartées pour la référence du vérifieur : 4 options à trois valeurs et la recherche dans un document de 80 pages y sont lentes, et la clé serait visible dans la trace. Utiles plus tard pour comparer deux configurations par paires. |

Sources : documentation LangSmith, *Evaluation concepts* (versions, tags, splits), *Repetition* (`num_repetitions`), *Annotation queues* (files simples et par paires, décembre 2025).

## 10. Évaluer des QCM

- **Les grilles de qualité** (QGEval, Fu et al., 2024) séparent fluidité, pertinence, réponse correcte, distracteurs plausibles, possibilité de répondre depuis le texte. QuizTonic mesure surtout les trois derniers.
- **Règles contre LLM.** Moore et al. (2023) détectent les défauts de rédaction de QCM à 91 % avec des règles, contre 79 % avec GPT-4 : les précontrôles déterministes (`checks.py`) restent utiles à côté du vérifieur.
- **Distracteurs.** Dans des examens réels de sciences infirmières, seuls 52 % des distracteurs sont « fonctionnels », choisis par au moins 5 % des candidats (Tarrant et al., 2009). La plausibilité des distracteurs mesurée par le juge est donc une estimation, à confirmer avec de vrais étudiants après le lancement.

## 11. Synthèse : de la pratique au code

| Pratique | Mise en œuvre | Où |
|---|---|---|
| Jeu figé et versionné | Dossier par version majeure, SHA-256 par fichier, `SHA256SUMS` épinglé | `evals/datasets/bench-v1/`, `tests/unit/test_bench_freeze.py` |
| Copie immuable | Archive des téléchargements dans une release GitHub | `quiztonic bench pack`, `make bench-fetch` |
| Fiche technique et historique | README, CHANGELOG, LICENSE, ERRATA | `evals/datasets/bench-v1/` |
| Jeu de test à l'écart | 3 lectures par version, raison obligatoire | `evals/bench/run.py`, `history.jsonl` |
| Ingestion figée | Empreinte du texte extrait par fichier | `make bench-check`, `evals/results/bench-v1/ingestion.json` |
| Épingles de chaque run | Jeu, cœur, commit, modèles, prompts, graine, budget | `evals/results/bench-v1/runs/*.json` |
| Intervalles et comparaison appariée | Wilson, t par document, bootstrap par document | `evals/bench/stats.py`, `quiztonic bench compare` |
| Seuils de régression | Dans le manifeste, appliqués par la CLI | `manifest.yaml`, `evals/bench/compare.py` |
| Contamination | Niveaux C0 à C3, résultats par niveau, sonde | manifeste, rapport de run |
| Juge calibré | Annotation à l'aveugle, accord, TPR et TNR | `quiztonic bench annotate-*`, `agreement` |
| Budget | Estimation avant run, arrêt au budget | `quiztonic bench estimate`, `--budget-usd` |
| Procédure pour Claude | Skill du projet et règles | `.claude/skills/benchmark/SKILL.md`, `CLAUDE.md` |

## 12. Sources

**Gouvernance des jeux de données**
- Gebru et al. (2021), *Datasheets for Datasets*, Communications of the ACM 64(12).
- TensorFlow Datasets, *Dataset versioning* (documentation) ; MLCommons, *Croissant* (spécification) ; EleutherAI, *lm-evaluation-harness* (versions de tâches).
- Liang et al. (2023), *Holistic Evaluation of Language Models*, TMLR.
- Gema et al. (2024), *Are We Done with MMLU?*, arXiv:2406.04127.
- OpenAI (2024), *Introducing SWE-bench Verified* ; abandon de SWE-bench Verified (février 2026).
- Rein et al. (2023), *GPQA* (canari et archive protégée par mot de passe).
- Pew Research Center (2024), *When Online Content Disappears*.
- Briney (2024), sur la perte des données de recherche.
- GitHub (2025), releases immuables ; Zenodo, politique de conservation.

**Jeu de test et sur-ajustement**
- Dwork et al. (2015), *The reusable holdout*, Science 349.
- Blum et Hardt (2015), *The Ladder*, ICML.
- Recht et al. (2019), *Do ImageNet Classifiers Generalize to ImageNet?*, ICML.
- Roelofs et al. (2019), *A Meta-Analysis of Overfitting in Machine Learning*, NeurIPS.
- Yang et al. (2024), *Large Language Models as Optimizers* (OPRO), ICLR.

**Statistique des évaluations**
- Miller (2024), *Adding Error Bars to Evals*, arXiv:2411.00640.
- Bowyer et al. (2025), *Don't Use the CLT in LLM Evals With Fewer Than a Few Hundred Datapoints*, ICML (position).
- Brown, Cai et DasGupta (2001), *Interval Estimation for a Binomial Proportion*, Statistical Science 16(2).
- Cameron et Miller (2015), *A Practitioner's Guide to Cluster-Robust Inference*, Journal of Human Resources 50(2).
- Fagerland, Lydersen et Laake (2013), *The McNemar test for binary matched-pairs data*, BMC Medical Research Methodology.
- Koehn (2004), *Statistical Significance Tests for Machine Translation Evaluation*, EMNLP.
- Dror et al. (2018), *The Hitchhiker's Guide to Testing Statistical Significance in NLP*, ACL.
- Card et al. (2020), *With Little Power Comes Great Responsibility*, EMNLP.
- He et Thinking Machines Lab (2025), *Defeating Nondeterminism in LLM Inference*.
- Atil et al. (2024), sur le non-déterminisme des réglages « déterministes ».
- Yuan et al. (2025), *Give Me FP32 or Give Me Death?*, sur la précision numérique et la reproductibilité.
- Anthropic (2024), *A statistical approach to model evaluations* ; Anthropic (2026), *Demystifying evals for AI agents*.

**Contamination**
- Carlini et al. (2021), *Extracting Training Data from Large Language Models*, USENIX Security ; Carlini et al. (2023), *Quantifying Memorization Across Neural Language Models*, ICLR.
- Chang et al. (2023), *Speak, Memory: An Archaeology of Books Known to ChatGPT/GPT-4*, EMNLP.
- Cooper et al. (2025), sur l'extraction de livres mémorisés par des modèles ouverts.
- Duan et al. (2024), *Do Membership Inference Attacks Work on Large Language Models?*, COLM.
- Golchin et Surdeanu (2024), *Time Travel in LLMs: Tracing Data Contamination*, ICLR.
- Deng et al. (2024), *Investigating Data Contamination in Modern Benchmarks*, NAACL.
- Shi et al. (2024), *Detecting Pretraining Data from Large Language Models* (Min-K%), ICLR.
- White et al. (2025), *LiveBench*, ICLR.
- Wu et al. (2024), *Reasoning or Reciting?*, NAACL.
- Balepur et al. (2024), *Artifacts or Abduction*, ACL.
- Kaushik et Lipton (2018), *How Much Reading Does Reading Comprehension Require?*, EMNLP.

**Juges et annotation**
- Zheng et al. (2023), *Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena*, NeurIPS.
- Panickssery et al. (2024), *LLM Evaluators Recognize and Favor Their Own Generations*, NeurIPS.
- Shankar et al. (2024), *Who Validates the Validators?*, UIST.
- Thakur et al. (2024), *Judging the Judges*, arXiv:2406.12624.
- Rogan et Gladen (1978), *Estimating prevalence from the results of a screening test*, American Journal of Epidemiology.
- Angelopoulos et al. (2023), *Prediction-powered inference*, Science ; Boyeau et al. (2025), *AutoEval Done Right*.
- Lee et al. (2025), sur la répartition des étiquettes de calibration d'un juge.
- Schroeder et al. (2025), sur l'annotation assistée par LLM ; Choi et al. (2024), sur l'ancrage des annotateurs.
- Husain et Shankar, *AI Evals for Engineers and PMs* (cours et FAQ).
- Gwet (2008), *Computing inter-rater reliability and its variance in the presence of high agreement*, British Journal of Mathematical and Statistical Psychology.

**Modèles servis par API**
- Chen, Zaharia et Zou (2023), *How Is ChatGPT's Behavior Changing over Time?*, arXiv:2307.09009.
- OpenRouter, documentation *Provider Routing* et API `/generation` ; annonce *Exacto* (2025).
- Cai et al. (2025), sur la détection de substitution de modèle par les fournisseurs d'API.

**QCM**
- Fu et al. (2024), *QGEval*, EMNLP.
- Moore et al. (2023), *Assessing the Quality of Multiple-Choice Questions Using GPT-4 and Rule-Based Methods*, EC-TEL.
- Tarrant, Ware et Mohammed (2009), *An assessment of functioning and non-functioning distractors in multiple-choice questions*, BMC Medical Education.

**LangSmith** (docs.langchain.com, consultée le 2026-12-03)
- *Evaluation concepts*, section *Dataset organization* (splits, versions, tags).
- *Repetition* (`num_repetitions`).
- *Annotation queues* (files simples et par paires, plusieurs relecteurs).
- API *datasets/{id}/version* (`as_of`, tags).
