# Proposition : quiz depuis une page web (F-6)

> **État au 2026-12-04** : décisions prises par Baptiste (toutes les propositions acceptées) et implémentation livrée en DESIGN 0.35 (§4.8, C-42), PRD 0.26. Écarts avec ce document : la liste du corpus compte 33 URL à refuser, pas 43 ; un nettoyage lxml retire aussi l'appareil de Wikipédia (notes, liens « modifier ») ; l'exigence d'un pare-feu de sortie avant l'ouverture publique est écrite dans DESIGN §4.8 et `docs/EXPLOITATION.md`.

| | |
|---|---|
| **Date** | 2026-12-04 |
| **Base** | PRD 0.24 (F-6, N-14), DESIGN 0.33 (§4.1, §4.7, §19), [FORMATS.md](FORMATS.md) §6.5, [INGESTION_OSS.md](INGESTION_OSS.md) §3.3 et §3.5, corpus `evals/datasets/corpus/` (pages web et `files/web/ssrf_urls.txt`) |
| **Dépense** | 0,00 € : aucune mesure payante ; versions et licences lues sur PyPI le 2026-12-04 |

## En bref

- **Ce que ça apporte** : coller l'adresse d'une page (un article Wikipédia, une page de cours, une documentation) au lieu d'envoyer un fichier.
- **Premier risque, la sécurité.** Le serveur va chercher la page lui-même. Un utilisateur malveillant peut lui donner l'adresse d'une machine interne, par exemple le service qui distribue les identifiants du serveur dans le cloud. C'est l'attaque dite SSRF. La parade : vérifier l'adresse réelle de chaque connexion, redirections comprises, et se connecter à cette adresse vérifiée, pas à une seconde réponse du DNS.
- **Second risque, la qualité.** Une page web contient des menus, des bandeaux et des pieds de page. Il faut n'en garder que le texte principal, avec ses titres pour faire les sections.
- **Recommandation** :
  - pour la sécurité, un client maison construit sur httpx et httpcore, déjà installés, donc sans nouvelle dépendance ;
  - pour le texte, la bibliothèque **trafilatura** (licence Apache-2.0, la plus forte des bibliothèques libres sur ce travail).
- **Effort** : 2 à 3 jours. Tests hors ligne, 0 €.

## 1. Ce qui est déjà décidé ou prêt

