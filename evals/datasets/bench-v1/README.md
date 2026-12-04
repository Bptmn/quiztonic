# Benchmark QuizTonic, version 1

| | |
|---|---|
| **Version** | 1.3.0 (2026-12-04) : contrôle ponctuel de la référence du vérifieur par une personne ; 1.2.0 (2026-12-03) : référence d'annotation du vérifieur, faite par des modèles ; 1.1.0 : questions du vérifieur et composant Belebele ; 1.0.0 figée le même jour ([CHANGELOG](CHANGELOG.md)) |
| **Base** | PRD 0.16, DESIGN 0.17 (C-25), [stratégie de benchmark](../../../docs/research/BENCHMARK_STRATEGY.md), [audit des documents](../../../docs/research/AUDIT_BENCHMARK_V1.md) |
| **Rôle** | Mesure de référence de la qualité des quiz (N-1), du choix de modèles (F-38) et, avec ses composants, du vérifieur (N-2) et de l'OCR (F-35) |
| **Contenu** | 33 documents (25 en français, 8 en anglais), 364 questions demandées, de 2 à 86 pages |
| **Règle d'or** | Ce dossier ne se modifie jamais. Une correction devient une nouvelle version (§9). |

Ce fichier est la fiche technique du jeu de données, sur le modèle des *Datasheets for Datasets* (Gebru et al., 2021). L'approche est expliquée simplement dans [`docs/BENCHMARK.md`](../../../docs/BENCHMARK.md) ; les commandes sont décrites dans le skill `.claude/skills/benchmark/SKILL.md`.

## 1. À quoi il sert, et à quoi il ne sert pas

**Il sert à** comparer deux configurations (prompts, modèles, réglages) sur les mêmes documents, avec les mêmes options et la même graine, et à dire si l'écart dépasse le bruit. Chaque run enregistre tout ce qui le rend reproductible : version et empreinte du jeu, commit, modèles, versions des prompts, graine.

**Il ne sert pas à** tester l'ingestion de tous les formats, les cas limites ou les attaques. C'est le rôle du corpus (`evals/datasets/corpus/`, 157 entrées). Le benchmark ne garde que des documents d'étudiants réalistes, que QuizTonic lit aujourd'hui ou lira en P1.

## 2. Composition

Pages : pages PDF lues ; « — » pour un texte ou un Markdown. Questions : nombre demandé par document. Contamination : voir §5.

### Jeu `dev` (16 documents, 182 questions)

| Document | Langue | Domaine | Genre | Pages | Caractères | Questions | Contam. | Licence |
|---|---|---|---|---|---|---|---|---|
| `mini-fr-revolution-francaise` | fr | histoire | cours (lycée) | — | 9 747 | 10 | C0 | CC0 |
| `mini-en-plate-tectonics` | en | géologie | cours (lycée) | — | 9 473 | 10 | C0 | CC0 |
| `mini-fr-photosynthese` | fr | biologie | cours (lycée) | 3 | 9 750 | 8 | C0 | CC0 |
| `mini-en-vaccines` | en | médecine | cours (lycée) | 3 | 8 908 | 8 | C0 | CC0 |
| `fiction-fr-archipel-kerstal` | fr | géographie (inventée) | cours | — | 5 197 | 10 | C0 | CC0 |
| `fiction-en-halvren-tide-clock` | en | technique (inventée) | cours | — | 3 824 | 10 | C0 | CC0 |
| `long-fr-maspero-egyptologie` | fr | égyptologie | essai (1915) | — | 56 979 | 20 | C3 | domaine public |
| `long-fr-thiers-revolution` | fr | histoire | livre d'histoire (1823) | 21 | 90 263 | 20 | C3 | domaine public |
| `long-en-ball-great-astronomers` | en | astronomie | vulgarisation (1895) | — | 127 675 | 20 | C3 | domaine public |
| `hal-fr-magnetostatique` | fr | physique | polycopié (licence) | 41 | 50 275 | 10 | C2 | CC BY 4.0 |
| `hal-fr-pensee-economique` | fr | économie | polycopié (licence) | 11 | 18 197 | 8 | C2 | CC BY 4.0 |
| `mdn-fr-redirections` | fr | informatique (web) | page web | — | 16 392 | 8 | C3 | CC BY-SA 2.5 |
| `zenodo-en-metadata-guide` | en | documentation scientifique | guide | 12 | 23 392 | 8 | C2 | CC BY 4.0 |
| `halshs-fr-sociologie-recherche` | fr | sociologie | diaporama (40 diapositives) | 40 | 20 793 | 8 | C1 | CC BY 4.0 |
| `anssi-fr-cybersecurite-startups` | fr | cybersécurité | guide | 40 | 62 084 | 12 | C2 | Licence Ouverte 2.0 |
| `dinum-fr-guide-ia-agents` | fr | IA grand public | guide | 44 | 78 427 | 12 | C2 | Licence Ouverte 2.0 |

