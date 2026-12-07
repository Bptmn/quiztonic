# État du projet

> Page tenue à jour par chaque pull request qui change une version, un réglage par défaut, une mesure de référence ou une décision en attente. Dernière mise à jour : 2026-12-07.

## En bref

- **Le MVP est livré** (2026-11-27). L'itération 1 porte sur le coût et la qualité des questions, et sur les formats d'entrée.
- **Documents de référence** : [PRD](../PRD.md) 0.30 (quoi et pourquoi), [DESIGN](../DESIGN.md) 0.51 (comment).
- **Le jeu `dev` du banc qualité a une référence récente** (2026-12-07, trois runs de la configuration `801e2fcf`) : 99,8 % des questions livrées, 0,0017 € par question, pire temps 81 s en moyenne (95, 79 et 69 s), sous les 90 s de N-7. La règle des citations qui décident, activée depuis et mesurée sur les difficiles et les moyennes seules, la laisse en arrière du code : à refaire au prochain jalon. Le jeu `test` n'a pas de référence valide (voir « Mesures de référence »).
- **La phase qualité commence par les questions faciles à une seule bonne réponse, et leur mesure de départ est faite** (2026-12-04, 0,53 €) : 100 % livrées, 3 défauts sur 182 selon la référence faite par des modèles, 0,0009 € par question, 45 s au pire. Le point faible est la devinabilité : 8 questions sur 10 se devinent sans lire. Sur nos propres questions, le vérifieur garde 99 % des bonnes questions quand on lit son verdict sur la bonne réponse, 92 % en comptant tous ses motifs. Un premier levier sur les mauvaises réponses n'a rien apporté : il reste éteint. Sur les faits inventés, la devinabilité vient surtout de documents qui suivent le monde réel, pas d'un écho entre l'énoncé et la réponse ; ce chantier est en pause. Les deux indicateurs de la définition de « facile » sont mesurés : l'ancrage (les mots de la bonne réponse sont dans sa citation) sépare les niveaux de difficulté et entre dans le rapport de chaque run ; la réponse avec la phrase citée seule vérifie la citation, pas le niveau, et reste une mesure à la demande (0,48 € pour ces quatre mesures). Détail et seuils dans [QUALITY_PHASE.md](research/QUALITY_PHASE.md).
- **Les trois niveaux de difficulté sont définis, contrôlés et mesurés** (2026-12-07, 1,91 €) : reconnaître un fait (facile), comprendre ou appliquer un passage (moyen), combiner deux endroits distincts du document (difficile). Sur le run mélangé final, 55 % des moyennes le sont vraiment selon la référence faite par des modèles (plancher 50 %, objectif 80 %). **Difficile = la bonne réponse cite deux passages distincts (contrôle imposé) ; le vrai raisonnement en plusieurs étapes n'est pas encore atteint (8 % des questions difficiles)** : un seul endroit suffit le plus souvent à choisir la bonne réponse, et trois corrections essayées n'y ont rien changé, la dernière étant une grille des mauvaises réponses que le générateur construit (PRD Q-15). Les citations des difficiles ne prouvaient pas toute la réponse dans 16 % des cas (7 % pour les moyennes) ; une règle de génération, active par défaut depuis le 2026-12-07, fait baisser ce défaut des deux tiers chez les difficiles (de 30 % à 10 % dans une même relecture stricte), sans perte ailleurs, mais le seuil de 3 % n'est pas atteint ([CITATION_SUPPORT.md](research/CITATION_SUPPORT.md) §7). Aucune question ne porte plus sur le document lui-même (règle 12, sans mesure payée). Détail : [DIFFICULTY_LEVELS.md](research/DIFFICULTY_LEVELS.md).
- **Une question coûte environ 0,0020 €** (0,02 € le quiz de 10 questions). Le cache des consignes de génération, actif par défaut, a baissé le coût d'environ 15 % ([COST_LEVERS.md](research/COST_LEVERS.md)) ; les nouveaux niveaux l'ont remonté de 15 %, le générateur citant davantage ([DIFFICULTY_LEVELS.md](research/DIFFICULTY_LEVELS.md), §8).
- **Le travail en cours n'est pas écrit ici**, il serait périmé en une heure. Il est dans les pull requests ouvertes (`gh pr list`), les branches `claude/*` et le tableau de suivi de la session de coordination.

## Versions

