# Benchmark des modèles — design (2026-12-02)

> **Archivé** : spécification livrée le 2026-12-02 ; ne pas réexécuter. L'état actuel est dans DESIGN.md et docs/STATUS.md.

Statut : **validé** par l'auteur le 2026-12-02 (garde-fous §5, approche B, budget, bascule par défaut selon la règle).
Références : PRD 0.7 (O4, O5, F-25, F-38, §10.1, §10.3), DESIGN 0.8 (§10, §11.2, §15, C-17 à C-20), `evals/results/COST.md`.

## 1. Intention

Le PRD 0.7 fixe la cible de coût à **0,001 $ par question livrée**. La configuration du MVP en coûte environ 0,0028 $ :
- génération `anthropic/claude-haiku-5.5` ;
- vérification `openai/gpt-6-luna`.

Les deux modèles coûtent 0,10 $ en entrée et 0,50 $ en sortie par million de tokens.

Le tour du 2026-12-01 a montré qu'aucun levier indépendant du modèle ne baisse ce coût au-delà du bruit de mesure (DESIGN C-20). Le levier restant est le choix des modèles (O5, F-38) : trouver la configuration **la moins chère qui atteint les cibles de qualité**, et pouvoir refaire ce choix en une commande quand de nouveaux modèles sortent. L'auteur prévoit que les modèles changent pendant le benchmark lui-même.

## 2. Objectifs, non-objectifs, anti-objectifs

**Objectifs.**
- Une commande rejouable qui évalue une liste versionnée de modèles candidats pour une tâche, toutes les autres tâches fixées (« un facteur à la fois », F-38), avec un plafond de dépense par exécution.
- Un rapport versionné par exécution : une ligne par candidat, avec :
  - le coût par question livrée ;
  - la qualité ;
  - le respect de chaque garde-fou ;
  - le candidat retenu par la règle de décision (§5).
- Un rejeu hors ligne du vérifieur : les questions candidates déjà enregistrées par les evals sont soumises à un vérifieur candidat, et ses verdicts sont comparés à ceux du vérifieur de référence, sur exactement les mêmes questions.
- Une nouvelle configuration par défaut si un candidat passe la règle de décision, documentée dans PRD Q-2, DESIGN §10.2 et `.env.example`.

**Non-objectifs (ce tour).**
- Aucun prompt adapté à un modèle. Tous les candidats reçoivent les prompts actuels, sans changement : c'est la condition de l'auteur pour que les résultats restent indépendants du modèle.
- Pas de nouveau juge. `google/gemini-4-hydrogen` reste le juge, pour garder les résultats comparables à l'historique. Il n'est toujours pas calibré (N-3 est une tâche à part).
- Pas d'élargissement du corpus. La suite `mini` (4 documents, 36 questions) reste le jeu de mesure. Un corpus plus large relève de N-1 et Q-4 (itération 1, tâche à part).
- Pas de graphique coût/qualité pour l'instant. Le rapport donne un tableau ; le graphique demandé par F-38 viendra avec le README final (N-24).
- Pas de profils par requête (F-28) ni de bascule automatique (F-27).
- Pas de modèles `:batch` : ils sont asynchrones, donc incompatibles avec l'API synchrone limitée à 120 s.

**Anti-objectifs (échec même si le coût baisse).**
- Une configuration moins chère qui livre des questions infidèles au document ou avec une clé fausse.
- Un choix fondé sur un seul run, alors qu'un run varie d'environ 10 points.
- Un benchmark qui dépense sans plafond, ou qui lit le fichier `.env`.

## 3. Contraintes

- **Règle de famille (F-25, D7)** : le vérifieur et le générateur viennent de familles différentes (préfixe du fournisseur). Pendant les étapes « générateur », le vérifieur reste `openai/gpt-6-luna`, donc aucun générateur candidat `openai/*`.
- **Indépendance du juge** : aucun générateur ni vérifieur candidat de la famille du juge (`google/*`), pour éviter que le juge favorise un modèle de sa propre famille.
- **Capacités du catalogue** : `structured_outputs` est requis, avec un contexte d'au moins 32 000 tokens. Le réglage `reasoning` est validé contre `supported_efforts` (C-17).
- **Politique de données (N-26)** : `data_collection: deny` reste envoyé. Un candidat sans fournisseur compatible échoue au test rapide et sort de la liste.
- **Prompts** : les fichiers de prompts ne sont jamais modifiés pendant une exécution, car ils sont relus à chaque appel.
- **Dépense** : le benchmark utilise les crédits OpenRouter de l'auteur.
  - Le plafond par commande est un argument obligatoire.
  - Le budget total du tour est de 7 $ au plus.
  - Un run avec juge coûte environ 0,60 $ de juge en plus de la génération.