### Jeu `test` (17 documents, 182 questions)

| Document | Langue | Domaine | Genre | Pages | Caractères | Questions | Contam. | Licence |
|---|---|---|---|---|---|---|---|---|
| `fiction-fr-glaciers-valdessie` | fr | droit (inventé) | cours | — | 7 545 | 10 | C0 | CC0 |
| `hal-fr-droit-notarial` | fr | droit | polycopié (capacité) | 32 | 77 536 | 12 | C1 | CC BY 4.0 |
| `dumas-fr-grossesse-troubles` | fr | pharmacie et santé | thèse d'exercice | 66 | 97 213 | 12 | C2 | CC BY 4.0 |
| `hal-fr-cinetique-chimique` | fr | chimie | polycopié (L2) | 39 | 94 798 | 12 | C2 | CC BY 4.0 |
| `hal-fr-financement-organisations` | fr | gestion et finance | polycopié (licence) | 33 | 80 382 | 12 | C1 | Licence Ouverte 2.0 |
| `halshs-fr-belle-epoque` | fr | histoire | polycopié (licence) | 24 | 61 974 | 10 | C2 | CC0 |
| `hal-fr-graphes-connaissances` | fr | informatique (IA) | diaporama (37 diapositives) | 37 | 13 452 | 8 | C1 | CC BY 4.0 |
| `hal-fr-optimisation` | fr | mathématiques appliquées | polycopié (master) | 86 | 110 406 | 12 | C2 | CC BY 4.0 |
| `dumas-fr-lambert-memoire` | fr | sciences de l'éducation | mémoire de master | 45 | 99 562 | 12 | C1 | CC BY 4.0 |
| `hal-fr-taln-amr` | fr | linguistique informatique | article (2 colonnes) | 12 | 33 575 | 10 | C1 | CC BY 4.0 |
| `datagouv-fr-si-vaccin` | fr | santé publique | document officiel | 3 | 5 096 | 6 | C2 | Licence Ouverte 2.0 |
| `datagouv-fr-programme-maternelle` | fr | sciences de l'éducation | texte officiel | 26 | 95 855 | 12 | C3 | Licence Ouverte 1.0 |
| `zenodo-en-model-cards` | en | informatique (IA) | diaporama (23 diapositives) | 23 | 9 488 | 6 | C2 | CC BY 4.0 |
| `acl-en-bert` | en | informatique (TAL) | article | 16 | 63 625 | 10 | C3 | CC BY 4.0 |
| `nist-en-sp1270` | en | éthique de l'IA | rapport | 86 | 224 996 | 20 | C3 | domaine public |
| `ec-fr-etat-union-2026` | fr | géopolitique | discours officiel | 17 | 56 022 | 10 | C1 | CC BY 4.0 |
| `insee-fr-micro-entrepreneurs` | fr | économie (entrepreneuriat) | étude statistique (page web) | — | 25 708 | 8 | C1 | Licence Ouverte 2.0 |

### Répartition

| | `dev` | `test` | Total |
|---|---|---|---|
| Documents FR / EN | 11 / 5 | 14 / 3 | 25 / 8 |
| Questions FR / EN | 126 / 56 | 146 / 36 | 272 / 92 (75 % FR) |
| C0 / C1 / C2 / C3 | 6 / 1 / 5 / 4 | 1 / 7 / 6 / 3 | 7 / 8 / 11 / 7 |
| Moins de 5 pages / 5 à 19 / 20 à 49 / 50 et plus | 6 / 4 / 6 / 0 | 2 / 4 / 8 / 3 | 8 / 8 / 14 / 3 |

