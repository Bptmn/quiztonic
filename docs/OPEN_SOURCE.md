# Rendre QuizTonic public et le faire essayer

> **État au 2026-12-07** : audit fait, aucune action encore sur GitHub ni sur un serveur. Le dépôt est privé, l'historique est propre, le README anglais existe en brouillon ([`drafts/README.en.md`](drafts/README.en.md)). Rien n'a été déployé.

Deux objectifs : (1) rendre public le dépôt `Bptmn/quiztonic` comme projet open source de portfolio, et (2) faire essayer QuizTonic à quelques proches sur une instance hébergée. « Pas parfait » suffit : ce document sépare ce qui bloque de ce qui est un plus.

## En bref

**Ce qu'on a vérifié.**

- **L'historique peut être publié tel quel.** gitleaks a scanné tout l'historique, toutes branches comprises (environ 310 commits) : aucune fuite. Les 23 alertes des règles par défaut sont des empreintes de questions dans les rapports de mesure, déjà exemptées. Aucune adresse e-mail personnelle (seulement l'adresse `noreply` de GitHub), aucun chemin `/Users/…`. Le dossier `.reviews/`, qui contient tes documents personnels, n'a jamais été commité, ni `launch.json`. Les 50 pull requests ne contiennent ni clé ni donnée personnelle.
- **Les licences sont en règle.** Code sous MIT. Aucune dépendance GPL ou AGPL. Chaque document du banc qualité a sa licence et son attribution, et les fichiers téléchargés sont sauvegardés dans une release GitHub.
- **La première impression est le point faible.** Le README est en français et long. Il n'y a ni schéma, ni badge, ni fichier `SECURITY.md`. La branche par défaut s'appelle `feat/mvp`, alors que `main` est resté au 4 décembre. On voit environ 50 branches de travail.
- **L'instance d'essai n'est pas prête.** Il manque la limite de débit, prévue depuis le début (PRD F-23) et pas encore codée. Il faut aussi soit un pare-feu de sortie (DESIGN §4.8), soit couper la lecture des pages web. Et les testeurs doivent savoir où partent leurs documents.

**Ce qui bloque.**

| Pour… | Il faut d'abord |
|---|---|
| Rendre le dépôt public | Le README anglais en page d'accueil, et un `SECURITY.md`. Une branche par défaut lisible, `main` à jour. Activer les protections GitHub juste après le passage en public, car elles ne s'activent que sur un dépôt public avec un compte gratuit. |
| Ouvrir l'instance aux proches | Une limite de débit et un quota par clé (code à écrire, environ une demi-journée). Pas de lecture des pages web tant qu'il n'y a pas de pare-feu de sortie. Une clé OpenRouter dédiée avec un plafond. Une clé client par testeur, HTTPS, et une courte note sur les données. |

**Les plus, mais pas bloquants** : guide de contribution, code de conduite, modèles d'issue et de PR, CodeQL, image de partage, une page de retour des testeurs (à voir avec la session sur LangSmith).

**Ce que tu dois décider** (recommandation en premier) :

1. **Publier ce dépôt tel quel**, plutôt que de recréer un dépôt neuf à l'historique écrasé. Voir la section 1.
2. **Faire de `main` la branche par défaut**, à jour, en y fusionnant `feat/mvp` par une pull request (sans réécrire l'historique), plutôt que de garder `feat/mvp`.
3. **Accepter la liste de réglages GitHub** de la section 4 : protection de branche, détection des secrets, alertes Dependabot, CodeQL, signalement privé des failles.
4. **Héberger l'instance d'essai sur ton serveur Dokploy existant**, dans un réseau à part avec des limites de mémoire, plutôt que sur un petit VPS dédié (environ 5 € par mois) ou un service géré.
5. **Garder les traces LangSmith coupées sur l'instance d'essai** tant que la session LangSmith n'a pas proposé de recueil des retours avec consentement. Les traces contiennent des extraits des documents des testeurs.
6. **Fixer un plafond pour l'instance** : 10 € par mois sur une clé OpenRouter dédiée. Cela fait environ 500 quiz de 10 questions.

## 1. Secrets, données personnelles et historique

| Contrôle | Résultat |
|---|---|
| gitleaks 8.30.0, configuration du dépôt, `--log-opts=--all` | 0 fuite (308 commits hors fusions, 47 Mo de différences) |
| gitleaks, règles par défaut seules | 23 alertes `generic-api-key`, toutes des empreintes de 16 caractères hexadécimaux dans `evals/benchmark/*.json` et `evals/results/bench-v1/components/*.json` : l'exception de `.gitleaks.toml` est justifiée |
| Auteurs et committers | `184835227+Bptmn@users.noreply.github.com`, `noreply@github.com`, Dependabot : aucune adresse personnelle |
| Adresses e-mail dans le contenu | `noreply@anthropic.com` (lignes `Co-Authored-By`), `info@creativecommons.org` (textes de licence), des exemples (`user@exemple.org`) et une adresse publique de l'ANSSI dans un document du banc |
| Chemins locaux (`/Users/…`, `~/…`) | aucun |
| Nom | « Baptiste Veyrard » dans `LICENSE` et `pyproject.toml` (normal pour un portfolio) ; « Baptiste » dans `CLAUDE.md` et les documents de travail |
| `.reviews/`, `.env`, `.claude/launch.json`, `.cache/` | jamais commités |
| Fichiers retirés de l'historique | anciennes suites `mini`, `fiction` et `long` (copies dans bench-v1), anciens modules, `HUMAN_SPOTCHECK.md` et `labels-human-spotcheck.json` (5 étiquettes de questions du banc, rien de personnel) |
| Pull requests et issues (50 PR, 0 issue) | ni clé, ni adresse personnelle, ni chemin local |

**Le dossier `.claude/`.**

| Fichier | Commité ? | Que faire |
|---|---|---|
| `.claude/settings.json` | oui | Garder. Il interdit aux outils de Claude de lire ou modifier `.env`, ce qui montre une bonne pratique. |
| `.claude/skills/benchmark/SKILL.md` | oui | Garder. C'est la procédure du banc qualité, utile à tout contributeur qui travaille avec Claude Code. |
| `.claude/launch.json` | non (exclu par `.git/info/exclude`, propre à ta machine) | Garder en local. L'ajouter aussi à `.gitignore`, avec `.claude/worktrees/`, pour qu'un clone neuf ne puisse pas le commiter par erreur. Il contient l'empreinte d'une clé de démo, pas la clé elle-même. |

`CLAUDE.md` peut rester public. Il montre une façon de travailler avec un agent : règles, coûts annoncés, erreurs qui reviennent. Pour un portfolio d'ingénieur IA, c'est plutôt un atout. Le README anglais le dit en une ligne.

**Publier tel quel, ou recréer un dépôt neuf ?** Recommandation : **publier tel quel.**

- *Pour publier tel quel* : l'historique est propre. Les 380 commits et les 50 pull requests, avec leurs descriptions, montrent un projet mesuré et qui évolue, exactement ce que le portfolio veut montrer. La release `bench-v1` (41 Mo de documents du banc) reste en place. Rien n'est à réécrire.
- *Pour un dépôt neuf* : seulement une vitrine plus nette (un seul commit). Mais on perdrait les pull requests, il faudrait recopier la release, et on cacherait le travail qui fait la valeur du projet.
- *Ce qui deviendra visible* : les descriptions de PR en français, les lignes `Co-Authored-By: Claude`, les branches de travail (à nettoyer, section 4), les rapports de mesure avec leurs coûts en dollars. Rien de tout cela ne pose problème.

## 2. Licences

- **Code** : MIT (`LICENSE`, `pyproject.toml`), copyright Baptiste Veyrard 2026. Rien à changer.
- **Dépendances** (environnement verrouillé, 102 paquets, outils de développement compris) : MIT, BSD, Apache-2.0, ISC, PSF. Trois paquets sont sous MPL-2.0 : `certifi`, `pathspec` (outil de développement) et une partie d'`orjson`. Ce copyleft faible porte sur les fichiers eux-mêmes, et il est sans effet tant qu'on ne les modifie pas. `pypdfium2` embarque PDFium (BSD-3 et Apache-2.0). **Aucune GPL ni AGPL.** Dependabot rappelle déjà de vérifier la licence de tout nouveau paquet.
- **Image Docker** : la base `python:3.14-slim` contient des paquets Debian, dont certains sous GPL. C'est normal pour une image, et cela ne concerne le dépôt que si l'image est publiée (GHCR, par exemple). Les avis de licence restent alors dans l'image.
- **Données du banc qualité** : [`evals/datasets/bench-v1/LICENSE.md`](../evals/datasets/bench-v1/LICENSE.md) donne pour chaque document l'auteur, le titre, la source, la licence et les modifications (CC0, domaine public, CC BY, Licence Ouverte 1.0 et 2.0, CC BY-SA pour quelques fichiers de données). Le manifeste répète chaque licence. Le corpus du banc lecture ([`evals/datasets/corpus/LICENSE.md`](../evals/datasets/corpus/LICENSE.md)), les fixtures PDF et les fixtures de recherche ont leur propre `LICENSE.md`. Ces licences permettent toutes la redistribution.
- **Release `bench-v1`** : l'archive de 41 Mo, qui contient les PDF de HAL, DUMAS, Zenodo, data.gouv.fr, etc., deviendra publique avec le dépôt. Son `LICENSE.md` est en tête de l'archive, ce qui suffit pour la redistribuer. Une petite correction : la description de la release cite encore `make bench-fetch`, l'ancien nom, au lieu de `make quality-fetch`.
- **Corpus du banc lecture** : ses fichiers sont téléchargés depuis leurs adresses d'origine, avec contrôle d'empreinte, sans copie de secours. Le jour où un site retire un fichier, ce fichier manquera. Une release « corpus » sur le modèle de `bench-v1` réglerait ce point. C'est un plus.

## 3. Première impression

Un recruteur passe moins d'une minute sur la page d'accueil. Aujourd'hui, il y trouve un README français de 18 Ko qui commence par le démarrage rapide.

| Point | Constat | Proposition |
|---|---|---|
| README | En français, sans schéma ni résultats chiffrés en tête | Page d'accueil en anglais : ce que c'est, schéma, comment la qualité est mesurée, tableau honnête des résultats (points faibles compris), démarrage avec `make demo`, liens vers la documentation française. **Brouillon prêt** : [`drafts/README.en.md`](drafts/README.en.md). Le README français deviendrait `README.fr.md`, lié depuis la page anglaise. |
| Documentation | En français (PRD, DESIGN, rapports) | La garder en français, et le dire clairement dans le README anglais. Traduire DESIGN (280 Ko) n'en vaut pas la peine. |
| Badges | Aucun | Badge CI, licence MIT, Python 3.14. |
| `SECURITY.md` | Absent | Court fichier : signaler une faille par le signalement privé de GitHub (section 4), pas par une issue publique ; versions suivies : la branche par défaut. **Bloquant** : le serveur dépense le crédit d'une clé, et la lecture des pages web touche au réseau. |
| `CONTRIBUTING.md` | Absent | Commandes (`make install`, `make lint typecheck test`), langues (code en anglais, docs en français), politique de licences des dépendances et des documents, aucune commande payante sans clé à soi. |
| Code de conduite | Absent | Facultatif : un lien vers le Contributor Covenant 2.1 suffit. |
| Modèles d'issue et de PR | Absents | Un modèle de bug (version, `request_id`, sans le document), un modèle de demande, un modèle de PR (cases : lint, typecheck, tests, DESIGN mis à jour). |
| Description et sujets du dépôt | Vides | Description : *Verified multiple-choice quizzes from documents: cited passages, cross-family verification, measured on a frozen benchmark.* Sujets : `llm`, `rag`, `langgraph`, `fastapi`, `quiz-generation`, `evaluation`, `benchmark`, `openrouter`, `langsmith`, `python`. |
| Branche par défaut | `feat/mvp` ; `main` figé au 4 décembre, 119 commits en retard | Décision 2 : PR de `feat/mvp` vers `main` en commit de fusion, puis `main` par défaut ; CI, Dependabot et `CLAUDE.md` pointent ensuite vers `main`. |
| Branches | ~50 branches distantes, presque toutes déjà fusionnées | Supprimer les branches fusionnées. Garder `claude/bench-v1-human-spotcheck`, non fusionnée, ou la supprimer en connaissance de cause. Activer la suppression automatique après fusion. |
| `docs/superpowers/` | Plans de travail générés, déjà livrés | Les garder : l'index les marque comme archives. |

## 4. CI et réglages GitHub

**La CI aujourd'hui** (`.github/workflows/ci.yml`) : lint, mypy strict, environ 2 000 tests hors ligne, gitleaks sur tout l'historique de la PR, build et démarrage de l'image Docker. Les actions sont épinglées par empreinte de commit, les droits sont en lecture seule, et Dependabot (actions, uv, Docker) attend une semaine avant de proposer une version. C'est déjà au niveau d'un projet public sérieux.

**Ce qu'il faudra changer dans le dépôt** (une PR, une fois la décision 2 prise) :

- déclencheurs : `pull_request` (les PR venues d'un fork passent sans secret, la CI n'en utilise aucun) et `push` sur la branche par défaut (`main`) ; ajouter `workflow_dispatch` pour relancer à la main ;
- `.gitignore` : `.claude/launch.json` et `.claude/worktrees/` ;
- fichiers de la section 3 : README, `SECURITY.md`, `CONTRIBUTING.md`, modèles.

**Réglages GitHub à activer juste après le passage en public** (aucun n'est fait ; il faut ton accord ; la plupart ne sont pas disponibles sur un dépôt privé avec un compte gratuit) :

| Réglage | Effet |
|---|---|
| Règle sur la branche par défaut (*ruleset*) | PR obligatoire ; contrôles `check`, `secrets` et `docker` au vert ; branche à jour ; force-push et suppression interdits. Toi en contournement (*bypass*), pour les urgences. |
| *Secret scanning* + *push protection* | GitHub bloque un `git push` qui contient une clé connue (OpenRouter, LangSmith, etc.), en plus de gitleaks. |
| Alertes Dependabot + mises à jour de sécurité | Les mises à jour de version sont déjà configurées ; ceci ajoute les alertes de failles connues et leur correctif automatique. |
| CodeQL, configuration par défaut (Python et Actions) | Analyse de sécurité du code à chaque PR, gratuite sur un dépôt public. |
| *Private vulnerability reporting* | Permet de signaler une faille en privé ; `SECURITY.md` y renvoie. |
| Actions : approbation des workflows de PR externes | Exiger ton approbation pour tout contributeur extérieur, pas seulement le premier : un fork ne peut pas faire tourner un workflow modifié sans toi. |
| Actions : jeton par défaut en lecture seule | Déjà le cas dans le workflow ; à fixer aussi au niveau du dépôt. |
| Suppression automatique des branches fusionnées | Évite qu'elles s'accumulent à nouveau. |
| Wiki et Projects | Les désactiver s'ils ne servent pas. |
| Description, sujets, image de partage | Section 3. |

**Ordre conseillé** : PR de préparation fusionnée → nettoyage des branches → passage en public → réglages ci-dessus dans la foulée (un quart d'heure) → vérification qu'une PR de test passe bien par la règle.

**Après le passage en public** : d'après les règles du projet, Claude ne pousse plus directement. Tout passe par une PR avec la CI au vert.

## 5. Instance d'essai pour les proches

### Ce qui existe déjà

- **Clés client** stockées sous forme d'empreinte, plusieurs clés possibles, identifiant de clé dans les journaux (`api_key_id`) : on peut suivre l'usage de chaque testeur.
- **Plafonds sur les fichiers** : 20 Mo, 100 pages, 250 000 caractères, 30 pages d'OCR, corps de requête coupé avant d'être lu (413). Il y a aussi des protections contre les fichiers piégés (archives Office et EPUB, HTML géant, PDF), mesurées sur le banc lecture.
- **Échéance de 120 s par quiz**, avec un quiz partiel plutôt que rien.
- **Contrôles anti-SSRF dans le code** pour les pages web : adresses privées refusées, connexion épinglée à l'adresse vérifiée, 5 Mo, 10 s, 3 redirections (DESIGN §4.8).
- **Journaux sans contenu** : ni texte de document, ni nom de fichier, ni clé, et les tests le vérifient.
- **CORS** fermé par défaut (`QUIZTONIC_CORS_ORIGINS` vide). La page `/demo` est servie par l'API elle-même et n'en a pas besoin.
- **Image Docker** sans droits d'administrateur, avec un contrôle de santé (*healthcheck*). `compose.yaml` n'ouvre le port qu'en local.
- **Politique OpenRouter** `data_collection: deny` par défaut : les fournisseurs qui gardent ou réutilisent les données sont exclus.

### Ce qui manque avant d'ouvrir

| # | Exigence | Pourquoi | Comment | Qui | Effort |
|---|---|---|---|---|---|
| H1 | **Limite de débit et de simultanéité** (PRD F-23) | Sans elle, une clé peut lancer autant de quiz qu'elle veut : seule la limite de crédit arrête la dépense. | Code : 10 requêtes par minute et 2 quiz simultanés par clé, 4 au total (valeurs du PRD) ; 429 avec `Retry-After` ; compteurs en mémoire, une seule instance. | Claude (session dédiée) | ½ journée |
| H2 | **Quota par clé** (PRD N-25, « clés de démo à quota faible ») | Plafonner chaque testeur, par exemple 30 quiz par jour, pour qu'un seul ne vide pas le budget. | Code : un compteur journalier par clé, en mémoire (remis à zéro au redémarrage, ce qui est acceptable pour quelques testeurs) ; 429 `quota_exceeded`. Peut aller dans la même PR que H1. | Claude | 2 h |
| H3 | **Pare-feu de sortie, ou pages web coupées** (DESIGN §4.8) | Les contrôles du code sont une première ligne de défense. Sur un serveur partagé, le conteneur voit les autres services du même réseau Docker. | Pour commencer, `QUIZTONIC_WEB__ENABLED=false`. Plus tard, des règles `DOCKER-USER` (iptables) sur le sous-réseau du conteneur : refuser les plages privées, la boucle locale, le lien local et 169.254.169.254, et n'autoriser que les ports 80 et 443 en sortie. | Toi (serveur), avec un mode d'emploi de Claude | 0 (coupé) ou 1 h |
| H4 | **Clé OpenRouter dédiée avec plafond** | Isoler la dépense de l'instance de celle des mesures. | Nouvelle clé sur openrouter.ai, limite de 10 € (décision 6), remise à zéro mensuelle si le compte le propose. | Toi | 5 min |
| H5 | **Une clé client par testeur** | Pouvoir couper une personne et lire son usage. | `uv run quiztonic hash-key` une fois par testeur ; la clé s'envoie par un canal privé ; changer la liste demande un redémarrage. | Toi | 10 min |
| H6 | **HTTPS et délais du proxy** | La clé circule dans l'en-tête `Authorization`. Un quiz peut durer jusqu'à 120 s. | Traefik (Dokploy) avec un certificat Let's Encrypt. **Attention** : si le domaine passe par le proxy de Cloudflare, ce dernier coupe à 100 s. Il faut alors un sous-domaine en DNS seul, ou une échéance ramenée à 90 s. | Toi | 30 min |
| H7 | **Mode relecture éteint** | Il copie chaque document envoyé sur le disque du serveur (DESIGN C-49), ce qui est acceptable sur ta machine, pas sur une instance partagée. | Ne pas définir `QUIZTONIC_DEMO__REVIEW_DIR` (éteint par défaut hors `make demo`). | Toi | 0 |
| H8 | **Traces LangSmith** | Une trace contient les prompts, donc des extraits des documents des testeurs, gardés 14 jours, et tu peux les lire. | `LANGSMITH_TRACING=false` sur l'instance (décision 5). Si la session LangSmith propose un recueil des retours, il faudra un consentement explicite dans la page et le masquage des entrées prévu par F-31. | Session LangSmith | — |
| H9 | **Note aux testeurs** | Ils doivent savoir où partent leurs documents. | Quelques lignes dans le message d'invitation, ou en tête de `/demo` : documents envoyés à OpenRouter puis aux fournisseurs des modèles (sans conservation ni entraînement, par politique) ; rien n'est stocké par QuizTonic ; pas de documents confidentiels ni de données personnelles d'autres personnes ; à qui écrire pour faire retirer quelque chose. | Claude (texte), toi (envoi) | 30 min |
| H10 | **Limites du conteneur et journaux** | Sur un serveur partagé, un gros document ne doit pas affamer les voisins. | Limite de 2 Go de mémoire et 1 à 2 processeurs ; rotation des journaux Docker (`max-size`, `max-file`). | Toi | 15 min |

**Plus tard, si l'essai s'élargit** : en-têtes de sécurité HTTP posés par le proxy (CSP, HSTS, `X-Content-Type-Options`), `uvicorn --proxy-headers` pour la vraie adresse du client dans les journaux, restriction OpenRouter aux fournisseurs sans aucune conservation (`QUIZTONIC_OPENROUTER_ZDR=true`, à tester avec les modèles par défaut), une page de retour des testeurs sans copie du document.

### Déploiement minimal proposé

```text
navigateur du testeur ── HTTPS ──▶ Traefik (Let's Encrypt) ──▶ conteneur quiztonic:8000
                                                                 │  réseau Docker à lui seul
                                                                 │  2 Go, 1-2 CPU, sans droits root
                                                                 └─▶ sortie : OpenRouter seulement au début
                                                                     (pages web coupées)
```

- **Variables** : `OPENROUTER_API_KEY` (la clé dédiée de H4) ; `QUIZTONIC_API_KEY_HASHES` (une empreinte par testeur) ; `QUIZTONIC_WEB__ENABLED=false` ; `LANGSMITH_TRACING=false` ; `QUIZTONIC_DEMO_ENABLED=true` (les testeurs utilisent `/demo`) ; `QUIZTONIC_LOG_FORMAT=json`.
- **Contrôle après déploiement** : `/v1/ready` répond 200 ; une requête sans clé reçoit 401 ; une URL envoyée reçoit 422 `url_not_allowed` ; un quiz de test réussit et son coût apparaît dans le rapport.

| Option | Coût | Pour | Contre |
|---|---|---|---|
| **Ton serveur Dokploy existant** (recommandé) | 0 € de plus | Déjà en place, Traefik et les certificats sont gérés, déploiement depuis le dépôt GitHub | Hôte partagé : le pare-feu de sortie (H3) et les limites de ressources (H10) comptent davantage |
| Petit VPS dédié (Hetzner, OVH, Scaleway…) | ~5 € par mois | Isolation complète, pare-feu simple à poser | Un serveur de plus à tenir à jour |
| Service géré (Fly.io, Render, Railway, Cloud Run…) | 0 à 10 € par mois | Pas de serveur à gérer | Délai maximal des requêtes à vérifier pour chacun (120 s ; PRD Q-1), et pare-feu de sortie souvent impossible : pages web à laisser coupées |

**Budget** : un quiz de 10 questions coûte environ 0,02 €, plus 0,04 € pour 30 pages d'OCR. Avec 5 testeurs à 10 quiz chacun la première semaine, on dépense environ 1 €. Le plafond de 10 € laisse une large marge.

## 6. Liste d'actions

Responsable : **B** = Baptiste, **C** = une session Claude. Effort indicatif.

| Prio | Action | Qui | Effort |
|---|---|---|---|
| 🔴 1 | Prendre les décisions 1 à 6 (« En bref ») | B | 10 min |
| 🔴 2 | PR de préparation : README anglais en page d'accueil (README français en `README.fr.md`), `SECURITY.md`, `CONTRIBUTING.md`, modèles d'issue et de PR, badge CI, `.gitignore` (`launch.json`, `worktrees/`) | C | 2 h |
| 🔴 3 | Branche par défaut : PR de fusion de `feat/mvp` vers `main`, puis `main` par défaut ; CI, Dependabot et `CLAUDE.md` pointés vers `main` (décision 2) | C (PR), B (réglage) | 1 h |
| 🔴 4 | Supprimer les branches distantes déjà fusionnées (~49) | C, avec ton accord sur la liste | 10 min |
| 🔴 5 | Description et sujets du dépôt ; passage en public | B | 5 min |
| 🔴 6 | Réglages GitHub de la section 4 (règle de branche, secrets, Dependabot, CodeQL, signalement privé, Actions) | B (ou C avec accord, par `gh api`) | 15 min |
| 🔴 7 | Limite de débit, simultanéité et quota par clé (H1, H2) | C | ½ journée |
| 🔴 8 | Clé OpenRouter dédiée avec plafond, clés des testeurs (H4, H5) | B | 15 min |
| 🔴 9 | Déploiement sur Dokploy : HTTPS, délais, limites, variables, pages web coupées (H3, H6, H7, H10) | B, avec un mode d'emploi de C | 1 h |
| 🔴 10 | Note aux testeurs (H9) | C (texte), B (envoi) | 30 min |
| 🟡 11 | Recueil des retours des testeurs, avec consentement (H8) | Session LangSmith | à définir |
| 🟡 12 | Corriger la description de la release `bench-v1` (`make quality-fetch`) | B (ou C avec accord) | 2 min |
| 🟡 13 | Pare-feu de sortie, puis réactivation des pages web (H3) | B, avec un mode d'emploi de C | 1 h |
| 🟢 14 | Release de secours pour le corpus du banc lecture | C | 1 h |
| 🟢 15 | Code de conduite, image de partage, `CITATION.cff` | C | 30 min |
| 🟢 16 | En-têtes de sécurité au proxy, `--proxy-headers`, test de `QUIZTONIC_OPENROUTER_ZDR` | B, C | 1 h |

## Sources de cet audit

- gitleaks lancé le 2026-12-07 avec le binaire du hook pre-commit (v8.30.0), une fois avec `.gitleaks.toml`, une fois avec les règles par défaut seules, sur `--all`.
- Recherche dans toutes les différences de l'historique (`git log --all -p`) : adresses e-mail, chemins locaux, noms ; liste de tous les chemins jamais commités.
- Licences lues dans les métadonnées des paquets installés (`uv sync --locked`).
- Réglages GitHub lus avec `gh api`, en lecture seule. La protection de branche répond « dépôt public ou GitHub Pro requis ».
- Serveur Dokploy : liste des projets lue en lecture seule, sans rien changer.
