# OCR des pages PDF sans texte et des images : choix du modèle et mesures (2026-12-04)

> **État au 2026-12-04** : à jour — décrit l'OCR en production (DESIGN C-36, et C-41 pour les images envoyées) : modèle, qualité, coût par page, plafonds. Le point 3 reste à faire : aucune référence du banc qualité n'a encore été mesurée sur le texte lu avec l'OCR.

## En bref

- **Ce qui change pour le produit.** Un PDF scanné, ou dont certaines pages n'ont pas de texte exploitable (texte dessiné en formes, image, couche OCR ratée), donne maintenant un quiz. Avant, ces pages étaient ignorées, et un PDF entièrement scanné finissait en erreur 422. Les pages qui ont déjà un bon texte ne passent jamais par l'OCR : elles ne coûtent rien de plus.
- **Modèle retenu : Gemini 3.1 Flash Lite** (`google/gemini-3.1-flash-lite`), le seul des cinq modèles essayés qui lit toutes les pages, couchées ou photographiées comprises, sans échec ni page de texte courant au-dessus de 3 % d'erreurs.
- **Qualité.** Sur 13 pages de livres anciens imprimés, relues par les bénévoles de Wikisource, il se trompe sur 0,6 % des caractères, et toutes les pages restent sous l'objectif de 3 %. Les pages à formules, tableaux ou légendes de figures montent à 4 ou 5 %, surtout parce que leur mise en forme diffère de la relecture de référence, pas parce que des mots sont faux. Sur 28 pages de cours scannées artificiellement (photocopie, page de travers, basse résolution, page couchée ou à l'envers, photo de téléphone), l'erreur est de 0,2 %.
- **Coût : environ 0,0015 $ par page**, soit environ 0,045 $ pour les 30 pages du plafond. C'est trois fois l'estimation de l'étude des formats (0,0005 $), faite sur des pages synthétiques peu remplies : sur une vraie page de livre, le modèle écrit beaucoup plus de texte, et c'est le texte écrit qui coûte.
- **Temps : 2 à 3 s par page, environ 12 s pour 30 pages**, rendu des images compris, avec 10 pages lues en même temps. Cela tient largement dans le budget de 25 s réservé à l'OCR, sur les 120 s d'une requête.
- **Quiz complets.** Quatre PDF à pages scannées ou vectorisées ont donné chacun 10 questions sur 10, toutes leurs citations des pages OCRisées se résolvent. Sur 30 pages scannées, le quiz coûte 0,065 $, dont 0,043 $ d'OCR (66 %) ; sur 1 à 4 pages, l'OCR pèse 6 à 20 % du coût.
- **Un piège trouvé et corrigé.** Sans limite de longueur, le modèle se mettait parfois à répéter sans fin les points de suite d'une table des matières (« Préface ........ 7 »). Deux pages sur 19 n'ont jamais rendu de réponse et ont pu être facturées jusqu'au bout. Le prompt demande maintenant d'écrire ces points « ... », et chaque page est limitée à 8 000 jetons écrits. Les deux pages passent maintenant en moins de 2 s.
- **Plus robuste, d'après l'étude des outils open source.** Une transcription coupée, vide alors que la page porte du texte, ou qui boucle est maintenant refusée et relue une fois ; une page que le modèle voit couchée est remise à l'endroit et relue ; si plus de la moitié des pages qui portent du texte sont perdues, la requête échoue avec un message clair au lieu de livrer un quiz sur un bout du document. Mesuré à nouveau : même qualité, aucun échec, deux pages relues à l'endroit, pour 0,0001 $ de plus par page.
- **Images envoyées (F-36, section dédiée plus bas).** Une photo ou une capture PNG, JPEG ou WebP se lit comme une page PDF : 0,6 % d'erreurs sur le texte courant, 0,0015 $ par image. Une petite image est agrandie à 1 754 pixels : gardée à sa taille, une page dactylographiée dense perdait un tiers de son texte.
- **Taille des images : 1 754 pixels sur le plus grand côté** (une page A4 à 150 dpi), quel que soit le format du papier. 1 288 pixels, la taille d'un outil open source de référence, ne coûte pas moins avec Gemini et lit moins bien une page de formules.

### Ce que Baptiste doit décider