Les longueurs des textes sans pages sont comptées à 3 000 caractères par page.

## 3. Les jeux `dev` et `test`

- **`dev`** sert à itérer : on le lance autant qu'on veut. Il contient les suites `mini`, `fiction` et `long`, qui ont servi à régler les prompts depuis la PR #1 (`tuning_exposed: true`). Un document vu pendant le réglage ne peut jamais entrer dans `test` : le manifeste refuse de se charger.
- **`test`** est réservé aux jalons : changement de modèle, version publiée, décision produit. Il se lance au plus **3 fois par version du benchmark** (`test_reads_per_version`), avec une raison écrite (`--reason`), enregistrée dans `history.jsonl`. Au-delà, la commande refuse : il faut une nouvelle version du benchmark.
- **Pourquoi cette règle :** chaque lecture du jeu de test qui influence une décision l'use un peu. Régler un prompt jusqu'à ce que le test monte revient à apprendre le test (Recht et al., 2019 ; Dwork et al., 2015). Le détail est dans la [stratégie](../../../docs/research/BENCHMARK_STRATEGY.md), §3.

## 4. Niveaux

| Niveau | Documents | Questions | Coût estimé sans juge | Usage |
|---|---|---|---|---|
| `smoke` | 3 (`mini-fr-revolution-francaise`, `mini-en-vaccines`, `fiction-fr-archipel-kerstal`) | 28 | ≈ 0,10 $ | Vérifier qu'un changement ne casse rien ; ne détecte que les écarts de plus de 15 points |
| `dev` | 16 | 182 | ≈ 0,64 $ | Itérer, comparer deux configurations |
| `test` | 17 | 182 | ≈ 0,64 $ | Jalons seulement (§3) |
| `full` | 33 | 364 | ≈ 1,27 $ | Référence d'une version ; `dev` puis `test` |

Les coûts sont ceux de `quiztonic bench estimate`, à 0,0035 $ par question tant qu'aucun run de la même configuration n'existe ; ensuite, le coût mesuré au dernier run. Le juge ajoute environ 0,018 $ par question jugée.

**Ce qu'un run peut détecter.** Écart minimal détectable entre deux runs (risque 5 %, puissance 80 %), sur un taux de livraison de 95 % :

| Questions | Runs indépendants | Runs appariés (même document, ρ = 0,5) |
|---|---|---|
| 28 (`smoke`) | 16 points | 12 points |
| 182 (`dev`) | 6 points | 4,5 points |
| 364 (`full`) | 4,5 points | 3,2 points |

Sur un taux de 27 % (rejet au premier passage), ces écarts doublent. Les seuils de régression du manifeste (3 points sur la livraison) ne sont donc fiables qu'en comparaison appariée sur `full`, ou en répétant les runs (`--repeat`).

## 5. Contamination

Un modèle qui a lu un document pendant son entraînement peut répondre sans le lire : le benchmark mesurerait alors sa mémoire, pas QuizTonic. Chaque document a un niveau :

| Niveau | Sens | Documents |
|---|---|---|
| C0 | Écrit pour QuizTonic, jamais publié ailleurs | 7 (dont 3 aux faits inventés : `fiction-*`) |
| C1 | Premier dépôt public après juin 2026, date de fin d'entraînement du modèle de génération de référence | 8 |
| C2 | Public, peu exposé (dépôt récent mais antérieur, thèse soutenue avant son dépôt) | 11 |
| C3 | Très repris en ligne : Project Gutenberg, MDN, BERT, texte officiel | 7 |

- La référence est notée dans le manifeste (`contamination_reference`). Un C1 ne le reste que pour les modèles plus anciens que juin 2026 : avec un modèle plus récent, le rapport doit lire C1 comme C2.
- `acl-en-bert` est une **sonde** : l'article est connu de tous les modèles. Si un changement fait bondir ses résultats seuls, c'est de la mémoire.
- Les documents aux faits inventés (`fiction-*`, dont `fiction-fr-glaciers-valdessie` en test) mesurent la **devinabilité** : une question qu'un modèle réussit sans le document sur ces textes est un défaut de la question, pas un savoir.
- Les rapports présentent les résultats par niveau de contamination. Un écart C0/C1 contre C3 est un signal, pas une preuve (§6 de la stratégie).

