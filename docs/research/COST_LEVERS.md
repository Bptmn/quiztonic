# Leviers pour baisser le coût par question

> **État au 2026-12-04** : à jour — le cache des consignes est actif par défaut (DESIGN C-38) ; la génération groupée reste une option (`QUIZTONIC_GENERATION__BATCH_SIZE=1`) ; la définition d'une question « difficile » reste à trancher.

| | |
|---|---|
| **Date** | 2026-12-04 |
| **Base** | DESIGN 0.29 (C-38), benchmark `bench-v1` 1.2.0, niveau `dev` (16 documents, 182 questions), [QuizTonic face à un modèle seul](../../evals/results/bench-v1/PLAIN_LLM.md) |
| **Référence** | les trois runs `2026-12-04_dev_243cce92_nojudge` (`-2`, `-3`), même code hors leviers |
| **Dépense** | 1,55 $ (1,33 €) : quatre runs `dev` (dont deux de confirmation), deux runs `smoke`, deux tests « devinable » ; juge éteint |
| **Taux** | 1 $ = 0,86 € pour toutes les conversions de ce document |

## 1. En bref

**Ce qui change pour le produit.** Une question coûte maintenant **0,0018 €** au lieu de 0,0022 € (un quiz de 10 questions : 0,018 € au lieu de 0,022 €), sans perte mesurée. C'est actif par défaut, et un second run l'a confirmé. Une option déjà codée descend à **0,0016 €** par question (0,016 € le quiz), mais son gain par rapport au cache seul n'est pas confirmé : elle reste une option.

- **Où part l'argent.** La rédaction des questions (Haiku) fait les trois quarts du coût, la vérification (gpt-oss) un quart, le reste est négligeable. Un quart de la dépense part dans des questions ensuite refusées. Près de la moitié de ces refus touchent des questions « difficiles » jugées pas assez difficiles.
- **Levier 1, actif : la mise en cache des consignes.** Les consignes de rédaction, longues, étaient renvoyées à Haiku à chaque question. Elles sont maintenant identiques pour toutes les questions d'un document, et Anthropic les facture dix fois moins cher quand il les a déjà vues. Gain mesuré sur deux runs : environ −15 % sur le coût par question, sans effet visible sur la qualité.
- **Levier 2, en option : rédiger les questions deux par deux.** Le premier jet de deux questions voisines sort d'un seul appel, puis chaque question passe ses contrôles et sa vérification comme avant. Sur deux runs : environ −20 % contre l'ancien réglage, mais seulement −6 % de plus que le cache seul, un écart qui reste dans le bruit (le second run a coûté autant que le cache seul). Délai et qualité inchangés. Par groupes de 4, c'est trop lent : un quiz dépassait la limite de 120 secondes.
- **Ce qui ne vaut pas la peine.** Les contrôles de style gratuits avant la vérification n'attraperaient presque rien. Baisser l'effort du vérifieur a déjà été mesuré comme nuisible. Un premier vérifieur bon marché ou moins de régénérations rapportent peu et retirent de la qualité.
- **L'écart avec un modèle seul reste réel.** Haiku seul coûte 0,0006 € la question. Ce que paie l'écart restant, c'est surtout la vérification de chaque question par un second modèle, plus la couverture du document et l'absence d'indices (étude du modèle seul).

**À décider (Baptiste).**
1. **Activer la rédaction deux par deux par défaut ?** Après le run de confirmation, je recommande de **la laisser en option** : le gain en plus du cache (environ 0,0001 € par question) n'est pas net, et la couverture du document baisse un peu (−3 points, à la limite du bruit). Elle reste utile si le volume rend chaque dixième de centime important.
2. **Questions difficiles refusées comme trop simples (point ouvert).** Elles coûtent 11 à 13 % du total. Avant tout réglage, il faut définir ce qu'est une question « difficile » ; rien n'est changé ici.

## 2. Où part l'argent (gratuit, runs enregistrés)

Script : `docs/research/scripts/cost_breakdown.py`.


Moyenne des trois runs de référence, par question livrée (0,0025 $, soit 0,0022 €) :

| Poste | Part | Par question | Détail |
|---|---|---|---|
| Rédaction (Haiku 5.5, `generation`) | 73 % | 0,0016 € | 1,34 appel par question livrée ; ~4 800 jetons lus et ~1 800 écrits par appel ; l'écriture, raisonnement compris, fait 65 % de ce poste |
| Vérification (gpt-oss-120b) | 23 % | 0,0005 € | ~2 400 jetons lus et ~1 100 écrits par appel, presque tout en raisonnement |
| Contrôle à l'aveugle (DeepSeek) | 3 % | 0,00006 € | ~40 appels par run, seulement pour les options indéterminées |
| Embeddings | 1 % | 0,00002 € | |