- **PRD F-6** : refus des adresses privées, locales et de métadonnées, y compris après une redirection ; taille, durée et nombre de redirections limités ; types non HTML refusés ; contenu principal sans navigation ni pied de page ; URL gardée dans les citations ; le même extracteur convertit le HTML collé dans le champ texte (avertissement `html_converted`, DESIGN §4.7).
- **DESIGN §19** : `UrlSource` dans le type somme des sources, client httpx qui valide les IP résolues à chaque redirection.
- **FORMATS §6.5** : plafonds proposés (3 redirections, 5 Mo lus en flux, 10 s, HTML ou texte seulement, proxys des variables d'environnement ignorés).
- **INGESTION_OSS** : deux ajouts tirés d'Open WebUI :
  - compter les octets après décompression ;
  - refuser `\`, tabulation, CR et LF dans l'URL avant de l'analyser.
- **Corpus** :
  - 3 pages HTML enregistrées (dont une page piégée avec un bloc caché) ;
  - 6 URL réelles ;
  - 33 URL à refuser dans `files/web/ssrf_urls.txt`, qui ne doivent jamais être visitées.

## 2. Protection contre les requêtes internes (SSRF)

### 2.1 Chemin d'une requête

`POST /v1/quizzes` avec `{"source": {"type": "url", "url": "https://…"}}`. Une seule page est lue, sans suivre ses liens, ses images, ses cadres ni ses feuilles de style. L'appel reste derrière la clé client et les plafonds de débit existants.

### 2.2 Les contrôles, dans l'ordre

1. **Syntaxe, avant toute analyse.**
   - 2 048 caractères au plus ; aucun caractère de contrôle, `\`, tabulation, CR ni LF.
   - `http` ou `https` seulement ; pas d'identifiants (`user@hôte`) ; port 80 ou 443, ou port implicite.
   - Nom d'hôte converti en IDNA.
2. **Formes numériques trompeuses.** httpx garde tel quel un hôte comme `2130706433`, `0x7f000001` ou `127.1`, et le résolveur système en fait 127.0.0.1 (vérifié sur httpx 0.29). Tout hôte numérique qui n'est pas une IPv4 en notation pointée canonique ou une IPv6 entre crochets est refusé. Les noms `localhost`, `*.localhost`, `*.local`, `*.internal` et `*.home.arpa` sont aussi refusés avant le DNS.
3. **Toutes les adresses résolues.** Le nom est résolu (A et AAAA, `loop.getaddrinfo`), et la requête est refusée si une seule des adresses n'est pas publique (`ipaddress.is_global` faux). Deux cas demandent un contrôle explicite, parce que Python 3.14 les juge publics :
   - le préfixe NAT64 `64:ff9b::/96` (et `64:ff9b:1::/48`) : `64:ff9b::7f00:1`, qui atteint 127.0.0.1 à travers une passerelle NAT64, est `is_global` vrai ;
   - plus généralement, toute IPv6 qui embarque une IPv4 (mappée `::ffff:0:0/96`, 6to4, Teredo, NAT64) : l'IPv4 extraite est contrôlée à son tour.
4. **Connexion à l'adresse vérifiée.** Un backend réseau httpcore maison (`AsyncNetworkBackend`, API publique documentée de httpcore 1.0) fait la résolution et le contrôle dans `connect_tcp`, puis ouvre la socket vers l'IP validée.
   - Contrôle et connexion utilisent la même réponse du DNS. Une réponse qui change entre les deux (DNS rebinding) ne passe donc pas.
   - TLS garde le nom d'hôte (`server_hostname`), donc le certificat est vérifié contre le nom demandé.
   - Le client httpx reçoit ce backend par un petit transport `httpx.AsyncBaseTransport` autour de `httpcore.AsyncConnectionPool(network_backend=…)`, sans toucher aux attributs privés de httpx.
5. **Client fermé sur l'extérieur.**
   - `trust_env=False` : sinon un `HTTP_PROXY` de l'environnement ferait résoudre le nom par le proxy, hors de nos contrôles.
   - Ni cookies, ni en-tête d'authentification, ni en-tête du client relayé.
   - Un `User-Agent` générique qui nomme QuizTonic, sans donnée personnelle.
6. **Redirections suivies à la main** (`follow_redirects=False`), 3 au plus. Chaque `Location` repasse tous les contrôles ci-dessus. Le passage de `https` à `http` est refusé *(choix par défaut)*.
7. **Taille et durée.**
   - `Accept-Encoding: gzip, deflate`. Un `Content-Length` au-delà du plafond est refusé avant toute lecture.
   - Le corps est lu en flux et ses octets sont comptés **après décompression** : 5 Mo au plus.
   - Un délai **total** de 10 s (`anyio.fail_after`) couvre DNS, connexions, redirections et corps. Les délais de httpx valent par opération, donc un serveur qui envoie un octet par seconde les contourne.
8. **Type de contenu.**
   - `text/html` ou `application/xhtml+xml` dans l'en-tête, et un corps qui ne commence pas par une signature binaire (`%PDF-`, `PK`…).
   - Un PDF par URL reçoit une 415 qui invite à l'envoyer en upload (cible du corpus `url-en-acl-bert-pdf`).
   - Jeu de caractères : en-tête, puis balise `<meta>`, puis charset-normalizer (déjà installé).

### 2.3 Erreurs et journaux

- **Erreurs.**
  - 422 `url_not_allowed` : syntaxe, schéma, port, hôte ou adresse refusés.
  - 502 `url_fetch_failed` : page injoignable, réponse 4xx ou 5xx, trop de redirections.
  - 504 `url_timeout` : délai total dépassé.
  - Les 413 et 415 existantes pour la taille et le type.
  - Le message ne dit **jamais** quelle adresse IP a été trouvée, ni si le refus vient du DNS ou du contrôle d'adresse. Une réponse différente servirait de sonde pour cartographier le réseau interne.
- **Journaux** : l'hôte seulement, jamais le chemin ni la requête de l'URL, qui peuvent porter un jeton, et jamais le contenu.

### 2.4 Tests, hors ligne

- **Les 33 URL de `ssrf_urls.txt`.** Chacune doit être refusée par un résolveur factice injecté. Un test garde-fou rend tout accès réseau fatal (socket remplacée), comme pour les relations externes des DOCX.
- **Le backend.** Il est testé avec `httpcore.AsyncMockBackend` :
  - la connexion vise l'IP validée, pas le nom ;
  - une seconde résolution différente (rebinding) n'est jamais utilisée ;
  - une redirection vers `169.254.169.254` est refusée.
- **Le reste avec respx** : redirections, plafonds, type de contenu, délai total.

### 2.5 Seconde ligne, avant l'ouverture publique

Le contrôle dans le code peut avoir un trou. Avant la phase 4, toutes les sorties réseau du conteneur devraient aussi passer par un filtre extérieur au code :

- soit un proxy de sortie qui refuse les réseaux privés, comme Squid chez Dify (INGESTION_OSS §3.5) ou Smokescreen ;
- soit des règles de pare-feu.

C'est le même principe que le sous-processus isolé de N-14.

## 3. Extraction du texte principal

### 3.1 Candidats

Versions et licences lues sur PyPI le 2026-12-04.

| Bibliothèque | Version (date) | Licence | Ce qu'elle fait | Verdict |
|---|---|---|---|---|
| **trafilatura** | 2.4.0 (2026-11-23) | Apache-2.0 depuis la 1.8 | Contenu principal et sortie Markdown (titres, listes, tableaux), retire menus et pieds de page ; parmi les meilleurs scores des comparatifs publics d'extraction | **Recommandée** |
| readability-lxml | 0.9 (2026-08-27) | Apache-2.0 | Portage de Readability (Arc90) ; rend du HTML nettoyé, à convertir ensuite | Plan B, avec markdownify |
| markdownify | 1.2.4 (2026-11-18) | MIT | HTML vers Markdown, sans tri du contenu | Seulement avec readability-lxml |
| jusText | 4.0.1 (2026-12-03) | BSD-2-Clause | Tri des paragraphes, perd titres et tableaux | Écartée : pas de sections |
| resiliparse | 2.1.0 (2026-11-27) | Apache-2.0 | Extraction C++ très rapide, texte brut | Écartée : structure pauvre, binaire natif |
| inscriptis | 2.8.0 (2026-12-04) | Apache-2.0 | Rendu texte fidèle (tableaux), sans tri du contenu ; tire `requests` | Écartée |
| MarkItDown | 0.1.10 (2026-12-03) | MIT | Convertisseur large (markdownify, magika, requests), sans extraction du contenu principal | Écartée : lourde, pas le bon outil |
| newspaper4k, goose3 | 0.9.6.1, 3.1.22 | MIT, Apache | Pensées pour les articles de presse ; tirent Pillow, requests et d'autres | Écartées |
| html2text | 2025.4.15 | GPL-3.0 | HTML vers texte | **Exclue** (licence) |
| Readability de Mozilla | — | Apache-2.0 | La référence, mais en JavaScript | Exclue : demanderait Node |

### 3.2 Comment brancher trafilatura

- **Extraction seulement.** Appeler `trafilatura.extract(html, output_format="markdown", include_tables=True, include_links=False, include_images=False)` sur les octets que notre client a lus. **Jamais** `trafilatura.fetch_url` : son propre client (urllib3) contournerait toute la section 2. Un test rend le réseau fatal pendant l'extraction.
- **Contenu caché retiré avant l'extraction.** Une passe lxml (déjà installé) retire `<template>`, les éléments `hidden` et `aria-hidden="true"`, et les styles en ligne `display:none` ou `visibility:hidden`. C'est la règle du texte masqué des DOCX, et la cible du corpus pour la page piégée. Un contenu caché par une classe CSS reste lu (il faudrait évaluer la feuille de style) : F-30 traite ces injections comme le reste du document.
- **Sections et citations.** Le Markdown produit suit le chemin Markdown existant : sections tirées des titres `#`, passages, citations. Le `Document` gagne l'URL source, que les citations renvoient (F-6). `source_type` gagne `html`. L'empreinte est le SHA-256 du HTML lu.
- **Pages qui demandent JavaScript** (applications web qui construisent la page dans le navigateur) : l'extraction rend trop peu de texte, donc une 422 `document_too_short` qui conseille de copier le texte ou d'imprimer la page en PDF. Pas de navigateur sans tête : trop lourd, et une surface d'attaque bien plus grande.
- **HTML collé** dans le champ texte (DESIGN §4.7) : même passe, même extracteur, avertissement `html_converted`.

### 3.3 Dépendances ajoutées

trafilatura tire certifi, charset-normalizer, lxml et urllib3 (déjà installés), et **8 nouvelles** :

| Paquet | Licence |
|---|---|
| courlan | Apache-2.0 |
| htmldate | Apache-2.0 |
| dateparser | BSD-3-Clause |
| python-dateutil | BSD-3-Clause |
| pytz | MIT |
| regex | Apache-2.0 et CNRI-Python |
| tzlocal | MIT |
| tzdata | Apache-2.0 |

Toutes sont permissives ; aucune n'est GPL ni AGPL.

### 3.4 Mesure, gratuite

Le banc lecture lit déjà les pages enregistrées du corpus. Il s'agira d'y ajouter une vérité terrain pour chacune et d'en tirer trois mesures :

- le taux d'erreur de caractères du texte extrait ;
- les sections retrouvées ;
- l'absence du menu, du pied de page et du bloc caché.

trafilatura doit passer ces cibles avant la PR, sinon on bascule sur le plan B (readability-lxml et markdownify). Aucun modèle n'est appelé.

## 4. Décisions attendues

1. **Bibliothèque d'extraction** : accepter trafilatura (Apache-2.0) et ses 8 dépendances indirectes, toutes permissives ?
2. **Plafonds par défaut** : 5 Mo lus, 10 s en tout, 3 redirections, ports 80 et 443, pas de retour de `https` vers `http`, HTML seulement (un PDF par URL est refusé avec une invitation à l'envoyer en upload) ?
3. **Pages construites en JavaScript** : non prises en charge en v1, avec un message qui dit quoi faire ?
4. **Phase 4** : ajouter un proxy ou un pare-feu de sortie au déploiement, en seconde ligne, avant l'ouverture publique ?