## 6. Formats et variantes

Le fichier principal (`main`) de chaque document est celui que lit le run : texte, Markdown ou PDF à couche texte. Les variantes portent **le même contenu dans d'autres formats**, pour mesurer en P1 l'effet du format sur la qualité, à contenu égal :

| Type | Origine | Documents |
|---|---|---|
| `native` | Export d'origine de l'auteur (DOCX, PPTX, ODT, ODP, EPUB) | `zenodo-en-metadata-guide` (DOCX, ODT), `zenodo-en-model-cards` (PPTX, ODP), `datagouv-fr-si-vaccin` (DOCX), `datagouv-fr-programme-maternelle` (ODT, EPUB), `mini-*` et `long-fr-thiers-revolution` (texte source du PDF) |
| `generated` | Produit par `evals/bench/variants.py` à partir d'un Markdown structuré, puis commité | `mini-fr-photosynthese`, `fiction-fr-archipel-kerstal`, `fiction-en-halvren-tide-clock`, `fiction-fr-glaciers-valdessie` : PDF texte, DOCX (vrais styles de titres), PPTX (au plus 5 puces par diapositive), page HTML avec en-tête, menu et pied de page, PDF scanné (150 dpi, inclinaison 0,7°, JPEG qualité 55) |

Les variantes générées sont commitées et figées : une nouvelle version d'une bibliothèque de rendu ne peut pas les changer en silence. Le bruit des scans n'est pas reproductible, ce qui est une autre raison de les figer. La phase (`P0`, `P1`, `P2`) de chaque fichier dit quand QuizTonic saura le lire.

## 7. Composants

| Composant | État | Contenu |
|---|---|---|
| `components/verifier/` | référence en 1.2.0, contrôle ponctuel en 1.3.0 | Le [guide d'annotation](components/verifier/GUIDE.md) et le partage des documents ([`selection.yaml`](components/verifier/selection.yaml)) sont figés en 1.0.0, avant le run de référence. En 1.1.0 : les 220 questions candidates tirées de ce run (`items-human.jsonl`, `items-llm.jsonl`, 110 chacun) et une première passe de Claude à l'aveugle (`labels-claude.json`). En 1.2.0 : la **référence d'annotation, faite par des modèles, sans contrôle humain** ([guide](components/verifier/GUIDE.md), §10). Claude avec un raisonnement poussé (`labels-claude-high.json`) et Mistral Large (`labels-mistral-large.json`) étiquettent chaque option avec une justification ; un arbitrage (`labels-arbitration.json`) tranche les questions où leurs verdicts divergent ; `labels-final.json` donne pour chaque question les étiquettes retenues, leur source et leur confiance. Le score de Claude sur Belebele mesure sa fiabilité. C'est la référence du vérifieur (N-2) et la calibration du juge. En 1.3.0 : **un contrôle ponctuel par une personne** (`labels-human-spotcheck.json`, 5 questions étiquetées par Baptiste, dont 4 en confiance basse). Il ne remplace pas la référence : ses 2 désaccords sont marqués « contestés », et les mesures du vérifieur se donnent avec la référence telle quelle et corrigée par la personne (`quiztonic bench agreement --corrected-by`, [guide](components/verifier/GUIDE.md), §11). |
| `components/belebele/` | prêt (1.1.0) | 100 questions de lecture publiques corrigées par des humains (Belebele, CC BY-SA 4.0), chacune en français et en anglais, une par passage. `quiztonic bench belebele` les fait vérifier telles quelles puis avec une clé fausse glissée exprès : faux rejets du vérifieur sur des clés justes, et détection des clés fausses, sans temps humain. `quiztonic bench belebele-labels` y mesure la fiabilité d'un annotateur. Les questions inversées (« Laquelle n'est pas… ») sont comptées à part. |
| `components/ocr/` | phase P1 | 19 pages imprimées anciennes (9 FR, 10 EN ; scans du domaine public sur Wikimedia Commons) et leur transcription relue sur Wikisource, vérité terrain du taux d'erreur de caractères (CER, F-35). Les images sont téléchargées dans `downloads/ocr/`. |

