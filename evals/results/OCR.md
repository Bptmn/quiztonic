# OCR des pages PDF sans texte : choix du modèle et mesures (2026-12-04)

## En bref

- **Ce qui change pour le produit.** Un PDF scanné, ou dont certaines pages n'ont pas de texte exploitable (texte dessiné en formes, image, couche OCR ratée), donne maintenant un quiz. Avant, ces pages étaient ignorées, et un PDF entièrement scanné finissait en erreur 422. Les pages qui ont déjà un bon texte ne passent jamais par l'OCR : elles ne coûtent rien de plus.
- **Modèle retenu : Gemini 3.1 Flash Lite** (`google/gemini-3.1-flash-lite`), le seul des cinq modèles essayés qui lit toutes les pages, couchées ou photographiées comprises, sans échec ni page de texte courant au-dessus de 3 % d'erreurs.
- **Qualité.** Sur 13 pages de livres anciens imprimés, relues par les bénévoles de Wikisource, il se trompe sur 0,6 % des caractères, et toutes les pages restent sous l'objectif de 3 %. Les pages à formules, tableaux ou légendes de figures montent à 4 %, surtout parce que leur mise en forme diffère de la relecture de référence, pas parce que des mots sont faux. Sur 28 pages de cours scannées artificiellement (photocopie, page de travers, basse résolution, page couchée ou à l'envers, photo de téléphone), l'erreur est de 0,2 %.
- **Coût : environ 0,0014 $ par page**, soit environ 0,04 $ pour les 30 pages du plafond. C'est trois fois l'estimation de l'étude des formats (0,0005 $), faite sur des pages synthétiques peu remplies : sur une vraie page de livre, le modèle écrit beaucoup plus de texte, et c'est le texte écrit qui coûte.
- **Temps : 2 à 3 s par page, environ 12 s pour 30 pages**, rendu des images compris, avec 10 pages lues en même temps. Cela tient largement dans le budget de 25 s réservé à l'OCR, sur les 120 s d'une requête.
- **Quiz complets.** Quatre PDF à pages scannées ou vectorisées ont donné chacun 10 questions sur 10, toutes leurs citations des pages OCRisées se résolvent. Sur 30 pages scannées, le quiz coûte 0,065 $, dont 0,043 $ d'OCR (66 %) ; sur 1 à 4 pages, l'OCR pèse 6 à 20 % du coût.
- **Un piège trouvé et corrigé.** Sans limite de longueur, le modèle se mettait parfois à répéter sans fin les points de suite d'une table des matières (« Préface ........ 7 »). Deux pages sur 19 n'ont jamais rendu de réponse et ont pu être facturées jusqu'au bout. Le prompt demande maintenant d'écrire ces points « ... », et chaque page est limitée à 8 000 jetons écrits. Les deux pages passent maintenant en moins de 2 s.

### Ce que Baptiste doit décider

1. **Garder Gemini 3.1 Flash Lite comme modèle d'OCR par défaut** (recommandé). L'alternative est Claude Haiku 5.5, un tiers moins cher (0,001 $ par page) et aussi exact sur les pages qu'il lit, mais il échoue à chaque fois sur une page de l'Encyclopédie de Diderot, sans raison visible : pour un utilisateur, ce serait une page perdue dans son quiz.
2. **Au-delà de 30 pages sans texte, refuser la requête (413) plutôt que lire les 30 premières** (recommandé, c'est le comportement livré). Lire seulement le début d'un livre scanné donnerait un quiz sur une partie du document sans que l'utilisateur le sache. Le message d'erreur dit combien de pages sont en cause et quoi envoyer à la place.
3. **Refaire une référence du benchmark quand une décision de qualité en aura besoin** (environ 0,55 $ pour le jeu `dev`). Trois documents du benchmark ont maintenant des pages lues par OCR (un dans `dev`, deux dans `test`) : le texte lu change, et la commande de comparaison refusera, à raison, de comparer un run d'avant ce changement avec un run d'après.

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

Même prompt (`ocr.md`, version `e6b946a4af75`), même plafond de 8 000 jetons, rendu à 150 dpi, 10 pages en parallèle, budget de 25 s par document, température 0.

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
- **GPT-5.4 nano**, sans raisonnement, ne rate aucune page mais lit mal : les quatre pages couchées ou à l'envers sont illisibles (77 à 106 % d'erreurs), une page de calcul différentiel est presque entièrement fausse, et une page de l'Encyclopédie dépasse 20 %. Il coûte autant que Gemini et met deux fois plus de temps.

