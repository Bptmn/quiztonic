# État du projet

> Page tenue à jour par chaque pull request qui change une version, un réglage par défaut, une mesure de référence ou une décision en attente. Dernière mise à jour : 2026-12-07.

## En bref

- **Le MVP est livré** (2026-11-27). L'itération 1 porte sur le coût et la qualité des questions, et sur les formats d'entrée.
- **Documents de référence** : [PRD](../PRD.md) 0.27 (quoi et pourquoi), [DESIGN](../DESIGN.md) 0.40 (comment).
- **Le jeu `dev` du banc qualité a de nouveau une référence valide** (2026-12-04), mesurée sur le code actuel, OCR et cache des consignes compris : 98 % des questions livrées, 0,0018 € par question. Le jeu `test` n'en a pas (voir « Mesures de référence »).
- **La phase qualité commence par les questions faciles à une seule bonne réponse, et leur mesure de départ est faite** (2026-12-04, 0,53 €) : 100 % livrées, 3 défauts sur 182 selon la référence faite par des modèles, 0,0009 € par question, 45 s au pire. Le point faible est la devinabilité : 8 questions sur 10 se devinent sans lire. Sur nos propres questions, le vérifieur garde 99 % des bonnes questions quand on lit son verdict sur la bonne réponse, 92 % en comptant tous ses motifs. Un premier levier sur les mauvaises réponses n'a rien apporté : il reste éteint. Sur les faits inventés, la devinabilité vient surtout de documents qui suivent le monde réel, pas d'un écho entre l'énoncé et la réponse ; ce chantier est en pause. Les deux indicateurs de la définition de « facile » sont mesurés : l'ancrage (les mots de la bonne réponse sont dans sa citation) sépare les niveaux de difficulté et entre dans le rapport de chaque run ; la réponse avec la phrase citée seule vérifie la citation, pas le niveau, et reste une mesure à la demande (0,48 € pour ces quatre mesures). Détail et seuils dans [QUALITY_PHASE.md](research/QUALITY_PHASE.md).
- **Une question coûte environ 0,0018 €** (0,02 € le quiz de 10 questions) depuis le cache des consignes de génération, actif par défaut : environ 15 % de moins qu'avant ([COST_LEVERS.md](research/COST_LEVERS.md)).
- **Le travail en cours n'est pas écrit ici**, il serait périmé en une heure. Il est dans les pull requests ouvertes (`gh pr list`), les branches `claude/*` et le tableau de suivi de la session de coordination.

## Versions

| Document | Version | Dernier changement |
|---|---|---|
| [PRD.md](../PRD.md) | 0.27 | Sous-titres, livres EPUB et documents OpenDocument acceptés en upload (F-41) |
| [DESIGN.md](../DESIGN.md) | 0.40 | Trois plafonds de plus contre les fichiers piégés : pages web trop chargées en balises, mémoire des fichiers Word et PowerPoint, texte des PDF et des présentations avant le nettoyage (0.40, C-47) |
| Banc qualité ([`evals/datasets/bench-v1/`](../evals/datasets/bench-v1/README.md)) | 1.2.0 | Figé depuis le 2026-12-03 : 33 documents, jeux `dev` et `test` ; les versions 1.1 et 1.2 ajoutent la référence du vérifieur et les questions Belebele |

L'historique détaillé est en fin de chaque document.

## Ce qui est livré