## 8. Fichiers et intégrité

```
bench-v1/
├── manifest.yaml        documents, splits, options, fichiers (SHA-256 et taille), niveaux, seuils
├── SHA256SUMS           empreinte de chaque fichier commité ; son empreinte est épinglée dans les tests
├── README.md            cette fiche
├── CHANGELOG.md         une entrée par version
├── LICENSE.md           licence et attribution de chaque document
├── documents/<id>/      fichiers commités : textes, PDF générés, variantes
├── components/          verifier/, belebele/ et ocr/
└── downloads/           fichiers téléchargés (ignoré par git), vérifiés par SHA-256
```

- **Deux empreintes protègent la version** (`tests/unit/test_bench_freeze.py`) :
  - l'empreinte de `SHA256SUMS`, par version : toucher un seul fichier commité, même ce README, fait échouer les tests ;
  - l'empreinte du **cœur** (documents, splits, options, empreinte des fichiers lus, niveaux, seuils), par version majeure : elle ne change jamais dans `bench-v1`. Deux runs ne se comparent que s'ils ont le même cœur.
- **Les téléchargements** (41 Mo : 29 fichiers de documents et 19 images OCR) ne sont pas dans git. `make bench-fetch` les prend dans l'ordre : déjà présents, copie depuis le corpus, archive de la release GitHub `bench-v1` (copie immuable), puis URL d'origine (versionnée : HAL `v1`/`v2`, enregistrement Zenodo, commit MDN). Un fichier n'est gardé que si son SHA-256 correspond au manifeste.
- **La release suit le dépôt.** `make bench-fetch` lit la release du dépôt courant (`gh release download`). Le dépôt doit être recréé avant de devenir public : il faut alors recopier la release `bench-v1` et son archive `bench-v1-downloads.tar` dans le nouveau dépôt, sous le même nom, avant de supprimer l'ancien. Sans elle, les fichiers ne reviennent que par les URL d'origine, qui peuvent disparaître.
- **`make bench-verify`** compare le dossier à `SHA256SUMS` et au manifeste ; **`make bench-check`** compare ce qu'extrait l'ingestion actuelle à l'empreinte enregistrée dans `evals/results/bench-v1/ingestion.json`. Un écart signifie que le code d'ingestion a changé : deux runs de part et d'autre ne lisent plus le même texte.

## 9. Versions

Le numéro suit le versionnage sémantique, comme TensorFlow Datasets et Croissant :

| Changement | Version | Exemple |
|---|---|---|
| Ce que mesure un run change : document ajouté, retiré ou corrigé, options, niveaux, seuils | **majeure**, nouveau dossier `bench-v2/` | Remplacer un PDF défectueux |
| Ajout qui ne change pas les runs existants | **mineure** (1.1.0, 1.2.0, 1.3.0) | Étiquettes du vérifieur, nouvelle variante de format |
| Documentation seule | **corrective** (1.0.1) | Corriger une attribution dans `LICENSE.md` |

- **On ne corrige jamais en place.** Une erreur trouvée dans un document se note dans `ERRATA.md` (version corrective) et se corrige dans la version majeure suivante. MMLU contient 6,5 % d'erreurs et SWE-bench Verified a dû être abandonné : corriger en silence aurait rendu tous les anciens résultats incomparables.
- **Pont entre versions majeures.** Le premier run de `bench-v2` rejoue aussi la configuration de référence de `bench-v1`, pour relier les deux historiques.
- **Une version mineure** régénère `SHA256SUMS`, ajoute son empreinte dans le test de gel, à côté de la précédente, et une entrée au CHANGELOG. Le cœur ne bouge pas.

## 10. Limites connues

