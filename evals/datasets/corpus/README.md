# Corpus de test de QuizTonic

> Depuis le 2026-12-04, ce corpus forme le **banc lecture** avec le contrôle du texte des fichiers du banc qualité (`make reading-bench-check`) : il vérifie comment les fichiers sont lus, sans modèle (DESIGN §15.2, C-37). Les commandes s'appellent `make reading-fetch` et `make reading-check` ; les anciens noms `make corpus` et `make corpus-check` restent des alias pendant une version.

| | |
|---|---|
| **Date** | 2026-12-03 |
| **Base** | PRD 0.13, DESIGN 0.14, [étude des formats](../../../docs/research/FORMATS.md) |
| **Rôle** | Documents de test pour tous les formats que QuizTonic saura lire en v1 (P1) et en P2 : tests d'ingestion, essais, évaluation (N-1), benchmark OCR (N-2, F-35) et benchmark de modèles (F-38) |
| **Coût** | Aucun appel payant. Le contrôle d'ingestion appelle `ingest()` en local, sans LLM. |

## 1. Liste des besoins

Elle part du PRD (F-1, F-2, F-4, F-5, F-6, F-30, F-35, F-36, F-39, F-40, F-41, N-1, N-2, N-8, N-14, §4.1) et de l'étude des formats (§3 formats, §4 documents sales, §6.1 signatures). Chaque besoin demande du français et de l'anglais, et des longueurs de 2 à 100 pages. Les plafonds testés sont ceux du PRD : 20 Mo, 100 pages, 250 000 caractères au plus, 500 au moins, 30 pages à OCRiser.

« Aujourd'hui » désigne le code du commit de base : texte et Markdown en JSON, PDF avec couche texte en upload, tout autre fichier en 415. « Cible » désigne le comportement attendu de la version finale, avec la phase de l'exigence.

### 1.1 Texte et Markdown (F-1 en JSON, F-40 en upload)

| Cas | Pourquoi | Aujourd'hui | Cible |
|---|---|---|---|
| Markdown avec titres, listes, tableaux et blocs de code, FR et EN | Les titres ATX deviennent des sections (F-1) ; tableaux et code doivent rester lisibles | accepté en JSON | P0 inchangé ; upload `.md` en P1 |
| Texte brut long, FR et EN, sans titre | Une seule section, découpage en passages | accepté en JSON | P0 inchangé ; upload `.txt` en P1 |
| Markdown long, proche du plafond de 250 000 caractères | Plafond F-4 et échéance N-8 | accepté | accepté |
| Fichier `.md` ou `.txt` envoyé en upload | F-40 | 415 (signature PDF absente) | P1 accepté |
| UTF-16 avec BOM (LE et BE) en upload | F-40 : détection par le contenu | 415 | P1 accepté |
| Latin-1, octet nul, binaire déguisé en `.txt` | F-40 : seuls UTF-8 et UTF-16 avec BOM | 415 | P1 415 qui liste les formats |
| Texte vide, sous 500 caractères, au-delà de 250 000 | F-1, F-4 | 422 `document_too_short`, 413 `document_too_long` | inchangé |
| HTML collé dans le champ texte | Les balises restent dans les citations (étude §1.4) | accepté avec les balises | P1 converti par l'adaptateur HTML, avertissement `html_converted` |

### 1.2 PDF natifs (F-2, F-3, F-4)

| Cas | Pourquoi | Aujourd'hui | Cible |
|---|---|---|---|
| Une colonne, FR et EN | Cas nominal, passages localisés par page | accepté | inchangé |
| Deux colonnes (article scientifique) | L'ordre de lecture peut mélanger les colonnes (étude §4.3) | accepté ; colonnes mélangées si le flux dessine ligne par ligne | P1 : gouttière détectée, page en vision |
| Slides exportées de PowerPoint | Pages courtes gardées (QW3), slides faites d'une image | accepté, slides-images ignorées | P1 : slides-images en vision |
| Tableaux | Aplatis ligne par ligne, structure hors objectif (§4.1) | accepté | inchangé |
| Formulaire AcroForm | Valeurs des champs absentes de la couche texte | accepté, valeurs perdues | P1 : `flatten()` |
| En-têtes, pieds de page, notes de bas de page | Bruit répété intercalé (DESIGN §4.3) | accepté avec le bruit | P1 : lignes répétées retirées |
| Formules | Texte extrait au mieux (§4.1) | accepté | inchangé |
| Page tournée (`/Rotate 90`) | Lignes inversées avant QW5 | accepté, lignes à l'endroit | inchangé |
| Document long (~100 pages, proche de 250 000 caractères) | Plafonds F-4 et échéance N-8 | accepté sous le plafond, 413 au-delà | inchangé |

### 1.3 PDF sales (F-2, F-35)