- **Le cœur du MVP** (exigences P0) : quiz vérifiés depuis un texte, un Markdown ou un PDF. Chaque question cite son passage, un second modèle d'une autre famille vérifie, et un rapport donne le coût, la couverture et les avertissements. Le tout passe par une API REST avec clés client et erreurs normalisées, dans une image Docker. Bilan dans [MVP.md](MVP.md).
- **Depuis le MVP** :
  - contrôle à l'aveugle des options que le vérifieur ne sait pas trancher (DESIGN 0.18) ;
  - page de test `/demo` ;
  - OCR des pages PDF sans texte exploitable (F-35, DESIGN 0.27) ;
  - banc qualité figé et banc lecture (F-38, DESIGN 0.28) ;
  - rapport de coût qui signale un coût incomplet ou estimé (F-26, revue du 2026-12-04) ;
  - cache des consignes de génération, actif par défaut, et génération groupée des premières questions en option (DESIGN 0.29, C-38) ;
  - fichiers Markdown et texte envoyés en upload, format reconnu à son contenu ; un format reconnu mais pas lu reçoit un refus qui le nomme et liste les formats acceptés (F-40, DESIGN 0.31) ;
  - profils de requête du banc qualité : `--profile easy-single` ne demande que des questions faciles à une seule bonne réponse, et l'outil refuse de comparer ou de rejouer ensemble des runs de profils différents (DESIGN 0.32, C-39) ;
  - fichiers Word et PowerPoint, lus après des contrôles d'archive contre les fichiers piégés ; une slide vaut une page et les citations donnent son numéro ; une slide qui ne montre que des images est lue par OCR (F-39, DESIGN 0.33) ;
  - images de texte PNG, JPEG et WebP (photo de cours, capture d'écran, page scannée), lues par OCR comme une page PDF, environ 0,0013 € par image (F-36, DESIGN 0.34) ;
  - pages web par leur adresse : seul le texte principal est gardé, chaque citation donne l'adresse de la page ; le serveur ne lit que des pages du web public, en HTML, 5 Mo et 10 secondes au plus ; les pages construites par JavaScript ne sont pas lues ; le HTML collé dans le champ texte est converti de la même façon (F-6, DESIGN 0.35).
  - comportement à l'échéance et en cas de panne revu (revue du 2026-12-04) : aucun appel de modèle ne part après l'échéance, et un quiz vide à l'échéance répond 422 au lieu de 503 ; une question vérifiée n'est plus perdue quand le contrôle de doublons ne répond pas (avertissement `duplicate_check_skipped`) ; une faute de frappe dans un réglage imbriqué (`QUIZTONIC_MODELS__GENERATON`) arrête le démarrage au lieu d'être ignorée ;
  - sous-titres de vidéo (SRT, WebVTT), livres EPUB, documents et présentations OpenDocument (ODT, ODP), avec les mêmes contrôles contre les fichiers piégés que Word et PowerPoint ; une citation d'un sous-titre donne l'instant de la vidéo, une citation d'un livre son chapitre ; une diapositive OpenDocument qui ne montre qu'une image est ignorée et signalée, sans OCR ; un livre sous DRM est refusé avec un message clair (F-41, DESIGN 0.39) ;
  - trois protections de plus contre les fichiers construits pour occuper le serveur, sans effet sur les fichiers réels : une page web (adresse, HTML collé ou fichier texte) de plus de 50 000 balises, ou aux balises imbriquées trop profondément, est refusée avant l'extraction de son texte, qui aurait pris des minutes ou des Go ; un fichier Word ou PowerPoint ne peut plus faire lire plus de 400 000 nœuds XML, même en renommant ses parties ou en les déclarant comme de simples octets ; le texte des pages d'un PDF ou d'une présentation est borné avant le nettoyage, comme celui des autres formats (DESIGN 0.40).
- **Pas encore** :
  - flashcards (F-29) ;
  - instance publique (question Q-1, itération 3) ; elle exigera, en plus de la limite de débit, un pare-feu de sortie qui empêche le serveur de lire une machine de son propre réseau par une adresse de page web (DESIGN §4.8) ;
  - traitements asynchrones (Q-14, après la v1).

## Configuration par défaut

| Tâche | Modèle | Rôle |
|---|---|---|
| Génération | `anthropic/claude-haiku-5.5` | Écrit les questions |
| Vérification | `openai/gpt-oss-120b` | Revérifie chaque question (autre famille que la génération) |
| Contrôle à l'aveugle | `deepseek/deepseek-v4-flash-0731` (raisonnement `low`) | Cherche une autre option défendable sans connaître la réponse |
| OCR | `google/gemini-3.1-flash-lite` | Lit les pages PDF sans texte exploitable |
| Embeddings | `openai/text-embedding-3-small` | Recherche de passages et détection des doublons |
| Juge | `google/gemini-4-hydrogen` | Mesures seulement, jamais l'API |

Réglages de coût (DESIGN §8.1, C-38) :

- **cache des consignes** actif (`QUIZTONIC_GENERATION__PROMPT_CACHE=true`) : les longues consignes de rédaction, identiques pour toutes les questions d'un document, sont facturées dix fois moins cher par Anthropic à partir de la deuxième question ;
- **génération groupée** en option, désactivée (`QUIZTONIC_GENERATION__BATCH_SIZE=1`, une question par appel). À 2, environ 6 % de moins encore, un gain qui reste dans le bruit des mesures ; à 4, trop lent.

Réglages de qualité des questions faciles (DESIGN C-43), éteints : les mauvaises réponses prises dans le document (`QUIZTONIC_GENERATION__EASY_DISTRACTORS`) et le contrôle de la longueur de la bonne réponse (`QUIZTONIC_GENERATION__KEY_LENGTH_CHECK`). Essayés ensemble le 2026-12-04 : la devinabilité ne baisse pas et le pire temps passe à 120 s ([QUALITY_PHASE.md](research/QUALITY_PHASE.md), §4.6).

Source : `src/quiztonic/config.py` et DESIGN §10.2 et §13 (tous les réglages).

## Mesures de référence

| Niveau du banc | Run de référence | Valide pour le code actuel ? |
|---|---|---|
| `smoke` | aucun | — ; premier test rapide `easy-single` : `2026-12-04_smoke-easy-single_f6d0da0a_nojudge` (plomberie vérifiée, pas une référence) |
| `dev` | `2026-12-04_dev_f6d0da0a_nojudge-3` (profil `mixed`) | **Oui** : configuration actuelle (`f6d0da0a`), texte lu avec l'OCR |
| `dev`, profil `easy-single` | `2026-12-04_dev-easy-single_f6d0da0a_nojudge_r1` (second échantillon : `_r2`) | **Oui** : même configuration ; référence de la phase qualité, annotée par des modèles |
| `test` | `2026-12-03_full_4627ea8a_nojudge` (run `full`, qui couvre `dev` et `test`) | **Non** : antérieur à l'OCR, qui a changé le texte lu de `hal-fr-graphes-connaissances` et `zenodo-en-model-cards` |

La référence `dev` livre 178 questions sur 182 (98 %), refait 23,5 % des questions après un premier refus, couvre 92,5 % du document et coûte 0,0021 $ par question livrée ; son pire temps courant touche le délai de 2 minutes ce jour-là (résumé en tête du [rapport](../evals/results/bench-v1/runs/2026-12-04_dev_f6d0da0a_nojudge-3.md)). C'est le premier run du code actuel qui garde sa lecture de chaque document, OCR compris : les rejeux (vérifieur, contrôle à l'aveugle, test de réponse) peuvent s'en servir, alors qu'ils refusent `2026-12-04_dev_f6d0da0a_nojudge-2`. Ce dernier reste un second échantillon de la même configuration sur le même texte : `quality compare` accepte les deux ensemble comme base, ce qui réduit le bruit.
Les runs sont listés dans [`evals/results/bench-v1/HISTORY.md`](../evals/results/bench-v1/HISTORY.md) ; la procédure est dans le skill `.claude/skills/benchmark`.