## 4. Approches envisagées

| Approche | Principe | Avantages | Inconvénients | Choix |
|---|---|---|---|---|
| A. Protocole manuel | Variables d'environnement par candidat (`QUIZTONIC_MODELS__GENERATION=…`), `quiztonic eval --repeat 3`, journal écrit à la main comme `COST.md` | Aucun code ; démarrage immédiat | Pas rejouable en une commande ; F-38 reste ouvert ; erreurs de recopie possibles ; pas de rejeu du vérifieur, donc des comparaisons bruitées | Non |
| **B. Commande `benchmark` et rejeu du vérifieur** | Fichier de candidats versionné, boucle sur `run_eval` avec la tâche modifiée et un plafond, règle de décision appliquée par le code, rapport JSON et Markdown, plus une commande de rejeu du vérifieur | Satisfait F-38 ; rejouable dès qu'un modèle sort ; la règle de décision est testée ; le rejeu compare les vérifieurs sur les mêmes questions, donc avec beaucoup moins de bruit | Environ 5 tâches de développement en TDD avant les mesures payantes | **Recommandée** |
| C. Expériences LangSmith seules | Chaque run envoie déjà une expérience ; comparaison dans l'interface | Rien à coder | Ni règle de décision, ni plafond, ni résultat versionné dans le repo ; dépend d'un service tiers | Non |

## 5. Métrique et règle de décision

**Métrique principale** : coût par question livrée (PRD §10.1), moyenne sur 3 runs, avec l'étendue min–max.

**Garde-fous**. Une configuration est éligible si elle les respecte tous. Proposition à valider, voir §9 :

| Garde-fou | Seuil | Mesuré sur |
|---|---|---|
| Fidélité | ≥ 95 % (PRD §10.3) | run avec juge ; chaque échec est relu à la main |
| Clé exacte | ≥ 95 % (PRD §10.3) | run avec juge ; chaque échec est relu à la main |
| Justesse de difficulté | ≥ 75 % (PRD §10.3) | run avec juge |
| Distracteurs plausibles | pas plus de 7 points sous la référence (bruit du juge sur 36 questions), car aucune configuration n'atteint encore la cible PRD de 90 % | run avec juge |
| Livraison | ≥ 95 % (PRD §10.3), moyenne sur 3 runs | runs sans juge |
| Latence p95 | ≤ 90 s (PRD §10.3), moyenne sur 3 runs | runs sans juge |
| Citations valides | 100 % | tous les runs |

**Règle.**
- Parmi les configurations éligibles, on retient la moins chère.
- Deux configurations dont les étendues de coût sur 3 runs se chevauchent sont à égalité de coût. On départage par la qualité jugée (fidélité et clé, puis difficulté, puis distracteurs), puis par la latence p95.
- Si aucune configuration éligible n'atteint 0,001 $, le rapport publie la frontière, et on retient la configuration éligible la moins chère si elle coûte moins que la référence. La cible de coût est alors révisée avec ces chiffres (PRD §10.3, v0.7).
- Si aucune configuration éligible ne coûte moins que la référence, la configuration actuelle reste en place.

**Révision de l'auteur (2026-12-02, après les étapes 1 à 5).** La cible de 0,001 $ est abandonnée (PRD 0.8). Le critère devient le meilleur rapport prix/qualité :
- La fidélité et la clé exacte (≥ 95 %) restent des limites dures.
- Au-dessus de ces limites, le choix est argumenté sur la frontière entre le coût par question livrée et la qualité jugée (moyenne de la fidélité, de la clé, de la difficulté et des distracteurs).
- La règle codée de `quiztonic benchmark` (la moins chère des configurations éligibles) reste un outil de tri, mais ne décide plus seule.

## 6. Protocole (entonnoir)