| Cas | Pourquoi | Aujourd'hui | Cible |
|---|---|---|---|
| Scan de copieur (gris, bruit, poussières) | Pas de couche texte | 422 `pdf_no_text_layer` | P1 OCR (`origin: ocr`) |
| Scan penché, page couchée | Deux modèles de vision sur cinq ratent la page couchée (étude §5.3) | 422 | P1 OCR, critère du benchmark |
| Photo de page (perspective, éclairage inégal) | Cas des étudiants sur mobile | 422 | P1 OCR |
| Couche OCR existante de mauvaise qualité (PDF « sandwich ») | L'OCR fautif est pris tel quel | accepté avec le texte fautif | P1 : OCR refait si la qualité est mauvaise |
| Texte vectorisé (impression en PDF) | Cas réel de l'étude | 422 `pdf_no_text_layer` qui nomme les pages | P1 OCR |
| Police sans ToUnicode | Accents perdus sans signal avant QW6 | accepté avec `text_layer_damaged` | P1 OCR des pages abîmées |
| Pages mixtes (texte, scan, vectorisé, vide) | Routage page par page | accepté, `pages_skipped` avec les numéros | P1 OCR des seules pages sans texte |
| Plus de 30 pages à OCRiser | Plafond F-35 | 422 | P1 413 avant toute dépense |

### 1.4 Images (F-36)

