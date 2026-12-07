# Rendre QuizTonic public et le faire essayer

> **État au 2026-12-07** : décisions prises par Baptiste le 2026-12-07 ; la PR de publication est prête (page d'accueil en anglais, `SECURITY.md`, `CONTRIBUTING.md`, formulaires d'issue, guide du testeur), et une PR fusionne `feat/mvp` dans `main`. Il reste à Baptiste de fusionner, de changer la branche par défaut, de passer le dépôt en public et d'activer les réglages GitHub (section 6). Aucune instance hébergée : les testeurs lancent QuizTonic chez eux.

Deux objectifs : (1) rendre public le dépôt `Bptmn/quiztonic` comme projet open source de portfolio ; (2) faire essayer QuizTonic à quelques proches. « Pas parfait » suffit : ce document sépare ce qui bloque de ce qui est un plus.

## En bref

**Ce qu'on a vérifié.**

- **L'historique peut être publié tel quel.** gitleaks a scanné tout l'historique, toutes branches comprises (environ 310 commits) : aucune fuite. Les 23 alertes des règles par défaut sont des empreintes de questions dans les rapports de mesure, déjà exemptées. Aucune adresse e-mail personnelle (seulement l'adresse `noreply` de GitHub), aucun chemin `/Users/…`. Le dossier `.reviews/`, qui contient tes documents personnels, n'a jamais été commité, ni `launch.json`. Les 50 pull requests ne contiennent ni clé ni donnée personnelle.
- **Les licences sont en règle.** Code sous MIT. Aucune dépendance GPL ou AGPL. Chaque document du banc qualité a sa licence et son attribution, et les fichiers téléchargés sont sauvegardés dans une release GitHub.
- **La première impression est corrigée par la PR de publication** : page d'accueil en anglais avec schéma, mesures et points faibles, badges, `SECURITY.md`, `CONTRIBUTING.md`, formulaires d'issue et de PR.
- **Les essais se font sans serveur.** Un testeur clone le dépôt, met **sa** clé OpenRouter dans `.env` et lance `make demo` (ou Docker). Vérifié dans un clone neuf le 2026-12-07 : aucune autre clé n'est nécessaire, le mode relecture marche, et un quiz de 3 questions a coûté 0,005 $ (moins de 0,01 €) en 20 s.
- **Le retour des testeurs ne contient pas leurs documents.** `uv run quiztonic reviews summary --share` imprime des chiffres seulement (accord avec les réponses, difficulté ressentie, défauts cochés, coût, types de fichiers), à coller dans le formulaire « Retour de test ».

**Décisions prises par Baptiste (2026-12-07).**

1. **Publier ce dépôt tel quel**, historique gardé (section 1).
2. **`main` devient la branche par défaut.** La PR `feat/mvp` → `main` se fusionne sans conflit et sans réécrire l'historique : l'arbre obtenu est identique à `feat/mvp` (section 4).
3. **Réglages GitHub activés juste après la publication**, par Baptiste (liste exacte, section 6) ; il change lui-même la visibilité.
4. **Pas d'instance hébergée.** Les testeurs utilisent leur propre clé OpenRouter. La limite de débit, le quota par clé et le déploiement passent en « plus tard, si une instance ouvre » (section 5).
5. **LangSmith en région UE.** Le masquage des traces et le recueil de l'avis des testeurs dans LangSmith relèvent d'une autre session ; les testeurs gardent `LANGSMITH_TRACING=false`, la valeur de `.env.example`.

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
| `.claude/launch.json` | non (exclu par `.git/info/exclude`, propre à ta machine) | Garder en local. **Fait** : ajouté à `.gitignore`, avec `.claude/settings.local.json` et `.claude/worktrees/`, pour qu'un clone neuf ne puisse pas le commiter par erreur. Il contient l'empreinte d'une clé de démo, pas la clé elle-même. |

`CLAUDE.md` peut rester public. Il montre une façon de travailler avec un agent : règles, coûts annoncés, erreurs qui reviennent. Pour un portfolio d'ingénieur IA, c'est plutôt un atout. Le README anglais le dit en une ligne.

**Publier tel quel, ou recréer un dépôt neuf ?** Recommandation : **publier tel quel.**

- *Pour publier tel quel* : l'historique est propre. Les 380 commits et les 50 pull requests, avec leurs descriptions, montrent un projet mesuré et qui évolue, exactement ce que le portfolio veut montrer. La release `bench-v1` (41 Mo de documents du banc) reste en place. Rien n'est à réécrire.
- *Pour un dépôt neuf* : seulement une vitrine plus nette (un seul commit). Mais on perdrait les pull requests, il faudrait recopier la release, et on cacherait le travail qui fait la valeur du projet.
- *Ce qui deviendra visible* : les descriptions de PR en français, les lignes `Co-Authored-By: Claude`, les branches de travail (à nettoyer, section 6), les rapports de mesure avec leurs coûts en dollars. Rien de tout cela ne pose problème.

## 2. Licences

- **Code** : MIT (`LICENSE`, `pyproject.toml`), copyright Baptiste Veyrard 2026. Rien à changer.
- **Dépendances** (environnement verrouillé, 102 paquets, outils de développement compris) : MIT, BSD, Apache-2.0, ISC, PSF. Trois paquets sont sous MPL-2.0 : `certifi`, `pathspec` (outil de développement) et une partie d'`orjson`. Ce copyleft faible porte sur les fichiers eux-mêmes, et il est sans effet tant qu'on ne les modifie pas. `pypdfium2` embarque PDFium (BSD-3 et Apache-2.0). **Aucune GPL ni AGPL.** Dependabot rappelle déjà de vérifier la licence de tout nouveau paquet.
- **Image Docker** : la base `python:3.14-slim` contient des paquets Debian, dont certains sous GPL. C'est normal pour une image, et cela ne concerne le dépôt que si l'image est publiée (GHCR, par exemple). Les avis de licence restent alors dans l'image.
- **Données du banc qualité** : [`evals/datasets/bench-v1/LICENSE.md`](../evals/datasets/bench-v1/LICENSE.md) donne pour chaque document l'auteur, le titre, la source, la licence et les modifications (CC0, domaine public, CC BY, Licence Ouverte 1.0 et 2.0, CC BY-SA pour quelques fichiers de données). Le manifeste répète chaque licence. Le corpus du banc lecture ([`evals/datasets/corpus/LICENSE.md`](../evals/datasets/corpus/LICENSE.md)), les fixtures PDF et les fixtures de recherche ont leur propre `LICENSE.md`. Ces licences permettent toutes la redistribution.
- **Release `bench-v1`** : l'archive de 41 Mo, qui contient les PDF de HAL, DUMAS, Zenodo, data.gouv.fr, etc., deviendra publique avec le dépôt. Son `LICENSE.md` est en tête de l'archive, ce qui suffit pour la redistribuer. Une petite correction, à faire sur GitHub : la description de la release cite encore `make bench-fetch`, l'ancien nom, au lieu de `make quality-fetch`.
- **Corpus du banc lecture** : ses fichiers sont téléchargés depuis leurs adresses d'origine, avec contrôle d'empreinte, sans copie de secours. Le jour où un site retire un fichier, ce fichier manquera. Une release « corpus » sur le modèle de `bench-v1` réglerait ce point. C'est un plus.

## 3. Première impression

Un recruteur passe moins d'une minute sur la page d'accueil. Avant la PR de publication, il y trouvait un README français de 18 Ko qui commençait par le démarrage rapide.

| Point | Constat | Proposition, et ce qui est fait |
|---|---|---|
| README | En français, sans schéma ni résultats chiffrés en tête | Page d'accueil en anglais : ce que c'est, schéma, comment la qualité est mesurée, tableau honnête des résultats (points faibles compris), démarrage avec `make demo`, liens vers la documentation française. **Fait** : [`README.md`](../README.md) ; le README français devient [`README.fr.md`](../README.fr.md), lié depuis la page anglaise. |
| Documentation | En français (PRD, DESIGN, rapports) | La garder en français, et le dire clairement dans le README anglais. Traduire DESIGN (280 Ko) n'en vaut pas la peine. |
| Badges | Aucun | **Fait** : badge CI, licence MIT, Python 3.14. |
| `SECURITY.md` | Absent | Court fichier : signaler une faille par le signalement privé de GitHub (section 4), pas par une issue publique ; versions suivies : la branche par défaut. **Fait** : [`SECURITY.md`](../SECURITY.md). |
| `CONTRIBUTING.md` | Absent | Commandes (`make install`, `make lint typecheck test`), langues (code en anglais, docs en français), politique de licences des dépendances et des documents, aucune commande payante sans clé à soi. **Fait** : [`CONTRIBUTING.md`](../CONTRIBUTING.md). |
| Code de conduite | Absent | Facultatif, pas fait : un lien vers le Contributor Covenant 2.1 suffirait. |
| Modèles d'issue et de PR | Absents | Un modèle de bug (version, `request_id`, sans le document), un modèle de demande, un modèle de PR (cases : lint, typecheck, tests, DESIGN mis à jour). **Fait**, avec en plus un formulaire « Retour de test » bilingue (`.github/ISSUE_TEMPLATE/`). |
| Description et sujets du dépôt | Vides | À régler sur GitHub (section 6). Description : *Verified multiple-choice quizzes from documents: cited passages, cross-family verification, measured on a frozen benchmark.* Sujets : `llm`, `rag`, `langgraph`, `fastapi`, `quiz-generation`, `evaluation`, `benchmark`, `openrouter`, `langsmith`, `python`. |
| Branche par défaut | `feat/mvp` ; `main` figé au 4 décembre, 119 commits en retard | Décision 2 : PR de `feat/mvp` vers `main` en commit de fusion, puis `main` par défaut (section 4). |
| Branches | ~50 branches distantes, presque toutes déjà fusionnées | À faire (section 6) : supprimer les branches fusionnées. Garder `claude/bench-v1-human-spotcheck`, non fusionnée, ou la supprimer en connaissance de cause. Activer la suppression automatique après fusion. |
| `docs/superpowers/` | Plans de travail générés, déjà livrés | Les garder : l'index les marque comme archives. |

## 4. CI et réglages GitHub

**La CI aujourd'hui** (`.github/workflows/ci.yml`) : lint, mypy strict, environ 2 000 tests hors ligne, gitleaks sur tout l'historique de la PR, build et démarrage de l'image Docker. Les actions sont épinglées par empreinte de commit, les droits sont en lecture seule, et Dependabot (actions, uv, Docker) attend une semaine avant de proposer une version. C'est déjà au niveau d'un projet public sérieux.

**Ce que change la PR de publication** : déclencheurs de la CI (`pull_request`, `push` sur `main` et, pendant la transition, `feat/mvp`, plus `workflow_dispatch` pour relancer à la main ; les PR venues d'un fork passent sans secret, la CI n'en utilise aucun) ; `.gitignore` ; fichiers de la section 3. Dependabot vise la branche par défaut, quelle qu'elle soit.

**`feat/mvp` → `main`.** `main` contient l'historique de `feat/mvp` jusqu'au 4 décembre, plus un commit de fusion « écrasée » (*squash*) qui ne change aucun fichier. Une fusion d'essai (`git merge-tree`) passe sans conflit, et l'arbre obtenu est exactement celui de `feat/mvp`. Une PR `feat/mvp` → `main`, fusionnée avec **« Create a merge commit »**, suffit donc : pas de réécriture d'historique, pas de force-push. Ne pas la fusionner en *squash* ni en *rebase*, qui recréeraient l'écart. Après le changement de branche par défaut, les sessions ouvriront leurs PR vers `main`, et `CLAUDE.md` et la mémoire de Claude devront le dire (`feat/mvp` pourra être supprimée une fois les PR en cours rebasées).

**Réglages GitHub à activer juste après le passage en public** (décision 3 ; aucun n'est fait ; la plupart ne sont pas disponibles sur un dépôt privé avec un compte gratuit ; ordre et clics en section 6) :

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

**Après le passage en public** : d'après les règles du projet, Claude ne pousse plus directement. Tout passe par une PR avec la CI au vert.

## 5. Essais par les proches

**Décision 4 : pas d'instance hébergée.** Chaque testeur lance QuizTonic sur son ordinateur avec sa propre clé OpenRouter. Ses documents ne passent par aucun serveur de Baptiste, et chacun paie ses propres quiz (environ 0,02 € pour 10 questions).

**Le guide** : [`docs/tester-guide.md`](tester-guide.md) (en anglais depuis le passage de la documentation en anglais ; les copies françaises sont retirées), pour un non-développeur : créer une clé OpenRouter avec une limite, installer uv, cloner, coller la clé dans `.env`, `make demo` ; ou Docker ; faire un quiz ; relire ; envoyer son avis ; problèmes fréquents.

**Vérifié dans un clone neuf le 2026-12-07** (`git clone` de la branche de publication dans un dossier temporaire, clé OpenRouter passée seule, sans aucune autre variable) :

| Chemin | Résultat |
|---|---|
| Docker : `docker compose run --rm api quiztonic hash-key`, empreinte collée dans `.env`, `docker compose up -d --build` | Image construite, `/v1/ready` 200 (catalogue OpenRouter validé), sans clé : 401, avec la clé : 422 sur une requête vide (contrôle gratuit), `/demo` servie. Ici, il faut coller une empreinte dans `.env` en plus de la clé OpenRouter. |
| `make demo` | Dépendances installées, clé client jetable créée et acceptée, serveur prêt en 8 s, mode relecture actif dans `.reviews/` du clone. Un quiz de 3 questions sur un court texte : 3 livrées, 0,005 $ (moins de 0,01 €), 20 s, aucune trace LangSmith. Relecture enregistrée depuis la page. |
| `uv run quiztonic reviews summary --share` | Agrégats en Markdown, sans texte, nom de fichier ni chemin ; `git status` du clone reste propre (`.reviews/` et `.env` ignorés). |

**Le retour des testeurs, sans leurs documents.** Le mode relecture de `make demo` enregistre les jugements sur la machine du testeur. `quiztonic reviews summary --share` (nouveau) en imprime le résumé : nombre de quiz, accord avec les réponses annoncées, difficulté annoncée contre ressentie, défauts cochés, versions, modèles, types de fichiers, coût et durée médians. Il n'imprime ni énoncé, ni option, ni citation, ni nom de fichier, ni chemin ; les commentaires seulement avec `--comments`. Le testeur le colle dans le formulaire public « Retour de test » (bilingue, avec une case à cocher : « je n'ai collé aucun contenu de document »), ou l'envoie directement à Baptiste. Avec Docker, pas de mode relecture : le formulaire se remplit à la main.

**Limites connues de l'essai** : la page de test est en français ; sous Windows il faut WSL ou Docker ; le chemin Docker demande de copier une empreinte dans `.env`.

### Plus tard, si une instance ouvre

Rien de ceci n'est à faire tant que les testeurs utilisent leur propre clé. Si une instance partagée ouvre un jour (PRD Q-1, N-25), voici ce qu'il faudra d'abord.

| # | Exigence | Pourquoi | Comment | Qui | Effort |
|---|---|---|---|---|---|
| H1 | **Limite de débit et de simultanéité** (PRD F-23) | Sans elle, une clé peut lancer autant de quiz qu'elle veut : seule la limite de crédit arrête la dépense. | Code : 10 requêtes par minute et 2 quiz simultanés par clé, 4 au total (valeurs du PRD) ; 429 avec `Retry-After` ; compteurs en mémoire, une seule instance. | Claude (session dédiée) | ½ journée |
| H2 | **Quota par clé** (PRD N-25, « clés de démo à quota faible ») | Plafonner chaque testeur, par exemple 30 quiz par jour, pour qu'un seul ne vide pas le budget. | Code : un compteur journalier par clé, en mémoire (remis à zéro au redémarrage, ce qui est acceptable pour quelques testeurs) ; 429 `quota_exceeded`. Peut aller dans la même PR que H1. | Claude | 2 h |
| H3 | **Pare-feu de sortie, ou pages web coupées** (DESIGN §4.8) | Les contrôles du code sont une première ligne de défense. Sur un serveur partagé, le conteneur voit les autres services du même réseau Docker. | Pour commencer, `QUIZTONIC_WEB__ENABLED=false`. Plus tard, des règles `DOCKER-USER` (iptables) sur le sous-réseau du conteneur : refuser les plages privées, la boucle locale, le lien local et 169.254.169.254, et n'autoriser que les ports 80 et 443 en sortie. | Baptiste (serveur), avec un mode d'emploi de Claude | 0 (coupé) ou 1 h |
| H4 | **Clé OpenRouter dédiée avec plafond** | Isoler la dépense de l'instance de celle des mesures. | Nouvelle clé sur openrouter.ai, limite de 10 € par mois par exemple, remise à zéro mensuelle si le compte le propose. | Baptiste | 5 min |
| H5 | **Une clé client par testeur** | Pouvoir couper une personne et lire son usage. | `uv run quiztonic hash-key` une fois par testeur ; la clé s'envoie par un canal privé ; changer la liste demande un redémarrage. | Baptiste | 10 min |
| H6 | **HTTPS et délais du proxy** | La clé circule dans l'en-tête `Authorization`. Un quiz peut durer jusqu'à 120 s. | Traefik (Dokploy) avec un certificat Let's Encrypt. **Attention** : si le domaine passe par le proxy de Cloudflare, ce dernier coupe à 100 s. Il faut alors un sous-domaine en DNS seul, ou une échéance ramenée à 90 s. | Baptiste | 30 min |
| H7 | **Mode relecture éteint** | Il copie chaque document envoyé sur le disque du serveur (DESIGN C-49), ce qui est acceptable sur ta machine, pas sur une instance partagée. | Ne pas définir `QUIZTONIC_DEMO__REVIEW_DIR` (éteint par défaut hors `make demo`). | Baptiste | 0 |
| H8 | **Traces LangSmith** | Une trace contient les prompts, donc des extraits des documents des testeurs, gardés 14 jours, et tu peux les lire. | `LANGSMITH_TRACING=false` sur l'instance. Si la session LangSmith propose un recueil des retours, il faudra un consentement explicite dans la page et le masquage des entrées prévu par F-31. | Session LangSmith | — |
| H9 | **Note aux testeurs** | Ils doivent savoir où partent leurs documents. | Quelques lignes dans le message d'invitation, ou en tête de `/demo` : documents envoyés à OpenRouter puis aux fournisseurs des modèles (sans conservation ni entraînement, par politique) ; rien n'est stocké par QuizTonic ; pas de documents confidentiels ni de données personnelles d'autres personnes ; à qui écrire pour faire retirer quelque chose. | Claude (texte), Baptiste (envoi) | 30 min |
| H10 | **Limites du conteneur et journaux** | Sur un serveur partagé, un gros document ne doit pas affamer les voisins. | Limite de 2 Go de mémoire et 1 à 2 processeurs ; rotation des journaux Docker (`max-size`, `max-file`). | Baptiste | 15 min |

**Plus tard, si l'essai s'élargit** : en-têtes de sécurité HTTP posés par le proxy (CSP, HSTS, `X-Content-Type-Options`), `uvicorn --proxy-headers` pour la vraie adresse du client dans les journaux, restriction OpenRouter aux fournisseurs sans aucune conservation (`QUIZTONIC_OPENROUTER_ZDR=true`, à tester avec les modèles par défaut), une page de retour des testeurs sans copie du document.

#### Déploiement minimal envisagé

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
| **Le serveur Dokploy existant** (le plus simple) | 0 € de plus | Déjà en place, Traefik et les certificats sont gérés, déploiement depuis le dépôt GitHub | Hôte partagé : le pare-feu de sortie (H3) et les limites de ressources (H10) comptent davantage |
| Petit VPS dédié (Hetzner, OVH, Scaleway…) | ~5 € par mois | Isolation complète, pare-feu simple à poser | Un serveur de plus à tenir à jour |
| Service géré (Fly.io, Render, Railway, Cloud Run…) | 0 à 10 € par mois | Pas de serveur à gérer | Délai maximal des requêtes à vérifier pour chacun (120 s ; PRD Q-1), et pare-feu de sortie souvent impossible : pages web à laisser coupées |

## 6. Liste d'actions

### Ce que Baptiste clique, dans l'ordre

| # | Où | Quoi |
|---|---|---|
| 1 | PR de publication | Fusionner dans `feat/mvp`, comme d'habitude. |
| 2 | PR `feat/mvp` → `main` | Fusionner avec **« Create a merge commit »** (pas *squash*, pas *rebase*). |
| 3 | *Settings → General → Default branch* | Choisir `main`. |
| 4 | Branches | Supprimer les branches distantes déjà fusionnées (~50). Une session Claude peut le faire sur ton accord. `claude/bench-v1-human-spotcheck` n'est pas fusionnée : la garder ou la supprimer en connaissance de cause. Garder `feat/mvp` tant que des PR la visent. |
| 5 | Page d'accueil du dépôt, roue dentée de *About* | Description : *Verified multiple-choice quizzes from documents: cited passages, cross-family verification, measured on a frozen benchmark.* Sujets : `llm`, `rag`, `langgraph`, `fastapi`, `quiz-generation`, `evaluation`, `benchmark`, `openrouter`, `langsmith`, `python`. |
| 6 | *Settings → General* | *Features* : décocher *Wiki* et *Projects*. *Pull Requests* : garder *Allow merge commits* ; cocher *Automatically delete head branches*. |
| 7 | *Issues → Labels → New label* | Créer l'étiquette `feedback`, que pose le formulaire « Retour de test » (`bug` et `enhancement` existent déjà). |
| 8 | *Releases → bench-v1 → Edit* | Remplacer `make bench-fetch` par `make quality-fetch` dans la description. |
| 9 | *Settings → General → Danger Zone → Change visibility* | **Public.** |
| 10 | *Settings → Rules → Rulesets → New branch ruleset* | Nom `main` ; *Enforcement* : *Active* ; *Bypass list* : *Repository admin* ; *Target* : *Include default branch* ; cocher *Restrict deletions*, *Block force pushes*, *Require a pull request before merging* (0 approbation requise : tu travailles seul), *Require status checks to pass* avec `check`, `secrets` et `docker`, et *Require branches to be up to date*. |
| 11 | *Settings → Advanced Security* (ou *Code security*) | Activer *Private vulnerability reporting*, *Dependency graph*, *Dependabot alerts*, *Dependabot security updates*, *Secret Protection* avec *Push protection*, et *CodeQL analysis* en configuration *Default* (Python et GitHub Actions). |
| 12 | *Settings → Actions → General* | *Approval for running fork pull request workflows* : *Require approval for all external contributors*. *Workflow permissions* : *Read repository contents and packages permissions*, et laisser décochée la création de PR par Actions. |
| 13 | Une petite PR de test | Vérifier que la règle exige bien les trois contrôles. |
| 14 | Message aux testeurs | Leur envoyer le lien du [guide du testeur](tester-guide.md). |

### Ensuite (sessions Claude)

| Prio | Action | Qui | Effort |
|---|---|---|---|
| 🟡 | Dire dans `CLAUDE.md` et la mémoire de Claude que les PR visent désormais `main` ; retirer `feat/mvp` des déclencheurs de la CI une fois la branche supprimée | C, sur ton accord | 15 min |
| 🟡 | Lire les premiers retours de test et en tirer les corrections | C | — |
| 🟢 | Page de test en anglais (aujourd'hui en français seulement) | C | 2 h |
| 🟢 | Mode relecture et `reviews summary` dans le chemin Docker (volume pour `.reviews/`) | C | 1 h |
| 🟢 | Release de secours pour le corpus du banc lecture | C | 1 h |
| 🟢 | Code de conduite, image de partage, `CITATION.cff` | C | 30 min |
| ⚪ | Instance hébergée : section 5, « Plus tard, si une instance ouvre » | — | — |

## Sources de cet audit

- gitleaks lancé le 2026-12-07 avec le binaire du hook pre-commit (v8.30.0), une fois avec `.gitleaks.toml`, une fois avec les règles par défaut seules, sur `--all`.
- Recherche dans toutes les différences de l'historique (`git log --all -p`) : adresses e-mail, chemins locaux, noms ; liste de tous les chemins jamais commités.
- Licences lues dans les métadonnées des paquets installés (`uv sync --locked`).
- Réglages GitHub lus avec `gh api`, en lecture seule. La protection de branche répond « dépôt public ou GitHub Pro requis ».
- Serveur Dokploy : liste des projets lue en lecture seule, sans rien changer.
- Clone neuf de la branche de publication, le 2026-12-07 : chemins Docker et `make demo`, un quiz payé (0,005 $), relecture et `reviews summary --share` (section 5).