| Document | Version | Dernier changement |
|---|---|---|
| [PRD.md](../PRD.md) | 0.30 | Q-15 (questions vraiment difficiles) : troisième correction essayée, la grille des mauvaises réponses, sans effet ; la question reste ouverte |
| [DESIGN.md](../DESIGN.md) | 0.51 | `quiztonic reviews summary --share` : le résumé des relectures d'un testeur, sans le texte de ses documents (0.51) ; avant, coût réel OpenRouter et empreinte de configuration dans chaque trace LangSmith (0.50, C-56) ; avant, citations qui décident, activées par défaut : le générateur cite les mots qui établissent la bonne réponse, en phrases entières ; les citations insuffisantes des difficiles baissent des deux tiers (0.49, C-55) ; avant, doublement des vérifications bloquées allumé par défaut (0.48, C-54) |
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
  - trois niveaux de difficulté définis par ce que l'élève doit faire : reconnaître un fait (facile), comprendre ou appliquer un passage (moyen), combiner des faits de deux passages distincts (difficile) ; une question difficile qui ne s'appuie que sur un passage est refusée avant le vérifieur, sans coût ; un document trop court pour deux passages distincts reçoit des questions moyennes à la place des difficiles, avec l'avertissement `hard_as_medium` ; profils `medium-single` et `hard-single` du banc qualité (PRD F-10, DESIGN 0.41) ;
  - trois protections de plus contre les fichiers construits pour occuper le serveur, sans effet sur les fichiers réels : une page web (adresse, HTML collé ou fichier texte) de plus de 50 000 balises, ou aux balises imbriquées trop profondément, est refusée avant l'extraction de son texte, qui aurait pris des minutes ou des Go ; un fichier Word ou PowerPoint ne peut plus faire lire plus de 400 000 nœuds XML, même en renommant ses parties ou en les déclarant comme de simples octets ; le texte des pages d'un PDF ou d'une présentation est borné avant le nettoyage, comme celui des autres formats (DESIGN 0.40) ;
  - mode relecture de la page de test, actif avec `make demo` : Baptiste juge des quiz faits sur ses propres documents (verdict sur chaque option, difficulté ressentie, défauts, commentaires), et chaque relecture est enregistrée sur sa machine seulement, dans `.reviews/`, avec une copie du document ; `quiztonic reviews summary` en fait le bilan, gratuitement et hors connexion ; la page propose aussi un choix de difficulté (mixte, ou toutes faciles, moyennes ou difficiles) (DESIGN 0.42, C-49).
  - préparation de la publication du dépôt : page d'accueil en anglais (le README français devient `README.fr.md`), `SECURITY.md`, `CONTRIBUTING.md`, formulaires d'issue dont un « Retour de test » bilingue, guide du testeur ([TESTER.md](TESTER.md), [English](TESTER.en.md)) vérifié dans un clone neuf avec la seule clé OpenRouter ; `quiztonic reviews summary --share` donne aux testeurs un résumé de leurs relectures à envoyer, sans le texte de leurs documents (DESIGN 0.50 ; [OPEN_SOURCE.md](OPEN_SOURCE.md)).
- **Pas encore** :
  - flashcards (F-29) ;
  - dépôt public : les décisions sont prises, il reste à Baptiste de fusionner, de passer `main` en branche par défaut, de rendre le dépôt public et d'activer les protections GitHub (liste dans [OPEN_SOURCE.md](OPEN_SOURCE.md), section 6) ;
  - instance publique (question Q-1) : écartée pour l'instant, décidé le 2026-12-07 ; les testeurs lancent QuizTonic chez eux avec leur propre clé. Si elle ouvre un jour, elle exigera la limite de débit, un quota par clé et un pare-feu de sortie (DESIGN §4.8 ; [OPEN_SOURCE.md](OPEN_SOURCE.md), section 5) ;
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

Fidélité jugée par le vérifieur sur les citations seules (`QUIZTONIC_GENERATION__QUOTE_FAITHFULNESS`, DESIGN C-50), éteinte : ne passe pas la règle de décision ([CITATION_SUPPORT.md](research/CITATION_SUPPORT.md)).

Citations élargies aux phrases entières (`QUIZTONIC_GENERATION__QUOTE_EXTENSION=off`, DESIGN C-51), éteintes : gratuites, mais elles ne réparent que 5 citations fautives sur 28 chez les difficiles, variante prudente `sentence_cut` comprise ([CITATION_SUPPORT.md](research/CITATION_SUPPORT.md) §6).

Citations qui décident (`QUIZTONIC_GENERATION__DECIDING_QUOTES=true`, DESIGN C-55), **actives** : le générateur cite les mots qui établissent chaque partie de la bonne réponse, en phrases entières. Sur les difficiles du jeu `dev`, citations insuffisantes 10 % contre 30 % dans la même relecture, sans perte sur la livraison, la justesse, le niveau, le coût ni le temps ; les moyennes ne régressent pas ([CITATION_SUPPORT.md](research/CITATION_SUPPORT.md) §7).

Grille des questions difficiles (`QUIZTONIC_GENERATION__HARD_GRID=false`, DESIGN C-53), éteinte : sur un test rapide, 6 questions vraiment difficiles sur 28 contre 9 sans grille, et 0,0038 € la question pour un seuil de 0,0035 € ([DIFFICULTY_LEVELS.md](research/DIFFICULTY_LEVELS.md) §7.7).

