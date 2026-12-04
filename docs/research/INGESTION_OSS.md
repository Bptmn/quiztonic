# Comment les projets open source branchent leur ingestion

> **État au 2026-12-04** : à jour — les recommandations 1 et 2 (OCR robuste, détecteurs de pages illisibles) sont en production depuis DESIGN 0.27 (C-36). Les recommandations 3, 4 et 6 (en-têtes et pieds de page répétés, statut par page, sections minuscules) restent à faire.

| | |
|---|---|
| **Date** | 2026-12-04 |
| **Statut** | Étude. Aucun code produit modifié, aucun appel payant. |
| **Base** | branche `feat/mvp`, commit `623b540`, PRD 0.15, DESIGN 0.25 |
| **Méthode** | Code lu par l'API GitHub (contenu des fichiers à un commit épinglé) et documentation web. Rien n'a été cloné, téléchargé ni exécuté. |
| **Complète** | [FORMATS.md](FORMATS.md) (2026-12-02), qui compare les bibliothèques et les moteurs d'OCR et a fixé les choix (pypdfium2, OCR par modèle de vision D13/C-24, python-docx et python-pptx C-23). Ici, on regarde **comment les produits réels câblent** ces briques. |

## Résumé

**Ce qu'on apprend, en bref.** Douze projets lus : sept applications RAG (RAGFlow, Kotaemon, Open WebUI, AnythingLLM, Dify, R2R, LlamaIndex), trois chaînes de conversion (Docling, Unstructured, Haystack), le moteur d'OCR olmOCR d'Allen AI et les générateurs de quiz ou de cartes Anki à partir de documents.

1. **QuizTonic est déjà en avance sur le point qui compte pour lui : la traçabilité.** Aucun générateur de quiz open source ne relie chaque question à une citation littérale vérifiée, et aucun ne fait revérifier les réponses par un second modèle. Le plus proche vérifie seulement que les mots de la réponse apparaissent quelque part dans la page. Côté RAG, la plupart perdent ou déforment la position exacte du texte en découpant, et plusieurs perdent même le numéro de page.
2. **QuizTonic est aussi en avance sur le tri page par page.** Plusieurs produits décident « texte ou OCR » pour le document entier : un PDF qui mêle pages texte et pages scannées perd alors ses scans en silence (AnythingLLM, Unstructured). Le rapport de QuizTonic, qui nomme chaque page ignorée avec sa cause, n'a d'équivalent que chez Docling.
3. **Là où les autres sont meilleurs : la robustesse de l'OCR et le nettoyage des pages.** olmOCR, RAGFlow et Docling ont des règles éprouvées pour décider qu'une page est illisible, pour rejeter une transcription ratée, pour réessayer, et pour retirer les en-têtes et pieds de page répétés. C'est ce qu'il faut reprendre, sous forme d'idées et de seuils, sans ajouter de dépendance.
4. **Erreurs à ne pas reproduire, vues dans le code** : écrire le message d'erreur d'une page dans le texte du document, où il devient matière à questions (R2R) ; reconnaître un format à son extension seulement (presque tous) ; dédupliquer par nom de fichier (Kotaemon, AnythingLLM, R2R) ; ouvrir un zip sans limite (Kotaemon).

**Ce qui change pour le produit : rien tout de suite.** Les recommandations 1 et 2 concernent l'OCR, qu'une autre session est en train de coder : elles lui sont transmises sans toucher à son code. Les autres affinent des chantiers déjà prévus.

**Recommandations, classées par valeur sur effort**