| Étape | Contenu | Coût estimé |
|---|---|---|
| 0 | Filtre du catalogue (gratuit), puis test rapide de sortie structurée de chaque candidat (`python -m quiztonic.llm.openrouter --smoke`) | ≈ 0,01 $ (fait le 2026-12-02, §7) |
| 1 | Run de référence **avec juge** de la configuration actuelle (`9630741d`) : la justesse de difficulté du code actuel n'a jamais été mesurée | ≈ 0,70 $ |
| 2 | Tri des générateurs : 1 run sans juge par candidat, vérifieur `gpt-6-luna`. On écarte un candidat qui livre moins de 90 %, qui coûte au moins autant que la référence ou qui rencontre des erreurs du fournisseur | ≈ 0,60 $ |
| 3 | Confirmation des générateurs : 3 runs pour les 3 meilleurs. Pour les 2 premiers, 3 runs de plus avec un effort de raisonnement plus bas, si le catalogue en accepte un | ≈ 1,10 $ |
| 4 | Rejeu du vérifieur : chaque vérifieur candidat juge les questions déjà enregistrées le 2026-12-01 par les runs où le vérifieur et ses prompts étaient ceux d'aujourd'hui (`9630741d` et `5fcda47c` : environ 400 questions, dont 243 acceptées et environ 155 rejetées par le vérifieur). On mesure l'accord avec la référence, les rejets de fidélité ou de clé manqués (critique) et le coût par vérification. Le vérifieur de référence `gpt-6-luna` est rejoué lui aussi : son accord avec lui-même donne le plancher de bruit, sans lequel l'accord des candidats ne s'interprète pas *(choix du contrôleur)* | ≈ 0,15 $ par vérifieur, ≈ 0,25 $ pour le contrôle, ≈ 0,85 $ en tout |
| 5 | Confirmation des vérifieurs : meilleur générateur avec les 2 meilleurs vérifieurs, 3 runs chacun | ≈ 0,30 $ |
| 6 | Runs finaux **avec juge** des 2 configurations finalistes | ≈ 1,40 $ |
| | **Total** | **≈ 4,95 $** (plafond du tour : 7 $) |

Un résultat surprenant (un candidat très bon ou très mauvais, une égalité) peut justifier 3 runs de plus. Cela se décide dans la limite du plafond et se note dans le journal.

## 7. Candidats (catalogue OpenRouter du 2026-12-02)

Le filtre retient les modèles à `structured_outputs`, avec un contexte d'au moins 32 000 tokens, un prix de sortie inférieur à celui de la référence, et ni `:batch` ni `google/*`. Le résultat du test rapide est indiqué pour chaque modèle. Prix : entrée / sortie, en $ par million de tokens.

Le test rapide comprend un appel de génération et un appel au schéma `Verification` (rôle du juge) sur le candidat, plus une vérification par `gpt-6-luna`. L'effort de raisonnement reste celui du modèle par défaut. Le coût d'un appel unique est très bruité : il ne sert qu'à repérer les écarts grossiers.

| Modèle | Prix | Effort (défaut) | Test rapide | Coût d'un appel : génération / vérification | Rôle au benchmark |
|---|---|---|---|---|---|
| `anthropic/claude-haiku-5.5` (référence) | 0,10 / 0,50 | max…none (medium) | OK | 0,00032 $ / — | référence |
| `openai/gpt-6-luna` (référence) | 0,10 / 0,50 | max…none (medium) | OK | — / 0,00028 à 0,00039 $ | référence |
| `deepseek/deepseek-v4.1-flash-1017` | 0,02 / 0,20 | max, high, low, none (high) | OK | 0,00037 $ / 0,00030 $ | générateur, vérifieur |
| `deepseek/deepseek-v4-flash-0731` | 0,046 / 0,27 | max, high, low, none (high) | OK | 0,00019 $ / 0,00029 $ | générateur, vérifieur |
| `upstage/solar-mini4` | 0,05 / 0,20 | max…none (medium) | OK | 0,00015 $ / 0,00014 $ | générateur, vérifieur |
| `upstage/solar-mini-4-5` | 0,01 / 0,04 | max…none (medium) | OK, 0,9 s | 0,00002 $ / 0,00003 $ | générateur, vérifieur |
| `mistralai/mistral-small-3.2-24b-instruct` | 0,075 / 0,20 | sans réglage | OK | 0,00016 $ / 0,00014 $ | générateur, vérifieur |
| `inclusionai/ling-3.0-flash` | 0,021 / 0,063 | non publié | OK | 0,00017 $ / 0,00017 $ | générateur, vérifieur |
| `nvidia/nemotron-3-nano-30b-a3b` | 0,06 / 0,24 | non publié | OK | 0,00073 $ / 0,00029 $ | générateur |
| `thinkingmachines/inkling-2-mini` | 0,06 / 0,24 | max…none (high) | OK | 0,0012 $ / 0,00078 $ | générateur, effort plus bas à l'étape 3 s'il passe l'étape 2 |
| `openai/gpt-oss-120b` | 0,03 / 0,19 | high, medium, low ; obligatoire (medium) | OK | — / 0,00035 $ | vérifieur seulement (famille du vérifieur actuel) |
| `qwen/qwen3.5-flash-02-23` | 0,065 / 0,26 | — | 404 : aucun fournisseur compatible avec la politique de données, probablement | écarté |
| `meta/muse-spark-1.3-contributor` | 0,10 / 0,20 | — | 404 : même cause probable | écarté |
| `openai/gpt-5-nano` | 0,05 / 0,40 | — | 400 : requête refusée (schéma strict, probablement) | écarté |
| `tencent/hy4-flash` | 0,07 / 0,28 | — | génération hors délai (90 s) | écarté |