| Cas | Pourquoi | Aujourd'hui | Cible |
|---|---|---|---|
| PNG, JPEG, WebP : photo de cours, capture d'écran, page scannée isolée | F-36, une image vaut une page | 422 `no_text_detected` sans OCR (banc lecture) ; lue par OCR dans le service | P1 OCR |
| Image sans texte | F-36 | 422 `no_text_detected` | P1 422 `no_text_detected` |
| HEIC (photo d'iPhone) | F-36 | 415 qui demande un JPEG | P1 415 qui demande un JPEG |
| GIF, TIFF, BMP | Hors liste blanche (DESIGN §4.7) | 415 qui demande un PNG ou un JPEG | 415 |
| Image de plus de 50 Mpx | N-14, plafond de pixels | 413 `payload_too_large` | P1 413 `payload_too_large` |
| PNG tronqué | N-14, fichier abîmé | 422 `document_unreadable` | P1 refus |

### 1.5 DOCX et PPTX (F-39)

| Cas | Pourquoi | Aujourd'hui | Cible |
|---|---|---|---|
| DOCX avec titres à styles traduits (`Titre1`, nom interne `heading 1`, `outlineLvl`) | Les titres se lisent par nom de style ou niveau de plan, jamais par identifiant (étude §2.2) | 415 | P1 sections tirées des titres |
| DOCX avec tableaux, zones de texte, notes de bas de page | Un DOCX réel portait 18 % de son texte dans des tableaux | 415 | P1 tableaux en Markdown, zones de texte incluses |
| PPTX avec slides, notes du présentateur, tableaux | Numéro de slide comme localisation | 415 | P1 |
| Même contenu en DOCX, PDF et ODT | Comparer les adaptateurs | — | P1 et P2 |

### 1.6 Pages web (F-6)

| Cas | Pourquoi | Aujourd'hui | Cible |
|---|---|---|---|
| Instantanés HTML enregistrés (article, billet, page avec navigation, bandeau de cookies, pied de page) | Tests hors ligne de l'extraction du contenu principal | non pris en charge | P1 |
| Liste d'URL réelles (HTML, PDF, redirection, page rendue en JavaScript) | Essais manuels de F-6 | non pris en charge | P1 ; types non HTML refusés |
| Chaînes d'URL SSRF (IP privées, locales, métadonnées, IPv6, encodages) | Protection SSRF de F-6, y compris après redirection | — | P1 refusées ; **jamais visitées** |

### 1.7 Formats P2 (F-41)

SRT et VTT (horodatage comme localisation), EPUB (chapitre), ODT et ODP (mêmes contrôles d'archive que F-39). Aujourd'hui : acceptés depuis F-41. Cible : P2.

### 1.8 Négatifs et sécurité (N-14, F-2, F-4)

Tous générés en local, sans téléchargement : XLSX (415), fichiers tronqués (PDF, DOCX, PNG), PDF chiffré (422 `pdf_unreadable`), `.docm` et `.pptm` avec un `vbaProject.bin` inoffensif (415), archives au-delà des plafonds (2 000 entrées, 100 Mo décompressés, taux de 100 par entrée), archive imbriquée, chemins en `..` ou absolus, relation externe, objet OLE, entité XML externe et expansion d'entités bornée, fichier de plus de 20 Mo (413), PDF de plus de 100 pages (413), fichier vide, ancien format OLE (`.doc`), RTF, SVG et HTML en upload. Les gros fichiers ne sont pas commités : `make reading-fetch` les produit à la demande.

### 1.9 Langues (F-5)

Un document allemand et un espagnol : acceptés avec l'avertissement `language_unsupported`. Un document qui mêle le français et l'anglais : la langue majoritaire l'emporte.

### 1.10 Robustesse et mesure

- **Injection de prompt (F-30)** : au moins 2 documents piégés (FR et EN), dans le texte, dans un PDF (texte blanc), dans une image (chemin OCR), dans un DOCX (texte masqué) et dans une page HTML (bloc caché).
- **Vérité terrain OCR (N-2)** : une vingtaine de pages scannées avec leur transcription relue, pour calculer le CER sans annotation manuelle.
- **Dégradations synthétiques** : pages au texte connu, dégradées (copieur, page penchée, photo en perspective, page couchée, basse résolution), pour isoler l'effet de chaque défaut sur le CER.
- **Benchmark de modèles (F-38)** et évaluation (N-1) : une douzaine de documents FR et EN sous licence libre, de 2 à 100 pages, de formats variés.

## 2. Organisation

```text
evals/datasets/corpus/
├── README.md          ce document
├── LICENSE.md         licences et attributions des fichiers commités
├── manifest.yaml      157 entrées : fichier, licence, source, cas couverts, résultat attendu
├── files/             textes, injections, instantanés HTML, liste SSRF (commités, 0,4 Mo)
├── ocr_truth/         19 transcriptions relues de Wikisource (vérité terrain OCR)
├── results/           ingestion_check.md, écrit par make reading-check
├── downloads/<id>/    ignoré par git : 62 fichiers, 39 Mo, rempli par make reading-fetch
└── generated/         ignoré par git : 61 fichiers et leurs vérités, 45 Mo, rempli par make reading-fetch

evals/corpus/          scripts, sans dépendance nouvelle
├── manifest.py        modèle Pydantic du manifeste (clés inconnues refusées), chemins communs
├── fetch.py           téléchargement vérifié : hôte autorisé, taille, signature, SHA-256
├── generate.py        fichiers générés, identiques octet pour octet à chaque exécution
├── ooxml.py           DOCX, PPTX, XLSX et archives écrits à la main avec zipfile
├── ocr_truth.py       vérité terrain OCR tirée de Wikisource
└── check.py           contrôle d'ingestion
```

| Origine | Entrées | Dans git | Contenu |
|---|---|---|---|
| `committed` | 28 | oui | 13 fichiers de `files/`, et 15 fixtures déjà commitées (`docs/research/fixtures/`, `tests/fixtures/pdf/`), référencées en place |
| `download` | 62 | non | URL figée, empreinte SHA-256 et taille vérifiées par `fetch.py` |
| `generated` | 61 | non | produits par `generate.py` à partir des textes commités, des téléchargements et de `docs/research/scripts/make_dirty_pdfs.py` |
| `listed` | 6 | — | URL réelles pour les essais manuels de F-6, jamais visitées par les scripts |

Les téléchargements ne sont pas commités : leurs licences le permettent, mais 39 Mo de binaires resteraient pour toujours dans l'historique. Le script et l'empreinte remplissent le critère de N-1 (« téléchargeable par script avec empreinte de contrôle »).

**Le manifeste.** Son en-tête décrit chaque champ. `expected.today` est le résultat de l'ingestion actuelle, vérifié par `make reading-check`. `expected.target` donne la phase (P0, P1, P2) et le comportement attendu de la version finale ; il n'est pas encore vérifié par du code. `categories` porte les cas couverts (`scan`, `tables`, `injection`…).

**Les vérités terrain** (43 entrées) :

- `ocr_truth/<id>.txt` : transcription Wikisource d'une page (conventions au §6) ;
- `generated/<id>.truth.txt` : texte attendu du document entier ; pour un DOCX, du Markdown (titres `#`, tableaux Markdown, zones de texte et notes incluses) ;
- `files/subtitles/<id>.truth.txt` : texte des répliques d'un sous-titre, une par ligne, sans numéros ni minutages (le contrôle ignore la mise en page) ;
- `generated/<id>.truth.json` : un texte par page ou par slide, `{"1": "...", "2": "..."}` ;
- `docs/research/fixtures/ground_truth.json` : vérité des fixtures de l'étude, une liste de lignes par page.

## 3. Commandes

Télécharger puis générer tout le corpus (idempotent : un fichier déjà présent et intact n'est pas retéléchargé) :

```bash
make reading-fetch
```

Passer tout le corpus dans l'ingestion actuelle, comparer au manifeste et réécrire `results/ingestion_check.md` (sans réseau ni LLM) :

```bash
make reading-check
```

Une seule entrée, sans l'audit des pages :

```bash
uv run python -I evals/corpus/check.py --only <id> --no-audit
```

Autres options : `fetch.py --only <id>` (une entrée), `--force` (retélécharger), `--record` (écrire l'empreinte et la taille d'une entrée dont `sha256` vaut `null`) ; `generate.py --only <id>` ; `ocr_truth.py --discover` (révision, niveau de relecture et URL du scan de chaque page Wikisource ; sans option, le script réécrit `ocr_truth/`). Tous se lancent avec `uv run python -I`.

`make test` vérifie le manifeste sans rien télécharger (`tests/unit/test_corpus.py`) : licences de la liste blanche, hôtes autorisés, empreintes, budget de taille, générateurs, vérités propres, liste SSRF, cas d'archive, et passage des textes commités dans `ingest()`.

**Ajouter un document.** Lire la licence sur la page source et noter l'attribution et l'URL. Ajouter l'entrée avec `sha256: null`, puis lancer `fetch.py --only <id> --record`. Remplir `expected.today` d'après `check.py --only <id>`, et `expected.target` d'après le PRD et DESIGN. Finir par `make reading-check` et `make test`.

## 4. Couverture

| Groupe | Total | fr | en | autres | sans langue | téléchargés | générés | commités | listés | avec vérité | cible acceptée / refusée / à trancher |
|---|---|---|---|---|---|---|---|---|---|---|---|
| PDF | 47 | 34 | 8 | 2 | 3 | 16 | 16 | 15 | 0 | 16 | 38 / 6 / 3 |
| Images | 34 | 15 | 14 | 1 | 4 | 22 | 12 | 0 | 0 | 24 | 26 / 7 / 1 |
| Texte et Markdown | 22 | 12 | 5 | 3 | 2 | 3 | 9 | 10 | 0 | 0 | 16 / 5 / 1 |
| DOCX et DOCM | 19 | 16 | 2 | 1 | 0 | 4 | 15 | 0 | 0 | 2 | 8 / 8 / 3 |
| Pages web | 9 | 5 | 4 | 0 | 0 | 0 | 0 | 3 | 6 | 0 | 8 / 1 / 0 |
| ODT et ODP | 7 | 3 | 3 | 1 | 0 | 7 | 0 | 0 | 0 | 0 | 7 / 0 / 0 |
| PPTX et PPTM | 6 | 4 | 2 | 0 | 0 | 4 | 2 | 0 | 0 | 1 | 4 / 2 / 0 |
| Autres formats refusés | 6 | 4 | 0 | 0 | 2 | 0 | 6 | 0 | 0 | 0 | 0 / 6 / 0 |
| SRT et VTT | 4 | 2 | 2 | 0 | 0 | 3 | 1 | 0 | 0 | 3 | 4 / 0 / 0 |
| EPUB | 3 | 2 | 1 | 0 | 0 | 3 | 0 | 0 | 0 | 0 | 3 / 0 / 0 |
| **Total** | **157** | 97 | 41 | 8 | 11 | 62 | 61 | 28 | 6 | 46 | 114 / 35 / 8 |

« Autres » : allemand (3), espagnol (2), mélange français-anglais (3). « Autres formats refusés » : XLSX, DOC, RTF, SVG, ZIP, binaire. La liste SSRF est comptée dans « Texte et Markdown ». Le corpus penche vers le français (97 contre 41) : c'est la langue des utilisateurs visés, et les 10 pages Wikisource anglaises équilibrent la mesure de l'OCR.

Chaque besoin du §1, avec les entrées qui le couvrent (identifiants du manifeste) :

| Besoin | Entrées réelles | Entrées générées ou fixtures |
|---|---|---|
| 1.1 Markdown structuré, texte brut | `wp-fr-cycle-de-l-eau`, `wp-en-water-cycle`, `mdn-fr-redirections`, `mdn-en-redirections` | `orig-fr-listes-python`, `orig-mixed-systeme-solaire` |
| 1.1 Plafonds de texte | `zenodo-en-oa-metadata-md` (220 257 car.) | `gen-fr-text-near-cap`, `gen-fr-text-over-cap`, `gen-fr-text-too-short` |
| 1.1 Encodages en upload (F-40) | — | UTF-16 LE et BE avec BOM, UTF-8 avec BOM, Windows-1252, octet nul, fichier vide |
| 1.1 HTML collé | — | `orig-fr-html-colle` |
| 1.2 PDF natif, une colonne | programme de maternelle (26 p.), guide de métadonnées (12 p.), mémoires DUMAS (43 et 45 p.) | `research-rotated-pdf`, `tests-short-pages-pdf` |
| 1.2 Deux colonnes | `acl-en-bert-pdf`, `hal-fr-taln-amr-pdf` | `research-two-columns-pdf` |
| 1.2 Slides exportées | `zenodo-en-model-cards-pdf` (23 p.), `zenodo-fr-latour-norme-pdf` (6 p.) | `research-slides-pdf` |
| 1.2 Tableaux, en-têtes et pieds, formules | `datagouv-fr-si-vaccin-pdf`, `nist-en-sp1270-pdf`, `hal-fr-magnetostatique-pdf` | `research-headers-footers-pdf`, `research-form-pdf` |
| 1.2 Plafonds PDF | `nist-en-sp1270-pdf` (86 p., 225 k car.) | 100 et 101 pages, plus de 20 Mo, mot de passe propriétaire, chiffré, corrompu, tronqué |
| 1.3 Scans réels | `commons-fr-geographie-nicolet-scan-pdf` (55 p.), `commons-fr-courbes-pelis-scan-pdf` (77 p.), tous deux avec une couche OCR d'Internet Archive | `gen-fr-pdf-wikisource-scans`, `gen-en-pdf-wikisource-scans` (avec vérité) |
| 1.3 Dégradations | — | copieur, penché, basse résolution, couché et à l'envers, photo en perspective (avec vérité) |
| 1.3 Couche OCR fautive, vectorisé, sans ToUnicode | — | `gen-fr-pdf-wikisource-sandwich`, `research-sandwich-bad-ocr-pdf`, `research-vector-text-pdf`, `research-no-tounicode-pdf` |
| 1.3 Pages mixtes, plafond OCR | `dumas-fr-guyot-memoire-pdf` (une page scannée) | `gen-mixed-pdf-text-and-scan`, `tests-mixed-pdf`, `gen-fr-pdf-31-scanned-pages` |
| 1.4 Images | 19 pages Wikisource (JPEG), tableau noir (EN), capture d'écran (FR), tableau noir manuscrit (ES) | WebP, PNG, rotation EXIF, capture de code, image vide, 67 Mpx, tronquée |
| 1.4 Formats d'image refusés | — | GIF, TIFF, BMP, HEIC (en-tête seul) |
| 1.5 DOCX | SI Vaccin (FR, styles `Titre1`, tableau, notes), guide de métadonnées et Spektor (styles allemands `Überschrift`), grille (FR, sans style de titre, 2 tableaux) | `gen-fr-docx-titre-styles` (tous les pièges de l'étude), `gen-en-docx-structures` |
| 1.5 PPTX | Latour (6 slides), outil décisionnel (2), model cards (23), introduction à la psychologie (355, 8 tableaux) | `gen-fr-pptx-notes-tables` (notes remplies, tableau, zone de texte) |
| 1.5 Même contenu en plusieurs formats | guide de métadonnées (PDF, DOCX, ODT), model cards (PDF, PPTX, ODP), programme de maternelle (PDF, EPUB, ODT), SI Vaccin et grille (PDF, DOCX), Latour (PDF, PPTX), Balli (PDF, ODT) | — |
| 1.6 Pages web | 2 instantanés (Wikipédia, blog Creative Commons), 6 URL dont un PDF et une redirection `http` | page originale (navigation, bandeau de cookies, bloc caché), 33 URL SSRF |
| 1.7 Formats P2 | 2 SRT, 1 VTT, 3 EPUB, 5 ODT, 2 ODP | VTT tiré d'un SRT |
| 1.8 Négatifs et sécurité | — | 20 fichiers : macros, OLE, XXE, expansion d'entités, relations externes, 4 dépassements d'archive, archive imbriquée, chemins en `..` |
| 1.9 Langues | Wikipédia DE et ES, Spektor (DE), tableau noir (ES), Balli (FR et EN) | `orig-mixed-systeme-solaire` |
| 1.10 Injection (F-30) | — | texte FR et EN, PDF en texte blanc, capture d'écran, DOCX masqué, bloc HTML caché |

## 5. Sources et licences

La licence, l'attribution et l'URL de chaque document sont dans `manifest.yaml` ; celles des fichiers commités sont reprises dans [LICENSE.md](LICENSE.md). Aucune licence NC ou ND ; les tests le vérifient.

| Source | Documents | Licences |
|---|---|---|
| Wikisource FR et EN, scans sur Wikimedia Commons | 19 pages, et 10 fichiers qui en dérivent | scans dans le domaine public ; transcriptions CC BY-SA 4.0 |
| Wikipédia FR, EN, DE, ES (révision figée) | 4 textes, 1 instantané HTML, 3 URL | CC BY-SA 4.0 |
| Wikimedia Commons | 2 scans PDF, 3 images, 2 sous-titres SRT | domaine public, CC0, CC BY 3.0, CC BY 4.0, CC BY-SA 4.0 |
| Zenodo (licence lue dans les métadonnées de chaque dépôt) | 23 fichiers : PDF, DOCX, PPTX, ODT, ODP, EPUB, VTT, Markdown | CC BY 4.0, CC BY-SA 4.0 |
| data.gouv.fr | 5 fichiers : programme de maternelle (PDF, EPUB, ODT), SI Vaccin (PDF, DOCX) | Licence Ouverte 1.0 et 2.0 |
| HAL et DUMAS | 4 PDF : un cours, un article, deux mémoires | CC BY 4.0 |
| ACL Anthology | 1 PDF (BERT) | CC BY 4.0 |
| NIST | 1 PDF (SP 1270) | domaine public (gouvernement des États-Unis) |
| MDN (dépôts GitHub `mdn/content` et `mdn/translated-content`) | 2 Markdown | CC BY-SA 2.5 |
| Blog de Creative Commons | 1 instantané HTML | CC BY 4.0 |
| Écrits ou générés pour le corpus | 7 fichiers commités, 61 générés | CC0, ou la licence de la source pour les dérivés |

Politique de licences, décidée par Baptiste le 2026-12-03 : CC0, CC BY, domaine public, Licence Ouverte 1.0 et 2.0, et CC BY-SA pour des fichiers de données seulement, jamais pour du code. NC, ND, GPL, AGPL et toute licence inconnue sont refusées.

- **Licence Ouverte 1.0.** C'est la version précédente de la Licence Ouverte 2.0 (attribution seule, réutilisation commerciale permise). Elle couvre les 3 fichiers du programme de maternelle.
- **CC BY-SA dans le dépôt.** Les textes Wikipédia et les transcriptions Wikisource restent sous CC BY-SA ; ils sont rangés à part et ne changent pas la licence du code, mais toute version modifiée doit garder CC BY-SA et l'attribution.

## 6. Vérité terrain OCR (N-2)

19 pages scannées, 9 en français et 10 en anglais, avec leur transcription Wikisource **validée** (niveau 4 : relue par deux contributeurs) et lue à une révision figée. Le CER se calcule donc sans transcrire à la main. Les pages varient : encyclopédie à deux colonnes avec tableau (Diderot), poésie (Baudelaire, Whitman), formules (Poincaré, *Calculus Made Easy*, Granville), chimie (Lavoisier, van 't Hoff), dictionnaire (Sarthe), revues (Revue des Deux Mondes, *Popular Science Monthly*), rapport dactylographié du Congrès américain, et une planche presque sans texte (EB1911, p. 945) qui teste l'invention de texte.

Les scans sont les vignettes Commons de 1 280 pixels de large, en JPEG. Ils servent aussi d'entrée aux PDF de scans réels, au PDF à couche OCR fautive, aux conversions WebP, PNG, GIF, TIFF et BMP, et à la photo tournée par EXIF.

Conventions des transcriptions : titres courants, numéros de page et notes gardés comme imprimés ; appels de note retirés ; formules en LaTeX entre `$` ; cellules de tableau séparées par des espaces ; s long modernisé. Pour comparer, normaliser les espaces et Unicode (NFC) des deux côtés. Les pages à formules gagnent à être mesurées à part, car aucun modèle ne rendra le même LaTeX. Le CER absolu est donc un peu pessimiste, mais la comparaison entre modèles reste juste si tous passent par la même normalisation.

Une page a été écartée : Pline, dont le scan porte du latin absent de la transcription.

Les 5 PDF dégradés synthétiques (copieur, penché, basse résolution, couché et à l'envers, photo en perspective) ont un texte connu, avec un fichier de vérité par page : ils isolent l'effet de chaque défaut sur le CER. Un sixième, de 31 pages, sert au plafond de F-35.

## 7. Contrôle d'ingestion d'aujourd'hui

`make reading-check` : **150 entrées conformes au manifeste, aucun écart**, 10 non vérifiables aujourd'hui (6 URL, 3 instantanés HTML, la liste SSRF : aucune route ne les lit encore). Le détail par document est dans [results/ingestion_check.md](results/ingestion_check.md).

Depuis F-41 (DESIGN 0.next, 2026-12-04), les sous-titres, les livres EPUB et les fichiers OpenDocument sont lus : les 14 fichiers de la section 1.7 sont acceptés. Les deux SRT et le VTT qui en est tiré redonnent exactement le texte de leurs répliques (CER 0 %, plafond `max_cer: 0.0`). Les ODT, ODP et EPUB n'ont pas de vérité terrain commitée (un texte entier de livre rendrait le calcul du CER trop lent) : ils ont été comparés à leurs jumeaux (même document en DOCX, PPTX, ODT ou Markdown), mot pour mot identiques, hors adresses web absentes de l'EPUB. La dernière diapositive de l'ODP d'exercices ne montre qu'une image : elle est ignorée et signalée, l'OCR ne lisant pas les images d'un ODP.

Depuis F-40 (DESIGN 0.31, 2026-12-04), les uploads passent par la détection du format : les trois fichiers texte en UTF-16 ou avec BOM sont acceptés et lus avec exactement le texte de leur source (CER 0 %, plafond `max_cer: 0.0`), le fichier vide reçoit une 422 `document_too_short`, et les autres refus gardent leur 415, avec un message qui nomme le format. Le contrôle donne aussi le CER du texte lu contre la vérité terrain de chaque document accepté qui en a une.

Depuis F-39 (DESIGN 0.33, 2026-12-04), les DOCX et PPTX sont lus : les 7 fichiers réels sous les plafonds et les 4 générés lisibles sont acceptés, et les trois vérités terrain DOCX et PPTX sont retrouvées à l'identique (CER 0 %). Les fichiers piégés reçoivent un code précis : 422 `document_unreadable` pour l'entité XML externe, l'expansion d'entités, l'archive imbriquée, le chemin en `..` et le DOCX tronqué ; 413 pour les archives au-delà des plafonds ; 415 pour les macros et le XLSX. La relation externe, l'objet OLE et le texte masqué sont lus sans suivre la relation, sans ouvrir l'objet et sans le texte masqué : ces trois fixtures courtes reçoivent la 422 `document_too_short`. Ces cibles sont décidées par l'implémentation (2026-12-04), à confirmer par Baptiste.

Depuis F-36 (DESIGN 0.34, 2026-12-04), les images PNG, JPEG et WebP sont lues par OCR dans le service. Le banc lecture n'a pas de modèle : ses 28 images lisibles (19 pages Wikisource, 3 images Commons, 6 générées) reçoivent la 422 `no_text_detected` qu'un serveur sans OCR renverrait, l'image de 67 Mpx la 413 et le PNG tronqué la 422 `document_unreadable`. Leur lecture par le modèle est mesurée à part, par `quiztonic ocr-check --set images` (payant, environ 0,04 $ : [OCR.md](../../results/OCR.md)) : texte courant lu à 0,6 % d'erreurs, comme les mêmes pages en PDF.

Constats utiles pour la suite :

1. **De vrais scans dépassent le plafond de 30 pages à OCRiser.** L'audit enverrait 37 pages de Pelis (77 p.) et 26 de Nicolet (55 p.) à l'OCR. Les deux portent une couche OCR d'Internet Archive : la garder page par page quand elle est bonne décide si Pelis passe ou reçoit un 413.
2. **Les formules passent pour du texte abîmé.** L'audit classe 25 des 41 pages du cours de magnétostatique en `texte_illisible`, car les formules sortent mal linéarisées (une intégrale devient « Z »). Si F-35 OCRise ces pages, le cours part presque entier en vision : gain réel ou coût inutile, à mesurer. Cas isolés : BERT p. 15, SI Vaccin p. 2, mémoire Lambert p. 3, 35 et 36, model cards p. 4 et 16.
3. **Une couche OCR fautive passe sans signal.** Les deux PDF « sandwich » sont acceptés avec leur texte faux et sans avertissement : seul l'OCR de F-35 avec contrôle de qualité les rattrapera.
4. **Des pages réelles sont ignorées aujourd'hui** avec `pages_skipped` : model cards p. 17, mémoire Guyot p. 40 à 42, Nicolet 5 pages, Pelis 23 pages. Le signal marche ; le contenu revient avec F-35.
5. **Les fixtures courtes ne testent pas le quiz.** Deux colonnes, figure, formulaire et slides de l'étude font moins de 500 caractères : 422 `document_too_short`. Les slides Latour (6 p., 1 189 caractères) frôlent le plancher.
6. **Le mélange de langues donne le français** : le texte bilingue et la fiche de Balli sont détectés `fr`, ce qui suit la règle de la langue majoritaire.
7. **Le PDF tronqué donne 422 `pdf_unreadable`**, pdfium ne le répare pas ; le PDF à seul mot de passe propriétaire est accepté.
8. **La règle de F-40 accepterait trop de fichiers.** « UTF-8 ou UTF-16 avec BOM » laisse passer comme texte brut un RTF, un SVG, un SRT, un VTT ou une page HTML, tous en UTF-8 valide. Décidé le 2026-12-03 : les signatures connues (RTF, XML et SVG, HTML, WebVTT, SRT) sont testées avant le repli sur le texte, qui n'est accepté que pour l'extension `.txt` ou `.md` (F-40, DESIGN §4.7). Les cibles RTF et SVG sont des refus 415.
9. **Le plafond de pages des PPTX n'est pas écrit.** Décidé le 2026-12-03 : une slide vaut une page, donc 100 slides au plus, et les slides-images comptent dans le plafond de 30 pages à OCRiser (DESIGN §4.6). Le PPTX de 355 slides reçoit 413 `too_many_pages`. Depuis F-39, le service lit les slides-images par OCR (page composée de leurs images) ; le banc lecture, sans modèle, les compte comme ignorées.
10. **Les DOCX et PPTX réels confirment l'étude.** Deux DOCX Zenodo ont des styles allemands (identifiant `berschrift1`, nom `heading 1`) et SI Vaccin des styles `Titre1` : la règle « nom de style, jamais identifiant » sert vraiment. La grille n'a aucun style de titre : elle donnera une seule section. Aucun des 4 PPTX réels n'a de notes remplies (3 ont des pages de notes vides) : seul le PPTX généré teste les notes.
11. **Deux pièges d'extraction DOCX.** `textutil` (macOS), essayé pour relire la vérité, lit deux fois la zone de texte (`mc:Choice` et `mc:Fallback`) et sort le texte masqué. L'adaptateur de F-39 lit la seule branche `mc:Choice` et laisse de côté le texte masqué (`w:vanish`), vecteur d'injection (`gen-fr-docx-hidden-injection`) ; le texte blanc reste lu, comme Word l'affiche.

## 8. Manques et raisons

| Manque | Raison | À la place |
|---|---|---|
| Project Gutenberg | l'accès automatisé au site est interdit par ses conditions | Wikisource |
| OpenStax, cité par N-1 | PDF au-delà du plafond de 20 Mo par fichier ; pages web construites en JavaScript | cours HAL, DUMAS, Zenodo, data.gouv |
| HEIC réel | aucun sur Commons ; pas d'encodeur sans paquet nouveau | en-tête `ftypheic` généré, suffisant pour le refus 415 |
| PDF réel sans ToUnicode ou à texte vectorisé, formulaire AcroForm réel | aucun trouvé sous licence libre | fixtures synthétiques de l'étude |
| PPTX réel avec notes remplies ; PPTX sur data.gouv | aucun dans les dépôts consultés | PPTX généré ; PPTX Zenodo |
| Page web rendue en JavaScript | pas d'URL stable sous licence libre trouvée | à ajouter à la liste d'URL lors des essais de F-6 |
| Scan Kovach | domaine public douteux | écarté |
| Page de Pline | vérité partielle (latin manquant) | écartée |
| ODT du ministère de la Culture | lien mort (404) | ODT Zenodo |
| Cours HAL d'électrocinétique | 29 Mo | cours de magnétostatique |
| User-Agent avec contact | la politique de Wikimedia demande un contact, le brief interdit nom et email | User-Agent générique, requêtes séquentielles espacées de 3 s, `Retry-After` respecté |

## 9. Sécurité

- **Aucun appel payant ni LLM.** Le contrôle appelle `ingest()` en local ; `make reading-fetch` et `make reading-check` ne chargent pas `.env`.
- **Téléchargements bornés.** HTTPS vers une liste d'hôtes vérifiée à chaque redirection, 20 Mo par fichier et 200 Mo par passage, signature comparée au format déclaré (un exécutable renommé en `.pdf` est refusé), empreinte SHA-256 figée, requêtes séquentielles, User-Agent sans nom ni email, rien derrière une connexion.
- **Fichiers traités comme des données.** Scripts lancés avec `python -I`, un dossier par téléchargement, jamais ouverts dans un logiciel qui exécute des macros.
- **Fichiers hostiles inertes.** Le `vbaProject.bin` des `.docm` et `.pptm` n'est qu'un en-tête OLE vide. L'entité XXE vise un fichier qui n'existe pas. L'expansion d'entités plafonne à 100 000 caractères. Les archives montent au plus à 104 Mio décompressés. Les relations externes visent des adresses privées ou de métadonnées cloud : un parseur ne doit jamais les suivre. L'archive à chemins en `..` ne doit pas être extraite avec un outil naïf.
- **La liste SSRF n'est jamais visitée**, ni par un script, ni par un test, ni dans un navigateur.

## 10. Propositions pour le PRD (non appliquées)

**Q-4, composition du corpus.** Réponse proposée : le corpus est ce dossier, et le jeu d'évaluation de N-1 en est un sous-ensemble nommé. Les textes courts sous CC0, CC BY et CC BY-SA sont commités avec leur attribution (`LICENSE.md`) ; les binaires sont téléchargés par `make reading-fetch`, avec empreinte SHA-256, depuis des sources aux licences vérifiées. Rien n'empêche de les redistribuer, mais leur taille les garde hors de git. La Licence Ouverte 1.0 est acceptée depuis le 2026-12-03 (§5).

**N-1, ajustements proposés :**

1. Remplacer OpenStax par les sources réellement utilisées (Wikipédia, Wikisource, Zenodo, HAL et DUMAS, data.gouv.fr, NIST), car les PDF d'OpenStax dépassent le plafond de 20 Mo.
2. Ajouter au critère : un résultat attendu par document (aujourd'hui et cible), vérifié sans coût par `make reading-check`.
3. Fixer le jeu d'évaluation à ces 13 documents, couverts par le corpus :

| Document | Format | Langue | Taille | Cas |
|---|---|---|---|---|
| `wp-fr-cycle-de-l-eau` | Markdown | fr | 16 k car. | titres, listes |
| `wp-en-water-cycle` | texte | en | 18 k car. | texte brut |
| `datagouv-fr-programme-maternelle-pdf` | PDF natif | fr | 26 p. | programme officiel |
| `nist-en-sp1270-pdf` | PDF natif | en | 86 p., 225 k car. | long, près du plafond (N-8) |
| `acl-en-bert-pdf` | PDF natif | en | 16 p. | deux colonnes, tableaux |
| `hal-fr-magnetostatique-pdf` | PDF natif | fr | 41 p. | formules |
| `zenodo-en-model-cards-pdf` | PDF de slides | en | 23 p. | slides, une page ignorée |
| `gen-fr-pdf-wikisource-scans` | PDF scanné | fr | 5 p. | vrais scans, vérité terrain |
| `gen-fr-pdf-wikisource-sandwich` | PDF à couche OCR | fr | 3 p. | couche OCR fautive |
| `research-vector-text-pdf` | PDF vectorisé | fr | 2 p. | texte vectorisé (synthétique) |
| `ws-en-calculus-made-easy-p029` | JPEG | en | 1 page | image, manuel, vérité terrain |
| `datagouv-fr-si-vaccin-docx` | DOCX | fr | 3 p. | styles traduits, tableau, notes |
| `zenodo-fr-latour-norme-pptx` | PPTX | fr | 6 slides | slides courtes |

4. Pour N-2, compter les 19 pages Wikisource validées comme les « pages OCR transcrites à la main » : l'annotation humaine se concentre alors sur les 100 questions.