1. **Garder Gemini 3.1 Flash Lite comme modèle d'OCR par défaut** (recommandé). L'alternative est Claude Haiku 5.5, un tiers moins cher (0,001 $ par page) et aussi exact sur les pages qu'il lit, mais il échoue à chaque fois sur une page de l'Encyclopédie de Diderot, sans raison visible : pour un utilisateur, ce serait une page perdue dans son quiz.
2. **Au-delà de 30 pages sans texte, refuser la requête (413) plutôt que lire les 30 premières** (recommandé, c'est le comportement livré). Lire seulement le début d'un livre scanné donnerait un quiz sur une partie du document sans que l'utilisateur le sache. Le message d'erreur dit combien de pages sont en cause et quoi envoyer à la place.
3. **Refaire une référence du benchmark quand une décision de qualité en aura besoin** (environ 0,55 $ pour le jeu `dev`). Trois documents du benchmark ont maintenant des pages lues par OCR (un dans `dev`, deux dans `test`) : le texte lu change, et un run d'avant ce changement ne se compare pas à un run d'après. La commande de comparaison (`quiztonic quality compare`) ne le bloque pas toute seule : elle ne refuse que deux runs qui ont chacun enregistré le texte qu'ils ont lu (`pins.ingestion`, depuis DESIGN 0.25). Aucun run enregistré ne l'a fait : face à eux, elle avertit seulement (« Texte lu non vérifié ») et calcule quand même l'écart.
4. **Garder le seuil « plus de la moitié des pages perdues → erreur »** (recommandé, choix par défaut). Il n'a jamais été atteint dans les mesures, où aucune page n'a échoué ; il sera à revoir si des utilisateurs le rencontrent.

## Méthode

La commande `quiztonic ocr-check` (DESIGN §15) mesure l'OCR **par le chemin du produit** : même choix des pages, même rendu, même prompt, même budget de temps, même parallélisme et même plafond de sortie que l'API. Elle ne passe pas par le cache des réponses, puisque la latence fait partie de la mesure, et aucune trace LangSmith n'est envoyée.

**Pages mesurées (47 pages lues par OCR, plus 2 pages à bon texte gardées telles quelles) :**

| Groupe | Pages | Contenu | Vérité |
|---|---|---|---|
| Wikisource, texte courant | 13 | pages de livres et revues imprimés de 1751 à 1911, en français et en anglais | transcription relue par les bénévoles de Wikisource (composant `components/ocr/` du benchmark figé) |
| Wikisource, formules, tableaux, figure | 6 | mécanique céleste, calcul différentiel, statistiques, errata en tableau, planche de photos légendées | idem |
| Scans générés | 28 | 7 PDF du corpus : photocopie, page de travers, basse résolution, pages couchées et à l'envers, photo de téléphone, vrai scan avec une couche OCR ratée, PDF mixte texte et scan, et un PDF à texte vectorisé tiré d'un texte de la suite `mini` | texte source du document |
| Latence | 30 | les 30 premières pages d'un document scanné de 31 pages | aucune (temps et coût seulement) |

Toutes ces pages viennent du corpus du projet, sous licences ouvertes (domaine public, CC BY, CC BY-SA pour les données). Aucun document personnel n'a été envoyé.

**Le taux d'erreur sur les caractères (CER)** est la distance d'édition entre la transcription et la vérité, divisée par la longueur de la vérité. Les deux textes passent d'abord par la normalisation du produit, puis la casse, les espaces, les barres de tableau et les points de suite sont mis de côté : ce sont des conventions de mise en forme (petites capitales, espaces avant les deux-points, en-têtes courants), pas des erreurs de lecture. Les lettres, les accents et la ponctuation comptent. Une page en échec compte pour 100 %.

## Comparaison des modèles

Premier passage, avant les changements de robustesse : même prompt (`ocr.md`, version `e6b946a4af75`), même plafond de 8 000 jetons, rendu à 150 dpi, 10 pages en parallèle, budget de 25 s par document, température 0, un seul appel par page.

| Modèle | Prix ($/M jetons, entrée / sortie) | CER, texte courant (13 pages) | CER, formules et tableaux (6) | CER, scans générés (28) | Pages en échec (sur 45) | Coût par page | Durée médiane d'une page | Dépense |
|---|---|---|---|---|---|---|---|---|
| **`google/gemini-3.1-flash-lite`** | 0,25 / 1,50 | **0,6 %** (13/13 sous 3 %) | 4,0 % | **0,2 %** (28/28) | **0** | 0,0014 $ | **2,6 s** | 0,063 $ |
| `anthropic/claude-haiku-5.5` | 0,10 / 0,50 | 11,5 % ; 0,3 % sur les pages lues | 3,7 % | 0,9 % ; 0,2 % sur les pages lues | 2 (la même image deux fois) | 0,0010 $ | 3,6 s | 0,043 $ |
| `mistralai/mistral-small-2603` | 0,15 / 0,60 | 1,2 % (10/13) | 5,4 % | 2,9 % (26/28) | 0 | 0,0007 $ | 3,8 s | 0,033 $ |
| `qwen/qwen3-vl-30b-a3b-instruct` | 0,15 / 0,60 | 70 % ; 0,3 % sur les pages lues | 76 % | 46 % | 22 | 0,0007 $ | 17 s | 0,017 $ |
| `openai/gpt-5.4-nano` (sans raisonnement) | 0,20 / 1,25 | 4,2 % (10/13) | 20 % | 14 % (22/28) | 0 | 0,0015 $ | 4,9 s | 0,066 $ |

Ce que montre chaque modèle :

- **Gemini 3.1 Flash Lite** lit tout, y compris les pages couchées ou à l'envers et la photo de téléphone, sans un échec. Ses pages au-dessus de 3 % sont des pages à formules ou tableaux (la mise en forme du LaTeX ou des colonnes diffère de la relecture) et la planche de photos : elle n'a que 115 caractères de légendes, si bien que trois mots placés autrement font 24 %. Les autres modèles obtiennent exactement le même score sur cette page.
- **Claude Haiku 5.5** est aussi exact sur ce qu'il lit et moins cher, mais la page 7 du tome 1 de l'Encyclopédie (et la même image dans le PDF « sandwich ») s'arrête à chaque essai sur une erreur du fournisseur après environ 500 jetons. Il met aussi 6 à 12 s sur chaque page couchée.
- **Mistral Small** est le moins cher, mais il lit mal une page couchée (61 % d'erreurs) et la troisième page de la photo de téléphone (10 %), et trois pages de texte courant dépassent 3 %.
- **Qwen3-VL 30B** est exact sur ce qu'il lit, mais le fournisseur qui le sert est trop lent : la moitié des pages dépassent le budget de 25 s. Il est hors jeu pour une API synchrone.
- **GPT-5.4 nano**, sans raisonnement, ne rate aucune page mais lit mal : les quatre pages couchées ou à l'envers sont illisibles (77 à 106 % d'erreurs), une page de calcul différentiel est presque entièrement fausse, et une page de l'Encyclopédie dépasse 20 %. Il coûte autant que Gemini et met deux fois plus de temps. Avec la relecture à l'endroit ajoutée ensuite (section suivante), trois des quatre pages couchées deviennent lisibles, mais la quatrième reste à 69 %, et chaque page couchée coûte alors deux appels et 7 à 11 s.

Le moteur `mistral-ocr` du plugin PDF d'OpenRouter reste le témoin de l'étude des formats (environ 0,002 $ par page, C-24) ; il n'a pas été relancé ici.

### La boucle de répétition

Le premier passage de Gemini (prompt `a1538c8da581`, sans plafond de sortie, rapport `2026-12-04_ocr_google-gemini-3.1-flash-lite_150dpi_pa1538c_wikisource-synthetic`) a laissé deux pages sans réponse au bout des 25 s : la table des matières des *Fleurs du mal* (1861) et celle de la *Richesse des nations*. Relancées seules, sans limite de temps, elles n'avaient toujours rien rendu au bout de 120 s : le modèle recopiait les points de suite sans fin. Un tel appel peut être facturé jusqu'à la limite de sortie du modèle, même après que le produit a abandonné la page.

Deux corrections, dans le commit `6a7797f` :

- le prompt demande d'écrire un point de suite « ... » et de ne jamais répéter un caractère ou un mot plus de trois fois de suite ;
- chaque appel est limité à 8 000 jetons écrits (`QUIZTONIC_OCR__MAX_OUTPUT_TOKENS`), largement au-dessus de ce qu'écrit la page la plus dense mesurée.

Avec la version `e6b946a4af75` du prompt, les deux pages sont lues en 1,6 et 1,7 s, sous 3 % d'erreurs.

## Robustesse (seconde version, après l'étude des outils open source)

L'étude des outils d'ingestion open source ([`docs/research/INGESTION_OSS.md`](../../docs/research/INGESTION_OSS.md), recommandations R1 et R2, et la section 3.11 sur olmOCR) proposait plusieurs garde-fous. Ce qui a été repris, en idée seulement, sans code tiers ni dépendance :

- **Refuser une transcription suspecte** : réponse coupée (raison de fin autre que `stop`), vide alors que l'audit de la page voyait du texte, ou qui répète la même ligne ou le même groupe de caractères en boucle.
- **Une seule seconde chance** par page, dans le même budget de 25 s : température 0,3 après une mauvaise réponse, même température après une panne passagère du fournisseur (429, 5xx, pas de réponse) ; jamais après une autre erreur 4xx, qui se reproduirait.
- **En-tête de la réponse** : le modèle dit d'abord si la page porte du texte et si elle est tournée (0, 90, 180 ou 270 degrés). Une page vue tournée est remise à l'endroit et relue ; la relecture n'est gardée que si le modèle la voit alors droite.
- **Rendu par le plus grand côté** plutôt qu'en dpi, pour qu'une affiche A2 ne produise pas une image énorme.
- **Erreur claire quand trop de pages sont perdues** : au-delà de la moitié des pages qui portent du texte, un 422 nomme les pages en cause.
- **Deux nouveaux signes de mauvaise couche texte** dans l'audit des pages : les marques `(cid:N)` d'une police sans table de caractères, et le « bruit de scan » (une suite de signes sans aucun mot lisible).

Mesures, même jeu de 47 pages, Gemini 3.1 Flash Lite, prompt `6a881ea02aa2` (avec l'en-tête) :

| Passage | Texte courant (13 pages) | Formules et tableaux (6) | Scans générés (28) | Échecs | Seconds appels | Coût par page | Durée médiane / p95 |
|---|---|---|---|---|---|---|---|
| Premier passage (150 dpi, sans en-tête) | 0,6 % | 4,0 % | 0,2 % | 0 | — | 0,0014 $ | 2,6 s / — |
| **1 754 pixels** (retenu) | **0,6 %** | 4,5 % | **0,2 %** | 0 | 2 | 0,0015 $ | 2,6 s / 5,9 s |
| 1 288 pixels | 0,6 % | 4,9 % | 0,2 % | 0 | 2 | 0,0015 $ | 2,6 s / 7,9 s |

- **Les deux seconds appels** sont les pages à l'envers et couchées du PDF scanné de travers : Gemini les lisait déjà correctement, il les relit à l'endroit sans perte (0 % d'erreurs).
- **Pourquoi 1 754 pixels.** Le coût est le même aux deux tailles : Gemini compte les jetons d'une image à résolution fixe, une image plus petite ne fait rien économiser. Le texte courant est lu aussi bien. Sur les pages de formules, une page de calcul différentiel passe de 4,5 % à 11,7 % d'erreurs à 1 288 pixels, sans doute parce que les indices et exposants deviennent trop petits. Une page de tableau varie d'un passage à l'autre (6,4 %, 10,6 %, 5,4 %) sans lien avec la taille. 1 754 pixels est aussi la taille du premier passage (une page A4 à 150 dpi), ce qui garde les mesures comparables. Un modèle facturé selon la taille de l'image (par tuiles) pourrait justifier une taille plus petite : à mesurer si le modèle change.
- **GPT-5.4 nano** relu sur le seul PDF de travers : trois pages couchées sur quatre passent de 77–106 % à moins de 0,1 % d'erreurs ; la page à 270 degrés reste à 69 %. Il reste écarté.

Écartés, avec leur raison :

- **Jusqu'à 8 essais à température croissante** (olmOCR) : une API synchrone n'a le temps que d'un second appel dans les 25 s.
- **Compter le seuil d'échec sur les seules pages OCRisées** : un cours de 40 pages dont deux figures n'ont pas été lues échouerait. Le seuil porte sur les pages qui portent du texte.
- **Un seuil d'envoi à l'OCR plus haut que celui de l'avertissement** : l'OCR lit à 0,6 % d'erreurs, mieux qu'une couche qui a perdu 1 % de ses caractères ; un seul seuil de 1 % suffit, et aucune page du corpus n'en approche.
- **La langue dans l'en-tête** : la langue est détectée sur tout le texte du document ; une langue par page ne servirait à rien.
- **Encadrer le texte des pages par une balise tirée de son empreinte** (R1, point 7) : le prompt d'OCR ne contient pas de texte à encadrer (la page est une image). Durcir les balises des prompts de génération et de vérification change ce que lisent ces modèles et demande une mesure du benchmark : c'est une suite.
- **Une liste d'état par page dans le rapport** (R4) : hors de ce chantier, laissée en suite.

## Latence sur 30 pages

Deux passages sur les 30 premières pages d'un document scanné de 31 pages (`gen-fr-pdf-31-scanned-pages`) :

| Passage | Rendu des 30 images | Phase OCR (10 pages à la fois) | Durée médiane d'une page | p95 | Coût |
|---|---|---|---|---|---|
| 1 | 1,6 s | 10,5 s | 2,7 s | 3,8 s | 0,043 $ |
| 2 | 1,8 s | 11,0 s | 3,0 s | 3,8 s | 0,043 $ |

L'OCR du plus gros document accepté prend donc environ 12 s sur les 120 s de l'échéance, et la moitié du budget OCR de 25 s. Lire les 30 pages d'un coup plutôt que 10 par 10 ferait gagner quelques secondes, au prix d'un risque de limitation de débit chez le fournisseur : le réglage reste à 10.

## Quiz complets

Quatre PDF, 10 questions demandées, génération `anthropic/claude-haiku-5.5`, vérification `openai/gpt-oss-120b`, échéance 120 s (rapport `2026-12-04_ocr-quiz_google-gemini-3.1-flash-lite`, dépense 0,14 $) :

| Document | Livrées | Latence | Pages OCR | Citations sur des pages OCR | Coût du quiz | dont OCR |
|---|---|---|---|---|---|---|
| photocopie scannée, 4 pages | 10/10 | 88 s | 4 | 14/14 | 0,026 $ | 0,005 $ (20 %) |
| PDF mixte texte et scan, 3 pages | 10/10 | 47 s | 1 | 3/16 | 0,021 $ | 0,001 $ (6 %) |
| texte vectorisé, 3 pages | 10/10 | 63 s | 3 | 16/16 | 0,028 $ | 0,004 $ (16 %) |
| 30 pages scannées | 10/10 | 49 s | 30 | 15/15 | 0,065 $ | 0,043 $ (66 %) |

Aucune page en échec, aucun avertissement. La latence vient surtout de la génération et de la vérification, pas de l'OCR.

## Images envoyées (F-36)

Une image PNG, JPEG ou WebP envoyée passe par la même chaîne qu'une page PDF sans texte : une image vaut une page, lue par le même modèle avec le même prompt. Le jeu `images` d'`ocr-check` envoie 28 images du corpus telles qu'un utilisateur les enverrait :

- les 19 pages Wikisource en JPEG, sans PDF autour (décodées et mises à la taille par Pillow, pas rendues par PDFium) ;
- trois conversions de ces pages : WebP, PNG en niveaux de gris, et une photo enregistrée couchée avec son orientation EXIF, comme le fait un téléphone ;
- deux captures d'écran générées (un cours de Python, un texte qui contient une injection) et une page blanche ;
- trois images de Wikimedia Commons sans vérité de référence (deux tableaux noirs écrits à la main, une capture de page Wikipédia), mesurées seulement en temps et en coût.

Résultat (rapport `2026-12-04_ocr_google-gemini-3.1-flash-lite_1754px_p6a881e_images-2`, dépense 0,039 $) :

| Groupe | Images | Erreurs (CER) | Images ≤ 3 % | Coût par image | Durée médiane |
|---|---|---|---|---|---|
| Pages Wikisource et leurs conversions, texte courant | 16 | 0,6 % | 16/16 | 0,0015 $ | 2,0 s |
| Pages Wikisource, formules, tableaux, figure | 6 | 5,2 % | 1/6 | 0,0016 $ | 2,5 s |
| Captures d'écran | 2 | 0,0 % | 2/2 | 0,0014 $ | 2,4 s |

- **Comme en PDF.** Les mêmes pages, enveloppées dans un PDF, donnaient 0,6 % sur le texte courant et 4,5 % sur les formules et tableaux (l'écart sur les formules vient d'une page de calcul différentiel déjà instable, 4,5 % à 11,7 % selon la taille, voir C-36).
- **Photo couchée** : remise droite par l'orientation EXIF avant l'OCR, lue à 0,4 %, comme la page droite. **WebP et PNG gris** : lus comme le JPEG d'origine.
- **Page blanche** : le modèle répond qu'il n'y a pas de texte ; le produit renvoie alors une 422 `no_text_detected`.
- **Tableaux noirs** : les formules manuscrites d'un cours de cryptographie sont lues (environ 300 caractères) ; le tableau en espagnol ne porte que « TECNOLOGIA 2 », trop court pour un quiz (422 `document_too_short`).
- **Aucun échec, aucune seconde chance** : 2 s par image en médiane, loin du budget de 25 s de l'OCR.

**Taille de l'image : agrandie à 1 754 pixels, pas gardée telle quelle.** La première version gardait une image plus petite que 1 754 pixels à sa taille, pour ne pas payer de jetons d'image sans détail en plus. Sur une page dactylographiée dense (1 280 × 1 663 pixels, une liste d'errata de 6 500 caractères), le modèle a sauté un tiers du texte, en silence, et exactement de la même façon sur trois relectures (température 0 : le modèle est déterministe). La même page passée en PDF est lue en entier, rendue à 1 663 pixels (0,7 %) comme à 1 754 (0,9 %) : ce n'est donc pas la taille elle-même, mais la page est fragile et la chaîne a été mesurée à 1 754 pixels. Agrandie à 1 754 pixels, l'image est lue à 0,8 %, et deux autres petites images s'améliorent ou restent égales (un poème de Baudelaire passe de 5,3 % à 1,7 %). Gemini facture une image au même prix quelle que soit sa taille : l'agrandir ne coûte rien (0,0015 $ par image dans les deux versions). Rapport de la première version : `…_images` ; relectures et contrôle en PDF à 1 663 pixels : non versionnés, 0,017 $.

**Limite.** Une omission silencieuse reste possible sur une page dense, quelle que soit la taille : rien ne la détecte aujourd'hui, ni pour une image ni pour une page PDF. Comparer la longueur de la transcription à la quantité d'encre de la page serait une piste (suite possible).

## Limites

- **Peu de pages réelles difficiles.** Les 19 pages de Wikisource sont des imprimés propres. Les scans difficiles (travers, basse résolution, photo) sont générés à partir de pages nettes : ils testent la robustesse aux défauts d'image, pas une vraie photo de cours manuscrite ou mal éclairée. L'écriture manuscrite n'est pas mesurée.
- **Une seule mesure par modèle.** Les écarts de CER entre modèles sur le texte courant (0,3 % à 1,2 %) sont petits ; ce sont les échecs, les pages couchées et le temps de réponse qui départagent, pas la deuxième décimale.
- **Le coût par page dépend du remplissage.** Une page de cours aérée coûte environ 0,001 $, une page dense d'encyclopédie jusqu'à 0,004 $.
- **Une page n'a droit qu'à une seconde chance.** Si la relecture échoue aussi, la page est perdue et le rapport la nomme ; au-delà de la moitié des pages perdues, la requête échoue.
- **Les détecteurs de mauvaise couche texte n'ont pas de cas positif dans le corpus.** Les marques `(cid:N)` et le « bruit de scan » ne déclenchent sur aucune page du corpus actuel (le pire taux de caractères perdus est 0,47 %, sous le seuil de 1 %) : ils sont testés sur des exemples construits, pas sur de vrais PDF ratés.
- **Les traces LangSmith d'un quiz OCRisé contiennent les images des pages**, comme elles contiennent déjà le texte des documents : environ 1 Mo par page.

## Suites possibles

- Donner dans le rapport de génération l'état de chaque page (lue par le texte, lue par OCR, relue, perdue, et pourquoi) : recommandation R4 de l'étude open source.
- Durcir les balises qui entourent les passages dans les prompts de génération et de vérification, avec un identifiant tiré de l'empreinte du texte (R1, point 7) : demande un run `smoke` puis un run `dev` du benchmark (environ 0,6 $).
- Trouver de vrais PDF à couche texte ratée (marques `(cid:N)`, bruit de scan) sous licence ouverte, pour calibrer les deux détecteurs sur autre chose que des exemples construits.
- Détecter une transcription anormalement courte pour la quantité d'encre de la page (omission silencieuse d'un bloc, vue sur une image dense, F-36).

## Reproduire

```bash
make corpus
LANGSMITH_TRACING=false uv run --env-file .env quiztonic ocr-check --budget-usd 0.09
LANGSMITH_TRACING=false uv run --env-file .env quiztonic ocr-check --budget-usd 0.09 --side-px 1288
LANGSMITH_TRACING=false uv run --env-file .env quiztonic ocr-check --budget-usd 0.06 --set latency
LANGSMITH_TRACING=false uv run --env-file .env quiztonic ocr-check --budget-usd 0.05 --model anthropic/claude-haiku-5.5
LANGSMITH_TRACING=false uv run --env-file .env quiztonic ocr-check --budget-usd 0.10 --set images
```

Rapports bruts, une page par ligne avec sa transcription : `evals/results/ocr/`.
