# Glossaire

Les termes de QuizTonic, tels que le dépôt les emploie, expliqués simplement. Quand plusieurs noms désignent la même chose, ils sont donnés entre parenthèses. Chaque entrée renvoie à l'endroit où le terme est défini : une section de [DESIGN](../DESIGN.md) (§n, ou une décision de conception C-n) ou une exigence du [PRD](../PRD.md) (F-n, N-n, décision D-n).

Deux petits glossaires plus anciens existent aussi : [PRD §14.1](../PRD.md) et [BENCHMARK.md §12](BENCHMARK.md). Pour faire tourner le service, voir le [guide d'exploitation](EXPLOITATION.md).

## B

- **Banc lecture** : mesure comment QuizTonic lit les fichiers, c'est-à-dire le texte qu'il en tire, sans modèle, sans réseau et gratuitement. Il couvre un corpus de fichiers de tous formats (`make reading-fetch`, `make reading-check`) et le texte des fichiers du banc qualité (`make reading-bench-check`). Anciens noms : `make corpus`, `make corpus-check`, `make bench-check`.
  *Où : DESIGN §15.2, C-37.*
- **Banc qualité** (benchmark, `bench-v1`) : jeu figé de 33 documents (`evals/datasets/bench-v1/`) sur lequel QuizTonic génère des quiz pour en mesurer la qualité. Toute décision sur un prompt, un modèle ou un réglage s'appuie sur lui. Les runs sont payants ; vérifier, estimer et comparer sont gratuits. Le dossier garde le nom `bench-v1`.
  *Où : DESIGN §15.1, C-25, C-37 ; PRD N-1, F-38 ; [BENCHMARK.md](BENCHMARK.md).*

## C

- **Cache des réponses** : fichier local (`.cache/quiztonic/llm.sqlite`, dans le dépôt principal) qui garde les réponses des appels de modèle déjà payés par les mesures, pour les rejouer à l'identique, avec leur coût et leur durée d'origine. L'API ne s'en sert jamais. `--no-cache` le contourne.
  *Où : DESIGN §11.1, §15, C-30 ; [EXPLOITATION.md §8](EXPLOITATION.md).*
- **Cache des consignes** (cache du prompt, `QUIZTONIC_GENERATION__PROMPT_CACHE`) : à ne pas confondre avec le cache des réponses. Les consignes de rédaction, identiques pour toutes les questions d'un document, sont marquées pour que le fournisseur les garde en mémoire ; Anthropic les facture alors dix fois moins cher à partir de la deuxième question. Actif par défaut, dans l'API comme dans les mesures : environ 15 % de moins sur le coût par question.
  *Où : DESIGN §8.1, C-38 ; [COST_LEVERS.md](research/COST_LEVERS.md).*
- **Catalogue des modèles** : la liste publique des modèles d'OpenRouter, avec leurs capacités et leurs prix. Au démarrage, QuizTonic y vérifie chaque modèle configuré : qu'il existe, qu'il rend une réponse structurée, que le modèle d'OCR lit les images, que l'effort de raisonnement demandé existe. Tant que ce contrôle échoue, `/v1/ready` répond 503.
  *Où : DESIGN §10.3 ; PRD F-25.*
- **CER** (taux d'erreur par caractère) : part des caractères qu'une transcription OCR a de faux, par rapport à une transcription faite à la main. Cible de la v1 : 3 % au plus sur des pages imprimées lisibles ; le modèle d'OCR par défaut est mesuré à 0,6 %.
  *Où : PRD §10.1, §10.3, §14.1, N-2 ; DESIGN §15 (`ocr-check`), C-36.*
- **Clé client** (clé API) : le secret qu'un intégrateur envoie dans l'en-tête `Authorization: Bearer …`. QuizTonic n'en garde que l'empreinte SHA-256 (`QUIZTONIC_API_KEY_HASHES`), qui ne permet pas de la retrouver. On la crée avec `uv run quiztonic hash-key`. Les journaux n'en montrent que les 8 premiers caractères de l'empreinte, l'identifiant de clé.
  *Où : DESIGN §12.5 ; PRD F-22, D6.*
- **Clé de réponse** (clé, `correct_indices`) : la liste des numéros des bonnes options d'une question, un seul pour une question `single`, au moins deux pour une question `multiple`. On parle de **clé exacte** quand les options vraies d'après le document sont exactement celles de la clé.
  *Où : PRD §10.1, §14.1, F-13 ; DESIGN §9.3.*
- **Contexte d'exécution** (`GenerationContext`) : ce que le graphe de génération reçoit à côté de son état : le document, l'index des passages, les options, les modèles, le budget de tentatives, l'échéance, le collecteur des questions acceptées et les réglages. Ces objets ne peuvent pas être enregistrés comme des données, d'où leur place à part.
  *Où : DESIGN §7.2.*
- **Contrôle à l'aveugle** (solveur à l'aveugle, tâche `blind`, règle (b)) : quand le vérifieur confirme la clé mais ne peut pas trancher sur une mauvaise option, un troisième modèle, d'une troisième famille, relit la question et ses passages sans connaître la bonne réponse. S'il trouve une option hors de la clé défendable, la tentative est rejetée (motif `blind_defensible`) et la question régénérée.
  *Où : DESIGN §9.3, C-26 ; PRD F-13, D7.*
- **Couche texte** (`text_layer`) : le texte qu'un PDF contient sous forme de caractères, lisible sans OCR. Un scan n'en a pas ; d'autres PDF dessinent leur texte en formes, ou ont une couche abîmée. Ces pages passent par l'OCR. Chaque citation dit d'où vient son texte : `text_layer` ou `ocr`.
  *Où : DESIGN §4.1, §4.2 ; PRD F-2, F-35.*
- **Coût produit** : ce qu'une mesure aurait coûté sans le cache des réponses, donc ce que paierait le produit : les appels rejoués comptent à leur coût enregistré. Les rapports du banc qualité le donnent à côté de la dépense réelle.
  *Où : DESIGN §11.1, §15, C-30.*
- **Couverture@N** : le document, ou la partie ciblée, est découpé en N parts égales, N étant le nombre de questions livrées. La couverture est la part de ces parts où tombe au moins une citation. Cible de la v1 : 80 % au moins.
  *Où : PRD §10.1, §10.3, F-8 ; DESIGN §9.5.*

## D

- **Dépense réelle** : ce qu'un run a vraiment payé à OpenRouter, sans les appels rejoués par le cache. Le plafond `--budget-usd` d'un run porte sur elle.
  *Où : DESIGN §15, C-30.*
- **Distracteur** : une mauvaise option proposée. Le prompt de génération demande des « réponses rivales » : fausses d'après le document, mais crédibles pour qui ne l'a pas lu.
  *Où : DESIGN §8.1, C-31 ; PRD §10.1 (plausibilité des distracteurs).*

## E

- **Échéance** (deadline) : la durée maximale d'une requête, 120 s par défaut (`QUIZTONIC_GENERATION__DEADLINE_S`), comptée dès sa réception, lecture du document et OCR compris. Quand elle est atteinte, le service livre les questions déjà validées (quiz partiel, motif `deadline_exceeded`). Elle s'applique à trois niveaux : plus de nouvelle tentative quand le temps manque, un délai par étape, et un filet qui coupe tout 5 s après l'échéance.
  *Où : DESIGN §7.3, §7.4 ; PRD F-16, N-8.*
- **Empreinte de configuration** (`config_hash`, hash de configuration) : 8 caractères calculés à partir des modèles (sauf celui de l'OCR) et des versions des prompts et de la rubrique de difficulté, plus les réglages de raisonnement quand l'un d'eux est défini. Elle figure dans le nom des runs (`2026-12-04_dev_243cce92_nojudge`) et dans la colonne « Config » de l'historique : deux runs de même empreinte ont la même configuration.
  *Où : DESIGN §15 ; `evals/runner.py`.*

## F

- **Famille de modèles** : le fournisseur d'un modèle, lu avant le `/` de son identifiant (`anthropic` pour `anthropic/claude-haiku-5.5`). Le vérifieur doit être d'une autre famille que le générateur, et le contrôle à l'aveugle d'une famille différente des deux : deux modèles d'une même famille risquent de partager les mêmes angles morts. Sinon la configuration est refusée, sauf dérogation `QUIZTONIC_ALLOW_SAME_FAMILY=true`.
  *Où : PRD D7, F-25 ; DESIGN §10.3.*
- **Génération groupée** (`QUIZTONIC_GENERATION__BATCH_SIZE`) : option, désactivée par défaut, qui fait écrire les premières questions par groupes de slots voisins, en un appel par groupe. Chaque question garde ses pré-contrôles et sa vérification ; les régénérations et les remplacements restent une question par appel.
  *Où : DESIGN §8.1, C-38 ; [COST_LEVERS.md](research/COST_LEVERS.md).*
- **Fan-out et `Send`** (LangGraph) : lancer plusieurs copies d'une même étape en parallèle. Le graphe envoie un `Send("solve_slot", …)` par slot : chaque question est générée et vérifiée de son côté, et l'étape suivante (`replan`) attend qu'elles aient toutes fini.
  *Où : DESIGN §7.1.*

## I

- **Intervalle de Wilson** : fourchette qui encadre la vraie valeur d'un pourcentage mesuré sur un échantillon. Il est plus fiable que la formule habituelle (« plus ou moins 1,96 écart type ») quand l'échantillon est petit ou que le taux est proche de 0 ou de 100 %. Les rapports du banc qualité et le calibrage du juge l'utilisent.
  *Où : DESIGN §15.1, C-28 ; [BENCHMARK_STRATEGY.md](research/BENCHMARK_STRATEGY.md).*

## J

- **Juge** (juge d'évaluation) : modèle (`google/gemini-4-hydrogen` par défaut) qui note les questions livrées, pour les mesures seulement : l'API ne l'appelle jamais. Il ne tourne qu'avec `--judge`, car il coûte environ 0,02 € par question (0,024 $). Il est calibré pour la clé exacte et la fidélité des citations ; ses autres notes restent indicatives.
  *Où : PRD §14.1, N-3, D7 ; DESIGN §15, C-28, C-30.*

## K

- **Kappa** (kappa de Cohen) : mesure de l'accord entre deux annotateurs, qui retire la part d'accord due au hasard. Il s'effondre quand une catégorie est rare, comme les questions défectueuses, d'où l'AC1 de Gwet, plus stable, publié à côté. Claude et Mistral ont un kappa de 0,19 sur les questions défectueuses de la référence.
  *Où : DESIGN §15.1 (composants) ; [BENCHMARK_STRATEGY.md](research/BENCHMARK_STRATEGY.md) §6.2.*

## L

- **Livraison partielle** : réponse qui contient moins de questions que demandé, parce que le budget de tentatives, l'échéance ou le crédit OpenRouter sont épuisés. Le motif est dans `report.partial_reason` : `budget_exhausted`, `deadline_exceeded` ou `credit_limit_reached`.
  *Où : PRD §14.1, F-16 ; DESIGN §9.5.*

## N

- **Niveau** (tier : `smoke`, `dev`, `test`, `full`) : la taille d'un run du banc qualité. `smoke` : 3 documents, pour vérifier qu'un changement ne casse rien ; `dev` : les 16 documents du jeu d'entraînement ; `test` : les 17 du jeu d'examen, aux grandes étapes seulement, avec une raison écrite ; `full` : les 33. Attention, « niveau » désigne aussi la difficulté d'une question (`easy`, `medium`, `hard`) et la contamination d'un document (C0 à C3).
  *Où : DESIGN §15.1 ; [`evals/datasets/bench-v1/README.md`](../evals/datasets/bench-v1/README.md) §4.*

## O

- **OCR** : lecture du texte d'une image par un modèle de vision (`google/gemini-3.1-flash-lite` par défaut). QuizTonic s'en sert pour les pages PDF sans texte exploitable : page par page, en parallèle, 30 pages au plus par requête. `QUIZTONIC_OCR__ENABLED=false` le coupe.
  *Où : PRD F-35, D13 ; DESIGN §4.2, C-24, C-36.*
- **Option indéterminable** (`not_determinable`) : option que le vérifieur ne peut ni confirmer ni écarter avec le document. Une mauvaise option indéterminable ne fait plus rejeter la question à elle seule : la question passe au contrôle à l'aveugle. Une bonne réponse indéterminable, elle, fait échouer la clé.
  *Où : DESIGN §9.2, §9.3, C-26.*

## P

- **Passage** : morceau du document, d'environ 1 200 caractères avec 150 caractères de chevauchement, localisé : page, positions de début et de fin, section, origine (`text_layer` ou `ocr`). Il ne déborde jamais d'une section, ni d'une page lue par OCR sur une page à couche texte. Les citations désignent des passages.
  *Où : PRD §14.1, F-3 ; DESIGN §4.4.*
- **Pré-contrôles** : vérifications faites par du code, gratuites, avant d'appeler le vérifieur : 4 options distinctes, clé valide, énoncé qui ne demande pas l'option fausse, citations retrouvées mot pour mot et dans la partie ciblée, chaque bonne réponse citée, bonne langue. Le premier échec rejette la tentative avec un motif.
  *Où : DESIGN §9.1, C-27 ; PRD F-9.*
- **Problème RFC 9457** (Problem Details) : format standard des réponses d'erreur de l'API (`application/problem+json`) : `type`, `title`, `status`, `detail`, `instance` (l'identifiant de la requête) et un `code` stable, par exemple `credit_limit_reached`.
  *Où : DESIGN §12.4 ; PRD F-19.*

## R

- **Rapport de génération** (`report`) : partie de chaque réponse qui dit comment le quiz a été fait : questions demandées et livrées, rejets par motif, régénérations, remplacements, couverture, coût par tâche, durée, modèles, avertissements, pages lues par OCR, `request_id` et `trace_id`.
  *Où : PRD F-17 ; DESIGN §12.3.*
- **Régénération** : nouvelle tentative pour la même question après un rejet, avec le motif du rejet transmis au générateur. Deux au plus par question par défaut (`QUIZTONIC_GENERATION__MAX_REGENERATIONS`) ; ensuite, la question est remplacée.
  *Où : PRD F-14 ; DESIGN §7.1, §8.1.*
- **Rejet au premier passage** (rejet au premier essai, refus au premier essai, rejets à la première vérification ; champs `first_pass_rejections` et `first_pass_rejection_rate` ; colonne « Rejet 1er essai » de l'historique) : part des questions dont la première tentative échoue. Le rapport compte les slots de départ, hors remplacements, dont la première tentative est rejetée, pré-contrôles compris ; le PRD parle de rejet par le vérifieur. C'est un indicateur sans cible : proche de 0 %, il suggérerait un vérifieur trop laxiste. Un run varie d'environ 10 points, d'où des séries de 3 runs.
  *Où : PRD §10.1, F-17 ; DESIGN §9.5, C-19.*
- **Run** : une exécution du banc qualité sur un niveau, avec une configuration donnée. Il écrit un rapport (JSON et Markdown) dans `evals/results/bench-v1/runs/` et une ligne dans `HISTORY.md`, avec de quoi le reproduire : version du banc, texte lu, commit, modèles, prompts. `--repeat N` en lance N à la suite.
  *Où : DESIGN §15.1.*
- **Run de référence** (« Réf. ») : run marqué comme point de comparaison (`quiztonic quality reference <run>`, colonne « Réf. » de `HISTORY.md`). Un changement se compare à une référence du même banc (même dossier `bench-v<N>`) et de même niveau ; on ne relance jamais une référence qui existe déjà pour le même code. L'état des références valides est dans [STATUS.md](STATUS.md).
  *Où : DESIGN §15.1 ; `CLAUDE.md`.*

## S

- **Section** : partie du document délimitée par un titre Markdown (`#` à `######`). Un texte brut ou un PDF forme une seule section. Elle sert au ciblage (`focus.sections`), et un passage n'en déborde jamais.
  *Où : DESIGN §4.4 ; PRD F-3, F-11, Q-8.*
- **Sensibilité et spécificité** : pour le vérifieur ou le juge, la part des questions défectueuses qu'il arrête (sensibilité, cible 0,80) et la part des bonnes questions qu'il laisse passer (spécificité, cible 0,90), mesurées contre la référence d'annotation. Les rapports les notent aussi TPR et TNR.
  *Où : PRD §10.1, §10.3, N-3.*
- **Slot** (créneau) : une question à produire dans le plan, avec sa zone, sa difficulté et son type. « Slot » et « créneau » désignent la même chose. Un slot enchaîne génération, pré-contrôles, vérification et régénérations ; s'il échoue pour de bon, un slot de remplacement prend sa place.
  *Où : DESIGN §6, §7.1, §7.2, §9.5.*
- **SSRF** (*server-side request forgery*, requête interne forcée) : une adresse donnée par un client qui fait lire au serveur une machine de son propre réseau (service de métadonnées du cloud, base de données, page d'administration). QuizTonic ne lit une page web qu'après avoir vérifié que son adresse, et chaque redirection, mène au web public, et se connecte à l'adresse même qu'il a vérifiée ; un pare-feu de sortie s'y ajoutera avant l'ouverture publique.
  *Où : DESIGN §4.8, C-42 ; PRD F-6, N-14.*
- **Split** (jeu `dev`, jeu `test`) : le partage des documents du banc qualité en deux jeux. `dev`, le jeu d'entraînement (16 documents), sert aux réglages autant qu'on veut. `test`, le jeu d'examen (17 documents), ne se lit qu'aux grandes étapes, 3 fois au plus par version du banc, avec une raison écrite : sinon on finirait par régler QuizTonic pour lui.
  *Où : DESIGN §15.1, C-25 ; PRD N-1.*

## T

- **Texte lu** (`pins.ingestion`) : empreinte du texte que QuizTonic a tiré de chaque document d'un run, avec le modèle d'OCR quand des pages ont été lues par vision. Deux runs qui n'ont pas lu le même texte ne se comparent pas : `quality compare` refuse quand les deux runs ont cette empreinte et qu'elle diffère. Les runs enregistrés avant elle ne l'ont pas : face à eux, il avertit seulement.
  *Où : DESIGN §15.1, C-34.*
- **ToUnicode** : table d'une police PDF qui donne le caractère de chaque glyphe dessiné. Sans elle, le texte extrait perd des caractères, par exemple les accents, sans prévenir. QuizTonic repère ces pages (« couche texte abîmée ») et les fait lire par OCR.
  *Où : DESIGN §4.2, §21.*
- **Trace** (LangSmith) : l'enregistrement d'un quiz dans LangSmith, avec chaque étape et chaque appel de modèle, son coût et sa durée. Une trace par quiz quand `LANGSMITH_TRACING=true` ; son identifiant, le `trace_id`, est renvoyé dans l'en-tête `X-Trace-ID`.
  *Où : PRD N-17, N-18 ; DESIGN §14, C-29.*

## V

- **Vague de remplacement** : quand des slots ont échoué pour de bon, l'étape `replan` lance d'un coup une série de slots de remplacement, de même difficulté et de même type, dans les zones les moins couvertes, hors des zones déjà en échec. Une vague ne part qu'une fois la précédente finie, et jamais après l'échéance.
  *Où : PRD F-15 ; DESIGN §6, §7.1, C-8.*
- **Vérifieur** : modèle (`openai/gpt-oss-120b` par défaut), d'une autre famille que le générateur, qui relit chaque question candidate. Il rend un verdict par option (vraie, fausse, indéterminable) et par critère (fidélité, distracteurs plausibles, difficulté, énoncé compréhensible seul). C'est le code qui en déduit si la question est acceptée, jamais le modèle.
  *Où : PRD F-13, §14.1, D7 ; DESIGN §9.2, §9.3, C-10.*

## Z

- **Zone** : une des N parts contiguës, de même taille en caractères, de la partie du document visée, N étant le nombre de questions demandées. Chaque slot reçoit une zone : c'est ce qui garantit que les questions couvrent tout le document. À ne pas confondre avec la « zone ciblée » (`focus`), la partie du document que l'intégrateur a choisie.
  *Où : DESIGN §6, C-5 ; PRD F-8, Q-10.*