- **Page de garde HAL.** Les 12 PDF de HAL et DUMAS commencent par la page de garde de l'archive (environ 95 mots identiques). C'est ce que télécharge un étudiant, donc c'est gardé. Mais une question sur cette page est inutile. Le plan découpe le document en zones égales, et la première zone peut tomber dessus. À surveiller dans les rapports.
- **Données personnelles des auteurs.** Ces pages de garde et de titre contiennent parfois un courriel ou une date de naissance. Les auteurs les ont publiées sous licence libre, mais une question qui les cite serait un défaut.
- **Formules.** `hal-fr-magnetostatique`, `hal-fr-optimisation` et `hal-fr-cinetique-chimique` perdent l'ordre de leurs formules à l'extraction : c'est un cas réel de cours scientifique.
- **Diaporamas** : 3 sur 33. `zenodo-en-model-cards` a une diapositive image sans texte (page 17), `hal-fr-graphes-connaissances` deux pages sautées.
- **L'anglais est minoritaire** (25 % des questions) : le public visé est francophone. Les résultats anglais ont de larges intervalles.
- **Pas de notes manuscrites, d'audio ni de vidéo** : hors périmètre v1.
- **Référence du vérifieur faite par des modèles.** Depuis 1.2.0, les étiquettes viennent de modèles. Claude, l'annotateur principal, juge des questions écrites par un autre modèle Claude (biais de famille) ; Mistral Large sert de second avis, mais une erreur partagée par les deux passerait. Son score sur Belebele porte sur des passages courts. Les mesures du vérifieur se donnent par lot et avec la confiance des étiquettes ([guide](components/verifier/GUIDE.md), §10).
- **Les défauts en confiance basse sont fragiles** (1.3.0). Une personne a vérifié 5 questions, dont 4 en confiance basse : même verdict sur 3, verdict contraire sur 2, où la référence voyait un défaut et la personne une question saine (dans les deux cas, elle rejoint Mistral contre Claude et l'arbitrage). La référence ne compte que 12 défauts, 10 en confiance basse : chacun pèse environ 8 points de sensibilité, et les 2 contestés la font baisser de 5 points sous la règle (b) (75 % → 70 %). Le critère N-3 sur la sensibilité ne se tranche pas avec cette référence ([guide](components/verifier/GUIDE.md), §11).
- **Texte extrait aplati, illisible pour une personne : `hal-fr-pensee-economique`** (1.3.0). L'ingestion fusionne les retours à la ligne simples et ne garde que les lignes vides (DESIGN §4.3). Or le texte d'un PDF n'a jamais de ligne vide : chaque page devient un seul paragraphe. Pour ce cours, un plan à puces (chapitres, numéros, tirets, sous-puces lues comme la lettre « o »), les 11 pages deviennent chacune un bloc d'environ 2 000 caractères sans structure ; une personne ne s'y retrouve pas (Baptiste n'a pas pu répondre à `v1-h-0010`). L'ordre de lecture est juste (une seule colonne) et la césure n'est pas en cause (seules des dates coupées en fin de ligne gardent une espace : « 1806- 1873 »). Le même aplatissement touche presque tous les PDF du benchmark (environ un paragraphe par page), moins gênant sur une prose suivie. Les modèles lisent ce même texte ; les citations ne sont pas touchées. Corriger l'ingestion changerait ce que lisent les runs (`make bench-check`) : c'est un chantier à part.
- **Le jeu de test n'a que 17 documents.** Les intervalles se calculent par document (§4 de la stratégie) : avec 17 unités, ils restent larges.
- **Contacts presse.** La dernière page de `ec-fr-etat-union-2026` donne les noms et numéros professionnels des porte-parole. Une question qui les cite est un défaut, comme une question sur une page de garde.

## 11. Quand retirer ou remplacer la version

Créer `bench-v2` quand l'un de ces cas se présente :

- un document se révèle défectueux (texte illisible, licence douteuse) : noté d'abord dans `ERRATA.md` ;
- le benchmark sature : livraison au-dessus de 98 % et clé exacte du juge au-dessus de 95 % sur deux versions de suite, il ne distingue plus les configurations ;
- la contamination est établie : les C1 deviennent C2 dès qu'un modèle de la configuration a une date de fin d'entraînement postérieure à leur dépôt, et il faut alors de nouveaux documents récents ;
- le jeu de test a épuisé ses lectures et une décision importante en demande une de plus.
