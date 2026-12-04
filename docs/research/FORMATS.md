# Étude des formats d'entrée de QuizTonic

> **État au 2026-12-04** : historique — les gains rapides et les décisions D-A à D-E sont appliqués, et l'OCR est livré (DESIGN C-36) pour un coût par page trois fois plus haut que l'estimation d'ici, mesuré sur de vraies pages ([`OCR.md`](../../evals/results/OCR.md)). DOCX et PPTX restent à faire (DESIGN §4.7) ; les sections 1 et 2 décrivent le produit du 2026-12-02.

| | |
|---|---|
| **Date** | 2026-12-02 |
| **Statut** | Étude. Les gains rapides QW1 à QW7 (§7.1) sont livrés (PRD 0.11, DESIGN 0.12). Les décisions D-B à D-E sont reportées dans le PRD (0.12 et 0.13) et DESIGN (0.13 et 0.14). Le reste de la P1 n'est pas implémenté. Les sections 1 et 2 décrivent l'état du commit de base. |
| **Base** | branche `feat/mvp`, commit `6a20603`, PRD 0.10, DESIGN 0.11 |
| **Mesures payantes** | environ 0,06 $ en tout (OpenRouter, fixtures synthétiques uniquement, aucun document personnel envoyé) |
| **Version lisible** | [artifact privé](https://claude.ai/artifact/VaQHToX6nV1xiL2G7Nkvis) |

## Résumé

1. **Aujourd'hui**, QuizTonic accepte du texte et du Markdown en JSON, et des PDF avec couche texte en upload. Tout autre fichier (DOCX, PPTX, image, `.md`) reçoit une 415 qui parle de signature PDF.
2. **Le cas réel `hf-agents-course.md.pdf` n'est pas un scan.** Son texte est dessiné en contours vectoriels : 1 300 tracés de la taille d'un glyphe par page, et seulement 193 caractères extractibles sur 9 pages. Le seuil de 50 caractères écarte 7 pages, et l'API répond par une 422 `document_too_short` qui ne dit rien de la cause.
3. **L'extraction actuelle a d'autres angles morts**, tous reproduits sur des fixtures. Les titres courts de slides sont jetés. Une page tournée sort ses lignes à l'envers. Un PDF sans table ToUnicode perd ses accents en silence. Une couche OCR existante de mauvaise qualité est prise telle quelle. Les colonnes se mélangent et les valeurs de formulaire disparaissent.
4. **Une page se diagnostique en quelques millisecondes avec pypdfium2**, déjà présent : tracés de la taille d'un glyphe, surface couverte par des images, texte invisible, caractères de contrôle, mots plausibles. Ces signaux suffisent pour router chaque page vers la couche texte ou vers un modèle de vision.
5. **La vision par page via OpenRouter tient l'échéance et coûte peu.** Mesure faite sur 8 pages synthétiques et 5 modèles : 0,0004 à 0,0007 $ par page, 1,3 à 3,6 s de latence médiane, et 1,7 à 4,7 s pour 8 pages en parallèle. Le texte sort sans erreur sur les pages lisibles. Le modèle reste à choisir sur des pages réelles annotées (N-2), car ces fixtures sont trop propres pour départager les modèles. Deux modèles ratent une page couchée.
6. **Recommandation :** livrer d'abord les gains rapides (§7.1, environ une journée, coût nul), puis en P1 l'audit de page, l'OCR par vision (F-35, F-36) et les adaptateurs DOCX et PPTX. Docling, MarkItDown et l'OCR local ne valent pas leur poids pour une instance à 20 $ par mois.

**Décisions de Baptiste**

- **D-A.** Erreur des PDF sans assez de texte : réutiliser `pdf_no_text_layer` avec la liste des pages, ou créer un nouveau code ? **Tranchée : réutilisation**, livrée avec les gains rapides (§7.1).
- **D-B.** Garder D13 (vision page par page) plutôt que le moteur `mistral-ocr` d'OpenRouter ? **Tranchée : garder D13** (PRD 0.13, DESIGN C-24) ; le moteur sert de témoin au benchmark OCR.
- **D-C.** Ajouter DOCX et PPTX en P1, avec python-docx et python-pptx (MIT) plutôt que MarkItDown ? **Tranchée : oui** (PRD F-39, DESIGN §4.7 et C-23).
- **D-D.** Écarter de la v1 YouTube, l'audio et la vidéo, les tableurs et les jobs asynchrones ? **Tranchée : oui** (PRD §4.1 et Q-14).
- **D-E.** Valider les modifications proposées du PRD et de DESIGN (§8). **Tranchée : oui**, appliquées (D13 et C-24 après D-B).

---

## 1. Ce que QuizTonic accepte aujourd'hui

### 1.1 Entrées

| Entrée | Endpoint | Code |
|---|---|---|
| Texte brut ou Markdown, dans un JSON `{source: {type, text}, options}` | `POST /v1/quizzes` | [routes.py](../../src/quiztonic/api/routes.py) (`create_quiz`), [schemas.py](../../src/quiztonic/api/schemas.py) (`TextSourceIn`, `type ∈ {text, markdown}`, champs inconnus refusés) |
| PDF en `multipart/form-data` (`file`, `options` en JSON) | `POST /v1/quizzes/from-file` | [routes.py](../../src/quiztonic/api/routes.py) (`create_quiz_from_file`, lecture bornée `_read_limited`) |
| Page de démo | `GET /demo` | [demo.py](../../src/quiztonic/api/demo.py) sert [static/demo.html](../../src/quiztonic/api/static/demo.html). L'onglet PDF n'accepte que `application/pdf,.pdf` ; l'onglet texte envoie **toujours** `type: "markdown"`. Aucun champ ne permet de charger un fichier `.md` ou `.txt`. |

Les sources du domaine forment un type somme `TextSource | PdfSource` ([sources.py](../../src/quiztonic/ingestion/sources.py)). L'ingestion tourne dans un thread (`anyio.to_thread.run_sync`, [service.py](../../src/quiztonic/service.py)) et consomme le même budget de 120 s que la génération (DESIGN §3).

### 1.2 Chaîne d'ingestion

1. **Signature.** Le fichier doit commencer par `%PDF-`, sinon 415 ([pdf.py](../../src/quiztonic/ingestion/pdf.py), `extract_pdf_pages`). Ni l'extension ni le `Content-Type` ne sont pris en compte : c'est conforme à DESIGN §4.2.
2. **Plafonds.** La taille est bornée à la lecture puis vérifiée (20 Mo). Le nombre de pages est lu à l'ouverture (100 au plus).
3. **Extraction.** Pour chaque page, pypdfium2 appelle `get_textpage().get_text_bounded()`, puis retire les marqueurs de césure de PDFium (`\x02`, `U+FFFE`). Une page qui a **moins de 50 caractères non blancs** (`MIN_PAGE_CHARS`) vaut `None` et compte comme ignorée.
4. **Assemblage.** Si toutes les pages sont ignorées, l'API renvoie 422 `pdf_no_text_layer`. Sinon, chaque page gardée est normalisée ([normalize.py](../../src/quiztonic/ingestion/normalize.py) : NFKC, apostrophes, caractères de contrôle supprimés, recollage des césures, fusion des retours à la ligne simples), puis les pages sont jointes par `\n\n`. Chaque `Page` porte `origin="text_layer"`.
5. **Longueur.** Le texte assemblé doit faire entre 500 et 250 000 caractères (`_check_length`).
6. **Sections et passages.** Un PDF forme une seule section ; un Markdown est découpé par titres ATX. Les passages font 1 200 caractères avec un chevauchement de 150 ; chacun porte sa page de début et de fin et son `origin` ([segment.py](../../src/quiztonic/ingestion/segment.py)).
7. **Langue.** py3langid vote sur 5 fenêtres ; tout ce qui n'est ni `fr` ni `en` devient `other` ([language.py](../../src/quiztonic/ingestion/language.py)).
8. **Rapport.** Une page ignorée ajoute l'avertissement `pages_skipped`, **sans les numéros de page** : `skipped_pages` ne sort que dans la trace LangSmith ([service.py](../../src/quiztonic/service.py), `_target_language` et `_summarize_document`).

### 1.3 Limites ([config.py](../../src/quiztonic/config.py), `Limits`)

| Limite | Défaut | Réglage | Erreur |
|---|---|---|---|
| Taille de fichier | 20 Mo | `QUIZTONIC_LIMITS__MAX_FILE_MB` | 413 `payload_too_large` |
| Pages PDF | 100 | `…__MAX_PAGES` | 413 `too_many_pages` |
| Caractères après extraction | 250 000 | `…__MAX_CHARS` | 413 `document_too_long` |
| Caractères minimum | 500 | `…__MIN_CHARS` | 422 `document_too_short` |
| Caractères par page pour qu'une page compte | 50 | constante `MIN_PAGE_CHARS` (non configurable) | page ignorée, avertissement `pages_skipped` |

### 1.4 Ce qui marche, ce qui casse, et comment

Les résultats ci-dessous ont été obtenus en appelant `ingest()` en local sur les fixtures du dépôt, sur les fixtures de cette étude (§2.3) et sur les documents réels (§2.1, §2.2). Aucun appel payant n'a été fait pour ce tableau.

| Entrée | Résultat | Code HTTP et message |
|---|---|---|
| Texte ou Markdown de 500 caractères ou plus | ✅ OK. Le Markdown est découpé par titres. | — |
| Texte vide ou trop court | ❌ refusé | 422 `document_too_short` : « The document has N characters, below the minimum of 500. » |
| HTML collé dans le champ texte | ⚠️ accepté, mais les balises restent dans le texte et donc dans les passages et les citations | — |
| `source.type` autre que `text`/`markdown` | ❌ refusé | 422 `validation_error` |
| PDF natif (Word, LaTeX, navigateur…) | ✅ OK, passages localisés par page | — |
| PDF de slides PowerPoint | ⚠️ accepté, mais les slides de moins de 50 caractères sont **jetées alors que leur texte est complet**. Document réel de 35 slides : 6 pages ignorées, dont 3 avec du vrai texte (16 à 44 caractères). Fixture de 3 slides courtes : **422 `pdf_no_text_layer`**, alors que le texte était là. | — ou 422 |
| PDF mixte (pages scannées et pages texte) | ⚠️ pages scannées ignorées, avertissement `pages_skipped` sans les numéros | — |
| PDF scanné | ❌ refusé | 422 `pdf_no_text_layer` : « None of the N pages of the PDF has a text layer (scanned document?). » |
| **PDF au texte vectorisé (cas réel)** | ❌ refusé, **message trompeur** | 422 `document_too_short` : « The document has 193 characters, below the minimum of 500. » |
| PDF scanné avec une couche OCR existante de mauvaise qualité | ⚠️ accepté : l'OCR fautif (« Là cellulc cst l'unítë… ») sert de source aux questions et aux citations | — |
| PDF sans table ToUnicode | ⚠️ accepté : PDFium rend `\x01` pour les glyphes sans valeur Unicode (ici, toutes les lettres accentuées) et la normalisation les supprime **sans rien signaler** (« l'unit de base »). Selon la police, on obtient aussi du charabia. | — |
| PDF en deux colonnes | ⚠️ accepté, mais si le flux dessine ligne par ligne, les deux colonnes se mélangent : « Les volcans se forment là où Les séismes libèrent l'énergie » | — |
| PDF avec une page tournée (`/Rotate 90`) | ⚠️ accepté, mais `get_text_bounded()` renvoie **les lignes dans l'ordre inverse**. Remettre la rotation à 0 avant l'extraction corrige l'ordre (vérifié). | — |
| PDF formulaire (AcroForm) | ⚠️ les valeurs des champs sont absentes (« la mitochondrie », « l'ADN » perdus). `init_forms()` puis `page.flatten()` les récupère (vérifié). | — |
| En-têtes, pieds de page, notes de bas de page | ⚠️ gardés et intercalés entre les pages (« Page 2 sur 4 », en-tête répété). Bruit modéré. DESIGN §4.3 prévoit leur suppression en P1. | — |
| Figure contenant du texte (schéma, capture) | ⚠️ le texte de la figure est perdu, seule la légende reste. Dans la fixture, les faits « 2 ATP et 2 NADH » n'existent que dans la figure. | — |
| PDF chiffré par mot de passe, ou corrompu | ❌ refusé | 422 `pdf_unreadable` : « The PDF could not be opened (it may be encrypted, password-protected or corrupt). » |
| PDF de plus de 100 pages | ❌ refusé | 413 `too_many_pages` |
| Fichier de plus de 20 Mo | ❌ refusé | 413 `payload_too_large` (middleware ou lecture bornée) |
| DOCX, PPTX, ODT, EPUB, image, `.md`, `.txt` envoyés en fichier | ❌ refusés | 415 `unsupported_media_type` : « The file does not start with the PDF signature '%PDF-'. » Le message ne dit pas quels formats sont acceptés. |

Tous ces refus arrivent avant les embeddings, donc sans coût LLM.

### 1.5 Ce que prévoient le PRD et DESIGN

- **PRD F-1, F-2 et F-3 (P0)** : texte, Markdown et PDF avec couche texte. Les pages sans texte d'un PDF mixte sont ignorées « avec un avertissement dans le rapport ». Chaque passage porte son `origin` (`text_layer` ou `ocr`).
- **PRD F-4 (P0)** : les plafonds du tableau ci-dessus, plus un plafond de pages OCRisées (F-35).
- **PRD F-6 (P1)** : URL web avec protection SSRF.
- **PRD F-35 (P1)** : OCR des pages sans couche texte par un **modèle de vision via OpenRouter** (décision D13), détection page par page, pages en parallèle dans l'échéance, au plus 30 pages OCRisées *(choix par défaut)*, coût compté, CER ≤ 3 % (§10.3).
- **PRD F-36 (P1)** : images PNG, JPEG et WebP, une image valant une page, avec une 422 `no_text_detected` pour une image sans texte.
- **PRD §4.1** : l'extraction fine des tableaux, formules et schémas n'est pas un objectif de la v1.
- **DESIGN §4.2 et C-1** : pypdfium2 (BSD-3/Apache-2.0) parce qu'il est rapide, sans dépendance système, et qu'il **rend les pages en image** pour l'OCR. PyMuPDF est exclu (AGPL), pdfplumber est jugé lent et Docling lourd.
- **DESIGN §19** : `Page.origin` et `Passage.origin` existent déjà, et la tâche `ocr` est prévue dans le routage.

**Écarts constatés.** Le rapport ne donne pas les numéros des pages ignorées, alors que F-2 annonce un avertissement exploitable. Le seuil de 50 caractères sert à la fois de détecteur de scan et de filtre, ce qui jette des pages courtes mais complètes. Le PRD et DESIGN ne parlent ni du texte vectorisé, ni des couches texte abîmées, ni des pages tournées.

---

## 2. Documents analysés

### 2.1 Cas réel : `hf-agents-course.md.pdf`

PDF de 9 pages A4 produit par l'app Claude (`Creator: Claude`) via l'impression PDF de macOS (`Producer: macOS … Quartz PDFContext`). Audit fait avec [pdf_page_audit.py](scripts/pdf_page_audit.py) :

| Page | Caractères extraits | Tracés | dont taille de glyphe | Images | Décision actuelle | Route proposée |
|---|---|---|---|---|---|---|
| 1 | 0 | 732 | 670 | 12 (émojis) | ignorée | vision |
| 2 | 0 | 1 006 | 971 | 0 | ignorée | vision |
| 3 | 0 | 1 147 | 1 097 | 0 | ignorée | vision |
| 4 | 27 | 1 330 | 1 275 | 0 | ignorée (< 50) | vision |
| 5 | 0 | 932 | 906 | 0 | ignorée | vision |
| 6 | 65 | 1 053 | 985 | 0 | gardée | vision |
| 7 | 114 | 950 | 872 | 0 | gardée | vision |
| 8 | 38 | 1 232 | 1 166 | 1 | ignorée (< 50) | vision |
| 9 | 0 | 167 | 150 | 4 | ignorée | vision |

**Diagnostic.** Le texte en police proportionnelle (le corps, les tableaux) est converti en contours vectoriels : un tracé par glyphe. Seul le code en police à chasse fixe (`CodeAgent`, `get_weather("Paris")`…) reste du vrai texte, d'où les 27 à 114 caractères des pages 4, 6, 7 et 8. Même les pages 6 et 7, qui « passent » le seuil, ont perdu presque tout leur contenu. L'hypothèse la plus probable est une police système que Quartz ne peut pas embarquer et qu'il dessine donc en contours ; elle n'est pas vérifiée. Le document est une suite de tableaux à deux colonnes, rendus à 150 dpi en environ 8 ms par page (JPEG d'environ 200 Ko).

**Ce qu'il faudrait.** Les 9 pages iraient en vision, pour un coût estimé à 9 × 0,0004 à 0,0005 $, soit environ 0,004 $, et environ 3 s en parallèle. Ce n'est pas mesuré : le document est personnel et n'a pas été envoyé. Avant cela, deux gestes gratuits règlent ce cas : une erreur qui nomme les pages et leur cause, et la possibilité d'envoyer **le Markdown d'origine** (le nom du fichier montre que c'en était un).

### 2.2 Autres documents réels (analyse locale, contenu non reproduit)

| Document | Production | Résultat actuel | Constat |
|---|---|---|---|
| Cours exporté en PDF depuis Word, 9 pages, environ 8 000 caractères | Microsoft Word | ✅ OK, 11 passages, `fr`, 85 ms | Images sur 7 à 30 % de la surface des pages, sans texte à extraire. Aucun en-tête ni pied répété. |
| Slides de conseil exportées en PDF depuis PowerPoint, 35 pages en 16:9, environ 12 000 caractères | PowerPoint 365 | ⚠️ OK, mais 6 pages ignorées (2, 4, 5, 6, 12, 28) | 3 slides de titre ou de transition au texte complet (16 à 44 caractères) sont jetées à tort. Les 3 autres slides sont une image seule ; l'une d'elles est une image humoristique avec du texte. **Tout ce qui contient du texte ne mérite pas un OCR** : il faut un filtre de valeur après transcription. |
| Cours en DOCX, environ 35 000 caractères, 862 paragraphes | Microsoft Word | ❌ 415 | 7 tableaux qui portent 18 % du texte, 9 images, 6 zones de texte, en-tête et pied de page, notes de bas de page vides. Les titres ont des identifiants de style **localisés** (`Titre1`, `Titre2`), mais leur nom interne reste `heading 1` et `heading 2`, avec un `outlineLvl`. Pour reconnaître les titres, il faut lire le nom du style ou `outlineLvl`, jamais l'identifiant. Pas de macro, ratio de compression maximal de 25. |

### 2.3 Fixtures synthétiques (`docs/research/fixtures/`)

Elles sont générées par [make_dirty_pdfs.py](scripts/make_dirty_pdfs.py) à partir de textes originaux (CC0), avec reportlab, Pillow et pypdfium2, déjà dans l'environnement de dev. Le texte vectorisé est obtenu en remplaçant chaque glyphe par son contour (`FPDFFont_GetGlyphPath`), comme dans le cas réel. Le texte attendu de chaque page est dans `ground_truth.json`. Le bruit des scans n'est pas fixé par une graine : chaque régénération donne des images un peu différentes.

| Fixture | Extraction actuelle | Détectée par l'audit ? | Vision (5 modèles, §5.3) |
|---|---|---|---|
| `vector_text.pdf` | 27 caractères (le code seul) | ✅ `texte_vectorise` (319 tracés de glyphe) | ✅ texte complet (CER ≤ 0,5 %) |
| `scanned.pdf` (penché, puis couché) | 0 caractère | ✅ `scan` | ✅ page penchée ; page couchée ratée par 2 modèles sur 5 |
| `sandwich_bad_ocr.pdf` | OCR fautif accepté | ✅ `texte_illisible` (texte invisible sur un scan, tokens lettres-chiffres) | ✅ texte correct |
| `no_tounicode.pdf` | accents perdus | ✅ `texte_illisible` (1,4 % de caractères de contrôle) | ✅ accents rétablis |
| `two_columns.pdf` | colonnes mélangées | ❌ non détecté (il faudrait analyser les positions des caractères, §4.3) | ✅ colonnes dans l'ordre |
| `figure_with_text.pdf` | faits de la figure perdus | ⚠️ `texte_et_figures` (image sur 17 % de la page) | ✅ libellés et faits transcrits |
| `headers_footers.pdf` | en-tête et pied intercalés | — (se détecte d'une page à l'autre) | non testé |
| `form.pdf` | valeurs absentes | — (se détecte à la lecture des champs du formulaire) | non testé |
| `rotated.pdf` | lignes inversées | — (`get_rotation() ≠ 0`) | non testé |
| `slides.pdf` | 422 `pdf_no_text_layer` | ✅ `texte_court` : garder la couche texte | ✅ |

---

## 3. Formats à couvrir

Les usages visés sont les étudiants, les formateurs, l'e-learning, les RH (onboarding, procédures) et les entreprises (documentation interne). Le client principal reste l'intégrateur EdTech ou LMS (PRD §5) : il relaie ce que ses utilisateurs déposent.

**Fréquence** : ●●● très courant, ●● courant, ● rare (estimation qualitative). **Valeur pour un quiz** : quantité de faits vérifiables et qualité de la structure. **Difficulté** : effort, dépendances, risques.

| Priorité | Format | Sources probables | Fréquence | Valeur | Difficulté | Recommandation |
|---|---|---|---|---|---|---|
| ✅ fait | PDF natif | cours, manuels, procédures exportées | ●●● | haute | — | gains rapides §7.1 (pages courtes, rotation, formulaires) |
| ✅ fait | Texte, Markdown (JSON) | intégrateurs, Notion, Obsidian, wikis | ●● | haute | — | ajouter l'upload de fichier `.md`/`.txt` (§7.1) |
| **QW** | Fichier `.md`/`.txt` | exports Notion, Obsidian ou Google Docs (Markdown natif depuis 2024) | ●● | haute | très faible | démo d'abord, puis `from-file` avec la détection de format |
| **P1** | PDF issu de slides | supports de formation | ●●● | moyenne (texte elliptique) | faible | garder les pages courtes ; vision pour les slides faites d'images |
| **P1** | PDF scanné ou photocopié | polycopiés, archives RH, manuels anciens | ●● | haute | moyenne | F-35 par vision |
| **P1** | PDF au texte vectorisé, ou couche texte abîmée | « imprimer en PDF » de certaines apps, vieux PDF | ● à ●● | haute | moyenne (même chaîne que F-35) | F-35 élargi : détection au §4 |
| **P1** | DOCX | RH, formateurs, entreprises, Google Docs exporté | ●●● | haute (titres, tableaux) | faible | python-docx (MIT) |
| **P1** | PPTX | formation, onboarding | ●●● | moyenne, haute avec les notes du présentateur | faible | python-pptx (MIT) ; numéro de slide comme page |
| **P1** | Images (photo de cours, capture) | étudiants sur mobile | ●● | moyenne à haute | moyenne | F-36, même chaîne que F-35 ; HEIC refusé avec un message clair |
| **P1** | URL de page web | e-learning, documentation, wiki public | ●● | haute | moyenne (SSRF, extraction) | F-6 avec trafilatura (Apache-2.0) |
| P2 | Sous-titres SRT ou VTT, transcriptions | vidéos e-learning, webinaires | ●● | moyenne (oral, redondant) | faible | horodatage comme localisation ; c'est aussi la réponse à « YouTube » |
| P2 | EPUB | manuels, livres | ● | haute, mais souvent au-delà de 250 000 caractères | moyenne (EbookLib est AGPL et donc exclu ; zip et HTML à la main) | sur demande, avec `focus` |
| P2 | ODT, ODP | éducation nationale, secteur public (LibreOffice) | ● | haute | moyenne (odfpy est abandonné : XML durci à la main) | en attendant, conseiller l'export PDF ou DOCX |
| P2 | LaTeX (`.tex`) | supérieur scientifique | ● | haute (formules) | moyenne (pylatexenc, MIT) | accepter comme texte brut en attendant |
| Plus tard | Audio, vidéo | cours enregistrés, podcasts | ●● | moyenne | élevée : transcription de 0,0015 à 0,006 $ par minute, 25 Mo et 60 s par appel côté OpenRouter, ne tient pas en 120 s au-delà de quelques minutes d'audio | seulement avec des jobs asynchrones |
| Non | Vidéo YouTube par URL | e-learning | ●● | moyenne | élevée et risquée : API non officielle, IP cloud bloquées, CGU | demander le fichier de sous-titres |
| Non | XLSX, CSV | glossaires, FAQ, données RH | ● | faible (données plutôt que faits rédigés) | moyenne | refuser ; un glossaire peut passer en texte |
| Non | RTF, Pages, Keynote, e-mails | variés | ● | variable | variable | demander un export PDF ou DOCX |
| Sans travail dédié | Google Docs, Notion | entreprises, étudiants | ●●● | haute | — | ils s'exportent en DOCX, PDF ou Markdown ; un zip Notion viendra plus tard (contrôles de zip nécessaires) |

---

## 4. Documents sales : détection et traitement

### 4.1 Signaux mesurables par page

Ils sont tous calculés par pypdfium2 sur le PDF déjà ouvert, en environ 1 à 10 ms par page, et implémentés dans [pdf_page_audit.py](scripts/pdf_page_audit.py). Les seuils sont des points de départ, à calibrer sur le corpus N-1.

| Signal | Mesure | Ce qu'il détecte | Seuil proposé |
|---|---|---|---|
| `chars` | caractères non blancs de la couche texte | page vide ou presque | 50, mais seulement si la page dessine quelque chose (voir ci-dessous) |
| `glyph_like_paths` | tracés dont la boîte englobante mesure au plus 24 × 24 pt | **texte vectorisé** | ≥ 100 et plus nombreux que les caractères |
| `image_coverage` | surface des objets image rapportée à celle de la page (formes XObject comprises) | scan, figure | ≥ 0,5 : scan ; ≥ 0,1 : figure |
| `invisible_text_objects` | objets texte en mode de rendu 3 (invisible) | couche OCR posée par un scanner (PDF « sandwich ») | présent et image ≥ 0,5 : on ne fait confiance au texte que si la qualité est bonne |
| `control_ratio` | part de caractères `Cc` dans le texte brut, **avant normalisation** | glyphes sans valeur Unicode (ToUnicode absent) | ≥ 1 % |
| `replacement_ratio`, `private_use_ratio` | parts de `U+FFFD` et de caractères de la zone privée | polices sans correspondance Unicode, charabia | ≥ 2 % |
| `letter_ratio` | part de lettres parmi les caractères visibles | charabia fait de symboles | < 0,5 |
| `plausible_word_ratio` | part de mots de 2 à 25 lettres, avec une voyelle et une casse normale | charabia alphabétique | < 0,6 |
| `mixed_token_ratio` | part de tokens qui mêlent lettres et chiffres (`n0yau`, `ce11ule`) | erreurs typiques d'un OCR ancien | ≥ 3 % |
| `rotation` | `page.get_rotation()` | page tournée | ≠ 0 : remettre à 0 avant d'extraire |

**Limite connue.** Ces heuristiques n'attrapent pas un OCR fautif qui ne produit que des mots plausibles. Si le corpus en contient, l'étape suivante est un taux de mots connus, mesuré sur une liste de fréquences FR et EN de 10 000 mots (environ 100 Ko, sous licence compatible à vérifier). Les signaux qui reposent sur la langue ne valent que pour le français et l'anglais, conformément au PRD (§4.1).

### 4.2 Routage par page

| État de la page | Route | `origin` |
|---|---|---|
| Couche texte bonne, sans figure notable | couche texte | `text_layer` |
| Couche texte bonne, mais une image couvre 25 % de la page ou plus, ou il y a beaucoup de tracés | couche texte ; description des figures en option, plus tard | `text_layer` |
| Texte court et rien de dessiné (slide de titre, page de section) | couche texte, **sans l'ignorer** | `text_layer` |
| Texte vectorisé | vision | `ocr` |
| Scan sans couche texte | vision | `ocr` |
| Scan avec une couche OCR invisible de bonne qualité | couche texte (gratuite) | `text_layer` |
| Scan avec une couche OCR invisible de mauvaise qualité, ou couche texte abîmée | vision | `ocr` |
| Page vide (ni texte, ni tracé, ni image) | ignorée, signalée dans le rapport | — |

Sur le cas réel, ce routage envoie les 9 pages en vision. Sur les slides réelles, il garde les 3 slides courtes et envoie en vision les 3 slides faites d'une image. Sur le PDF Word, toutes les pages restent en couche texte.

### 4.3 Traitement cas par cas

- **Texte vectorisé.** Il n'y a pas de couche texte à réparer : seule la vision le lit. Si la page a aussi un peu de vrai texte (le code dans le cas réel), on prend la transcription de toute la page, pour ne pas fusionner deux sources sur une même page.
- **Scan, photo.** On rend la page à 100 ou 150 dpi (§5.3) et on l'envoie à un modèle de vision avec un schéma strict `{text, has_text}`. Une page couchée est mal lue par 2 modèles sur 5 : il faut soit un modèle robuste, soit une seconde tentative après rotation quand la transcription est vide.
- **PDF « sandwich » (scan et OCR invisible).** C'est le cas le plus courant des PDF scannés par un copieur moderne. Le texte invisible est gratuit, mais de qualité inconnue : on le garde s'il passe les seuils de qualité, sinon on refait l'OCR.
- **Couche texte abîmée** (ToUnicode absent, polices Type 3, encodages exotiques). On la détecte **avant** la normalisation, qui efface aujourd'hui les caractères de contrôle et donc la preuve du problème. La page part alors en vision ; au minimum, le rapport porte un avertissement.
- **Images qui contiennent du texte** (schémas, captures). Dans une page dont la couche texte est bonne, la vision transcrit les libellés et peut décrire la figure (tous les modèles testés ont restitué « Glucose → Pyruvate → Acétyl-CoA » et « 2 ATP et 2 NADH »). **Attention :** une description de figure est écrite par le modèle, pas recopiée du document. Une citation qui s'appuie dessus ne prouve pas la même chose qu'une citation littérale. Je propose de marquer ce texte d'une origine distincte (`description`), de l'exclure des citations au départ, et de reporter cette option après F-35.
- **Tableaux.** La couche texte de PDFium aplatit les tableaux ligne par ligne, ce qui suffit souvent à un QCM (la structure n'est pas un objectif de la v1, PRD §4.1). Le Markdown produit par la vision garde la structure en tableau. Pour un DOCX ou un PPTX, on convertit le tableau en Markdown à partir de sa structure, sans perte.
- **Multi-colonnes.** On les détecte zone par zone : sur les boîtes des caractères (`get_charbox`), une large bande verticale vide qui traverse la plupart des lignes signale une gouttière. Si on en trouve une, soit on réordonne les caractères colonne par colonne, soit on envoie la page en vision. La vision a remis les colonnes dans l'ordre avec les 5 modèles testés. Priorité basse : l'ordre du flux est souvent correct.
- **En-têtes et pieds répétés.** Les premières et dernières lignes de chaque page sont comparées après remplacement des chiffres par `#`. Une ligne présente sur au moins la moitié des pages (et 3 au minimum) est retirée et son retrait est signalé. Sur les documents réels, le gain est faible (une seule ligne répétée sur 35 slides) ; la mesure sur le corpus N-1 décidera.
- **Notes de bas de page.** On les garde : ce sont des faits. Leur position en fin de page suffit.
- **Pages tournées.** On appelle `page.set_rotation(0)` avant `get_textpage()` (vérifié sur la fixture). Le correctif tient en une ligne.
- **Formulaires.** On appelle `pdf.init_forms()` avant de charger les pages, puis `page.flatten()` (vérifié). C'est à faire seulement si le PDF a un AcroForm ; c'est rare dans les cours.

### 4.4 Provenance des citations

- La provenance existe déjà par page (`Page.origin`, `Passage.origin`). Une page transcrite par vision devient une `Page(origin="ocr")`, et chaque passage hérite de l'origine de sa première page.
- **Cas à corriger :** un passage qui chevauche une page `text_layer` et une page `ocr` porte aujourd'hui l'origine de sa première page seulement ([segment.py](../../src/quiztonic/ingestion/segment.py), `build_passages`). Je propose une origine `mixed`, ou un découpage aux frontières de pages d'origines différentes ; le découpage est plus simple pour les citations.
- Pour les autres formats, la localisation change de nature : numéro de slide pour un PPTX, chemin de titres pour un DOCX ou une page web, horodatage pour des sous-titres, URL pour le web. Le §6.2 propose de généraliser `Page` en conséquence.

---

## 5. Les moyens : outils et état de l'art (fin 2026)

Les informations de cette section ont été vérifiées sur le web le 2026-12-02 (sources en annexe). « nv » signifie non vérifié.

### 5.1 Benchmarks

- **OmniDocBench** (v1.6, tableau mis à jour jusqu'au 2026-11-26 ; une v1.7 est annoncée). Score global : Sangfor-OCR 97,1, PaddleOCR-VL-1.6 96,3, MinerU2.5-Pro 95,8, **Gemini 3 Flash 92,6**, dots.ocr 90,8, Qwen3-VL-235B 89,8, GPT-5.2 86,6, olmOCR 85,7, Mistral OCR (version 2025) 85,7, Marker 78,4. Docling, MarkItDown et Unstructured n'y figurent pas.
- **olmOCR-Bench** (classement Hugging Face) : OXR-1.0 87,8, Chandra 2 85,8, dots.ocr 1.5 83,9, olmOCR 2 82,4, PaddleOCR-VL 80,0, Marker 76,1, Mistral OCR 72,0.
- **Successeurs.** PureDocBench (arXiv, mai 2026, révisé en septembre) juge OmniDocBench saturé ; le meilleur y fait environ 80 (GLM-5.3-Flash 79,7, Gemini 3.6 Flash 78,3, Claude Opus 5 77,1). ParseBench (LlamaIndex, 2026) met LlamaParse en tête et Docling en bas.
- **Lecture pour QuizTonic.** Les spécialistes de l'OCR (PaddleOCR-VL, MinerU, dots, Chandra) dominent, mais ils demandent un GPU ou ont des licences restrictives. Parmi les modèles généralistes appelables par API, Gemini Flash est le mieux classé. **Aucun benchmark public ne note Claude Haiku ni les petits modèles bon marché d'OpenRouter** : il faudra mesurer nous-mêmes (N-2).

### 5.2 Comparatif des options

Coûts par page A4. Poids : ce que l'option ajoute à l'image Docker (aujourd'hui `python:3.14-slim` avec pypdfium2).

| Option | Qualité | Coût par page | Latence | Licence | Poids Docker | Confidentialité |
|---|---|---|---|---|---|---|
| **pypdfium2** (en place) | parfaite sur une bonne couche texte, nulle sans elle | 0 | ~1 ms par page en extraction, ~8 ms en rendu à 150 dpi (mesuré) | BSD-3 / Apache-2.0 | ~4 Mo, déjà là | local |
| pypdf, pdfplumber, pdfminer.six | couche texte seulement ; pdfplumber gère mieux les tableaux | 0 | pypdf moyen ; pdfplumber 40 à 110 ms par page | BSD-3, MIT, MIT | faible | local |
| **Vision LLM via OpenRouter** (D13) | transcription exacte sur les pages lisibles (mesure §5.3) ; Gemini 3 Flash à 92,6 sur OmniDocBench | **0,0004 à 0,0007 $** (mesuré) | 1,3 à 3,6 s par page, en parallèle | API | **0** | page envoyée au fournisseur ; `data_collection: deny`, ZDR possible |
| Moteur `mistral-ocr` du plugin PDF d'OpenRouter | spécialisé ; 85,7 sur OmniDocBench pour la version 2025, sans score public pour la version actuelle (OCR 4.1) | **0,002 $** plus les tokens (mesuré) | 1,4 s pour 2 pages (mesuré) | API | 0 | PDF envoyé à Mistral via OpenRouter |
| Mistral OCR en direct | idem | 0,004 $ (0,002 $ en batch, nv) | nv | API | 0 | hors passerelle unique (contraire à D12) |
| Docling | bonne structure (titres, tableaux), multi-formats | 0 | CPU : 0,4 à 0,6 s par page selon le rapport technique (configuration nv) | code MIT, poids nv | **plus de 1 Go** (torch et modèles, ordre de grandeur nv) | local |
| MarkItDown | conversion simple vers Markdown ; PDF via pdfminer, moins bien que pypdfium2 | 0 | rapide | MIT | moyen : magika (onnxruntime), et pandas pour XLSX | local, sauf l'extra Azure |
| Unstructured (open source) | multi-formats | 0 | nv | Apache-2.0 | lourd selon les extras | local |
| Unstructured (API) | idem | 0,002 à 0,03 $ | nv | API | 0 | tiers |
| marker, Chandra (Datalab) | très bons (olmOCR-Bench 76 à 86) | 0 en local | GPU requis pour la qualité | code Apache-2.0, mais **poids sous licence OpenRAIL modifiée, à usage commercial restreint** | lourd | local |
| MinerU | excellent (95,8 en version Pro) | 0 | CPU possible (ONNX), lent | licence maison dérivée d'Apache, nv | 0,8 à 2 Go de modèles | local |
| PaddleOCR-VL, olmOCR, DeepSeek-OCR, dots.ocr | parmi les meilleurs | 0 | **GPU requis** | Apache-2.0 (dots : accord séparé, nv) | plusieurs Go | local, ou API tierce (olmOCR sur DeepInfra) |
| Tesseract | correct sur un texte imprimé propre, faible sur une mise en page complexe, aucune figure | 0 | ~1 à 3 s par page sur CPU (ordre de grandeur nv) | Apache-2.0 | ~30 à 40 Mo avec `fra` et `eng` (nv) | local |
| RapidOCR | correct, meilleur que Tesseract sur les captures (nv) | 0 | CPU via onnxruntime, nv | Apache-2.0 | wheel de 27 Mo, plus onnxruntime et les modèles | local |
| LlamaParse, Reducto, Azure DI, Google Document AI, AWS Textract | bons à très bons | 0,001 à 0,05 $ | variable | API | 0 | tiers, hors OpenRouter |

### 5.3 Mesure faite : vision via OpenRouter

[vision_ocr_probe.py](scripts/vision_ocr_probe.py), résultats bruts dans `docs/research/results/`. Les 8 pages des fixtures (scan penché, scan couché, texte vectorisé, OCR existant mauvais, ToUnicode absent, deux colonnes, texte avec schéma, slide courte) sont rendues à 150 puis 100 dpi. Chaque appel utilise un schéma JSON strict et `data_collection: deny`. Les 8 pages d'un modèle partent en parallèle. Le CER est calculé après normalisation des espaces et du Markdown, sur les 6 pages lisibles hors schéma ; la page avec schéma est jugée sur la présence des faits.

| Modèle | Coût par page à 150 dpi | à 100 dpi | Latence médiane | 8 pages en parallèle | CER des pages lisibles | Page couchée | Faits du schéma |
|---|---|---|---|---|---|---|---|
| `anthropic/claude-haiku-5.5` | 0,00042 $ | ≈ 0,00024 $ (estimé) | 2,7 s | 3,0 s | 0 % | ✅ | ✅ |
| `google/gemini-3.1-flash-lite` | 0,00051 $ | 0,00051 $ (forfait de tokens par image) | 1,7 s | 2,9 s | 0 % | ✅ | ✅ |
| `mistralai/mistral-small-2603` | 0,00040 $ | 0,00027 $ | 1,3 s | 1,7 s | ≤ 0,3 % | ❌ vide à 150 dpi, ✅ à 100 dpi | ✅ |
| `qwen/qwen3-vl-30b-a3b-instruct` | 0,00042 $ | 0,00024 $ | 3,6 s | 4,7 s | 0 % | ✅ | ✅ |
| `openai/gpt-5.4-nano` | 0,00071 $ | 0,00042 $ | 2,1 s | 2,5 s | ≤ 0,5 % | ❌ CER de 72 à 77 % | ✅ |

**Lecture.**

- Le coût est d'environ 0,0005 $ par page. OCRiser les 30 pages du plafond F-35 coûte donc environ 0,015 $, soit l'équivalent de 8 questions livrées à 0,0019 $. Un quiz de 10 questions sur 10 pages scannées passe d'environ 0,019 $ à environ 0,024 $ (+25 %).
- La latence est d'environ 3 s par vague de pages parallèles. Avec 10 appels simultanés, 30 pages font 3 vagues, soit environ 10 s. C'est compatible avec l'échéance de 120 s, mais la génération seule a déjà un p95 de 84 à 114 s (DESIGN §21). **L'OCR doit avoir son propre budget de temps** (voir §6.3).
- **Les fixtures sont trop propres pour classer les modèles** : la police est nette et le bruit léger, si bien que 4 modèles sur 5 font 0 % d'erreur. Seule la page couchée les distingue. Le choix du modèle demande des pages réelles annotées (N-2) : photos de cours, scans de copieur, tableaux, écriture manuscrite.
- **Haiku 5.5 passe par la clé Anthropic de Baptiste (BYOK).** OpenRouter renvoie alors `cost: 0`, et le vrai coût est dans `cost_details.upstream_inference_cost`. Le script en tient compte depuis la dernière exécution, mais les deux premiers fichiers de résultats affichent 0 $ pour Haiku. Haiku 5.5 n'accepte pas `temperature` : avec `require_parameters: true`, l'envoyer donne une 404 « No endpoints found » ; c'est aussi le cas de gpt-5.4-nano.
- **Un modèle de vision peut inventer du texte.** Ce risque n'est pas mesurable sur des fixtures propres. Les garde-fous sont le schéma strict avec `has_text`, la température 0 quand le modèle l'accepte, le CER sur N-2, et l'origine `ocr` visible dans les citations.

### 5.4 Le moteur `mistral-ocr` d'OpenRouter, revu

DESIGN D13 l'avait écarté parce qu'il ne renverrait pas « une transcription localisée par page exploitable pour les citations ». **Le test du 2026-12-02 nuance ce point.** Sur `scanned.pdf` (2 pages), l'annotation `file` du message renvoie un tableau `content` qui contient une partie texte par page, encadrée de `<file name=…>` et `</file>`. Le coût mesuré est de 0,00404 $ pour 2 pages (0,002 $ par page plus 0,00004 $ de tokens), en 1,4 s.

Je recommande quand même de **garder D13**, pour quatre raisons :

1. Cette structure par page **n'est pas documentée** : la doc ne décrit aucune organisation par page, et un changement silencieux casserait les citations.
2. Le moteur coûte **4 à 5 fois plus** que les modèles de vision mesurés (0,002 $ contre environ 0,0005 $ par page).
3. Il traite tout le PDF : il faudrait extraire les seules pages à OCRiser dans un nouveau PDF (`PdfDocument.new()` et `import_pages`).
4. On perd le choix du modèle par benchmark (F-38). Le moteur reste un bon repli à évaluer sur N-2 si les tableaux ou les formules comptent.

Un point en sa faveur, relevé en relisant les résultats bruts : sur la page couchée de `scanned.pdf`, que deux modèles de vision sur cinq ratent, le début de la transcription du moteur est juste (seuls les 160 premiers caractères ont été conservés).

### 5.5 Verdict sur les outils

- **PDF : garder pypdfium2 (C-1 confirmé).** Il expose tout ce qu'il faut pour l'audit : types d'objets, boîtes, mode de rendu du texte, polices, rotation, formulaires et rendu en image. Aucun autre outil n'apporte plus pour un coût d'image nul.
- **Pages difficiles : vision via OpenRouter (D13 confirmé).** Elle ajoute zéro octet à l'image Docker, coûte environ 0,0005 $ par page, tient l'échéance, et donne aussi les figures et les tableaux.
- **DOCX et PPTX : python-docx et python-pptx (MIT, sur lxml).** Ils sont légers, donnent la main sur les titres, les tableaux, les notes de slides et la provenance, et n'ajoutent que quelques Mo (lxml, ordre de grandeur nv). Je déconseille MarkItDown, qui tirerait magika et onnxruntime sans mieux faire ; Docling et Unstructured sont trop lourds pour l'instance.
- **Web : trafilatura** (Apache-2.0 depuis la version 1.8 ; version 2.4.0 du 2026-11-23) derrière un client httpx anti-SSRF. html2text est exclu (GPL-3.0).
- **OCR local (Tesseract, RapidOCR)** : seulement comme « mode confidentiel » si un opérateur refuse d'envoyer des pages à un tiers. Ce n'est pas un besoin aujourd'hui.

---

## 6. Architecture d'ingestion cible

```mermaid
flowchart LR
    U[Upload ou JSON] --> S{Signature}
    S -->|%PDF-| P[PDF : audit par page]
    S -->|PK + Content_Types| O[DOCX / PPTX]
    S -->|PNG, JPEG, WebP| I[Image = 1 page]
    S -->|UTF-8 sans NUL| T[Texte / Markdown]
    S -->|autre| E[415 + formats acceptés]
    P -->|bonne couche texte| L[Texte natif]
    P -->|vectorisé, scan, abîmé| V[Rendu + vision, en parallèle]
    I --> V
    O --> L
    T --> L
    L --> D[Document : pages, sections, passages, origine]
    V --> D
```

### 6.1 Détection du format par signature

Un petit détecteur maison d'une vingtaine de règles suffit pour une liste blanche, et coûte moins que Magika (Apache-2.0, mais qui tire onnxruntime, environ 16 Mo de wheel plus ses dépendances).

| Signature | Format |
|---|---|
| `%PDF-` | PDF |
| `PK\x03\x04` et `[Content_Types].xml` qui déclare `word/document.xml`, `ppt/presentation.xml` ou `xl/workbook.xml` | DOCX, PPTX ou XLSX (XLSX refusé) |
| `PK` et une première entrée `mimetype` égale à `application/vnd.oasis.opendocument.*` ou `application/epub+zip` | ODT, ODP, EPUB (P2) |
| `\x89PNG`, `\xFF\xD8\xFF`, `RIFF....WEBP` | PNG, JPEG, WebP |
| `ftypheic` | HEIC : 415 qui demande un JPEG |
| décodable en UTF-8 (ou BOM UTF-16), sans octet NUL | texte : Markdown si l'extension est `.md` ou s'il y a des titres ATX, texte brut sinon ; `WEBVTT` ou des horodatages SRT donnent des sous-titres (P2) |
| tout le reste | 415, avec la liste des formats acceptés dans le message |

L'extension n'est qu'un indice, utilisé seulement pour départager Markdown et texte brut. Le `Content-Type` déclaré est ignoré, comme aujourd'hui.

### 6.2 Représentation intermédiaire commune

On garde `Document`, avec trois évolutions :

- `source_type` : ajouter `docx`, `pptx`, `image`, `url`, puis `subtitles`.
- **Localisation** : `Page` devient une unité de localisation générique. Ce peut être un numéro de page PDF, un numéro de slide, l'index d'une image, puis un horodatage. Le libellé change selon le type (« p. 3 », « diapo 3 »), et `Section` porte le chemin de titres des DOCX et des pages web.
- **Origine** : `text_layer` (couche texte d'un PDF ou structure native d'un DOCX, PPTX ou HTML), `ocr` (transcription par vision), puis plus tard `description` pour les descriptions de figures, que les citations n'utilisent pas au départ.

Chaque adaptateur produit une liste `(localisation, texte, origine)`. La normalisation, les sections, les passages et la langue restent communs. Les citations gardent ainsi le même contrat, quel que soit le format.

### 6.3 Routage par page et budget de temps

1. **Extraction et audit** (thread, CPU) : texte, signaux et route de chaque page, en quelques millisecondes par page.
2. **Plafond** : si plus de 30 pages partent en vision, l'API répond 413 avant toute dépense (F-35), avec le nombre de pages concernées.
3. **OCR** (async, httpx ou `ChatOpenRouter`) : rendu JPEG à 100 ou 150 dpi, appels parallèles sous un sémaphore (10 par défaut), modèle choisi par la tâche `ocr` du routage.
4. **Budget propre** : par exemple 25 s pour toute la phase d'OCR. Une page qui n'a pas abouti dans ce délai est signalée dans le rapport (`pages_ocr_failed`) et le quiz se fait sur le reste, comme une livraison partielle. Une page vide après transcription (`has_text: false`) est signalée, sans erreur.
5. **Rapport** : pages OCRisées, ignorées et échouées avec leurs numéros, et coût OCR à part (F-17).

### 6.4 Synchrone ou jobs asynchrones ?

| Document | OCR (10 appels simultanés, ~3 à 5 s par vague) | Génération (p95 mesuré) | Total | Tient en 120 s ? |
|---|---|---|---|---|
| 10 pages scannées | 1 vague, 3 à 5 s | 84 à 114 s | 87 à 119 s | oui, de justesse au p95 |
| 30 pages scannées (plafond) | 3 vagues, 10 à 15 s | 84 à 114 s | 94 à 129 s | pas toujours : il faut le budget OCR, ou moins de questions |
| 100 pages scannées | 10 vagues, 30 à 50 s | 84 à 114 s | 114 à 164 s | non |
| 1 h d'audio | transcription par morceaux, latence inconnue | — | — | non |

**Recommandation.** On garde D1 (synchrone) avec le plafond de 30 pages OCRisées et le budget OCR. Les jobs asynchrones (`POST /v1/jobs`, puis polling ou webhook) ne valent le coup que si des intégrateurs demandent de gros scans ou de l'audio. C'est un changement de contrat et d'exploitation (stockage temporaire, nettoyage) : à garder en P2, comme question ouverte. Le levier C-8 (remplacement en continu) réduirait aussi le p95 de la génération et redonnerait de la marge à l'OCR.

### 6.5 Sécurité

| Risque | Contrôle | Quand |
|---|---|---|
| PDF malveillant : PDFium est du C (5 CVE PDFium corrigées dans Chrome en 2026, dont une exécution de code à distance) | Suivre les versions de pypdfium2. Avant l'ouverture publique, parser dans un sous-processus jetable avec `RLIMIT_AS`, `RLIMIT_CPU`, un délai dur, sans réseau, en utilisateur non root (déjà le cas pour l'image). | Phase 4 (durcissement) ; le risque existe déjà |
| Bombe de décompression (DOCX, PPTX, EPUB, zip Notion) | Pré-valider le zip avant le parseur : au plus 2 000 entrées, 100 Mo décompressés **comptés à la lecture** (le `file_size` du répertoire central peut mentir), un ratio de 100 au plus par entrée, pas de zip imbriqué, pas de chemin absolu ni de `..` | avec DOCX et PPTX |
| XML (XXE, billion laughs) | lxml avec `resolve_entities=False`, sans `huge_tree` ni réseau ; defusedxml pour la bibliothèque standard ; vérifier `pyexpat.EXPAT_VERSION` ≥ 2.7.2 dans l'image | avec DOCX et PPTX |
| Macros, objets OLE, relations externes (modèle distant : balise de pistage, SSRF) | Refuser `.docm`, `.pptm`, `.xlsm`, et tout fichier qui contient `vbaProject.bin` ou `oleObject*.bin`. Ne jamais suivre une relation `TargetMode="External"`. Rien n'est exécuté ni téléchargé. | avec DOCX et PPTX |
| Bombe d'image | `Image.MAX_IMAGE_PIXELS` fixé (par exemple 50 Mpx), `DecompressionBombWarning` transformé en erreur, redimensionnement avant l'envoi au modèle | avec F-36 |
| SSRF (URL) | Résoudre le nom, refuser les IP privées, locales, link-local, de métadonnées (`169.254.169.254`, `fd00:ec2::254`), IPv4 dans IPv6 et NAT64, puis **se connecter à l'IP validée** (contre le DNS rebinding). Revalider chaque redirection (3 au plus), plafonner la taille en flux (5 Mo) et le temps (10 s), n'accepter que du HTML ou du texte, ignorer les proxys des variables d'environnement. | avec F-6 |
| Injection de prompt dans un document ou dans le texte OCRisé | Le document reste une donnée (F-30). Le prompt d'OCR dit explicitement de ne pas suivre les consignes de la page. | avec F-35 |
| Licences | Bloquer en CI les dépendances GPL ou AGPL (html2text, EbookLib, PyMuPDF). | maintenant |

---

## 7. Recommandation par phases

### 7.1 Gains rapides (environ une journée en tout, coût nul, sans nouvelle dépendance)

**Livrés le 2026-12-02.** Sur le cas réel, la 422 dit maintenant : « Only pages 6, 7 of 9 have a usable text layer (193 characters, below the minimum of 500). Pages 1-5, 8, 9 have their text drawn as vector shapes, as in some print-to-PDF exports. Send a PDF exported with its text layer, or the text itself as plain text or Markdown to POST /v1/quizzes. » Le conseil ne cite pas DOCX, qui n'est pas encore accepté.

| # | Changement | Effort | Effet | Risque |
|---|---|---|---|---|
| QW1 | **Erreur claire pour un PDF sans assez de texte.** Quand le texte gardé passe sous `min_chars` et que des pages ont été ignorées, répondre 422 `pdf_no_text_layer` en nommant les pages et leur cause probable (texte dessiné en formes, ou image) et ce qu'il faut faire : par exemple « Only pages 6–7 have a usable text layer (193 characters). Pages 1–5, 8, 9 have their text drawn as vector shapes (print-to-PDF export). Send the source file (Markdown, DOCX) or a PDF exported with text. » | 2 à 3 h avec les tests | Le cas réel devient compréhensible. | Le sens du code s'élargit (« pas assez de couche texte ») : à documenter (DESIGN §12.4). L'alternative est un nouveau code `pdf_text_insufficient`. |
| QW2 | **Numéros des pages ignorées dans le rapport**, en plus de l'avertissement `pages_skipped` | 1 h, plus l'instantané OpenAPI | L'intégrateur sait quelles pages manquent (F-2). | Changement additif du contrat |
| QW3 | **Ne plus jeter les pages courtes sans dessin.** Le seuil de 50 caractères ne s'applique qu'aux pages qui contiennent des tracés de glyphe ou des images. | 1 à 2 h | Les slides de titre sont gardées (3 slides réelles sur 35). La fixture `slides.pdf` ne fait que 131 caractères : elle passe de `pdf_no_text_layer` à `document_too_short`, pas à un quiz (corrigé après la mise en œuvre). | Quasi nul |
| QW4 | **Démo : charger un fichier `.md` ou `.txt`.** Le navigateur lit le fichier (`FileReader`) et l'envoie en JSON à `/v1/quizzes` (`markdown` ou `text`) ; l'onglet fichier accepte `.pdf,.md,.markdown,.txt`. | 1 à 2 h, sans changement côté serveur | Le cas réel passe par son Markdown d'origine, gratuitement. | Nul |
| QW5 | **Pages tournées** : `page.set_rotation(0)` avant l'extraction | 30 min et un test | Lignes dans le bon ordre | Nul |
| QW6 | **Couche texte abîmée** : compter les caractères de contrôle avant la normalisation et ajouter un avertissement `text_layer_damaged` avec les pages | 1 h | Les accents perdus ne sont plus silencieux. | Faux positifs à surveiller (seuil de 1 %) |
| QW7 | **Message de la 415** : lister les formats acceptés | 15 min | Meilleure expérience d'intégration | Nul |

### 7.2 P1 (itération 2 du PRD)

| Étape | Contenu | Effort | Coût par document | Risques |
|---|---|---|---|---|
| P1-a. Audit et OCR des PDF (F-35 élargi) | Signaux du §4.1, routage du §4.2, rendu à 100 ou 150 dpi, vision en parallèle avec schéma strict, plafond de 30 pages, budget OCR, `origin="ocr"`, coût OCR dans le rapport, tâche `ocr` validée au démarrage (capacité image et sortie structurée) | 3 à 5 jours | ~0,0005 $ par page OCRisée (mesuré) ; 0 pour un PDF natif | Texte inventé (CER sur N-2), page couchée (choix du modèle et seconde tentative), p95 au-delà de 120 s (budget OCR, C-8), pages envoyées au fournisseur (comme le texte aujourd'hui ; ZDR possible) |
| P1-b. Benchmark OCR | Une vingtaine de pages réelles annotées (N-2) : scans de copieur, photos de mobile, tableaux, texte vectorisé, page couchée ; CER et coût par page pour 4 ou 5 modèles, avec F-38 et le moteur `mistral-ocr` en témoin | 1 à 2 jours d'annotation, puis ~0,10 $ de mesure | — | Pages sous licence libre à trouver (Q-4) |
| P1-c. Images (F-36) | Même chaîne, une image valant une page, plafonds de pixels et de taille, 422 `no_text_detected` | 1 jour après P1-a | ~0,0005 $ par image | HEIC (photos d'iPhone) : 415 avec un message clair ; Safari convertit en général en JPEG à l'envoi (nv) |
| P1-d. Détection par signature et zip sûr | §6.1 et contrôles du §6.5 ; `from-file` accepte aussi `.md` et `.txt` | 1 jour | 0 | Faible |
| P1-e. DOCX et PPTX | python-docx et python-pptx : titres par nom de style ou `outlineLvl`, tableaux en Markdown, zones de texte, notes de slides, numéro de slide comme page ; images intégrées en vision seulement si elles ont une valeur | 2 à 3 jours | 0 (plus la vision si des images sont transcrites) | Zones de texte et notes de bas de page mal couvertes par python-docx (nv) ; bombes de zip (P1-d) |
| P1-f. URL (F-6) | httpx anti-SSRF et trafilatura | 2 à 3 jours | 0 | SSRF (§6.5), pages rendues en JavaScript non couvertes |
| P1-g. En-têtes et pieds, colonnes | Suppression des lignes répétées (DESIGN §4.3) ; gouttière détectée, page envoyée en vision | 1 à 2 jours | 0, ou de la vision pour les pages en colonnes | Faux positifs ; gain à mesurer sur N-1 avant de livrer |

**Ordre conseillé :** P1-a, puis P1-b, P1-c, P1-d, P1-e, P1-f et P1-g. F-35 règle le cas réel et tous les PDF sales. DOCX et PPTX ont le meilleur rapport valeur sur effort parmi les nouveaux formats.

### 7.3 Plus tard (P2)

- Description des figures dans les pages au texte bon, avec l'origine `description` et hors citations. Coût : un appel vision par page concernée.
- Sous-titres SRT et VTT, EPUB, ODT et ODP, LaTeX, zip d'export Notion.
- Jobs asynchrones pour les gros documents et l'audio (D1 à réviser), si la demande existe.
- Isolation des parseurs en sous-processus (à faire en Phase 4, avant l'ouverture publique).
- Mode OCR local (Tesseract ou RapidOCR) si un opérateur l'exige.

### 7.4 Ce que je déconseille

- **Docling, MarkItDown ou Unstructured en dépendance.** Ils pèsent de quelques dizaines de Mo à plus d'un Go, n'apportent pas mieux que pypdfium2 et la vision sur nos cas, et l'un d'eux (marker) a des poids sous licence restrictive.
- **YouTube par URL.** C'est une API non officielle, les IP cloud sont bloquées, et les CGU posent problème. Il vaut mieux accepter le fichier de sous-titres.
- **Audio, vidéo, XLSX** en v1 : faible valeur pour un QCM, ou incompatibles avec le mode synchrone.
- **Abaisser le seuil de 500 caractères** pour faire passer le cas réel : le document resterait vide de sens. C'est la détection qu'il faut corriger.

---

## 8. Modifications proposées du PRD et de DESIGN

**Appliquées le 2026-12-02** dans le PRD 0.11 à 0.13 et DESIGN 0.12 à 0.14 ; la justification de D13 et la décision C-24 ont suivi D-B. Deux précisions à l'application : `FileSource` a été retenu plutôt qu'un type par format (DESIGN §4.1), et les plafonds d'archive renvoient 413 `payload_too_large`.

### PRD (vers la v0.11)

- **F-2** : les pages courtes sans dessin sont gardées. Quand le texte utilisable est insuffisant parce que des pages sont sans texte exploitable, la réponse est 422 `pdf_no_text_layer`, avec les numéros des pages et la cause. Le rapport liste les numéros des pages ignorées.
- **F-35** : élargir « page sans texte exploitable » à quatre cas : pas de couche texte, texte vectorisé, couche texte abîmée (caractères de contrôle, de remplacement ou de la zone privée), couche OCR invisible de mauvaise qualité. Ajouter un budget de temps de l'OCR à l'intérieur de l'échéance F-16, et des pages OCR échouées signalées sans faire échouer la requête. Mentionner le coût mesuré (environ 0,0005 $ par page en décembre 2026) et la robustesse aux pages couchées dans le benchmark.
- **F-36** : formats PNG, JPEG et WebP ; HEIC refusé avec un message de conversion.
- **Nouvelle F-39 (P1)** : DOCX et PPTX en upload. Sections tirées des titres, numéro de slide comme localisation, tableaux en Markdown, notes du présentateur incluses ; `.docm` et `.pptm` refusés.
- **Nouvelle F-40 (P1)** : fichiers `.md` et `.txt` acceptés en upload (détection UTF-8).
- **Nouvelle F-41 (P2)** : sous-titres SRT et VTT (horodatage comme localisation), EPUB, ODT et ODP.
- **N-14** : préciser les contrôles de zip (entrées, taille lue, ratio, imbrication), le refus des macros, des OLE et des relations externes, le XML durci, le plafond de pixels des images, et l'isolation des parseurs avant l'ouverture publique.
- **N-1** : ajouter au corpus des PDF sales (texte vectorisé, scans, OCR existant, slides) ; les fixtures de cette étude peuvent servir de base.
- **§4.1** : écarter explicitement de la v1 YouTube, l'audio, la vidéo et les tableurs.
- **D13** : compléter la justification. Le moteur `mistral-ocr` renvoie bien une partie texte par page (observé le 2026-12-02, sans que ce soit documenté), mais il coûte 0,002 $ par page contre environ 0,0005 $ mesuré pour un modèle de vision, et ne se prête pas au benchmark. La décision est inchangée.
- **Nouvelle question ouverte Q-14** : jobs asynchrones pour les documents de plus de 30 pages à OCRiser et pour l'audio, à trancher selon la demande des intégrateurs.

### DESIGN (vers la v0.12)

- **§4.1** : type somme étendu (`DocxSource`, `PptxSource`, `ImageSource`, `UrlSource`) ou `FileSource` avec la détection de format du §6.1 ; `source_type` étendu.
- **§4.2** : remplacer la règle des 50 caractères par l'audit et le tableau de routage (§4.1 et §4.2 de cette étude) ; `set_rotation(0)` avant l'extraction ; détection des caractères de contrôle avant la normalisation ; aplatissement des formulaires.
- **§4.4** : découper les passages aux frontières entre pages d'origines différentes (`text_layer` et `ocr`).
- **§4.6** : nouveaux plafonds : pages OCRisées (30), pixels par image, budget OCR, limites de zip.
- **§12.4** : élargir la définition de `pdf_no_text_layer` ; ajouter `no_text_detected` ; message de la 415 qui liste les formats.
- **§19** : ancrages mis à jour : tâche `ocr`, rendu JPEG, sémaphore, budget, `pages_ocr_failed`.
- **§21** : constats du texte vectorisé, des pages tournées inversées et des accents supprimés sans signal.
- **§22** : C-1 confirmé (l'audit repose sur pypdfium2). Nouvelles décisions : C-22 (détecteur de signatures maison plutôt que Magika), C-23 (python-docx et python-pptx plutôt que MarkItDown ou Docling), C-24 (vision page par page plutôt que le moteur `mistral-ocr`, avec les mesures de cette étude).

---

## Annexes

### A. Reproduire

```bash
uv run python docs/research/scripts/make_dirty_pdfs.py
```

```bash
uv run python docs/research/scripts/pdf_page_audit.py docs/research/fixtures/vector_text.pdf --render-dpi 150
```

```bash
uv run --env-file .env python docs/research/scripts/vision_ocr_probe.py --dpi 150 --budget 0.40 --mistral-ocr
```

Le dernier script est payant (environ 0,02 $ par exécution complète). Il n'envoie que les fixtures synthétiques et s'arrête au budget donné.

### B. Sources (consultées le 2026-12-02)

- OmniDocBench : https://github.com/opendatalab/OmniDocBench
- olmOCR et olmOCR-Bench : https://github.com/allenai/olmocr, https://huggingface.co/datasets/allenai/olmOCR-bench
- PureDocBench : https://arxiv.org/html/2605.07492 ; ParseBench : https://arxiv.org/abs/2604.08538
- OpenRouter, PDF et moteurs : https://openrouter.ai/docs/guides/overview/multimodal/pdfs ; modèles : https://openrouter.ai/api/v1/models ; ZDR : https://openrouter.ai/api/v1/endpoints/zdr ; routage des fournisseurs : https://openrouter.ai/docs/guides/routing/provider-selection ; transcription audio : https://openrouter.ai/blog/tutorials/transcription-on-openrouter/
- Comptage des tokens image : https://platform.claude.com/docs/en/build-with-claude/vision, https://developers.openai.com/api/docs/guides/images-vision, https://aistudio.google.com/docs/media-resolution
- Mistral OCR : https://docs.mistral.ai/models/ocr-4-1, https://mistral.ai/pricing
- Docling : https://github.com/docling-project/docling, https://arxiv.org/html/2509.11720v1 ; MarkItDown : https://pypi.org/project/markitdown/ ; Unstructured : https://unstructured.io/pricing ; marker : https://github.com/datalab-to/marker ; Chandra : https://github.com/datalab-to/chandra ; MinerU : https://github.com/opendatalab/MinerU ; PaddleOCR : https://github.com/PaddlePaddle/PaddleOCR ; RapidOCR : https://pypi.org/project/rapidocr/ ; Tesseract : https://github.com/tesseract-ocr/tesseract
- LlamaParse : https://www.llamaindex.ai/pricing ; Reducto : https://reducto.ai/pricing ; AWS Textract : https://aws.amazon.com/textract/pricing/
- Sécurité : OWASP File Upload https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html, OWASP SSRF https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html, Python XML https://docs.python.org/3/library/xml.html, zipfile https://docs.python.org/3/library/zipfile.html, lxml https://lxml.de/parsing.html, Pillow https://pillow.readthedocs.io/en/stable/reference/Image.html, modèle distant MITRE T1221 https://attack.mitre.org/techniques/T1221/, CVE PDFium 2026 (par exemple https://nvd.nist.gov/vuln/detail/CVE-2026-6306)
- Bibliothèques : PyPI (`https://pypi.org/pypi/<nom>/json`) pour python-docx, python-pptx, mammoth, docx2python, EbookLib (AGPL), html2text (GPL), trafilatura, markdownify, webvtt-py, pylatexenc, magika
- YouTube : https://github.com/jdepoix/youtube-transcript-api, https://developers.google.com/youtube/v3/docs/captions/download
- Export Google Docs en Markdown : https://developers.google.com/workspace/drive/api/guides/ref-export-formats ; export Notion : https://www.notion.com/help/export-your-content
