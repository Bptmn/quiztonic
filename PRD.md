# QuizTonic — Product Requirements Document

| | |
|---|---|
| **Version** | 0.30 (voir l'historique en fin de document) |
| **Date** | 2026-12-07 |
| **Auteur** | Baptiste Veyrard |
| **Statut** | Document vivant : il évolue au fil du développement |
| **Portée** | MVP, puis v1 par itérations (4 à 6 semaines à temps partiel au total) |

> Ce document dit **quoi** et **pourquoi**. L'architecture détaillée et la structure du code (le **comment**) sont dans [DESIGN.md](DESIGN.md).
>
> **Document vivant.** Le PRD sera révisé quand le développement ou les mesures apporteront de nouvelles informations. Chaque révision incrémente la version et ajoute une entrée datée et motivée dans l'historique (§15). Les identifiants d'exigences (F-x, N-x, D-x, Q-x) sont stables : un identifiant supprimé n'est jamais réutilisé.
>
> Les éléments marqués *(choix par défaut)* sont des propositions de l'auteur du document, que le développement peut ajuster sans repasser par une décision explicite.

---

## 1. Résumé

QuizTonic est une API REST qui transforme un contenu (texte, PDF, puis PDF scannés, images et pages web) en **QCM vérifiés, à réponse unique ou multiple**, et ensuite en flashcards. Chaque question cite le ou les passages sources et a passé une boucle de vérification automatique (fidélité, clé de réponse exacte, distracteurs plausibles, difficulté) avant d'être livrée.

QuizTonic est d'abord le **projet de référence public** de son auteur. Il doit montrer, chiffres à l'appui, ce qu'est un système RAG en production : qualité mesurée, fiabilité, coût maîtrisé, observabilité. Il est construit comme un vrai produit pour un vrai persona, des développeurs EdTech/LMS, mais il ne vise pas de revenus en v1.

**Démarche : MVP d'abord, puis amélioration par itérations.** Le MVP livre le cœur de bout en bout (génération couvrante, citations, vérification, coût, traces). Les itérations suivantes mesurent la qualité, choisissent les modèles par benchmark, élargissent les formats d'entrée et durcissent le service avant publication.

---

## 2. Problème

### 2.1 Pour les intégrateurs EdTech/LMS

Produire des quiz de qualité à partir de supports de cours coûte cher en temps humain. Les générateurs LLM existants posent trois problèmes récurrents :

1. **Hallucinations et ambiguïtés.** Questions non fondées sur le document, bonnes réponses mal définies, distracteurs absurdes ou trivialement faux. Pour un usage pédagogique, une seule question fausse suffit à ruiner la confiance.
2. **Couverture biaisée.** Une approche RAG classique (recherche par similarité, top-k) concentre les questions sur quelques passages proches d'une requête et laisse des pans entiers du document de côté. Un quiz doit au contraire couvrir le contenu.
3. **Opacité.** Pas de source citée, pas d'indication de coût, pas de signal de qualité. L'intégrateur ne peut ni vérifier ni justifier ce qu'il publie.

### 2.2 Pour l'auteur (objectif vitrine)

Les démos RAG sont nombreuses et peu de projets publics montrent une **qualité mesurée et rejouable**, un **coût par unité de travail suivi**, un **choix de modèles fondé sur des benchmarks** et des **décisions argumentées**. QuizTonic doit combler cet écart et servir de preuve concrète face à des clients et des recruteurs.

---

## 3. Objectifs

| # | Objectif | Mesure |
|---|---|---|
| O1 | Livrer des QCM **fiables** : fondés sur la source, clé de réponse exacte, distracteurs plausibles | Taux de fidélité et de clé exacte ≥ 95 % (§10) |
| O2 | **Couvrir** l'ensemble du document (ou de la zone ciblée), pas seulement quelques passages | Couverture@N ≥ 80 %, avec un gain mesuré face à une référence top-k naïve |
| O3 | Rendre chaque question **traçable** jusqu'à sa source | 100 % des questions livrées ont au moins une citation localisée et valide |
| O4 | **Maîtriser le coût** et le rendre visible | Coût réel par quiz renvoyé dans chaque réponse ; configuration par défaut au meilleur rapport prix/qualité mesuré par le benchmark (§10.3, F-38) |
| O5 | **Choisir les modèles sur des mesures** et non par défaut | Benchmark publié : frontière coût/qualité par tâche, configuration par défaut justifiée |
| O6 | Rendre chaque génération **observable** | 100 % des générations tracées, trace retrouvable depuis l'identifiant renvoyé |
| O7 | Rendre la qualité **rejouable** | Évaluation complète relançable en une commande ; résultats versionnés |
| O8 | Être **crédible comme projet de production** | CI verte, Docker, aucun secret commité, README centré sur les décisions et les métriques |

---

## 4. Non-objectifs et anti-objectifs

### 4.1 Non-objectifs de la v1

- **Monétisation** : pas de facturation, d'inscription en libre-service ni de CGU.
- **Persistance des contenus** : aucun document, passage, embedding ni quiz n'est stocké par QuizTonic entre deux requêtes. Pas de vector store persistant (décision D2).
- **Exécution asynchrone** : pas de jobs, de webhooks ni de polling. L'API est synchrone (Q-14 pour après la v1).
- **Streaming** des résultats (SSE) côté API.
- **Interface utilisateur** : pas d'UI en v1. Le cœur doit en revanche être facile à brancher sur une future UI (exigence F-12).
- **Types de questions** autres que le QCM à réponse unique ou multiple : ni vrai/faux, ni réponse courte, ni appariement.
- **Extraction fine des tableaux complexes, formules et schémas** : leur texte est extrait au mieux, sans garantie de structure. Les PDF scannés et les images de texte, eux, **sont** dans la v1 (F-35, F-36).
- **Langues** autres que le français et l'anglais (non garanties, non évaluées).
- **Vidéo YouTube par URL, audio, vidéo et tableurs** (XLSX, CSV) : l'accès à YouTube passe par une API non officielle, bloquée depuis les IP de cloud et contraire à ses conditions d'utilisation ; l'audio et la vidéo ne tiennent pas dans le mode synchrone ; un tableur se prête mal à un QCM. Un fichier de sous-titres couvre le besoin vidéo (F-41, P2).
- **Serveur MCP** : prévu après la v1.
- **Multi-tenant avancé** : pas de comptes, d'organisations, ni de budget en dollars par clé client.
- **Appel direct aux API des fournisseurs de modèles** : tout passe par OpenRouter (décision D12).

### 4.2 Anti-objectifs (échec même si « ça marche »)

- Livrer une question **non vérifiée**, ou dont la citation ne soutient pas la réponse.
- Publier des métriques **non reproductibles** ou mesurées par le même modèle que celui qui vérifie (évaluation circulaire).
- Choisir les modèles **sans mesure** de leur rapport qualité/coût.
- Un projet qui se lit comme une **liste de technologies** au lieu d'une suite de décisions argumentées.
- Une instance publique dont la **facture peut dériver** sans plafond.
- Un effet « démo » : chemin heureux seul, sans gestion d'erreurs, sans limites, sans tests.

---

## 5. Utilisateurs

| Persona | Rôle | Ce qui compte pour lui |
|---|---|---|
| **Intégrateur** (principal) | Développeur d'une plateforme de formation, d'un LMS ou d'une app d'apprentissage, qui appelle l'API depuis son backend | Contrat d'API stable et documenté, erreurs explicites, qualité fiable, latence prévisible, coût connu, sources citées pour l'affichage |
| **Opérateur** | L'auteur, qui déploie l'instance publique, choisit les modèles par benchmark et lance les évaluations | Traces consultables, coût par quiz, évaluation et benchmark rejouables, configuration sans redéploiement de code |
| **Évaluateur technique** | Recruteur ou client qui lit le repo et le lance en local | README clair (décisions, compromis, métriques), lancement local en quelques commandes, preuves vérifiables |
| **Agent IA** (après la v1) | Agent qui utilise QuizTonic comme outil via MCP | Outils bien décrits, sorties structurées |

---

## 6. User stories

Priorités : **P0** = MVP ; **P1** = v1, livrée par les itérations qui suivent le MVP ; **P2** = après la v1.

### Intégrateur
- **US-1 (P0).** En tant qu'intégrateur, j'envoie un PDF ou un texte et je reçois, dans la même réponse HTTP, N QCM vérifiés avec leurs citations, pour les importer dans mon LMS.
- **US-2 (P0).** En tant qu'intégrateur, je fixe le nombre de questions, la répartition des difficultés et la part de questions à réponses multiples, pour adapter le quiz à mon public.
- **US-3 (P0).** En tant qu'intégrateur, je restreins la génération à une plage de pages ou à des sections, pour produire un quiz par chapitre.
- **US-4 (P0).** En tant qu'intégrateur, je reçois pour chaque question la localisation précise de la source (page, position dans le texte, extrait), pour afficher et surligner le passage dans mon interface.
- **US-5 (P0).** En tant qu'intégrateur, je reçois un rapport de génération (questions demandées, livrées, remplacées et pourquoi, coût, latence), pour savoir ce que je publie et ce que ça coûte.
- **US-6 (P0).** En tant qu'intégrateur, je reçois des erreurs stables et explicites (document trop long, PDF sans texte, quota dépassé…), pour les gérer dans mon code et les afficher à mes utilisateurs.
- **US-7 (P0).** En tant qu'intégrateur, j'envoie un document en français ou en anglais et je reçois un quiz dans la même langue, ou dans la langue que j'impose.
- **US-8 (P1).** En tant qu'intégrateur, je donne l'URL d'une page web au lieu d'un fichier.
- **US-9 (P1).** En tant qu'intégrateur, je génère un jeu de flashcards vérifiées et sourcées à partir du même contenu.
- **US-18 (P1).** En tant qu'intégrateur, j'envoie un PDF scanné ou une image de texte (photo de cours, capture) et j'obtiens un quiz comme pour un PDF natif.

### Opérateur
- **US-10 (P0).** En tant qu'opérateur, je retrouve la trace complète d'une génération (chaque étape, chaque appel de modèle, coûts, rejets) à partir de l'identifiant renvoyé à l'intégrateur.
- **US-11 (P0).** En tant qu'opérateur, je change le modèle affecté à une tâche par configuration (identifiant de modèle OpenRouter), sans changer de code.
- **US-12 (P1).** En tant qu'opérateur, je relance l'évaluation complète en une commande et je compare le résultat au précédent.
- **US-13 (P0).** En tant qu'opérateur, je déploie avec Docker sans qu'aucun secret ne soit présent dans le repo, et je règle clés, quotas et modèles par variables d'environnement.
- **US-14 (P1).** En tant qu'opérateur, je reste servi quand un modèle ou un fournisseur tombe, grâce à une bascule automatique vers un modèle de repli.
- **US-19 (P1).** En tant qu'opérateur, je lance un benchmark de plusieurs modèles candidats par tâche et j'obtiens leur frontière coût/qualité, pour choisir la configuration par défaut sur des mesures.

### Évaluateur technique
- **US-15 (P1).** En tant qu'évaluateur, je comprends en 5 minutes de lecture du README les décisions clés, leurs compromis et les métriques obtenues.
- **US-16 (P0).** En tant qu'évaluateur, je lance QuizTonic en local en 3 commandes au plus, avec ma propre clé OpenRouter.

### Agent IA (après la v1)
- **US-17 (P2).** En tant qu'agent IA, j'appelle QuizTonic comme outil MCP pour générer un quiz à partir d'un contenu.

---

## 7. Exigences fonctionnelles

**P0** = MVP ; **P1** = v1 ; **P2** = après la v1.

### 7.1 Ingestion

| ID | Prio | Exigence | Critères d'acceptation |
|---|---|---|---|
| F-1 | P0 | **Accepter du texte brut et du Markdown** dans le corps de la requête. | Les titres Markdown sont reconnus comme sections. Un texte vide renvoie une erreur 422. |
| F-2 | P0 | **Accepter un PDF** (upload de fichier) qui contient une couche texte. | L'extraction conserve le numéro de page de chaque passage. Un PDF chiffré ou corrompu renvoie une 422 explicite. **Au MVP**, une page courte sur laquelle rien n'est dessiné (titre de slide ou de section) est gardée. Une page vide, ou dont le contenu est hors de la couche texte (texte dessiné en formes vectorielles, image, figure), est ignorée : le rapport donne son numéro (`skipped_pages`) avec un avertissement. Quand ces pages ne laissent aucun texte, ou trop peu, la réponse est une 422 dédiée (`pdf_no_text_layer`) qui nomme les pages, leur cause probable et ce qu'il faut envoyer à la place. Une couche texte abîmée (glyphes sans valeur Unicode, accents perdus) est signalée par un avertissement et les numéros de page (`damaged_pages`). Depuis F-35 (PRD 0.20), ces pages passent par l'OCR : la 422 ne vient plus que si l'OCR est désactivé, ne trouve rien à lire ou échoue, et son message le dit. |
| F-3 | P0 | **Découper le document en passages localisés.** | Chaque passage porte un identifiant, sa localisation (page d'un PDF ou d'une image, numéro de slide d'une présentation ; dès F-41, horodatage d'un sous-titre et chapitre d'un livre dans les citations), les positions de début et de fin dans le texte extrait, la section parente quand elle existe et l'origine du texte (`text_layer` ou `ocr`). Toute citation renvoyée se résout vers un passage existant. |
| F-4 | P0 | **Plafonner la taille des entrées** pour que le mode synchrone tienne. | Au-delà de 100 pages, d'environ 250 000 caractères *(choix par défaut)* ou de 20 Mo *(choix par défaut)*, réponse 413 avec la limite dans le message. Les limites sont configurables. Une limite dédiée au nombre de pages à OCRiser s'applique (F-35) : 30 *(choix par défaut)*, au-delà 413 avant tout appel de modèle. |
| F-5 | P0 | **Détecter la langue** du document (FR ou EN). | Le quiz est produit dans la langue détectée, sauf si le paramètre `language` est fourni. Une langue hors FR/EN est acceptée, avec un avertissement dans le rapport (non garantie). |
| F-6 | P1 | **Accepter une URL web** et en extraire le contenu principal. | Protection SSRF : IP privées, locales et de métadonnées refusées, y compris après redirection. Taille, durée et nombre de redirections limités. Types de contenu non HTML refusés. Le contenu extrait exclut la navigation et le pied de page. L'URL source est conservée dans les citations. Le même extracteur convertit le HTML collé dans le champ texte (texte qui commence par `<!DOCTYPE` ou `<html`, ou trop riche en balises), avec l'avertissement `html_converted`. Plafonds *(choix par défaut)* : 5 Mo lus, 10 s en tout, 3 redirections, ports 80 et 443, jamais de retour de `https` vers `http`. Une adresse qui mène à un PDF reçoit une 415 qui invite à l'envoyer en upload. Une page construite par JavaScript dans le navigateur n'est pas lue en v1 : 422 dont le message dit quoi envoyer à la place. Avant l'ouverture publique, un pare-feu de sortie s'ajoute aux contrôles du code (Phase 4). **Livrée** le 2026-12-04 (DESIGN 0.35). |
| F-35 | P1 | **OCR des pages PDF sans couche texte exploitable** (PDF scannés, mixtes ou mal exportés). Les pages sans texte exploitable sont détectées, rendues en image et transcrites par un **modèle de vision via OpenRouter** (décision D13). Les pages qui ont une bonne couche texte ne passent pas par l'OCR. | Détection page par page de quatre cas : pas de couche texte, texte dessiné en formes vectorielles, couche texte abîmée (caractères de contrôle, de remplacement ou de la zone privée), couche OCR invisible de mauvaise qualité (seuils *(choix par défaut)*, DESIGN §4.2). Pages OCRisées traitées en parallèle, avec un budget de temps propre à l'intérieur de l'échéance F-16 ; une page dont l'OCR échoue ou dépasse ce budget est signalée dans le rapport sans faire échouer la requête, tant que l'OCR n'a pas perdu plus de la moitié des pages qui portent du texte *(choix par défaut)* : au-delà, la requête échoue (422) en nommant les pages, plutôt que de livrer un quiz sur une petite partie du document. Une transcription coupée, vide alors que la page portait du texte, ou qui boucle, est rejetée et retentée une fois. Passages issus de l'OCR marqués `ocr` dans les citations. Coût OCR compté dans le coût du quiz et détaillé dans le rapport. Plafond de pages OCRisées par requête *(choix par défaut : 30)*, au-delà 413. Taux d'erreur caractère (CER) mesuré sur un jeu de pages annotées (§10), pages couchées comprises. Mesuré le 2026-12-04 avec le modèle par défaut (`evals/results/OCR.md`) : 0,6 % d'erreurs de caractères sur le texte courant des pages imprimées annotées, environ 0,0014 $ par page sur des pages de livres et de cours (0,0005 $ estimé avant sur des pages synthétiques peu denses), 2 à 3 s par page et environ 12 s pour 30 pages. |
| F-36 | P1 | **Accepter des images de texte** (PNG, JPEG, WebP) : photo de cours, capture d'écran, page scannée isolée. | Même chaîne OCR que F-35, une image valant une page, comptée dans le plafond de pages à OCRiser. Format lu dans le contenu, jamais dans le nom. Plafonds *(choix par défaut)* : 20 Mo comme un PDF, 50 millions de pixels (413). Une photo de téléphone enregistrée couchée est remise droite (orientation EXIF). Image sans texte lisible, ou OCR désactivé : 422 dédiée (`no_text_detected`) ; image abîmée ou tronquée : 422 `document_unreadable`. Une photo HEIC ou AVIF (iPhone) reçoit une 415 qui demande de l'envoyer en JPEG ; une image GIF, TIFF ou BMP, une 415 qui demande un PNG ou un JPEG. **Livrée** le 2026-12-04 (DESIGN 0.34). |
| F-39 | P1 | **Accepter un document Word ou une présentation** (DOCX, PPTX) en upload. | Sections tirées des titres (nom de style ou niveau de plan, quelle que soit la langue de Word). Numéro de slide comme localisation des passages et des citations. Une slide compte comme une page : 100 slides au plus (413 `too_many_pages`). Une slide sans texte qui montre des images est lue par l'OCR de F-35 et compte dans le plafond de pages à OCRiser ; une slide sans rien de lisible est ignorée et signalée dans le rapport ; aucune slide lisible : 422 `no_text_detected`. Tableaux rendus en Markdown ; zones de texte, notes de bas de page et notes du présentateur incluses ; texte masqué, révisions supprimées et table des matières laissés de côté. Fichiers à macros (`.docm`, `.pptm`), modèles et diaporamas (`.dotx`, `.potx`, `.ppsx`) refusés en 415 avec le format à utiliser. Contrôles d'archive et de XML de N-14 ; un fichier abîmé ou refusé pour sécurité reçoit une 422 `document_unreadable`. |
| F-40 | P1 | **Accepter un fichier Markdown ou texte** (`.md`, `.txt`) en upload. | Format détecté par le contenu. Les signatures connues passent d'abord (RTF, XML et SVG, HTML, WebVTT, SRT) : 415 qui liste les formats acceptés, ou l'adaptateur du format quand il existe. Ensuite seulement, repli sur le texte (UTF-8 ou UTF-16 avec BOM, sans octet nul), pour les seules extensions `.txt`, `.md` et `.markdown` ; l'extension distingue Markdown et texte brut. Même traitement que F-1. Un fichier texte vide reçoit la 422 `document_too_short` du texte trop court. Tout autre format reçoit une 415 qui liste les formats acceptés. **Livrée** le 2026-12-04 (DESIGN 0.31). |
| F-41 | P2 | **Accepter des sous-titres, des livres et des documents OpenDocument** (SRT, VTT, EPUB, ODT, ODP). | Horodatage comme localisation pour les sous-titres (champ `timestamp` des citations : début de la réplique qui porte la citation), chapitre pour un EPUB (champ `chapter` : le titre le plus proche au-dessus de la citation). Sous-titres reconnus par leur contenu, quel que soit le nom du fichier, en UTF-8 ou UTF-16 avec BOM : numéros, minutages, balises de style et blocs `NOTE`, `STYLE` et `REGION` retirés, répétitions des sous-titres défilants écrites une fois, répliques regroupées en paragraphes, nom de l'orateur écrit en tête de paragraphe. EPUB lu dans l'ordre de lecture du livre, chapitres en sections ; table des matières, documents annexes et ressources extérieures laissés de côté ; livre sous DRM refusé en 422 `document_unreadable` avec un message clair. ODT lu comme un DOCX (titres, listes, tableaux, notes) ; ODP lu comme un PPTX, une diapositive par page, 100 au plus ; une diapositive qui ne montre qu'une image est ignorée et signalée, sans OCR *(choix par défaut : l'exporter en PDF pour la faire lire)*. Fichiers à macros, protégés par mot de passe (422), modèles (`.ott`, `.otp`), documents maîtres et tableurs OpenDocument refusés avec le format à utiliser. Mêmes contrôles d'archive que F-39, plus : aucune déclaration d'entité XML acceptée dans l'archive, ordre de lecture plafonné au nombre d'entrées, texte d'un fichier borné pendant la lecture. **Livrée** le 2026-12-04 (DESIGN 0.39). |

### 7.2 Génération de QCM

| ID | Prio | Exigence | Critères d'acceptation |
|---|---|---|---|
| F-7 | P0 | **Générer N QCM** (1 ≤ N ≤ 20), chacun avec un type (`single` ou `multiple`), un énoncé, 4 options *(choix par défaut)*, la liste des index des bonnes réponses, une explication et un niveau de difficulté. | La réponse respecte le schéma publié (validé par les tests de contrat). Le schéma est identique pour les deux types : la clé est toujours une liste (`correct_indices`), de longueur 1 pour `single`. N hors bornes renvoie une 422. La position de la bonne réponse ne dépend pas du modèle : les options sont mélangées de façon reproductible à partir du seed (v0.9), et les évaluations mesurent la part de bonnes réponses en première position et en option la plus longue. |
| F-37 | P0 | **Questions à réponses multiples.** L'intégrateur fixe la part de questions `multiple` (nombre ou proportion, défaut : 0 *(choix par défaut)*). | Une question `multiple` a au moins 2 bonnes réponses et au moins 1 mauvaise *(choix par défaut)*, sinon ce serait un QCM simple déguisé ou une question sans distracteur. Une mention normalisée, ajoutée automatiquement à l'énoncé dans la langue du quiz, signale que plusieurs réponses sont attendues, sans en donner le nombre *(choix par défaut)*. La répartition demandée est respectée, à une question près, sauf livraison partielle signalée. *Précision (v0.4) :* une question `multiple` de niveau facile reste du rappel facile même si elle demande un fait explicite par bonne réponse (au moins deux faits au total). |
| F-8 | P0 | **Générer selon un plan de couverture** de tout le document ou de la zone ciblée, et non par recherche de similarité. | La Couverture@N (§10) est mesurée dès le MVP. Cible ≥ 80 % sur le jeu d'évaluation complet, nettement au-dessus de la référence top-k naïve (mesure en itération 1). Deux questions d'un même quiz ne portent pas sur le même fait (déduplication vérifiée). |
| F-9 | P0 | **Citer les sources** : chaque question référence le ou les passages qui la fondent, avec un extrait littéral. | 100 % des questions livrées ont au moins une citation. Chaque extrait cité apparaît tel quel dans le texte extrait (vérification automatique, pas par LLM). Pour une question `multiple`, chaque bonne réponse est couverte par au moins une citation. |
| F-10 | P0 | **Respecter la répartition des difficultés** demandée (`easy`, `medium`, `hard`), sous forme de nombres ou de proportions. | Le quiz livré respecte la répartition, à une question près par niveau, sauf livraison partielle signalée, ou zone ciblée sans deux passages distincts : les questions difficiles y deviennent moyennes, avec l'avertissement `hard_as_medium` (v0.28). Définitions *(choix par défaut, v0.28)*, par ce que l'élève doit faire (taxonomie de Bloom révisée, niveaux 1 à 3 de Webb) : **facile** = reconnaissance d'un fait énoncé dans une phrase d'un passage (deux phrases qui se suivent au plus), la bonne réponse peut reprendre ses mots ; **moyen** = compréhension ou application d'un passage : le fait dit autrement, une relation (cause, conséquence, but, comparaison, ordre), un exemple nouveau ou l'application d'une règle, ou le lien entre plusieurs phrases du passage ; **difficile** = combinaison d'au moins deux faits de deux passages distincts, chacun nécessaire : chaîne de faits, conclusion qu'aucune phrase n'énonce, ou distinction fine entre notions proches. La difficulté ne vient jamais d'une formulation piège, d'une clé ambiguë ou d'un détail obscur. Détail et marques vérifiables : DESIGN §8.1, `docs/research/DIFFICULTY_LEVELS.md`. |
| F-11 | P0 | **Cibler une zone** (paramètre `focus`) : plage de pages pour un PDF, titres de sections pour du texte ou du Markdown. | Toutes les citations tombent dans la zone ciblée. Une zone vide ou inexistante renvoie une 422. La couverture se mesure sur la zone ciblée. Le ciblage par sections dans un PDF suit Q-8. |

### 7.3 Boucle de vérification

| ID | Prio | Exigence | Critères d'acceptation |
|---|---|---|---|
| F-13 | P0 | **Vérifier chaque question candidate** contre sa source avant de la livrer, selon les critères suivants : (a) **fidélité** : chaque bonne réponse est soutenue par les passages cités ; (b) **clé exacte** : la vérité de **chaque option** est contrôlée contre le document **entier**, et pas seulement contre le passage cité. Pour `single`, exactement une option est vraie ; pour `multiple`, l'ensemble des options vraies est exactement l'ensemble déclaré. Une option que le vérifieur ne peut pas trancher ne rejette pas la question à elle seule : un second modèle, d'une autre famille que le générateur et le vérifieur et qui ne connaît pas la clé, juge alors si une option hors de la clé est défendable ; la question est rejetée s'il en trouve une, ou s'il ne répond pas (v0.17) ; (c) **distracteurs plausibles** : même nature que les bonnes réponses, ni absurdes ni trivialement faux ; (d) **difficulté** conforme au niveau visé ; (e) **autonomie** : l'énoncé est compréhensible sans le document *(choix par défaut)* ; (f) **langue et format** conformes (la mention de réponses multiples est ajoutée à l'assemblage, F-37), avec un énoncé qui demande ce qui est vrai, jamais l'option fausse ou l'exception (« laquelle n'est pas… », v0.17). | Chaque verdict est structuré (critère, réussite ou échec, justification, et pour (b) le verdict option par option, ainsi que le verdict du contrôle à l'aveugle quand il a lieu) et visible dans la trace. Aucune question livrée n'a un critère en échec. |
| F-14 | P0 | **Régénérer une question qui échoue**, en transmettant le motif de l'échec, dans la limite d'un nombre de tentatives par question (défaut : 2 *(choix par défaut)*). | Une question régénérée est vérifiée à nouveau selon F-13. Le nombre de régénérations apparaît dans le rapport et dans la trace. |
| F-15 | P0 | **Remplacer une question** qui échoue encore après ses tentatives par une nouvelle question, tirée sur la zone la moins couverte du document. | Le remplacement respecte la difficulté et le type visés. La couverture ne se dégrade pas à cause du remplacement (mesurée en évaluation). |
| F-16 | P0 | **Borner l'effort total** : budget global de tentatives par quiz (défaut : 2 × N *(choix par défaut)*) et échéance serveur (défaut : 120 s, configurable). | Budget ou échéance atteint : réponse 200 avec les questions déjà validées, `delivered < requested` et le motif dans le rapport (`partial_reason` : `budget_exhausted`, `deadline_exceeded` ou `credit_limit_reached`). Zéro question validée : erreur explicite (Q-5). La limite de crédit n'est pas rejouable : dès qu'elle est atteinte, la génération s'arrête pour toute la requête. Jamais de timeout silencieux. |
| F-17 | P0 | **Rapport de génération** joint à chaque réponse. | Il contient : questions demandées et livrées (par type et par difficulté) ; nombre de rejets par critère ; rejets à la première vérification (`first_pass_rejections`) ; régénérations ; remplacements ; couverture de la zone ; coût total et par tâche, en dollars et en tokens ; latence ; modèles utilisés par tâche (génération, vérification, embeddings : `models.embeddings`) ; pages OCRisées et pages dont l'OCR a échoué, avec leurs numéros (dès F-35) ; identifiant de trace ; avertissements (langue, pages ignorées, couche texte abîmée, livraison partielle) ; numéros des pages PDF ignorées et des pages à la couche texte abîmée. |

### 7.4 API et intégration

| ID | Prio | Exigence | Critères d'acceptation |
|---|---|---|---|
| F-12 | P0 | **Un cœur indépendant du transport, prêt pour une UI.** La logique de génération est utilisable comme bibliothèque Python. L'API REST (et plus tard le serveur MCP) n'en est qu'un adaptateur. | La génération se teste et s'appelle sans HTTP. Le contrat OpenAPI est versionné (`/v1`). Les CORS sont configurables. Les citations sont assez précises pour un surlignage (F-3, F-9). |
| F-18 | P0 | **API REST synchrone** : un appel génère et renvoie le quiz complet en JSON. | L'endpoint de génération accepte un fichier ou du texte, plus les paramètres (N, difficultés, types, focus, langue). La documentation OpenAPI et Swagger est générée et à jour (vérifié en CI). |
| F-19 | P0 | **Erreurs normalisées** au format Problem Details (RFC 9457), avec un code machine stable. | Codes couverts au minimum : 400, 401, 413, 415, 422, 429 (avec `Retry-After`), 502 ou 503 (OpenRouter ou modèles indisponibles). Chaque code machine est documenté et testé. |
| F-20 | P0 | **Endpoints d'exploitation** : `health` (vivacité) et `ready` (configuration valide et OpenRouter joignable). | Utilisés par le healthcheck Docker. Ni l'un ni l'autre ne consomme de tokens LLM. |
| F-21 | P0 | **Corrélation** : chaque réponse expose un `request_id` et un `trace_id`. | Les deux apparaissent dans les en-têtes, le rapport, les logs et la trace. |

### 7.5 Authentification et limites

| ID | Prio | Exigence | Critères d'acceptation |
|---|---|---|---|
| F-22 | P0 | **Authentification par clé API**, avec des clés statiques fournies par variable d'environnement. | Une requête sans clé ou avec une clé invalide reçoit une 401. La comparaison est faite en temps constant. Les clés n'apparaissent jamais dans les logs ni les traces : on n'y trouve qu'un identifiant non réversible. |
| F-23 | P1 | **Limitation de débit** par clé (requêtes par minute) et **limite de générations simultanées** par clé et globale *(choix par défaut : 10 req/min, 2 simultanées par clé, 4 au total)*. Indispensable avant l'ouverture de l'instance publique. | Au-delà, réponse 429 avec `Retry-After`. Les limites sont configurables. Le stockage des compteurs est en mémoire, mono-instance : la limitation est documentée. |

### 7.6 Modèles (via OpenRouter), coûts et benchmark

| ID | Prio | Exigence | Critères d'acceptation |
|---|---|---|---|
| F-24 | P0 | **OpenRouter comme passerelle unique** vers les modèles : une seule clé, accès aux modèles de nombreux fournisseurs (Anthropic, OpenAI, Mistral, Google, modèles open-weight…). Intégration LangChain par le paquet dédié `langchain-openrouter` (`ChatOpenRouter`). Embeddings via l'API d'embeddings d'OpenRouter. | Chaque tâche peut être affectée à n'importe quel modèle compatible du catalogue OpenRouter, par son identifiant (`fournisseur/modèle`), par configuration et sans changement de code. Le service démarre avec une seule clé fournisseur : `OPENROUTER_API_KEY`. |
| F-25 | P0 | **Routage par tâche.** Tâches : génération, vérification, embeddings, puis OCR (F-35) et juge d'évaluation (hors production). Le plan de couverture est déterministe et n'utilise pas de modèle (DESIGN C-5). | La configuration est validée au démarrage : les modèles existent et ont les capacités requises (sortie structurée, vision pour l'OCR). Le **vérifieur doit appartenir à une autre famille de modèles que le générateur** (préfixe fournisseur de l'identifiant différent), sinon le démarrage échoue, sauf dérogation explicite signalée. |
| F-26 | P0 | **Suivi du coût réel par quiz.** Le coût de chaque appel est celui qu'OpenRouter renvoie dans la réponse (champ `usage.cost`), agrégé par tâche. Aucune table de prix n'est maintenue côté QuizTonic. | Coût total et par tâche dans le rapport (F-17) et dans les métadonnées de la trace. Écart ≤ 1 % avec les statistiques de génération d'OpenRouter pour les mêmes requêtes (vérifié sur le jeu d'évaluation). Un appel sans coût renvoyé, ou coupé par un délai, est signalé (coût incomplet, avertissement `cost_incomplete`), jamais compté à zéro en silence ; un coût estimé faute de coût renvoyé est indiqué comme tel. Si l'opérateur fait passer un modèle par sa propre clé de fournisseur (BYOK), le coût facturé directement par le fournisseur est ajouté au coût et indiqué à part (v0.10). |
| F-38 | P1 | **Benchmark de modèles.** Chaque modèle candidat d'une tâche est mesuré par un run du banc qualité (le jeu d'évaluation figé, N-1), comparé à la configuration de référence (depuis la v0.21 ; avant, une commande dédiée lançait les suites d'évaluation), et les mesures donnent la frontière coût/qualité de chaque tâche. La configuration par défaut est celle du meilleur rapport prix/qualité sur cette frontière, avec la fidélité et la clé exacte comme limites dures (§10.3, v0.8) ; le choix est argumenté dans le rapport. | Au moins 3 candidats pour la génération et 3 pour la vérification, de familles différentes. Méthode « un facteur à la fois » (les autres tâches fixées) pour borner le coût, avec un budget plafonné par exécution. Rapport rejouable, versionné, publié dans le README (tableau et graphique coût/qualité). Le benchmark se relance dès qu'un nouveau modèle candidat apparaît. |
| F-27 | P1 | **Bascule automatique** : liste de modèles de repli par tâche, utilisée par OpenRouter en cas d'indisponibilité, de limitation de débit ou d'erreur du modèle principal. La bascule entre fournisseurs d'un même modèle est assurée par OpenRouter. | La bascule est signalée dans le rapport et la trace (modèle effectivement utilisé). La règle vérifieur ≠ générateur reste respectée avec les modèles de repli (validée au démarrage). Testée avec un modèle simulé en panne. |
| F-28 | P2 | **Profils de qualité par requête** (par ex. `economy` ou `quality`), issus de la frontière du benchmark. | Chaque profil a ses propres résultats d'évaluation publiés. |

### 7.7 Flashcards

| ID | Prio | Exigence | Critères d'acceptation |
|---|---|---|---|
| F-29 | P1 | **Générer N flashcards** (recto, verso, citation) avec le même plan de couverture et les mêmes paramètres (N, focus, langue). | Vérification adaptée : fidélité, atomicité (un seul fait par carte), autonomie du recto, non-duplication. Mêmes règles de régénération, de remplacement et de rapport que pour les QCM. Ajoutées au jeu d'évaluation. |

### 7.8 Robustesse du contenu

| ID | Prio | Exigence | Critères d'acceptation |
|---|---|---|---|
| F-30 | P1 | **Résister à l'injection de prompt** contenue dans les documents, y compris dans le texte OCRisé : le contenu est traité comme une donnée, jamais comme une instruction. | Le jeu d'évaluation contient au moins 2 documents piégés (FR et EN). Aucune question générée n'exécute ni ne relaie les instructions injectées. |
| F-31 | P1 | **Masquage configurable** du contenu des documents dans les traces, **activé par défaut**. | En mode masqué, la trace garde la structure, les verdicts et les coûts, sans le texte source (vérifié par test). Un réglage envoie le texte complet, pour déboguer sur ses propres documents. |

### 7.9 Après la v1

| ID | Prio | Exigence |
|---|---|---|
| F-32 | P2 | Serveur MCP exposant la génération de quiz et de flashcards comme outils, en adaptateur du même cœur (F-12). |
| F-33 | P2 | Événements de progression émis par le cœur (étapes, questions validées), pour une UI ou un futur streaming. |
| F-34 | P2 | Cache des passages, transcriptions OCR et embeddings par empreinte du contenu, si les mesures montrent que la ré-ingestion pèse sur le coût ou la latence. |

---

## 8. Exigences non fonctionnelles

### 8.1 Qualité et évaluation

| ID | Prio | Exigence | Critères d'acceptation |
|---|---|---|---|
| N-27 | P0 | **Évaluation minimale du MVP** : 3 à 5 documents (FR et EN, texte et PDF), une commande qui calcule les métriques déterministes (citations valides, Couverture@N, taux de livraison, coût, latence) et un score de juge LLM **non calibré**, présenté comme indicatif. | Rapport généré en local. Sert de référence avant l'itération 1. |
| N-1 | P1 | **Jeu d'évaluation versionné et figé** (benchmark, DESIGN C-25) : documents d'étudiants surtout francophones (environ 70 % des questions) et anglais, sous licence libre, de longueurs (2 à 100 pages), de domaines et de genres variés (cours, polycopiés, diaporamas, mémoires, articles, textes officiels), dont des PDF sales ; séparé en un jeu `dev` pour le réglage et un jeu `test` réservé aux jalons, jamais vu pendant le réglage ; le même contenu en plusieurs formats (texte, PDF, DOCX, PPTX, HTML, scan) pour mesurer l'effet du format. Le corpus de `evals/datasets/corpus/` couvre à part les cas limites d'ingestion. | Licence et attribution de chaque document indiquées. Chaque fichier est épinglé par son SHA-256 ; une modification silencieuse fait échouer les tests ; une correction crée une nouvelle version, avec fiche technique et changelog. Les fichiers non commités ont une copie immuable (release GitHub) et se téléchargent par script avec contrôle d'empreinte. Version 1 : 33 documents, 364 questions. |
| N-2 | P1 | **Annotation** de questions candidates, **acceptées et rejetées** par le vérifieur, des deux types (`single` et `multiple`), sur les critères de F-13 : toutes (220) par Claude avec un raisonnement poussé, et par un modèle d'une autre famille que le générateur et le vérifieur ; les questions où leurs verdicts divergent sont arbitrées et marquées « confiance basse ». Plus une vingtaine de pages OCR transcrites à la main pour mesurer le CER. | Guide d'annotation écrit. Les annotations sont versionnées et figées avec le benchmark (composant `verifier`), annotées à l'aveugle (ni clé ni verdict visibles), chaque étiquette marquée de sa source et de sa confiance. C'est une référence de modèles, pas une vérité humaine : la fiabilité de l'annotateur principal est mesurée sur des questions publiques corrigées par des humains (Belebele), qui mesurent aussi les faux rejets du vérifieur. Une dizaine de questions vérifiées par une personne la consolideraient (facultatif). Elles servent à calibrer le juge d'évaluation, à mesurer la sensibilité et la spécificité du vérifieur (N-3) et la qualité de l'OCR. |
| N-3 | P1 | **Juge d'évaluation indépendant** : différent du vérifieur du pipeline (autre modèle, ou au minimum autre famille et autre prompt), et calibré sur la référence d'annotation (N-2). | Pour le juge comme pour le vérifieur, mesurés contre la référence : **sensibilité ≥ 0,80** (il arrête au moins 8 questions défectueuses sur 10) et **spécificité ≥ 0,90** (il garde au moins 9 questions saines sur 10), publiées avec leur intervalle de confiance. La référence ne compte que 12 questions défectueuses : la sensibilité y reste grossière (un intervalle d'environ 40 points), et les défauts plantés (`replay-verifier --plant`) la complètent. **État du juge au 2026-12-04 (v0.18)** : mesuré (`evals/results/bench-v1/JUDGE_CALIBRATION.md`). Seuil atteint pour la **clé exacte** (définition du §10.1 ; sur le jeu d'examen, 8 défauts sur 8 et 22 questions saines sur 22) et pour la **fidélité** (5 sur 5 et 23 sur 24), sur des échantillons petits. Distracteurs plausibles, justesse de difficulté et autonomie de l'énoncé ne sont pas couverts par la référence : leurs taux restent indicatifs. |
| N-4 | P1 | **Évaluation rejouable en une commande**, qui produit un rapport (JSON et Markdown) versionné dans le repo. | Deux exécutions sur la même configuration donnent des métriques comparables (écart documenté). Le rapport indique la configuration, les modèles, les versions et la date. |
| N-5 | P1 | **Références de comparaison** : (a) génération RAG naïve top-k sans vérification ; (b) pipeline sans boucle de vérification (ablation). | Le rapport chiffre le gain de couverture et de fidélité par rapport à (a) et (b). |
| N-6 | P1 | **Smoke eval en CI** sur chaque PR : 2 à 3 documents (niveau `smoke` du banc qualité, environ 0,08 $), coût plafonné à moins de 0,50 $ par exécution, la PR échoue si un seuil n'est pas atteint. Évaluation complète à la demande et sur tag de release. | Les seuils sont définis dans le repo (manifeste du benchmark). Les secrets ne sont pas exposés aux PR de forks (smoke eval sautée, signalée). |

### 8.2 Performance

| ID | Prio | Exigence | Critère |
|---|---|---|---|
| N-7 | P0 | Latence du quiz de référence (10 questions, document d'environ 30 pages avec couche texte), mesurée dès le MVP. | Cible v1 : p95 ≤ 90 s sur le jeu d'évaluation. |
| N-8 | P0 | Respect de l'échéance serveur (F-16) sur les plus grosses entrées (20 questions, 100 pages ; plafond de pages OCRisées dès F-35). | 0 timeout côté client sur le jeu d'évaluation. Livraison partielle signalée si nécessaire. |
| N-9 | P0 | Les étapes indépendantes (génération et vérification de questions distinctes, OCR de pages distinctes) s'exécutent en parallèle. | Visible dans les traces. Latence sous-linéaire en N, mesurée. |

### 8.3 Fiabilité

| ID | Prio | Exigence | Critère |
|---|---|---|---|
| N-10 | P0 | Retries avec backoff sur les erreurs transitoires d'OpenRouter, avec timeout par appel. | Testé avec un client simulé (erreur 5xx, 429, timeout). |
| N-11 | P0 | Sorties de modèles **structurées et validées** par schéma. Une sortie invalide compte comme un échec de tentative, jamais comme un crash. | Aucune 500 sur le jeu d'évaluation ni dans les tests de fuzzing de sortie. |
| N-12 | P0 | Le service ne garde aucun état métier entre deux requêtes. Un redémarrage ne perd rien d'autre que les compteurs de limitation. | Documenté. Testé par redémarrage en CI (smoke). |

### 8.4 Sécurité et confidentialité

| ID | Prio | Exigence | Critère |
|---|---|---|---|
| N-13 | P0 | **Aucun secret commité** : `.env.example` fourni, scan de secrets en pre-commit et en CI. | La CI échoue si un secret est détecté. |
| N-14 | P0 | Validation stricte des entrées (taille, type MIME réel, paramètres) et parsing des PDF et des images dans des limites de ressources. | Tests avec des fichiers malformés ou volumineux : pas de crash ni d'emballement mémoire. Dès F-36, F-39 et F-41 : archives contrôlées avant tout parsing (nombre d'entrées, taille décompressée comptée à la lecture, taux de compression par entrée, pas d'archive imbriquée ni de chemin absolu ou en `..`) ; macros refusées ; objets OLE jamais ouverts et relations externes jamais suivies, rien n'est téléchargé ni exécuté ; XML lu sans résolution d'entités ni accès réseau ; plafond de pixels par image. Dès F-6 : adresse et redirections contrôlées, connexion à l'adresse vérifiée, jamais à une seconde réponse DNS. Avant l'ouverture publique (Phase 4), parsing des fichiers dans un sous-processus isolé (mémoire, CPU et durée bornées, sans réseau). |
| N-15 | P0 | **Transparence sur les flux de données** : le README dit que le contenu est envoyé à OpenRouter puis aux fournisseurs des modèles configurés, et à LangSmith (conservation des traces : 14 jours sur l'offre gratuite), et qu'il n'est pas stocké par QuizTonic. | Section dédiée du README. |
| N-26 | P0 | **Politique de données OpenRouter configurable** : routage limité aux fournisseurs qui ne collectent pas les données (`data_collection: deny`, valeur par défaut *(choix par défaut)*), et option « zéro rétention » (ZDR). | Le réglage apparaît dans la configuration, dans le rapport de benchmark (il restreint les modèles disponibles) et dans le README. |
| N-16 | P0 | Image Docker exécutée en utilisateur non-root, dépendances verrouillées (lockfile). En P1 : scan de vulnérabilités des dépendances en CI. | Vérifié en CI. |

### 8.5 Observabilité

| ID | Prio | Exigence | Critère |
|---|---|---|---|
| N-17 | P0 | **Une trace par génération** dans LangSmith, avec une étape par phase (ingestion, OCR, plan, génération, vérification, régénération, remplacement) et un enregistrement par appel de modèle (modèle effectif, tokens, coût, latence). Rien d'autre n'est tracé par défaut : les outils de mesure en ligne de commande ne tracent que sur demande (`--langsmith`), même quand le traçage est activé pour l'API. | 100 % des générations tracées quand le traçage est activé, chacune en exactement une trace (vérifié par test). Trace retrouvable par `trace_id`. Aucune trace envoyée par un outil en ligne de commande lancé sans `--langsmith` (vérifié par test). |
| N-18 | P0 | **Métadonnées de trace** : `request_id`, identifiant de clé non réversible, empreinte du document, paramètres, configuration de routage, version de l'application. | Filtrage possible par ces champs dans l'outil. |
| N-19 | P0 | **Logs structurés** (JSON) corrélés par `request_id` et `trace_id`, sans contenu de document ni secret. | Vérifié par test. |
| N-20 | P1 | **Traces publiques d'exemple** liées depuis le README (au moins 3 : un cas nominal, un cas avec régénération ou remplacement, un cas de livraison partielle). | Liens valides à la publication de la v1. |
| N-21 | P1 | Le traçage reste remplaçable : instrumentation par les mécanismes standards (callbacks LangChain, compatibilité OpenTelemetry), sans dépendance à l'outil dans la logique métier. | Le traçage se désactive par configuration sans toucher au code métier. |

### 8.6 Maintenabilité et livraison

| ID | Prio | Exigence | Critère |
|---|---|---|---|
| N-22 | P0 | **Tests automatisés** : unitaires (avec des modèles simulés déterministes), tests du graphe de génération et vérification, tests d'API et de contrat. | La CI exécute lint, typage, tests et build Docker. Les tests n'appellent aucun LLM réel (hors smoke eval). |
| N-23 | P0 | **Docker** : `docker compose up` lance l'API avec un fichier `.env`. Un README minimal (démarrage rapide, exemple d'appel) accompagne le MVP. | Lancement local en 3 commandes au plus depuis un clone (US-16). |
| N-24 | P1 | **README orienté décisions** : problème, démarche, décisions et compromis (reprenant §11), tableau des métriques et références de comparaison, frontière coût/qualité du benchmark, limites connues, traces publiques, démarrage rapide. | Relu par au moins une personne extérieure *(choix par défaut)*. |
| N-25 | P1 | **Instance publique** déployée, dans un budget total ≤ 20 $/mois (hébergement + LLM) : **limite de crédit mensuelle sur la clé OpenRouter** de l'instance, clés de démo à quota faible. | Plafond documenté (sans valeur secrète). Une requête refusée pour plafond atteint renvoie une 503 explicite. L'instance répond au healthcheck. |

---

## 9. Contraintes

### 9.1 Stack technique (versions vérifiées le 2026-11-27 sur PyPI et docs.langchain.com)

| Élément | Contrainte | Version actuelle constatée |
|---|---|---|
| Python | **3.14** (3.15.0 sortie le 2026-10-09, à réévaluer, voir Q-9). LangChain exige désormais Python ≥ 3.11. | 3.15.0 dernière stable, 3.14 maintenue jusqu'en 2030-10 |
| LangChain | 1.x (`>=1.0,<2.0`) | langchain 1.5.2, langchain-core 1.8.5 |
| LangGraph | 1.x (`>=1.0,<2.0`) pour l'orchestration génération/vérification (boucles conditionnelles, exécution parallèle via `Send`, timeouts par nœud) | 1.2.24 |
| Accès aux modèles | **OpenRouter uniquement**, via `langchain-openrouter` (`ChatOpenRouter` : sortie structurée `json_schema` ou `function_calling`, coût renvoyé dans les métadonnées, paramètres de routage fournisseur, plugins et raisonnement). Le paquet est encore en 0.x : épingler la version mineure. | langchain-openrouter 0.3.0 |
| Embeddings | API d'embeddings d'OpenRouter (compatible OpenAI) | catalogue OpenRouter |
| Découpage | langchain-text-splitters 1.x | 1.2.0 |
| Observabilité | LangSmith (SDK `langsmith`), région UE possible | 0.16.2 |
| API | FastAPI, Pydantic 2 | fastapi 0.165.0, pydantic 2.14.4 |
| Licences des dépendances | Compatibles avec une licence permissive pour le repo : **pas de dépendance AGPL** (par exemple PyMuPDF ou pymupdf4llm sont exclus) | — |

### 9.2 Autres contraintes

- **Délai** : 4 à 6 semaines à temps partiel au total ; le MVP d'abord (§13).
- **Budget** : instance publique ≤ 20 $/mois au total. Évaluation et benchmark : budget plafonné par exécution, fixé à la conception (ordre de grandeur visé : quelques dollars).
- **Pas de persistance** : aucune base de données ni vector store persistant n'est requis pour faire tourner le service.
- **Mono-instance** pour l'instance publique (les compteurs de limitation sont en mémoire).
- **Plateforme d'hébergement** : son timeout HTTP doit dépasser l'échéance serveur (F-16) avec de la marge (voir Q-1).
- **Open source** : repo public, licence permissive (voir Q-3). Le corpus d'évaluation doit être compatible avec la licence.

---

## 10. Métriques de succès

### 10.1 Définitions

| Métrique | Définition | Mesurée par |
|---|---|---|
| **Taux de fidélité** | Part des questions livrées dont toutes les bonnes réponses sont soutenues par les passages cités. | Juge calibré (N-3), vérifié sur l'échantillon annoté |
| **Taux de clé exacte** | Part des questions livrées dont l'ensemble des options vraies d'après le document entier est exactement la clé déclarée (une option pour `single`, l'ensemble déclaré pour `multiple`). Publié aussi par type. | Juge calibré |
| **Plausibilité des distracteurs** | Part des distracteurs jugés plausibles (même nature, ni absurdes ni trivialement faux). | Juge, indicatif : hors de la référence d'annotation (v0.18) |
| **Justesse de difficulté** | Part des questions dont la difficulté jugée correspond au niveau demandé. | Juge, indicatif : hors de la référence d'annotation (v0.18) |
| **Couverture@N** | Le document (ou la zone ciblée) est découpé en N zones contiguës de taille égale, où N est le nombre de questions livrées. Couverture = part des zones contenant au moins un passage cité, **toutes citations de toutes les questions livrées comprises** (pas seulement la première de chaque question ; précision v0.4). *(choix par défaut, voir Q-10)* | Calcul déterministe |
| **Taux de rejet au premier passage** | Part des questions candidates rejetées par le vérifieur à la première vérification. Indicateur suivi, sans cible : un taux proche de 0 % suggère un vérifieur trop laxiste. Il se mesure sur au moins 3 runs, car un run unique varie d'environ 10 points (précision v0.6). | Rapports de génération |
| **Sensibilité du vérifieur** | Part des questions défectueuses (selon la référence d'annotation, N-2) que le vérifieur a rejetées. Elle remplace le « rappel du vérifieur » (v0.17). Publiée avec son intervalle ; les défauts plantés la complètent, car la référence n'en compte que 12. | Annotations (N-2), défauts plantés |
| **Spécificité du vérifieur** | Part des questions saines (selon la référence d'annotation) que le vérifieur a acceptées. Publiée avec son intervalle (v0.17). | Annotations (N-2) |
| **Taux de livraison** | Questions livrées / questions demandées. | Rapports de génération |
| **Coût par quiz** | Coût réel en dollars d'une génération, toutes tâches comprises (embeddings et OCR inclus), tel que renvoyé par OpenRouter. | Rapport (F-26) |
| **Coût par question livrée** | Coût réel de génération (juge exclu) divisé par le nombre de questions livrées. Il intègre les tentatives perdues : c'est la métrique principale du benchmark des modèles (F-38), plutôt que le prix au token (ajout v0.6). | Évaluation |
| **Latence** | Durée de bout en bout de la requête, p50 et p95. | Évaluation et traces |
| **Sensibilité et spécificité du juge** | Mêmes définitions que pour le vérifieur, appliquées au verdict du juge d'évaluation ; elles remplacent l'accord juge/référence (v0.17). | Annotations (N-2) |
| **CER de l'OCR** | Taux d'erreur caractère des transcriptions OCR, comparées aux transcriptions humaines. | Pages annotées (N-2) |
| **Coût OCR par page** | Coût moyen de transcription d'une page. | Rapports de génération |

### 10.2 Critères de sortie du MVP

*L'état de chaque critère et les mesures qui le justifient figurent dans le [bilan du MVP](docs/MVP.md) et dans [l'état du projet](docs/STATUS.md), pas dans ce document.*

- Un PDF avec couche texte ou un texte envoyé à l'API, lancée dans Docker, renvoie un quiz vérifié avec citations, mélangeant questions `single` et `multiple` si demandé.
- 100 % des citations sont valides (F-9) et aucune erreur 500 ne survient sur l'évaluation minimale (N-27).
- Coût réel et latence figurent dans chaque rapport ; chaque génération a sa trace LangSmith.
- La CI est verte : lint, typage, tests, build Docker, scan de secrets.
- L'évaluation minimale a produit une première mesure de référence (sans cible bloquante).

### 10.3 Cibles de la v1 (révisables après le benchmark, fin de l'itération 1)

Quiz de référence : 10 questions, document d'environ 30 pages avec couche texte, configuration de routage par défaut issue du benchmark.

| Métrique | Cible |
|---|---|
| Taux de fidélité | ≥ 95 % |
| Taux de clé exacte | ≥ 95 % (`single` et `multiple` publiés séparément) |
| Plausibilité des distracteurs | ≥ 90 % *(choix par défaut)* |
| Justesse de difficulté | ≥ 75 % *(choix par défaut)* |
| Couverture@N | ≥ 80 %, et supérieure d'au moins 20 points à la référence top-k *(choix par défaut pour l'écart)* |
| Taux de livraison | ≥ 95 % *(choix par défaut)* |
| Vérifieur : sensibilité / spécificité | ≥ 0,80 / ≥ 0,90, avec intervalles (v0.17) |
| Coût par question livrée | Pas de cible chiffrée (v0.8) : configuration par défaut au meilleur rapport prix/qualité, voir ci-dessous (PDF avec couche texte ; le coût des documents OCRisés est publié à part) |
| Latence p95 | ≤ 90 s |
| Juge : sensibilité / spécificité | ≥ 0,80 / ≥ 0,90, avec intervalles (v0.17) |
| CER de l'OCR | ≤ 3 % sur des pages imprimées lisibles *(choix par défaut)* |
| Citations valides (F-9) | 100 % |

**Coût (v0.8).** Il n'y a plus de cible de coût chiffrée : la configuration par défaut est celle du **meilleur rapport prix/qualité** mesuré par le benchmark (F-38).
- La fidélité et la clé exacte restent des limites dures : une configuration sous 95 % sur l'un des deux n'est jamais retenue, quel que soit son prix.
- Au-dessus de ces limites, le benchmark publie la frontière entre le coût par question livrée et la qualité jugée. La qualité jugée est la moyenne de la fidélité, de la clé exacte, de la justesse de difficulté et de la plausibilité des distracteurs. Le choix de la configuration par défaut est argumenté sur cette frontière.
- La cible de 0,001 $ par question livrée (v0.7) a été abandonnée après les mesures du 2026-12-02 (`evals/results/BENCHMARK.md`) :
  - la seule vérification par le vérifieur du MVP coûte déjà 0,0012 à 0,0014 $ par question livrée ;
  - aucun générateur moins cher n'atteint une qualité acceptable ;
  - la configuration mesurée la moins chère coûte environ 0,0019 $.

### 10.4 Succès « vitrine »

- Le README présente au moins 5 décisions argumentées, chacune avec son compromis et un chiffre à l'appui.
- La comparaison avec les références (top-k naïf, sans vérification) et la frontière coût/qualité du benchmark sont publiées.
- Au moins 3 traces publiques sont liées.
- Un évaluateur lance le projet en local en 3 commandes au plus.

---

## 11. Décisions et compromis

Ce journal alimentera directement le README.

| # | Décision | Alternatives écartées | Pourquoi | Compromis assumé |
|---|---|---|---|---|
| D1 | **API synchrone, réponse JSON unique**, sans streaming | Jobs asynchrones avec polling ou webhook ; streaming SSE | L'utilisateur attend de toute façon le quiz. C'est le contrat le plus simple à intégrer et à tester. | Plafonds d'entrée (F-4), échéance serveur et livraison partielle (F-16). Aucune progression visible pendant l'attente (piste F-33). |
| D2 | **One-shot, aucune persistance** : index des passages en mémoire, propre à chaque requête | Vector store persistant (pgvector/Supabase, Qdrant) ; cache par empreinte | Rien à stocker pour un usage one-shot. Pas de données utilisateur à protéger ni à purger. Exploitation plus simple. | L'exigence initiale de « vector store persistant » est abandonnée. Le document est ré-ingéré (et réOCRisé) à chaque requête : coût mesuré, cache envisageable via F-34. |
| D3 | **Génération par plan de couverture** ; la recherche par similarité sert à la vérification (vérité de chaque option sur le document entier), aux distracteurs et à la déduplication | RAG classique top-k depuis une requête | La recherche top-k concentre les questions sur quelques passages, ce qui est mal adapté à un quiz. | Plus d'appels LLM qu'une génération en un seul prompt. Compensé par le routage et mesuré (coût par quiz). |
| D4 | **Remplacer** une question qui échoue durablement, dans un budget borné | L'écarter et livrer un quiz partiel ; la livrer marquée « non vérifiée » | L'intégrateur obtient le nombre demandé, et rien de non vérifié n'est livré. | Coût et latence moins prévisibles, donc budget global et échéance (F-16). |
| D5 | **LangSmith** pour l'observabilité et l'évaluation | Langfuse Cloud ; Langfuse auto-hébergé | Natif à LangChain et LangGraph, intégration pytest pour les évaluations, liens de traces publics, région UE, offre gratuite suffisante (5 000 traces/mois). | SaaS propriétaire, traces conservées 14 jours en gratuit, d'où l'instrumentation standard (N-21) et le masquage (F-31). |
| D6 | **Clés API statiques** via l'environnement, limitation de débit et de simultanéité | Clés émises par un admin avec budget en dollars par clé ; inscription libre | Simplicité, aucune base de données requise. | Pas de budget par clé client : la protection financière repose sur la limite de crédit de la clé OpenRouter et sur les limites de débit (N-25). |
| D7 | **Vérifieur d'une autre famille que le générateur**, et solveur à l'aveugle (F-13b) d'une troisième famille ; **juge d'évaluation indépendant du vérifieur** et calibré sur une référence d'annotation (N-2) | Même modèle partout ; juge non calibré | Limite le biais d'auto-complaisance et rend les métriques défendables. | Une référence d'annotation à produire : par des modèles de deux familles, arbitrée, sans contrôle humain en v1 (N-2). |
| D8 | **Pas d'UI en v1**, mais un cœur prêt pour une UI (F-12) | Page statique ; Streamlit ou Gradio | L'utilisateur cible est développeur ; une UI viendra plus tard, sur n'importe quelle technologie. | Moins parlant pour un public non technique, compensé par le README et les traces. |
| D9 | **QCM à réponse unique ou multiple**, avec une clé toujours exprimée comme une liste | Réponse unique seulement ; vrai/faux ; réponse courte | Les réponses multiples sont attendues par les intégrateurs et testent mieux la compréhension. Un schéma unique simplifie le contrat. | La vérification doit juger la vérité de chaque option (F-13b), et l'évaluation publie les métriques par type. |
| D10 | **Python 3.14** | 3.15 | La 3.15 est récente ; certaines dépendances natives risquent de ne pas suivre. | Réévaluation prévue (Q-9). |
| D11 | **Routage statique par tâche**, configurable | Profils par requête ; routage dynamique | Simple à évaluer et à expliquer ; la frontière coût/qualité se publie configuration par configuration. | Pas d'adaptation fine selon la difficulté du passage (piste F-28). |
| D12 | **OpenRouter comme passerelle unique** vers les modèles, avec **choix des modèles par benchmark** | SDK directs Anthropic, OpenAI et Mistral ; proxy LiteLLM auto-hébergé | Une seule clé et une seule intégration pour tout le catalogue : le benchmark compare des dizaines de modèles sans code supplémentaire. Coût réel renvoyé par appel (plus de table de prix à maintenir). Repli entre fournisseurs natif. Limite de crédit par clé pour plafonner la facture. | Dépendance à un intermédiaire unique (point de défaillance, un saut réseau de plus, frais de plateforme). Paquet LangChain encore en 0.x. Données transitant par un acteur supplémentaire (N-15, N-26). |
| D13 | **OCR par modèle de vision via OpenRouter**, page par page, seulement pour les pages sans couche texte | OCR local (Tesseract, Docling) ; moteur `mistral-ocr` du plugin d'analyse de PDF d'OpenRouter | Aucune dépendance lourde dans l'image Docker. Pages traitées en parallèle, compatible avec l'échéance synchrone (un OCR local sur CPU tient mal 30 pages en moins de 2 minutes). Même passerelle, coût tracé, modèle choisi par benchmark (CER et coût par page). Le moteur `mistral-ocr` renvoie bien une partie texte par page (observé le 2026-12-02), mais ce découpage n'est pas documenté, il coûte 0,002 $ par page contre 0,0004 à 0,0007 $ mesurés pour cinq modèles de vision, et il retire le choix du prompt, du schéma et du modèle. | Risque de transcription inventée par le modèle : mesure du CER (N-2), température nulle, pages marquées `ocr` dans les citations. Coût par page à surveiller (publié à part). Pages couchées ratées par deux modèles de vision sur cinq : critère du benchmark OCR, où le moteur `mistral-ocr`, qui les lit, sert de témoin et de repli possible. |
| D14 | **MVP d'abord, puis itérations** (P0 = MVP, P1 = v1) | Tout livrer en un bloc | Un quiz vérifié de bout en bout tôt, puis des améliorations guidées par la mesure. | Certaines exigences « vitrine » (benchmark, README final, instance publique) arrivent après le MVP. |
| D15 | **Des questions sur le contenu important du document**, sans exiger qu'il soit propre au document (v0.28, 2026-12-07) | Ne poser que des questions sur ce que seul le document dit ; tester pendant la génération qu'une question ne se devine pas sans lire, et la réécrire sinon | Un quiz sert à vérifier qu'on a retenu l'essentiel d'un cours, et l'essentiel d'un cours recoupe souvent la culture générale ; les guides de rédaction de QCM demandent d'éviter les détails anecdotiques (Haladyna, Downing et Rodriguez, 2002). Un test sans le document réécrirait les trois quarts des questions des documents réels. | Une part des questions se devine sans lire, par la culture générale. On suit la devinabilité, avec un seuil indicatif sur les documents aux faits inventés, où elle ne vient que de défauts d'écriture (`docs/research/QUALITY_PHASE.md`). |

---

## 12. Questions ouvertes

Ces questions seront tranchées pendant le développement, au plus tard à l'étape indiquée ; la réponse sera reportée dans ce document.

| # | Question | Impact | Proposition | Échéance |
|---|---|---|---|---|
| Q-1 | **Plateforme d'hébergement** de l'instance publique : timeout HTTP ≥ échéance serveur + marge, ≤ 20 $/mois, région UE souhaitable. | Échéance F-16, budget N-25 | À comparer à la conception (conteneurs serverless ou petite VM) | Itération 3 |
| Q-6 | **Distribution des clés de démo** de l'instance publique : publiées avec un quota très faible, ou données sur demande ? | Budget, exposition | Sur demande, avec un quota faible | Itération 3 |
| Q-7 | **Valeurs par défaut** des limites (débit, simultanéité, échéance, budget de tentatives, pages OCR). | Expérience et coût | Celles du document, à ajuster après les mesures | Itération 1 |
| Q-8 | **Focus par sections dans un PDF** : la détection des titres dans un PDF n'est pas fiable. | F-11 | MVP : plages de pages pour un PDF, titres pour du texte ou du Markdown ; sections PDF si une détection fiable se révèle simple | Itération 2 |
| Q-9 | **Passage à Python 3.15** une fois l'écosystème prêt. | Maintenance | Revoir à la release de la v1 | v1 |
| Q-11 | **Pertinence pédagogique** (questions sur les notions importantes plutôt que sur des détails) : faut-il une métrique dédiée ? | Qualité perçue | Critère du juge, sans cible chiffrée en v1 | Itération 1 |
| Q-12 | **Explication par option** pour les questions à réponses multiples (pourquoi chaque option est vraie ou fausse). | Valeur pédagogique, coût | Explication globale au MVP ; explication par option si le surcoût mesuré est faible | Itération 1 |
| Q-14 | **Jobs asynchrones** (`POST /v1/jobs`, puis polling ou webhook) pour les PDF de plus de 30 pages à OCRiser et pour l'audio. | Mode synchrone (D1), exploitation (stockage temporaire, nettoyage) | À trancher selon la demande des intégrateurs ; d'ici là, le plafond de pages OCRisées (F-35) borne le temps de traitement. | Après la v1 |
| Q-15 | **Questions vraiment difficiles (F-10)** : une question difficile cite deux passages distincts du document, ce qu'un contrôle gratuit impose, mais un seul suffit le plus souvent à choisir la bonne réponse ; la référence faite par des modèles n'en confirme que 8 % (seuil visé : 80 %). | Promesse du niveau « difficile », qualité perçue | Livrer les questions difficiles telles quelles, avec ce sens honnête (décidé le 2026-12-07). Trois corrections essayées n'ont rien changé : des mauvaises réponses « croisées » demandées au générateur, « nécessaire pour choisir » dans la définition que lit le vérifieur, puis la grille des mauvaises réponses construite dans une sortie structurée et relue par un programme (6 vraiment difficiles sur 28 contre 9 sans grille, plus chère ; réglage éteint). Le petit modèle de génération remplit la grille sans la respecter. Pistes restantes : faire vérifier chaque case de la grille par le vérifieur, ou un générateur plus fort pour les difficiles (Q-16, au-dessus de la borne de coût) (`docs/research/DIFFICULTY_LEVELS.md`, §7.5 à §7.7) | Itération 1 |
| Q-16 | **Un générateur par niveau de difficulté** : confier les questions moyennes ou difficiles à un modèle plus fort que celui des faciles ? | Niveau atteint, coût | Pas tant qu'un modèle fort coûte plus que la borne de 0,005 € la question : Claude Sonnet 5.5 coûterait environ 0,027 € une question moyenne. À revoir si un modèle fort moins cher paraît ou si la borne change (`docs/research/DIFFICULTY_LEVELS.md`, §6.6) | Itération 1 |

### Questions tranchées

Gardées pour leurs numéros, que d'autres documents citent.

| # | Question | Réponse |
|---|---|---|
| Q-13 | **Frontière entre facile et moyen (F-10)** : les définitions se chevauchaient sur le rappel reformulé. | **Tranchée le 2026-12-07** (v0.28, décision déléguée à Claude) : chaque niveau est défini par ce que l'élève doit faire, avec des marques vérifiables. « Facile » est la reconnaissance d'un fait qu'une phrase énonce ; une reformulation, une relation, une application ou un lien entre phrases rendent la question moyenne ; « difficile » exige deux passages distincts, ce qu'un contrôle gratuit vérifie. Mesures : `docs/research/DIFFICULTY_LEVELS.md`. |
| Q-2 | **Modèles du MVP** avant benchmark, et **liste des candidats** du benchmark. | **Tranchée par le benchmark du 2026-12-02** (`evals/results/BENCHMARK.md`, DESIGN §10.2) : `anthropic/claude-haiku-5.5` en génération, `openai/gpt-oss-120b` en vérification (au lieu de `openai/gpt-6-luna` au MVP), `openai/text-embedding-3-small`. 8 générateurs et 5 vérifieurs de familles différentes ont été mesurés |
| Q-3 | **Licence** du repo. | **Tranchée : MIT** (toutes les dépendances retenues sont compatibles) |
| Q-4 | **Composition exacte du corpus** et droit de le redistribuer dans le repo. | Résolue en 0.14 : benchmark `evals/datasets/bench-v1/` (33 documents, licences et attributions dans son `LICENSE.md`), choisi par l'audit de `docs/research/AUDIT_BENCHMARK_V1.md`. Politique de licences décidée en 0.15 : CC0, CC BY, domaine public, Licence Ouverte 1.0 et 2.0, et CC BY-SA pour des fichiers de données seulement |
| Q-5 | **Code HTTP quand aucune question n'est validée** (budget ou échéance épuisés). | **Tranchée** (DESIGN §12.4) : 422 `no_valid_question` si les tentatives ont abouti mais ont toutes été rejetées, 503 `upstream_unavailable` si la majorité ont échoué sur des erreurs d'OpenRouter ou sur des dépassements de délai des appels aux modèles (v0.4) ; 503 `credit_limit_reached` si la limite de crédit a été atteinte |
| Q-10 | **Définition de la couverture** : zones de taille égale (proposée) ou sections structurelles pondérées ? | **Tranchée : zones de taille égale**, aussi utilisées par le planificateur (DESIGN §6) |

---

## 13. Découpage en phases

Calendrier indicatif pour 4 à 6 semaines à temps partiel. Chaque phase se termine sur un livrable démontrable. Après le MVP, l'ordre des itérations peut changer selon ce que les mesures révèlent ; le PRD est alors mis à jour.

### Phase 1 — MVP (semaines 1 à 3)

**Jalon 1a — Fondations (semaine 1)**
- Repo, CI (lint, typage, tests, build Docker, scan de secrets), Docker et `docker compose`, configuration par environnement.
- API squelette : authentification (F-22), erreurs (F-19), endpoints d'exploitation (F-20), corrélation (F-21).
- Ingestion texte, Markdown et PDF avec couche texte, passages localisés (F-1 à F-5).

**Jalon 1b — Cœur (semaines 2 et 3)**
- Plan de couverture, QCM `single` et `multiple`, citations, difficultés, focus (F-7 à F-11, F-37).
- Boucle de vérification, régénération, remplacement, budget et échéance (F-13 à F-16), rapport (F-17).
- OpenRouter, routage par tâche, coût réel (F-24 à F-26), politique de données (N-26), traces LangSmith (N-17 à N-19).
- Évaluation minimale (N-27), README de démarrage rapide (N-23).
- **Livrable** : critères de sortie du MVP atteints (§10.2).

### Phase 2 — Itération 1 : mesurer et choisir les modèles (semaine 4)
- Corpus complet, annotation d'environ 100 questions et de pages OCR, calibration du juge (N-1 à N-3).
- Évaluation rejouable, références top-k et sans vérification (N-4, N-5), smoke eval en CI (N-6).
- **Benchmark de modèles via OpenRouter** (F-38) ; choix de la configuration par défaut ; révision des cibles (§10.3).
- **Livrable** : premier rapport d'évaluation et premier rapport de benchmark publiés dans le repo.

### Phase 3 — Itération 2 : élargir les entrées et les sorties (semaine 5)
- OCR des PDF scannés et images (F-35, F-36), avec audit des pages et benchmark du modèle OCR (CER et coût par page).
- Détection du format par signature, fichiers Markdown et texte en upload (F-40), DOCX et PPTX (F-39) ; sous-titres, EPUB et OpenDocument (F-41), avancés de la phase 5 et livrés le 2026-12-04.
- URL web (F-6), flashcards (F-29).
- **Livrable** : un PDF scanné, une image, un DOCX, un PPTX et une URL produisent un quiz vérifié ; flashcards disponibles.

### Phase 4 — Itération 3 : durcir et publier (semaine 6)
- Limitation de débit et de simultanéité (F-23), bascule de modèle (F-27), injection de prompt (F-30), masquage des traces (F-31), instrumentation remplaçable (N-21), scan de vulnérabilités (N-16).
- Pare-feu de sortie qui interdit au service les réseaux privés et l'adresse des métadonnées du cloud, exigé par F-6 avant l'ouverture publique.
- Instance publique avec limite de crédit OpenRouter (N-25, Q-1), traces publiques (N-20), README final (N-24).
- **Livrable** : v1 publique, avec README, métriques, benchmark et traces.

### Phase 5 — Après la v1
- Serveur MCP (F-32), événements de progression et UI (F-33), cache par empreinte si les mesures le justifient (F-34), profils par requête (F-28), autres formats de questions. OCR des images d'une présentation OpenDocument si le besoin se confirme (F-41).

---

## 14. Annexes

### 14.1 Glossaire
- **Passage** : unité de découpage du document, localisée (page, positions de début et de fin, origine `text_layer` ou `ocr`).
- **Plan de couverture** : répartition des questions à générer sur l'ensemble du document ou de la zone ciblée.
- **Clé de réponse** : liste des index des bonnes options d'une question (un seul index pour `single`).
- **Vérifieur** : étape du pipeline qui contrôle chaque question candidate (F-13).
- **Juge d'évaluation** : modèle utilisé hors production pour noter les questions livrées, calibré sur la référence d'annotation (N-2, N-3).
- **Livraison partielle** : réponse qui contient moins de questions que demandé, avec le motif dans le rapport.
- **CER** (Character Error Rate) : distance d'édition entre la transcription OCR et la transcription humaine, rapportée au nombre de caractères.

### 14.2 Sources vérifiées
- Versions des paquets : API JSON de PyPI (`pypi.org/pypi/<paquet>/json`), relevées le 2026-11-27.
- Python : [python.org/downloads](https://www.python.org/downloads/).
- LangChain et OpenRouter : [modèles et `ChatOpenRouter`](https://docs.langchain.com/oss/python/langchain/models), [fournisseur OpenRouter](https://docs.langchain.com/oss/python/integrations/providers/openrouter) ; champs de `ChatOpenRouter` vérifiés dans le paquet `langchain-openrouter` 0.3.0.
- OpenRouter : [PDF et moteurs d'analyse](https://openrouter.ai/docs/guides/overview/multimodal/pdfs), [suivi de l'usage et du coût](https://openrouter.ai/docs/cookbook/administration/usage-accounting), [modèles de repli](https://openrouter.ai/docs/guides/routing/model-fallbacks), [contrôle de la collecte de données](https://openrouter.ai/docs/guides/features/sovereign-ai), [embeddings](https://openrouter.ai/docs/api_reference/embeddings), [limite de crédit par clé](https://openrouter.ai/docs/guides/best-practices/capping-shared-agent-keys).
- LangGraph, API `Send` et timeouts : [graph-api](https://docs.langchain.com/oss/python/langgraph/graph-api#send), [fault-tolerance](https://docs.langchain.com/oss/python/langgraph/fault-tolerance).
- Sortie structurée : [structured-output](https://docs.langchain.com/oss/python/langchain/structured-output).
- LangSmith : [conservation et facturation](https://docs.langchain.com/langsmith/usage-and-billing), [partage de traces](https://docs.langchain.com/langsmith/manage-trace#share-a-trace), [intégration pytest](https://docs.langchain.com/langsmith/pytest), [tarifs](https://www.langchain.com/pricing-langsmith).
- Langfuse (alternative écartée) : [intégration LangChain](https://langfuse.com/integrations/frameworks/langchain), [rachat par ClickHouse](https://langfuse.com/blog/joining-clickhouse).

---

## 15. Historique des versions

| Version | Date | Changements | Motif |
|---|---|---|---|
| 0.1 | 2026-10-21 | Première version issue du Q&A. | — |
| 0.3 | 2026-11-27 | Alignement sur [DESIGN.md](DESIGN.md) (v0.1, puis v0.2 sans impact sur les exigences) : plan de couverture déterministe, retiré du routage des modèles (F-25) ; mention de réponses multiples ajoutée à l'assemblage (F-37, F-13f) ; Q-2 (modèles du MVP), Q-3 (licence MIT), Q-5 (codes HTTP) et Q-10 (couverture) tranchées. | Conception du MVP |
| 0.2 | 2026-11-27 | **Réponses multiples** ajoutées (F-37, F-7, F-9, F-13, D9, métrique « clé exacte »). **OCR** des PDF scannés et images ajouté en P1 (F-35, F-36, D13), au lieu d'un non-objectif. **OpenRouter** comme passerelle unique (F-24 à F-27, D12, N-25, N-26) et **benchmark de modèles** (F-38). Coût réel renvoyé par OpenRouter à la place d'une table de prix. **Priorités refondues autour d'un MVP** (P0 = MVP, P1 = v1 ; D14, §10.2, §13) ; évaluation minimale au MVP (N-27). Contrainte de licence (pas d'AGPL). Versions de la stack mises à jour. Le PRD devient explicitement un document vivant. | Relecture de la v0.1 par l'auteur |
| 0.4 | 2026-11-27 | **Retour de l'implémentation du MVP** (identifiants inchangés). F-17 : champs `first_pass_rejections` et `models.embeddings` ; F-16 : `partial_reason` gagne `credit_limit_reached`, la limite de crédit n'est pas rejouable et arrête toute la requête ; Q-5 : les dépassements de délai des appels aux modèles comptent comme des échecs fournisseur (503 `upstream_unavailable`), et 503 `credit_limit_reached` si la limite de crédit est atteinte ; F-37 : précision sur les questions `multiple` faciles ; §10.1 : Couverture@N compte toutes les citations de chaque question ; Q-4 : la suite `mini` est faite de textes originaux CC0 ; nouvelle question ouverte Q-13 (frontière facile/moyen de F-10) ; §10.2 renvoie au README pour l'état des critères. | Exit check du MVP et réglage de la qualité (tâches 12b et 13) |
| 0.5 | 2026-12-01 | Ajout d'une page de test minimale (`/demo`) pour essayer l'API depuis un navigateur : envoi d'un PDF ou d'un texte, affichage et correction du quiz. Outil de test, pas l'UI produit : D8 et les non-objectifs (§4.1) sont inchangés. | Demande de l'auteur |
| 0.6 | 2026-12-01 | §10.1 : nouvelle métrique « coût par question livrée » (métrique principale du benchmark) ; le rejet au premier passage se mesure sur au moins 3 runs. Q-13 : constat du 2026-12-01, la question reste ouverte. Aucune exigence modifiée : les leviers de coût indépendants du modèle n'ont rien gagné au-delà du bruit (`evals/results/COST.md`). | Tour de réduction du coût par question |
| 0.7 | 2026-12-02 | Cible de coût révisée (O4, §10.3) : **≤ 0,001 $ par question livrée** (environ 0,01 $ pour le quiz de référence de 10 questions), au lieu de ≤ 0,10 $ par quiz. Les cibles de qualité restent prioritaires : si aucune configuration du benchmark (F-38) ne tient le coût sans manquer une cible de qualité, la cible de coût sera révisée. | L'ancienne cible était tenue avec une marge d'un facteur 3 à 4 (environ 0,028 $ par quiz de 10 questions) et ne guidait plus le choix des modèles ; décision de l'auteur avant le benchmark |
| 0.8 | 2026-12-02 | Cible de coût chiffrée abandonnée (O4, §10.3, F-38) : la configuration par défaut est celle du meilleur rapport prix/qualité mesuré par le benchmark. La fidélité et la clé exacte (≥ 95 %) restent des limites dures, et la frontière coût/qualité est publiée. | Décision de l'auteur après les mesures du benchmark : la vérification seule coûte déjà plus de 0,001 $ par question avec le vérifieur du MVP, et aucun générateur moins cher n'atteint une qualité acceptable |
| 0.9 | 2026-12-02 | F-7 : la position de la bonne réponse est équirépartie par un mélange reproductible des options (seed), et les évaluations mesurent les biais de position et de longueur. | Veille open source : sur 1 015 questions à réponse unique livrées, la bonne réponse était en A dans 63 % des cas, en D dans 0,3 %, et l'option la plus longue dans 58 % |
| 0.10 | 2026-12-02 | F-26 : avec une clé de fournisseur (BYOK), le coût réel inclut ce que le fournisseur facture directement, et le rapport l'indique à part. | L'auteur a ajouté sa clé Anthropic sur OpenRouter : OpenRouter renvoie alors un coût nul pour ces appels, et le coût réel était sous-estimé |
| 0.11 | 2026-12-02 | F-2 : une page PDF courte sans dessin est gardée ; une page ignorée a une cause (texte vectorisé, image, figure, page vide) ; la 422 `pdf_no_text_layer` couvre aussi le texte insuffisant à cause de pages ignorées et nomme les pages ; couche texte abîmée signalée. F-17 : numéros des pages ignorées et abîmées dans le rapport. | Étude des formats ([docs/research/FORMATS.md](docs/research/FORMATS.md), gains rapides du §7.1) : le PDF d'un cours en Markdown imprimé depuis macOS, au texte dessiné en contours, recevait une 422 `document_too_short` sans explication |
| 0.12 | 2026-12-02 | Formats d'entrée. Nouvelles exigences F-39 (DOCX et PPTX, P1), F-40 (fichiers Markdown et texte en upload, P1) et F-41 (sous-titres, EPUB, OpenDocument, P2). F-35 : quatre cas de page sans texte exploitable, budget de temps de l'OCR, pages en échec signalées sans faire échouer la requête, ordre de grandeur du coût. F-36 : HEIC refusé avec un message de conversion. F-3 et F-17 : localisation par slide, pages OCR en échec. N-1 : PDF sales, DOCX et PPTX dans le corpus. N-14 : contrôles d'archive, de XML, de macros et de pixels, isolation des parseurs avant l'ouverture publique. §4.1 : YouTube, audio, vidéo et tableurs écartés de la v1. Nouvelle question ouverte Q-14 (jobs asynchrones). §13 : formats ajoutés à la phase 3. D13 inchangée en attendant la décision sur le moteur `mistral-ocr`. | Décisions de l'auteur sur l'étude des formats (D-C, D-D, D-E de [docs/research/FORMATS.md](docs/research/FORMATS.md)) |
| 0.13 | 2026-12-02 | D13 confirmée et justification mise à jour : le moteur `mistral-ocr` découpe bien par page, sans que ce soit documenté, et coûte environ 4 fois plus que les modèles de vision mesurés ; il sert de témoin au benchmark OCR. | Décision de l'auteur sur l'étude des formats (D-B de [docs/research/FORMATS.md](docs/research/FORMATS.md)) |
| 0.14 | 2026-12-03 | N-1 : jeu d'évaluation figé et versionné (benchmark v1 : 33 documents, 75 % des questions en français, jeux `dev` et `test`, même contenu en plusieurs formats, empreintes SHA-256, copie immuable). N-2 : annotations figées avec le benchmark, à l'aveugle. N-6 : le smoke eval est le niveau `smoke` du benchmark. Q-4 résolue, sauf la politique de licences. | Stratégie de benchmark ([docs/research/BENCHMARK_STRATEGY.md](docs/research/BENCHMARK_STRATEGY.md)) et audit des documents ([docs/research/AUDIT_BENCHMARK_V1.md](docs/research/AUDIT_BENCHMARK_V1.md)) |
| 0.15 | 2026-12-03 | F-40 : signatures connues (RTF, XML et SVG, HTML, WebVTT, SRT) testées avant le repli sur le texte, réservé aux extensions `.txt` et `.md`. F-39 : une slide compte comme une page (100 au plus), slides sans texte dans le plafond de pages à OCRiser. F-6 : le HTML collé dans le champ texte passe par l'extracteur, avec l'avertissement `html_converted`. Q-4 : politique de licences du jeu d'évaluation (CC0, CC BY, domaine public, Licence Ouverte 1.0 et 2.0, CC BY-SA pour des données seulement). | Décisions de l'auteur sur les questions du corpus et du benchmark (2026-12-03) |
| 0.16 | 2026-12-03 | N-2 : la référence d'annotation est faite par des modèles, sans annotation humaine : Claude avec un raisonnement poussé et Mistral Large (autre famille) annotent les 220 questions, les désaccords sur le verdict sont arbitrés et marqués de confiance basse, et le score de Claude sur des questions publiques corrigées par des humains (Belebele) mesure sa fiabilité. N-3, D7 et les métriques du vérifieur et du juge parlent de référence d'annotation. | Décision de l'auteur (2026-12-03) : l'annotation humaine demandait trop de temps ; un modèle de raisonnement poussé sert de référence pour voir ce que ratent les modèles de production |
| 0.17 | 2026-12-04 | F-13(b) : une option que le vérifieur ne peut pas trancher ne rejette plus la question à elle seule ; un solveur à l'aveugle d'une troisième famille, qui ne voit pas la clé, doit ne trouver aucune autre option défendable. F-13(f) : énoncés inversés interdits. N-3 et §10 : l'accord ≥ 85 % et le rappel du vérifieur deviennent sensibilité ≥ 0,80 et spécificité ≥ 0,90, publiées avec intervalles, pour le juge et le vérifieur ; la référence n'a que 12 défauts, les défauts plantés complètent. D7 : famille du solveur. | Décisions de l'auteur du 2026-12-03 sur `evals/results/UNDETERMINED.md` : un accord global masque les défauts manqués quand ils sont rares ; les options indéterminables rejetaient des questions saines |
| 0.18 | 2026-12-04 | N-3 : juge d'évaluation mesuré contre la référence d'annotation ; seuil atteint pour la clé exacte et la fidélité, les trois critères pédagogiques restent indicatifs (§10.1). La clé exacte du juge suit la définition du §10.1 : une mauvaise réponse que le document ne permet pas de trancher n'est plus comptée comme un défaut. | Calibrage du 2026-12-04 (`evals/results/bench-v1/JUDGE_CALIBRATION.md`) : avec l'ancienne règle, le juge accusait à tort 15 à 20 % des questions saines, toujours sur ces options ; la référence ne couvre pas les critères pédagogiques |
| 0.19 | 2026-12-04 | N-17 : exactement une trace par génération, et rien d'autre par défaut. Les outils de mesure en ligne de commande (évaluations, benchmark, rejeux) ne tracent plus que sur demande, `--langsmith` : en novembre, leurs appels isolés faisaient 98 % des traces et ont épuisé le quota gratuit le 2 décembre, si bien que plus aucun quiz n'était tracé. N-4 : plus d'expérience LangSmith, le rapport versionné dans le repo suffit (décision de l'auteur). |
| 0.20 | 2026-12-04 | F-35 livrée : les pages PDF sans texte exploitable sont lues par un modèle de vision. F-2 : la 422 `pdf_no_text_layer` ne vient plus que si l'OCR est désactivé, ne lit rien ou échoue, et son message le dit. F-4 : plafond de 30 pages à OCRiser, 413 avant tout appel de modèle. F-35 : erreurs de caractères, coût et latence mesurés sur des pages réelles ; transcription douteuse rejetée et retentée une fois ; 422 quand l'OCR perd plus de la moitié des pages qui portent du texte. | Implémentation de F-35 et mesure du 2026-12-04 (`evals/results/OCR.md`) : sur des pages de livres, le coût par page vaut environ trois fois l'estimation faite sur des pages synthétiques peu denses ; étude des projets open source (`docs/research/INGESTION_OSS.md`, R1) |
| 0.21 | 2026-12-04 | F-38 : la comparaison de modèles passe par le banc qualité, un run par configuration candidate comparé à la référence avec son intervalle ; la commande dédiée et les suites d'évaluation `mini`, `fiction` et `long`, dont les documents sont dans le banc, sont retirées. Les deux outils de mesure s'appellent désormais « banc qualité » (les quiz) et « banc lecture » (les fichiers). | Décision du 2026-12-04 : trois noms (« suites figées », « benchmark », « corpus de test ») brouillaient ce que chaque outil mesure (DESIGN 0.28, C-37). |
| 0.22 | 2026-12-04 | F-26 précise ce que le rapport dit d'un coût incomplet (appel coupé par un délai) ou estimé (revue du projet, #23). §12 : les questions tranchées (Q-2, Q-3, Q-4, Q-5, Q-10) sortent du tableau des questions ouvertes, avec leur réponse. |
| 0.23 | 2026-12-04 | F-40 livrée : les fichiers Markdown et texte sont acceptés en upload. L'extension `.markdown` s'ajoute à `.md` et `.txt` ; un fichier texte vide reçoit une 422 `document_too_short` plutôt qu'une 415. | Implémentation de F-40 ; cas du fichier vide laissé « à trancher » par le corpus de test |
| 0.24 | 2026-12-04 | F-39 livrée : les documents Word et les présentations PowerPoint sont acceptés en upload. Une slide sans texte qui montre des images est lue par OCR (bibliothèque d'images Pillow, accord de l'auteur du 2026-12-04) ; une slide sans rien de lisible est ignorée et signalée. Nouvelle 422 `no_text_detected` quand aucune slide n'a de texte, 422 `document_unreadable` pour un fichier abîmé ou refusé pour sécurité ; modèles et diaporamas reçoivent une 415 qui demande un `.docx` ou un `.pptx`. N-14 : les objets OLE et les relations externes sont ignorés plutôt que refusés, puisqu'ils ne sont jamais ouverts ni suivis. | Implémentation de F-39 (DESIGN 0.33, C-40) |
| 0.25 | 2026-12-04 | F-36 livrée : les images de texte PNG, JPEG et WebP sont acceptées en upload et lues par l'OCR de F-35, une image valant une page. Plafonds fixés : 20 Mo et 50 millions de pixels. Image sans texte lisible : 422 `no_text_detected` ; image abîmée : 422 `document_unreadable` ; GIF, TIFF et BMP refusés en 415 avec le conseil d'envoyer un PNG ou un JPEG. | Implémentation de F-36 (DESIGN 0.34, C-41) |
| 0.26 | 2026-12-04 | F-6 livrée : un quiz depuis une page web, par son adresse. Plafonds fixés (5 Mo, 10 s, 3 redirections, ports 80 et 443, pas de retour vers `http`) ; une adresse qui mène à un PDF reçoit une 415 qui invite à l'envoyer en upload ; les pages construites par JavaScript ne sont pas lues en v1, avec un message qui dit quoi faire. Le HTML collé dans le champ texte est converti (`html_converted`). N-14 et Phase 4 : pare-feu de sortie exigé avant l'ouverture publique. | Décisions de l'auteur du 2026-12-04 sur la proposition [URL_PROPOSAL.md](docs/research/URL_PROPOSAL.md) ; implémentation de F-6 (DESIGN 0.35, C-42) |
| 0.27 | 2026-12-04 | F-41 livrée : sous-titres SRT et WebVTT, livres EPUB, documents et présentations OpenDocument (ODT, ODP) acceptés en upload. Les citations gagnent deux champs facultatifs : `timestamp` (horodatage dans une vidéo) et `chapter` (chapitre d'un livre). Une diapositive ODP qui ne montre qu'une image est ignorée et signalée, sans OCR *(choix par défaut)*. Livre sous DRM et fichier protégé par mot de passe : 422 `document_unreadable` ; macros, modèles et tableurs OpenDocument : 415. F-3 : horodatage et chapitre comme localisations. §13 : F-41 avancée de la phase 5 à la phase 3. | Priorité de l'auteur du 2026-12-04 (formats d'abord) ; implémentation de F-41 (DESIGN 0.39, C-46) |
| 0.28 | 2026-12-07 | Niveaux de difficulté vérifiables (F-10, décision déléguée à Claude). Les trois niveaux sont définis par ce que l'élève doit faire : facile = reconnaître un fait qu'une phrase énonce (« reconnaissance » remplace « rappel », « une phrase d'un passage » remplace « un seul passage ») ; moyen = comprendre ou appliquer un passage ; difficile = combiner des faits de deux passages distincts. Une zone ciblée sans deux passages distincts reçoit des questions moyennes à la place des difficiles, avec l'avertissement `hard_as_medium`. Q-13 tranchée. D15 : des questions sur le contenu important du document, sans test de devinabilité pendant la génération. | Phase qualité, niveaux moyen et difficile (`docs/research/DIFFICULTY_LEVELS.md`) |
| 0.29 | 2026-12-07 | Deux questions ouvertes après la mesure des niveaux de difficulté : Q-15 (une question difficile cite deux passages distincts, mais un seul suffit le plus souvent à choisir la bonne réponse) et Q-16 (un générateur par niveau, écarté tant qu'un modèle fort coûte plus que la borne de 0,005 € la question). | Mesures du 2026-12-07 (`docs/research/DIFFICULTY_LEVELS.md`, §6.6 et §7) |
| 0.30 | 2026-12-07 | Q-15 : troisième correction essayée, la grille des mauvaises réponses construite dans une sortie structurée ; elle ne rend pas les questions plus difficiles et coûte plus : réglage éteint, la question reste ouverte. | Mesure du 2026-12-07 (`docs/research/DIFFICULTY_LEVELS.md`, §7.7) |
| 0.next | 2026-12-07 | F-31 : le masquage du texte des documents dans les traces est activé par défaut ; le texte complet devient l'option. Le dépôt sera public, et chacun peut activer le traçage vers son propre compte. |