Le moteur `mistral-ocr` du plugin PDF d'OpenRouter reste le témoin de l'étude des formats (environ 0,002 $ par page, C-24) ; il n'a pas été relancé ici.

### La boucle de répétition

Le premier passage de Gemini (prompt `a1538c8da581`, sans plafond de sortie, rapport `2026-12-04_ocr_google-gemini-3.1-flash-lite_150dpi_pa1538c_wikisource-synthetic`) a laissé deux pages sans réponse au bout des 25 s : la table des matières des *Fleurs du mal* (1861) et celle de la *Richesse des nations*. Relancées seules, sans limite de temps, elles n'avaient toujours rien rendu au bout de 120 s : le modèle recopiait les points de suite sans fin. Un tel appel peut être facturé jusqu'à la limite de sortie du modèle, même après que le produit a abandonné la page.

Deux corrections, dans le commit `6a7797f` :

- le prompt demande d'écrire un point de suite « ... » et de ne jamais répéter un caractère ou un mot plus de trois fois de suite ;
- chaque appel est limité à 8 000 jetons écrits (`QUIZTONIC_OCR__MAX_OUTPUT_TOKENS`), largement au-dessus de ce qu'écrit la page la plus dense mesurée.

Avec la version `e6b946a4af75` du prompt, les deux pages sont lues en 1,6 et 1,7 s, sous 3 % d'erreurs.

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

## Limites

- **Peu de pages réelles difficiles.** Les 19 pages de Wikisource sont des imprimés propres. Les scans difficiles (travers, basse résolution, photo) sont générés à partir de pages nettes : ils testent la robustesse aux défauts d'image, pas une vraie photo de cours manuscrite ou mal éclairée. L'écriture manuscrite n'est pas mesurée.
- **Une seule mesure par modèle.** Les écarts de CER entre modèles sur le texte courant (0,3 % à 1,2 %) sont petits ; ce sont les échecs, les pages couchées et le temps de réponse qui départagent, pas la deuxième décimale.
- **Le coût par page dépend du remplissage.** Une page de cours aérée coûte environ 0,001 $, une page dense d'encyclopédie jusqu'à 0,004 $.
- **Une page en échec est perdue.** Elle n'est pas relancée, même s'il reste du temps dans le budget (voir les suites).
- **Les traces LangSmith d'un quiz OCRisé contiennent les images des pages**, comme elles contiennent déjà le texte des documents : environ 1 Mo par page.

## Suites possibles

- Relancer une fois une page en échec, si le budget le permet, avec une température un peu plus haute (piste de l'étude d'ingestion open source, R2).
- Refuser la requête quand plus de la moitié des pages OCRisées échouent, plutôt que de livrer un quiz sur ce qui reste.
- Images de texte en entrée (F-36) : même chaîne, une image valant une page.

## Reproduire

```bash
make corpus
LANGSMITH_TRACING=false uv run --env-file .env quiztonic ocr-check --budget-usd 0.09
LANGSMITH_TRACING=false uv run --env-file .env quiztonic ocr-check --budget-usd 0.06 --set latency
LANGSMITH_TRACING=false uv run --env-file .env quiztonic ocr-check --budget-usd 0.05 --model anthropic/claude-haiku-5.5
```

Rapports bruts, une page par ligne avec sa transcription : `evals/results/ocr/`.
