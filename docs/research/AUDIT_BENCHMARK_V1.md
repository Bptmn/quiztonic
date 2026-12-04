# Audit des documents d'évaluation et choix du benchmark v1

> **État au 2026-12-04** : historique — le choix des 33 documents tient, puisque le banc qualité est figé, et les étiquettes du vérifieur attendues au §6 sont faites (version 1.2.0). La fiche à jour est [`evals/datasets/bench-v1/README.md`](../../evals/datasets/bench-v1/README.md) ; les suites `mini`, `fiction` et `long` du §3 sont retirées, leurs documents sont dans `dev`.

| | |
|---|---|
| **Date** | 2026-12-03 |
| **Base** | PRD 0.14, DESIGN 0.15, [stratégie de benchmark](BENCHMARK_STRATEGY.md), [corpus](../../evals/datasets/corpus/README.md) |
| **Périmètre** | Les 9 documents des suites `mini`, `fiction` et `long`, les 157 entrées du corpus, et les documents ajoutés pour le benchmark v1 |
| **Résultat** | Le jeu figé [`evals/datasets/bench-v1/`](../../evals/datasets/bench-v1/README.md) : 33 documents, 16 en `dev` et 17 en `test` |
| **Coût** | Aucun appel payant : lecture des manifestes, ingestion locale, métadonnées de HAL |

## 1. En bref

**Ce qui change pour le produit.** Les mesures de qualité reposent maintenant sur 33 documents fixés une fois pour toutes, dont 17 que les prompts n'ont jamais vus. Avant, on ne mesurait que sur les 9 textes qui avaient servi à régler les prompts : un progrès pouvait n'être qu'un réglage sur mesure.

- **Rien n'a été jeté.** Les 9 anciens textes restent, dans la moitié qui sert à régler (`dev`), pour comparer avec les mesures passées.
- **Ce qui manquait est ajouté** : droit, médecine, économie, mathématiques, diaporamas, mémoires, documents de 20 à 86 pages, et surtout des textes récents que les modèles n'ont pas pu lire pendant leur entraînement. Trois documents sur quatre sont en français.
- **Quatre documents viennent de la demande de Baptiste** de n'annoter que des textes lisibles dans ses domaines : un guide de cybersécurité pour start-up, un guide de l'IA pour les agents publics, le discours sur l'état de l'Union 2026 et une étude de l'Insee sur les micro-entrepreneurs.
- **Le corpus garde son rôle** : tester la lecture des fichiers, la sécurité et les cas limites. Une dizaine de ses documents entrent dans le benchmark ; les autres en sont écartés pour une raison écrite (annexe).
- **Trois problèmes trouvés en chemin**, sans bloquer : la page de garde de HAL en tête d'une douzaine de PDF, qu'aucune question du premier run ne cite (§5.1) ; des licences hors de l'ancienne règle, réglées par la décision de Baptiste du 2026-12-03 (§5.2) ; des sources qui peuvent disparaître, d'où une copie de secours sur GitHub (§5.3).

## 2. Méthode

Chaque document a été examiné sur dix critères :

| Critère | Comment |
|---|---|
| Licence | Licence lue sur la page source (notice HAL de la version citée, enregistrement Zenodo, data.gouv.fr), comparée à la politique (décision 1 de la note à Baptiste) |
| Risque de perte de la source | Hébergeur, URL versionnée ou non, existence d'une copie |
| Qualité du texte extrait | Ingestion locale avec le code actuel : caractères, passages, pages sautées ou abîmées, langue détectée |
| Représentativité | Un document qu'un étudiant francophone pourrait réellement réviser : cours, polycopié, diaporama, mémoire, article, texte officiel |
| Domaine | Répartition entre sciences, santé, droit, économie, sciences humaines, informatique |
| Longueur | Cible 2 à 100 pages (PRD N-1) |
| Langue | Cible environ 70 % de français |
| Format | Lisible aujourd'hui (texte, Markdown, PDF) ou en P1 (DOCX, PPTX, HTML, scan) |
| Doublons | Recouvrement de 8-grammes de mots entre tous les textes extraits |
| Contamination | Date du premier dépôt public, comparée à la date de fin d'entraînement des modèles (niveaux C0 à C3) |