- **Haiku passe par la clé Anthropic de Baptiste (BYOK).** OpenRouter facture alors peu, et Anthropic facture le reste directement (`cost.provider_billed_usd`). Les coûts ci-dessus additionnent les deux : c'est de l'argent réel.
- **Questions refusées.** Environ 24 % de la dépense va à des tentatives refusées : 0,09 à 0,12 $ par run, rédaction et vérification comprises.
- **Questions difficiles.** Il faut 1,8 tentative par question difficile livrée, contre 1,2 pour les autres. Les refus pour seule raison « pas assez difficile » sont 27 à 32 par run (25 à 30 sur des questions difficiles) et coûtent 11 à 13 % du run.
- **Régénérations.** Les troisièmes tentatives coûtent environ 4 % du run et sauvent 5 à 7 questions sur 182.

## 3. Les leviers, classés

Gain attendu par question, avant mesure, et risque sur ce qui compte : rappel des défauts plantés (98/98), taux de défauts de la référence (~2 % sur 220), devinabilité, couverture, livraison, délai.

| Levier | Gain | Risque qualité | Effort | Suite |
|---|---|---|---|---|
| (f) Cache des consignes de rédaction | 10-15 % | aucun en principe (même texte, ordre changé) | faible | **mesuré : −16 %, actif par défaut** |
| (a) Rédaction groupée, contrôles et vérification inchangés | 15-25 % | doublons dans un groupe, consignes moins suivies, délai | moyen | **mesuré : −24 % avec le cache (groupes de 2), en option** |
| Questions difficiles refusées comme trop simples, gardées en « moyennes » | 11-13 % | moins de vraies questions difficiles | faible | décision de produit, non mesuré |
| (a') Ne vérifier que les questions « à risque » | 15-20 % | casse la promesse « chaque question revérifiée » ; rappel des défauts plantés non garanti | moyen | non recommandé |
| (c) Premier vérifieur bon marché, vérifieur complet si désaccord | ≤ 10 % | rappel des défauts plantés ; la vérification ne pèse que 23 % | moyen | non recommandé maintenant |
| (d) Effort du vérifieur plus bas | 5-10 % | déjà mesuré en phase 1 (C3-C) : livraison 88 %, plus de tentatives, coût par question en hausse | nul | écarté |
| (d) 2 passages de preuve par option au lieu de 3 | ≤ 3 % | rappel des défauts, l'entrée ne pèse que ~30 % du vérifieur | faible | écarté |
| (e) Une seule régénération au lieu de deux | ~4 % | ~3 % de questions livrées en moins | nul | écarté |
| (b) Contrôles de style gratuits avant la vérification | ~0 % | faux rejets | faible | écarté (ci-dessous) |

**(b) Contrôles de style.** Des règles simples ont été passées sur toutes les questions et tentatives enregistrées des runs `dev` et `full` (script `docs/research/scripts/style_scan.py`, gratuit) :
- un énoncé qui renvoie au texte (« selon le texte », « according to the passage ») attrape 10 tentatives que le vérifieur refuse pour cette raison, mais refuserait aussi 9 questions acceptées ;
- « toutes les réponses ci-dessus » n'apparaît jamais ;
- un renvoi à une lettre d'option dans l'explication ne donne que des faux positifs.

Gain : moins d'une tentative par run, soit 0,0005 $. Aucune règle n'a été ajoutée.

**(f) Cache, comment.**
- **Support.** OpenRouter transmet le marqueur `cache_control` à Anthropic. Pour Haiku 5.5, Anthropic met en cache à partir de 512 jetons, relit à 0,1 fois le prix d'entrée et écrit à 1,25 fois (docs OpenRouter et Anthropic, 2026-12-04).
- **Ce qui a changé.** Le prompt de génération portait le type et la difficulté de la question dans ses consignes : elles changeaient d'une question à l'autre. Ces deux lignes passent en tête du message utilisateur. Les consignes, ~2 000 jetons avec le schéma de sortie, deviennent identiques pour tout un document.
- **Hors périmètre.** gpt-oss (vérification) n'est pas concerné : son prompt est sous le minimum de 1 024 jetons du cache automatique d'OpenAI.

**(a) Rédaction groupée, comment.**
- **Lancement.** Au plan, un appel part par groupe de questions voisines (prompt `generation_batch.md`, mêmes règles mot pour mot, vérifié par un test).
- **Contrôles inchangés.** Chaque question du groupe passe ensuite seule les contrôles gratuits, la vérification, le contrôle à l'aveugle et l'anti-doublon.
- **Repli.** Si l'appel échoue, ou si une question manque ou n'a pas le bon type, la question repart en appel individuel, sans perdre de tentative.
- **Inchangé.** Les régénérations et les remplacements restent un appel par question.

## 4. Mesures (payantes)

Tous les runs : niveau `dev` sauf mention, juge éteint, sans trace LangSmith. Le coût affiché est le coût produit ; le cache des réponses (C-30) a rejoué quelques appels au coût enregistré.

| Run | Config | Livrées | Coût / question | Couverture | Rejet 1er essai | Délai p50 / p95 | Appels de rédaction |
|---|---|---|---|---|---|---|---|
| Référence ×3 (`243cce92`) | avant | 182 / 182 / 180 | 0,0024-0,0026 $ | 88-92 % | 22-25 % | 49-55 s / 103-116 s | 235-247 |
| `2026-12-04_dev_f6d0da0a_nojudge` | cache | 182 | **0,0021 $** | 93 % | 29 % | 62 s / 87 s | 252 |
| `2026-12-04_dev_5a5c6f66_nojudge` | cache + groupes de 2 | 180 | **0,0019 $** | 90 % | 19 % | 47 s / 98 s | 134 |
| `2026-12-04_dev_f6d0da0a_nojudge-2` (confirmation, avec OCR) | cache | 182 | 0,0020 $ | 93 % | 20 % | - / 106 s | - |
| `2026-12-04_dev_5a5c6f66_nojudge-2` (confirmation, avec OCR) | cache + groupes de 2 | 182 | 0,0020 $ | 89 % | 24 % | - / 112 s | - |
| `2026-12-04_smoke_bfed9ed6_nojudge` (`smoke`) | cache + groupes de 4 | 27 / 28 | 0,0017 $ | 97 % | 12 % | 102 s / 118 s | 12 |
| `2026-12-04_smoke_5a5c6f66_nojudge` (`smoke`) | cache + groupes de 2 | 28 / 28 | 0,0013 $ | 97 % | 8 % | 32 s / 36 s | 16 |

**Comparaisons appariées** (`quiztonic quality compare`, intervalle à 95 %) :

| Comparaison | Coût / question | Livraison | Couverture | Rejet 1er essai | Délai |
|---|---|---|---|---|---|
| Cache contre référence (1 run contre 3) | **−0,0004 $** (−0,0006 à −0,0001) : amélioration | stable | stable (+3 pts) | +6 pts (−3 à +15) : à confirmer, non bloquant | stable |
| Cache + groupes de 2 contre référence | **−0,0005 $** (−0,0008 à −0,0003) : amélioration | stable (−1 pt) | stable | stable (−4 pts) | stable |
| Cache + groupes de 2 contre cache seul | −0,0002 $ (−0,0005 à +0,0001) : stable | stable | stable | −10 pts : amélioration | stable |

**Confirmation (2 runs par configuration, sans le guide DINUM)**. Les deux runs de confirmation ont tourné après l'arrivée de l'OCR (C-36), qui lit la page 1 du guide de la DINUM ; les autres runs l'écartaient. `compare` refuse donc de mélanger ces runs. J'ai comparé les 15 autres documents, avec des copies des runs sans ce document (`docs/research/scripts/drop_document.py`) :

| Comparaison (15 documents) | Coût / question | Livraison | Couverture | Rejet 1er essai | Délai |
|---|---|---|---|---|---|
| Cache ×2 contre référence ×3 | **−0,0004 $** (−0,0006 à −0,0001) : amélioration | stable | stable (+4 pts) | stable (+3 pts, −3 à +8) | stable |
| Cache + groupes de 2 ×2 contre référence ×3 | **−0,0005 $** (−0,0007 à −0,0004) : amélioration | stable | stable | stable (−2 pts) | stable |
| Cache + groupes de 2 ×2 contre cache ×2 | −0,0001 $ (−0,0004 à +0,0001) : stable | stable (−1 pt) | stable (−3 pts, −7 à +1) | stable (−4 pts) | stable |

Verdicts : le cache est **confirmé** (0,0024 $ → 0,0021 $ par question, −15 %), et la hausse du rejet au premier essai vue sur le premier run a disparu. La rédaction deux par deux bat nettement la référence (0,0019 $, −21 %), mais son gain sur le cache seul **n'est pas confirmé**.

**Devinabilité** (`answer-check`, gpt-oss-120b avec les seules options, graine 0, marge ±6 pts) :
- référence `-3` : 78 % ;
- cache : 80 % (`components/2026-12-04_answer_openai-gpt-oss-120b_578fe78f`) ;
- cache + groupes de 2 : 79 % (`…_d561f421`).

Aucun écart. La bonne réponse est l'option la plus longue un peu plus souvent (46-47 % contre 38-41 %), mais le test de réponse, qui le prendrait en compte, ne bouge pas : à surveiller, pas un signal.

**Où va le gain du cache.** Les entrées de rédaction coûtent 0,066 $ au lieu de 0,120 $ sans cache, à jetons égaux, soit environ la moitié des jetons lus servis depuis le cache. L'écriture baisse aussi (1 450 jetons par appel contre 1 800), sans explication sûre : bruit ou effet de l'ordre du prompt.

**Groupes de 4.** Un appel de 4 questions écrit ~4 200 jetons et dépasse souvent la limite de 60 s d'un appel. La question repart alors en appel individuel, ce qui fait doubler le délai : un document a atteint l'échéance de 120 s (9 questions sur 10). Les groupes de 2 écrivent ~2 500 jetons, restent rapides, et réduisent de moitié le nombre d'appels de rédaction.

## 5. Recommandation

1. **Cache des consignes : fait, actif par défaut** (`QUIZTONIC_GENERATION__PROMPT_CACHE=true`). −15 % confirmé sur deux runs, sans perte mesurée.
2. **Rédaction deux par deux : laisser en option** (`QUIZTONIC_GENERATION__BATCH_SIZE=2`). −21 % contre la référence, mais le gain sur le cache seul (−0,0001 $ par question) est dans le bruit après deux runs, avec une couverture un peu plus basse (−3 pts). Ne pas l'activer par défaut sans nouvelle mesure.
3. **Questions difficiles (point ouvert)** : celles jugées trop simples coûtent 11 à 13 % du total. Définir d'abord ce qu'est une question « difficile », puis seulement décider de leur traitement.
4. **Ne pas toucher à la vérification pour l'instant.** Elle pèse un quart du coût, et c'est la garantie qui distingue QuizTonic d'un modèle seul. Toute réduction doit d'abord prouver qu'elle garde le rappel des défauts plantés (98/98) par un rejeu (`replay-verifier --plant`, quelques centimes).

| Configuration | Coût / question | Quiz de 10 | Qualité |
|---|---|---|---|
| Avant | 0,0022 € | 0,022 € | référence |
| Cache (défaut actuel) | 0,0018 € | 0,018 € | inchangée |
| Cache + groupes de 2 (option) | 0,0016 € | 0,016 € | inchangée ; gain sur le cache non confirmé |
| Haiku seul, sans vérification (pour mémoire) | 0,0006 € | 0,006 € | pas de vérification, couverture et indices moins bons |

## 6. Réserves

- **Deux runs par configuration en `dev`** (trois pour la référence). Les écarts de quelques points sont dans le bruit (REFERENCE.md : ±4 pts sur la livraison, ±6 sur la couverture, ±10 sur le rejet au premier essai).
- **Texte lu.** Les runs de référence datent d'avant l'épinglage du texte lu (C-34), et `compare` le signale. Pour les trois documents en texte brut, ils ont lu un texte aux retours à la ligne légèrement différents (C-33). `make reading-bench-check` ne montre aucune différence entre l'ingestion actuelle et `ingestion.json`.
- **OCR (C-36).** Les premiers runs (`f6d0da0a`, `5a5c6f66`) ont tourné avant l'arrivée de l'OCR, comme la référence : ils lisent le même texte. Les runs de confirmation (`-2`) lisent en plus, par OCR, la page 1 du guide de la DINUM (`+ocr:…:1` dans `pins.ingestion`). Les comparaisons qui les incluent laissent donc ce document de côté (15 documents sur 16). Les deux documents du `test` touchés par l'OCR (HAL, Zenodo) ne sont pas lus ici.
- **Le cache dépend du trafic.** Il ne sert que si deux appels du même document, ou du même texte de consignes, partent à moins de cinq minutes d'écart. Les appels partis en même temps au début d'un quiz peuvent tous écrire le cache (1,25 fois le prix d'entrée de leurs consignes) sans le lire. Sur le benchmark, 4 documents tournent en parallèle et le cache reste chaud ; un quiz isolé en profite moins, et le surcoût au pire est de +0,00002 $ par appel.
- **Juge éteint.** La justesse des réponses n'est pas re-mesurée. Le cache ne change pas les réponses ; la rédaction groupée garde la vérification de chaque question. Un échantillon jugé (~0,5 $ pour 20 questions par système) le confirmerait si tu actives l'option.
- **Contrôle de la clé et défauts plantés non rejoués.** Ils ne dépendent que du vérifieur, inchangé.