Réglages de qualité des questions faciles (DESIGN C-43), éteints : les mauvaises réponses prises dans le document (`QUIZTONIC_GENERATION__EASY_DISTRACTORS`) et le contrôle de la longueur de la bonne réponse (`QUIZTONIC_GENERATION__KEY_LENGTH_CHECK`). Essayés ensemble le 2026-12-04 : la devinabilité ne baisse pas et le pire temps passe à 120 s ([QUALITY_PHASE.md](research/QUALITY_PHASE.md), §4.6).

Réglages de temps de réponse (DESIGN §7.5, C-52) :

- **20 questions traitées à la fois** (`QUIZTONIC_GENERATION__MAX_CONCURRENCY=20`, 10 avant) : toute la première vague du plus grand quiz part d'un coup. Un `.env` recopié de l'ancien `.env.example` fixe encore 10 et l'emporte sur ce défaut ;
- **doublement des vérifications bloquées**, allumé (`QUIZTONIC_GENERATION__VERIFICATION_HEDGE_S=20`, 0 l'éteint) : une vérification qui n'a pas répondu après 20 s est renvoyée une seconde fois. Sur trois runs, le pire temps passe à 81 s en moyenne, avec moins de 1 % de coût en plus ([LATENCY.md](research/LATENCY.md), §5.4).

Source : `src/quiztonic/config.py` et DESIGN §10.2 et §13 (tous les réglages).

## Mesures de référence

| Niveau du banc | Run de référence | Valide pour le code actuel ? |
|---|---|---|
| `smoke` | aucun | — ; premier test rapide `easy-single` : `2026-12-04_smoke-easy-single_f6d0da0a_nojudge` (plomberie vérifiée, pas une référence) |
| `dev` | `2026-12-07_dev_801e2fcf_nojudge`, `-2` et `-3` (profil `mixed`, configuration par défaut `801e2fcf` : 20 questions à la fois, doublement des vérifications) | **Non, de peu** : la règle des citations qui décident a changé la consigne de génération depuis (mesurée en profils `hard-single` et `medium-single`). Trois échantillons, à comparer ensemble (`quality compare` les accepte comme base). 544 questions sur 545, 0,0020 $ la question, pire temps 81 s en moyenne. La référence précédente, `2026-12-07_dev_47c6db2c_nojudge` (97 s), ne vaut plus que pour l'historique |
| `dev`, profil `easy-single` | `2026-12-04_dev-easy-single_f6d0da0a_nojudge_r1` (second échantillon : `_r2`) | **Non depuis le 2026-12-07** (définitions changées) ; reste la référence de la phase qualité des faciles, annotée par des modèles |
| `dev`, profil `medium-single` | `2026-12-07_dev-medium-single_44748ea0_nojudge` (référence faite par des modèles) | **Non** : première consigne des moyennes ; la configuration par défaut (`47c6db2c`) n'a qu'un test rapide, `2026-12-07_smoke-medium-single_47c6db2c_nojudge`, et les 89 moyennes du run mélangé |
| `dev`, profil `hard-single` | `2026-12-07_dev-hard-single_fb1649a4_nojudge` (citations qui décident ; relu à l'aveugle avec les questions de `2026-12-07_dev-hard-single_47c6db2c_nojudge`, l'ancienne référence) | **Oui, sauf le temps** : configuration `fb1649a4`, la configuration par défaut moins le doublement des vérifications bloquées (C-54), allumé depuis, qui ne joue que sur le temps de réponse. 180 questions sur 182, 0,0031 € la question, pire temps 117 s ; citations insuffisantes 10 % dans la relecture stricte (contre 30 % pour l'ancienne référence dans la même relecture) |
| `test` | `2026-12-03_full_4627ea8a_nojudge` (run `full`, qui couvre `dev` et `test`) | **Non** : antérieur à l'OCR, qui a changé le texte lu de `hal-fr-graphes-connaissances` et `zenodo-en-model-cards` |

La référence `dev` livre 178 questions sur 182 (98 %), refait 23,5 % des questions après un premier refus, couvre 92,5 % du document et coûte 0,0021 $ par question livrée ; son pire temps courant touche le délai de 2 minutes ce jour-là (résumé en tête du [rapport](../evals/results/bench-v1/runs/2026-12-04_dev_f6d0da0a_nojudge-3.md)). C'est le premier run du code actuel qui garde sa lecture de chaque document, OCR compris : les rejeux (vérifieur, contrôle à l'aveugle, test de réponse) peuvent s'en servir, alors qu'ils refusent `2026-12-04_dev_f6d0da0a_nojudge-2`. Ce dernier reste un second échantillon de la même configuration sur le même texte : `quality compare` accepte les deux ensemble comme base, ce qui réduit le bruit.
Les runs sont listés dans [`evals/results/bench-v1/HISTORY.md`](../evals/results/bench-v1/HISTORY.md) ; la procédure est dans le skill `.claude/skills/benchmark`.

## Décisions en attente

- **Décidé le 2026-12-07 par Baptiste** (publication, [OPEN_SOURCE.md](OPEN_SOURCE.md)) : publier ce dépôt tel quel, historique gardé ; `main` devient la branche par défaut ; protections GitHub activées juste après ; pas d'instance hébergée, les testeurs utilisent leur propre clé OpenRouter ; LangSmith en région UE.
- **Décidé le 2026-12-07 par délégation** (consigné dans [DIFFICULTY_LEVELS.md](research/DIFFICULTY_LEVELS.md), §2) : la définition de « facile » et les seuils des faciles ; le seuil du vérifieur lu sur la bonne réponse seule ; des questions sur le contenu important du document, sans test de devinabilité pendant la génération (PRD D15) ; les réglages par défaut des formats F-41 confirmés ; les trois niveaux de difficulté (Q-13 tranchée).
- **Décidé le 2026-12-07** (session de coordination, par délégation) : le seuil de niveau des moyennes devient un plancher bloquant de 50 % et un objectif de 80 % ; la consigne resserrée reste par défaut ; le pire temps des questions difficiles se lit sur le délai de 120 s, le profil mélangé gardant les 90 s de N-7 ([DIFFICULTY_LEVELS.md](research/DIFFICULTY_LEVELS.md), §5 et §6.6).
- **Niveau des questions difficiles** (PRD Q-15 ; [DIFFICULTY_LEVELS.md](research/DIFFICULTY_LEVELS.md), §7.6 et §7.7) : 80 % visés, 8 % mesurés. Décidé le 2026-12-07 : livrées telles quelles, avec ce libellé honnête (deux passages distincts cités, pas encore un vrai raisonnement en plusieurs étapes). La grille des mauvaises réponses construite par le générateur a été essayée le 2026-12-07 (0,10 €) : sans effet, réglage éteint. Pistes restantes : faire vérifier chaque case de la grille par le vérifieur (un test rapide, environ 0,10 €), ou un générateur plus fort pour les difficiles, au-dessus de la borne de coût (PRD Q-16).
- **Un générateur par niveau** (PRD Q-16) : écarté tant qu'un modèle fort coûte plus que 0,005 € la question (Claude Sonnet 5.5 : environ 0,027 € une moyenne) ; à revoir si un modèle fort moins cher paraît.
- **Citations qui ne prouvent pas toute la réponse** : 16 % des difficiles, 7 % des moyennes dans la référence, pour un seuil de 3 %. **Décidé le 2026-12-07 par la session de coordination** : la règle de génération « citer les mots qui décident » est active par défaut ; elle ramène les difficiles de 30 % à 10 % dans une même relecture stricte, les moyennes ne régressent pas ([CITATION_SUPPORT.md](research/CITATION_SUPPORT.md) §7). Le seuil de 10 % est lu sur l'échelle de la référence, la comparaison dans la même relecture décide (écart consigné). Deux leviers essayés avant restent éteints : le vérifieur actuel jugeant les citations seules, et l'élargissement mécanique de chaque citation à sa phrase. Il reste à atteindre 3 % : rejouer le vérifieur sur les citations seules avec un modèle plus fort (quelques centimes), ou accepter le défaut résiduel et l'écrire dans l'avertissement du niveau.
- **Pire temps du profil mélangé** : 81 s en moyenne sur trois runs, pour les 90 s de N-7 (97 s pour l'ancienne référence). Décidé le 2026-12-07 par délégation, sur une règle fixée d'avance : le doublement des vérifications bloquées est allumé par défaut ([LATENCY.md](research/LATENCY.md), §5.4). Un run sur trois dépasse encore 90 s (95 s), à cause des questions difficiles refusées plusieurs fois de suite.
- **Génération groupée par défaut ?** Laissée en option : le gain en plus du cache n'est pas net (même document, point 1).
- **Plus tard, décidé le 2026-12-04** :
  - sortir les commandes de mesure du paquet vers `evals/` (point 2, deuxième temps) ;
  - mesurer la couverture des tests (point 8).
- **Questions produit ouvertes** : tableau de [PRD §12](../PRD.md), par exemple l'hébergement (Q-1) ou les valeurs par défaut des limites (Q-7).

## Où trouver le reste

- Toute la documentation, classée : [docs/README.md](README.md).
- La revue du projet du 2026-12-04 et ses décisions : [docs/review/2026-12-REVIEW.md](review/2026-12-REVIEW.md).
- Les mesures et leurs conclusions : [`evals/results/README.md`](../evals/results/README.md).
