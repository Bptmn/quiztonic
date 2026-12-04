# QuizTonic — Document de conception

| | |
|---|---|
| **Version** | 0.next (historique des versions en fin de document ; état du projet : [docs/STATUS.md](docs/STATUS.md)) |
| **Date** | 2026-12-04 |
| **Référence** | [PRD.md](PRD.md) v0.26 |
| **Portée** | Architecture du MVP (exigences P0), avec les points d'ancrage des itérations P1 |
| **Statut** | Document vivant, révisé avec le PRD |

> Le PRD dit **quoi** et **pourquoi** ; ce document dit **comment**. En cas de contradiction, le PRD fait foi et ce document est corrigé. Les identifiants F-x, N-x, D-x renvoient au PRD.
>
> Les décisions propres à la conception sont numérotées **C-x** et regroupées en §22.

---

## 1. Principes d'architecture

1. **Un cœur indépendant du transport (F-12).** Toute la logique vit dans une bibliothèque Python (`quiztonic.service`). L'API REST, la CLI d'évaluation et le futur serveur MCP n'en sont que des adaptateurs.
2. **Le déterministe d'abord, le LLM ensuite.** Tout ce qui se vérifie par du code est vérifié par du code avant tout appel de modèle : schéma, citations littérales, ciblage, langue, doublons, plan de couverture. C'est moins cher, plus rapide et reproductible.
3. **Le LLM juge des faits atomiques, le code agrège.** Le vérifieur rend un verdict par option et par critère ; c'est le code qui en déduit « clé exacte » et « question acceptée ». On ne demande jamais à un modèle de conclure lui-même s'il a raison.
4. **Borné par construction.** Plafonds d'entrée, budget de tentatives, échéance, concurrence et timeouts sont des objets explicites, testés, et non des conventions.
5. **Tout est mesuré.** Chaque appel de modèle a une tâche, un coût réel, une latence et une place dans la trace. Les métriques d'évaluation se calculent sur les mêmes structures que le rapport renvoyé à l'intégrateur.

---

## 2. Vue d'ensemble

```mermaid
flowchart LR
    subgraph Adaptateurs
        API[API REST FastAPI]
        CLI[CLI : hash-key ; commandes de mesure dans un checkout]
        MCP[Serveur MCP - après v1]
    end
    subgraph Coeur["Cœur : quiztonic"]
        SVC[QuizService]
        ING[Ingestion]
        IDX[Index en mémoire]
        GRAPH[Graphe LangGraph : planifier, générer, vérifier, remplacer]
        REP[Assemblage quiz et rapport]
    end
    subgraph Externes
        OR[OpenRouter : modèles et embeddings]
        LS[LangSmith : traces]
    end
    API --> SVC
    CLI --> SVC
    MCP -.-> SVC
    SVC --> ING --> IDX --> GRAPH --> REP
    GRAPH --> OR
    IDX --> OR
    SVC -.traces.-> LS
```

### 2.1 Arborescence du dépôt

```text
quiztonic/
├── PRD.md, DESIGN.md, README.md, LICENSE (MIT)
├── pyproject.toml, uv.lock
├── Dockerfile, compose.yaml, .env.example, .dockerignore
├── Makefile                      # install, lint, typecheck, test, run, demo, quality-*, reading-*
├── .pre-commit-config.yaml       # ruff, gitleaks
├── .github/workflows/ci.yml
├── src/quiztonic/
│   ├── config.py                 # Settings (pydantic-settings)
│   ├── service.py                # QuizService : point d'entrée public du cœur
│   ├── wiring.py                 # câblage réel partagé par l'API (lifespan) et les commandes de mesure
│   ├── smoke.py                  # diagnostic réel des modèles : python -m quiztonic.smoke
│   ├── png.py                    # PNG en niveaux de gris (numpy et zlib) pour l'OCR
│   ├── domain/                   # modèles Pydantic purs, sans dépendance externe
│   │   ├── base.py               # FrozenModel, base des valeurs immuables
│   │   ├── sources.py            # TextSource, FileSource, UrlSource : ce que le client envoie
│   │   ├── api_keys.py           # clés client : génération, empreinte, vérification
│   │   ├── document.py           # Document, Page, Section, Passage
│   │   ├── options.py            # QuizOptions, distributions, focus
│   │   ├── quiz.py               # Question, Citation, Quiz
│   │   ├── report.py             # GenerationReport, CostBreakdown
│   │   └── errors.py             # exceptions métier avec code machine stable
│   ├── ingestion/
│   │   ├── sources.py            # ingest() : source → Document ; ingest_page() : page web → Document
│   │   ├── detect.py             # format d'un upload lu dans son contenu (§4.7)
│   │   ├── ooxml.py              # archives DOCX et PPTX : format, contrôles avant parseur (§4.7)
│   │   ├── word.py               # DOCX lu en Markdown avec python-docx (F-39)
│   │   ├── powerpoint.py         # PPTX lu slide par slide avec python-pptx (F-39)
│   │   ├── image.py              # images en page PNG pour l'OCR, avec Pillow (F-39, F-36)
│   │   ├── web.py                # page web lue par son adresse, derrière les contrôles anti-SSRF (F-6, §4.8)
│   │   ├── html.py               # texte principal d'une page web ou d'un HTML collé, en Markdown (F-6)
│   │   ├── pdf.py                # extraction pypdfium2, page par page ; pages à lire par OCR
│   │   ├── render.py             # image d'une page PDF pour l'OCR (§4.2)
│   │   ├── layout.py, lines.py   # structure des lignes d'une page PDF et du texte brut (§4.3)
│   │   ├── normalize.py          # normalisation du texte
│   │   ├── segment.py            # sections, passages, offsets
│   │   └── language.py           # détection FR/EN
│   ├── retrieval/
│   │   ├── embeddings.py         # OpenRouterEmbeddings (interface LangChain Embeddings)
│   │   └── index.py              # PassageIndex : matrice numpy et similarité cosinus
│   ├── llm/
│   │   ├── port.py               # protocole StructuredModel
│   │   ├── openrouter.py         # implémentation ChatOpenRouter, classification des erreurs
│   │   ├── upstream.py           # règle des statuts OpenRouter partagée (402/403 : limite de crédit)
│   │   ├── costs.py              # CostTracker (callback LangChain)
│   │   ├── cache.py              # cache des réponses des commandes de mesure (C-30), jamais l'API
│   │   ├── catalog.py            # validation des modèles au démarrage, CatalogMonitor (/v1/ready)
│   │   ├── ocr.py                # OCR des images de pages par un modèle de vision (F-35)
│   │   ├── prompts.py            # chargement et version des gabarits
│   │   └── prompts/              # gabarits versionnés (.md)
│   ├── generation/
│   │   ├── planner.py            # zones et slots (déterministe)
│   │   ├── schemas.py            # schémas de sortie des modèles
│   │   ├── generator.py          # nœud de génération
│   │   ├── checks.py             # pré-contrôles déterministes
│   │   ├── verifier.py           # nœud de vérification et agrégation
│   │   ├── blind.py              # contrôle à l'aveugle des options indéterminées (§9.3)
│   │   ├── nodes.py              # étapes et routeurs du sous-graphe de slot
│   │   ├── runtime.py            # contexte d'exécution : budget, échéance, collecteur
│   │   ├── graph.py              # graphe parent et sous-graphe de slot
│   │   └── assemble.py           # quiz et rapport finaux
│   ├── api/
│   │   ├── app.py                # fabrique FastAPI, lifespan
│   │   ├── deps.py               # dépendances FastAPI (réglages, service, catalogue)
│   │   ├── demo.py               # page de test GET /demo
│   │   ├── limits.py             # BodyLimitMiddleware (plafond de corps de requête)
│   │   ├── routes.py             # /v1/quizzes, /v1/quizzes/from-file, health, ready
│   │   ├── schemas.py            # DTO d'API des requêtes ; la réponse réutilise QuizResult du domaine
│   │   ├── auth.py               # dépendance FastAPI : clé client exigée
│   │   ├── problems.py           # erreurs RFC 9457
│   │   └── middleware.py         # request_id, logs d'accès, réponse 500
│   ├── observability/
│   │   ├── logging.py            # structlog JSON (lisible dans un terminal)
│   │   └── tracing.py            # métadonnées LangSmith, run_id
│   └── cli/
│       ├── __init__.py           # Typer : hash-key ; ajoute les commandes de mesure dans un checkout
│       ├── tracing.py            # traçage LangSmith des commandes : coupé par défaut, --langsmith
│       └── measure/              # commandes de mesure, hors de l'image Docker (C-25, C-37)
│           ├── quality.py, reading.py   # banc qualité (quiztonic quality), banc lecture (reading)
│           ├── replays.py, ocr.py       # rejeux des questions enregistrées, ocr-check
│           ├── baseline.py, judge.py, annotate.py, belebele.py   # outillage du banc qualité
│           └── costs.py          # dépense des mesures : --judge, cache des réponses (C-30)
├── evals/
│   ├── datasets/bench-v1/        # banc qualité figé (C-25) ; corpus/ : banc lecture (C-37)
│   ├── bench/                    # outillage du banc qualité
│   ├── judge.py, metrics.py, runner.py   # runner : évaluateur par document
│   └── results/                  # rapports versionnés
└── tests/
    ├── unit/, graph/, api/
    └── fixtures/                 # petits PDF et textes libres de droits
```

Règle de dépendance : `domain` ne dépend de rien ; `ingestion`, `retrieval`, `llm` dépendent de `domain` ; `generation` dépend des trois ; `service` orchestre ; `api` ne dépend que de `service`, `domain` et `wiring`, la racine de composition qui construit les vraies dépendances. Tout le monde peut utiliser `config`, `observability.logging` et `png`. Trois précisions :

- `retrieval` peut utiliser `llm` : l'adaptateur d'embeddings est un appel de modèle, il partage le suivi des coûts, le cache des réponses et la classification des erreurs ;
- `observability.tracing` se place au niveau de `service` : les métadonnées d'une trace nomment les versions des consignes et les coûts ;
- `smoke` (diagnostic) rend les vraies consignes : il se place au-dessus de `generation` ;
- la ligne de commande du produit (`cli`) n'a que `hash-key`. Les commandes de mesure (`cli.measure` : bancs, rejeux, contrôles) mesurent les paquets internes et peuvent donc les utiliser (`generation`, `ingestion`, `llm`, `wiring`), mais rien du produit ne les importe. Elles exécutent le code du dossier `evals/`, que le paquet installé n'embarque pas : `cli` ne les ajoute que si le checkout d'où le paquet est installé (installation éditable, `uv sync`) contient `evals/`, jamais depuis le dossier courant. L'image Docker n'a donc que `hash-key`.

La règle est vérifiée en CI par `tests/unit/test_layers.py`, qui lit les imports avec `ast`, sans dépendance, et `tests/unit/test_cli_package.py` vérifie qu'une copie du paquet sans `evals/` n'a que `hash-key`.

---

## 3. Déroulé d'une requête

```mermaid
sequenceDiagram
    participant C as Intégrateur
    participant A as API
    participant S as QuizService
    participant I as Ingestion
    participant X as Index
    participant G as Graphe
    participant O as OpenRouter
    C->>A: POST /v1/quizzes/from-file (fichier + options)
    A->>A: auth, validation, request_id, trace_id
    A->>S: generate(source, options, deadline)
    S->>I: extraction (thread) : texte des pages, images des pages à lire
    opt pages sans texte exploitable (F-35)
        S->>O: OCR page par page (modèle « ocr », en parallèle, budget propre)
    end
    S->>I: Document (texte, pages, passages)
    S->>X: build (embeddings des passages)
    X->>O: POST /embeddings (par lots)
    S->>G: ainvoke(state, context, run_id=trace_id)
    G->>G: plan (zones et slots)
    par un slot par question
        G->>O: générer (modèle « generation »)
        G->>G: pré-contrôles
        G->>O: vérifier (modèle « verification »)
    end
    G->>G: replan (remplacements) ou finalize
    S-->>A: QuizResult (quiz + rapport)
    A-->>C: 200 JSON
```

L'échéance part de la réception de la requête : l'ingestion (OCR compris) et l'indexation consomment le même budget de temps que la génération.

---

## 4. Ingestion

### 4.1 Sources

Une source est un type somme : `TextSource | FileSource`. Le `FileSource` (octets et nom de fichier, v0.31, F-40) remplace le `PdfSource` du MVP : son format est lu dans son contenu (§4.7, `ingestion/detect.py`) puis confié à l'adaptateur du format ; un fichier Markdown ou texte devient le même `TextSource` que le texte envoyé en JSON. `UrlSource` (une adresse web, v0.35, F-6) s'y ajoute : le service lit la page (§4.8), puis `ingest_page` en fait un `Document`. `source_type` gagne `docx` et `pptx` (v0.33, F-39), `image` (v0.34, F-36), puis `html` (v0.35, F-6 : page web, ou HTML collé dans le champ texte). L'ingestion produit un `Document` immuable :