Trois constats :
- Le prix au token ne prédit pas le coût d'un appel. `deepseek-v4.1-flash-1017` et `inkling-2-mini` coûtent 2 à 5 fois moins cher au token que Haiku, mais autant ou plus par appel, car leur effort par défaut (`high`) produit beaucoup de raisonnement. Cela confirme le choix du coût par question livrée comme métrique.
- `solar-mini-4-5` répond en moins d'une seconde pour un coût presque nul. C'est le plus prometteur pour le coût, et le plus suspect pour la qualité.
- La liste des vérifieurs est fixée après l'étape 3 : `gpt-oss-120b`, plus au plus 3 modèles de la liste ci-dessus dont la famille diffère de celle du générateur retenu.

Coût réel du test rapide : environ 0,01 $.

## 8. Ce qui est construit (laissé au plan)

- `evals/benchmark/candidates.toml` (versionné) : par tâche, les identifiants des candidats et, en option, un effort de raisonnement.
- `quiztonic benchmark --task {generation,verification} --candidates FILE --repeat N --budget-usd X [--no-judge]`. Pour chaque candidat :
  - remplacer le modèle de la tâche, et l'effort si le fichier en donne un ;
  - revalider la règle de famille et le catalogue ;
  - appeler `run_eval` ;
  - additionner la dépense réelle, et s'arrêter **avant** un candidat dès que la dépense cumulée plus le coût du dernier candidat dépasserait le plafond.

  Il écrit `evals/benchmark/<date>_<task>_<hash>.{json,md}` : une ligne par candidat, les garde-fous et le choix selon §5. Chaque run reste aussi un rapport d'évaluation ordinaire dans `evals/results/`.
- `quiztonic replay-verifier --from <rapport.json>… --model ID [--reasoning EFFORT] --budget-usd X`. Pour chaque question enregistrée qui a atteint le vérifieur :
  - reconstruire l'index du document ;
  - rassembler les preuves comme en production ;
  - appeler le vérifieur candidat ;
  - comparer le verdict agrégé au verdict enregistré.

  Il rapporte l'accord, les rejets de fidélité ou de clé manqués, les rejets en plus, et le coût par vérification.
- Les tests n'appellent jamais le réseau (modèles simulés), comme le reste de la suite.
- Le journal `evals/results/BENCHMARK.md` suit le même format que `COST.md`.
- Mises à jour de DESIGN : §15 (commandes), nouvelle décision C-21 (protocole et règle), changelog. PRD : Q-2 si les modèles par défaut changent, changelog.

## 9. Points à valider par l'auteur

1. **Garde-fous** (§5). Les seuils de qualité sont ceux de la cible PRD v1 (fidélité et clé ≥ 95 %, difficulté ≥ 75 %), et non la non-régression stricte du tour de coût (fidélité et clé à 100 %, difficulté ≥ 85 %). Une configuration moins chère peut donc être un peu moins bonne que l'actuelle, tant qu'elle reste dans les cibles du PRD.
2. **Approche B** : environ 5 tâches de développement avant de dépenser plus de 1 $.
3. **Budget** : environ 4,70 $, plafonné à 7 $ (4,95 $ avec le contrôle du rejeu ajouté après validation).
4. **Bascule par défaut** : changer la configuration par défaut dès qu'un candidat passe la règle, sans nouvelle validation, avec le rapport à l'appui.