## Décisions en attente

- **Phase qualité, questions faciles** ([QUALITY_PHASE.md](research/QUALITY_PHASE.md)) :
  - adopter la définition de « facile » (reconnaître un fait qu'une phrase du document énonce), qui tranche Q-13 côté facile ; ses deux indicateurs, mesurés le 2026-12-04, ne demandent pas de la changer ;
  - valider les seuils de sortie ; la mesure de départ les passe tous, sauf celui du vérifieur, qui dépend de sa lecture ;
  - choisir la lecture du seuil du vérifieur : sur la bonne réponse seule, comme sur Belebele, il passe (99 % sur nos questions) ; en comptant tous ses motifs, il est à confirmer (92 %, fourchette de 87 à 96). Recommandation : la première ;
  - la décision produit reportée (des questions sur ce que seul le document dit) : le chantier des mauvaises réponses est en pause depuis le 2026-12-04, et le seul levier qui viserait la devinabilité, un test sans le document pendant la génération, l'attend (environ 0,35 € à mesurer).
- **Formats P2 (F-41), choix par défaut à confirmer** : diapositive d'images d'un ODP ignorée plutôt que lue par OCR (il faudrait dessiner les formes OpenDocument ; un ODP d'images s'exporte en PDF) ; sous-titres découpés en paragraphes d'environ 500 caractères ; champ `chapter` réservé aux livres EPUB, alors qu'il pourrait aussi nommer la section d'un Word, d'un ODT ou d'un Markdown.
- **Ce qu'est une question « difficile »** : près de la moitié des questions refusées sont des questions difficiles jugées trop simples, soit 11 à 13 % du coût. Rien n'est réglé avant de l'avoir défini ([COST_LEVERS.md](research/COST_LEVERS.md), point 2).
- **Génération groupée par défaut ?** Laissée en option : le gain en plus du cache n'est pas net (même document, point 1).
- **Plus tard, décidé le 2026-12-04** :
  - sortir les commandes de mesure du paquet vers `evals/` (point 2, deuxième temps) ;
  - mesurer la couverture des tests (point 8).
- **Questions produit ouvertes** : tableau de [PRD §12](../PRD.md), par exemple l'hébergement (Q-1) ou les valeurs par défaut des limites (Q-7).

## Où trouver le reste

- Toute la documentation, classée : [docs/README.md](README.md).
- La revue du projet du 2026-12-04 et ses décisions : [docs/review/2026-12-REVIEW.md](review/2026-12-REVIEW.md).
- Les mesures et leurs conclusions : [`evals/results/README.md`](../evals/results/README.md).