- `text` : le texte normalisé complet, unique référence pour toutes les positions (offsets) ;
- `pages` : liste de `(numéro, start, end, origin)` où `origin ∈ {text_layer, ocr}`. En P1, une « page » est l'unité de localisation du format : page d'un PDF, slide d'une présentation, image ; `text_layer` désigne aussi la structure native d'un DOCX ou d'un PPTX ;
- `sections` : liste de `(titre, niveau, start, end)` ;
- `passages` : liste de `Passage(id, start, end, page_start, page_end, section_id, origin)` ;
- `language`, `fingerprint` (SHA-256 du contenu source), `stats` (pages, caractères, pages ignorées, pages à la couche texte abîmée, pages lues par OCR et pages dont l'OCR a échoué) ;
- `url` (v0.35) : pour une page web, son adresse finale après redirections, sans fragment, que chaque citation reprend ; `null` sinon.

Le parsing est synchrone et CPU : il s'exécute dans un thread (`anyio.to_thread.run_sync`) pour ne pas bloquer la boucle asyncio.

### 4.2 PDF (F-2)

Bibliothèque : **pypdfium2** (BSD-3 / Apache-2.0, bindings de PDFium) *(C-1)*. Elle est rapide, sans dépendance système, extrait le texte page par page et **rend les pages en image**, ce dont l'OCR aura besoin en P1. PyMuPDF est exclu (AGPL), pdfplumber/pdfminer sont nettement plus lents.

- Extraction page par page (`get_text_bounded`), chaque page remise à l'endroit avant (`set_rotation(0)`) : sur une page qui porte `/Rotate`, PDFium rend sinon les lignes en commençant par la dernière.
- Une page de moins de 50 caractères non blancs *(choix par défaut)* n'est ignorée que si son contenu est ailleurs que dans la couche texte ; sans dessin, elle est gardée (titre de slide, page de section). La cause est notée par page, d'après les objets de la page : `vector_text` (au moins 100 tracés de la taille d'un glyphe, 24 pt au plus, et plus de tracés que de caractères : texte dessiné en contours, typique d'une impression en PDF), `image` (images sur au moins 50 % de la page), `figure` (images sur au moins 10 %, ou au moins 30 tracés), `no_text` (aucun caractère). Seuils tirés de l'étude des formats ([docs/research/FORMATS.md](docs/research/FORMATS.md), §4).
- Couche texte abîmée : une page gardée dont au moins 1 % des caractères visibles sont des caractères de contrôle, `U+FFFD` ou des marques `(cid:N)` (glyphes sans valeur Unicode, par exemple une police sans table ToUnicode ; une marque compte pour un glyphe) est notée dans `stats.damaged_pages`, compté **avant** la normalisation qui supprime ces caractères ; avertissement `text_layer_damaged`. La page reste utilisée.
- Aucune page lue, ou texte lu sous `MIN_CHARS` alors qu'au moins une page manque pour une autre cause que `no_text` (ou parce que son OCR a échoué) → `pdf_no_text_layer` (422), dont le message nomme les pages par cause, ce que l'OCR a lu, trouvé vide ou manqué, et dit quoi envoyer à la place (un PDF exporté avec sa couche texte, ou le texte en JSON). La même 422 arrive quand l'OCR a perdu (échec, sans couche texte à garder) plus de la moitié des pages qui portent du texte *(choix par défaut, `MAX_LOST_PAGE_SHARE`, v0.27)* : un quiz fait du reste manquerait l'essentiel du document ; le message nomme les pages perdues et celles qui restent. Sans OCR (`QUIZTONIC_OCR__ENABLED=false`), il parle de « couche texte exploitable », avec OCR de « texte lisible ». Si seules des pages `no_text` manquent, ou des pages que l'OCR a lues et trouvées vides, le texte est simplement trop court : `document_too_short`. Pages ignorées d'un PDF mixte → avertissement `pages_skipped`, numéros dans `report.skipped_pages`.
- **OCR des pages sans texte exploitable (F-35, v0.27, C-36)**. L'extraction (`extract_pdf_pages(…, ocr_side_px=…)`) choisit les pages à lire par vision (`select_ocr_pages`), puis ne rend qu'elles :
  - *pages sans texte* (`missing_text`) : pages ignorées pour `vector_text`, `image` ou `figure`, et pages `no_text` sur lesquelles quelque chose est dessiné ; une page blanche (ni tracé, ni image) n'est jamais envoyée ;
  - *pages au texte peu fiable* (`unreliable_text`) : couche texte abîmée (ci-dessus), ou couche OCR invisible de mauvaise qualité : texte invisible (mode de rendu 3) sur une page couverte d'images à au moins 50 %, dont moins de 60 % des mots sont plausibles (voyelle, longueur) ou au moins 3 % des tokens mêlent lettres et chiffres (`n0yau`, `ce11ule`), ou qui n'est que du bruit (au moins 30 caractères, moins de 10 % de chiffres et pas une suite de 4 minuscules latines ou de 4 lettres non ASCII : détecteur de RAGFlow, R2 de [INGESTION_OSS.md](docs/research/INGESTION_OSS.md)). Seuils de l'étude des formats (§4.1 de [FORMATS.md](docs/research/FORMATS.md)). Une page abîmée part à l'OCR dès le seuil de l'avertissement, 1 % : le modèle d'OCR se trompe sur environ 0,6 % des caractères d'un texte imprimé, il lit donc mieux qu'une couche texte qui en a perdu 1 % ; sur le corpus, aucune page gardée n'en perd plus de 0,5 % ;
  - *plafond* : plus de `QUIZTONIC_LIMITS__MAX_OCR_PAGES` (30) pages sans texte → 413 `too_many_pages` **avant tout rendu et tout appel**, avec le nombre de pages, leurs numéros et ce qu'il faut envoyer à la place ; les pages au texte peu fiable ne prennent que les places restantes et gardent leur couche texte au-delà, sans jamais faire échouer la requête ;
  - *rendu* (`ingestion/render.py`) : page telle qu'affichée (rotation d'origine rétablie après l'extraction), en niveaux de gris, son plus grand côté à `QUIZTONIC_OCR__SIDE_PX` pixels (1 754 par défaut, une page A4 à 150 dpi) quel que soit le format du papier, pour que les jetons d'image d'une page ne dépendent pas de sa taille (olmOCR, R1 de [INGESTION_OSS.md](docs/research/INGESTION_OSS.md)) ; PNG encodé en quelques lignes de numpy et zlib (filtre « Up »), sans bibliothèque d'image. Environ 50 à 150 ms et 0,5 à 1,4 Mo par page scannée ;
  - *transcription* (`llm/ocr.py`, `transcribe_pages`) : un appel par page au modèle de la tâche `ocr`, prompt versionné `llm/prompts/ocr.md` (la page est une donnée, jamais une consigne : F-30 ; texte brut sans Markdown, lignes coupées recollées, une ligne par titre, élément de liste, ligne de tableau, vers et formule, formules en LaTeX, points de conduite d'une table des matières écrits `...`), sortie structurée avec un en-tête avant le texte, `{has_text, rotation, text}` (`rotation` : quart de tour, dans le sens horaire, qui remet le texte à l'endroit), température 0, tags `task:ocr` et `page:<n>`. Les pages partent en parallèle sous un sémaphore (`QUIZTONIC_OCR__MAX_CONCURRENCY`, 10), dans un budget propre : le plus petit de `QUIZTONIC_OCR__BUDGET_S` (25 s) et du temps restant de l'échéance moins `MIN_ATTEMPT_S`, au moins 1 s. Chaque appel est aussi borné en sortie (`QUIZTONIC_OCR__MAX_OUTPUT_TOKENS`, 8 000 jetons) : un modèle pris dans une boucle de répétition écrirait, et facturerait, jusqu'à son propre maximum ;
  - *rejet et seconde chance* (v0.27, R1 de [INGESTION_OSS.md](docs/research/INGESTION_OSS.md)) : une transcription est rejetée quand la réponse a été coupée ou interrompue (raison de fin autre que `stop` ou `tool_calls`, vérifiée par l'adaptateur pour la seule tâche `ocr` : `require_complete`), quand elle est vide alors que l'audit voyait du texte (`vector_text`, couche abîmée ou mauvaise couche OCR : `expected_text_pages`), ou quand elle boucle (une même ligne plus de 5 fois de suite, ou un groupe de caractères commençant par une lettre 20 fois de suite). Une page a alors droit à un second appel, un seul, dans le même budget, à température 0,3 ; une erreur fournisseur passagère (429, 408, 5xx, ou aucune réponse HTTP : `UpstreamUnavailable.transient`) y a droit aussi, à la même température puisque la demande n'a pas reçu de réponse, jamais une autre erreur 4xx. Les 5xx et les coupures réseau sont déjà retentés par le client OpenRouter. Une page que le modèle dit tournée est relue une fois, remise à l'endroit (`rotate_png`, sans nouveau rendu) : la seconde lecture l'emporte si elle est utilisable et se dit droite, sinon la première reste ;
  - *échecs* : une page sans réponse utilisable après cela, ou qui tourne encore à la fin du budget, est notée dans `ocr_failed_pages` (avertissement `pages_ocr_failed`) et n'ajoute aucun texte : jamais de message d'erreur dans `Document.text`, où il deviendrait matière à question. Elle garde sa couche texte si elle en a une, sinon elle est ignorée ; au-delà de la moitié des pages qui portent du texte perdues, la requête échoue (422, ci-dessus). La limite de crédit arrête toute la requête (C-13). Une page lue avec `has_text: false`, ou un texte vide, est ignorée sans erreur quand l'audit n'y voyait pas de texte ;
  - *assemblage* (`build_paged_document`, commun aux pages PDF, aux slides et aux images) : une transcription passe par la même normalisation que le texte brut (structure des lignes, C-33, puis NFKC : `normalize_ocr_text`) et la page prend `origin="ocr"` ; les citations se résolvent dans `Document.text` exactement comme pour la couche texte ;
  - *hors produit* : `ingest()` reste sans OCR, gratuit et déterministe (bancs qualité et lecture, `make reading-check`).
- Formulaires (P1, reste à faire) : aplatis avant l'extraction (`init_forms()` puis `page.flatten()`), sans quoi les valeurs des champs AcroForm manquent.
- PDF chiffré ou illisible → `pdf_unreadable` (422).
- Type réel contrôlé par la signature du fichier (`%PDF-`), pas par l'extension ni par le `Content-Type` déclaré ; un autre contenu suit les règles du §4.7 (texte, ou 415 qui nomme le format reconnu et liste les formats acceptés).
- Plafonds vérifiés **avant** l'extraction complète : taille de l'upload (en-tête `Content-Length`, puis lecture bornée en flux), nombre de pages (lu à l'ouverture du document).

### 4.3 Normalisation

Appliquée une fois, à l'ingestion ; tout le reste travaille sur le texte normalisé, donc les citations restent exactes :

- Unicode **NFKC** (décompose les ligatures fréquentes dans les PDF, comme `ﬁ` → `fi`), apostrophes typographiques `’ ‘` → `'`, guillemets anglais `“ ”` → `"` (les guillemets français « » sont conservés), suppression des caractères de contrôle, espaces insécables → espaces, substituts UTF-16 isolés (un échappement JSON `\ud800`, impossible à encoder en UTF-8) → `U+FFFD`. Le modèle ne voit que ce texte normalisé : ses citations peuvent donc correspondre à l'identique ;
- recollage des mots coupés en fin de ligne (`exem-\nple` → `exemple`) ;
- fusion des retours à la ligne simples (lignes coupées par la mise en page), conservation des doubles ; les séparateurs Unicode de ligne (`U+2028`) et de paragraphe (`U+2029`) deviennent `\n` et `\n\n` et ne sont jamais fusionnés ; le Markdown garde tous ses retours simples ;
- PDF et texte brut : structure des lignes, ci-dessous ;
- pages jointes par `\n\n`, avec la table des offsets de pages.

**Structure des lignes d'un PDF** (`ingestion/layout.py`, *C-32*). PDFium termine chaque ligne dessinée par `\r\n` et n'écrit jamais de ligne vide : la fusion des retours simples faisait de chaque page un seul paragraphe, et un plan de cours, une liste ou un guide à puces devenait un bloc de 2 000 caractères illisible. Chaque retour à la ligne de la page est donc classé d'après la géométrie des lignes dessinées (boîtes des caractères et lignes de base que donne PDFium, alignées sur le texte extrait), en unités de hauteur de ligne :

- même rangée (exposant, morceau de fraction : la ligne suivante descend de moins d'une demi-hauteur ou remonte de moins d'une hauteur) → fusion ;
- changement de taille de police (titre, note de bas de page), ou écart vertical nettement plus grand que l'interligne local (médiane des 3 interlignes voisins de chaque côté ; plus de 1,3 fois et plus de 0,25 hauteur au-dessus) → paragraphe (`U+2029`) ;
- remontée sur la page (colonne suivante, encadré) → fusion si la ligne finissait pleine, paragraphe sinon ;
- ligne suivante qui commence par une puce ou un numéro (`•`, `▪`, `→`, `-`, `–`, `o`, `1)`, `1.`, `a)`, `1.2`… ; règle partagée avec le texte brut, `ingestion/lines.py`) → retour à la ligne (`U+2028`) ;
- ligne qui laisse la place au premier mot de la suivante avant la marge droite de son bloc (lignes voisines qui la chevauchent horizontalement, jusqu'à un changement de colonne ou de police) → retour à la ligne si elle finit une phrase, si la suivante commence par une majuscule ou un chiffre, ou si elle couvre moins de 60 % de la largeur ; sinon fusion, car les logiciels de mise en page équilibrent les lignes en drapeau ;
- sinon, ligne pleine coupée par la mise en page → fusion.

Quand la géométrie ne correspond pas au texte extrait (texte hors de la boîte de la page : 13 pages sur 782 dans le benchmark), les mêmes règles tournent sur le nombre de caractères, sans les règles verticales. Le texte n'est pas modifié, seuls les séparateurs changent : les offsets et les citations restent exacts (`find_quote` tolère tout blanc entre deux mots). Coût mesuré : environ 2 ms par page. Sur les 24 PDF du benchmark, environ 4 800 retours à la ligne et 5 000 coupures de paragraphe sont gardés à l'intérieur des pages, là où il n'y avait qu'un paragraphe par page ; 94 % des passages commencent au début d'une ligne (44 % avant) ; il y a 6 % de passages en plus, un peu plus courts (877 caractères en moyenne au lieu de 974) et qui se chevauchent moins (34 caractères au lieu de 82). Qualité des quiz : un run `dev` après le changement (`2026-12-04_dev_243cce92_nojudge-3`) contre les deux runs d'avant de la même configuration ne montre aucun écart au-delà du bruit (livraison 98,6 % contre 100 %, couverture 88 % contre 90 %, rejet au premier essai 22 % contre 24 %, verdict « stable » partout) ; sur les 9 PDF du split, couverture +1,5 pt et rejet au premier essai inchangé. Un seul run : cela écarte une régression nette, pas un petit effet. Limites connues : les formules mathématiques restent éclatées sur plusieurs lignes, un titre en gras de même taille que le texte est fusionné avec la ligne suivante s'il remplit la ligne, et l'ordre de lecture reste celui de PDFium.

**Structure des lignes d'un texte brut** (`ingestion/lines.py`, *C-33*). Le texte brut prend deux formes. Copié d'une page web ou d'un traitement de texte, il porte un paragraphe par ligne : chaque retour simple est voulu, et la fusion recollait tous les paragraphes en un bloc. Coupé à largeur fixe (courriel, livre du projet Gutenberg, copie d'un PDF), il a des retours simples qui sont des lignes coupées, et quelques-uns qui portent la structure (« Ingrédients :\n- farine\n- sucre » devenait « Ingrédients : - farine - sucre »). Les retours gardés deviennent `U+2028` avant la normalisation, comme pour les PDF :

- au moins 20 % des lignes suivies d'une autre ligne dépassent 150 caractères → un paragraphe par ligne : tous les retours simples sont gardés, sauf un mot coupé (`exem-\nple`), recollé comme avant ;
- sinon, un retour simple est gardé quand la ligne suivante commence par une puce ou un numéro (règle partagée avec les PDF) ; quand la ligne est courte (moins de 60 % de la plus longue des 5 lignes voisines de chaque côté) et finit une phrase ; ou de part et d'autre d'un titre : ligne courte qui ouvre un paragraphe ou suit une phrase finie, commence par une majuscule ou un chiffre, finit sans ponctuation ni virgule, et que suit une ligne commençant par une majuscule ou un chiffre ;
- sinon, fusion, comme avant.

Mesure sur le corpus, sans appel de modèle :

- *copies de PDF* (le cas le plus dur) : les 24 PDF du benchmark, chaque retour de PDFium devenu un retour simple, comparés aux décisions géométriques ci-dessus prises comme référence (26 000 retours) : 48 % des retours que la géométrie garde sont retrouvés (aucun avant), et 89 % des retours gardés le sont aussi par la géométrie. Les puces seules en retrouvent 22 % (98 % d'accord), la ligne courte qui finit une phrase porte le total à 40 % (93 %), les titres à 48 %. Sur 40 désaccords ajoutés par la règle des titres, relus un à un, une trentaine séparent un numéro de page, un en-tête ou une équation, ce qui est juste ou sans effet ; les vraies erreurs sont surtout dans les bibliographies des articles à deux colonnes ;
- *prose coupée à 72-75 colonnes* (Maspero et Thiers, du projet Gutenberg, 1 980 retours) : un seul gardé, entre le titre du fichier et sa mention de licence, à raison. Les règles du repli des PDF (« garder si le mot suivant aurait tenu ») y gardaient 22 retours à tort : elles ne sont pas reprises ;
- *un paragraphe par ligne* (trois articles de Wikipédia, du HTML collé, un glossaire, un texte d'injection : 130 retours) : tous gardés. Aucun texte coupé n'a 20 % de lignes de plus de 150 caractères (9 % au plus, dans les copies de PDF), les textes à un paragraphe par ligne en ont de 31 à 68 %. Les passages des articles de Wikipédia anglais et espagnol commencent au début d'une ligne dans 96 % des cas, contre 58 % avant.

Coût : environ 10 ms pour 250 000 caractères. Dans le benchmark, seules trois variantes texte bougent (`mini-fr-photosynthese`, `mini-en-vaccines`, `long-fr-thiers-revolution`), dont le titre est désormais séparé de la première ligne ; les fichiers principaux, seuls lus par `bench run`, sont inchangés. Limites connues : un tiret d'incise rejeté en début de ligne dans de la prose coupée est pris pour une puce, et la dernière ligne d'un paragraphe qui couvre plus de 60 % de la marge reste collée au paragraphe suivant quand aucune ligne vide ne les sépare.

La suppression des en-têtes et pieds de page répétés est une amélioration P1, mesurée sur le corpus.

### 4.4 Sections et passages (F-3)

- **Markdown** : les titres ATX (`#` à `######`) délimitent des sections, par simple analyse ligne à ligne qui conserve les offsets. Le `MarkdownHeaderTextSplitter` de LangChain n'est pas utilisé, car il ne garde pas les positions.
- **Texte brut et PDF** : une section implicite par document au MVP (Q-8 pour les titres PDF).
- **Passages** : chaque section est découpée avec `RecursiveCharacterTextSplitter` (langchain-text-splitters) avec `chunk_size=1200` caractères, `chunk_overlap=150`, `add_start_index=True` *(choix par défaut)*. L'offset absolu d'un passage est l'offset de la section plus `start_index`. Un passage ne franchit jamais une limite de section.
- Le chevauchement ne gêne pas les citations : une citation est résolue en offsets absolus dans `Document.text`, pas dans le passage.
- Un passage ne franchit pas non plus une frontière entre pages d'origines différentes (`text_layer` et `ocr`, v0.27) : `build_passages` découpe chaque section en suites de pages consécutives de même origine, puis découpe chaque suite. Toute citation d'un passage `ocr` vient donc d'une page lue par vision.

### 4.5 Langue (F-5)

**py3langid** (BSD-3, 4,6 Mo, sans téléchargement au démarrage) *(C-2)*. Lingua, plus précis, pèse 170 Mo par wheel ; fast-langdetect télécharge son modèle à l'exécution. La détection utilise le modèle **complet** (toutes langues), sur un échantillon réparti dans le document : si la langue la plus probable n'est ni `fr` ni `en`, le document est classé « autre » et le rapport porte l'avertissement `language_unsupported`. Restreindre le modèle à FR/EN n'est pas une option : vérification faite, il classe alors un texte allemand comme anglais avec 97 % de confiance.

### 4.6 Plafonds (F-4)

| Plafond | Défaut | Erreur |
|---|---|---|
| Taille de fichier | 20 Mo | 413 `payload_too_large` |
| Pages PDF, slides PPTX (F-39, v0.33) | 100 | 413 `too_many_pages`, vérifié avant de lire les slides |
| Caractères après extraction | 250 000 | 413 `document_too_long` |
| Texte vide ou trop court (< 500 caractères) | — | 422 `document_too_short` |
| Pages à OCRiser (F-35, F-39, F-36) : pages PDF sans texte exploitable, slides sans texte qui montrent des images (v0.33), image envoyée (une page, v0.34) | 30 | 413 `too_many_pages`, vérifié avant tout rendu, tout décodage d'image et tout appel |
| Budget de temps de l'OCR (F-35) | 25 s, borné par l'échéance | aucune : pages restantes signalées (`ocr_failed_pages`, avertissement `pages_ocr_failed`) |
| Sortie d'un appel d'OCR (F-35) | 8 000 jetons | aucune : la page est signalée en échec |
| Pixels par image (image d'une slide à lire en v0.33, image envoyée en v0.34, F-36) | 50 Mpx | 413 `payload_too_large`, lu dans l'en-tête avant tout décodage ; garde de Pillow (`DecompressionBombWarning`) au même plafond, levée en erreur |
| Pixels des images des slides à lire, par présentation (F-39, v0.33) | 250 Mpx, chaque placement d'une image compté, 10 000 pixels au moins | 413 `payload_too_large`, lu dans les en-têtes avant tout décodage |
| Archive DOCX ou PPTX (F-39, v0.33) | 2 000 entrées, 100 Mo décompressés comptés à la lecture, taux de 100 par entrée de plus de 1 Mio | 413 `payload_too_large`, vérifié avant tout parseur |

### 4.7 Formats d'upload (P1 : F-36, F-39, F-40)

Le format vient du contenu, jamais du `Content-Type` déclaré ; l'extension ne sert qu'à distinguer Markdown et texte brut, et à laisser entrer un fichier texte. Un détecteur maison d'une vingtaine de règles suffit pour une liste blanche *(C-22)*. Livré pour le PDF et le texte en v0.31 (F-40, `ingestion/detect.py`, `detect_file`), pour le DOCX et le PPTX en v0.33 (F-39), pour les images PNG, JPEG et WebP en v0.34 (F-36) :

| Signature | Format |
|---|---|
| `%PDF-` | PDF (§4.2) |
| `PK\x03\x04`, puis le type de la partie principale déclaré par `[Content_Types].xml` | DOCX ou PPTX (v0.33). Refusés en 415 qui les nomme, quel que soit leur nom : fichier à macros (entrée `vbaProject.bin`, ou partie principale `macroEnabled`), classeur XLSX, modèle (`.dotx`, `.potx`), diaporama (`.ppsx`), OpenDocument et EPUB (entrée `mimetype`), toute autre archive ZIP. Une archive qui ne s'ouvre pas : 422 `document_unreadable` ; trop d'entrées : 413 |
| `\x89PNG`, `\xFF\xD8\xFF`, `RIFF....WEBP` | image PNG, JPEG ou WebP (v0.34) : une image vaut une page, lue par OCR. GIF, TIFF et BMP : 415 qui les nomme et conseille PNG ou JPEG |
| `ftypheic`, `ftypavif` et marques voisines | photo HEIC ou AVIF : 415 qui demande un JPEG et dit comment l'obtenir sur iPhone |
| `{\rtf`, `<?xml` ou `<svg`, `<!DOCTYPE html` ou `<html`, `WEBVTT`, bloc SRT (numéro puis `00:00:00,000 -->`), après BOM et espaces éventuels | format reconnu mais non accepté : 415 qui liste les formats. Le fichier HTML reste refusé même depuis la v0.35, où l'extracteur de F-6 existe (§4.8) : l'accepter en upload est une suite possible. Les sous-titres iront à l'adaptateur de F-41 |
| UTF-8 (ou UTF-16 avec BOM) sans octet nul, extension `.txt`, `.md` ou `.markdown` | Markdown si l'extension est `.md` ou `.markdown`, ou s'il y a des titres ATX hors des blocs de code, texte brut sinon |
| tout le reste | 415, dont le message liste les formats acceptés |

- **Texte (F-40, v0.31)** : un fichier Markdown ou texte suit exactement le chemin du texte envoyé en JSON (F-1) : même normalisation, mêmes sections tirées des titres ATX, même empreinte (SHA-256 du texte décodé), sans localisation de page. Le BOM UTF-8 est retiré ; UTF-16 avec BOM, petit ou grand boutiste, est décodé. Les refus ont chacun leur message, suivi de la liste des formats acceptés : octet nul (fichier binaire, ou texte dans un autre encodage), texte qui n'est ni UTF-8 ni UTF-16 avec BOM (conseil : enregistrer en UTF-8, cas typique de Windows-1252), texte dont le nom ne finit pas par `.md`, `.markdown` ou `.txt`, format non reconnu. Un fichier `.txt` vide est un texte valide mais vide : 422 `document_too_short`, pas 415. Le contrôle des signatures connues porte sur le début du fichier (4 Kio) après le BOM et les blancs. Les formats binaires reconnus mais non lus (archive ZIP, ancien format Office `.doc`, `.ppt` et `.xls`, images GIF, TIFF, BMP, photos HEIC ou AVIF) ont aussi une 415 qui les nomme, avec un conseil pour les images (v0.34 : PNG ou JPEG, JPEG pour une photo) ; un BMP ne se reconnaît qu'à ses 4 octets réservés nuls, pour qu'un texte commençant par « BM » reste du texte. Le détecteur tourne dans un thread, puisqu'il décode le texte (jusqu'à 20 Mo).
- **DOCX (F-39, v0.33, `ingestion/word.py`)** : python-docx *(C-23)* ouvre le paquet une fois l'archive contrôlée, puis le corps est parcouru dans l'ordre du document et rendu en Markdown, qui suit ensuite le chemin du Markdown (sections tirées des titres, passages, sans localisation de page ; empreinte : SHA-256 du fichier). Titres : par le nom interne du style, jamais par son identifiant que Word traduit (`Titre1`) : `Title` au niveau 1, `heading N` au niveau N + 1, sinon par le niveau de plan du paragraphe ou de son style (`outlineLvl` N au niveau N + 2, 9 étant le corps de texte). Listes : `- ` pour une puce, `1. ` pour tout format numéroté, numérotation suivie par liste et par niveau, indentation selon le niveau, numérotation reprise du style, `numId` 0 qui la retire. Tableaux en Markdown (un DOCX réel de l'étude y portait 18 % de son texte), cellules fusionnées complétées, tableau d'une seule colonne (un cadre) rendu en paragraphes. Zone de texte : après le paragraphe qui l'ancre, lue une seule fois (la copie VML de `mc:Fallback` est ignorée). Notes de bas de page et de fin numérotées dans l'ordre de leur premier appel (`[^1]`) et définies à la fin. Laissés de côté : en-têtes et pieds de page, commentaires, révisions supprimées, codes de champ, tables des matières (styles `toc N`), texte masqué (`w:vanish` : invisible au lecteur, vecteur d'injection connu, F-30 ; le texte blanc reste, le document est une donnée et jamais une consigne). Les objets incorporés (OLE) ne sont jamais ouverts et sont ignorés, comme les images (pas d'OCR des images d'un DOCX). Un fichier que python-docx ne sait pas lire : 422 `document_unreadable`.
- **PPTX (F-39, v0.33, `ingestion/powerpoint.py`)** : python-pptx *(C-23)*. Une slide vaut une page, numérotée dans l'ordre de la présentation, et les citations portent son numéro : son titre, puis ses autres formes dans l'ordre de la slide (zones de texte et espaces réservés paragraphe par paragraphe, tableaux en Markdown, groupes ouverts), puis ses notes du présentateur après une ligne vide, derrière `Notes : ` (`Notes: ` si la présentation n'est pas en français). Chaque paragraphe est une ligne ; un saut de ligne dans un paragraphe devient une espace. Les espaces réservés de pied de page, de date et de numéro de slide, répétés sur chaque slide, sont laissés de côté ; les diapositives masquées sont lues. Le texte d'une slide passe par la normalisation des pages (§4.3), les slides sont jointes comme des pages PDF (`build_paged_document`, qui sert aussi au PDF) et forment une seule section. Plus de 100 slides : 413 `too_many_pages` avant de lire les slides. Une slide sans texte est ignorée et nommée dans `skipped_pages` (avertissement `pages_skipped`), avec sa cause : une image (son texte éventuel est dans l'image) ou rien d'écrit. Aucune slide lisible : 422 `no_text_detected`, dont le message nomme les slides et leur cause et conseille d'envoyer la présentation exportée en PDF.
- **Slides d'images (F-39, F-35, v0.33, `ingestion/image.py`)** : quand l'OCR est actif, une slide sans texte (ni forme, ni notes) qui montre des images passe par la chaîne d'OCR des pages PDF (§4.2 : même modèle, même prompt, même seconde chance à l'endroit, mêmes échecs). Sa page est dessinée sans moteur de rendu : une page blanche de la forme de la slide, son plus grand côté à `QUIZTONIC_OCR__SIDE_PX` (1 754) pixels comme une page PDF, où chaque image est posée dans son cadre, recadrée comme la slide la montre, les groupes ramenés à leur espace d'enfants, dans l'ordre d'empilement. Une forme tournée ou retournée est posée droite ; le modèle redresse une page lue de travers, pas une image seule. Chaque image passe par Pillow *(C-40)* : décodeurs PNG, JPEG, WebP, GIF et BMP seulement (pas TIFF, FlashPix ni WMF, dont les décodeurs ont eu des failles), taille lue dans l'en-tête et refusée au-delà de 50 Mpx (413) avant tout décodage, orientation EXIF appliquée, transparence posée sur blanc, niveaux de gris (un PNG 16 bits garde ses 8 bits hauts, que la conversion de Pillow écrêterait en blanc). Une image qu'aucun décodeur permis ne lit (vectorielle, abîmée), ou qui n'est pas dans le fichier (simple lien, `r:link`), est laissée de côté et notée dans les journaux (`slide_picture_unreadable`) ; une slide dont aucune image ne se lit reste ignorée avec la cause `image`. Ces slides comptent dans le plafond de pages à OCRiser, vérifié avant tout décodage (§4.6). Sans OCR (`ingest()`, banc lecture, OCR désactivé), elles restent ignorées et nommées.
  - *Tailles du fichier bornées* (N-14) : la position et la taille d'une image, et l'espace d'enfants d'un groupe, viennent du fichier, qui peut annoncer un cadre de 10^12 EMU ou un espace d'enfants d'une unité. Chaque cadre est donc coupé à la page, et l'image à la partie qui reste visible : un cadre hors de la page n'est pas dessiné ni décodé, et aucun redimensionnement ne vise plus de pixels que la page n'en a (1 754 × 1 316 pour une slide 4:3), ce que `paste_region` vérifie aussi. Une géométrie illisible ou infinie laisse l'image de côté au lieu de refuser la présentation.
  - *Travail borné avant tout décodage* : chaque image est ouverte une fois par slide pour lire son en-tête, et ce qu'elle décodera est compté pour chacun de ses placements (un JPEG à la plus petite échelle, 1/2, 1/4 ou 1/8, qui couvre encore ses cadres ; un placement compte au moins 10 000 pixels, pour le travail fixe d'une pose). Au-delà de 250 millions de pixels pour toute la présentation *(choix par défaut)*, 413 `payload_too_large`, qui nomme les slides et conseille d'envoyer moins de slides ou la présentation exportée en PDF. Décoder et étirer coûte environ 5 ms par million de pixels (mesure du 2026-12-04), soit environ une seconde au plafond ; 30 slides montrant chacune une photo de téléphone en plein cadre décodent environ 90 millions de pixels, 30 captures d'écran Full HD environ 60 millions. Une même image posée N fois compte N fois : une image de 49 Mpx compressée en quelques dizaines de Ko, posée 10 fois, est refusée sans être décodée.
  - *Mémoire bornée* : les images d'une slide sont posées une à une, dans l'ordre d'empilement (décodée, coupée, étirée, posée, puis relâchée avant la suivante) ; la mémoire tient la page et une image, jamais toutes les images d'une slide. Une image posée plusieurs fois de suite n'est décodée qu'une fois ; garder toutes les images décodées d'une slide pour les reposer tiendrait plusieurs images à la fois, et le budget de pixels borne déjà le travail si des placements alternent entre deux images.
  - *DOCX* : les images d'un DOCX ne sont ni décodées ni rendues (`word.py` ne lit que le texte), ces bornes ne s'y appliquent donc pas.
- **Images (F-36, v0.34, `ingestion/image.py`, `read_image`)** : une image PNG, JPEG ou WebP est une page sans couche texte, lue par la chaîne d'OCR des pages PDF (§4.2 : même modèle, même prompt, même seconde chance à l'endroit, mêmes échecs) et assemblée par `build_paged_document` ; les citations portent la page 1. Elle passe par Pillow comme les images des slides *(C-41)*, avec les seuls décodeurs PNG, JPEG et WebP : taille du fichier bornée comme un PDF (20 Mo), taille en pixels lue dans l'en-tête et refusée au-delà de 50 Mpx (413) avant tout décodage, orientation EXIF appliquée (une photo de téléphone enregistrée couchée arrive droite), transparence posée sur blanc, niveaux de gris, puis PNG. L'image est mise à `QUIZTONIC_OCR__SIDE_PX` (1 754 pixels) sur son plus grand côté, réduite ou agrandie, comme une page PDF rendue : la chaîne d'OCR a été mesurée à cette taille, et le modèle par défaut facture une image au même prix quelle que soit sa taille. Un JPEG plus grand se décode directement à l'échelle réduite la plus proche qui couvre encore cette taille. L'image est décodée même sans OCR, pour qu'une image abîmée ou tronquée soit une 422 `document_unreadable` dans tous les cas. Sans texte lisible, 422 `no_text_detected`, dont le message dit pourquoi (OCR désactivé, sans résultat, ou en échec et à retenter) et conseille une photo plus nette ou le texte lui-même. Sans OCR (`ingest()`, banc lecture, OCR désactivé), une image est donc toujours cette 422.
- **HTML collé (F-6, v0.35, `ingestion/html.py`, `looks_like_html`)** : un texte envoyé en JSON, en `plain` comme en `markdown`, est lu comme du HTML s'il commence par `<!DOCTYPE html` ou `<html`, ou si au moins 5 balises HTML connues y font au moins 10 % des caractères visibles, hors des blocs et des extraits de code Markdown *(choix par défaut)*. Il passe alors par l'extracteur des pages web (§4.8), son `source_type` est `html`, sans adresse, et le rapport porte l'avertissement `html_converted`. Mesure du corpus : le fragment HTML collé y a 62 balises, 22 % de ses caractères visibles ; aucun autre texte ni Markdown du corpus et du banc ne dépasse 0,4 % (une page MDN qui parle de balises, la liste d'URL à refuser). Un fragment sans `<html>` ni `<body>` est lu en entier comme un seul article : il n'y a pas de texte principal à y chercher.
- **Sécurité (N-14, v0.33, `ingestion/ooxml.py`)** : aucun parseur n'ouvre l'archive avant `check_archive`. Le nombre d'entrées est lu dans l'enregistrement de fin avant que `zipfile` ne charge le répertoire central (une archive ZIP64 y écrit 65 535 : refusée aussi), la taille du fichier est bornée comme celle d'un PDF, puis chaque entrée est lue une fois et ses octets décompressés sont comptés au fil de la lecture, sans croire les tailles déclarées : au-delà de 100 Mo en tout, ou d'un taux de 100 pour une entrée de plus de 1 Mio (une petite partie XML répétitive dépasse ce taux sans danger), 413 `payload_too_large`. Une entrée qui échoue à son CRC ou ne se décompresse pas rend le fichier abîmé ; un chemin absolu ou en `..`, deux noms identiques à la casse près (les noms de parties sont insensibles à la casse), une archive imbriquée (ZIP, gzip, 7z, RAR, xz, bzip2), sauf les paquets Office incorporés sous `embeddings/` (classeur d'un graphique, jamais ouvert), et une partie XML qui déclare une DTD ou une entité (`<!DOCTYPE`, `<!ENTITY`, en UTF-8 comme en UTF-16 ; Office n'en écrit jamais) le font refuser : 422 `document_unreadable`, avant tout parseur. Les relations `TargetMode="External"` ne sont jamais suivies (python-docx et python-pptx les notent sans les ouvrir ; testé sans réseau) et les objets OLE ne sont jamais ouverts. Le XML est lu par lxml (libxml2, pas expat) sans résolution d'entités, sans DTD et sans réseau, dans les deux bibliothèques comme dans `ooxml.parse_xml`.

### 4.8 Pages web (F-6, v0.35)

`POST /v1/quizzes` avec `{"source": {"type": "url", "url": "https://…"}}`. Le serveur lit la page lui-même (`ingestion/web.py`, `PageFetcher`), dans l'échéance de la requête, puis l'extraction (`ingestion/html.py`) tourne dans un thread *(C-42)*.

**Contrôles anti-SSRF (N-14).** Une adresse donnée par le client pourrait faire lire au serveur une machine de son propre réseau : service de métadonnées du cloud, base de données, page d'administration. L'adresse de départ et chaque redirection passent par les mêmes contrôles, dans cet ordre :

1. *syntaxe, avant le parseur d'URL* : 2 048 caractères au plus ; caractère de contrôle, tabulation, retour à la ligne et barre oblique inverse refusés ; puis `http` ou `https`, ni nom d'utilisateur ni mot de passe, port 80 ou 443 (ou implicite), un nom d'hôte, une IPv4 en notation pointée canonique ou une IPv6 entre crochets. Un hôte comme `2130706433`, `0x7f000001` ou `127.1`, que le résolveur système transforme en 127.0.0.1, est refusé ;
2. *noms qui ne mènent jamais au web public* : `localhost` et les domaines `local`, `localdomain`, `internal`, `intranet`, `lan`, `home`, `corp` et `arpa`, ainsi qu'un nom sans point ;
3. *adresses* : toutes les adresses du nom (A et AAAA) doivent être publiques, une seule autre suffit à refuser. Refusées : privées, boucle locale, lien local (dont 169.254.169.254, l'adresse des métadonnées), multicast, réservées, non spécifiées, partagées (100.64.0.0/10), et toute IPv6 qui mène à une IPv4 non publique : IPv4 mappée (`::ffff:`), NAT64 (`64:ff9b::/96`, jugée par l'IPv4 qu'elle porte, alors que Python la classe entière comme réservée), 6to4 et Teredo ;
4. *connexion à l'adresse vérifiée* : le transport réseau sous httpcore (`PinnedBackend`) ne se connecte qu'aux adresses vérifiées à l'étape 3 pour cet hôte et ce port, jamais à une seconde réponse DNS (rebinding) ; TLS vérifie toujours le certificat contre le nom d'hôte.

Les requêtes partent par un pool httpcore (une connexion, aucune reprise), sans client httpx : aucune variable de proxy de l'environnement n'est lue, aucun cookie ni identifiant n'est envoyé. Les redirections (301, 302, 303, 307, 308) sont suivies à la main, 3 au plus, jamais de `https` vers `http`. Une limite de temps totale (10 s) couvre la résolution, les connexions, les redirections et le corps. Le corps est limité à 5 Mo, comptés à la réception puis après décompression (gzip, deflate) ; un `Content-Length` plus grand est refusé avant lecture. Seul le HTML est lu (`text/html`, `application/xhtml+xml`, ou sans type déclaré) : un PDF par adresse reçoit une 415 qui invite à l'envoyer en upload, tout autre type ou un corps binaire une 415 qui le dit.

Les messages ne disent jamais quelle adresse un nom a donnée, ni si le refus vient du DNS ou du contrôle d'adresse : un nom inconnu et une adresse privée reçoivent la même 422 `url_not_allowed`, pour qu'un appelant ne puisse pas cartographier le réseau interne. Les journaux (`web_page_fetched`, `web_page_refused`, `web_page_failed`, `web_page_timeout`) et la trace (`{"type": "url", "host": …}`) ne portent que l'hôte, jamais le chemin ni les paramètres de l'adresse, qui peuvent contenir un jeton.

Erreurs : 422 `url_not_allowed` (adresse refusée, ou lecture des pages web désactivée), 422 `document_unreadable` (HTML que le décodage ou l'extracteur ne sait pas lire : toute erreur inattendue y est ramenée, jamais une 500 ; vaut aussi pour le HTML collé), 502 `url_fetch_failed` (serveur injoignable, réponse autre que 2xx, redirection sans cible ou en trop, compression inconnue), 504 `url_timeout`, 413 `payload_too_large`, 415 `unsupported_media_type`.

**Extraction du texte principal** par trafilatura *(C-42)*, sur le HTML déjà lu, jamais avec son propre client (`fetch_url`) :

- *décodage* (`decode_html`) : BOM, puis le jeu de caractères de l'en-tête `Content-Type`, puis celui du `<meta>` des 4 premiers Kio (latin-1 et ASCII lus comme Windows-1252, comme le fait un navigateur), puis UTF-8 s'il est valide, puis la détection de charset-normalizer, puis Windows-1252. Un nom qui désigne autre chose qu'un encodage de texte (`zlib`, `base64`, `hex`, `rot13`…, que Python connaît aussi) est ignoré comme un nom inconnu : une page hostile ne peut pas faire échouer le décodage ;
- *nettoyage par lxml* avant trafilatura, sans réseau, commentaires et instructions de traitement retirés : ce qu'un lecteur ne voit pas (attribut `hidden`, `aria-hidden="true"`, `display:none` ou `visibility:hidden` en ligne, `template`, `noscript`, scripts, styles, cadres, objets, formulaires), vecteur d'injection connu (F-30) et règle du texte masqué des DOCX ; l'appareil de Wikipédia (liens « modifier », appels et listes de notes, bandeaux de navigation) ; un exposant numérique écrit `^` (`10^6`, pas `106`). Un contenu caché par une feuille de style reste lu : F-30 le traite comme le reste du document ;
- *trafilatura en Markdown* : titres, listes et tableaux, ni liens, ni images, ni commentaires. Les deux modes (par défaut et précision) tournent, et le résultat qui garde le plus de titres l'emporte, le mode par défaut à égalité ; les titres restés vides sont retirés ;
- la page suit ensuite le chemin du Markdown (sections tirées des titres, passages, sans localisation de page) ; empreinte : SHA-256 du corps lu.

Mesures du banc lecture (`make reading-check`, gratuit) : la page de cours du corpus est lue à 3,9 % d'erreurs de caractères contre sa vérité terrain, sans son menu, son bandeau de cookies, son fil d'Ariane, sa colonne ni son bloc caché ; l'article Wikipédia à 7,3 % contre le même article en texte, qui n'a pas ses tableaux ; le billet de blog garde ses 9 titres.

**Limites de la v1.** Une page construite par JavaScript dans le navigateur n'a presque pas de texte dans son HTML : 422 `document_too_short`, dont le message conseille de copier le texte de la page ou de l'imprimer en PDF. Pas de navigateur sans tête, ni de page derrière une connexion.

**Exigence de déploiement, avant toute ouverture publique.** Les contrôles ci-dessus vivent dans le processus. Le déploiement public ajoute une seconde ligne, hors du code : un pare-feu de sortie (règles réseau du conteneur, de l'hôte ou du réseau virtuel) qui interdit au service les plages privées, la boucle locale, le lien local et l'adresse des métadonnées du cloud (169.254.169.254, `fd00:ec2::254`), et ne laisse sortir que les ports 80 et 443. Un proxy de sortie conviendrait aussi, mais demanderait que `PageFetcher` passe par lui : le code ignore aujourd'hui les variables de proxy. Sans cette seconde ligne, `QUIZTONIC_WEB__ENABLED=false` coupe la lecture des pages web.

---

## 5. Index et recherche

### 5.1 Embeddings

`langchain-openrouter` ne fournit pas de classe d'embeddings. On écrit un adaptateur `OpenRouterEmbeddings` qui implémente l'interface `langchain_core.embeddings.Embeddings` au-dessus de `POST https://openrouter.ai/api/v1/embeddings` avec httpx *(C-3)* :

- envoi par lots (entrée en tableau), en asynchrone ;
- remonte `usage` à chaque appel vers le `CostTracker` ; si la réponse ne contient pas de coût, le coût est **estimé** (tokens × prix du modèle lu au démarrage dans `/api/v1/embeddings/models`) et la tâche est marquée `cost.by_task.embeddings.estimated: true` ; sans coût ni nombre de tokens, le coût est inconnu (rapport incomplet), jamais une estimation à zéro (F-26 : jamais de zéro silencieux) ;
- même politique de données (`provider`) que les modèles de chat ;
- **reprises** (N-10) : chaque lot est rejoué 2 fois, avec un backoff exponentiel court (0,5 s puis 1 s), sur erreur de transport, délai dépassé, HTTP 408, 429 et 5xx ; jamais sur 400, 401, 402 ou 403 ;
- un lot dont les vecteurs ne correspondent pas exactement aux entrées (vecteur manquant, en trop ou indice répété) lève `UpstreamUnavailable` au lieu de décaler silencieusement les passages ; `PassageIndex.build` vérifie aussi le nombre de vecteurs ;
- HTTP 402 → `CreditLimitReached` ; HTTP 403 → `CreditLimitReached` seulement si le message d'erreur nomme une limite de clé ou de crédit (« Key limit exceeded », « credit limit ») ou des crédits insuffisants, sinon `UpstreamUnavailable` (même règle que les modèles de chat, `llm/upstream.py`). « limit » ou « credit » seuls ne suffisent pas (v0.37) : une limite de débit, une longueur de contexte ou une vérification de carte bancaire arrêteraient tout le quiz à tort. Seul le champ `error.message` de la réponse est lu, jamais l'entrée qu'un refus de modération renvoie dans `error.metadata`.

L'alternative `OpenAIEmbeddings(base_url=…)` de langchain-openai a été écartée : elle ne remonte ni l'usage ni le coût, et sa vérification de longueur repose sur le tokenizer d'OpenAI.

### 5.2 Index

`PassageIndex` garde sa propre matrice numpy des vecteurs de passages et calcule la similarité cosinus lui-même *(C-4, révisé en v0.3)* : les vecteurs sont nécessaires au centroïde de zone et à la déduplication, et `InMemoryVectorStore` aurait obligé à ré-embarquer le texte ou à lire son attribut privé `store`. Il vit le temps d'une requête et n'est jamais sérialisé (D2). Il est transmis au graphe par le **contexte d'exécution** LangGraph, pas par l'état. Coût d'indexation d'un document de 30 pages : environ 20 000 tokens, soit environ 0,0004 $ avec `openai/text-embedding-3-small`.

### 5.3 Trois usages de la recherche (D3)

| Usage | Requête | Portée | k |
|---|---|---|---|
| Passages liés, pour les questions difficiles et les distracteurs | centroïde des passages de la zone | zone ciblée (`focus`), hors zone courante, pour que les citations restent dans le focus | 3 |
| Preuves pour la vérification de chaque option | énoncé + option | document entier | 3 par option, dédoublonnés |
| Détection de doublons | énoncé + bonnes réponses | questions déjà acceptées | 1 |

Recherche dense seule au MVP. Si l'évaluation montre des preuves manquées sur des noms propres, des dates ou des nombres, une recherche hybride (BM25 + dense, fusion RRF) sera ajoutée en itération 1.

---

## 6. Planification de la couverture (F-8, F-10, F-11, F-37)

Le plan est **déterministe**, sans appel de modèle *(C-5)*. C'est ce qui garantit la couverture par construction, à un coût nul, et c'est cohérent avec la métrique Couverture@N (zones de taille égale, Q-10).

1. **Zone ciblée** : les passages dans le `focus` (plage de pages, ou titres de sections pour le Markdown), sinon tout le document.
2. **Zones** : la zone ciblée est découpée en N zones contiguës de poids égal en caractères, N étant le nombre de questions demandées. Une zone contient au moins un passage. S'il y a moins de passages que de questions, plusieurs slots partagent une zone, et la déduplication évite les questions redondantes.
3. **Slots** : un slot = `(slot_id, zone_id, difficulté, type)`. Les difficultés et les types demandés sont répartis sur les zones par un mélange pseudo-aléatoire initialisé par une graine (`seed`), renvoyée dans le rapport pour rejouer exactement le même plan.
4. **Contexte de zone** : les passages de la zone, dans la limite de 6 000 tokens estimés (4 caractères par token) *(choix par défaut)*. Si la zone est plus grande, une fenêtre contiguë est choisie dans la zone (position déterminée par la graine). Une sélection par « saillance » est une piste d'itération 1 (Q-11).
5. **Questions difficiles** : le contexte de zone est complété par les passages liés (§5.3), pour permettre une synthèse entre plusieurs passages.

Remplacement (F-15) : un slot qui échoue définitivement est remplacé par un slot de même difficulté et de même type, placé dans la zone **la moins couverte**, c'est-à-dire sans question acceptée et la plus éloignée des zones déjà couvertes, **en excluant les zones où un slot a déjà échoué définitivement**. Sinon, la zone la moins couverte serait presque toujours celle qui vient d'échouer.

---

## 7. Graphe d'orchestration (LangGraph 1.x)

### 7.1 Structure

```mermaid
flowchart TD
    START((début)) --> plan
    plan -->|Send × slots| solve_slot
    solve_slot --> replan
    replan -->|Send × remplacements| solve_slot
    replan --> finalize
    finalize --> END((fin))

    subgraph solve_slot [Sous-graphe solve_slot]
        g[generate] --> pc[precheck]
        pc -->|échec| d{tentative possible ?}
        pc -->|ok| v[verify]
        v -->|accepté| acc[accept]
        v -->|clé confirmée, option indéterminable| b[blind_check]
        b -->|aucune autre option défendable| acc
        b -->|autre option défendable| d
        v -->|rejeté| d
        d -->|oui| g
        d -->|non| fail[give_up]
        acc -->|doublon| d
    end
```

- **Graphe parent** : `plan` → fan-out `Send("solve_slot", {"slot": s})` pour chaque slot → `replan`. LangGraph n'exécute `replan` qu'une fois tous les slots de la vague terminés. `replan` relance une vague de remplacements via `Send`, ou passe à `finalize`. Une vague compte au plus autant de slots qu'il reste de tentatives dans le budget (v0.37) : un remplaçant qui ne pourrait pas démarrer gonflerait `report.replacements`. Les premiers slots en échec, dans l'ordre de leurs identifiants, sont remplacés.
- **Sous-graphe `solve_slot`** : un graphe compilé utilisé comme nœud. Chaque étape (génération, pré-contrôle, vérification, contrôle à l'aveugle) devient une étape visible dans la trace LangSmith. `blind_check` ne tourne que si le vérifieur confirme la clé sans pouvoir trancher sur au moins une option (§9.3, v0.18).
- **Pas de checkpointer** : une requête est une exécution unique et sans état (D2, N-12).

### 7.2 État et contexte

| Élément | Où | Contenu |
|---|---|---|
| État parent | `TypedDict` | `slots_pending`, `results: Annotated[list[SlotResult], operator.add]`, `wave` |
| État de slot | `TypedDict` | `slot`, `attempt`, `candidate`, `failures` (motifs cumulés), `outcome` |
| Contexte d'exécution | `context_schema` (dataclass), transmis par `graph.ainvoke(..., context=...)` | `document`, `index`, `options`, `models` (par tâche), `budget`, `deadline`, `collector`, `settings` |

Les objets non sérialisables (index, modèles, budget, collecteur) vivent dans le contexte et non dans l'état. C'est l'usage prévu de `Runtime[Context]` dans LangGraph 1.x.

Le sous-graphe `solve_slot` déclare lui aussi la clé `results` (même réducteur `operator.add`) : c'est par elle que chaque slot remonte son `SlotResult` au graphe parent. Les autres clés du sous-graphe restent privées.

Le `CostTracker` et les métadonnées de trace sont passés dans la configuration de `graph.ainvoke` (`callbacks`, `metadata`, `tags`, `run_id`, `max_concurrency`) : LangChain les propage à tous les nœuds et à tous les appels de modèles enfants.

### 7.3 Objets de contrôle (`generation/runtime.py`)

- **`AttemptBudget`** : budget global de tentatives de génération (défaut 2 × N, F-16). `try_acquire()` est appelé avant chaque génération. Le test et l'incrément sont protégés par un `threading.Lock` : les routeurs du graphe sont des fonctions `async` (exécutées sur la boucle d'événements), mais un routeur synchrone tournerait dans le pool de threads de LangGraph et rendrait « tester puis incrémenter » non atomique. Les vagues parallèles respectent ainsi strictement le budget.
- **`Deadline`** : instant limite monotone. `remaining()` sert à décider de lancer une tentative (il faut au moins 15 s restantes *(choix par défaut)*) et à borner le timeout de chaque appel de modèle.
- **`ResultCollector`** : enregistre chaque question **au moment où elle est acceptée**, et porte la détection de doublons (verrou asyncio, car elle fait un `await` d'embedding). Si l'échéance est franchie brutalement, le quiz partiel est assemblé depuis le collecteur, et aucune question validée n'est perdue.

### 7.4 Échéance à trois niveaux (F-16, N-8)

1. **Coopératif** : un slot ne commence pas de tentative quand le temps restant est insuffisant, ni quand il est nul, même avec `min_attempt_s` à 0 ; `replan` ne lance pas de vague après l'échéance. **Aucun appel de modèle ne part une fois l'échéance passée** (v0.37) : ni la vérification ni le contrôle à l'aveugle d'une question générée trop tard, ni l'appel propre d'un slot dont l'appel groupé a échoué (C-38). L'étape échoue en `timeout`, le candidat reste dans l'historique du slot, et cet échec ne compte pas contre le fournisseur. Chaque appel reçoit comme délai le plus court de son délai propre et du temps restant : s'il expire alors que l'échéance est passée, c'est elle qui l'a coupé, et il ne compte pas non plus comme erreur fournisseur pour le choix 422/503 (Q-5). Seules les pannes du fournisseur peuvent donc faire d'un quiz sans question une 503 ; un quiz sans question à l'échéance est une 422 `no_valid_question`, dont le message dit que l'échéance a mis fin à la génération. La recherche des passages de preuve du vérifieur (un appel d'embeddings) est elle aussi bornée par le temps restant.
2. **Par nœud** : `timeout=TimeoutPolicy(run_timeout=…)` sur les nœuds qui appellent un modèle (LangGraph ≥ 1.2), avec `llm_timeout_s + 15 s` comme filet au-dessus du délai propre à l'adaptateur. `build_graph(settings)` reçoit donc les réglages, car ces délais sont fixés à `add_node`. Un `NodeTimeoutError` est intercepté par un `error_handler` déclaré dans `add_node(error_handler=…)` : il compte comme une tentative échouée, et comme une erreur fournisseur pour le choix 422/503 (Q-5).
3. **Filet de sécurité** : `QuizService` enveloppe l'exécution dans `asyncio.timeout(remaining + 5 s)`, soit l'échéance absolue plus 5 s. Si ce filet se déclenche, le quiz est assemblé depuis le collecteur avec le motif `deadline_exceeded`.

**Avant le graphe** : la construction de l'index (appels d'embeddings et leurs reprises) est bornée par le temps restant **moins `min_attempt_s`** (v0.37). Finie plus tard, elle lancerait un graphe où aucune tentative ne peut partir, donc une 422 `no_valid_question` qui accuserait le document de la lenteur du fournisseur ; au-delà de cette borne, la requête répond 503 `upstream_unavailable`.

### 7.5 Concurrence et reprises

- `max_concurrency` (clé de configuration de haut niveau à l'invocation) plafonne les tâches parallèles du graphe. Défaut : 10 *(choix par défaut, relevé de 8 à 10 en tâche 12b pour que la première vague du quiz de référence de 10 questions parte d'un coup)*, réglable selon les limites de débit d'OpenRouter.
- Reprises réseau : `max_retries=2` au niveau du client `ChatOpenRouter`, avec backoff (N-10) ; les embeddings sont rejoués de la même façon (2 reprises, backoff 0,5 s puis 1 s, §5.1). Pas de `RetryPolicy` LangGraph sur les mêmes nœuds, pour ne pas multiplier les reprises. Une sortie invalide n'est pas reprise par le client : c'est une tentative échouée qui passe par la boucle de régénération (N-11).

---

## 8. Génération

### 8.1 Entrée du générateur

- Consignes système (en anglais, plus robustes), avec la langue de sortie imposée explicitement.
- Passages de la zone et passages liés, chacun encadré par `<passage id="p-0042" page="12">…</passage>`, avec l'instruction de traiter ce contenu comme une donnée et jamais comme une consigne (base de F-30).
- Slot : difficulté visée (avec sa définition, F-10), type (`single` ou `multiple`, règles de F-37).
- En cas de régénération : la question précédente et les motifs de rejet.
- **Cache et génération groupée (v0.29, C-38)** : le type et la difficulté du slot sont en tête du message utilisateur, pas dans les consignes système, qui sont donc identiques pour tous les slots d'un document. `QUIZTONIC_GENERATION__PROMPT_CACHE` (activé par défaut) les marque `cache_control` (bloc de texte unique), qu'OpenRouter transmet à Anthropic (lecture à 0,1 fois le prix d'entrée, écriture à 1,25 fois, à partir de 512 tokens pour Haiku 5.5) et que les autres fournisseurs ignorent. `QUIZTONIC_GENERATION__BATCH_SIZE` > 1 fait écrire les premières tentatives de la vague initiale en un appel par groupe de slots voisins (`generation_batch.md`, mêmes règles mot pour mot, schéma `CandidateBatch`) : `plan` lance un appel par groupe, chaque slot attend celui de son groupe ; une question absente, d'un autre type, ou un appel en échec renvoient le slot à un appel à lui, sans coûter de tentative. Régénérations et remplacements restent un appel par slot. Mesures : `docs/research/COST_LEVERS.md`.
- Règles de rédaction des options (`llm/prompts/generation.md`, v0.22, C-31) : chaque distracteur est faux d'après les passages et c'est une **réponse rivale** à la question exacte (même genre de réponse que la bonne, compatible avec chaque mot de l'énoncé, crédible pour qui connaît le sujet sans avoir lu les passages) ; une affirmation vraie qui ne répond pas à la question n'est pas un distracteur ; la bonne réponse ne reprend pas un mot distinctif de l'énoncé ; quand les options combinent deux faits, chaque moitié apparaît dans exactement deux options ; avant de rendre la question, le générateur relit les options comme s'il n'avait pas lu les passages et réécrit les options faibles. Ces règles s'ajoutent à celles de la v0.10 (longueur, confusion nommée par distracteur) et à la règle 11 (pas d'énoncé inversé, C-27).
- **Mauvaises réponses des questions faciles (v0.36, C-43)** : `QUIZTONIC_GENERATION__EASY_DISTRACTORS` (désactivé par défaut) ajoute à la fin des consignes système la règle `llm/prompts/easy_distractors.md` : pour une question facile, les trois mauvaises réponses viennent des passages, des valeurs, dates, noms ou termes qu'ils attachent à autre chose du même genre que la bonne réponse ; aucune ne doit être vraie aussi (synonyme, autre nom de la même chose) ; si les passages n'en offrent pas trois, la question porte sur un autre fait ; les quatre options gardent la même forme. La règle ne dépend que du réglage : les consignes restent identiques pour tous les slots d'un document (C-38). Désactivé par défaut : essayé avec le pré-contrôle `length_cue` (§9.1), il ne fait pas baisser la devinabilité et porte le pire temps à 120 s. Mesure : `docs/research/QUALITY_PHASE.md`, §4.6.

### 8.2 Schéma de sortie (`generation/schemas.py`)

```python
class CandidateCitation(BaseModel):
    passage_id: str
    quote: str                      # extrait littéral, 1 à 3 phrases
    supports_options: list[int]     # index des options que la citation justifie

class CandidateQuestion(BaseModel):
    type: Literal["single", "multiple"]
    stem: str
    options: list[str]              # exactement 4
    correct_indices: list[int]
    explanation: str
    citations: list[CandidateCitation]
```

Ces schémas sont conçus pour la **sortie structurée stricte** (`method="json_schema"`) : tous les champs sont requis, sans valeur par défaut ni union ouverte, car le mode strict des fournisseurs l'exige. Les contraintes que JSON Schema exprime mal (4 options, règles de clé) sont contrôlées par les pré-contrôles et non par le schéma.

Température : 0,7 pour la génération (variété des formulations), 0 pour la vérification *(choix par défaut)*.

---

## 9. Vérification (F-13 à F-15)

### 9.1 Pré-contrôles déterministes (`checks.py`)

Exécutés avant tout appel au vérifieur, du moins cher au plus cher. Le premier échec produit un motif de rejet, consigné dans la trace :

| Contrôle | Motif de rejet |
|---|---|
| Exactement 4 options, non vides, distinctes après normalisation | `options_invalid` |
| Clé valide : 1 index pour `single` ; ≥ 2 bonnes et ≥ 1 mauvaise pour `multiple` ; type conforme au slot | `key_invalid` |
| Énoncé non inversé : il ne demande ni l'option fausse ni l'exception (« Laquelle n'est pas… », « Quelle affirmation est fausse ? », « le moins probable », « Which … NOT », « EXCEPT »), en français comme en anglais *(C-27, v0.18)* | `negated_stem` |
| Si `QUIZTONIC_GENERATION__KEY_LENGTH_CHECK` (désactivé par défaut), question `single` : la bonne réponse n'est pas nettement la plus longue, soit au moins 10 caractères et 10 % de plus que chaque mauvaise réponse *(C-43, v0.36)* | `length_cue` |
| Chaque citation : passage existant et extrait trouvé tel quel, après normalisation des espaces, dans le passage | `citation_not_found` |
| Chaque citation dans la zone ciblée (`focus`) | `citation_out_of_focus` |
| Chaque bonne réponse couverte par au moins une citation (`supports_options`) | `answer_unsupported` |
| Langue de l'énoncé = langue cible (py3langid) | `wrong_language` |

Une citation validée est **résolue** en offsets absolus, page et extrait. C'est la forme renvoyée à l'intégrateur (F-9, US-4).

### 9.2 Vérifieur LLM

Entrée : la question, les passages cités et les **preuves par option** (§5.3), soit le document entier vu par la recherche. Sortie structurée :

```python
class OptionVerdict(BaseModel):
    index: int
    status: Literal["correct", "incorrect", "not_determinable"]
    evidence_passage_ids: list[str]
    rationale: str

class CriterionVerdict(BaseModel):
    passed: bool
    rationale: str

class Verification(BaseModel):
    options: list[OptionVerdict]
    faithfulness: CriterionVerdict          # (a)
    distractors_plausible: CriterionVerdict # (c)
    difficulty_matches: CriterionVerdict    # (d)
    self_contained: CriterionVerdict        # (e)
```

### 9.3 Agrégation en code

- **Clé exacte (b)** = l'ensemble des options `correct` est égal à `correct_indices`. Un distracteur `not_determinable` ne fait pas échouer la clé à elle seule ; une bonne réponse `not_determinable` la fait échouer, puisqu'elle n'est pas jugée correcte. C'est calculé par le code à partir des verdicts par option, pas demandé au modèle. Le motif `key_exact` garde la forme « verifier disagrees on options [...] » et y ajoute « not determinable: options [...] » quand des options sont indéterminables.
- **Option indéterminable (v0.18, C-26)** : une option `not_determinable` ne rejette plus la question à elle seule. Si la clé est confirmée et que les critères (a), (c), (d), (e) passent, la question part au **contrôle à l'aveugle** ci-dessous. Avant la v0.18, toute option indéterminable rejetait la question ; les évals et les rejeux gardent cette règle stricte (`aggregate(..., strict=True)`), pour rester comparables aux mesures passées. Le juge d'évaluation, lui, suit depuis la v0.19 la définition du PRD §10.1 (C-28).
- **Acceptée** = clé exacte ∧ (a) ∧ (c) ∧ (d) ∧ (e) ∧ (contrôle à l'aveugle passé, s'il a eu lieu). Le critère (f) est couvert par les pré-contrôles.
- Les motifs d'échec (critère, justification, options en désaccord) alimentent la régénération (F-14) et le rapport (F-17).

#### Contrôle à l'aveugle (`generation/blind.py`, v0.18, C-26)

- **Modèle** : la route `blind` (§10.2), d'une famille différente du générateur et du vérifieur, température 0, effort de raisonnement `low` par défaut.
- **Entrée** (prompt `blind.md`) : l'énoncé, le type, les options **mélangées** et les passages vus par le vérifieur (passages cités et preuves top-3 par option, fusionnés dans l'ordre du document). Jamais la clé ni l'explication. L'ordre est tiré de `random.Random(f"{seed}:blind:{slot.id}:{attempt}")`, donc reproductible, et la position de la bonne réponse ne porte aucun signal.
- **Sortie** (`BlindSolution`) : chaque option, jugée défendable ou non, avec une justification. Chaque index affiché doit apparaître une seule fois, sinon la sortie est invalide.
- **Décision** : la question passe si aucune option hors de la clé n'est défendable. Que le solveur ne retrouve pas la bonne réponse ne la rejette pas : c'est le rôle du vérifieur. Une option hors clé défendable rejette la tentative avec `blind_defensible` ; la justification du solveur alimente la régénération.
- **Échecs d'appel** : délai dépassé (`timeout`) et erreur fournisseur (`upstream_error`) comptent comme les autres échecs de fournisseur (C-15) ; une sortie inutilisable donne `blind_output_invalid`. Dans les trois cas la tentative est rejetée et l'historique garde la candidate, pour que la régénération voie ce qui a été tenté.
- **Bornes** : l'appel est borné par `min(blind_timeout_s, temps restant)` et le nœud par la même `TimeoutPolicy` que les autres appels LLM ; il compte dans le budget de tentatives et l'échéance du créneau, et son coût est étiqueté `task:blind`.
- **Rapport** : `GenerationReport.blind_check` compte les questions contrôlées (`checked`), rejetées (`rejected`) et les appels en échec (`failed`) ; `models.blind` nomme le modèle.
- **Mesuré** : `evals/results/UNDETERMINED.md` (choix de la règle) et `evals/results/bench-v1/RULE_B.md` (run `dev` de la v0.18 : rejet au premier passage de 34 % à 21 %, coût par question livrée −0,0006 $, 37 appels du solveur pour 230 vérifications, 1 refus, aucun délai dépassé).

### 9.4 Doublons

Au moment de l'acceptation, le collecteur compare l'embedding de « énoncé + bonnes réponses » aux questions déjà acceptées. Une similarité cosinus ≥ 0,92 *(choix par défaut, calibré en itération 1)* rejette la question avec le motif `duplicate`, ce qui déclenche une régénération.

**Contrôle au mieux (v0.37, C-44)** : l'appel d'embeddings du contrôle a son propre délai, 10 s, ou le temps restant avant l'échéance s'il est plus court. S'il expire ou échoue (erreur du fournisseur, limite de crédit), la question, déjà vérifiée, est acceptée sans contrôle : le log `duplicate_check_skipped` nomme le slot et le type d'erreur, et le rapport porte l'avertissement `duplicate_check_skipped`. Une limite de crédit est quand même enregistrée, pour qu'aucune tentative ne parte après elle. Avant, un appel bloqué n'était arrêté que par le filet de l'échéance dure, qui coupe tout le graphe et perd le détail du rapport, et une erreur rejetait la question pour relancer une génération payante.

### 9.5 Assemblage (`assemble.py`)

- Les questions acceptées sont triées dans l'ordre du document (position de leur première citation) et numérotées `q-01`, `q-02`…
- **Mention de réponses multiples (F-37)** : pour une question `multiple`, l'assemblage ajoute à l'énoncé une mention normalisée dans la langue du quiz (« (plusieurs réponses possibles) » / « (select all that apply) »). Le générateur a pour consigne de ne pas l'écrire lui-même. C'est déterministe, homogène d'une question à l'autre, et cela n'occupe pas le vérifieur *(C-11)*.
- La couverture du rapport est calculée selon la définition du PRD (§10.1), avec N = questions livrées et les décalages de **toutes** les citations de chaque question (v0.3 ; la première version ne regardait que la première citation). L'ordre des questions suit toujours leur première citation.
- Le rapport renseigne `first_pass_rejections` (créneaux initiaux dont la première tentative a échoué), `models.embeddings` et `partial_reason`. Ordre de décision de `partial_reason` : limite de crédit atteinte → `credit_limit_reached` ; sinon échéance expirée, ou temps restant inférieur à `min_attempt_s` → `deadline_exceeded` ; sinon `budget_exhausted`. Il n'est posé que si `delivered < requested`.
- Limite de crédit : `CreditLimitReached` n'est pas rejouable. Le créneau s'arrête aussitôt et le run entier cesse de lancer des tentatives. Zéro question livrée → 503 `credit_limit_reached` (avant la règle de majorité fournisseur) ; sinon quiz partiel avec l'avertissement `credit_limit_reached`.
- **Mélange des options (v0.10)** : le générateur place presque toujours la bonne réponse en tête (63 % des questions à réponse unique en position A sur les résultats versionnés). Après la vérification, l'assemblage permute donc les options de chaque question avec `random.Random(f"{seed}:options:{slot.id}")` : même seed et même créneau donnent toujours le même ordre, quel que soit l'ordre d'acceptation. `correct_indices` et les `supports_options` de chaque citation sont renumérotés et retriés ; le reste (énoncé, texte des options, explication, citations) est inchangé. Le vérifieur voit les options avant le mélange, ce qui garde les évals comparables, et l'explication désigne les options par leur contenu, jamais par une lettre, donc le mélange ne la fausse pas. Le biais de longueur n'est pas corrigé ici, seulement mesuré dans les évals.

---

## 10. Accès aux modèles

### 10.1 Port et implémentation

```python
class StructuredModel(Protocol):
    async def ainvoke(self, messages: list[BaseMessage], schema: type[T], *,
                      task: Task, timeout_s: float) -> T: ...
```

- **Implémentation** : `ChatOpenRouter(model=…, temperature=…, max_retries=2, openrouter_provider={...})` puis `.with_structured_output(schema, method="json_schema", include_raw=True)`. `include_raw` distingue une erreur de parsing (lève `ModelOutputError`, comptée comme tentative échouée) d'une erreur réseau.
- **Tests** : `ScriptedStructuredModel` renvoie des objets prédéfinis par tâche. Les tests du graphe n'appellent donc jamais de vrai modèle (N-22) *(C-6)*.
- Chaque appel porte les tags LangChain `task:<nom>` et `slot:<id>`, que lisent le `CostTracker` et LangSmith.
- L'adaptateur accepte un paramètre optionnel `callbacks` (hors protocole `StructuredModel`), que `smoke_model` et le juge d'évaluation utilisent pour attacher un `CostTracker`. `smoke_model` est le contrôle de fumée d'un modèle : un appel réel en sortie structurée, dont la réponse doit être analysable.
- Un délai dépassé dans l'adaptateur remonte comme `TimeoutError` (et non `UpstreamUnavailable`), pour que le graphe le distingue d'une erreur fournisseur dans le rapport, tout en le comptant comme un échec fournisseur pour Q-5, sauf quand l'échéance l'a coupé (§7.4).
- Toute autre exception de l'appel devient une erreur métier, pour qu'un appel raté coûte une tentative et non la requête entière : toute erreur HTTP d'OpenRouter donne `UpstreamUnavailable` (sauf la limite de crédit : 402, ou 403 dont le message nomme une limite de clé ou de crédit, §5.1 → `CreditLimitReached`), de même que l'absence de réponse, les erreurs de transport et toute exception inattendue (par exemple le `ValueError` de `langchain_openrouter` quand OpenRouter répond 200 avec un champ `error` ou sans `choices`). Seules les erreurs de programmation (`ImportError`, `NameError`, `NotImplementedError`, `AssertionError`) remontent telles quelles. Le log `model_call_failed` ne garde que le type de l'exception, jamais son message.

### 10.2 Routage par tâche (F-25)

| Tâche | Usage | Modèle par défaut *(benchmark du 2026-12-02, `evals/results/BENCHMARK.md`)* | Prix OpenRouter (entrée/sortie, $/M tokens) |
|---|---|---|---|
| `generation` | QCM candidats | `anthropic/claude-haiku-5.5` | 0,10 / 0,50 |
| `verification` | verdicts | `openai/gpt-oss-120b` (raisonnement obligatoire, effort `medium` par défaut ; `openai/gpt-6-luna` jusqu'au 2026-12-02) | 0,03 / 0,19 (relevé le 2026-12-02) |
| `embeddings` | index, preuves, doublons | `openai/text-embedding-3-small` | 0,02 |
| `blind` (v0.18) | contrôle à l'aveugle des options indéterminables (§9.3), appelé seulement dans ce cas | `deepseek/deepseek-v4-flash-0731` (effort `low`, température 0) | 0,0003 à 0,0004 $ par appel mesurés (`evals/results/UNDETERMINED.md`) |
| `judge` (évaluation uniquement) | notation hors production | `google/gemini-4-hydrogen` | 1,50 / 7,50 |
| `ocr` (v0.27) | transcription des pages PDF sans texte exploitable (F-35), appelé seulement pour elles | `google/gemini-3.1-flash-lite` (température 0, sortie plafonnée à 8 000 jetons ; mesure du 2026-12-04, `evals/results/OCR.md`, C-36) | 0,25 / 1,50 ; environ 0,0015 $ par page de livre dense, 0,0013 $ par page de cours |

Le plan de couverture étant déterministe (C-5), il n'a pas de modèle (le PRD est mis à jour en conséquence).

### 10.3 Validation au démarrage (`catalog.py`)

Au démarrage, le catalogue `GET /api/v1/models` (public) est chargé une fois. Pour chaque tâche, on vérifie que :
- le modèle existe ;
- il prend en charge `structured_outputs`, et pour l'OCR l'entrée image (`architecture.input_modalities` contient `image`) ; le modèle d'OCR n'est contrôlé que si l'OCR est activé (`QUIZTONIC_OCR__ENABLED`) ;
- le générateur et le vérifieur ont des préfixes de fournisseur différents, et le solveur à l'aveugle (`blind`) un préfixe différent des deux, sauf `QUIZTONIC_ALLOW_SAME_FAMILY=true` (dérogation consignée dans le rapport) ;
- l'effort de raisonnement demandé (`QUIZTONIC_REASONING__<TÂCHE>`) fait partie de ceux que le modèle annonce.

Si OpenRouter est injoignable au démarrage, l'application démarre mais `/v1/ready` renvoie 503 jusqu'à ce que la validation réussisse. Cette route est publique : sa réponse dit seulement que le contrôle échoue, et les raisons (identifiants de modèles, erreur du fournisseur) vont dans le journal du serveur (`catalog_check_failed`), que `make demo` affiche en cas d'échec.

### 10.4 Politique de données (N-26)

Le paramètre `openrouter_provider={"data_collection": "deny"}` est envoyé par défaut ; `QUIZTONIC_OPENROUTER_ZDR=true` ajoute `"zdr": true`. Le même réglage s'applique aux embeddings.

---

## 11. Coûts et latence

### 11.1 Mesure (F-26)

- **`CostTracker`** : un `BaseCallbackHandler` LangChain, créé par requête. Dans `on_llm_end`, il lit `response_metadata["cost"]` (renseigné par `ChatOpenRouter` à partir de `usage.cost`) et `usage_metadata` (tokens), et agrège par tâche grâce au tag `task:*`. Les embeddings y écrivent directement (§5.1).
- Le rapport contient le coût total et par tâche, les tokens, et `cost.complete: false`, avec l'avertissement `cost_incomplete`, si un appel n'a pas renvoyé de coût ou a été **coupé par un délai** : LangChain n'envoie alors ni fin ni erreur, mais le fournisseur peut facturer l'appel. Le `CostTracker` compte donc tout appel commencé et jamais terminé, avec un coût inconnu ; le total devient un minimum. Une erreur HTTP n'est pas facturée et n'est pas comptée. `by_task.<tâche>.estimated: true` signale un coût estimé (§5.1). L'OCR (v0.27) est une tâche comme les autres : `by_task["ocr"]`, et `models["ocr"]` seulement quand des pages ont été envoyées à la vision.
- **Clé fournisseur (BYOK)** : quand l'opérateur fait passer un modèle par sa propre clé de fournisseur sur OpenRouter, `cost` ne contient que les frais d'OpenRouter (0 dans son quota gratuit), et le fournisseur facture directement `cost_details.upstream_inference_cost`. Sur un appel normal, ce champ est aussi présent mais déjà inclus dans `cost` (les deux sont égaux). Le `CostTracker` ajoute donc l'`upstream_inference_cost` au coût seulement quand il dépasse `cost` (`openrouter_call_cost`), et le rapport donne cette part dans `cost.provider_billed_usd`. La documentation OpenRouter ne fixe pas cette règle explicitement : elle a été établie sur des appels réels le 2026-12-02 (Haiku via une clé Anthropic : `cost` = 0, `upstream_inference_cost` = 3,8e-06 ; `gpt-oss-120b` sans clé : les deux à 8,51e-06).
- **Cache des réponses des mesures (v0.21, C-30)** : les commandes `quality run`, `quality baseline` et `quality baseline-judge` (avant la v0.28 : `eval`, `benchmark` et `bench run`) rejouent les appels de modèle identiques depuis `.cache/quiztonic/llm.sqlite`, avec leur coût et leur durée enregistrés. Le coût rejoué passe par les mêmes callbacks, donc le rapport garde le **coût produit** (ce que la mesure aurait coûté sans cache) ; il donne à côté la **dépense réelle** du run et la part d'appels rejoués. L'API et le service n'ont jamais de cache.
- **LangSmith** : le coût réel par tâche et le coût total sont écrits dans les métadonnées du run racine. La colonne de coût native de LangSmith, calculée à partir de ses propres tables de prix, n'est qu'indicative pour les modèles OpenRouter *(C-7)*.

### 11.2 Estimation pour le quiz de référence (10 questions, 30 pages)

Hypothèses : environ 19 000 tokens de document ; 13 générations (30 % de régénérations) ; environ 5 000 tokens d'entrée et 700 de sortie par génération ; environ 5 000 tokens d'entrée et 600 de sortie par vérification.

| Poste | Tokens (entrée / sortie) | Coût avec les modèles MVP |
|---|---|---|
| Embeddings (index et requêtes) | ~25 000 | 0,0005 $ |
| Génération | 65 000 / 9 000 | 0,011 $ |
| Vérification | 65 000 / 8 000 | 0,011 $ |
| **Total** | | **≈ 0,02 $** |

Avec un modèle de milieu de gamme (2 / 10 $ par million de tokens) pour la génération et la vérification, le même quiz coûterait environ 0,44 $. Seuls des modèles légers sont donc envisageables. C'est un argument central pour le README.

Le PRD 0.8 ne fixe plus de cible de coût chiffrée : la configuration par défaut est celle du meilleur rapport prix/qualité mesuré par le benchmark (F-38), avec la fidélité et la clé exacte comme limites dures. Les modèles du MVP coûtent environ 0,0029 $ par question livrée sur la suite `mini` ; la vérification par `gpt-6-luna` en représente 0,0012 à 0,0014 $ (`evals/results/BENCHMARK.md`).

### 11.3 Latence estimée

Un aller-retour génération plus vérification prend 10 à 20 s sur un modèle léger. Avec 8 slots en parallèle, la première vague d'un quiz de 10 questions dure 20 à 45 s, et une vague de remplacements ajoute 15 à 45 s. La cible p95 ≤ 90 s (N-7) paraît tenable ; elle sera mesurée dès le MVP. Si le p95 dépasse la cible, le levier prévu est le **remplacement en continu** : un slot qui abandonne lance aussitôt son remplacement, au lieu d'attendre la fin de la vague *(C-8)*.

---

## 12. API REST

### 12.1 Endpoints

| Méthode et chemin | Corps | Rôle |
|---|---|---|
| `POST /v1/quizzes` | `application/json` : `{source, options}` | Génération depuis du texte, du Markdown ou une page web par son adresse (v0.35, §4.8) |
| `POST /v1/quizzes/from-file` | `multipart/form-data` : `file`, `options` (JSON) | Génération depuis un fichier : PDF, Word (DOCX), PowerPoint (PPTX), image PNG, JPEG ou WebP, Markdown ou texte (§4.7) |
| `GET /v1/health` | — | Vivacité |
| `GET /v1/ready` | — | Configuration validée, catalogue OpenRouter chargé |
| `GET /docs`, `GET /openapi.json` | — | Documentation |

Deux endpoints plutôt qu'un seul multipart polyvalent : le JSON reste naturel pour le texte et les URL, l'upload binaire évite l'encodage base64 (+33 %), et les deux renvoient exactement le même schéma *(C-9)*. En P1, les flashcards suivront le même modèle (`/v1/flashcards`, `/v1/flashcards/from-file`).

`create_app(settings=None, *, service=None, catalog=None)` permet d'injecter un service et un moniteur de catalogue de test. Le câblage réel (clients httpx, catalogue, modèles, embeddings) vit dans `wiring.py` et est partagé avec la CLI d'évaluation.

`BodyLimitMiddleware` borne le corps de requête en enveloppant `receive`, donc aussi pour les corps en transfert fractionné (sans `Content-Length`) : 413 `payload_too_large` au-delà de `max_file_mb` + 1 Mio (enveloppe multipart) pour l'upload, et de `max_chars` × 6 + 64 Kio pour le JSON.

Les handlers sont `async` et l'exécution est synchrone pour le client (D1). Uvicorn tourne avec un seul processus : les compteurs de limitation (P1) sont en mémoire, et la concurrence vient d'asyncio.

### 12.2 Requête

```json
{
  "source": { "type": "markdown", "text": "# Photosynthèse\n..." },
  "options": {
    "count": 10,
    "difficulty": { "easy": 3, "medium": 5, "hard": 2 },
    "types": { "single": 7, "multiple": 3 },
    "focus": { "sections": ["Phase claire"] },
    "language": null,
    "seed": null
  }
}
```

`source` est une union discriminée par `type` : `plain` ou `markdown` avec `text`, ou `url` avec `url` (v0.35, 2 048 caractères au plus, §4.8). Une erreur de validation nomme la variante dans son emplacement (`body.source.markdown.format`).

Les distributions acceptent des nombres (somme = `count`) ou des proportions (somme = 1, arrondi par la méthode du plus fort reste). `focus` accepte `pages: {from, to}` pour un PDF ou `sections: [...]` pour du Markdown.

Les champs inconnus sont refusés à tous les niveaux (`source`, `options`, `focus`, `pages`), y compris dans le champ `options` de l'upload : 422 `validation_error` qui nomme le champ sans reprendre sa valeur (N-14). Le schéma OpenAPI le déclare (`additionalProperties: false`).

### 12.3 Réponse (200)

```json
{
  "quiz": {
    "language": "fr",
    "questions": [
      {
        "id": "q-01",
        "type": "multiple",
        "difficulty": "medium",
        "stem": "Quels éléments sont produits pendant la phase claire ? (plusieurs réponses possibles)",
        "options": ["ATP", "Glucose", "NADPH", "CO2"],
        "correct_indices": [0, 2],
        "explanation": "...",
        "citations": [
          { "passage_id": "p-0012", "page": 4, "char_start": 10234, "char_end": 10391,
            "quote": "...", "origin": "text_layer", "supports_options": [0, 2] }
        ]
      }
    ]
  },
  "report": {
    "requested": 10, "delivered": 10,
    "by_type": { "single": 7, "multiple": 3 },
    "by_difficulty": { "easy": 3, "medium": 5, "hard": 2 },
    "attempts": 13, "regenerations": 3, "replacements": 0, "first_pass_rejections": 3,
    "rejections": { "citation_not_found": 1, "key_exact": 1, "blind_defensible": 1 },
    "blind_check": { "checked": 2, "rejected": 1, "failed": 0 },
    "coverage": 0.9,
    "cost": { "total_usd": 0.0222, "complete": true,
              "by_task": { "generation": 0.0108, "verification": 0.0101, "embeddings": 0.0005,
                           "blind": 0.0008 } },
    "latency_ms": 41250,
    "models": { "generation": "anthropic/claude-haiku-5.5", "verification": "openai/gpt-oss-120b",
                "embeddings": "openai/text-embedding-3-small",
                "blind": "deepseek/deepseek-v4-flash-0731" },
    "seed": 81723, "partial_reason": null,
    "warnings": [], "skipped_pages": [], "damaged_pages": [], "ocr_pages": [], "ocr_failed_pages": [],
    "request_id": "req_…", "trace_id": "…"
  }
}
```

`blind_check` (v0.18) compte les questions passées au contrôle à l'aveugle (`checked`), celles qu'il a rejetées (`rejected`, égal à `rejections.blind_defensible`) et ses appels en échec (`failed`) ; tout est à zéro quand aucune option n'est restée indéterminable.

Les avertissements sont des codes stables : `pages_skipped`, `text_layer_damaged`, `pages_ocr_failed`, `language_unsupported`, `credit_limit_reached`, `cost_incomplete` (§11.1), `html_converted` (HTML collé dans le champ texte et converti, v0.35, §4.7), `duplicate_check_skipped` (au moins une question acceptée sans contrôle de doublon, parce que son appel d'embeddings a expiré ou échoué, v0.37, §9.4). `skipped_pages`, `damaged_pages`, `ocr_pages` (pages lues par OCR) et `ocr_failed_pages` (pages dont l'OCR a échoué ou n'a pas fini dans son budget) donnent les numéros des pages PDF concernées (§4.2) ; ils sont vides pour du texte. Une citation tirée d'une page lue par OCR porte `"origin": "ocr"`. Une citation d'une page web porte son adresse (`"url"`, v0.35), `null` pour toute autre source.

### 12.4 Erreurs (F-19, RFC 9457)

Réponse `application/problem+json` avec `type` (`urn:quiztonic:problem:<code>`), `title`, `status`, `detail`, `instance` (`request_id`) et une extension `code`. Le schéma OpenAPI déclare chaque réponse 4xx et 5xx avec ce type de média (`problems.py` corrige ce que FastAPI range sous `application/json`), et chaque route ne déclare que les erreurs qu'elle peut renvoyer : la 415 vaut pour l'upload et pour une adresse qui mène à autre chose qu'une page HTML ; 502 et 504 n'existent que pour la route JSON, qui lit les pages web (v0.35).

| HTTP | `code` |
|---|---|
| 400 | `invalid_request` (corps JSON, ou champ `options` de l'upload, qui n'est pas du JSON analysable ; un JSON analysable mais non conforme reste une 422 `validation_error`) |
| 401 | `unauthorized` |
| 404 | `not_found` (aucun endpoint à ce chemin) |
| 405 | `method_not_allowed` (avec l'en-tête `Allow`) |
| 413 | `payload_too_large` (fichier, archive DOCX ou PPTX au-delà de ses plafonds, image au-delà de 50 Mpx, images des slides à lire au-delà de 250 millions de pixels en tout, §4.6, ou page web au-delà de 5 Mo après décompression, §4.8), `too_many_pages` (pages du PDF, slides, ou pages à lire par OCR au-delà de leur plafond), `document_too_long` |
| 415 | `unsupported_media_type` (format non accepté : le message nomme le format reconnu, ou dit pourquoi le texte est refusé, puis liste les formats acceptés et renvoie aussi le texte et le Markdown vers `POST /v1/quizzes`, §4.7 ; adresse qui mène à un PDF, avec l'invitation à l'envoyer en upload, ou à un autre fichier que du HTML, §4.8) |
| 422 | `validation_error`, `document_too_short` (pour une page web, le message ajoute qu'une page construite par JavaScript n'est pas lue et dit quoi envoyer, §4.8), `url_not_allowed` (adresse refusée par les contrôles anti-SSRF, nom inconnu compris, sans dire pourquoi, ou lecture des pages web désactivée, v0.35, §4.8), `pdf_no_text_layer` (aucune page lisible, ou trop peu de texte parce que des pages ont leur contenu hors de la couche texte et que l'OCR est désactivé, n'a rien lu ou a échoué, ou plus de la moitié des pages qui portent du texte perdues par l'OCR ; le message nomme les pages et leur cause, §4.2), `pdf_unreadable`, `document_unreadable` (DOCX, PPTX ou image abîmé ou tronqué, ou paquet Office construit d'une façon refusée par sécurité : archive imbriquée, chemin absolu ou en `..`, DTD ou entité, §4.7 ; HTML d'une page web ou collé que le décodage ou l'extracteur ne sait pas lire, v0.35, §4.8), `no_text_detected` (aucune slide d'un PPTX n'a de texte lisible, ou image sans texte lisible parce que l'OCR est désactivé, n'a rien lu ou a échoué, v0.34, §4.7), `focus_empty`, `no_valid_question` |
| 429 | `rate_limited` (P1, avec `Retry-After`) |
| 502 | `url_fetch_failed` (page web : serveur injoignable, réponse autre que 2xx, redirection sans cible ou en trop, compression inconnue, v0.35) |
| 503 | `upstream_unavailable` (OpenRouter injoignable, ou aucune question validée à cause d'erreurs fournisseur), `credit_limit_reached` (HTTP 402, ou 403 dont le message nomme une limite de clé ou de crédit, §5.1) |
| 504 | `url_timeout` (page web pas arrivée dans sa limite de temps totale, 10 s, v0.35) |

Q-5 est tranchée ainsi : aucune question validée → 422 `no_valid_question` si toutes les tentatives ont abouti mais ont été rejetées (contenu en cause), 503 `upstream_unavailable` si la majorité des tentatives ont échoué sur des erreurs d'OpenRouter. Un appel coupé par l'échéance, ou qui n'est pas parti parce qu'elle était passée, n'est pas une erreur d'OpenRouter ; une indexation trop lente pour laisser le temps d'une tentative donne une 503 (§7.4, v0.37).

Un `detail` qui reprend une valeur envoyée par le client (les sections demandées de `focus_empty`) remplace un demi-caractère isolé (échappement JSON `\ud800`, qu'UTF-8 ne sait pas coder) par U+FFFD, comme dans le texte du document (§4.3), au lieu d'échouer en 500 (v0.37). Une erreur inattendue donne une 500 `internal_error` au message générique, journalisée une seule fois (`unhandled_exception`, §14).

Toute réponse porte `X-Request-ID`. Dès qu'une route de quiz a généré le `trace_id`, la réponse porte aussi `X-Trace-ID`, **y compris en erreur** (422, 503, 500) : l'intégrateur peut citer la trace d'un échec. Une erreur de validation, levée avant la route, n'en a pas. Avec CORS, ces deux en-têtes sont exposés au navigateur (`expose_headers`).

### 12.5 Authentification (F-22)

- En-tête `Authorization: Bearer <clé>` (schéma `HTTPBearer`, visible dans OpenAPI).
- `QUIZTONIC_API_KEY_HASHES` contient les **empreintes SHA-256** des clés, séparées par des virgules : aucune clé en clair dans la configuration. `quiztonic hash-key` génère une clé aléatoire et son empreinte.
- Au démarrage, chaque empreinte doit être un SHA-256 hexadécimal (64 caractères, ramenés en minuscules), sinon la configuration est refusée sans citer la valeur fautive.
- Vérification : SHA-256 de la clé présentée, comparé à chaque empreinte avec `hmac.compare_digest`. Identifiant de clé pour les logs et les traces : les 8 premiers caractères de l'empreinte.

---

## 13. Configuration

`pydantic-settings`, préfixe `QUIZTONIC_`, imbrication par `__`. Les noms standards des outils tiers sont conservés.

Un nom inconnu sous un groupe connu (`QUIZTONIC_MODELS__GENERATON`) arrête le démarrage au lieu de laisser la valeur par défaut en place (v0.37) : chaque groupe de réglages refuse les clés inconnues (`extra="forbid"`, le mécanisme de pydantic-settings pour les modèles imbriqués), dans l'environnement comme dans `.env`. Un nom de groupe mal écrit (`QUIZTONIC_MODLES__GENERATION`), comme tout nom inconnu de premier niveau, ne correspond à aucun champ et reste ignoré, ce que pydantic-settings documente. Un test vérifie que chaque ligne de `.env.example` nomme un vrai réglage.

| Variable | Défaut | Rôle |
|---|---|---|
| `OPENROUTER_API_KEY` | — (requis) | Clé OpenRouter |
| `QUIZTONIC_API_KEY_HASHES` | — (requis) | Empreintes des clés client |
| `QUIZTONIC_MODELS__GENERATION`, `__VERIFICATION`, `__EMBEDDINGS`, `__JUDGE`, `__BLIND`, `__OCR` | voir §10.2 | Routage par tâche |
| `QUIZTONIC_REASONING__GENERATION`, `__VERIFICATION`, `__JUDGE`, `__BLIND`, `__OCR` | vide (défaut du modèle), sauf `__BLIND` : `low` | Effort de raisonnement OpenRouter (`none` … `max`), validé contre le catalogue ; une valeur vide revient au défaut du modèle |
| `QUIZTONIC_OCR__ENABLED` | `true` | OCR des pages PDF sans texte exploitable (F-35, §4.2) ; `false` revient à l'extraction de la couche texte seule, et le modèle d'OCR n'est plus contrôlé au démarrage |
| `QUIZTONIC_OCR__BUDGET_S`, `__MAX_CONCURRENCY`, `__SIDE_PX`, `__MAX_OUTPUT_TOKENS` | `25`, `10`, `1754`, `8000` | Budget de temps de toute la phase d'OCR (borné par l'échéance), pages en parallèle, plus grand côté d'une page rendue en pixels (512 à 3 000), sortie maximale d'un appel |
| `QUIZTONIC_ALLOW_SAME_FAMILY` | `false` | Dérogation D7 (couvre aussi la famille du solveur à l'aveugle) |
| `QUIZTONIC_OPENROUTER_DATA_COLLECTION` / `_ZDR` | `deny` / `false` | Politique de données |
| `QUIZTONIC_GENERATION__DEADLINE_S` | `120` | Échéance serveur |
| `QUIZTONIC_GENERATION__ATTEMPT_BUDGET_FACTOR` | `2.0` | Budget = facteur × N |
| `QUIZTONIC_GENERATION__MAX_REGENERATIONS` | `2` | Par question |
| `QUIZTONIC_GENERATION__MAX_CONCURRENCY` | `10` | Tâches parallèles du graphe |
| `QUIZTONIC_GENERATION__LLM_TIMEOUT_S` | `60` | Délai d'un appel de génération ou de vérification, borné aussi par l'échéance |
| `QUIZTONIC_GENERATION__MIN_ATTEMPT_S` | `15` | Temps restant minimal pour lancer une tentative (§7.3) |
| `QUIZTONIC_GENERATION__BLIND_TIMEOUT_S` | `60` | Délai d'un appel du solveur à l'aveugle (§9.3), borné aussi par l'échéance |
| `QUIZTONIC_GENERATION__PROMPT_CACHE` | `true` | Marque les consignes système de la génération comme point de cache du fournisseur (C-38, §8.1) |
| `QUIZTONIC_GENERATION__BATCH_SIZE` | `1` | Au-delà de 1, premières tentatives de la vague initiale écrites par groupes de cette taille, en un appel par groupe (C-38, §8.1) ; 1 à 10 |
| `QUIZTONIC_GENERATION__EASY_DISTRACTORS` | `false` | Ajoute aux consignes de génération la règle des mauvaises réponses prises dans le document pour les questions faciles (C-43, §8.1) |
| `QUIZTONIC_GENERATION__KEY_LENGTH_CHECK` | `false` | Pré-contrôle `length_cue` : refuse une question à réponse unique dont la bonne réponse est nettement la plus longue (C-43, §9.1) |
| `QUIZTONIC_LIMITS__MAX_FILE_MB`, `__MAX_PAGES`, `__MAX_CHARS`, `__MIN_CHARS`, `__MAX_OCR_PAGES` | `20`, `100`, `250000`, `500`, `30` | Plafonds |
| `QUIZTONIC_LIMITS__MAX_ARCHIVE_ENTRIES`, `__MAX_ARCHIVE_MB`, `__MAX_ARCHIVE_RATIO` | `2000`, `100`, `100` | Plafonds d'une archive DOCX ou PPTX : entrées, mégaoctets décompressés, taux de compression d'une entrée de plus de 1 Mio (§4.6, §4.7) |
| `QUIZTONIC_WEB__ENABLED`, `__MAX_MB`, `__TIMEOUT_S`, `__MAX_REDIRECTS` | `true`, `5`, `10`, `3` | Pages web par adresse (F-6, §4.8) : interrupteur (`false` : 422 `url_not_allowed`), mégaoctets lus après décompression (1 à 20), limite de temps totale en secondes (60 au plus), redirections suivies (0 à 10) |
| `QUIZTONIC_CORS_ORIGINS` | vide | CORS (F-12) |
| `QUIZTONIC_DEMO_ENABLED` | `true` | Page de test `GET /demo` (et redirection de `/`) |
| `QUIZTONIC_LOG_FORMAT` | `auto` | Rendu des logs : `auto` (lignes lisibles si stdout est un terminal, JSON sinon), `console` ou `json` (§14) |
| `LANGSMITH_TRACING`, `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT`, `LANGSMITH_ENDPOINT` | — | Traçage (région UE possible ; la clé doit appartenir à la région du point d'accès) |

Les réglages sont bornés au démarrage : durées et facteur de budget > 0, concurrence et plafonds ≥ 1, `MAX_REGENERATIONS`, `MIN_ATTEMPT_S` et `MIN_CHARS` ≥ 0, `MIN_CHARS` ≤ `MAX_CHARS`. Le SDK LangSmith ne lit que les variables d'environnement : hors Docker, `.env` est chargé par `uv run --env-file .env` (cibles `make run`, `make demo` et `make quality-*`). Une variable déjà présente dans l'environnement l'emporte sur `.env`, dans uv comme dans pydantic-settings : `start_demo.sh` s'en sert pour remplacer les empreintes de clés par celle d'une clé éphémère.

---

## 14. Observabilité

- **Trace** : le run racine est une méthode de `QuizService` décorée `@traceable(name="quiz_generation")`, appelée avec `langsmith_extra={"run_id": trace_id}`. Le `trace_id` est un UUID v7 (`uuid.uuid7()`, natif en Python 3.14, recommandé par LangSmith) généré par l'API : on peut le renvoyer à l'intégrateur sans attendre LangSmith. Le graphe LangGraph s'exécute comme enfant de ce run, et le coût réel est ajouté aux métadonnées du run racine via `get_current_run_tree()` en fin de génération. Métadonnées (N-18) : `request_id`, `api_key_id`, `document_fingerprint`, options, modèles, `seed`, version de l'application, version des prompts (empreinte du fichier de gabarit), version de la rubrique de difficulté (`rubric_version()`, partagée par les prompts du générateur, du vérifieur et du juge) et réglages de raisonnement par tâche (`reasoning`, C-17).
- **Structure** visible dans LangSmith : ingestion (avec un run enfant `ocr` quand des pages passent par la vision, qui contient leurs appels de modèle et ne résume que les numéros de pages lues, vides et en échec) et indexation (fonctions `@traceable`), puis `plan`, et un sous-arbre par slot (`generate` → `precheck` → `verify`…) avec les appels de modèles. Les runs d'ingestion et d'indexation masquent leurs entrées et résument leurs sorties (`process_outputs` : type de source, tailles, langue et empreinte ; nombre de passages et dimension des vecteurs) : le texte complet du document n'y figure jamais.
- **Une trace par quiz, et rien d'autre (v0.20, C-29)** :
  - *API* (`make run`, `make demo`, Docker) : le traçage suit `LANGSMITH_TRACING`, comme avant. Une génération donne exactement un run racine, `quiz_generation`, dont le `run_id` est le `trace_id`. Tout le reste est dedans : ingestion, indexation, graphe, et chaque appel de modèle (génération, vérification, contrôle à l'aveugle, régénérations, vagues de remplacement), y compris quand la génération échoue. Le contrôle du catalogue au démarrage, `/v1/ready` et les embeddings sont de simples requêtes HTTP : ils n'envoient aucun run. Les tests le vérifient hors ligne, avec un client LangSmith en mémoire et des modèles de test appelés par un runnable LangChain comme l'adaptateur OpenRouter (`tests/unit/test_tracing.py`, `tests/api/test_tracing.py`).
  - *CLI* : aucune commande ne trace par défaut, même avec `LANGSMITH_TRACING=true`, que les cibles `make` chargent depuis `.env`. Le callback racine de Typer ouvre `tracing_context(enabled=False)` pour toute la commande (`quiztonic/cli/tracing.py`) : le traceur automatique de LangChain lit ce contexte avant l'environnement, et le cache du SDK rendrait une variable d'environnement posée au démarrage peu fiable. `--langsmith` réactive le traçage pour la commande et exige `LANGSMITH_API_KEY` (sinon erreur d'usage) ; `--no-langsmith` reste accepté et ne fait rien. Commandes concernées : `eval`, `benchmark`, `bench run`, `replay-verifier`, `answer-check`, `ocr-check`, `blind-solve`, `bench judge-calibrate`, `bench annotate-llm` et `bench belebele` ; `retrieval-check` n'appelle que les embeddings, qui ne produisent pas de run. Le diagnostic `python -m quiztonic.smoke` ne trace jamais.
  - *Avec `--langsmith`* : une trace par document pour les évaluations et le benchmark (`eval_document`, qui contient `quiz_generation` et un run `judge` avec les appels du juge) ; une trace par commande pour les rejeux et les annotations (racine au nom de la commande, entrées réduites au modèle et aux noms de fichiers). Une trace de commande peut compter des milliers d'appels : `--langsmith` sert à examiner un petit run.
  - *Pourquoi* : en novembre, 4 901 traces racines, dont 92 quiz ; le reste était des appels de modèle isolés des outils de rejeu (3 740 pour `replay-verifier`, 589 pour `answer-check`, 372 pour `blind-solve`, 107 pour le juge). Le quota mensuel de l'offre gratuite (environ 5 000 traces) a été épuisé le 2026-12-02, et plus aucun quiz n'était tracé.
- **Logs** : structlog en JSON sur stdout (Docker, fichiers, collecteurs), ou en lignes alignées et colorées quand stdout est un terminal, comme le recommande la documentation de structlog ; `QUIZTONIC_LOG_FORMAT` force l'un ou l'autre (`start_demo.sh` force `console` pour un journal relu dans le terminal) et `NO_COLOR` retire les couleurs. Chaque ligne porte `request_id` (lié par le middleware) et `trace_id` (lié par la route de quiz dès qu'il est généré) via `contextvars` : toutes les lignes suivantes de la requête, journal d'accès compris, portent les deux. Un événement par requête (`quiz_generated` : statut, latence, coût, livrées/demandées), un par phase d'OCR (`ocr_finished` : pages envoyées, lues, vides, en échec, budget, durée, coût ; `ocr_page_failed` par page en échec avec son code, `ocr_budget_exhausted`) et un par slot terminé (`slot_finished` : identifiant, zone, difficulté, type, remplaçant de, statut, tentatives, codes d'échec, erreurs fournisseur), pour diagnostiquer un quiz partiel sans trace. Uvicorn tourne avec `--no-access-log` : le journal d'accès JSON est celui de l'application ; `/v1/health`, interrogé par le healthcheck toutes les 30 s, n'y figure pas. Une erreur 500 n'y figure qu'une fois, en JSON avec ses deux identifiants (v0.37) : le middleware de requête la journalise et répond lui-même, au lieu de la laisser remonter jusqu'à `ServerErrorMiddleware`, que Starlette fait toujours relancer et qu'uvicorn écrivait alors une seconde fois en texte brut sur plusieurs lignes. Jamais de contenu de document ni de clé (testé, N-19).
- **Masquage (F-31, P1)** : options de masquage des entrées et sorties du SDK LangSmith, activées par configuration.

---

## 15. Évaluation du MVP (N-27) et préparation de l'itération 1

> Depuis la v0.28 (*C-37*), les suites `mini`, `fiction` et `long`, `quiztonic eval` et `quiztonic benchmark` sont retirés : leurs documents sont, à l'octet près, dans le split `dev` du banc qualité (§15.1), et toute mesure passe par lui. Cette section garde l'historique de ces outils, l'évaluateur par document que le banc qualité réutilise et les outils qui relisent des runs enregistrés.

- **Jeu `mini`** (retiré en v0.28) : 4 documents originaux écrits pour le projet (CC0 ; 2 FR, 2 EN ; texte, Markdown, 2 PDF générés avec reportlab), décrits dans un `manifest.yaml` (chemin, licence, langue, options de quiz). Le corpus réel sous licence est celui de l'itération 1 (N-1).
- **Exécution** : l'évaluateur par document (`evals/runner.py`, que `quiztonic quality run` appelle pour chaque document d'un niveau ; jusqu'à la v0.27, `quiztonic eval --suite mini`) appelle directement `QuizService` (sans HTTP). Pour chaque document, il calcule :
  - les **métriques déterministes**, à partir des mêmes structures que le rapport : citations valides, Couverture@N, taux de livraison, rejet au premier passage, coût, latence ;
  - les **scores du juge** (`judge`), critère par critère, sur chaque question livrée ; depuis la v0.19, la clé exacte et la fidélité sont calibrées (C-28).
- **Instrumentation (C-18, C-19)** :
  - le JSON garde, pour chaque slot, l'historique des tentatives échouées (motifs et justifications, plus la question candidate quand la tentative est rejetée sur son contenu ; elle est absente quand un appel de modèle ou d'embeddings a échoué), ainsi que les questions livrées ;
  - le rapport ventile les rejets par motif et par difficulté, et donne le coût par question livrée et les tokens par tâche ;
  - depuis la v0.next (*C-new*), il donne aussi l'**ancrage** des bonnes réponses par difficulté (`evals/anchoring.py`, `totals.anchoring_by_difficulty`) : la part des questions livrées dont chaque bonne réponse a au moins la moitié de ses mots porteurs dans une de ses citations (mots d'au moins trois lettres hors mots outils, comparés sur leurs cinq premières lettres, et nombres ; la citation qui soutient l'option, sinon n'importe laquelle), et la part où tous y figurent. Une question facile reprend une phrase citée, une moyenne reformule. C'est un indicateur de difficulté, pas un contrôle : il ne repère pas les questions fausses. Les runs antérieurs se relisent avec un ancrage vide ;
  - `--repeat N` lance N runs à la suite (`…_r1` à `…_rN`) ; jusqu'à la v0.27, `eval` écrivait aussi une synthèse moyenne / min / max (`…_xN`), et `quality compare` agrège désormais les répétitions avec un intervalle. Un run unique varie d'environ 10 points sur le rejet au premier passage : on compare donc des séries de 3 runs.
- **Juge calibré en partie (v0.19, C-28)** : la configuration du juge mesurée contre la référence d'annotation (N-2, N-3) est épinglée dans `evals/report.py` (`CALIBRATED_JUDGE` : modèle, réglage de raisonnement, version de `judge.md`). Quand le run l'utilise, les rapports portent le bandeau « juge calibré pour la clé exacte et la fidélité des citations seulement » : ces deux taux sont des mesures, les trois autres critères restent indicatifs et ne sont pas un critère de sortie. Toute autre configuration du juge garde le bandeau « juge non calibré ». La clé exacte du juge suit la définition du PRD §10.1 (les options vraies d'après le document sont exactement la clé) : une bonne réponse indéterminable échoue, une mauvaise réponse indéterminable n'échoue pas. Les scores de clé exacte jugés avant le 2026-12-04 suivaient la règle stricte et ne se comparent pas aux suivants. Depuis la v0.21, le juge ne tourne qu'avec `--judge` (C-30) ; les rapports sans juge sont suffixés `_nojudge` pour ne jamais écraser une mesure jugée, et disent que le juge n'a pas tourné. Le hash de configuration inclut les versions de prompts et de la rubrique, et les réglages de raisonnement quand l'un d'eux est défini.
- **Dépense des mesures (v0.21, C-30)** : `quality run` (avant la v0.28 : `eval`, `benchmark` et `bench run`) appelle le juge seulement avec `--judge` (~0,024 $ par question) et rejouent les appels de modèle identiques depuis le cache des réponses (`--no-cache` pour tout payer). La clé du cache couvre le modèle, les messages complets, tous les paramètres de la requête (température, raisonnement, routage fournisseur) et le schéma de sortie structurée ; les embeddings sont rejoués de la même façon. Chaque run `k` d'une série `--repeat` a son propre espace, et chaque occurrence d'une requête identique dans un run son propre échantillon : relancer une configuration rejoue le run déjà enregistré (une copie, pas un nouvel échantillon, signalée par 100 % d'appels rejoués), et `--repeat 2` après un run unique ne paie que le run 2. Après un changement du seul vérifieur, une relance à graine égale rejoue toutes les premières générations et ne paie que la vérification (et ce qui en découle). Les rapports donnent le coût produit, la dépense réelle et le taux de rejeu ; la latence rejouée est la durée enregistrée de chaque appel. Le plafond de `bench run` porte sur la dépense réelle.
- **Sorties** : jusqu'à la v0.27, `evals/results/<date>_<config>.json` et `.md` (gardés comme historique) ; depuis, les runs du banc qualité, `evals/results/bench-v1/runs/` (§15.1). Ces fichiers versionnés sont la seule source de vérité. Depuis la v0.20 (C-29), plus aucune expérience LangSmith n'est envoyée : avant, `aevaluate` en envoyait une à chaque évaluation dès que `LANGSMITH_API_KEY` était défini (30 en novembre, sans servir à une décision). Les expériences déjà envoyées restent dans l'espace LangSmith.
- Le **benchmark des modèles** (F-38) fait varier un seul modèle à la fois ; depuis la v0.28, c'est un run du banc qualité par configuration (`QUIZTONIC_MODELS__<TÂCHE>=… quiztonic quality run`), comparé à la référence par `quality compare`. Sa métrique principale est le coût par question livrée, aux garde-fous de qualité, et l'effort de raisonnement y est une dimension par modèle (C-17).
- **Commandes du benchmark (F-38, C-21)** :
  - *Retirée en v0.28 (C-37), avec les suites qu'elle lançait :* `quiztonic benchmark --task generation|verification --candidates <fichier.toml> --budget-usd <plafond>` mesure chaque candidat du fichier TOML versionné (`evals/benchmark/<date>_<tâche>_<étape>.toml`, tables `[[generation]]` ou `[[verification]]`, avec `reasoning` facultatif) en lançant le runner d'évaluation avec le seul modèle de la tâche remplacé. Les candidats exclus par la règle de familles ou par l'indépendance du juge ne sont pas exécutés. Le plafond est obligatoire et vérifié avant chaque candidat : si la dépense cumulée plus le coût du dernier candidat mesuré le dépasserait, les candidats restants ne sont pas lancés. Un candidat dont l'évaluation échoue est compté pour le coût du dernier candidat mesuré (aucune estimation avant la première mesure), et le rapport signale que la dépense inclut des estimations. Options : `--repeat N` (nouvelles passes par candidat), `--judge` (juge, désactivé par défaut, C-30), `--no-cache` (C-30), `--langsmith` (traces LangSmith, désactivées par défaut, C-29), `--reference` (rapports JSON de la configuration actuelle, tous de la même configuration ; un écart entre ses versions de prompts et celles du code est journalisé et signalé dans le rapport) et `--prior` (rapports JSON de runs antérieurs, à répéter : chacun rejoint les nouvelles passes du candidat dont il a le hash de configuration, qui couvre modèles, raisonnement et prompts ; déjà payés, ils ne comptent pas dans la dépense, et `--repeat 0` décide sur ces seuls runs). Le code applique la règle de décision (garde-fous de qualité, puis coût par question livrée). Le seuil de latence p95 d'un candidat est le plus grand de 90 s et du p95 de la référence, qui manque elle-même la cible ; la référence garde 90 s. Les configurations qui ne coûtent pas moins que la référence sortent du choix avant le départage. Il écrit `evals/benchmark/<date>_<tâche>_<empreinte du fichier de candidats>[_nojudge]_x<N>.json` et `.md`, avec pour chaque configuration les garde-fous en échec, non mesurés ou sans seuil.
  - `quiztonic replay-verifier --from <rapport.json> --model <modèle> --budget-usd <plafond>` rejoue les questions candidates enregistrées dans des rapports d'évaluation à travers un autre vérifieur, sans régénérer. Les vérifieurs sont ainsi comparés sur les mêmes questions, avec beaucoup moins de bruit. Le plafond est vérifié avant chaque vérification : elle n'est lancée que si la dépense cumulée plus le coût moyen des vérifications terminées tient dans le plafond (aucune estimation avant la première), les vérifications en cours se terminent, et le rapport indique que le rejeu a été interrompu par le plafond. Avant toute vérification, il refuse les questions qui citent un passage absent du document réingéré. Le suffixe que l'assemblage ajoute à l'énoncé d'une question livrée à réponses multiples est retiré avant le rejeu. Une sortie invalide du vérifieur (indices d'options incorrects) n'est pas un verdict : elle est comptée à part des erreurs d'appel et, comme elles, exclue de l'accord et des rejets. Il écrit le JSON et le Markdown de rejeu (accord avec le vérifieur d'origine, « n/d » sans aucun verdict, erreurs, sorties invalides, rejets critiques manqués avec la liste des questions concernées, rejets supplémentaires, coût par vérification) dans `evals/benchmark/`.
  - `quiztonic replay-verifier … --plant <défaut>` (répétable, avec `--per-kind`, 50 par défaut, et `--seed`, 0 par défaut) mesure ce que le vérifieur attrape à coup sûr : au lieu de rejouer les questions enregistrées, il rejoue uniquement des questions acceptées par la référence, abîmées volontairement. `wrong_key` remplace une bonne réponse de la clé par celle d'un distracteur (code attendu `key_exact`) ; `true_distractor` transforme une question à réponses multiples en réponse unique en ne gardant qu'une bonne réponse, les autres, vraies, restant parmi les options (`key_exact`) ; `wrong_passage` remplace chaque passage cité par le voisin le plus proche dans l'ordre du document (le suivant, puis le précédent, puis plus loin) qui n'est pas cité d'origine et ne contient aucun extrait cité (`faithfulness`) ; une question sans tel voisin n'est pas éligible. Le tirage par type utilise `random.Random(f"{seed}:{type}")` sur les éléments éligibles et prend `min(per-kind, éligibles)`, donc il est reproductible. Les éléments plantés portent `defect`, `reference_accepted=False` et le code attendu. Le rapport ajoute `defect_detection` (par type : éléments jugés, détectés pour n'importe quel motif, détectés avec le code attendu ; erreurs et sorties invalides exclues) et une section « Défauts plantés » ; le rapport enregistre `seed` et `per_kind`, et la distance moyenne, en passages, entre chaque passage cité et son remplaçant pour `wrong_passage`. Les éléments plantés sont rejoués en alternant les types (un de chacun à tour de rôle), pour qu'un arrêt par le plafond coupe tous les types à égalité. Les fichiers portent `_plant-<types>` dans leur nom, suivi de `_s<seed>_n<per-kind>` quand la graine ou le nombre diffère des défauts, pour ne jamais écraser un rapport existant. Le taux de détection de `wrong_passage` est une borne basse : le passage voisin peut encore étayer la réponse (les passages se recouvrent de 150 caractères et seuls les extraits sont exclus, pas les paraphrases) et les preuves que le vérifieur récupère dans tout le document peuvent contenir le passage d'origine.
  - `quiztonic answer-check --from <rapport.json> --model <modèle> --budget-usd <plafond>` demande à un modèle bon marché de répondre aux questions livrées, pour mesurer si elles se devinent. Le modèle passé en argument est celui qui est appelé, et son entrée du catalogue est vérifiée avant toute dépense. Les options sont mélangées par question avec `random.Random(f"{seed}:{indice}")` (`--seed`, 0 par défaut) et la clé est renumérotée, car les questions enregistrées avant le mélange à l'assemblage ont leur bonne réponse en A dans 63 % des cas ; une réponse est juste quand l'ensemble choisi égale la clé (un indice hors bornes ou en double la rend fausse). Le modèle ne voit jamais la clé ni l'explication, et ne voit les extraits cités qu'avec la condition `cited_sentence` (prompt `answer.md`, hors du hash de configuration). Condition `options_only` : énoncé et options seuls, exactitude globale, par type, par difficulté, et pour les questions à réponse unique selon que la bonne réponse est l'option la plus longue (égalités comprises) ou non, à comparer aux 25 % du hasard. Condition `single_passage` : pour chaque question difficile qui cite au moins deux passages distincts, un appel par passage cité ; le rapport donne le nombre de ces questions, combien sont résolues avec au moins un passage seul, et l'exactitude par appel. Les appels `single_passage` sont répartis régulièrement parmi les appels `options_only`, pour qu'un arrêt par le plafond ne les supprime pas tous ; le rapport donne aussi le nombre de questions dont tous les appels ont été jugés, et avertit qu'un score `options_only` au-dessus du hasard mêle devinabilité et culture générale du modèle. Condition `cited_sentence` (depuis la v0.next, *C-new*), à demander avec `--condition cited_sentence` (option répétable ; sans elle, les deux conditions ci-dessus) : un appel par question qui a une citation, avec ses seuls extraits cités pour passages ; le rapport donne l'exactitude globale et par difficulté. Une question facile devrait se résoudre ainsi (QUALITY_PHASE.md §2.3), et un échec signale une citation qui ne porte pas la réponse. Les appels de chaque condition sont répartis sur toute la durée du test. Plafond et concurrence comme `replay-verifier` ; les erreurs d'appel sont comptées à part. Il écrit `evals/benchmark/<date>_answer_<modèle>_<empreinte>.json` et `.md` ; avec d'autres conditions que celles par défaut, le nom prend leur suffixe (`…_cited-sentence`), pour ne pas écraser un rapport par défaut.
  - `quiztonic key-rules --runs <rapport.json> --replay <rejeu.json> --blind <solveur.json>` recalcule hors ligne, sans appel de modèle, le rejet au premier passage, les tentatives, les questions livrées et le coût par question livrée sous plusieurs règles de clé (stricte, (a), (c), (b)), à partir des verdicts enregistrés ; `quiztonic blind-solve --model <modèle> --budget-usd <plafond>` (payant) passe ces candidates par le solveur à l'aveugle du produit (même prompt, même mélange, route `blind`) et enregistre son verdict et sa latence par appel (v0.18).
  - `quiztonic ocr-check --budget-usd <plafond> [--model] [--reasoning] [--set wikisource|synthetic|images|latency] [--case] [--side-px] [--quiz --count N]` (v0.27, payant) mesure l'OCR par le chemin du produit (`read_pages`, soit `extract_pdf_pages` ou, pour une image, `read_image`, puis `transcribe_pages`, mêmes budget de temps, parallélisme et plafond de sortie) : CER par page contre une vérité (les 19 pages Wikisource de `components/ocr/` ; les scans générés du corpus, dont la vérité est le texte source ; un PDF à texte vectorisé tiré d'un texte de la suite `mini` ; v0.34, jeu `images` : les images envoyables du corpus telles quelles, dont les 19 pages Wikisource en JPEG), coût et durée de chaque page. Le CER compare les textes après la normalisation du produit, casse, espaces, barres de tableau et points de conduite mis de côté ; une page échouée compte pour 100 %. Pas de cache des réponses : la latence fait partie de la mesure. `--quiz` génère un quiz complet par document et donne la part de l'OCR dans son coût et sa latence. Le plafond est vérifié avant chaque document, et un rapport (`evals/results/ocr/`) n'en écrase jamais un autre.
  - Les rapports de chaque run mesuré restent dans `evals/results/`. Depuis la v0.28, `replay-verifier`, `retrieval-check` et `answer-check` lisent par défaut les runs du banc qualité (`--suite bench-v1`) ; `key-rules` et `blind-solve` prennent le dossier inscrit dans chaque run. Les runs des suites retirées ne se rejouent plus depuis l'arbre de travail : leurs documents sont dans l'historique git, et leurs copies dans bench-v1 portent d'autres identifiants.
  - **Lecture enregistrée** : chaque document d'un run garde la façon dont il a été lu (`DocumentReport.reading`) : l'empreinte SHA-256 du texte dont les questions sont tirées et, quand l'OCR a lu des pages du PDF, ses transcriptions brutes par page. Le texte lui-même n'est pas stocké : le fichier est dans le banc, et seules les pages lues par l'OCR dépendent d'un modèle. Les commandes qui relisent un run (`replay-verifier`, `retrieval-check`, `answer-check`, `key-rules`, `blind-solve`, `judge-calibrate`, `annotate-page`, `annotate-llm`) reconstruisent le même document (`evals.replay.recorded_documents`) : les pages lues par l'OCR reprennent leurs transcriptions, et le texte doit retrouver l'empreinte enregistrée. Sinon la commande refuse, au lieu de rejouer sur d'autres passages : l'ingestion a changé depuis le run, des runs lisent deux textes différents du même document, ou un run antérieur à la lecture enregistrée a lu des pages par OCR (son texte OCR est perdu). Un run antérieur sans OCR se relit avec l'ingestion du jour. Les métriques et le juge de `quality run` portent aussi sur le document lu par le service, OCR compris (avant, ils relisaient le fichier sans OCR). Le service remet ce document à l'évaluation par le crochet `on_document` de `QuizService.generate`, que l'API n'utilise pas.

### 15.1 Banc qualité : benchmark figé et versionné (C-25)

La référence de qualité est un jeu de documents figé, et non plus les suites `mini`, `fiction` et `long`, qui ont servi au réglage et sont retirées depuis la v0.28 (*C-37*). On l'appelle le **banc qualité** : il génère des quiz et mesure leur qualité. Le dossier et ses runs gardent le nom `bench-v1`, que les épingles, l'historique et les empreintes référencent. Pratiques et sources : [docs/research/BENCHMARK_STRATEGY.md](docs/research/BENCHMARK_STRATEGY.md) ; choix des documents : [docs/research/AUDIT_BENCHMARK_V1.md](docs/research/AUDIT_BENCHMARK_V1.md) ; procédure : skill `.claude/skills/benchmark`.

- **Données** : un dossier par version majeure, `evals/datasets/bench-v1/` (33 documents, 364 questions, 75 % en français, 2 à 86 pages), avec fiche technique, CHANGELOG, LICENSE et `manifest.yaml`. Le manifeste épingle chaque fichier par SHA-256 et taille. Un document a un fichier principal lisible aujourd'hui (texte, Markdown, PDF) et des variantes : exports d'origine ou fichiers générés (DOCX, PPTX, HTML, PDF scanné) depuis le même contenu, pour mesurer l'effet du format en P1. Les fichiers téléchargés (`downloads/`, ignoré par git) viennent, dans l'ordre, du corpus, de l'archive de la release GitHub `bench-v<N>` (copie immuable), puis de l'URL d'origine versionnée, et ne sont gardés que si leur SHA-256 correspond.
- **Gel** : `SHA256SUMS` liste les fichiers commités ; `tests/unit/test_bench_freeze.py` épingle son empreinte par version et l'empreinte du **cœur** (documents, splits, options, empreinte des fichiers lus, niveaux, seuils, graine) par version majeure. Une version mineure ou corrective ajoute des fichiers ou de la documentation sans changer le cœur ; toute modification de ce qu'un run mesure est une nouvelle version majeure, dans un nouveau dossier, reliée à l'ancienne par un run « pont » de la configuration de référence.
- **Splits et niveaux** : `dev` contient tout document vu pendant le réglage (`tuning_exposed`, refusé en `test` par le manifeste) ; `test` ne se lit qu'aux jalons, avec `--reason`, au plus `test_reads_per_version` fois (3), compté dans `history.jsonl`. Niveaux : `smoke` (3 documents), `dev`, `test`, `full`. Chaque document a un niveau de contamination (C0 écrit pour QuizTonic, C1 déposé après la date de fin d'entraînement du modèle de génération de référence, C2 public peu exposé, C3 très repris) ; les rapports donnent les résultats par split, langue, contamination et genre, avec des intervalles de Wilson.
- **Commandes** (`quiztonic quality`, `make quality-*` ; avant la v0.28, `quiztonic bench` et `make bench-*`, gardés une version comme alias dépréciés) : gratuites, `verify`, `fetch [--release]`, `check [--update]` (passée au banc lecture en v0.28 : `quiztonic reading check`, `make reading-bench-check` ; empreinte du texte extrait de chaque fichier lisible, enregistrée dans `evals/results/bench-v1/ingestion.json` : une différence signale un changement d'ingestion ; depuis la v0.27, l'empreinte d'un PDF liste aussi les pages que le produit enverrait à l'OCR, `ocr_pages`, calculées sans appel), `estimate`, `compare`, `reference`, `annotate-items`, `annotate-page [--annotator]`, `agreement`, `belebele-sample`, `belebele-labels` (score d'un annotateur contre la clé humaine de Belebele), `judge-report` (réécrit le Markdown d'un calibrage du juge depuis son JSON), `pack` ; payantes, `run --tier --budget-usd [--judge] [--repeat] [--reason] [--langsmith] [--no-cache]`, `belebele --budget-usd` (vérifieur seul sur les questions Belebele) et `annotate-llm --model --budget-usd` (annotation par un modèle d'une autre famille que le générateur et le vérifieur, un appel par document, une justification par question, prompt `annotation.md` hors de l'empreinte de configuration ; un fournisseur saturé, 429 d'un quota partagé, est réessayé avec une attente croissante) et `judge-calibrate --split dev|test --budget-usd` (calibrage du juge, C-28 : le `test` exige `--reason` ; `--model`, `--reasoning`, `--prompt-file` essaient une autre configuration du juge, refusée si elle est de la famille du générateur, du vérifieur ou du solveur ; `--dry-run` montre la sélection et l'estimation sans appel). `run` vérifie la règle du `test`, puis l'estimation contre le plafond, puis le catalogue, et s'arrête entre deux documents quand la dépense atteint le plafond. Chaque run écrit `evals/results/bench-v1/runs/<date>_<niveau>_<config>[_nojudge][_r<k>].json` et `.md`, avec ses épingles (version, empreintes du manifeste, de `SHA256SUMS` et du cœur, texte lu, commit et état propre, modèles, raisonnement, versions des prompts, graine, raison), et ajoute une ligne à `history.jsonl` et `HISTORY.md`. Le **texte lu** (`pins.ingestion`, depuis la v0.25, *C-34*) donne, par document, le SHA-256 du texte que l'ingestion extrait de son fichier principal (le même `text_sha256` que `ingestion.json`, ou `error:<code>`), et une empreinte de l'ensemble, reprise dans le rapport du run et dans `history.jsonl`. Il est calculé hors ligne avant le premier appel payant. Depuis la v0.27, quand l'OCR est activé et que le fichier a des pages à lire par vision, la valeur du document porte aussi `+ocr:<modèle>:<pages>` : le texte de ces pages dépend du modèle d'OCR, et deux runs qui l'ont lu avec des modèles différents ne se comparent pas. Seul le texte compte, pas les passages ni les sections : le découpage est un réglage qu'une comparaison peut étudier, le texte extrait est l'entrée du benchmark.
- **Profils de requête** (depuis la v0.32, *C-39*) : le manifeste figé fixe les options de chaque document, avec 20 à 30 % de questions faciles et environ 30 % de questions `multiple`. `quality run --profile <nom>` remplace, pour tout le run, la répartition des difficultés et des types de chaque document, et garde son nombre de questions, son focus, sa langue et sa graine (`evals/bench/profiles.py`) : `mixed`, par défaut, lance le manifeste tel quel ; `easy-single` ne demande que des questions faciles à réponse unique, première étape de la phase qualité ([docs/research/QUALITY_PHASE.md](docs/research/QUALITY_PHASE.md)). Le run note son profil (`pins.profile`, nom du run `<date>_<niveau>-<profil>_<config>…` hors `mixed`, en-tête du rapport, colonne de `HISTORY.md`) ; les runs antérieurs se lisent comme `mixed`. `compare` refuse deux profils (code de sortie 2), comme deux textes lus ; les rejeux (`replay-verifier`, `retrieval-check`, `answer-check`, `key-rules`, `blind-solve`) et `baseline-compare` refusent avant tout appel de lire ensemble des runs de deux profils (le profil d'un rejeu est celui des runs qu'il relit ; la ligne de base « LLM seul » suit le manifeste, donc `mixed`). `estimate --profile` prend le coût par question du dernier run de même configuration et de même profil, sinon d'un autre profil de la même configuration, et le dit. La définition d'un profil ne change plus dès qu'un run l'a utilisé (test épinglé) : un autre mélange prend un autre nom.
- **Comparaison** : `compare` refuse (code de sortie 2) des runs de cœurs, de niveaux ou de profils de requête différents, ou dont le texte lu diffère, y compris entre les répétitions d'un même côté ; le refus nomme les documents dont le texte a changé. Après un changement d'ingestion, une référence enregistrée avant lui demande donc un nouveau run sur le code actuel. Les runs antérieurs à la v0.25, dont la référence `243cce92` mesurée après le changement de structure des lignes (C-32, C-33), n'épinglent pas le texte lu : `compare` les accepte avec un avertissement (sortie d'erreur et en-tête du rapport), et l'historique git d'`ingestion.json` dit si un changement d'ingestion les sépare. Les questions étant régénérées, il apparie les **documents** (plan seedé) : écart moyen par document, intervalle t à G − 1 degrés de liberté et bootstrap par document ; le verdict exige que les deux intervalles excluent zéro et que l'écart dépasse le seuil du manifeste. Verdicts : régression (bloquante selon la règle, code de sortie 1), à confirmer (ajouter des runs, au plus 3 de chaque côté, décidé à l'avance), amélioration, stable. Les seuils absolus (citations 100 %, livraison au moins 95 %, aucune erreur de document) s'appliquent au candidat seul.
- **Composants** : `components/verifier/` (guide d'annotation ; 220 questions tirées du run de référence ; en 1.2.0, la référence d'annotation, faite par des modèles et sans contrôle humain : Claude avec un raisonnement poussé et Mistral Large étiquettent chaque option à l'aveugle avec une justification, une passe d'arbitrage tranche les questions où leurs verdicts divergent, et chaque étiquette porte sa source et sa confiance (`evals.bench.annotate.reference_labels`, règle fixée avant de lire les étiquettes) ; référence du vérifieur et calibration du juge : TPR, TNR, kappa, AC1, par lot ; calibrage du juge par `judge-calibrate`, C-28) ; `components/belebele/` (1.1.0 : 100 questions de lecture publiques corrigées par des humains, en français et en anglais, vérifiées telles quelles puis avec une clé fausse glissée par `plant_defects` ; les questions inversées, « Laquelle n'est pas… », sont comptées à part, faute de règle du vérifieur pour elles ; le même échantillon, étiqueté à l'aveugle par l'annotateur principal, mesure sa fiabilité) ; `components/ocr/` (19 pages imprimées et leur transcription relue, vérité terrain du CER ; mesurée par `quiztonic ocr-check --set wikisource`, depuis la v0.27, avec des scans générés et un cas de latence, rapports dans `evals/results/ocr/`, synthèse dans `evals/results/OCR.md`).
- **Ligne de base « LLM seul »** (depuis la v0.26, *C-35*) : `bench baseline --tier smoke|dev [--model provider/modèle[@effort]]... --budget-usd` mesure ce qu'un modèle seul produit en un appel par document, le texte extrait entier, couche texte seule (`ingest`, sans OCR ; depuis la v0.27 son `pins.ingestion` ne nomme donc aucune page OCR, `read_pin`, alors qu'un run de QuizTonic peut lire certaines pages par OCR) dans un prompt qui reprend en condensé les règles de génération (`evals/bench/baseline_prompt.md`, hors de l'empreinte de configuration), avec le nombre de questions, la répartition des difficultés et des types et la langue du niveau, et des citations littérales. Rien n'est vérifié ni réessayé (sauf un fournisseur saturé, qui ne coûte rien). Les réponses passent par les contrôles déterministes du produit (`precheck`, citations cherchées dans tout le texte) : une question aux options ou à la clé invalides n'est pas livrée, les autres échecs (citation introuvable, bonne option sans citation, énoncé inversé, mauvaise langue) comptent contre le contrat du produit. Un document qui ne tient pas dans la fenêtre de contexte du modèle (estimation majorée) n'est pas envoyé et est listé. `--dry-run` (gratuit, sans clé) montre la sélection et l'estimation majorée par bras : génération, test de réponse, juge sur un échantillon. Le niveau `test` est refusé. Chaque bras écrit `evals/results/bench-v1/baselines/<date>_<niveau>_<modèle>_<config>.json` et `.md`, au format `pins` et `report` d'un run, hors de `runs/` et de l'historique : `answer-check` les lit tels quels, `bench compare` ne s'y applique pas (autre système). `bench baseline-judge --from <run> --sample K --budget-usd` passe un échantillon reproductible (réparti sur les documents) des questions d'un run, ligne de base ou QuizTonic enregistré, au juge calibré (clé exacte et fidélité des citations seulement, C-28) ; `bench baseline-compare --run ... [--judge ...] [--answers ...]` (gratuit) aligne les systèmes dans un tableau.
- **Limite connue** : le fournisseur OpenRouter qui sert chaque appel n'est pas encore enregistré dans les épingles (BENCHMARK_STRATEGY §7).

### 15.2 Banc lecture (C-37)

Le **banc lecture** mesure comment les fichiers sont lus, sans modèle ni réseau ni dépense : il appelle `ingest()` en local et compare le résultat à une attente enregistrée.

- **Corpus multi-format** (`evals/datasets/corpus/`, sa fiche dans son `README.md`) : `make reading-fetch` télécharge les fichiers listés, vérifie leur SHA-256 et génère les fichiers synthétiques ; `make reading-check` fait passer chaque document par l'ingestion actuelle et compare à `expected.today` du manifeste (rapport `results/ingestion_check.md`). Un upload y devient le `FileSource` que l'API construirait. Depuis la v0.31, un document accepté qui a une vérité terrain (`*.truth.txt` ou texte source : le texte entier ; `*.truth.json` : une page par page) a aussi le taux d'erreur de caractères (CER) du texte lu, mise en page et casse mises à part (la fonction du benchmark OCR), vérifié contre `expected.today.max_cer` quand il est fixé. Les scripts tournent sous `python -I`, les fichiers sont traités comme des données. Les fichiers générés depuis les textes de l'ex-suite `mini` lisent leurs copies dans bench-v1.
- **Texte des fichiers du banc qualité** : `quiztonic reading check` (`make reading-bench-check`) compare l'empreinte du texte extrait de chaque fichier lisible de bench-v1 à `evals/results/bench-v1/ingestion.json` (§15.1) ; `--update` enregistre les nouvelles empreintes après un changement d'ingestion voulu.
- **Noms** : jusqu'à la v0.27, `make corpus`, `make corpus-check` et `make bench-check` (alias dépréciés pendant une version).

---

## 16. Stratégie de test (N-22)

| Niveau | Cible | Outils |
|---|---|---|
| Unitaire | normalisation, segmentation et offsets, résolution des citations, planificateur (zones, distributions, graine), pré-contrôles, agrégation des verdicts, budget et échéance, coûts, empreintes de clés, erreurs RFC 9457 | pytest |
| Graphe | scénarios scriptés : tout accepté ; échec puis régénération ; échec définitif puis remplacement ; doublon ; budget épuisé ; échéance atteinte (livraison partielle) ; erreur fournisseur (503) | pytest-asyncio, `ScriptedStructuredModel` |
| Ingestion | petits PDF de fixtures (texte, mixte, sans texte, chiffré, corrompu) | fixtures versionnées |
| API | auth, validation, erreurs, contrat de réponse | httpx `AsyncClient` + `ASGITransport` |
| Contrat | instantané de `openapi.json` versionné ; la CI échoue s'il diffère du schéma généré (F-18) | pytest |
| Réseau | adaptateur d'embeddings, coût présent ou absent ; lecture des pages web (§4.8) : les 33 URL à refuser du corpus (`files/web/ssrf_urls.txt`), redirections, rebinding DNS, connexion à l'adresse vérifiée, compression et bombe gzip, délais ; extraction sans aucun accès réseau | respx (`using="httpcore"` pour les pages web), transport httpcore factice, résolveur injecté |
| Benchmark | gel des données (`SHA256SUMS`, cœur), licences, splits, empreinte d'ingestion des fichiers commités ; statistiques, comparaison, annotation, variantes sur un benchmark temporaire | pytest, `tests/unit/test_bench_*.py` |

Les tests n'appellent aucun vrai modèle. L'évaluation, qui en appelle, est une commande à part (smoke eval en CI en P1, N-6).

---

## 17. Outillage, CI et livraison

- **uv** pour l'environnement et le lockfile ; **ruff** pour le lint et le formatage ; **ShellCheck** (paquet `shellcheck-py`, version figée par `uv.lock`) pour `start_demo.sh` ; **mypy** en mode strict avec le plugin Pydantic ; **pytest** avec pytest-asyncio.
- **pre-commit** : ruff, gitleaks.
- **GitHub Actions** (`ci.yml`) : installation `uv sync --locked`, ruff, ShellCheck, mypy (`src evals`, comme le Makefile), pytest, vérification de l'instantané OpenAPI, gitleaks, build de l'image Docker. Jeton en lecture seule (`permissions: contents: read`) ; déclenchement sur les pull requests et sur `push` vers `feat/mvp` (branche d'intégration) et `main`, sans exécution en double sur les branches de travail. En P1 : audit des vulnérabilités des dépendances et smoke eval.
- **Docker** : build multi-étapes sur `python:3.14-slim` avec uv, image finale sans outils de build, utilisateur non-root, `HEALTHCHECK` sur `/v1/health`. `compose.yaml` charge `.env`.
- **Ouverture publique** : pare-feu de sortie exigé avant d'exposer la lecture des pages web (§4.8), ou `QUIZTONIC_WEB__ENABLED=false`.
- **Démarrage local (US-16)** :

```bash
git clone … && cd quiztonic
cp .env.example .env    # renseigner OPENROUTER_API_KEY et une empreinte de clé
docker compose up
```

---

## 18. Dépendances (vérifiées le 2026-11-27, complétées le 2026-12-04)

| Paquet | Version | Licence | Rôle |
|---|---|---|---|
| langchain-core | 1.8.5 | MIT | messages, callbacks |
| langgraph | 1.2.24 | MIT | orchestration |
| langchain-openrouter | 0.3.0 (mineure épinglée) | MIT | modèles de chat |
| langchain-text-splitters | 1.2.0 | MIT | découpage |
| langsmith | 0.16.2 | MIT | traces |
| fastapi | 0.165.0 | MIT | API |
| python-multipart | 0.0.34 | Apache-2.0 | upload |
| uvicorn | 0.54.0 | BSD-3 | serveur ASGI |
| pydantic / pydantic-settings | 2.14.4 / 2.16.3 | MIT | modèles, configuration |
| pypdfium2 | 5.15.2 | BSD-3 / Apache-2.0 | PDF |
| py3langid | 0.4.0 | BSD-3 | langue |
| httpx | 0.29.0 | BSD-3 | client embeddings et catalogue |
| numpy | dernière | BSD-3 | similarité |
| structlog | 26.1.0 | MIT / Apache-2.0 | logs |
| typer | 0.29.3 | MIT | CLI |
| openrouter | 1.3.211 | Apache-2.0 | SDK OpenRouter sous langchain-openrouter ; ses classes d'erreur sont classées (§10.1) |
| pyyaml | 6.0.4 | MIT | manifestes du banc et du corpus |
| python-docx | 1.2.0 | MIT | DOCX (F-39, C-23) |
| python-pptx | 1.0.2 | MIT | PPTX (F-39, C-23) ; tire lxml 6.2.1 (BSD-3) et XlsxWriter 3.3.5 (BSD-2), que le code n'utilise pas directement, et Pillow |
| Pillow | 13.0.0 (`>=13.0.0`) | MIT-CMU | Images des slides à lire par OCR (F-39, C-40) et images envoyées (F-36, C-41) ; la 13.0.0 corrige les failles publiées en octobre et novembre 2026 (dépassements de tampon JPEG, FlashPix et TIFF, EXIF en temps quadratique) |
| trafilatura | 2.4.0 (`>=2.4.0,<3`) | Apache-2.0 | Texte principal d'une page web ou d'un HTML collé (F-6, C-42) ; tire 8 nouveaux paquets, tous permissifs : courlan 1.5.0 (Apache-2.0), htmldate 1.11.0 (Apache-2.0), dateparser 1.5.1 (BSD-3), python-dateutil 4.0.0 (BSD-3), pytz 2026.6 (MIT), regex 2026.12.2 (Apache-2.0 et CNRI-Python), tzdata 2026.6 (Apache-2.0), tzlocal 5.4.5 (MIT) ; et lxml, urllib3 2.8.0 (MIT), certifi 2026.11.20 (MPL-2.0) et charset-normalizer, déjà présents. Seule `extract` sert : jamais son client urllib3 |
| httpcore | 1.0.9 (`>=1.0.9,<2`) | BSD-3 | Lecture des pages web, avec un transport qui ne se connecte qu'aux adresses vérifiées (F-6, C-42) ; déjà présent sous httpx, déclaré en dépendance directe |
| charset-normalizer | 3.5.3 (`>=3.5,<4`) | MIT | Encodage d'une page web qui ne le déclare pas (F-6) ; déjà présent, déclaré en dépendance directe |
| *Dév.* pytest 9.2.0, pytest-asyncio 1.5.0, respx 0.23.1, mypy 2.4.1, ruff, pre-commit 4.7.0, reportlab 5.1.2 (BSD, PDF de test), types-pyyaml 6.0.12 (Apache-2.0), shellcheck-py 0.11.0.1 (ShellCheck 0.11.0, GPL-3.0, outil de lint seulement, absent de l'image) | | MIT / Apache / BSD | |

Le paquet `langchain` (agents) n'est pas nécessaire : le projet n'utilise ni `create_agent` ni middleware. Aucune dépendance AGPL.

---

## 19. Points d'ancrage des itérations P1

| Exigence | Ancrage prévu dès le MVP |
|---|---|
| Images (F-36) | livré (v0.34, §4.7) : une image PNG, JPEG ou WebP est une page lue par le même `transcribe_pages`, comptée dans le plafond de pages à OCRiser |
| DOCX, PPTX, upload texte (F-39, F-40) | livrés (v0.31 et v0.33, §4.7), slides d'images comprises (lues par OCR) |
| URL web (F-6) | livré (v0.35, §4.8) : `UrlSource` dans le type somme ; httpcore avec un transport qui ne se connecte qu'aux adresses vérifiées, à chaque redirection ; trafilatura pour le texte principal, qui sert aussi au HTML collé |
| Flashcards (F-29) | le planificateur, les slots et la boucle sont génériques ; seuls le schéma de sortie, les pré-contrôles et les critères changent |
| Limitation (F-23) | middleware dédié, compteurs en mémoire par empreinte de clé, sémaphores de simultanéité |
| Bascule (F-27) | `model_kwargs={"models": [...]}` de ChatOpenRouter, validé au démarrage avec la règle de famille |
| Benchmark (F-38) | un run du banc qualité par configuration de modèles, comparé par `quality compare` (C-37) |
| Progression et UI (F-33) | `get_stream_writer()` dans les nœuds ; il suffira d'exposer `astream(stream_mode="custom")` |

---

## 20. Ordre de construction du MVP

Chaque étape se termine avec des tests verts et un commit.

1. **Squelette** : pyproject (uv), structure `src/`, configuration, CI, pre-commit, Dockerfile, `/v1/health`.
2. **Domaine** : modèles Pydantic, erreurs, Problem Details, authentification.
3. **Ingestion** : texte, Markdown, PDF, normalisation, segmentation, langue, plafonds.
4. **Index** : adaptateur d'embeddings, `PassageIndex`, `CostTracker`.
5. **Planificateur** et pré-contrôles (purement déterministes, testés à fond).
6. **Accès aux modèles** : port, implémentation ChatOpenRouter, catalogue et validation, prompts.
7. **Graphe** : sous-graphe de slot, graphe parent, budget, échéance, collecteur, assemblage du rapport ; tests scriptés.
8. **Service et API** : `QuizService`, endpoints, traces et logs, instantané OpenAPI.
9. **Évaluation minimale** : jeu `mini`, juge, rapports ; première mesure de référence.
10. **README de démarrage** et vérification des critères de sortie du MVP (PRD §10.2).

Le plan d'implémentation détaillé, étape par étape avec ses tests, sera rédigé à partir de ce document.

---

## 21. Risques à lever tôt

| Risque | Impact | Vérification prévue |
|---|---|---|
| Sortie structurée stricte inégale selon les modèles OpenRouter | tentatives perdues, benchmark faussé | test d'intégration manuel par modèle candidat dès l'étape 6 ; repli sur `function_calling` si nécessaire, signalé dans le catalogue. **Constat (tâche 9) : `json_schema` strict accepté par les trois modèles du MVP, aucun repli nécessaire** |
| Absence de `usage.cost` dans les réponses d'embeddings | coût incomplet | vérifié à l'étape 4 ; repli sur l'estimation marquée (§5.1). **Constat : coût d'embeddings négligeable (0,0005 $ pour les 4 quiz de la suite `mini`)** |
| Extraits cités légèrement reformulés par le générateur | rejets `citation_not_found` en série | mesuré dès les premiers essais ; consigne renforcée, au besoin tolérance contrôlée (distance d'édition minime) consignée dans le PRD. **Constat : `citation_not_found` rare (1 rejet sur 72 tentatives dans la référence, 0 dans la mesure finale), aucune tolérance nécessaire** |
| Latence des vagues de remplacement | p95 au-dessus de 90 s | mesurée par l'évaluation minimale ; levier C-8. **Constat : p95 de 84 à 114 s selon la configuration (114 s en référence, 109 s puis 84 s en réglage) ; environ 15 s par tentative, et un document dépasse 90 s dès qu'un créneau échoue plusieurs fois puis son remplaçant aussi. La cible n'est pas tenue de façon fiable ; levier C-8 à envisager en itération 1** |
| Texte PDF mal ordonné (colonnes, en-têtes) | passages incohérents | fixtures multi-colonnes ; amélioration de normalisation en itération 1 |
| Couche texte PDF trompeuse | pages perdues ou texte faux sans signal | **Constat (étude des formats, 2026-12-02) : un cours en Markdown imprimé en PDF depuis macOS a son texte dessiné en contours (193 caractères sur 9 pages) ; une page `/Rotate` sort ses lignes à l'envers ; une police sans ToUnicode perd ses accents en silence.** Les deux derniers cas et l'explication du premier sont livrés (v0.12) ; le texte vectorisé attend l'OCR (F-35) |
| Rejets de difficulté et de distracteurs dominants | livraison basse, coût et latence en hausse | **Constat (tâche 12b) : rejet au premier passage de 47,5 % (cible de réglage 35 %, manquée). Motifs dominants : `difficulty_matches` (14) puis `distractors_plausible` (11). Cause principale : les définitions « facile » et « moyen » du PRD se chevauchent (PRD Q-13) ; le vérifieur qui voit toute la rubrique classe au lieu de vérifier (C-12). Juge non calibré, écart non expliqué sur les distracteurs (80,6 %). Constat du 2026-12-01 (3 runs, `evals/results/COST.md`) : rejet au premier passage de 33,5 % (22,5 à 42,5 % selon le run). Les questions difficiles ont le taux de rejet au premier passage le plus élevé (13 sur 27, contre 16 sur 54 pour les moyennes) et concentrent 25 des 37 rejets de difficulté, car la réponse tient dans un seul passage malgré deux citations. Les leviers indépendants du modèle testés n'ont rien gagné au-delà du bruit (C-20) ; le levier restant est le choix des modèles (F-38)** |
| Paquet `langchain-openrouter` en 0.x | changements cassants | version mineure épinglée, tests d'intégration au moment des mises à jour |

---

## 22. Décisions de conception

| # | Décision | Alternative écartée | Raison |
|---|---|---|---|
| C-1 | pypdfium2 pour les PDF | PyMuPDF (AGPL), pdfplumber (lent), Docling (lourd) | Licence permissive, rapide, rendu d'image pour l'OCR ; confirmé par l'étude des formats : il expose aussi tout ce que l'audit des pages demande (objets, boîtes, mode de rendu du texte, rotation, formulaires) |
| C-2 | py3langid (modèle complet, FR/EN retenus, le reste « autre ») | lingua (170 Mo), fast-langdetect (téléchargement à l'exécution) | Léger, hors ligne, suffisant pour deux langues |
| C-3 | Adaptateur d'embeddings maison | `OpenAIEmbeddings(base_url=…)` | Remonte usage et coût ; aucun tokenizer OpenAI imposé |
| C-4 | Matrice numpy et similarité cosinus dans `PassageIndex`, portée par le contexte LangGraph *(révisé en v0.3)* | `InMemoryVectorStore` de langchain-core, FAISS, vector store persistant | Cohérent avec D2 ; volumes faibles (≤ ~250 passages) ; les vecteurs servent au centroïde et aux doublons |
| C-5 | Plan de couverture déterministe par zones égales | Plan par LLM (extraction de concepts) | Couverture garantie, coût nul, aligné sur la métrique ; la saillance reste une piste mesurable |
| C-6 | Port `StructuredModel` entre le graphe et LangChain | Faux modèles de chat LangChain | Tests du graphe simples et déterministes, y compris pour la sortie structurée |
| C-7 | Coût réel dans le rapport et les métadonnées du run racine | Tables de prix LangSmith | Source de vérité unique (OpenRouter), sans table à maintenir |
| C-8 | Remplacement par vagues au MVP | Remplacement en continu | Plus simple et déterministe ; bascule prévue si la latence l'exige |
| C-9 | Deux endpoints, JSON et multipart | Un endpoint multipart unique ; base64 dans du JSON | Contrat naturel pour chaque type de source, pas de surcoût base64 |
| C-10 | Le LLM rend des verdicts atomiques, le code agrège | Verdict global demandé au modèle | Moins d'incohérences, critères auditables, métriques calculables |
| C-11 | Mention « plusieurs réponses » ajoutée par l'assemblage | Mention écrite par le générateur et contrôlée | Déterministe et homogène ; un critère de moins à vérifier |
| C-12 | Rubrique de difficulté partagée (`DIFFICULTY_DEFINITIONS`) : le générateur voit les trois niveaux, le vérifieur et le juge seulement la définition du niveau visé | Rubrique complète partout | Montrer toute la rubrique au vérifieur le fait classer les questions moyennes comme « faciles » (tâche 12b) |
| C-13 | Limite de crédit non rejouable et arrêt du run entier ; `partial_reason` gagne `credit_limit_reached` | Rejouer comme une erreur fournisseur | Rejouer une clé épuisée gaspille l'échéance et masque la cause (F-16) |
| C-14 | Routeurs du graphe `async` et budget protégé par `threading.Lock`  | Verrou asyncio, routeurs synchrones | Un routeur synchrone tourne dans le pool de threads de LangGraph : test-puis-incrément non atomique sans verrou |
| C-15 | Un dépassement de délai d'appel de modèle compte comme échec fournisseur pour le choix 422/503 | Compter comme rejet de contenu | Un fournisseur qui ne répond plus est une panne, pas un mauvais document |
| C-16 | Câblage réel partagé dans `wiring.py` (API et CLI d'évaluation) | Câblage dupliqué dans la CLI | Mesurer exactement ce que sert l'API |
| C-17 | Effort de raisonnement par tâche (`QUIZTONIC_REASONING__*`), vide par défaut (défaut du modèle), transmis à `ChatOpenRouter(reasoning={"effort": …})` et validé au démarrage contre le catalogue (`supported_efforts`, `mandatory`) | Valeur codée en dur ; effort selon la difficulté ; `reasoning.exclude`, `verbosity`, `maxLength` du schéma | Indépendant du modèle. `low` dégrade nettement l'acceptation des modèles actuels (COST.md) : la valeur se choisit par modèle au benchmark. `exclude` reste facturé, `verbosity` n'est pas transmis par le SDK, et une sortie tronquée coûte une tentative |
| C-18 | Historique des tentatives échouées de chaque slot (`AttemptRecord` : motifs et justifications, plus la question candidate quand la tentative est rejetée sur son contenu ; elle est absente quand un appel de modèle ou d'embeddings a échoué), exposé par `QuizService.generate(on_slots=…)` et écrit dans le JSON d'évaluation | Contenu dans les logs | Les logs restent limités aux codes ; le contenu ne sort que vers les evals, dont le corpus est CC0 |
| C-19 | Comparer des séries de 3 runs (`--repeat 3`) sur le coût par question livrée | Un run unique par configuration | Bruit mesuré d'environ 10 points sur le rejet au premier passage d'un run à l'autre |
| C-20 | Retour de régénération, justifications et rubrique inchangés après le tour du 2026-12-01 | Retour cumulatif avec la justification par option (1a) ; justifications d'une phrase (2b) ; pré-contrôle de recopie (1b) ; rubrique « moyen » opérationnelle (1c) | Mesurés dans `evals/results/COST.md` : 1a sans gain et garde-fou de difficulté manqué ; 2b déplace les tokens vers le raisonnement et fait baisser l'acceptation ; 1b, la recopie ne sépare pas les rejets des questions acceptées ; 1c, gain attendu sous le bruit, reporté avec Q-13 |
| C-21 | Benchmark un facteur à la fois, coût par question livrée sous garde-fous PRD v1, rejeu du vérifieur sur les candidats enregistrés | Protocole manuel ; expériences LangSmith seules | Le protocole manuel n'est pas rejouable en une commande, laisse F-38 ouvert et compare des vérifieurs sur des questions différentes (bruit) ; LangSmith seul n'apporte ni règle de décision, ni plafond de dépense, ni résultat versionné dans le dépôt (spec du 2026-12-02, §4) |
| C-22 | Détection du format par un détecteur de signatures maison (§4.7) | Magika (onnxruntime) ; `Content-Type` ou extension | Une liste blanche d'une vingtaine de règles suffit, sans dépendance ; le type déclaré ne prouve rien |
| C-23 | python-docx et python-pptx (MIT) pour DOCX et PPTX | MarkItDown ; Docling ; Unstructured | Légers, et ils donnent la main sur les titres, les tableaux, les notes de slides et la localisation. MarkItDown tirerait magika et onnxruntime sans mieux faire ; Docling et Unstructured pèsent jusqu'à plus d'un Go pour une instance à 20 $ par mois |
| C-24 | OCR par modèle de vision, page par page, via OpenRouter (D13) | Moteur `mistral-ocr` du plugin PDF d'OpenRouter | Étude des formats du 2026-12-02 : 0,0004 à 0,0007 $ par page pour cinq modèles de vision contre 0,002 $ ; découpage par page du moteur observé mais non documenté, alors que les citations en dépendent ; prompt, schéma et modèle (benchmark F-38) restent maîtrisés. Le moteur sert de témoin au benchmark OCR et de repli possible : il lit une page couchée que deux modèles de vision sur cinq ratent |
| C-25 | Benchmark figé : un dossier par version majeure, fichiers épinglés par SHA-256, `SHA256SUMS` et cœur épinglés dans les tests, splits `dev` et `test`, release GitHub pour les téléchargements, comparaison appariée par document | Suites `mini`/`fiction`/`long` corrigées en place ; datasets LangSmith versionnés comme source de vérité ; Git LFS ; fichiers téléchargés depuis leur seule URL | Les suites ont servi au réglage et sont trop petites pour conclure sous 7 points ; corriger en place rend les anciens runs incomparables (MMLU, SWE-bench) ; LangSmith ne garde ni les fichiers source ni la règle des lectures du `test`, et ne bloque pas une modification ; LFS facture la bande passante de la CI ; 38 % des pages de 2013 ont disparu (stratégie de benchmark, §2) |
| C-26 | Règle (b) : un distracteur `not_determinable` ne rejette plus la question à lui seul ; un solveur à l'aveugle d'une troisième famille (`deepseek/deepseek-v4-flash-0731`, effort `low`), qui ne voit ni la clé ni l'explication, doit ne trouver aucune option défendable hors de la clé (§9.3) | Règle stricte d'avant (toute option indéterminable rejette) ; (a) accepter l'indéterminable sans contrôle ; (c) selon le type ; escalade vers le document entier | Décision de Baptiste du 2026-12-03 sur `evals/results/UNDETERMINED.md` : sur les verdicts enregistrés de bench-v1, le rejet au premier passage baisse d'environ 11 points et le coût par question livrée d'environ 12 %, et le trou mesuré de (a) (un distracteur vrai non cité) est refermé ; l'escalade coûte 11 à 33 % de plus. Les évals, le juge et les rejeux gardent la règle stricte pour rester comparables |
| C-27 | Énoncés inversés interdits : règle 11 du prompt de génération et pré-contrôle déterministe FR/EN `negated_stem` (§9.1) | Les laisser passer ; une règle de prompt seule ; un critère du vérifieur | Un énoncé « laquelle n'est pas… » fait d'une option fausse la bonne réponse, ce que la clé exacte et le contrôle à l'aveugle ne savent pas lire (Belebele en contient 48 sur 200). Le pré-contrôle coûte zéro appel ; il ne marque que 2 des 3 682 énoncés enregistrés, deux vrais énoncés inversés, et laisse passer les négations légitimes (« Pourquoi le plastique ne conduit-il pas… ») |
| C-28 | Calibrage du juge d'évaluation (N-3) : `evals/bench/judge_calibration.py`, commande `bench judge-calibrate`. Par split, tous les items de la référence en confiance moyenne ou basse, des items sains de confiance haute tirés avec une graine, et des défauts plantés par `plant_defects` dans d'autres items sains (`wrong_key`, `true_distractor` pour la clé exacte, `wrong_passage` pour la fidélité) ; le juge voit les mêmes entrées que dans les évals (passages cités, 3 passages de preuve par option) ; sensibilité et spécificité avec intervalles de Wilson, en confiance haute et sur tous les items ; réglage sur `dev`, une mesure sur `test`. La clé exacte du juge suit la définition du PRD §10.1 ; effort de raisonnement par défaut ; seules la clé exacte et la fidélité sont publiées comme des mesures (`CALIBRATED_JUDGE`, §15) | Règle stricte de la référence pour la clé exacte (GUIDE §7) ; effort `low` ; changer de modèle de juge ; mesurer sur les seuls défauts de la référence | Mesure du 2026-12-04 (`evals/results/bench-v1/JUDGE_CALIBRATION.md`) : selon le PRD, sur `test`, clé exacte 8/8 défauts et 22/22 questions saines, fidélité 5/5 et 23/24. La règle stricte accusait à tort 15 à 20 % des questions saines (spécificité 80 à 86 %), toujours sur des distracteurs « indéterminables », l'étiquette la moins sûre de la référence, et le produit ne rejette plus ces cas depuis C-26. L'effort `low` coûte 43 % de moins mais a manqué les 3 défauts de fidélité de son essai. Les 204 items de confiance haute n'ont aucun défaut : sans défauts plantés, la sensibilité ne serait mesurable que sur les items incertains. Distracteurs, difficulté et autonomie de l'énoncé sont hors de la référence |
| C-29 | Une trace LangSmith par quiz : l'API trace selon `LANGSMITH_TRACING` (un run racine `quiz_generation` par génération), les commandes CLI jamais par défaut (`tracing_context(enabled=False)` dans le callback racine de Typer), `--langsmith` pour en tracer une (une trace par document pour les évaluations, une par commande pour les rejeux). Plus d'expérience LangSmith (`aevaluate`) : les évaluations n'écrivent que leurs rapports versionnés (décision de Baptiste du 2026-12-04) | Préfixer chaque commande de `LANGSMITH_TRACING=false` ; un `.env` séparé pour l'API ; un échantillonnage (`LANGSMITH_TRACING_SAMPLING_RATE`) ; une variable posée dans `os.environ` au démarrage de la CLI ; supprimer le traçage des outils ; garder l'expérience derrière `--langsmith` | Le préfixe dépend de la mémoire de chaque session et a déjà échoué (4 800 traces parasites en novembre, quota épuisé le 2026-12-02) ; l'échantillonnage perdrait aussi des traces de quiz ; le SDK met en cache la lecture de l'environnement, alors que le contexte de traçage est lu en premier par le traceur de LangChain ; garder `--langsmith` permet d'examiner un rejeu précis sans payer le quota le reste du temps. L'expérience doublait les rapports versionnés et `bench compare`, déjà sources de vérité (C-21, C-25), ajoutait deux traces d'évaluateurs par document et faisait passer `bench run` par un chemin sans arrêt au plafond entre deux documents |
| C-30 | Mesures moins chères : juge sur demande (`--judge`) et cache des réponses pour `eval`, `benchmark` et `bench run` seulement (`quiztonic.llm.cache.ResponseCache`, branché par `open_wiring(settings, cache=...)`). Le cache est le crochet `BaseCache` de LangChain (`cache=` de `ChatOpenRouter`) : SQLite de la bibliothèque standard dans le checkout principal, partagé par les worktrees ; clé = modèle, paramètres sérialisés et schéma de sortie (chaîne `llm_string` de LangChain) + messages, préfixée du numéro de run et du rang d'occurrence ; un appel en échec n'est pas enregistré. Un rejeu attend la durée enregistrée et rend le message d'origine, coût compris : le `CostTracker`, le délai et la concurrence se comportent comme en direct. Embeddings : `CachedEmbeddings` rejoue vecteurs, coût et tokens par requête. Rapports : coût produit, dépense réelle, appels rejoués | Pas de cache ; un enveloppement maison au port `StructuredModel` ; `SQLiteCache` de `langchain_community` (nouvelle dépendance, sans espace par run ni durée) ; rejouer sans attendre et marquer la latence « non mesurée » ; juge par défaut | Le juge coûte ~0,024 $ par question, plusieurs fois la génération (~4,4 $ sur `dev`), et ne sert qu'aux changements qui touchent la justesse des réponses et aux mesures d'étape. Le crochet LangChain couvre déjà les paramètres et le schéma dans sa clé et repasse par les callbacks, donc le coût n'est jamais un zéro silencieux. Sans espace par run, `--repeat N` rendrait N copies et la génération à 0,7 de température perdrait sa variance. Rejouer la durée garde la latence et les arrêts par délai fidèles ; le temps d'horloge d'un run n'est donc pas réduit, seulement sa dépense. Hors de l'API par construction : un quiz réel n'est jamais servi depuis un cache |
| C-31 | Distracteurs « réponses rivales » : règles 2 et 7 du prompt de génération réécrites (§8.1), vérifieur et pré-contrôles inchangés | Garder le prompt de la v0.18 ; lecteur à l'aveugle après la vérification puis réécriture des distracteurs faibles (piste B) ; refuser et régénérer les questions devinables | Étude de devinabilité (`docs/research/GUESSABILITY.md`) : 40 % des distracteurs écartés par le bon sens ne répondent pas à l'énoncé. Sur bench-v1 `dev` (`evals/results/bench-v1/PROMPT_A.md`), la part de questions avec au moins deux distracteurs écartables par le bon sens baisse d'environ 7 points en cumulant deux mesures, livraison et rejets stables ; le générateur écrit 15 % de plus, soit environ +8 % de coût par question. La piste B donnait un gain du même ordre pour +45 % de coût et 15 à 25 s de plus par question touchée. La devinabilité par un modèle ne change pas (savoir du domaine) |
| C-32 | Structure des lignes d'un PDF tirée de la géométrie que donne PDFium (boîtes de caractères, lignes de base) par des règles simples, et portée jusqu'à la normalisation par les séparateurs Unicode `U+2028` et `U+2029` (§4.3) | Garder la fusion de tous les retours simples ; repères de liste seuls, sans géométrie ; bibliothèque d'analyse de mise en page (pdfplumber ou pdfminer, lents, déjà écartés par C-1 ; pdftext ; modèles de mise en page, lourds) | Sans géométrie, une ligne courte du plan (« La richesse provient de la terre ») ne se distingue pas d'une ligne de prose coupée. pypdfium2 expose déjà ce qu'il faut, sans dépendance de plus, pour environ 2 ms par page. Les séparateurs Unicode laissent le texte et ses offsets intacts |
| C-33 | Structure des lignes du texte brut par des règles sur les longueurs de ligne, sans géométrie (§4.3) : un texte à un paragraphe par ligne (au moins 20 % de lignes de plus de 150 caractères) garde tous ses retours simples ; sinon, un retour est gardé avant une puce ou un numéro, après une ligne courte qui finit une phrase, et autour d'un titre. Mêmes séparateurs `U+2028` que les PDF, marqueurs de liste partagés | Garder la fusion de tous les retours simples ; puces seules ; reprendre telles quelles les règles du repli des PDF (« le mot suivant aurait tenu », majuscule en début de ligne) ; traiter tout texte brut comme du Markdown | Mesure sans appel de modèle (§4.3) : les puces seules ne retrouvent que 22 % des retours structurants d'une copie de PDF et aucun paragraphe d'un texte copié du web ; les règles du repli des PDF gardent 22 retours à tort dans 1 980 lignes de prose coupée du projet Gutenberg, celles-ci un seul, à raison ; garder tous les retours comme le Markdown casserait toute prose coupée. Le seuil de 150 caractères sépare sans recouvrement les deux formes du corpus (9 % au plus contre 31 % au moins) |
| C-34 | Chaque run du benchmark épingle le texte lu (SHA-256 du texte extrait de chaque document et empreinte de l'ensemble, `pins.ingestion`) ; `bench compare` refuse (code 2) des runs dont le texte lu diffère et avertit pour les runs sans empreinte (§15.1) | Une note dans `REFERENCE.md` seulement ; refuser aussi les runs sans empreinte ; épingler toute l'empreinte d'ingestion (passages, sections, langue) ; comparer seulement les documents dont le texte n'a pas changé | Les changements de structure des lignes (C-32, C-33) ont changé le texte de 27 PDF sans que rien n'empêche de comparer les runs d'avant et d'après ; refuser les runs sans empreinte rendrait toutes les références existantes inutilisables d'un coup ; le découpage en passages est un réglage qu'une comparaison peut étudier, le texte extrait est l'entrée du benchmark ; un sous-ensemble de documents changerait l'échantillon et les seuils du manifeste, calibrés sur le niveau entier |
| C-35 | Ligne de base « LLM seul » : un appel par document entier, mêmes options et mêmes règles condensées que la génération, notée par les contrôles déterministes du produit, résultats à part des runs (`baselines/`), juge calibré sur un échantillon (§15.1) | Comparer à des quiz faits à la main ; un prompt naïf d'utilisateur ; découper le document comme le produit ; rejouer les métriques du juge sur toutes les questions ; ranger les lignes de base dans `runs/` et l'historique | La question produit est ce que le pipeline (plan, vérification, remplacement) ajoute à un modèle seul qui lit tout le document, coût compris : un prompt naïf exagérerait l'écart, un découpage referait le pipeline ; le même format de rapport réutilise sans code nouveau les métriques gratuites, `answer-check` et le juge ; le juge coûte 0,024 $ la question, d'où un échantillon ; `compare` et l'historique supposent le même système à configuration près |
| C-37 | Deux bancs de mesure nommés par ce qu'ils testent : le **banc qualité** (`quiztonic quality`, `make quality-*` : bench-v1 génère des quiz et les mesure) et le **banc lecture** (`make reading-*`, `quiztonic reading check` : lecture des fichiers, sans modèle). Les suites `mini`, `fiction` et `long`, `quiztonic eval` et `quiztonic benchmark` sont retirés ; les anciens noms de commandes restent une version comme alias dépréciés (`make eval` lance `quality-smoke`, `quiztonic eval` et `benchmark` disent où aller) | Garder les suites pour les vérifications rapides ; renommer aussi le dossier `bench-v1` | Les documents des suites sont dans le split `dev` de bench-v1 (copies identiques à l'octet) : `eval` faisait le travail de `quality run --tier smoke` sur des documents moins bien épinglés, et trois noms (« suites figées », « benchmark », « corpus de test ») brouillaient ce que chaque outil mesure. Le dossier `bench-v1` garde son nom, référencé par les épingles, l'historique et les empreintes des runs. La comparaison de modèles passe par un run du banc par configuration et `quality compare`, qui donne l'intervalle et refuse les runs non comparables |
| C-36 | OCR des pages PDF sans texte exploitable (F-35, §4.2) : routage par l'audit des pages (`select_ocr_pages`), plafond de 30 pages sans texte contrôlé avant tout rendu et tout appel (413), rendu PNG en niveaux de gris, plus grand côté à 1 754 pixels quel que soit le papier, encodé avec numpy et zlib, un appel par page au modèle `ocr`, 10 en parallèle dans un budget propre de 25 s borné par l'échéance, sortie plafonnée à 8 000 jetons, points de conduite écrits `...`, en-tête `has_text` et `rotation` avant le texte ; transcription rejetée si coupée, vide alors que l'audit voyait du texte, ou en boucle, puis une seule seconde chance (température 0,3, ou image remise à l'endroit), erreurs passagères comprises (même température) ; 422 au-delà de la moitié des pages qui portent du texte perdues ; modèle par défaut `google/gemini-3.1-flash-lite` (§10.2) | Pillow pour le rendu (JPEG couleur) ; envoyer tout le PDF au moteur `mistral-ocr` (C-24) ; passer aussi par la vision les pages à bonne couche texte ; au-delà du plafond, lire les 30 premières pages ; pas de plafond de sortie ; rendu à résolution fixe (150 dpi) ; plus grand côté à 1 288 pixels (olmOCR) ; jusqu'à 8 essais à température croissante (olmOCR) ; seuil d'échec calculé sur les seules pages OCRisées ; seuil d'envoi à l'OCR plus haut que celui de l'avertissement ; langue dans l'en-tête ; encadrer le texte des pages par une balise dérivée de son empreinte (R1, point 7, de l'étude open source) ; `anthropic/claude-haiku-5.5`, `mistralai/mistral-small-2603`, `qwen/qwen3-vl-30b-a3b-instruct`, `openai/gpt-5.4-nano` | pypdfium2 rend déjà la page en tableau numpy : un PNG en niveaux de gris tient en quelques lignes sans dépendance et garde les bords des lettres nets ; une page à bonne couche texte n'a rien à gagner à la vision, qui coûte, prend du temps et peut se tromper ; lire seulement le début d'un livre scanné donnerait, sans le dire, un quiz sur une partie du document, alors que le 413 dit quoi envoyer ; sans plafond de sortie, deux pages de table des matières sur 19 ont fait boucler le modèle sur leurs points de conduite jusqu'au budget, sans réponse ; mesure du 2026-12-04 (`evals/results/OCR.md`) : Gemini 3.1 Flash Lite lit le texte courant des pages imprimées annotées à 0,6 % d'erreurs de caractères (13 pages sur 13 sous 3 %), sans aucun échec sur 47 pages, y compris couchées ou photographiées, pour environ 0,0015 $ par page et 11 s pour 30 pages ; à 1 288 pixels, Gemini coûte autant (il compte les jetons d'une image à résolution fixe) et lit le texte courant aussi bien, mais une page de calcul différentiel tombe de 4,5 % à 11,7 % d'erreurs : une image plus petite n'économise rien et perd les petits caractères ; Haiku 5.5 coûte un tiers de moins mais échoue de façon répétable sur une page ; Mistral Small lit mal une page couchée (61 %) et une photo (10 %) ; un mode synchrone n'a le temps que d'un second appel par page ; compter les échecs sur les seules pages OCRisées ferait échouer un cours de 40 pages parce que deux figures n'ont pas été lues ; l'OCR lit mieux (0,6 % d'erreurs) qu'une couche qui a perdu 1 % de ses caractères ; la langue est détectée sur tout le texte (F-5), une langue par page ne servirait pas ; le prompt d'OCR ne contient pas de texte à encadrer (la page est une image, la réponse un champ JSON) et le texte OCRisé rejoint `Document.text`, protégé comme la couche texte : durcir les balises des prompts de génération et de vérification change leurs entrées et demande une mesure du benchmark, hors de ce chantier ; Qwen3-VL 30B est trop lent chez son fournisseur (la moitié des pages dépassent 25 s) ; GPT-5.4 nano, sans raisonnement, lit le texte courant sept fois moins bien (4,2 %) pour le même prix, et une page couchée sur quatre reste illisible même relue à l'endroit |
| C-38 | Leviers de coût (v0.29) : consignes système de la génération sans variable de slot, marquées point de cache (activé par défaut) ; premières tentatives écrites par groupes de slots sur option, chaque question gardant ses contrôles et sa vérification (§8.1) | Vérifier seulement les questions « à risque » ; un premier vérifieur bon marché ; moins d'effort de raisonnement ; moins de régénérations ; contrôles de style gratuits avant la vérification | Mesuré sur bench-v1 `dev` (`docs/research/COST_LEVERS.md`) : la génération fait près des trois quarts du coût, la vérification moins d'un quart ; les autres leviers coupent la garantie de vérification, ont déjà été mesurés comme nuisibles (effort bas, phase 1) ou ne rapportent presque rien (contrôles de style, régénérations) |
| C-39 | Profils de requête du banc qualité (v0.32) : un run peut remplacer la répartition des difficultés et des types de tous les documents (`--profile easy-single`) sans toucher au dossier figé, et garde nombre, focus, langue et graine. Le profil est épinglé dans le run ; `compare`, les rejeux et `baseline-compare` refusent d'en mêler deux. Alternative écartée : une nouvelle version majeure `bench-v2` par mélange de questions, qui aurait multiplié les dossiers figés et cassé la comparaison avec l'historique pour un changement de requête seulement. |
| C-40 | Lecture des DOCX et PPTX (F-39, v0.33, §4.7) : archive bornée avant tout parseur (entrées lues dans l'enregistrement de fin, octets comptés à la lecture, taux au-delà de 1 Mio), DTD ou entité, archive imbriquée et chemin piégé refusés en 422 `document_unreadable` ; DOCX rendu en Markdown (titres par nom de style ou niveau de plan, listes, tableaux, zones de texte, notes) ; PPTX une page par slide (titre, formes, tableaux, notes), pieds de page et numéros de slide laissés de côté ; texte masqué `w:vanish` ignoré ; objets OLE ignorés sans refuser le fichier ; aucune slide lisible : 422 `no_text_detected` ; slide d'images lue par OCR sur une page composée de ses images, décodées par Pillow (MIT-CMU, dépendance directe ≥ 13.0.0) avec les seuls décodeurs utiles et un plafond de 50 Mpx avant décodage ; cadres coupés à la page, images posées une à une, 250 Mpx décodés au plus par présentation, chaque placement compté, vérifiés dans les en-têtes avant tout décodage (413) | Refuser tout fichier qui contient un objet OLE (§4.7 avant la v0.33) ; parser puis rejeter les DTD ; résoudre les entités internes ; lire le texte masqué ; une section par slide ; lire les pieds de page ; MarkItDown, Docling (C-23) ; rendre la slide entière (LibreOffice en sous-processus : plusieurs centaines de Mo dans l'image, un parseur de plus à isoler) ; OCRiser chaque image à part (un appel par image, et plus une page par slide) ; décoder les images sans Pillow ; au-delà du budget de pixels, laisser des images de côté plutôt que refuser ; plafond d'images par slide | Un DOCX réel embarque souvent un classeur ou un objet (graphique, formule) : le refuser rejetterait des cours entiers pour un objet que rien n'ouvre. Office n'écrit jamais de DTD : la refuser avant le parseur ferme XXE et l'expansion d'entités sans dépendre des réglages de lxml, et dit clairement pourquoi. Le texte masqué est invisible à la personne qui envoie le fichier, ce qui en fait le support d'injection le plus discret ; le texte blanc reste lu, faute de connaître le fond, et le prompt traite le document comme une donnée (F-30). Une section par slide couperait les passages à 200 caractères ; une seule section garde des passages de 1 200 caractères, et la page porte la localisation. Les pieds de page et numéros de slide se répètent sur chaque slide et deviendraient matière à question. Une slide d'images est presque toujours une capture ou un scan posé sur la page : composer ses images à leur place donne au modèle ce que la personne voit, en une page et un appel, avec la chaîne déjà mesurée des pages PDF. Pillow était déjà installé (python-pptx et reportlab en dépendent) ; le déclarer fixe une version sans les failles connues. Sur le corpus, les 7 DOCX et PPTX réels acceptés sont lus, et les 3 fichiers générés qui ont une vérité terrain la retrouvent à 0 % d'erreurs de caractères. Une revue de sécurité (2026-12-04) a montré qu'un fichier pouvait faire étirer une image à une taille choisie (plusieurs Go) ou décoder N fois une image de 49 Mpx : le cadre coupé à la page borne chaque redimensionnement, la pose une à une borne la mémoire, et le budget de pixels borne le temps de calcul. Au-delà du budget, une 413 plutôt qu'une image laissée de côté : une image manquante retirerait du texte de la page sans que le rapport le dise, et une présentation réelle reste loin du plafond. Un plafond d'images par slide refuserait un mur de logos ; le minimum de 10 000 pixels par placement borne déjà une slide de milliers de petites images |
| C-41 | Images envoyées (F-36, v0.34, §4.7) : une image PNG, JPEG ou WebP est une page sans couche texte, lue par la chaîne d'OCR des pages PDF ; décodée par Pillow avec les trois seuls décodeurs de ces formats, taille lue dans l'en-tête et refusée au-delà de 50 Mpx avant tout décodage, orientation EXIF appliquée, niveaux de gris, puis mise à 1 754 pixels sur son plus grand côté, réduite ou agrandie, comme une page PDF rendue ; décodée même sans OCR (image abîmée ou tronquée : 422 `document_unreadable`) ; sans texte lisible : 422 `no_text_detected` ; GIF, TIFF, BMP, HEIC et AVIF refusés en 415 qui nomme le format à envoyer | Garder une image plus petite à sa taille (moins de jetons d'image chez les modèles qui facturent par tuile) ; accepter GIF, TIFF et BMP ; décoder HEIC et AVIF (pillow-heif) ; envelopper l'image dans un PDF pour passer par PDFium ; 422 `pdf_no_text_layer` pour une image | Mesure du 2026-12-04 (`evals/results/OCR.md`, jeu `images`) : le texte courant des 16 images de pages imprimées est lu à 0,6 % d'erreurs de caractères, comme les mêmes pages en PDF, pour 0,0015 $ par image ; une photo enregistrée couchée est lue comme la page droite. Gardée à sa taille (1 663 pixels), une page dactylographiée dense perdait un tiers de son texte, en silence et à l'identique sur trois relectures, alors que la même page passée en PDF est lue en entier à 1 663 comme à 1 754 pixels : la page est fragile, et la chaîne a été mesurée à 1 754 pixels (C-36). Agrandie à cette taille, l'image est lue à 0,8 %, et le modèle par défaut facture une image au même prix quelle que soit sa taille. GIF, TIFF et BMP sont rares pour une photo ou une capture de cours, et les décodeurs de Pillow les plus exposés aux failles sont ceux des formats anciens ; un message qui demande un PNG ou un JPEG suffit. pillow-heif serait une nouvelle dépendance, qui embarque libheif et libde265 sous LGPL ; un iPhone sait partager une photo en JPEG, et la 415 dit comment. Un PDF autour de l'image ajouterait un rendu et ignorerait l'orientation EXIF. La 422 `no_text_detected` était prévue pour les images (§12.4) ; `pdf_no_text_layer` parlerait d'un PDF |
| C-42 | Pages web par adresse (F-6, v0.35, §4.8) : contrôles anti-SSRF dans le processus, pour l'adresse de départ et chaque redirection (syntaxe vérifiée avant le parseur, noms locaux refusés, toutes les adresses du nom publiques, IPv4 embarquée dans une IPv6 comprise), connexion épinglée aux adresses vérifiées par un transport httpcore, sans client httpx ni variable de proxy ; 5 Mo comptés après décompression, 10 s en tout, 3 redirections, ports 80 et 443, jamais de `https` vers `http`, HTML seulement (PDF : 415 qui invite à l'upload) ; même 422 pour un nom inconnu et une adresse privée ; texte principal par trafilatura après un nettoyage lxml (contenu invisible, appareil de Wikipédia), le meilleur de ses deux modes au nombre de titres ; le même extracteur pour le HTML collé (`html_converted`) ; pages JavaScript non lues en v1 ; pare-feu de sortie exigé avant l'ouverture publique | Client httpx avec une vérification de l'adresse avant la requête ; liste d'hôtes permis ; navigateur sans tête pour les pages JavaScript ; readability-lxml avec markdownify, jusText, MarkItDown pour l'extraction ; client de trafilatura (`fetch_url`) ; messages qui distinguent le DNS de l'adresse refusée | Vérifier l'adresse puis laisser httpx résoudre de nouveau ouvre une fenêtre de rebinding : le DNS peut répondre une adresse publique au contrôle et une adresse interne à la connexion. Le transport épinglé se connecte à l'adresse même qui a été contrôlée, et TLS vérifie toujours le nom ; httpx lirait aussi `HTTP_PROXY` dans l'environnement. Une liste d'hôtes permis contredirait l'usage (n'importe quelle page de cours). Un navigateur sans tête est lourd et ouvre une surface d'attaque bien plus grande ; le message dit quoi faire à la place. trafilatura (Apache-2.0) garde titres, listes et tableaux en Markdown, donc les sections, que jusText perd ; MarkItDown ne cherche pas le texte principal ; son client urllib3 contournerait les contrôles, et un test rend le réseau fatal pendant l'extraction. Mesure du 2026-12-04 (banc lecture, gratuite) : 3,9 % d'erreurs de caractères sur la page de cours, 7,3 % sur l'article Wikipédia (37,8 % avant le nettoyage lxml, qui retire notes et liens « modifier »), 9 titres gardés sur le billet de blog, où le mode par défaut seul n'en gardait qu'un. Le HTML collé du corpus a 22 % de balises, aucun autre texte plus de 0,4 % : le seuil de 10 % les sépare largement. Un message qui dirait « nom inconnu » ou « adresse privée » permettrait de cartographier le réseau interne |
| C-43 | Leviers des mauvaises réponses des questions faciles (v0.36) : une règle de génération, à la fin des consignes système, qui fait prendre les trois mauvaises réponses d'une question facile dans le document (valeurs, noms ou termes qu'il attache à autre chose du même genre), et un pré-contrôle gratuit `length_cue` qui refuse une question à réponse unique dont la bonne réponse dépasse chaque mauvaise réponse d'au moins 10 caractères et 10 % ; tous deux désactivés par défaut | Réécrire les règles 2 et 7 du prompt pour tous les niveaux ; un fichier de prompt à part pour les faciles ; refuser toute option nettement plus longue que les autres, bonne ou mauvaise ; équilibrer les longueurs après coup ; un critère de plus pour le vérifieur | La définition proposée de « facile » (QUALITY_PHASE.md §2.3) demande des mauvaises réponses du même type, prises dans le document : seul celui qui a repéré la phrase peut trancher. Haladyna, Downing et Rodriguez (2002) demandent des options de longueur à peu près égale (règle 24), sans bonne réponse qui se remarque (règle 28) et des mauvaises réponses plausibles (règles 29 et 30). Dans les deux runs de référence `easy-single`, la bonne réponse n'est la plus longue qu'un peu plus souvent que le hasard une fois les égalités comptées (39 % contre 36 %), mais une option nettement plus longue que les autres est la bonne réponse 30 fois sur 53 (57 %, contre 25 %) : c'est cet indice que le pré-contrôle vise, avant la vérification, donc sans appel payé. Refuser aussi les mauvaises réponses nettement plus longues doublerait les refus (15 % des questions) ; ne refuser que la bonne réponse laisse un faible indice inverse (16 questions sur 180 dans le run mesuré). Un fragment ajouté par le réglage garde le prompt de génération et son empreinte inchangés tant que le levier est éteint, et les consignes identiques pour tous les slots d'un document (C-38). Mesure du 2026-12-04, les deux réglages allumés (un test rapide et un run `dev` `easy-single`, comparés aux deux runs de référence ; QUALITY_PHASE.md §4.6) : aucun gain au-delà du bruit (devinables sur les faits inventés 12 sur 19, contre 10 sur 20 deux fois ; bonne réponse la plus longue 35 %, pour 38 % au hasard), justesse inchangée sur 90 questions relues (1 défaut, comme la référence), mais 2,3 fois plus de tokens de sortie à la génération, un coût par question en hausse de 35 à 40 % et un p95 de 120 s, au-dessus de la cible de 90 s (N-7). D'où les deux réglages désactivés par défaut ; le pré-contrôle seul n'a pas été mesuré |
| C-44 | Contrôle de doublons au mieux (v0.37, §9.4) : s'il ne peut pas tourner (délai de 10 s ou du temps restant dépassé, erreur du fournisseur d'embeddings), la question vérifiée est acceptée sans contrôle, avec l'avertissement `duplicate_check_skipped` | Rejeter la question avec un motif et relancer une génération (comportement d'avant pour une erreur) | Le contrôle protège d'un défaut rare et bénin : 0,4 à 2 % des tentatives rejetées comme doublons sur les deux runs `dev` de référence. Rejeter jette une question payée et vérifiée ; un fournisseur d'embeddings en panne ferait échouer chaque slot à sa dernière étape, soit une 503 après avoir payé toutes les générations et vérifications |
| C-new | Indicateurs de la définition de « facile » (v0.next, §15) : l'ancrage des bonnes réponses dans le rapport de chaque run, par difficulté, gratuit et déterministe ; la réponse avec les seules phrases citées comme condition `cited_sentence` d'`answer-check`, à la demande | Faire de l'ancrage un pré-contrôle du produit ; lancer la phrase seule à chaque run ; comparer des vecteurs de sens plutôt que des mots ; n'exiger que des ancrages complets | Mesure du 2026-12-04 sur les questions enregistrées (QUALITY_PHASE.md §4.8, règle fixée avant le calcul) : dans le run mélangé de référence, l'ancrage range les niveaux (86 % des faciles, 68 % des moyennes, 36 % des difficiles ; entièrement ancrées 55 %, 15 %, 3 %), mais aucun des 6 défauts faciles des références n'est signalé : il mesure la difficulté, pas la justesse. En pré-contrôle, il refuserait 9 % des questions faciles, toutes justes selon la référence. La phrase seule résout 107 des 108 questions faciles que le modèle ne devine pas sans le document, mais aussi 99 % des moyennes et 97 % des difficiles, et ne signale qu'un défaut sur 16 : elle vérifie la citation, pas le niveau, pour environ 0,0001 $ la question. Des mots plutôt que des vecteurs : la définition parle de reprendre les mots de la phrase, et l'indicateur reste gratuit et lisible ; le seuil de la moitié est celui de la définition (« l'essentiel des mots porteurs »), l'ancrage complet est donné à côté |

---

## Historique des versions

| Version | Date | Changements |
|---|---|---|
| 0.2 | 2026-11-27 | Détection de langue sur le modèle complet, normalisation NFKC, trace racine `@traceable` avec UUID v7, remplacement hors zones en échec. |
| 0.3 | 2026-11-27 | Retour de l'implémentation du MVP : C-4 révisé (matrice numpy, §5.2) ; §7.3 (routeurs `async` et `threading.Lock`) ; §7.4 (`NodeTimeoutError` par `add_node(error_handler=…)`, filet `remaining + 5 s`) ; §9.5 (couverture sur toutes les citations, ordre de `partial_reason`, limite de crédit) ; §10.1 (`callbacks`, `smoke_model`) ; §12 (`create_app(settings, *, service, catalog)`, `BodyLimitMiddleware`, `wiring.py`) ; §14 (version de la rubrique dans la trace) ; §15 (`--no-judge`, `_nojudge`, juge non calibré, corpus `mini` original) ; §21 (constats des essais réels) ; décisions C-12 à C-16. |
| 0.4 | 2026-11-27 | Corrections de la revue finale du MVP : §10.1 (toute exception d'un appel de modèle devient une erreur métier ; règle du 403) ; §5.1 et §7.5 (reprises des embeddings, contrôle du nombre de vecteurs) ; §4.3 (substituts UTF-16 isolés) ; §12.2 (champs inconnus refusés) ; §12.4 (400 pour un JSON non analysable, 404 `not_found`, 405 `method_not_allowed`, `X-Trace-ID` sur les erreurs, en-têtes exposés par CORS) ; §12.5 (format des empreintes) ; §13 (bornes des réglages, chargement de `.env` hors Docker) ; §14 (sorties résumées des runs d'ingestion et d'indexation, `trace_id` dans tous les logs) ; §17 (permissions et déclencheurs de la CI) ; `llm/upstream.py` dans l'arborescence. |
| 0.5 | 2026-12-01 | Page de test minimale : `api/demo.py` sert `api/static/demo.html` sur `GET /demo` (et redirige `/`), hors contrat OpenAPI, désactivable par `QUIZTONIC_DEMO_ENABLED` (§13). Un seul fichier HTML sans ressource externe, simple client des endpoints publics avec la clé de l'opérateur : aucune logique côté serveur. Ce n'est pas l'UI produit (D8 inchangée). |
| 0.6 | 2026-12-01 | Retour du premier test manuel : §14 (événement `slot_finished` par slot, `/v1/health` exclu du journal d'accès) ; prompt de génération (l'explication désigne les options par leur contenu, jamais par un numéro ou une lettre) ; icône déclarée par la page `/demo`. |
| 0.7 | 2026-12-01 | Tour de réduction du coût par question (`evals/results/COST.md`). Décisions C-17 à C-20. §13 : `QUIZTONIC_REASONING__GENERATION`, `__VERIFICATION`, `__JUDGE`. §14 : réglages de raisonnement dans les métadonnées de trace. §15 : historique des slots et questions livrées dans le JSON d'évaluation, ventilation des rejets par motif et par difficulté, coût par question livrée, `--repeat N` ; le hash de configuration couvre le raisonnement quand il est défini. Tableau des risques : nouveau constat sur les rejets. Retour de régénération et prompts inchangés (1a et 2b mesurés puis annulés). |
| 0.8 | 2026-12-02 | §11.2 : cible de coût alignée sur le PRD 0.7 (≤ 0,001 $ par question livrée) ; les modèles du MVP ne la tiennent pas (environ 0,0028 $). |
| 0.9 | 2026-12-02 | Benchmark des modèles. §15 : commandes `quiztonic benchmark` (candidats en TOML versionné, plafond de dépense obligatoire avec estimation pour les candidats en échec, runs antérieurs `--prior` et `--repeat 0`, règle de décision appliquée par le code, seuil de latence relatif à la référence, garde-fous détaillés par configuration) et `quiztonic replay-verifier` (rejeu des questions enregistrées à travers un autre vérifieur, passages cités vérifiés avant toute dépense, sorties invalides comptées à part), sorties dans `evals/benchmark/`. Décision C-21. §11.2 : plus de cible de coût chiffrée (PRD 0.8), choix au meilleur rapport prix/qualité. |
| 0.10 | 2026-12-02 | Mélange reproductible des options à l'assemblage. §9.5 : les quatre options sont permutées après la vérification, avec un générateur initialisé par le seed et l'identifiant du créneau ; `correct_indices` et `supports_options` sont renumérotés. Mesure des biais de position et de longueur dans les évals (`correct_first_option_rate`, `correct_longest_option_rate`, répartition des positions dans le rapport Markdown). §15 : outils d'évaluation `replay-verifier --plant` (défauts plantés `wrong_key`, `true_distractor`, `wrong_passage`) et `answer-check` (test de réponse avec options seules ou un seul passage). Prompt de génération (règles 2, 7 et 10) : la bonne réponse n'est ni la plus longue ni la plus détaillée, chaque distracteur incarne une confusion précise et les distracteurs d'une question difficile sont de fausses conclusions construites comme la bonne ; sur `mini`, la part de bonnes réponses les plus longues passe de 58 % à 35 % (`evals/results/BENCHMARK.md`). §11.1 : coût des appels passés par une clé fournisseur (BYOK), `cost.provider_billed_usd` dans le rapport. |
| 0.11 | 2026-12-02 | Démo locale en une commande : `start_demo.sh` (cible `make demo`) génère une clé client éphémère (`quiztonic hash-key --plain`), passe son empreinte au seul serveur lancé, par variable d'environnement, attend `/v1/ready`, vérifie la clé par une requête gratuite (422), affiche la page et la clé, suit les journaux et arrête tout le groupe de processus au Ctrl+C. §13 : `QUIZTONIC_LOG_FORMAT`. §14 : logs lisibles dans un terminal, JSON sinon. §17 : ShellCheck dans `make lint` et la CI. |
| 0.12 | 2026-12-02 | Gains rapides de l'étude des formats ([docs/research/FORMATS.md](docs/research/FORMATS.md), §7.1). §4.2 : page remise à l'endroit avant l'extraction ; seuil de 50 caractères appliqué aux seules pages dont le contenu est dessiné (cause `vector_text`, `image`, `figure` ou `no_text`) ; couche texte abîmée (`stats.damaged_pages`, avertissement `text_layer_damaged`) ; `pdf_no_text_layer` élargi au texte insuffisant à cause de pages ignorées, avec les pages et leur cause dans le message. §12.3 : `skipped_pages` et `damaged_pages` dans le rapport, liste des codes d'avertissement. §12.4 : messages de la 415 et de `pdf_no_text_layer`. Page `/demo` : l'onglet Fichier accepte aussi `.md` et `.txt`, lus par le navigateur et envoyés en JSON à `POST /v1/quizzes`. |
| 0.13 | 2026-12-02 | Formats d'entrée de la v1 (PRD 0.12). §4.1 : `FileSource` et types de source P1, page comme unité de localisation. §4.2 : routage P1 des pages vers la vision, aplatissement des formulaires. §4.4 : passages coupés aux changements d'origine. §4.6 : plafonds P1 (pages à OCRiser, budget OCR, pixels, archives). Nouveau §4.7 : détection par signature, adaptateurs DOCX et PPTX, contrôles de sécurité. §12.4 : `no_text_detected`. §19 : ancrages OCR et formats. §21 : constat sur les couches texte trompeuses. §22 : C-1 confirmé, C-22 et C-23. La décision sur le moteur `mistral-ocr` (future C-24) reste en attente. |
| 0.14 | 2026-12-02 | §22 : C-24, OCR par modèle de vision page par page plutôt que le moteur `mistral-ocr` d'OpenRouter, qui reste le témoin du benchmark OCR (PRD 0.13, D13). |
| 0.15 | 2026-12-03 | Benchmark figé et versionné (PRD 0.14, N-1, N-2, F-38). Nouveau §15.1 : jeu `bench-v1`, gel par `SHA256SUMS` et cœur, splits `dev` et `test` avec 3 lectures par version, niveaux, contamination, commandes `quiztonic bench` et `make bench-*`, comparaison appariée par document et seuils de régression du manifeste, composants vérifieur et OCR. §16 : tests du gel et de l'outillage. §22 : C-25. |
| 0.16 | 2026-12-03 | Décisions de l'auteur sur le corpus (PRD 0.15). §4.6 : le plafond de 100 pages couvre les slides PPTX, les slides sans texte comptent dans les pages à OCRiser. §4.7 : signatures RTF, XML et SVG, HTML, WebVTT et SRT testées avant le repli sur le texte, réservé aux extensions `.txt` et `.md` ; HTML collé converti par l'extracteur de F-6 avec l'avertissement `html_converted`. |
| 0.17 | 2026-12-03 | Benchmark `bench-v1` 1.1.0 et 1.2.0 (PRD 0.16, N-2). §15.1 : composant `belebele` et commandes `belebele-sample`, `belebele` ; référence d'annotation du vérifieur faite par des modèles (Claude avec un raisonnement poussé, Mistral Large, arbitrage des désaccords, confiance par étiquette), commandes `annotate-llm` et `belebele-labels`, `annotate-page --annotator`. Benchmark 1.2.0. |
| 0.18 | 2026-12-04 | Règle (b) et énoncés inversés (PRD 0.17, F-13, N-3). §7.1 : nœud `blind_check` du sous-graphe. §9.1 : pré-contrôle `negated_stem`. §9.3 : un distracteur indéterminable ne rejette plus à lui seul, contrôle à l'aveugle (motifs `blind_defensible`, `blind_output_invalid`), règle stricte gardée pour les évals. §10.2 : route `blind`. §10.3 : contrôle de famille du solveur. §12.3 : `blind_check` et `models.blind` dans le rapport. §13 : `QUIZTONIC_MODELS__BLIND`, `QUIZTONIC_REASONING__BLIND`, `QUIZTONIC_GENERATION__BLIND_TIMEOUT_S`. §22 : C-26, C-27. |
| 0.19 | 2026-12-04 | Calibrage du juge d'évaluation (PRD 0.18, N-3). §9.3 : le juge suit la définition du PRD §10.1 pour la clé exacte, les évals et les rejeux gardent la règle stricte. §15 : bandeau du juge selon sa configuration (`CALIBRATED_JUDGE`) : clé exacte et fidélité calibrées, autres critères indicatifs. §15.1 : commandes `judge-calibrate` (payante) et `judge-report` (gratuite) ; coût du juge estimé à 0,024 $ par question. §22 : C-28. |
| 0.20 | 2026-12-04 | Une trace LangSmith par quiz (PRD 0.19, N-4, N-17). §14 : l'API garde le traçage selon `LANGSMITH_TRACING`, une génération donne exactement un run racine (testé hors ligne, démarrage, `/v1/ready` et embeddings compris) ; les commandes CLI ne tracent plus par défaut, `--langsmith` remplace `--no-langsmith` (gardé sans effet), une trace par document pour les évaluations, une par commande pour les rejeux ; le diagnostic `--smoke` ne trace jamais. §15 : plus d'expérience LangSmith (`evals/langsmith_experiment.py` retiré), `bench run` s'arrête toujours au plafond entre deux documents. §22 : C-29. |
| 0.21 | 2026-12-04 | Mesures moins chères. §11.1 et §15 : le juge des évaluations ne tourne qu'avec `--judge` ; cache des réponses des commandes `eval`, `benchmark` et `bench run` (`--no-cache`), qui rejoue coût et durée, avec un espace par run de `--repeat` ; rapports avec coût produit, dépense réelle et taux de rejeu ; plafond de `bench run` sur la dépense réelle. §22 : C-30. |
| 0.22 | 2026-12-04 | Distracteurs « réponses rivales » (piste A de `docs/research/GUESSABILITY.md`). §8.1 : règles de rédaction des options du prompt de génération (version `42d101490d62`). §22 : C-31. Mesure sur bench-v1 `dev` dans `evals/results/bench-v1/PROMPT_A.md`. Aucune exigence du PRD ne change. |
| 0.23 | 2026-12-04 | Structure des lignes des PDF. §4.3 : chaque retour à la ligne de PDFium est classé d'après la géométrie des lignes dessinées (fusion, retour à la ligne, paragraphe) ; séparateurs `U+2028` et `U+2029` gardés par la normalisation ; effet mesuré sur les PDF du benchmark. §22 : C-32. Empreinte d'ingestion du benchmark réenregistrée : les runs d'avant et d'après ne lisent plus le même texte. |
| 0.24 | 2026-12-04 | Structure des lignes du texte brut. §4.3 : un texte à un paragraphe par ligne garde ses retours simples ; un texte coupé à largeur fixe les garde avant une puce ou un numéro, après une ligne courte qui finit une phrase et autour d'un titre (`ingestion/lines.py`, marqueurs de liste partagés avec les PDF) ; mesure sur les copies des PDF du benchmark, la prose du projet Gutenberg et les textes copiés du web. §22 : C-33. Empreinte d'ingestion du benchmark réenregistrée : trois variantes texte bougent, aucun fichier principal. Aucune exigence du PRD ne change. |
| 0.25 | 2026-12-04 | Texte lu épinglé dans chaque run du benchmark. §15.1 : `bench run` enregistre le SHA-256 du texte extrait de chaque document lu et leur empreinte (`pins.ingestion`, rapport du run, `history.jsonl`) ; `bench compare` refuse (code 2) deux runs dont le texte lu diffère et avertit pour les runs antérieurs, qui n'ont pas d'empreinte. §22 : C-34. Aucune exigence du PRD ne change. |
| 0.26 | 2026-12-04 | Ligne de base « LLM seul » du benchmark. §15.1 : `bench baseline` (un appel par document entier, réponses notées par les contrôles déterministes du produit, `--dry-run` gratuit), `bench baseline-judge` (juge calibré sur un échantillon), `bench baseline-compare` ; l'adaptateur OpenRouter accepte un plafond de jetons de sortie, non utilisé par le produit. §22 : C-35. Aucune exigence du PRD ne change. |
| 0.27 | 2026-12-04 | OCR des pages PDF sans texte exploitable (PRD 0.20, F-35, F-2, F-4). §3 et §4.2 : pages sans texte et pages au texte peu fiable lues par un modèle de vision, page par page, en parallèle dans un budget propre ; plafond de 30 pages (413 avant tout appel) ; 422 `pdf_no_text_layer` seulement quand l'OCR est désactivé, ne lit rien ou échoue. §4.4 : un passage ne mêle pas couche texte et OCR. §4.6 : plafonds de l'OCR. §10.2 et §10.3 : tâche `ocr`, modèle par défaut `google/gemini-3.1-flash-lite`, entrée image contrôlée au démarrage. §11.1, §12.3 et §12.4 : coût `by_task["ocr"]`, `ocr_pages`, `ocr_failed_pages`, avertissement `pages_ocr_failed`, origine `ocr` des citations. §13 : réglages `QUIZTONIC_OCR__*` et `QUIZTONIC_LIMITS__MAX_OCR_PAGES`. §14 : run enfant `ocr` dans la trace du quiz, logs `ocr_*`. §15 et §15.1 : commande `ocr-check`, pages à OCRiser dans l'empreinte d'ingestion du benchmark et modèle d'OCR dans le texte lu épinglé. §4.2 aussi : transcription rejetée quand elle est coupée, vide alors que l'audit voyait du texte, ou en boucle, avec une seule seconde chance ; page tournée relue à l'endroit ; 422 quand l'OCR perd plus de la moitié des pages qui portent du texte ; rendu calé sur le plus grand côté en pixels ; marques `(cid:N)` et bruit de scan détectés (étude des projets open source, `docs/research/INGESTION_OSS.md`, R1 et R2). §15.1 : la ligne de base « LLM seul » épingle le texte qu'elle lit vraiment, sans pages OCR ; le plafond de jetons de sortie de l'adaptateur OpenRouter sert aussi à l'OCR. §22 : C-36. Mesure dans `evals/results/OCR.md`. |
| 0.28 | 2026-12-04 | Suites d'évaluation retirées, deux bancs de mesure nommés (PRD 0.21, F-38). §15 : `quiztonic eval`, `quiztonic benchmark` et les suites `mini`, `fiction` et `long` retirés, l'évaluateur par document gardé pour le banc qualité, `--suite bench-v1` par défaut pour les rejeux. §15.1 : « banc qualité », commandes `quiztonic quality` et `make quality-*`. Nouveau §15.2 : « banc lecture » (`make reading-fetch`, `make reading-check`, `make reading-bench-check`, `quiztonic reading check`). Anciens noms en alias dépréciés pour une version. §22 : C-37. |
| 0.29 | 2026-12-04 | Leviers de coût (C-38). §8.1 : type et difficulté du slot dans le message utilisateur, consignes système marquées point de cache (activé par défaut), génération groupée des premières tentatives en option (`generation_batch.md`, `CandidateBatch`). §13 : `QUIZTONIC_GENERATION__PROMPT_CACHE`, `QUIZTONIC_GENERATION__BATCH_SIZE`. §22 : C-38. Mesures : `docs/research/COST_LEVERS.md`. |
| 0.30 | 2026-12-04 | Revue complète du projet (`docs/review/2026-12-REVIEW.md`), sans changement des réponses de l'API. §2 : règle de couches réécrite et vérifiée par `tests/unit/test_layers.py` (descriptions de source et clés client dans `domain`, `CatalogMonitor` dans `llm`, diagnostic `quiztonic.smoke`, outils PNG dans `png`) ; la CLI du produit n'a que `hash-key`, les commandes de mesure (`cli/measure/`) n'apparaissent que dans un checkout qui contient `evals/`. §5.1, §11.1, §12.3, §12.4 : un appel coupé par un délai compte dans le rapport de coût, marqué incomplet avec l'avertissement `cost_incomplete`, et une tâche au coût estimé est signalée ; le contrat OpenAPI décrit les erreurs en `application/problem+json`. §15 : chaque run garde la lecture de chaque document (empreinte du texte, transcriptions OCR) et les rejeux relisent le même texte ou refusent ; les métriques et le juge de `quality run` portent sur le document lu par le service. §2.1, §13, §17, §18 : arborescence, deux réglages, ligne de CI et quatre dépendances mis à jour ; en-tête réduit à la version. |
| 0.31 | 2026-12-04 | Fichiers Markdown et texte en upload (PRD 0.23, F-40). §4.1 : `FileSource` remplace `PdfSource`, son format est lu dans son contenu. §4.7 : détecteur `ingestion/detect.py` livré pour le PDF et le texte ; signatures connues refusées en 415 qui nomme le format (RTF, XML et SVG, HTML, WebVTT, SRT, archives, ancien Office, images) avant le repli sur le texte ; texte UTF-8 ou UTF-16 avec BOM, sans octet nul, pour les extensions `.md`, `.markdown` et `.txt` ; un fichier texte suit le chemin du texte JSON ; fichier `.txt` vide : 422 `document_too_short`. §4.2, §12.1, §12.4 : messages de la 415. §15.2 : CER du texte lu contre la vérité terrain dans le banc lecture (`max_cer`). Page `/demo` : les fichiers `.md` et `.txt` partent à l'upload, plus en JSON. |
| 0.32 | 2026-12-04 | Profils de requête du banc qualité (*C-39*). §15.1 : `quality run --profile` (`mixed` par défaut, `easy-single`), profil épinglé dans le run, son nom, son rapport et `HISTORY.md` ; `compare`, les rejeux et `baseline-compare` refusent de mêler deux profils ; `estimate --profile`. Proposition de phase qualité (définition de « facile », seuils de sortie) dans `docs/research/QUALITY_PHASE.md`. |
| 0.33 | 2026-12-04 | Fichiers Word et PowerPoint (PRD 0.24, F-39, C-40). §2.1 : `ingestion/ooxml.py`, `word.py`, `powerpoint.py`. §4.1 : `source_type` gagne `docx` et `pptx`. §4.6 : plafonds d'archive vérifiés avant tout parseur, slides comptées avant d'être lues. §4.7 : ligne ZIP du détecteur (format lu dans les types de contenu, macros, XLSX, modèles, diaporamas, OpenDocument et EPUB refusés en 415 qui les nomme, archive abîmée en 422) ; règles de lecture du DOCX et du PPTX ; sécurité réécrite (DTD et entités refusées avant le parseur, objets OLE ignorés au lieu de refuser le fichier, lxml et non expat) ; slides d'images lues par OCR sur une page composée de leurs images (`ingestion/image.py`, Pillow) ; plafond de 50 Mpx par image lu avant décodage ; cadres coupés à la page, images posées une à une et 250 Mpx décodés au plus par présentation (revue de sécurité), image en simple lien laissée de côté. §12.1 : l'upload accepte DOCX et PPTX. §12.4 : `document_unreadable`, `no_text_detected` livré pour les slides. §13 : `QUIZTONIC_LIMITS__MAX_ARCHIVE_ENTRIES`, `__MAX_ARCHIVE_MB`, `__MAX_ARCHIVE_RATIO`. §18 : python-docx, python-pptx et leurs dépendances, Pillow déclaré en dépendance directe. §19 : ancrage F-39 livré. Numéros 0.33 et C-40 pris après la v0.32 et la C-39 de la PR des profils de requête. |
| 0.34 | 2026-12-04 | Images de texte en upload (PRD 0.25, F-36, C-41). §4.1 : `source_type` gagne `image`. §4.2 : `build_paged_document` assemble aussi les images. §4.6 : une image envoyée compte pour une page à OCRiser ; plafond de 50 Mpx. §4.7 : ligne des images du détecteur livrée (PNG, JPEG et WebP lus ; GIF, TIFF, BMP, HEIC et AVIF refusés en 415 qui nomme le format à envoyer) ; règles de lecture d'une image (`read_image`), mise à 1 754 pixels comme une page PDF. §12.1 : l'upload accepte les images. §12.4 : 413 au-delà de 50 Mpx, `document_unreadable` et `no_text_detected` pour une image. §15 : jeu `images` d'`ocr-check`. §18 : Pillow sert aussi aux images envoyées. §19 : ancrage F-36 livré. Numéros 0.34 et C-41 pris après la v0.33 et la C-40 de la PR des fichiers Word et PowerPoint. |
| 0.35 | 2026-12-04 | Pages web par adresse (PRD 0.26, F-6, C-42). §2.1 : `ingestion/web.py` et `ingestion/html.py`. §4.1 : `UrlSource`, `source_type` `html`, `Document.url`. §4.7 : HTML collé livré (seuil de 10 % de balises, mesuré sur le corpus) ; le fichier HTML reste refusé en upload. Nouvelle §4.8 : contrôles anti-SSRF (syntaxe, noms locaux, adresses publiques, connexion épinglée à l'adresse vérifiée, à chaque redirection), plafonds (5 Mo, 10 s, 3 redirections), extraction par trafilatura après un nettoyage lxml (noms d'encodage qui ne sont pas du texte ignorés, erreur d'extraction en 422 `document_unreadable`), pages JavaScript non lues, pare-feu de sortie exigé avant l'ouverture publique. §12.1 à §12.4 : source `url`, `Citation.url`, avertissement `html_converted`, 422 `url_not_allowed`, 502 `url_fetch_failed`, 504 `url_timeout`, 413 et 415 pour une page web. §13 : `QUIZTONIC_WEB__*`. §16, §17 : tests réseau hors ligne, exigence de déploiement. §18 : trafilatura et ses 8 dépendances, httpcore et charset-normalizer déclarés. §19 : ancrage F-6 livré. Numéros 0.35 et C-42 pris après la v0.34 et la C-41 de la PR des images. |
| 0.36 | 2026-12-04 | Leviers des mauvaises réponses des questions faciles, désactivés par défaut (C-43). §8.1 : règle `easy_distractors.md` ajoutée à la fin des consignes système par `QUIZTONIC_GENERATION__EASY_DISTRACTORS`. §9.1 : pré-contrôle `length_cue` par `QUIZTONIC_GENERATION__KEY_LENGTH_CHECK`. §13 : les deux réglages. Mesurés ensemble sur le banc qualité (`docs/research/QUALITY_PHASE.md`, §4.6) : sans gain, plus lents ; aucun comportement par défaut ne change. Numéros 0.36 et C-43 pris après la v0.35 et la C-42 de la PR des pages web. |
| 0.37 | 2026-12-04 | Robustesse du produit (revue du 2026-12-04, C-44). §7.4 : aucun appel de modèle ne part après l'échéance, un appel coupé ou non parti n'est pas une erreur fournisseur (quiz vide → 422 qui nomme l'échéance), l'indexation garde le temps d'une tentative ou répond 503. §7.1 : la vague de remplacements est plafonnée aux tentatives restantes. §9.4 : contrôle de doublons au mieux (délai de 10 s ou du temps restant, question vérifiée acceptée sans contrôle et avertissement `duplicate_check_skipped`, §12.3). §5.1, §10.1, §12.4 : un 403 n'est une limite de crédit que si le message nomme une limite de clé ou de crédit. §12.4 : un demi-caractère isolé dans un `detail` est remplacé au lieu d'une 500. §13 : un réglage imbriqué inconnu arrête le démarrage. §14 : une 500 est journalisée une seule fois |
| 0.next | 2026-12-04 | Indicateurs de la définition de « facile » (C-new), sans changement du produit. §15 : le rapport de run donne l'ancrage des bonnes réponses par difficulté (`evals/anchoring.py`, `totals.anchoring_by_difficulty`) ; `answer-check` gagne la condition `cited_sentence` (`--condition`, répétable), qui ne montre au modèle que les phrases citées, et un suffixe de nom de rapport hors des conditions par défaut. Mesure : QUALITY_PHASE.md §4.8. |