| # | Recommandation | Pourquoi | Effort | Rattachement |
|---|---|---|---|---|
| 1 | **Rendre l'OCR robuste** : une page dont l'OCR échoue ne laisse aucun texte (jamais un message d'erreur), une transcription coupée ou qui boucle est rejetée, une seule nouvelle tentative, et une demande trop ratée (par exemple plus de la moitié des pages en échec) reçoit une erreur claire plutôt qu'un quiz maigre. Image calibrée sur son plus grand côté en pixels plutôt qu'en DPI fixe. | Évite des questions sur du texte inventé ou sur un message d'erreur, et borne le coût par page quel que soit le format du papier. | Petit (quelques heures dans le chantier en cours) | F-35, C-24 (**session OCR en cours**) |
| 2 | **Trois détecteurs de page illisible en plus**, gratuits : présence de `(cid:N)` dans le texte, « bruit de scan » (aucune suite de 4 lettres minuscules), et la règle inverse : garder la couche texte quand l'écriture n'est pas lisible par le modèle d'OCR. | Rattrape des couches texte abîmées que les signaux actuels laissent passer. | Petit | F-35, DESIGN §4.2 (**session OCR en cours**) |
| 3 | **Retirer les en-têtes et pieds de page répétés** par récurrence entre pages, en ne regardant que le haut et le bas de chaque page, avec les numéros remplacés par un joker, et en retirant la ligne trouvée seulement, avant de calculer les positions. | Ces lignes polluent les passages et peuvent devenir des citations (« Page 3 sur 12 »). Déjà prévu ; on a maintenant une recette éprouvée (RAGFlow) et un contre-exemple (Haystack). | Moyen (1 à 2 jours avec la mesure sur le corpus) | DESIGN §4.3, FORMATS P1-g |
| 4 | **Un statut par page dans le rapport** : une seule liste `pages` avec, pour chaque page, son origine (texte, OCR), son état (gardée, ignorée, OCR en échec, hors délai) et sa cause, plus un statut « livraison partielle » quand des pages manquent. | Remplace trois listes séparées par une seule vue lisible pour l'intégrateur ; c'est le modèle de Docling. | Petit à moyen (changement additif du contrat) | F-17 (à faire évoluer) |
| 5 | **Rejouer l'OCR depuis le cache des mesures** : vérifier que la clé du cache C-30 contient bien les octets de l'image (ou leur empreinte), le modèle et la version du prompt. | Les évals et le benchmark repasseront les mêmes pages scannées : sans cela, on paie l'OCR à chaque run. | Petit (vérification et un test) | C-30 ; F-34 reste en P2 pour l'API |
| 6 | **Fusionner les sections minuscules** (titre suivi de moins de 200 caractères) dans la suivante quand les titres viendront du DOCX ou des PDF. | Évite des passages de deux lignes nés d'un faux titre (ligne en gras, OCR). | Petit, mais seulement avec F-39 ou Q-8 | F-39, Q-8 (nouveau point de conception) |

**À décider par Baptiste** : rien d'urgent. Valider ou non que les recommandations 1 et 2 soient intégrées au chantier OCR en cours (elles lui ont été transmises par ce rapport) et que la 4 fasse évoluer le contrat du rapport (F-17).

---

## 1. Périmètre et méthode

**Questions posées à chaque projet** : détection du format ; tri par page entre couche texte et OCR ; stratégie d'OCR (local ou vision, résolution, parallélisme, coût) ; mise en page (ordre de lecture, colonnes, en-têtes et pieds, tableaux, figures) ; découpage et survie des positions jusqu'aux citations ; cache par empreinte ; erreurs remontées à l'utilisateur ; sécurité ; tests.

**Projets retenus et commits lus**

| Projet | Licence | Commit (date) | Activité |
|---|---|---|---|
| [infiniflow/ragflow](https://github.com/infiniflow/ragflow) | Apache-2.0 | `c1ef14ec` (2026-12-04) | très active ; **réécrit en Go** en 2026 (DeepDoc Python retiré le 2026-09-28) |
| [Cinnamon/kotaemon](https://github.com/Cinnamon/kotaemon) | Apache-2.0 | `9ad3e4e4` (2026-05-30) | ralentie |
| [open-webui/open-webui](https://github.com/open-webui/open-webui) | licence maison (BSD-3 + clause de marque) | `926f826e` (2026-11-25) | très active ; **idées seulement, pas de code** |
| [Mintplex-Labs/anything-llm](https://github.com/Mintplex-Labs/anything-llm) | MIT | `b0144700` (2026-11-24) | active ; JavaScript |
| [langgenius/dify](https://github.com/langgenius/dify) | Apache-2.0 modifiée (restrictions multi-locataire et logo) | `f0b7318e` (2026-12-04) | très active ; **idées seulement** |
| [SciPhi-AI/R2R](https://github.com/SciPhi-AI/R2R) | MIT | `9c5a94d1` (2025-11-07) | en sommeil depuis 13 mois |
| [docling-project/docling](https://github.com/docling-project/docling) (+ docling-core `b33fc1ff`) | MIT | `63524ccd` (2026-12-04) | très active |
| [Unstructured-IO/unstructured](https://github.com/Unstructured-IO/unstructured) | Apache-2.0 | `1c303268` (2026-12-03) | active |
| [deepset-ai/haystack](https://github.com/deepset-ai/haystack) | Apache-2.0 | `3632b253` (2026-12-04) | active |
| [run-llama/llama_index](https://github.com/run-llama/llama_index) | MIT | `abf5e307` (2026-12-02) | active ; LlamaParse est un service fermé |
| [allenai/olmocr](https://github.com/allenai/olmocr) | Apache-2.0 | `f7cfe4c2` (2026-03-25) | active |
| [lfnovo/content-core](https://github.com/lfnovo/content-core) (ingestion d'open-notebook) | MIT | `edc1a66f` (2026-12-01) | active |

**Générateurs de quiz et de cartes à partir de documents.** Le domaine est pauvre : les recherches GitHub (« quiz generator pdf », « mcq generation pdf llm », « flashcards pdf llm anki », « quiz from pdf ») remontent surtout des projets étudiants de moins de 30 étoiles. Retenus, parce qu'actifs en 2026 :

| Projet | Licence | Commit | Ingestion | OCR | Citation |
|---|---|---|---|---|---|
| [ZeKaiNie/universal-examprep-skill](https://github.com/ZeKaiNie/universal-examprep-skill) (558 ★) | MIT | `5a9e16c0` | pypdfium2 puis pypdf ; DOCX et PPTX par zip + XML | non : page < 20 caractères notée vide | « (fichier p. N) » demandé au modèle, **jamais vérifié** |
| [FrostySL/anki-card-forge](https://github.com/FrostySL/anki-card-forge) | MIT (dépend de PyMuPDF, AGPL) | `9341a375` | pymupdf4llm, Tesseract si < 20 lettres | oui, local | **vérifiée par recouvrement de mots** (alerte < 50 %, erreur < 25 %), sur la page citée |
| [suncloudsmoon/quizzer](https://github.com/suncloudsmoon/quizzer) | MIT | `81714d81` | pages rendues en image à 72 DPI, questions générées directement depuis l'image | tout en vision | **aucune** (le prompt l'interdit) |
| [shbernal/pdfanki](https://github.com/shbernal/pdfanki) | MIT | `3bd43ad7` | pdf.js, EPUB, un chapitre par appel | non | aucune |

Open-notebook (42 000 ★) n'a pas de fonction quiz ; son ingestion, content-core, est étudiée plus bas.

---

## 2. Tableau comparatif

Légende : ✅ fait bien, ⚠️ partiel, ❌ absent ou fautif.

| | Détection du format | Tri texte/OCR | OCR | En-têtes et pieds | Positions jusqu'aux citations | Cache par contenu | Erreurs par page | Sécurité notable |
|---|---|---|---|---|---|---|---|---|
| **QuizTonic (aujourd'hui)** | ✅ signature `%PDF-` | ✅ par page, cause notée | prévu (F-35) | ❌ prévu P1 | ✅ offsets absolus + page + origine | mesures seulement (C-30) | ✅ `skipped_pages`, `damaged_pages` | plafonds avant extraction |
| RAGFlow | ❌ extension | ✅ par page, détecteurs de charabia | local ONNX à 216 DPI, 2e essai zoomé ; chemin vision **séquentiel, 1 échec = document en échec** | ✅ récurrence, parité, suite de numéros | ✅ positions par caractère redécoupées avec le texte | ✅ xxh3 du fichier + cache par appel de modèle | ✅ échec de page récupérable, progression N/N | SSRF à IP épinglée ; pas de garde zip |
| Kotaemon | ❌ extension | ❌ mode choisi par l'utilisateur | services externes | délégué | ⚠️ page héritée ; surlignage flou (ratio 0,5) | ❌ par nom de fichier | ❌ par fichier | ❌ zip sans limite ; URL envoyées à un tiers |
| Open WebUI | ❌ extension puis MIME | ❌ OCR de toutes les images | 8 moteurs ; retries sur 5xx/429 seulement | délégué | ⚠️ page gardée, offset relatif à la page | ⚠️ SHA-256 du texte extrait | ⚠️ par fichier | ✅ SSRF la plus complète ; garde zip |
| AnythingLLM | ❌ extension, repli texte | ❌ OCR seulement si **aucune** page n'a de texte | Tesseract, 4 workers, 300 s ; prend l'image intégrée au lieu de rendre la page | ❌ | ❌ pages jointes, numéros perdus | ❌ par nom de fichier | ❌ partiel silencieux | ❌ SSRF déclarée « pas un contrôle » |
| Dify | ❌ extension | ❌ pas d'OCR natif | via Unstructured | ❌ | ⚠️ page gardée | ✅ SHA3 du fichier, cache d'embeddings | ❌ page vide silencieuse | ✅ tout passe par un proxy Squid filtrant |
| R2R | — | ❌ tout en vision | 150 DPI, sémaphore 5 à 20 | ❌ (le prompt les garde) | ⚠️ une page = un morceau | ❌ id = nom + utilisateur | ❌ **message d'erreur indexé comme texte** | — |
| Docling | ✅ contenu (8 Ko) puis extension | ✅ par région ; `replace_broken_text_layer` par page | local, 216 DPI, lots de 4 | ✅ calque « mobilier » du modèle de mise en page | ✅ page + boîte + plage de caractères par élément | ❌ | ✅ `PARTIAL_SUCCESS` + erreur par page et catégorie | limites zip ; plafonds désactivés par défaut |
| Unstructured | ✅ signature, puis MIME, libmagic, extension | ❌ décision **par document** | Tesseract 350 DPI, séquentiel | ⚠️ seulement en `hi_res` | ❌ coordonnées jetées au découpage | ❌ | ❌ | plafond de pixels |
| Haystack | ❌ extension | ❌ | ❌ | ⚠️ n-grammes communs à toutes les pages, `replace` global | ✅ page + offset source par morceau | ⚠️ id = empreinte du contenu | ❌ « log et on passe » | ❌ |
| LlamaIndex | ❌ extension | ❌ | LlamaParse (fermé) | ❌ | ⚠️ page héritée ; offset retrouvé par `find()` | ✅ empreinte contenu + transformation | ❌ « log et on passe » | ❌ |
| olmOCR | — (PDF seulement) | filtre de documents | vision, **plus grand côté 1 288 px**, 8 essais à température croissante | — | ✅ plages `[début, fin, page]` sur le texte concaténé | id = SHA-1 du texte | ✅ seuil d'échec par document | — |
| content-core | ✅ signature (512 octets), inspection du zip | délégué | Docling optionnel | ❌ | ❌ | ❌ | ✅ règle écrite (voir §3.12) | — |

---

## 3. Notes par projet

Liens au commit lu. Les chemins RAGFlow sont ceux du code Go actuel ; ses commentaires citent la ligne Python d'origine.

### 3.1 RAGFlow (DeepDoc)

- **Tri par page** ([`internal/deepdoc/parser/pdf/parser.go`](https://github.com/infiniflow/ragflow/blob/c1ef14ecfeaf22f7c043f6fd2683c862beaf82a8/internal/deepdoc/parser/pdf/parser.go), `processPage`) : une page a des « caractères propres » si elle en a, sans bruit de scan ni charabia. Les pages propres gardent leur texte (l'OCR ne fait que regrouper les lignes et lire les zones vides) ; les autres passent en OCR complet.
- **Détecteurs de charabia** ([`util/garbled.go`](https://github.com/infiniflow/ragflow/blob/c1ef14ecfeaf22f7c043f6fd2683c862beaf82a8/internal/deepdoc/parser/pdf/util/garbled.go)) :
  - `IsGarbledText` : au moins 30 % de caractères de la zone privée, `U+FFFD`, de contrôle ou non attribués, **ou** présence de `(cid:N)` ;
  - `IsGarbledByFontEncoding` : préfixe de police sous-ensemble (`ABCDEF+`) sur au moins 30 % des caractères, moins de 5 % de CJK et plus de 40 % de ponctuation ASCII ;
  - `IsScanNoise` : au moins 30 caractères ; texte réel si au moins 10 % de chiffres ; sinon bruit si la plus longue suite de minuscules latines fait moins de 4 ;
  - pas de décision sous 20 caractères ;
  - `OcrCanRepresent` : si l'alphabet du modèle d'OCR couvre moins de 80 % des caractères de la page, on **garde** la couche texte plutôt que de la remplacer par un OCR qui ne sait pas lire cette écriture.
- **OCR** : modèles ONNX locaux, rendu à 216 DPI, nouvel essai unique à un zoom plus fort (plafond 9) si la page ne donne rien ; 16 pages en parallèle. Le chemin par modèle de vision ([`pdf_vision_dispatch.go`](https://github.com/infiniflow/ragflow/blob/c1ef14ecfeaf22f7c043f6fd2683c862beaf82a8/internal/ingestion/component/pdf_vision_dispatch.go)) rend en PNG à 216 DPI, traite les pages **une par une** et fait échouer **tout le document** au premier échec de page : à ne pas reproduire.
- **En-têtes et pieds** ([`layout/toc_header_footer.go`](https://github.com/infiniflow/ragflow/blob/c1ef14ecfeaf22f7c043f6fd2683c862beaf82a8/internal/deepdoc/layout/toc_header_footer.go), `RemoveHeaderFooterBoxes`) : zones des 10 % du haut et du bas (14 % s'il y a un blanc d'au moins 18 pt), documents de 3 pages ou plus ; trois pistes : **parité** (texte présent sur au moins 40 % des pages paires ou impaires, pour les en-têtes alternés des livres), **localité** (au moins 3 pages consécutives, même hauteur à 4 pt près), **suite de numéros** (un nombre qui augmente de 1 sur au moins 3 pages) ; expressions régulières pour « Page X of Y », « - 3 - », chiffres romains. La table des matières est retirée grâce au plan du PDF.
- **Colonnes** : détecteur de gouttière plus k-moyennes, 4 colonnes au plus, réglé sur 70 pages annotées.
- **Positions** : chaque unité de texte porte ses positions `@@page x0 x1 y0 y1##`, retirées du texte final ; `general_pdf_source_positions.go` (`pdfSourceSpan{start, end, positions}`) redécoupe ces positions par offsets de caractères quand une unité est coupée. C'est l'équivalent le plus proche des offsets de QuizTonic.
- **Cache** : empreinte xxh3-128 du fichier à l'upload pour sauter les documents inchangés ; cache des résultats de modèle par morceau, clé = empreinte de champs préfixés par leur longueur (tâche, modèle, morceau, réglages).
- **Erreurs** : politique écrite en tête de `parser.go` : un échec de rendu, d'OCR ou de mise en page sur une page est récupérable, la page retombe sur ses caractères natifs et l'erreur est gardée ; progression page par page.
- **Tests** : 549 fichiers de tests, tests de parité « golden » contre l'ancienne sortie Python.

### 3.2 Kotaemon

- Format par extension ; OCR = mode choisi par l'utilisateur pour tout le document, pas de tri par page. Bogue : les pages au libellé non numérique (chiffres romains) sont jetées en silence ([`loaders/pdf_loader.py`](https://github.com/Cinnamon/kotaemon/blob/9ad3e4e49aa35b8acddd235918a5d9753c1cfdf9/libs/kotaemon/kotaemon/loaders/pdf_loader.py), l. 80-90).
- **Citations** : le modèle renvoie des extraits, retrouvés par `difflib.SequenceMatcher` avec des seuils de 25 % et 35 % ([`indices/qa/utils.py`](https://github.com/Cinnamon/kotaemon/blob/9ad3e4e49aa35b8acddd235918a5d9753c1cfdf9/libs/kotaemon/kotaemon/indices/qa/utils.py)) ; le surlignage dans le PDF compare côté navigateur avec un ratio de 0,5. Ces seuils accepteraient une paraphrase : la citation littérale de QuizTonic est plus stricte, à garder.
- Doublons par **nom de fichier** ; zips extraits par `extractall` sans limite ; URL envoyées à `r.jina.ai` (fuite vers un tiers).

### 3.3 Open WebUI (idées seulement : licence maison)

- Format par extension, MIME du client en repli ; seul contrôle de contenu : `zipfile.is_zipfile` pour la garde anti-bombe.
- **Garde zip** : somme des tailles décompressées ≤ `min(max(10 Mo, 100 × taille du fichier), plafond)`, 100 Mo par défaut.
- **OCR Mistral** ([`retrieval/loaders/mistral.py`](https://github.com/open-webui/open-webui/blob/926f826eaef6179c092a936eede6c7363e425975/backend/open_webui/retrieval/loaders/mistral.py)) : 3 nouvelles tentatives à délai exponentiel, **seulement** sur 5xx, 429 et délais dépassés ; délais séparés pour l'envoi (120 s) et le traitement (300 s) ; compte des pages sautées. Les échecs de Docling renvoyés dans une réponse HTTP 200 sont vérifiés explicitement.
- **SSRF** ([`retrieval/web/utils.py`](https://github.com/open-webui/open-webui/blob/926f826eaef6179c092a936eede6c7363e425975/backend/open_webui/retrieval/web/utils.py)) : refus de `\`, tabulation, CR et LF dans l'URL (confusion de `urlparse`) ; http(s) seulement ; résolution puis `is_global`, IPv4 cachée dans IPv6 comprise (mappée, 6to4, Teredo, NAT64) ; contrôle à la connexion sur la même résolution (contre le DNS rebinding) ; redirections refusées ; **corps compressés refusés** (`assert_identity_encoding`), car leur taille décompressée est choisie par l'expéditeur.
- Découpage : 1 024 caractères, chevauchement 100, `add_start_index=True` mais **relatif à la page**.

### 3.4 AnythingLLM

- Format par extension ; repli texte si le premier Ko a moins de 10 % d'octets nuls ou de contrôle ([`collector/utils/files/index.js`](https://github.com/Mintplex-Labs/anything-llm/blob/b01447009150507ae0cfd1304e3492fcaf2a92d8/collector/utils/files/index.js)).
- **OCR seulement si aucune page n'a de texte** ([`convert/asPDF/index.js`](https://github.com/Mintplex-Labs/anything-llm/blob/b01447009150507ae0cfd1304e3492fcaf2a92d8/collector/processSingleFile/convert/asPDF/index.js)) : un PDF mixte perd ses scans en silence. L'OCR ne rend pas la page : il prend la première image intégrée, donc perd le texte vectorisé et les surimpressions. Budget global de 300 s ; à l'expiration, les pages faites sont rendues **sans signaler** les autres.
- Pages jointes par `\n\n` : les numéros de page disparaissent ; un en-tête de métadonnées est ajouté à chaque morceau, ce qui gonfle sa taille et décale les positions.

### 3.5 Dify (idées seulement : licence Apache modifiée)

- [`pdf_extractor.py`](https://github.com/langgenius/dify/blob/f0b7318ef9520137a938e1ac0343ef2f19c36a3e/api/core/rag/extractor/pdf_extractor.py) utilise pypdfium2 page par page, comme QuizTonic, avec fermeture explicite de la page et de sa couche texte dans des `finally`. Pas d'OCR natif : une page scannée donne un document vide, sans avertissement.
- Tableaux Word convertis en Markdown (première ligne = en-tête, cellules complétées).
- Empreinte SHA3-256 du fichier à l'upload, cache des embeddings par (modèle, empreinte, fournisseur).
- **SSRF** : toutes les requêtes sortantes passent par un proxy Squid dont la liste bloque les réseaux privés ; le proxy résout et se connecte lui-même, ce qui couvre le rebinding et les redirections. Même les images externes d'un DOCX passent par ce chemin.

### 3.6 R2R (en sommeil)

- `VLMPDFParser` ([`py/core/parsers/media/pdf_parser.py`](https://github.com/SciPhi-AI/R2R/blob/9c5a94d151f90876bd7eb860f300a8fd662dc481/py/core/parsers/media/pdf_parser.py)) : rendu par pdf2image (poppler, GPL) à 150 DPI, JPEG en base64, sémaphore de 5 à 20 appels, remise en ordre des pages. **Aucun tri** : toutes les pages vont en vision.
- **Défaut grave** (l. 218-226) : sur exception, la page vaut `"Error processing page: …"`, texte ensuite découpé et indexé comme du contenu. Réponse vide : `""` avec un simple avertissement dans les logs. Pas de nouvelle tentative.
- Identifiant de document = nom de fichier + utilisateur, pas le contenu.

### 3.7 Docling

- **Format** ([`docling/datamodel/document.py`](https://github.com/docling-project/docling/blob/63524ccd3249a038abb61fbd86f479186bf79795/docling/datamodel/document.py), `_guess_format`) : `filetype` sur les 8 192 premiers octets, puis extension ; inspection des membres d'un zip pour distinguer les formats Office.
- **Tri** : l'ancien seuil `bitmap_area_threshold=0.05` (OCR de toute la page si les images couvrent plus de 75 %, des seules zones d'image au-delà de 5 %, rien en dessous) est remplacé par `OcrOptions.mode`. Le mode par défaut n'OCRise une région que si elle chevauche une image, n'a pas de texte visible, ou contient un tracé que le texte n'explique pas ([`models/base_ocr_model.py`](https://github.com/docling-project/docling/blob/63524ccd3249a038abb61fbd86f479186bf79795/docling/models/base_ocr_model.py)). Nouveauté : `replace_broken_text_layer` détecte une couche texte cassée **par page** et remplace le texte de cette page seule par l'OCR ; un score de qualité par page est exposé.
- Rendu à 216 DPI (`scale=3.0`), lots de 4 pages, une file par étape ; `document_timeout` désactivé par défaut (90 à 120 s conseillés).
- **Erreurs** : `ConversionStatus` = SUCCESS, PARTIAL_SUCCESS, FAILURE, SKIPPED ; `ErrorItem(component, module, message, category, page_no)` avec des catégories (TIMEOUT, INFERENCE_FAILURE…) ; un délai dépassé donne PARTIAL_SUCCESS avec « X/Y pages traitées ». C'est le meilleur modèle de rapport partiel vu.
- **Provenance** : `ProvenanceItem(page_no, bbox, charspan)` par élément, plage relative au texte de l'élément ; les morceaux de `HybridChunker` gardent la liste des éléments (donc leurs pages) et le chemin de titres.
- Limites zip : 256 Mio par membre, 1 Gio en tout, 10 000 membres ; `max_num_pages` et `max_file_size` illimités par défaut.

### 3.8 Unstructured

- **Format** ([`file_utils/filetype.py`](https://github.com/Unstructured-IO/unstructured/blob/1c30326805f7a0d7512967cba5cd74a88c7bea69/unstructured/file_utils/filetype.py)) : signatures binaires d'abord, puis le type déclaré (placé exprès après), puis libmagic, puis l'extension.
- **Tri par document** : `auto` choisit `fast` si au moins une page a du texte, `ocr_only` sinon. Une annexe scannée dans un PDF texte n'est pas OCRisée.
- OCR Tesseract à 350 DPI, pages séquentielles, sans capture d'erreur par page.
- `chunk_by_title` : 500 caractères par défaut ; `combine_text_under_n_chars` absorbe les sections minuscules nées d'éléments pris à tort pour des titres. Au découpage, les coordonnées sont **jetées** et seule la première page est gardée.

### 3.9 Haystack

- Routage par extension (`mimetypes`). Pages jointes par `\f`, ce qui permet de recompter la page de chaque morceau ; chaque morceau garde son offset dans la source (`split_idx_start`).
- **En-têtes et pieds** ([`preprocessors/document_cleaner.py`](https://github.com/deepset-ai/haystack/blob/3632b25325a7943eaea9fe6ba3ca9329fbf1d615/haystack/components/preprocessors/document_cleaner.py), `_find_and_remove_header_footer`) : 300 premiers et derniers caractères de chaque page, n-grammes de 3 à 29 mots **communs à toutes les pages** (hors première et dernière), puis `page.replace(...)`. Trois défauts : une seule page différente empêche la détection, les compteurs « Page 3 of 4 » ne sont pas vus (la docstring le dit), et le `replace` retire aussi le motif au milieu du texte.
- Erreurs : « log et on passe » ; un PDF sans texte donne un document vide avec un avertissement.

### 3.10 LlamaIndex et LlamaParse

- Lecteur choisi par extension ; `PDFReader` (pypdf) produit un document par page avec `page_label`, hérité par chaque morceau.
- Les offsets des morceaux sont **retrouvés après coup** par `parent_doc.text.find(...)` ([`node_parser/interface.py`](https://github.com/run-llama/llama_index/blob/abf5e30743f8c2c46fce69c9a935091e10423fb9/llama-index-core/llama_index/core/node_parser/interface.py)) ; en cas d'échec, ils restent vides sans avertissement. QuizTonic calcule ses offsets pendant le découpage : à garder.
- Cache du pipeline : empreinte SHA-256 du contenu, de **toutes** les métadonnées et de la configuration de la transformation.
- LlamaParse (service fermé) : niveaux `fast` à `agentic_plus`, séparateur de pages paramétrable avec `{pageNumber}`, option pour ignorer le texte en diagonale (filigranes).

### 3.11 olmOCR

- **Rendu** ([`olmocr/data/renderpdf.py`](https://github.com/allenai/olmocr/blob/f7cfe4c22098b154c76b6ec950d1c0a464eecf8d/olmocr/data/renderpdf.py)) : la résolution est calculée pour que le **plus grand côté** fasse 1 288 px, quelle que soit la taille du papier. Le nombre de tokens d'image par page est ainsi borné.
- **Texte d'ancrage** : les premiers prompts injectaient la couche texte du PDF, avec positions, pour limiter l'invention ; le pipeline actuel ne l'utilise plus avec les nouveaux modèles. La couche texte sert encore de repli.
- **Sortie structurée** : un en-tête (langue, rotation valide, correction de rotation, tableau, schéma) ; une rotation fausse déclenche un nouveau rendu tourné.
- **Validation** : réponse rejetée si `finish_reason != "stop"` (coupure, boucle de répétition) ; jusqu'à 8 essais avec une température qui monte de 0,1 à 1,0 pour casser les boucles ; 8 000 tokens au plus par page.
- **Politique d'échec** ([`pipeline.py`](https://github.com/allenai/olmocr/blob/f7cfe4c22098b154c76b6ec950d1c0a464eecf8d/olmocr/pipeline.py), l. 557-566) : une page qui épuise ses essais retombe sur la couche texte et est marquée ; au-delà d'un taux de pages en échec (0,4 %, réglé pour un corpus d'entraînement), tout le document est écarté.
- **Provenance** : `pdf_page_numbers` = liste de `[début, fin, page]` sur le texte concaténé : exactement le modèle `Document.pages` de QuizTonic.

### 3.12 content-core

- Détection par signature sur 512 octets, puis inspection du zip (`META-INF/container.xml` = EPUB) ([`file_detector.py`](https://github.com/lfnovo/content-core/blob/edc1a66fda5f08139ab256a3276a132f80385e70/src/content_core/content/identification/file_detector.py)).
- Son `ARCHITECTURE.md` pose trois règles nettes : un moteur choisi explicitement est honoré ou l'appel échoue (seul `auto` a le droit de se replier) ; « un échec total lève une erreur, on ne dégrade qu'à l'intérieur de la source » ; un contenu vide doit vouloir dire une source vraiment vide, jamais une erreur.

### 3.13 Générateurs de quiz et de cartes

- **universal-examprep-skill** : pypdfium2 puis pypdf ; page de moins de 20 caractères notée vide, avertissement `some_pages_without_text` ; retrait des lignes répétées (`strip_repeated_lines`). `coach/guard.py` encadre le texte du document entre deux lignes dont l'identifiant est une empreinte du texte lui-même, pour qu'il ne puisse pas fabriquer sa propre balise de fin, et repère les formules d'injection après retrait des caractères de largeur nulle. Les citations « (fichier p. N) » ne sont pas vérifiées.
- **anki-card-forge** : marqueur `<!-- p. N (OCR) -->` par page ; `tools/grounding_check.py` compare les mots pleins de la réponse à la source (alerte sous 50 %, erreur sous 25 %), puis à la seule page citée. C'est le seul contrôle de citation trouvé, et il ne vérifie ni citation exacte ni position.
- **quizzer** : questions générées directement depuis l'image de la page (72 DPI), prompt qui interdit toute référence à la source ; un échec de page est un simple `print(err)`.
- **pdfanki** : sortie validée contre un format, nouvelle tentative par section, sortie brute d'une section en échec sauvegardée ; nouvelles tentatives sur 429 et 5xx.

---

## 4. Ce que QuizTonic devrait reprendre (détail des recommandations)

### R1. OCR robuste (F-35, C-24) — pour la session OCR en cours

1. **Aucun texte pour une page en échec.** Jamais de message d'erreur dans `Document.text` (défaut R2R) ; la page va dans le rapport avec sa cause. Une page vide après transcription est « sans texte », pas une erreur (règle content-core).
2. **Rejeter une transcription douteuse** : `finish_reason` différent de la fin normale (coupure par `max_tokens`), sortie vide quand l'audit voyait du texte, ou boucle de répétition (une même ligne répétée plus de N fois). Une seule nouvelle tentative, température légèrement relevée, dans le budget de 25 s (olmOCR en fait 8, trop pour un mode synchrone).
3. **Nouvelles tentatives réseau seulement sur 429, 5xx et délai dépassé**, avec délai exponentiel court (Open WebUI) ; une erreur 4xx n'est pas retentée.
4. **Seuil d'échec du document** : si plus de la moitié des pages à OCRiser échouent *(choix par défaut à mesurer)*, ou si le texte restant passe sous `MIN_CHARS`, répondre par une erreur qui nomme les pages plutôt que livrer un quiz bâti sur quelques pages. olmOCR écarte le document au-delà de 0,4 % de pages en échec, mais son contexte (corpus d'entraînement) n'est pas le nôtre.
5. **Rendu calé sur le plus grand côté en pixels** (olmOCR : 1 288 px ; FORMATS mesurait à 150 DPI, soit environ 1 750 px pour un A4), avec `page.render(scale=cible / max(largeur, hauteur))` de pypdfium2. Le coût et la latence par page ne dépendent plus du format du papier (un A3 à 150 DPI double les pixels). La valeur exacte se fixe sur le benchmark OCR (FORMATS P1-b).
6. **Demander au modèle un petit en-tête structuré** : `has_text`, rotation, langue. Une page de figure ou blanche revient explicitement « sans texte » au lieu d'un texte inventé ; une rotation signalée permet un second rendu tourné (deux modèles sur cinq ratent les pages couchées, FORMATS §5.3).
7. **Encadrer le texte de la page** dans le prompt d'OCR et dans celui de génération par une balise dont l'identifiant dérive de l'empreinte du texte (`guard.py`), pour que le document ne puisse pas fermer sa propre balise. Complète F-30 ; le texte OCRisé est aussi contrôlé par l'attaquant.
8. **À ne pas faire** : traiter les pages une par une, ou faire échouer le document au premier échec (chemin vision de RAGFlow) ; extraire l'image intégrée au lieu de rendre la page (AnythingLLM) ; générer les questions directement depuis l'image (quizzer), ce qui casse la citation littérale.

Le texte d'ancrage (fournir au modèle la couche texte partielle de la page) est une piste à mesurer, pas une recommandation : olmOCR l'a abandonné avec des modèles plus forts.

### R2. Détecteurs de page illisible (F-35, DESIGN §4.2) — pour la session OCR en cours

En plus des signaux de FORMATS §4.1 (`control_ratio`, `replacement_ratio`, `private_use_ratio`, `letter_ratio`), reprendre de RAGFlow :

- **`(cid:N)` dans le texte** : marque des glyphes sans correspondance Unicode (Haystack la mesure aussi). Avec pypdfium2, ce motif apparaît rarement, mais il coûte une expression régulière.
- **Bruit de scan** : au moins 30 caractères, moins de 10 % de chiffres, et aucune suite d'au moins 4 minuscules latines (ou d'au moins 4 lettres non ASCII). Repère une couche OCR invisible de mauvaise qualité, l'un des quatre cas de F-35.
- **Règle inverse** : ne pas remplacer une couche texte dans une écriture que le modèle d'OCR lit mal. Pour un modèle de vision généraliste, c'est rare en français et en anglais ; à garder en tête si la langue `other` est un jour acceptée.
- **Seuils de RAGFlow plus larges que les nôtres** (30 % contre 1 à 2 %) : RAGFlow remplace la page par l'OCR, nous signalons d'abord. Garder nos seuils bas pour l'avertissement et un seuil plus haut pour envoyer en vision ; à calibrer sur le corpus N-1 avec `make corpus-check`.

### R3. En-têtes et pieds de page répétés (DESIGN §4.3, FORMATS P1-g)

Recette tirée de RAGFlow, en évitant les défauts de Haystack :

1. Ne regarder que les 2 à 3 premières et dernières lignes de chaque page (la structure des lignes de C-32 les donne), pas 300 caractères.
2. Normaliser les chiffres en un joker (`#`) pour que « Page 3 sur 12 » et « Page 4 sur 12 » se confondent ; reconnaître aussi une suite de numéros qui augmente de 1.
3. Exiger la présence sur une part des pages (RAGFlow : 40 % des pages paires **ou** impaires, ou 3 pages consécutives), pas sur toutes ; seulement à partir de 3 pages.
4. Retirer **la ligne trouvée à cette position**, jamais toutes les occurrences du motif dans la page.
5. Retirer avant de construire `Document.text`, pour que les offsets et les citations restent exacts ; compter les lignes retirées dans les stats.
6. Mesurer sur les 24 PDF du benchmark avant de livrer (`make bench-check`), comme pour C-32.

### R4. Statut par page dans le rapport (F-17)

Aujourd'hui, le rapport porte `skipped_pages`, `damaged_pages`, et F-35 ajoutera les pages OCRisées et en échec. Docling montre un modèle plus simple pour l'intégrateur : une liste `pages` avec, par page, `number`, `origin` (`text_layer`, `ocr`), `status` (`kept`, `skipped`, `ocr_failed`, `ocr_timeout`, `no_text`) et `cause`, plus un indicateur de livraison partielle quand des pages manquent. Changement additif possible (garder les listes actuelles un temps). À décider après F-35, pour ne pas toucher au contrat pendant le chantier OCR.

### R5. Cache des mesures pour l'OCR (C-30)

LlamaIndex et RAGFlow mettent dans la clé du cache tout ce qui change le résultat : contenu, modèle, réglages. Pour l'OCR, cela veut dire les octets de l'image rendue (ou leur empreinte), le modèle, la version du prompt et l'échelle de rendu. Vérifier que la clé du cache C-30 couvre bien la partie image des messages multimodaux ; sinon, deux pages différentes pourraient partager une réponse, ou chaque run repayer l'OCR. L'API reste sans cache (D2) ; F-34 reste en P2.

### R6. Sections minuscules (F-39, Q-8)

Quand des titres viendront du DOCX (F-39) ou d'une détection dans les PDF (Q-8), fusionner une section de moins de 200 caractères *(choix par défaut)* avec la suivante, comme `combine_text_under_n_chars` d'Unstructured. La règle « un passage ne franchit jamais une section » reste vraie pour les vraies sections.

### Ce qui confirme des choix existants

- **Détection par signature** (C-22) : seuls Docling, Unstructured et content-core regardent le contenu ; les sept autres se fient à l'extension. Unstructured place exprès le type déclaré *après* les signatures.
- **Tri par page** (F-2, F-35) : les échecs d'AnythingLLM et d'Unstructured (décision par document) confirment le choix.
- **Offsets absolus calculés pendant le découpage** (DESIGN §4.4) : plus solides que les offsets relatifs à la page (Open WebUI), retrouvés après coup (LlamaIndex) ou perdus (AnythingLLM, Unstructured).
- **Pas de modèle de mise en page local** : Docling OCRise par région parce qu'un OCR local coûte peu par région ; un modèle de vision coûte le même prix par page, donc la page entière reste la bonne unité (D13).
- **Sécurité** : FORMATS §6.5 couvre déjà les bombes de zip, le XML, les macros et la SSRF. Trois ajouts pour F-6 et F-39 : refuser les corps HTTP compressés ou compter les octets décompressés (Open WebUI) ; refuser `\`, tabulation, CR et LF dans une URL avant de la parser ; plafond zip relatif à la taille du fichier, `min(max(10 Mo, 100 × taille), 100 Mo)`.

## 5. Licences

Rien n'est à copier tel quel : les recommandations reprennent des idées et des seuils, réécrits en Python dans QuizTonic. Si un extrait de code devait être repris un jour, seuls les projets MIT ou Apache-2.0 le permettent (RAGFlow, Kotaemon, AnythingLLM, R2R, Docling, Unstructured, Haystack, LlamaIndex, olmOCR, content-core et les générateurs de quiz), avec la mention de licence. Open WebUI (licence maison) et Dify (Apache modifiée) : idées seulement. À éviter comme dépendances : PyMuPDF et pymupdf4llm (AGPL), poppler et pdf2image (GPL), utilisés par anki-card-forge, quizzer, R2R et olmOCR ; pypdfium2 couvre déjà le rendu.

## 6. Limites de l'étude

- Lecture de code, aucune exécution : les comportements décrits sont ceux du code au commit lu, pas mesurés.
- RAGFlow a été lu dans sa version Go actuelle ; les seuils ont été portés depuis l'ancien Python, d'après les commentaires du code.
- Le domaine des générateurs de quiz a été balayé par recherche GitHub ; un projet bien fait mais mal référencé a pu échapper.
- Les seuils cités viennent d'autres contextes (OCR local, corpus d'entraînement) : chacun est à recalibrer sur le corpus N-1 et le benchmark avant adoption.
