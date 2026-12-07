# LangSmith : quoi en faire pour la démo, et ce qu'il ne remplace pas

> **État au 2026-12-07** : étapes 1 à 4 implémentées, une PR par étape (coût réel et empreinte de configuration dans les traces, PR #55, fusionnée ; masquage du texte des documents par défaut, PR #58 ; chiffres des relectures de la démo en *feedback*, PR #61 ; miroir des runs du banc en expériences, cette PR). Les retours des testeurs ne vont pas dans LangSmith : pas d'instance hébergée, chacun lance le dépôt avec ses propres clés. Les quatre runs `dev` de la latence (référence `47c6db2c`, doublement `801e2fcf` ×3) sont publiés dans le dataset `quiztonic-bench-v1-dev`. Réglages du workspace (alerte d'usage, anciens datasets, alertes) : non appliqués, en attente de décision. Le texte qui suit est l'étude d'origine.

| | |
|---|---|
| **Date** | 2026-12-07 |
| **Question** | Comment QuizTonic doit-il utiliser LangSmith : (a) pour observer le produit (API, démo hébergée) ; (b) ses fonctions de test de modèles et de prompts font-elles mieux que le banc qualité ? |
| **Base** | DESIGN 0.47 (§14, C-7, C-21, C-29, C-30, C-37), SDK `langsmith` 0.16.2, documentation LangSmith lue le 2026-12-07 (pages citées en chemin court : `/langsmith/cost-tracking` = `https://docs.langchain.com/langsmith/cost-tracking`) |
| **Workspace** | Lu sans rien modifier, par le serveur MCP LangSmith : projets, limites d'usage, rétention, règles, alertes, datasets, tables de prix, usage facturé |
| **Dépense** | 0 € : aucun appel de modèle, aucune trace envoyée |
| **Taux** | 1 $ = 0,86 € |

## 1. En bref, pour Baptiste

**Ce qu'on garde tel quel.** Le banc qualité reste l'outil qui décide. Il fait des choses que LangSmith ne fait pas : documents figés et vérifiés, refus de comparer deux runs qui n'ont pas lu le même texte, plafond de dépense, cache qui rejoue les appels déjà payés, intervalles de confiance, résultats versionnés dans git, et tout cela hors connexion. LangSmith ne calcule aucun intervalle de confiance et ne connaît ni nos plafonds ni notre cache (§5).

**Ce qu'on adopte, en quatre étapes (§7).**

1. **Le vrai coût dans LangSmith** (une demi-journée). Aujourd'hui, LangSmith affiche un coût nul pour nos trois modèles par défaut : sa table de prix ne reconnaît pas les noms de modèles d'OpenRouter. On lui enverra le coût réel que facture OpenRouter, celui de nos rapports. Les tableaux de bord et les alertes sur le coût deviennent alors justes, sans table de prix à entretenir. On ajoute aussi l'empreinte de configuration du banc dans chaque trace, pour relier un quiz réel à la configuration mesurée.
2. **Cacher le contenu des documents dans les traces** (une journée), avant que des proches envoient leurs propres documents. Aujourd'hui, les appels de modèle tracés contiennent des extraits du document et les questions produites. Le masquage (F-31, prévu mais pas fait) garde la structure, les temps, les coûts et les codes de refus, sans le texte.
3. **L'avis des testeurs** (une journée). Un pouce levé ou baissé par question sur la page de démo, rattaché à la trace du quiz. Les relectures que tu fais déjà en mode relecture y seraient recopiées en chiffres. Les retours ne comptent pas dans le quota de traces.
4. **Les runs du banc dans la vue de comparaison de LangSmith** (une journée), par une commande gratuite qui envoie un run déjà fait, sans le relancer. Chaque document y devient une ligne, avec ses scores, et LangSmith colore en rouge et vert ce qui régresse ou progresse. C'est la vitrine pour le portfolio, pas l'outil de décision.

**Ce qu'on n'adopte pas.** Lancer les mesures depuis LangSmith (`evaluate`), des juges automatiques sur chaque quiz réel, le Prompt Hub comme source des prompts, le plugin pytest, les files d'annotation pour les testeurs, et Insights, réservé aux offres payantes (§6).

**Quota et coût.** Tout le plan consomme environ 300 à 500 traces par mois : les quiz de la démo (une trace chacun), plus une trace par document pour chaque run du banc envoyé (3 pour un `smoke`, 16 pour un `dev`). L'offre gratuite en donne 5 000. Le risque reste celui de novembre : un outil qui trace des milliers d'appels isolés. La règle actuelle (aucune commande ne trace sans `--langsmith`) le couvre et reste en place.

**Ce que tu dois décider (§8).**

- **Relever la limite de décembre ?** Le workspace est bloqué à 5 371 traces par mois, une limite que tu as fixée le 2026-10-27, et décembre en compte déjà 5 404. Sans changement, aucun quiz n'est tracé avant le 1er janvier. Passer la limite à 6 500 coûterait au plus 2,40 € de plus ce mois-ci.
- **La région de LangSmith.** Je ne peux pas la lire (elle est dans `.env`). Si c'est la région US, les documents de tes proches y passeraient. Avec le masquage, il n'en reste que la structure ; une organisation en région UE serait plus propre pour une démo ouverte.
- **Quatre petits réglages du workspace**, que je peux faire après ton accord : une alerte d'usage à 80 % de la limite, la suppression des quatre anciens datasets d'expérience (fin novembre et début décembre), une alerte sur le taux d'erreur, et une sur le coût, celle-ci après l'étape 1.

## 2. Le workspace aujourd'hui (lecture seule)

- **Un seul workspace, personnel, partagé avec IndiJobHunter.** Projets : `quiztonic`, `evaluators`, et quatre projets `indijobhunter-*`. Les deux applications se partagent la même limite mensuelle : un pic d'IndiJobHunter peut couper les traces de QuizTonic, et inversement.
- **Limites d'usage fixées par toi le 2026-10-27** : 5 371 traces par mois, dont 5 055 en rétention longue ; aucun seuil d'alerte réglé. Le palier gratuit de l'offre Developer est de 5 000 traces par mois, et il ne bloque d'office que sans moyen de paiement enregistré (`/langsmith/usage-and-billing`, « Plan-level monthly unique traces limit »). L'usage facturé apparaît dans l'API de facturation (quelques unités par mois) : un moyen de paiement est donc probablement enregistré, et c'est ta propre limite qui bloque.
- **Décembre** : 5 404 traces au 2026-12-04, dont 4 945 le 2 décembre (les outils de rejeu avant la correction C-29) ; plus rien depuis le 4 décembre. La limite est atteinte, donc les traces suivantes sont refusées par LangSmith (erreur 429), y compris celles des quiz de l'API.
- **Prix, déduit de la facturation** : la ligne « Extended Trace Upgrades » de décembre vaut exactement 151 traces longues × 0,0025 $. Le surcoût d'une trace longue est donc de 2,50 $ pour 1 000 traces (environ 2,15 €), et le prix d'une trace de base au-delà du palier gratuit est sans doute le même. La documentation ne donne pas ces prix : ils sont sur la page des tarifs.
- **Rétention** : réglage par défaut (`is_custom: false`), soit 14 jours pour les traces de base et 180 jours pour les traces longues (`/langsmith/usage-and-billing`, tableau des durées ; 400 jours avant septembre 2026).
- **Coût affiché** : sur les 92 quiz tracés en novembre et décembre, le coût total vaut 0 au niveau de la trace. Par modèle, il est nul (`null`) pour `anthropic/claude-haiku-5.5`, `openai/gpt-oss-120b` et `deepseek/deepseek-v4-flash-0731`, nos trois modèles par défaut. La table de prix intégrée attend `claude-haiku-5-5` (avec des tirets) ou `anthropic/claude-haiku-5-5`, alors qu'OpenRouter écrit `claude-haiku-5.5`. Quelques modèles d'essai ont un coût, calculé sur les prix publics et non sur ce qu'OpenRouter a facturé.
- **Temps** : sur ces 92 quiz, p50 51 s, p99 120 s ; 3 erreurs (3 %).
- **Rien d'autre de réglé** : aucune règle automatique, aucune alerte, aucun prix personnalisé. Il reste quatre datasets d'expérience des anciennes commandes `aevaluate` (`quiztonic-mini-*`, `quiztonic-bench-v1-*`), retirées le 2026-12-04, et un projet `evaluators` (300 traces de leurs évaluateurs).

## 3. Observer le produit : ce qu'on a, ce qui manque

### 3.1 Forme de la trace : bonne

Une trace par quiz, `quiz_generation`, dont l'identifiant est le `trace_id` rendu au client (DESIGN §14, C-29). La lecture du document et l'index n'envoient qu'un résumé. Le graphe est dessous, un sous-arbre par question, avec chaque appel de modèle étiqueté `task:*`. C'est la forme que recommande LangSmith : un run racine par requête, des enfants par étape, des métadonnées pour filtrer (`/langsmith/add-metadata-tags`, `/langsmith/filter-traces`). Rien à changer sur la forme.

### 3.2 Métadonnées : ajouter ce qui relie un quiz au banc

Ce qu'on a déjà sur le run racine (N-18) : identifiant de requête et de clé, empreinte du document, options, modèles, raisonnement, graine, version de l'application, versions des prompts et de la rubrique ; en fin de génération, le coût par tâche (C-7), le nombre de questions livrées et demandées, la raison d'un quiz partiel.

Ce qui manque :

- **`config_hash`**, l'empreinte de configuration du banc (`evals/runner.py`). Elle permet de filtrer les quiz réels de la configuration mesurée par un run donné. Il faut déplacer son calcul dans le paquet produit (`observability/`) : la couche `api` ne doit pas importer `evals`. Un test vérifie que l'empreinte reste identique, sinon les noms des runs déjà faits ne correspondraient plus.
- **Des valeurs numériques simples à grouper** : `latency_s`, `delivery_rate`, `first_pass_rejections`, et un indicateur `over_n7` (plus de 90 s). Le filtre de LangSmith ne compare des nombres que dans `metadata` (`/langsmith/filter-traces`, « Match a JSON key »).
- **Les mêmes clés sur les appels de modèle** : LangSmith ne propage pas les métadonnées du run racine vers ses enfants (`/langsmith/dashboards`, note de « Group by »). Les passer dans la configuration LangChain du graphe (`graph_config`), qui, elle, se propage aux runnables enfants, permet de grouper les appels par configuration et par niveau de difficulté.

### 3.3 Coût : envoyer le coût d'OpenRouter, pas une table de prix

C-7 a écarté les tables de prix de LangSmith : OpenRouter facture le coût réel, cache des consignes et clés du fournisseur compris (`llm/costs.py`), et nos rapports s'en servent. Mais LangSmith n'en sait rien. L'adaptateur `ChatOpenRouter` lui envoie le fournisseur (`openrouter`), le nom du modèle et les nombres de tokens. Le coût, lui, reste dans `response_metadata` (`langchain_openrouter/chat_models.py`), et LangSmith ne le lit pas. D'où le coût nul relevé au §2.

LangSmith accepte un coût envoyé directement, pour tout type de run, dans `usage_metadata.total_cost` (`/langsmith/cost-tracking`, « Other runs: Send costs » et « LLM calls: Send costs directly »). Le SDK 0.16.2 le permet par `run.set(usage_metadata=...)`. Proposition :

- **Sûr** : écrire le coût réel du quiz (`CostTracker`) dans `usage_metadata.total_cost` du run racine, en plus des métadonnées actuelles. La somme de la trace devient juste, ce qui suffit aux tableaux de bord et aux alertes sur le coût.
- **À vérifier pendant l'étape 1** : le coût par appel de modèle. Il faudrait ajouter `input_cost`, `output_cost` et `total_cost` à l'`usage_metadata` du message rendu par l'adaptateur. Rien ne garantit que LangSmith lit ces champs dans le message d'un run LangChain : un quiz réel tracé le dira (environ 0,01 €).
- **Écarté** : des prix personnalisés pour nos cinq modèles. Ils seraient à tenir à jour à chaque changement de modèle, ignoreraient la remise du cache et les clés du fournisseur, et LangSmith ne recalcule pas les traces déjà reçues (`/langsmith/cost-tracking`).

### 3.4 Tableaux de bord et alertes

- **Tableau de bord** : LangSmith en génère un par projet (nombre de traces, taux d'erreur, tokens, coût, scores des retours), et l'on peut en créer d'autres. Ses graphiques donnent la latence en moyenne, p50 ou p99, se groupent par étiquette ou par clé de métadonnées et se filtrent (`/langsmith/dashboards`). Proposition, une fois l'étape 1 faite : un tableau « QuizTonic démo » sur les runs `quiz_generation`, avec le nombre de quiz, la latence p50 et p99, le taux d'erreur, le coût par quiz, la part de quiz livrés en entier, et les scores des testeurs, groupés par `config_hash`. Pas de code : un réglage du workspace, à faire après ton accord.
- **Alertes** : elles portent sur le nombre de runs, le coût, les erreurs (nombre ou pourcentage), les scores de retour et la latence moyenne, sur une fenêtre de 5 ou 15 minutes. Elles partent vers Slack, PagerDuty ou un webhook (`/langsmith/alerts`). **Une alerte « p95 > 90 s » n'existe pas** : seule la latence moyenne est proposée. Pour une démo à faible trafic, deux alertes suffisent : taux d'erreur des `quiz_generation` au-dessus de 20 % sur 15 minutes, et coût au-dessus de 0,50 $ sur 15 minutes (une boucle ou un abus). L'alerte sur le coût n'a de sens qu'après l'étape 1. N-7 (90 s) se suit dans le banc et sur le tableau de bord, pas par une alerte.
- **Insights** (regroupement automatique des traces par thème) : réservé aux offres Plus et Enterprise (`/langsmith/insights`). Non.

### 3.5 Rétention

14 jours pour une trace de base, c'est un bon défaut pour des documents de tiers : rien ne reste longtemps. Deux pièges à connaître :

- **Un retour envoyé par le SDK fait passer la trace en rétention longue** (180 jours, payante au-delà du palier) : `create_feedback` a `extend_trace_retention=True` par défaut dans le SDK 0.16.2, alors que la documentation laisse entendre qu'il faut le demander (`/langsmith/usage-and-billing`, « Data retention auto-upgrades »). Il faudra le passer explicitement à `False`.
- **Les règles automatiques et les évaluateurs en ligne allongent aussi la rétention par défaut.** Raison de plus pour ne pas en créer (§6).

Les expériences envoyées depuis le banc sont en rétention longue d'office (`/langsmith/upload-existing-experiments`, réponse d'exemple avec `"trace_tier": "longlived"`). Elles ne contiennent que les documents libres du banc, ce qui ne pose pas de problème.

### 3.6 Masquage du contenu (F-31) : à faire avant d'ouvrir la démo

Aujourd'hui, le run racine, la lecture et l'index sont résumés, mais **chaque appel de modèle tracé contient le prompt (des passages du document) et la réponse (les questions)**. EXPLOITATION.md le dit, et c'est acceptable pour les documents de Baptiste. Ce ne l'est plus pour ceux de ses proches.

Ce que propose LangSmith (`/langsmith/mask-inputs-outputs`, `/langsmith/conditional-tracing`) :

- `LANGSMITH_HIDE_INPUTS` et `LANGSMITH_HIDE_OUTPUTS` : tout cacher, partout, y compris nos résumés. C'est trop brutal.
- `Client(hide_inputs=fn, hide_outputs=fn)` ou `create_anonymizer` : une fonction appliquée à chaque run avant l'envoi.
- `tracing_context(replicas=[{"project_name": ..., "updates": {"inputs": {}, "outputs": {}}}])` : un masquage par requête. La documentation avertit que `updates` peut être ignoré si la réplique vise le même projet que la trace active : c'est fragile.
- Dans LangSmith même, les droits `runs:read-inputs` et `runs:read-outputs` cachent le contenu aux autres membres. Cela ne sert à rien ici : le seul membre, c'est Baptiste.

Proposition : un réglage `QUIZTONIC_TRACING__CONTENT` à deux valeurs.

- `masked`, le défaut : un `Client` dont les fonctions `hide_inputs` et `hide_outputs` gardent la structure, les rôles des messages, les nombres, les booléens et une liste fermée de champs courts (codes de refus, verdicts, niveaux), et remplacent tout autre texte par sa longueur (`"<texte masqué : 1 234 caractères>"`).
- `full` : rien n'est masqué. Baptiste s'en sert pour ses propres documents, par exemple avec `make demo`.

Une seule politique par processus, simple à tester. Un test hors ligne (`tests/support/tracing.py`, `capture_runs`) génère un quiz et vérifie qu'aucun run envoyé ne contient un extrait du document, comme le test des journaux (N-19). À vérifier au passage : que les runs LLM de LangChain passent bien par ce même client. Le traceur LangChain prend le client par défaut du SDK, que le réglage doit donc remplacer.

## 4. L'avis des testeurs

### 4.1 Ce que LangSmith offre

- **Retour sur une trace** : `client.create_feedback(trace_id=..., run_id=..., key=..., score=..., value=..., comment=...)`. Avec `trace_id`, le client Python l'envoie en tâche de fond (`/langsmith/attach-user-feedback`). Un retour n'est pas une trace : il ne compte pas dans le quota.
- **Liens pré-signés** : un lien à usage limité dans le temps (3 heures par défaut) qu'un navigateur appelle directement, sans clé (`/langsmith/presigned-feedback-tokens`).
- **Files d'annotation** : une file de traces à relire dans l'interface, avec une grille (`/langsmith/annotation-queues`).
- **Tableaux de bord et alertes** sur les scores de retour (§3.4).

### 4.2 Proposition

- **Pour les proches : une route de la démo, pas un lien pré-signé.** La page envoie à `POST /demo/feedback` (hors contrat OpenAPI, comme `/demo/reviews`) un pouce par question et, au choix, l'une de quelques étiquettes (« la bonne réponse est fausse », « deux réponses possibles », « hors sujet »). Le serveur appelle `create_feedback` sur la trace du quiz avec `extend_trace_retention=False`, et écrit une ligne de journal sans contenu. Par rapport aux liens pré-signés : aucun appel du navigateur vers un tiers, ça marche aussi traçage éteint (seul le journal reste), on garde la main sur le débit, et le contrat de l'API ne bouge pas.
  - Clés : `user_question_ok` (score 0 ou 1 ; l'indice de la question dans `value`) et `user_problem` (catégorie).
  - Pas de commentaire libre en mode `masked` : il citerait souvent le document.
- **Pour le mode relecture de Baptiste : garder `.reviews/` comme source, en recopier les chiffres.** Le dossier local reste la référence : il garde le document, il marche hors connexion, et `quiztonic reviews summary` le lit. À l'enregistrement d'une relecture, on envoie aussi sur la trace (le `trace_id` est dans le `QuizResult` enregistré) : la part d'options jugées justes (`review_correct_rate`), le nombre de défauts par étiquette, et la difficulté ressentie. Ces chiffres apparaissent alors sur les tableaux de bord, à côté de la configuration et du coût.
- **Pas de file d'annotation pour les testeurs.** Avec le contenu masqué, une file n'a rien à montrer. Et Baptiste ne veut pas d'annotation humaine longue : Claude reste l'annotateur de référence du banc.
- **Consentement.** La page dit, avant l'envoi : « Votre document sert à générer le quiz ; il n'est pas conservé. Le déroulé du quiz (temps, coût, étapes, sans le texte) et vos avis sont enregistrés dans LangSmith, chez LangChain, pendant 14 jours. » Le README (« où vont vos données ») est mis à jour dans la même PR.

## 5. Tester des modèles et des prompts : LangSmith face au banc

### 5.1 Ce que LangSmith offre (vérifié le 2026-12-07)

- **Datasets** versionnés par étiquette de date (`as_of`), avec des splits, des métadonnées et des pièces jointes, gardés sans limite de durée (`/langsmith/manage-datasets`, `/langsmith/manage-datasets-programmatically`, `/langsmith/evaluate-with-attachments`).
- **Expériences** par `evaluate` ou `aevaluate` (`num_repetitions`, `max_concurrency`, `metadata`, `upload_results=False` pour ne rien envoyer), avec des évaluateurs en code, des juges LLM (openevals), des évaluateurs de synthèse et la comparaison par paires (`evaluate_comparative`) (`/langsmith/evaluate-llm-application`, `/langsmith/repetition`, `/langsmith/llm-as-judge-sdk`, `/langsmith/evaluate-pairwise`, `/langsmith/local`). Chaque exemple fait une trace ; les évaluateurs sont tracés dans un projet `evaluators` sauf `disable_evaluator_tracing=True` (d'où les 300 traces du §2).
- **Vue de comparaison** : lignes colorées en rouge ou en vert selon qu'elles régressent ou progressent par rapport à une expérience choisie, nombre de lignes par score, filtres sur les métadonnées, différences côte à côte, graphiques d'une expérience à l'autre (`/langsmith/compare-experiment-results`, `/langsmith/analyze-an-experiment`). **Aucun test statistique** : pas d'intervalle de confiance, pas de valeur p.
- **Prompt Hub et Playground** : prompts versionnés par commit, étiquettes `staging` et `production`, essais dans le Playground. Un point d'accès « compatible OpenAI » s'y règle par son URL ; OpenRouter devrait marcher, ce n'est pas vérifié (`/langsmith/manage-prompts`, `/langsmith/playground-model-providers`). Garder les prompts dans git et en pousser une copie vers le Hub n'a pas de fonction dédiée : la documentation décrit le sens inverse, du Hub vers GitHub (`/langsmith/prompt-commit`).
- **Plugin pytest** : `@pytest.mark.langsmith` fait de chaque test un exemple et de chaque lancement une expérience ; `LANGSMITH_TEST_TRACKING=false` n'envoie rien (`/langsmith/pytest`).
- **Évaluateurs en ligne** : des juges qui notent un échantillon des traces de production, avec un taux d'échantillonnage. Ils allongent la rétention des traces notées par défaut (`/langsmith/online-evaluations-llm-as-judge`, `/langsmith/usage-and-billing`).
- **Envoyer une expérience faite ailleurs** : `POST /api/v1/datasets/upload-experiment` crée une expérience à partir de résultats déjà calculés (entrées, sorties, scores, début et fin de chaque ligne), dans un dataset « géré à l'extérieur » créé par ce même appel (`/langsmith/upload-existing-experiments`). Le SDK 0.16.2 ne l'enveloppe pas : un appel HTTP direct. Les tokens et le coût ne sont pas acceptés : ils passent en scores ou en métadonnées.

### 5.2 Comparaison honnête

| Critère | Banc qualité (actuel) | LangSmith seul |
|---|---|---|
| Reproductibilité des entrées | Documents figés par SHA-256, empreinte du texte lu, refus de rejouer ou de comparer sur un texte différent (C-34) | Dataset versionné par date, sans notion de texte lu ni de refus |
| Ce qu'on compare | Le produit entier (lecture, plan, génération, vérification, remplacements) par document, plan seedé | Ce que fait la fonction cible ; on pourrait y mettre `QuizService.generate` |
| Coût d'un run | Plafond `--budget-usd` vérifié avant et entre les documents, estimation préalable, cache qui rejoue les appels payés (C-30) | Aucun plafond ; `LANGSMITH_TEST_CACHE` met en cache les appels HTTP pour le plugin pytest, sans espace par répétition |
| Décision | `quality compare` : écart apparié par document, intervalle t et bootstrap, seuils et verdict fixés d'avance | Couleurs rouge et vert par ligne, sans test statistique |
| Juge | Calibré contre une référence (C-28), sur demande | Juges LLM génériques, à calibrer soi-même |
| Résultats | JSON et Markdown versionnés dans git, relus par les rejeux | Dans le SaaS ; expériences gardées 180 jours |
| Hors connexion, gratuit | Oui, sauf les appels de modèle | Non ; chaque exemple consomme une trace |
| Quota | Rien | Une trace par exemple et par répétition, plus les évaluateurs : un `dev` avec 3 répétitions et 2 évaluateurs tracés fait environ 150 traces |
| Lecture, partage, portfolio | Rapports Markdown | Très bon : vue de comparaison, graphiques, liens publics |

Conclusion : LangSmith ne teste pas mieux nos modèles et nos prompts. Il les montre mieux. Le banc décide : il connaît le texte lu, le budget, le cache et la statistique. LangSmith présente les runs déjà faits. C'est l'hybride retenu (§7, étape 4) : aucune régénération, aucune dépense de modèle, et C-21 et C-29 restent vrais.

### 5.3 Un run du banc dans LangSmith : la forme

- **Dataset** : `quiztonic-bench-v1-<niveau>[-<profil>]`, géré à l'extérieur, créé au premier envoi. Une ligne par document, d'identifiant stable (`uuid5` de l'identifiant du document), pour que la vue de comparaison aligne les mêmes documents d'un run à l'autre. Entrées : identifiant, langue, format, genre, contamination, nombre de questions et répartition demandées ; jamais le texte, qui est dans git.
- **Expérience** : nommée comme le run (`2026-12-07_dev_47c6db2c_nojudge`), avec ses épingles en métadonnées (`config_hash`, cœur, profil, commit, modèles, versions des prompts, texte lu, « Réf. » si c'est une référence).
- **Scores par document** : `delivery_rate`, `coverage`, `citations_valid`, `first_pass_rejection_rate`, `cost_per_delivered_usd`, `latency_s`, part de réponses ancrées dans leur citation ; les scores du juge s'il a tourné.
- **Scores de synthèse** : ceux du rapport, p95 compris.
- **Sorties** : les questions livrées, lisibles dans la vue côte à côte. Les documents du banc sont sous licence libre.
- **Début et fin de chaque ligne** : la latence du document. Le rapport ne garde que la durée par document, et l'API exige que chaque ligne tienne dans la fenêtre de l'expérience : on reconstruit des horaires cohérents à partir du début du run et des durées, sans prétendre à des horaires réels. Le rapport du run reste la référence.
- **Quota** : une trace longue par ligne : 3 pour un `smoke`, 16 pour un `dev`, 33 pour un `full`. Envoyer les références existantes (une dizaine de runs) fait environ 150 traces.

## 6. Ce qu'on n'adopte pas, et pourquoi

| Fonction | Pourquoi non |
|---|---|
| `evaluate` / `aevaluate` comme lanceur du banc | Déjà essayé puis retiré (C-29) : pas d'arrêt au plafond entre deux documents, pas de cache par répétition, pas de refus sur un texte lu différent, des traces d'évaluateurs en plus |
| Évaluateurs en ligne (juge sur chaque quiz réel) | Le vérifieur juge déjà chaque question avant la livraison ; un juge de plus coûte environ 0,02 € par question, allonge la rétention par défaut et n'a pas de contenu à lire une fois le masquage en place |
| Prompt Hub comme source des prompts | Les prompts sont des fichiers versionnés dont l'empreinte entre dans `config_hash` : deux sources se contrediraient. Le Playground reste utile pour un essai ponctuel de Baptiste, sans code |
| Plugin pytest | Nos tests tournent hors ligne avec des modèles scriptés ; le plugin enverrait des traces ou ne ferait rien (`LANGSMITH_TEST_TRACKING=false`) |
| Files d'annotation pour les testeurs | Rien à lire une fois le contenu masqué ; pas d'annotation humaine longue (décision de Baptiste) |
| Insights | Offres Plus et Enterprise seulement |
| Prix personnalisés pour nos modèles | Le coût réel d'OpenRouter est meilleur, et sans entretien (§3.3) |
| Échantillonnage des traces (`LANGSMITH_TRACING_SAMPLING_RATE`) | Perdrait des quiz réels ; le volume de la démo est faible (C-29) |

## 7. Plan d'intégration par étapes

Chaque étape fait l'objet de sa propre PR, avec `make lint typecheck test` au vert, et met à jour DESIGN (§14, et C-7 ou C-29 si besoin) et `docs/STATUS.md`. L'ordre compte : l'étape 2 doit précéder toute ouverture de la démo à des tiers.

### Étape 0 : réglages du workspace (Baptiste, 10 minutes, sans code)

Voir les décisions du §8. Claude peut les appliquer par le serveur MCP LangSmith après un accord écrit pour chacune.

### Étape 1 : coût et métadonnées utiles (une demi-journée)

- **Fichiers** :
  - `src/quiztonic/observability/tracing.py` : `config_hash` déplacé ici, `trace_metadata` complété, métadonnées propagées par `graph_config` ;
  - `src/quiztonic/service.py` : `run.set(usage_metadata={"total_cost": ...})` sur le run racine, métadonnées numériques de fin ;
  - `evals/runner.py` : réexporte `config_hash` ;
  - `DESIGN.md` §14 et C-7 : le coût est aussi envoyé à LangSmith.
- **Tests** :
  - `tests/unit/test_tracing.py` : le run racine porte `usage_metadata.total_cost` égal au coût du rapport, `config_hash` et les valeurs numériques ;
  - `tests/api/test_tracing.py` : toujours une seule racine par quiz ;
  - un test vérifie que `config_hash` donne la même empreinte qu'avant sur une configuration fixe.
- **Vérification réelle** : un quiz tracé (environ 0,01 €), puis lecture par le serveur MCP LangSmith : coût non nul, regroupement par `config_hash`. Ce même quiz tranche la question du coût par appel (§3.3).
- **Quota** : aucune trace de plus.

### Étape 2 : masquage du contenu, F-31 (une journée, avant d'ouvrir la démo)

- **Fichiers** :
  - `src/quiztonic/config.py` : `TracingSettings.content: Literal["masked", "full"] = "masked"` ;
  - `src/quiztonic/observability/masking.py` : nouveau module, fonctions `hide_inputs` et `hide_outputs` à liste de champs autorisés ;
  - `src/quiztonic/wiring.py` : le client LangSmith par défaut est remplacé une fois au démarrage ;
  - `start_demo.sh` : `full` pour les documents de Baptiste, réglable ;
  - `README.md` (où vont vos données), `docs/EXPLOITATION.md` §5, `.env.example`, DESIGN §14 ; PRD F-31 passe à livré.
- **Tests** :
  - un quiz scripté avec un document témoin : aucun run capturé (`capture_runs`) ne contient de phrase du document, en mode `masked` ; en mode `full`, le contenu y est ;
  - les codes de refus et les nombres restent lisibles.
- **Quota** : aucune trace de plus.

### Étape 3 : l'avis des testeurs (une journée)

- **Fichiers** :
  - `src/quiztonic/api/feedback.py` : nouveau, `POST /demo/feedback`, hors OpenAPI, clé client exigée, monté seulement avec la démo ;
  - `src/quiztonic/api/review.py` : recopie des chiffres d'une relecture ;
  - `src/quiztonic/observability/feedback.py` : un seul endroit qui appelle `create_feedback` avec `extend_trace_retention=False`, et ne fait rien quand le traçage est éteint ;
  - `src/quiztonic/api/static/demo.html` : pouces, étiquettes, texte de consentement ;
  - DESIGN §12.6 et §14.
- **Tests** :
  - route : validation, limite de taille, clé exigée, 404 hors démo ;
  - le retour part sur le bon `trace_id` (client en mémoire) ;
  - le journal ne contient ni texte ni commentaire ;
  - OpenAPI inchangé.
- **Quota** : aucune trace (un retour n'en est pas une).

### Étape 4 : les runs du banc dans LangSmith (une journée)

- **Fichiers** :
  - `src/quiztonic/cli/measure/publish.py` : nouveau, `quiztonic quality publish RUN... [--yes]`. Sans `--yes`, il montre ce qui partirait et le nombre de traces ; il refuse un run déjà envoyé (nom d'expérience existant) et ne lance jamais de modèle ;
  - `evals/bench/publish.py` : construction du corps de la requête à partir du JSON d'un run ;
  - `Makefile` : `make quality-publish RUN=...` ;
  - le skill `.claude/skills/benchmark` : quand publier (références et runs d'étape, pas chaque essai) ;
  - DESIGN §15.1 et C-29 : une expérience LangSmith revient, en miroir des rapports, jamais comme mesure.
- **Tests** :
  - le corps de la requête construit à partir d'un run enregistré : identifiants de ligne stables, scores, horaires dans la fenêtre ;
  - l'appel HTTP simulé avec `respx` ;
  - sans `--yes`, rien ne part ;
  - la commande exige `LANGSMITH_API_KEY` et le dit ;
  - une entrée dans `tests/unit/test_cli_tracing.py`.
- **Quota** : 3 à 33 traces longues par run envoyé ; environ 150 pour envoyer les références existantes.

### Étape 5, plus tard : tableau de bord et alertes (réglages, une heure)

Après l'étape 1 et ton accord : le tableau « QuizTonic démo » et les deux alertes du §3.4, créés par le serveur MCP LangSmith. Pas de code. Un lien public vers une expérience ou un tableau peut servir au portfolio.

### Ce que coûte tout le plan

- **Effort** : environ 4 jours de travail de Claude.
- **Appels de modèle** : environ 0,05 € (quelques quiz tracés pour vérifier).
- **Quota** : 300 à 500 traces par mois en régime normal.
- **LangSmith** : rien tant que l'on reste sous le palier gratuit ; au-delà, environ 2,15 € pour 1 000 traces (prix déduit, §2).

## 8. Décisions et réglages proposés à Baptiste

Rien n'a été changé dans le workspace. Chaque ligne attend ton accord.

| # | Proposition | Pourquoi | Coût |
|---|---|---|---|
| 1 | Limite mensuelle de traces : de 5 371 à 6 500, dès maintenant | Décembre est bloqué depuis le 2026-12-02 : plus aucun quiz n'est tracé, la démo ni les vérifications de l'étape 1 non plus | Au plus 1 129 traces de plus, environ 2,40 € ce mois-ci |
| 2 | Seuil d'alerte d'usage à 80 % de la limite | Ne plus découvrir le blocage après coup | Gratuit |
| 3 | Vérifier la région (`LANGSMITH_ENDPOINT` vide = US) ; si US, envisager une organisation en région UE pour la démo ouverte | Documents de tiers ; RGPD | Nouvelle clé, projets à recréer |
| 4 | Supprimer les quatre anciens datasets d'expérience (`quiztonic-mini-*`, `quiztonic-bench-v1-*`) | Ils datent des commandes retirées et prêteraient à confusion avec le miroir de l'étape 4 | Gratuit, irréversible |
| 5 | Garder la rétention par défaut (14 jours pour les traces de base) | Bon défaut pour des documents de tiers | Gratuit |
| 6 | Après l'étape 1 : alertes « taux d'erreur > 20 % » et « coût > 0,50 $ en 15 minutes » ; canal à choisir (Slack, webhook) | Voir une panne ou un abus de la démo | Gratuit |
| 7 | Séparer IndiJobHunter et QuizTonic (un autre workspace, ou des limites par projet s'il y en a) | Ils partagent la même limite mensuelle | À voir selon l'offre |

## 9. Sources

Documentation LangSmith (`https://docs.langchain.com` + chemin), lue le 2026-12-07 :

- **Observabilité** :
  - coût : `/langsmith/cost-tracking` ;
  - masquage et traçage conditionnel : `/langsmith/mask-inputs-outputs`, `/langsmith/conditional-tracing`, `/langsmith/redact-secrets`, `/langsmith/security-overview` ;
  - métadonnées et filtres : `/langsmith/add-metadata-tags`, `/langsmith/filter-traces` ;
  - tableaux de bord, alertes, Insights : `/langsmith/dashboards`, `/langsmith/alerts`, `/langsmith/insights` ;
  - régions : `/langsmith/regions-faq`.
- **Quota et facturation** : `/langsmith/usage-and-billing` (durées de rétention, limites mensuelles, rétention allongée automatiquement), `/langsmith/billing`.
- **Retours** : `/langsmith/attach-user-feedback`, `/langsmith/presigned-feedback-tokens`, `/langsmith/annotation-queues`.
- **Évaluation** :
  - datasets : `/langsmith/manage-datasets`, `/langsmith/manage-datasets-programmatically`, `/langsmith/evaluate-with-attachments` ;
  - expériences : `/langsmith/evaluate-llm-application`, `/langsmith/repetition`, `/langsmith/local`, `/langsmith/evaluate-existing-experiment` ;
  - juges et paires : `/langsmith/llm-as-judge-sdk`, `/langsmith/evaluate-pairwise` ;
  - comparaison : `/langsmith/compare-experiment-results`, `/langsmith/analyze-an-experiment` ;
  - envoi d'expériences faites ailleurs : `/langsmith/upload-existing-experiments` ;
  - plugin pytest et évaluateurs en ligne : `/langsmith/pytest`, `/langsmith/online-evaluations-llm-as-judge`, `/langsmith/evaluators`, `/langsmith/rules`.
- **Prompts** : `/langsmith/manage-prompts`, `/langsmith/manage-prompts-programmatically`, `/langsmith/prompt-commit`, `/langsmith/playground-model-providers`.

Code lu :

- `langsmith` 0.16.2 : `Client.create_feedback`, avec `extend_trace_retention=True` par défaut ; `RunTree.set(usage_metadata=...)` ; `evaluate` (`upload_runs`, `disable_evaluator_tracing`) ; pas d'enveloppe pour `upload-experiment` ;
- `langchain-openrouter` 0.3.0 : `ls_provider="openrouter"`, coût dans `response_metadata` seulement.

Workspace : lu par le serveur MCP LangSmith le 2026-12-07 (projets, limites d'usage, réglage de rétention, usage facturé de novembre et décembre, usage par jour et par projet, statistiques des runs du projet `quiztonic` par modèle, règles, alertes, datasets, tables de prix).