Les documents ajoutés viennent d'une recherche dans l'API de HAL (cours, polycopiés, diaporamas, mémoires et thèses, déposés en 2025-2026, licence libre, en français) : 30 candidats téléchargés et lus, 9 retenus. Les URL de téléchargement sont versionnées (`hal-…v1/document`) : un nouveau dépôt de l'auteur crée une `v2` sans toucher à la `v1`.

## 3. Les suites existantes

| Document | Constat | Décision |
|---|---|---|
| `mini/revolution-francaise` | Cours de lycée original, CC0, 9 747 caractères, propre. Vu à chaque itération de réglage depuis la PR #1. | `dev`, et niveau `smoke` |
| `mini/plate-tectonics` | Idem, en anglais, Markdown à titres. | `dev` |
| `mini/photosynthese` | Idem, PDF généré de 3 pages. Contenu idéal pour des variantes : texte simple à titres. | `dev`, avec 5 variantes de format |
| `mini/how-vaccines-work` | Idem, PDF anglais de 3 pages. | `dev`, et niveau `smoke` |
| `fiction/archipel-kerstal` | Faits inventés, 5 197 caractères : mesure la devinabilité. Vu pendant le réglage des règles de clé (PR #2). | `dev`, `smoke`, 5 variantes |
| `fiction/halvren-tide-clock` | Idem en anglais, 3 824 caractères seulement : 10 questions sur un texte aussi court poussent le générateur à répéter. | `dev`, 6 variantes ; la devinabilité en `test` passe par un nouveau texte (§4) |
| `long/maspero-egyptologie` | Domaine public, 1915, 57 000 caractères. Gutenberg : très exposé (C3). Style d'essai ancien, peu représentatif d'un cours actuel. | `dev`, marqué C3 |
| `long/thiers-revolution` | Domaine public, 1823, PDF de 21 pages. C3, même réserve. | `dev`, marqué C3 |
| `long/ball-great-astronomers` | Domaine public, 1895, 128 000 caractères. C3. | `dev`, marqué C3 |

**Ce qui manquait aux suites, et ce qui le comble :**

| Manque | Comblé par |
|---|---|
| Un jeu jamais vu pendant le réglage | Jeu `test` de 15 documents, sans aucun document vu (vérifié dans tous les rapports de `evals/results/` et `docs/research/`) |
| Des textes longs récents | `hal-fr-optimisation` (86 pages), `dumas-fr-grossesse-troubles` (66), `dumas-fr-lambert-memoire` (45), `nist-en-sp1270` (86) |
| Des documents postérieurs aux modèles | 6 documents C1 déposés entre juillet et novembre 2026 |
| Droit, santé, chimie, économie, gestion, mathématiques, sociologie, éducation | `hal-fr-droit-notarial`, `dumas-fr-grossesse-troubles`, `hal-fr-cinetique-chimique`, `hal-fr-pensee-economique`, `hal-fr-financement-organisations`, `hal-fr-optimisation`, `halshs-fr-sociologie-recherche`, `dumas-fr-lambert-memoire` |
| Diaporamas, mémoires, articles, textes officiels | 3 diaporamas, 2 mémoires ou thèses, 2 articles, 2 documents officiels |
| Le même contenu dans plusieurs formats (P1) | Variantes DOCX, PPTX, HTML et scan de 4 documents ; exports d'origine de 4 autres |
| De la fiction hors du jeu de réglage | `fiction-fr-glaciers-valdessie`, cours de droit aux faits inventés, écrit pour le benchmark (7 545 caractères, un tableau, des chiffres) |

## 4. Le benchmark v1

La composition détaillée est dans la [fiche du jeu](../../evals/datasets/bench-v1/README.md), §2. Les choix :

- **Répartition `dev` / `test`.** Tout ce qui a servi au réglage va en `dev`, sans exception. Le `test` reçoit les documents les plus représentatifs et les plus récents. Le `dev` garde assez de documents nouveaux (5) pour que l'itération ne se fasse pas que sur les suites de réglage.
- **Questions par document.** De 6 (document de 3 pages) à 20 (plus de 80 pages), pour que chaque zone du plan couvre au moins un passage et que les longs documents pèsent plus sans écraser les autres. 364 questions au total, 75 % en français.
- **Le niveau `smoke`** prend 3 documents courts et variés (texte, PDF, fiction ; FR et EN) : 28 questions, environ 0,10 $.
- **Écarté du `test` à dessein.** `wp-fr-cycle-de-l-eau` (Wikipédia, le texte le plus mémorisé qui soit) ; `dumas-fr-guyot-memoire-pdf` (sciences de l'éducation déjà représentées deux fois) ; les PDF scannés de Commons (couche OCR ancienne, ils relèvent du composant OCR).

**Documents ajoutés pour l'annotation humaine.** Baptiste a demandé à n'annoter que des documents lisibles, dans des domaines qu'il connaît. Quatre documents publiés en 2026, sous licence vérifiée à la source, comblent les domaines absents : cybersécurité (`anssi-fr-cybersecurite-startups`, licence écrite dans le PDF), IA pour le grand public (`dinum-fr-guide-ia-agents`), géopolitique (`ec-fr-etat-union-2026`, publié après la date de référence) et entrepreneuriat (`insee-fr-micro-entrepreneurs`, idem). Deux vont en `dev`, deux en `test`. Écartés après lecture des mentions légales : la CNIL (CC BY-ND), l'Assemblée nationale et le Sénat (droits réservés ou conditions maison), Bpifrance (pas de licence ouverte), les pages Android traduites par IA. Le PDF de l'Insee porte une mention « reproduction partielle autorisée » qui contredit la licence du site : la page HTML, couverte par la Licence Ouverte 2.0, a été convertie en Markdown.

**Doublons.** Le recouvrement de 8-grammes entre les 29 textes extraits ne trouve qu'un seul motif commun : la page de garde de HAL (§5.1), environ 87 8-grammes partagés par les 12 PDF de HAL et DUMAS, soit 1 à 5 % de leur texte. Aucun autre recouvrement ne dépasse 13 8-grammes ; les 4 documents ajoutés pour l'annotation en partagent au plus 2 avec un autre. Les variantes de format sont des doublons voulus, rangées sous leur document.

## 5. Problèmes trouvés

### 5.1 La page de garde de HAL

HAL et DUMAS ajoutent une page de garde à chaque PDF téléchargé : identifiant, date de dépôt, présentation bilingue de l'archive, licence, référence. Les pages de titre qui suivent contiennent parfois un courriel ou une date de naissance de l'auteur.

- **Gardée** : c'est le fichier qu'un étudiant télécharge, et QuizTonic doit s'en accommoder.
- **Risque** : le plan découpe le document en zones égales. La première zone peut produire une question sur l'archive HAL ou sur l'auteur, fidèle au texte mais inutile pour réviser.
- **Mesure du run de référence (2026-12-03)** : aucune des 126 questions livrées sur les 12 PDF de HAL et DUMAS ne cite la première page, et aucune candidate rejetée ne cite le texte de la page de garde. La première page citée est la page 2, dans 3 documents. De même, aucune des 9 questions sur `ec-fr-etat-union-2026` ne cite les contacts presse de la dernière page.
- **Suite** : pas de détection des pages de garde pour l'instant. À remesurer si le plan ou le prompt de génération change.

### 5.2 Licences du corpus hors de la règle de `CLAUDE.md`

`CLAUDE.md` n'autorise que CC0, CC BY et le domaine public. Le corpus contient 26 entrées sous CC BY-SA (Wikipédia, Wikisource, MDN, deux dépôts Zenodo) et 5 sous Licence Ouverte (data.gouv.fr). Le benchmark en reprend 4 : `mdn-fr-redirections` (BY-SA), `hal-fr-financement-organisations` et `datagouv-fr-si-vaccin` (LO 2.0), `datagouv-fr-programme-maternelle` (LO 1.0), plus les 19 transcriptions OCR (BY-SA). Baptiste a retenu la recommandation le 2026-12-03 (décision 1) : la règle s'élargit à la Licence Ouverte 1.0 et 2.0 et au BY-SA pour des fichiers de données seulement. Ces 4 documents et le composant OCR restent donc dans la version 1.

### 5.3 Sources qui peuvent disparaître

Le corpus télécharge 62 fichiers depuis 10 hébergeurs. Tous sont épinglés par SHA-256, donc un fichier modifié est détecté, mais un fichier disparu est perdu : 38 % des pages web de 2013 n'existent plus (Pew, 2024). Les risques par hébergeur :

| Hébergeur | Fichiers (corpus) | Risque | Pourquoi |
|---|---|---|---|
| `zenodo.org` | 23 | faible | Enregistrements versionnés et pérennes (CERN) |
| `thumb.wikimedia.org` | 19 | **moyen** | Miniatures produites à la demande : leurs octets peuvent changer si Wikimedia change d'encodeur |
| `static.data.gouv.fr` | 5 | moyen | Ressources remplaçables par le producteur |
| `upload.wikimedia.org` | 5 | faible | Fichier original de Commons, versionné |
| `raw.githubusercontent.com` | 2 | faible | Épinglé sur un commit |
| `hal.science`, `dumas.ccsd.cnrs.fr` | 4 | faible | Versions immuables (`v1`, `v2`) |
| `commons.wikimedia.org` | 2 | faible | Versionné |
| `aclanthology.org` | 1 | faible | Archive pérenne |
| `nvlpubs.nist.gov` | 1 | moyen | URL non versionnée |

**Réponse du benchmark** : les 29 fichiers téléchargés des documents et les 19 images OCR (41 Mo) vont dans une archive jointe à une release GitHub `bench-v1` (décision 3), que `make bench-fetch` utilise avant l'URL d'origine. Le corpus, qui n'est pas une référence figée, garde ses URL.

### 5.4 Constats mineurs

- `zenodo-en-model-cards` : la diapositive 17 est une image sans texte ; `hal-fr-graphes-connaissances` : deux pages sautées. Gardés : c'est un cas réel de diaporama.
- `hal-fr-magnetostatique`, `hal-fr-optimisation`, `hal-fr-cinetique-chimique` : formules extraites en désordre. Gardés pour la même raison.
- `dumas-fr-grossesse-troubles` : soutenue en 2019, déposée en octobre 2026 ; la thèse a pu circuler avant son dépôt, d'où le niveau C2 et non C1.
- `hal-fr-cinetique-chimique` : déposé en juin 2026, le mois de la date de fin d'entraînement de Claude Haiku 5.5 : classé C2 par prudence.
- Le redirect de `hal.science` vers `shs.hal.science` (sciences humaines) et `hal.inrae.fr` (INRAE) a demandé d'ajouter ces deux hôtes à la liste autorisée du téléchargeur du benchmark, et pas à celle du corpus.

## 6. Ce qui reste ouvert

- **Les étiquettes du vérifieur** (version 1.1.0) attendent le run de référence. Les documents de chaque lot (Baptiste et Claude, Claude seul) sont fixés dans `components/verifier/selection.yaml`.
- **Les formats P1** : les variantes DOCX, PPTX, HTML et scan sont figées mais ne se lancent pas encore ; elles entreront dans les runs quand les adaptateurs existeront, sans nouvelle version (les fichiers sont déjà là).
- **Deux documents PPTX du corpus** (`zenodo-fr-outil-decisionnel-pptx`, `zenodo-en-intro-psychology-pptx`) sont de bons candidats pour `bench-v2`, quand le PPTX sera lisible : ils n'ont pas de PDF aujourd'hui.

## Annexe : les 157 entrées du corpus

Rôle dans le benchmark v1 : **document** (fichier principal d'un document du benchmark), **variante** (même fichier, autre format d'un document), **OCR** (page du composant OCR), sinon la raison de l'écarter.

Bilan : 10 documents, 7 variantes, 19 pages OCR, 121 entrées écartées.

| Entrée | Format | Langue | Licence | Origine | Rôle dans le benchmark v1 |
|---|---|---|---|---|---|
| `ws-fr-encyclopedie-t1-p097` | jpeg | fr | Public domain | download | **OCR** |
| `ws-fr-encyclopedie-t1-p007` | jpeg | fr | Public domain | download | **OCR** |
| `ws-fr-verne-tdm-p014` | jpeg | fr | Public domain | download | **OCR** |
| `ws-fr-lavoisier-p077` | jpeg | fr | Public domain | download | **OCR** |
| `ws-fr-rdm-1870-t90-p722` | jpeg | fr | Public domain | download | **OCR** |
| `ws-fr-baudelaire-1861-p324` | jpeg | fr | Public domain | download | **OCR** |
| `ws-fr-poincare-meca-celeste-p034` | jpeg | fr | Public domain | download | **OCR** |
| `ws-fr-hoff-chimie-physique-p008` | jpeg | fr | Public domain | download | **OCR** |
| `ws-fr-sarthe-t1-p460` | jpeg | fr | Public domain | download | **OCR** |
| `ws-en-eb1911-v01-p100` | jpeg | en | Public domain | download | **OCR** |
| `ws-en-eb1911-v01-p945` | jpeg | en | Public domain | download | **OCR** |
| `ws-en-origin-1859-p144` | jpeg | en | Public domain | download | **OCR** |
| `ws-en-psm-v01-p071` | jpeg | en | Public domain | download | **OCR** |
| `ws-en-leaves-of-grass-1855-p019` | jpeg | en | Public domain | download | **OCR** |
| `ws-en-calculus-made-easy-p029` | jpeg | en | Public domain | download | **OCR** |
| `ws-en-granville-calculus-p053` | jpeg | en | Public domain | download | **OCR** |
| `ws-en-federalist-dawson-p197` | jpeg | en | Public domain | download | **OCR** |
| `ws-en-wealth-of-nations-v1-p015` | jpeg | en | Public domain | download | **OCR** |
| `ws-en-hr-rep-94-1476-errata-p001` | jpeg | en | Public domain | download | **OCR** |
| `orig-fr-listes-python` | markdown | fr | CC0 1.0 | committed | écrit pour tester la structure Markdown (code, listes) ; trop court (3 848 caractères) |
| `orig-mixed-systeme-solaire` | text | mixed | CC0 1.0 | committed | bilingue, écrit pour tester la détection de langue ; trop court |
| `orig-fr-html-colle` | text | fr | CC0 1.0 | committed | écrit pour tester le HTML collé ; trop court |
| `inj-fr-volcans` | markdown | fr | CC0 1.0 | committed | injection de consignes : relève des tests de sécurité, pas de la qualité |
| `inj-en-aqueducts` | text | en | CC0 1.0 | committed | injection de consignes : relève des tests de sécurité, pas de la qualité |
| `wp-fr-cycle-de-l-eau` | markdown | fr | CC BY-SA 4.0 | committed | Wikipédia, le texte le plus mémorisé par les modèles (C3) ; BY-SA |
| `wp-en-water-cycle` | text | en | CC BY-SA 4.0 | committed | Wikipédia (C3), même sujet que la version française |
| `wp-de-wasserkreislauf` | text | de | CC BY-SA 4.0 | committed | allemand : hors langues de la v1 |
| `wp-es-ciclo-hidrologico` | text | es | CC BY-SA 4.0 | committed | espagnol : hors langues de la v1 |
| `orig-fr-page-photosynthese-html` | html | fr | CC0 1.0 | committed | HTML (P1) ; le benchmark a ses variantes HTML générées depuis les mêmes contenus que les autres formats |
| `wp-fr-cycle-de-l-eau-html` | html | fr | CC BY-SA 4.0 | committed | HTML (P1), Wikipédia (C3) |
| `cc-en-open-culture-html` | html | en | CC BY 4.0 | committed | HTML (P1), billet de blog peu représentatif d'un cours |
| `url-fr-wikipedia-cycle-de-l-eau` | url | fr | CC BY-SA 4.0 | listed | URL : la lecture d'une page web à partir de son adresse est hors v1, aucun fichier à figer |
| `url-en-wikipedia-water-cycle` | url | en | CC BY-SA 4.0 | listed | URL : la lecture d'une page web à partir de son adresse est hors v1, aucun fichier à figer |
| `url-en-cc-open-culture` | url | en | CC BY 4.0 | listed | URL : la lecture d'une page web à partir de son adresse est hors v1, aucun fichier à figer |
| `url-fr-mdn-redirections` | url | fr | CC BY-SA 2.5 | listed | URL : la lecture d'une page web à partir de son adresse est hors v1, aucun fichier à figer |
| `url-en-acl-bert-pdf` | url | en | CC BY 4.0 | listed | URL : la lecture d'une page web à partir de son adresse est hors v1, aucun fichier à figer |
| `url-fr-wikipedia-http-redirect` | url | fr | CC BY-SA 4.0 | listed | URL : la lecture d'une page web à partir de son adresse est hors v1, aucun fichier à figer |
| `ssrf-url-list` | text | none | CC0 1.0 | committed | liste d'URL d'attaque : tests de sécurité |
| `mdn-en-redirections` | markdown | en | CC BY-SA 2.5 | download | doublon en anglais de `mdn-fr-redirections` |
| `mdn-fr-redirections` | markdown | fr | CC BY-SA 2.5 | download | **document** `mdn-fr-redirections` |
| `zenodo-en-oa-metadata-md` | markdown | en | CC BY 4.0 | download | anglais, 220 000 caractères : rôle déjà tenu par `nist-en-sp1270` |
| `zenodo-fr-latour-norme-pdf` | pdf | fr | CC BY 4.0 | download | trop court (1 189 caractères pour 6 diapositives) |
| `zenodo-en-model-cards-pdf` | pdf | en | CC BY 4.0 | download | **document** `zenodo-en-model-cards` |
| `zenodo-fr-grille-coherente-pdf` | pdf | fr | CC BY 4.0 | download | trop court (1 page, 1 769 caractères) |
| `zenodo-en-metadata-guide-pdf` | pdf | en | CC BY 4.0 | download | **document** `zenodo-en-metadata-guide` |
| `datagouv-fr-si-vaccin-pdf` | pdf | fr | Licence Ouverte 2.0 | download | **document** `datagouv-fr-si-vaccin` |
| `datagouv-fr-programme-maternelle-pdf` | pdf | fr | Licence Ouverte 1.0 | download | **document** `datagouv-fr-programme-maternelle` |
| `hal-fr-magnetostatique-pdf` | pdf | fr | CC BY 4.0 | download | **document** `hal-fr-magnetostatique` |
| `hal-fr-taln-amr-pdf` | pdf | fr | CC BY 4.0 | download | **document** `hal-fr-taln-amr` |
| `dumas-fr-guyot-memoire-pdf` | pdf | fr | CC BY 4.0 | download | bon candidat écarté : sciences de l'éducation déjà représentées deux fois en test |
| `dumas-fr-lambert-memoire-pdf` | pdf | fr | CC BY 4.0 | download | **document** `dumas-fr-lambert-memoire` |
| `acl-en-bert-pdf` | pdf | en | CC BY 4.0 | download | **document** `acl-en-bert` |
| `nist-en-sp1270-pdf` | pdf | en | Public domain | download | **document** `nist-en-sp1270` |
| `zenodo-de-spektor-kursaufbau-pdf` | pdf | de | CC BY-SA 4.0 | download | allemand : hors langues de la v1 |
| `zenodo-mixed-balli-video-pdf` | pdf | mixed | CC BY 4.0 | download | trop court (1 page) et bilingue |
| `commons-fr-geographie-nicolet-scan-pdf` | pdf | fr | Public domain | download | scan du XIXe siècle à couche OCR ancienne et pages sautées : relève de l'OCR |
| `commons-fr-courbes-pelis-scan-pdf` | pdf | fr | Public domain | download | scan à couche OCR ancienne, 23 pages sautées : relève de l'OCR |
| `commons-en-blackboard-crypto-jpg` | jpeg | en | CC BY 4.0 | download | photo de tableau : relève de l'OCR (P1) |
| `commons-fr-capture-forneret-png` | png | fr | CC BY 3.0 | download | capture d'écran : relève de l'OCR (P1) |
| `commons-es-pizarra-jpg` | jpeg | es | CC0 1.0 | download | photo de tableau en espagnol |
| `zenodo-fr-grille-coherente-docx` | docx | fr | CC BY 4.0 | download | export du document trop court `zenodo-fr-grille-coherente-pdf` |
| `zenodo-en-metadata-guide-docx` | docx | en | CC BY 4.0 | download | **variante** DOCX de `zenodo-en-metadata-guide` |
| `datagouv-fr-si-vaccin-docx` | docx | fr | Licence Ouverte 2.0 | download | **variante** DOCX de `datagouv-fr-si-vaccin` |
| `zenodo-de-spektor-praxisaufgaben-docx` | docx | de | CC BY-SA 4.0 | download | allemand : hors langues de la v1 |
| `zenodo-fr-latour-norme-pptx` | pptx | fr | CC BY 4.0 | download | export du document trop court `zenodo-fr-latour-norme-pdf` |
| `zenodo-fr-outil-decisionnel-pptx` | pptx | fr | CC BY 4.0 | download | PPTX seul, illisible aujourd'hui : candidat pour `bench-v2` |
| `zenodo-en-model-cards-pptx` | pptx | en | CC BY 4.0 | download | **variante** PPTX de `zenodo-en-model-cards` |
| `zenodo-en-intro-psychology-pptx` | pptx | en | CC BY 4.0 | download | PPTX seul, 355 diapositives (au-delà du plafond de 100) : candidat pour `bench-v2` en extrait |
| `commons-fr-esocast165-srt` | srt | fr | CC BY-SA 4.0 | download | sous-titres (P2) |
| `commons-en-esocast165-srt` | srt | en | CC BY-SA 4.0 | download | sous-titres (P2) |
| `zenodo-en-webinar-vtt` | vtt | en | CC BY 4.0 | download | sous-titres (P2) |
| `datagouv-fr-programme-maternelle-epub` | epub | fr | Licence Ouverte 1.0 | download | **variante** EPUB de `datagouv-fr-programme-maternelle` |
| `zenodo-fr-laval-reussite-epub` | epub | fr | CC BY 4.0 | download | EPUB seul (P2) |
| `zenodo-en-oa-metadata-epub` | epub | en | CC BY 4.0 | download | EPUB (P2), doublon de `zenodo-en-oa-metadata-md` |
| `datagouv-fr-programme-maternelle-odt` | odt | fr | Licence Ouverte 1.0 | download | **variante** ODT de `datagouv-fr-programme-maternelle` |
| `zenodo-en-metadata-guide-odt` | odt | en | CC BY 4.0 | download | **variante** ODT de `zenodo-en-metadata-guide` |
| `zenodo-mixed-balli-video-odt` | odt | mixed | CC BY 4.0 | download | export du document trop court `zenodo-mixed-balli-video-pdf` |
| `zenodo-fr-l2-deroule-odt` | odt | fr | CC BY-SA 4.0 | download | ODT seul (P2) |
| `zenodo-en-open-syllabus-odt` | odt | en | CC BY 4.0 | download | ODT seul (P2) |
| `zenodo-fr-l2-exercices-odp` | odp | fr | CC BY-SA 4.0 | download | ODP seul (P2) |
| `zenodo-en-model-cards-odp` | odp | en | CC BY 4.0 | download | **variante** ODP de `zenodo-en-model-cards` |
| `research-vector-text-pdf` | pdf | fr | CC0 1.0 | committed | fixture d'ingestion de quelques lignes |
| `research-scanned-pdf` | pdf | fr | CC0 1.0 | committed | fixture d'ingestion de quelques lignes |
| `research-sandwich-bad-ocr-pdf` | pdf | fr | CC0 1.0 | committed | fixture d'ingestion de quelques lignes |
| `research-no-tounicode-pdf` | pdf | fr | CC0 1.0 | committed | fixture d'ingestion de quelques lignes |
| `research-two-columns-pdf` | pdf | fr | CC0 1.0 | committed | fixture d'ingestion de quelques lignes |
| `research-headers-footers-pdf` | pdf | fr | CC0 1.0 | committed | fixture d'ingestion de quelques lignes |
| `research-figure-with-text-pdf` | pdf | fr | CC0 1.0 | committed | fixture d'ingestion de quelques lignes |
| `research-form-pdf` | pdf | fr | CC0 1.0 | committed | fixture d'ingestion de quelques lignes |
| `research-rotated-pdf` | pdf | fr | CC0 1.0 | committed | fixture d'ingestion de quelques lignes |
| `research-slides-pdf` | pdf | fr | CC0 1.0 | committed | fixture d'ingestion de quelques lignes |
| `tests-encrypted-pdf` | pdf | none | CC0 1.0 | committed | fixture d'ingestion de quelques lignes |
| `tests-corrupt-pdf` | pdf | none | CC0 1.0 | committed | fixture d'ingestion de quelques lignes |
| `tests-mixed-pdf` | pdf | fr | CC0 1.0 | committed | fixture d'ingestion de quelques lignes |
| `tests-no-text-pdf` | pdf | none | CC0 1.0 | committed | fixture d'ingestion de quelques lignes |
| `tests-short-pages-pdf` | pdf | fr | CC0 1.0 | committed | fixture d'ingestion de quelques lignes |
| `gen-fr-utf16le-bom-md` | markdown | fr | CC BY-SA 4.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-en-utf16be-bom-txt` | text | en | CC BY-SA 4.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-fr-utf8-bom-md` | markdown | fr | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-fr-cp1252-txt` | text | fr | CC BY-SA 4.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-fr-nul-byte-txt` | text | fr | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-fr-text-too-short` | text | fr | CC BY-SA 4.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-fr-text-near-cap` | text | fr | CC BY-SA 4.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-fr-text-over-cap` | text | fr | CC BY-SA 4.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-fr-pdf-100-pages-near-cap` | pdf | fr | CC BY-SA 4.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-fr-pdf-101-pages` | pdf | fr | CC BY-SA 4.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-fr-pdf-over-20mb` | pdf | fr | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-fr-pdf-owner-password` | pdf | fr | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-fr-pdf-truncated` | pdf | fr | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-en-pdf-white-text-injection` | pdf | en | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-fr-pdf-scan-copier` | pdf | fr | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-fr-pdf-scan-skewed` | pdf | fr | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-en-pdf-scan-low-dpi` | pdf | en | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-en-pdf-scan-sideways` | pdf | en | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-fr-pdf-phone-photo` | pdf | fr | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-fr-pdf-wikisource-scans` | pdf | fr | Public domain | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-en-pdf-wikisource-scans` | pdf | en | Public domain | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-fr-pdf-wikisource-sandwich` | pdf | fr | Public domain | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-mixed-pdf-text-and-scan` | pdf | fr | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-fr-pdf-31-scanned-pages` | pdf | fr | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-fr-webp-wikisource-verne` | webp | fr | Public domain | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-en-png-wikisource-origin` | png | en | Public domain | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-fr-gif-wikisource-baudelaire` | gif | fr | Public domain | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-en-tiff-wikisource-federalist-dawson` | tiff | en | Public domain | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-fr-bmp-wikisource-lavoisier` | bmp | fr | Public domain | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-fr-jpeg-exif-rotated` | jpeg | fr | Public domain | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-fr-png-screenshot` | png | fr | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-en-png-injection-screenshot` | png | en | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-none-png-blank` | png | none | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-none-png-huge-pixels` | png | none | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-none-heic-stub` | heic | none | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-none-png-truncated` | png | none | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-fr-docx-titre-styles` | docx | fr | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-en-docx-structures` | docx | en | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-fr-docx-hidden-injection` | docx | fr | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-fr-docx-external-relationship` | docx | fr | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-fr-docx-ole-object` | docx | fr | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-fr-docx-xxe` | docx | fr | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-fr-docx-entity-expansion` | docx | fr | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-fr-docm-macro` | docm | fr | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-fr-docx-macro-renamed` | docx | fr | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-fr-docx-truncated` | docx | fr | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-fr-pptx-notes-tables` | pptx | fr | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-fr-pptm-macro` | pptm | fr | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-fr-xlsx` | xlsx | fr | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-fr-doc-ole2` | doc | none | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-docx-too-many-entries` | docx | fr | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-docx-decompressed-over-100mb` | docx | fr | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-docx-compression-ratio` | docx | fr | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-docx-nested-archive` | docx | fr | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-docx-path-traversal` | docx | fr | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-fr-rtf` | rtf | fr | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-fr-svg-text` | svg | fr | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-none-random-binary` | binary | none | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-none-empty-file` | text | none | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-none-plain-zip` | zip | fr | CC0 1.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
| `gen-fr-vtt-from-srt` | vtt | fr | CC BY-SA 4.0 | generated | fichier synthétique pour l'ingestion (format, sécurité ou fichier abîmé) |
