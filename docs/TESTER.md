# Essayer QuizTonic : guide du testeur

*English: [TESTER.en.md](TESTER.en.md).*

Ce guide est pour vous si quelqu'un vous a demandé d'essayer QuizTonic et que vous n'êtes pas forcément développeur. Comptez 15 minutes la première fois. QuizTonic tourne **sur votre ordinateur**, avec **votre propre clé OpenRouter** : vos documents ne passent jamais par un serveur de l'auteur du projet.

## Ce qu'il vous faut

- **Un ordinateur sous macOS ou Linux.** Sous Windows, passez par WSL (un Linux dans Windows), ou prenez le chemin Docker plus bas.
- **Une clé OpenRouter**, avec un peu de crédit :
  1. créez un compte sur [openrouter.ai](https://openrouter.ai) et ajoutez du crédit : **5 € suffisent largement** ;
  2. créez une clé sur [openrouter.ai/keys](https://openrouter.ai/keys) et **fixez-lui une limite**, par exemple 2 € : elle ne pourra jamais dépenser plus ;
  3. gardez la clé (elle commence par `sk-or-`) : c'est **la seule** à mettre dans la configuration.
- **Combien ça coûte** : environ **0,02 € pour un quiz de 10 questions** tiré d'un texte ou d'un PDF, plus environ 0,04 € si le PDF a 30 pages scannées à lire. Avec 2 €, vous pouvez faire une centaine de quiz.

## Installer et lancer

### Chemin conseillé : `make demo`

1. **Installez uv**, l'outil qui installe Python et les dépendances. Dans un terminal :

   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

   Fermez le terminal et rouvrez-en un.

2. **Téléchargez QuizTonic** :

   ```bash
   git clone https://github.com/Bptmn/quiztonic.git
   cd quiztonic
   ```

3. **Mettez votre clé** : copiez le modèle de configuration, puis ouvrez `.env` dans un éditeur de texte et collez votre clé après `OPENROUTER_API_KEY=`. **Ne touchez à rien d'autre.**

   ```bash
   cp .env.example .env
   open -e .env        # macOS ; sous Linux : nano .env
   ```

4. **Lancez** :

   ```bash
   make demo
   ```

   La première fois, l'installation prend une minute ou deux. Puis le terminal affiche « QuizTonic est prêt ! » avec une **clé client** (elle commence par `qt_`, et elle est déjà copiée dans le presse-papiers sur macOS). La page de test s'ouvre dans votre navigateur.

5. **Pour arrêter** : `Ctrl+C` dans le terminal. La clé client cesse alors de marcher ; une nouvelle est créée au prochain `make demo`.

### Autre chemin : Docker

Si vous avez déjà [Docker Desktop](https://www.docker.com/products/docker-desktop/) :

1. Étapes 2 et 3 ci-dessus (télécharger, puis copier `.env.example` vers `.env` et y coller la clé OpenRouter).
2. Créez une clé client :

   ```bash
   docker compose run --rm api quiztonic hash-key
   ```

   La commande affiche une clé (`qt_…`) et son empreinte (64 caractères). **Gardez la clé** pour la page de test, et collez **l'empreinte** dans `.env`, après `QUIZTONIC_API_KEY_HASHES=`.
3. Lancez, puis ouvrez <http://localhost:8000/demo> :

   ```bash
   docker compose up -d --build
   ```

4. Pour arrêter : `docker compose down`.

Le mode relecture (plus bas) n'existe que dans le chemin `make demo`. Avec Docker, donnez votre avis directement dans le formulaire.

## Faire un quiz

1. Collez la **clé client** (`qt_…`) dans le champ en haut de la page.
2. Choisissez un document : PDF, Word, PowerPoint, OpenDocument, EPUB, sous-titres, image de texte, Markdown ou texte. Vous pouvez aussi coller un texte (500 caractères au moins) ou donner l'adresse d'une page web.
3. Réglez le nombre de questions et la difficulté, puis cliquez sur **Générer le quiz**. Comptez de 30 secondes à 2 minutes.
4. Répondez, puis cliquez sur **Corriger** : la page montre les bonnes réponses, l'explication, et le passage du document qui le prouve.

**Prenez des documents que vous connaissez bien** (un cours, un article, une notice) : c'est ainsi que vous verrez si les questions sont justes et intéressantes. Évitez les documents confidentiels ou qui contiennent des données personnelles d'autres personnes : leur texte part chez OpenRouter et chez les fournisseurs des modèles (sans conservation ni réutilisation, par réglage).

## Donner votre avis

Avec `make demo`, la page est en **mode relecture** : sous chaque question, vous pouvez dire si chaque réponse est vraie, fausse ou indéterminable, si la question vous a paru facile, moyenne ou difficile, et cocher ses défauts (ambiguë, détail sans intérêt, l'extrait ne prouve pas la réponse…). En bas du quiz, cliquez sur **Enregistrer la relecture**.

Vos relectures restent **sur votre ordinateur**, dans le dossier `.reviews/` du projet, avec une copie de vos documents. **Rien n'est envoyé.**

Quand vous avez relu quelques quiz :

1. Dans un **second terminal**, dans le dossier `quiztonic`, lancez :

   ```bash
   uv run quiztonic reviews summary --share
   ```

   La commande affiche un résumé : nombre de quiz, accord avec les réponses annoncées, difficulté ressentie, défauts cochés, coût et durée, types de fichiers. Elle **n'affiche ni le texte de vos documents, ni les questions, ni les noms de fichiers**. Ajoutez `--comments` si vous voulez joindre vos commentaires, et relisez-les avant d'envoyer : ils ne doivent pas recopier vos documents.

2. Ouvrez le formulaire **[Retour de test](https://github.com/Bptmn/quiztonic/issues/new?template=test_feedback.yml)** (compte GitHub gratuit nécessaire). Collez-y le résumé et ajoutez vos impressions. Le formulaire est public : n'y mettez **jamais** un document, un extrait ou une capture d'écran qui en montre le contenu.

   Sans compte GitHub, ou si vous préférez rester discret, envoyez le même résumé directement à la personne qui vous a invité.

Les questions les plus utiles : les questions étaient-elles justes ? intéressantes ? le passage cité prouve-t-il la réponse ? la difficulté correspond-elle ? qu'est-ce qui vous a gêné ?

## En cas de problème

| Message | Que faire |
|---|---|
| `uv est introuvable` | Refaites l'étape 1, puis rouvrez le terminal. |
| `Le fichier .env est introuvable` | Lancez `cp .env.example .env` dans le dossier `quiztonic`. |
| `Le port 8000 est déjà occupé` | Lancez `make demo PORT=8001`, ou suivez la suggestion affichée. |
| `le contrôle du catalogue OpenRouter échoue` | Vérifiez votre connexion. Si elle va bien, le terminal affiche la raison. |
| Le quiz échoue avec `credit_limit_reached` | La limite de votre clé OpenRouter est atteinte : relevez-la sur openrouter.ai. |
| Le quiz échoue avec une erreur 401 | La clé client collée n'est pas la bonne : reprenez celle que le terminal affiche (elle change à chaque `make demo`). |

Pour signaler un bug, utilisez le [formulaire de bug](https://github.com/Bptmn/quiztonic/issues/new?template=bug_report.yml), sans document joint. Le numéro `request_id` affiché sous une erreur aide beaucoup.
