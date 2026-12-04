# Benchmark bench-v1 1.2.0 : niveau dev

## En bref : référence `dev` du 2026-12-04

- **Ce que c'est** : la nouvelle base de comparaison du jeu `dev` pour le code actuel, avec l'OCR des pages sans texte et le cache de prompt de la génération actif par défaut (configuration `f6d0da0a`). Les prochains changements de prompt, de modèle ou de réglage se mesurent contre ce run.
- **Elle remplace les runs faits avant l'OCR** pour les comparaisons (`4627ea8a`, `243cce92`, et le premier run `f6d0da0a`) : le texte lu de `dinum-fr-guide-ia-agents` a changé depuis (sa première page passe par l'OCR). `quality compare` refuse le premier run `f6d0da0a`, qui épingle son texte. Les runs plus anciens n'épinglent pas le leur : `compare` ne fait qu'avertir, mais le changement les sépare aussi. Il ne faut pas les comparer à ce run.
- **Le résultat** :
  - 178 questions livrées sur 182 (98 %). Les 4 qui manquent viennent de 3 documents arrêtés par le délai de 2 minutes ;
  - un peu moins d'une question sur quatre est refaite après un premier refus du vérifieur (23,5 %) ;
  - les questions couvrent 92,5 % du document en moyenne ;
  - le pire temps courant (p95) atteint 120 s par document, c'est-à-dire le délai maximal ; le temps médian est de 58 s ;
  - 0,0021 $ par question livrée, environ 0,0018 € (0,02 € pour un quiz de 10 questions).
- **Dépense réelle** : 0,37 $, environ 0,32 € (1 $ ≈ 0,86 €). Le cache des réponses était coupé : chaque appel a été payé, c'est donc un vrai nouvel échantillon, pas une copie.
- **Comparé au run du cache de prompt (PR #20) sur le même code et le même texte** (`2026-12-04_dev_f6d0da0a_nojudge-2`) : tout est « stable ». La configuration est la même des deux côtés, les écarts ne sont que le bruit d'un run à l'autre.

  | Métrique | Run de la PR #20 | Ce run | Écart | IC 95 % (t) | Verdict |
  |---|---|---|---|---|---|
  | Livraison | 100,0 % | 97,7 % | −2,3 pts | −5,4 à +0,7 pt | stable |
  | Couverture | 92,8 % | 92,5 % | −0,3 pt | −5,2 à +4,6 pts | stable |
  | Rejet au 1er essai | 19,6 % | 23,5 % | +3,9 pts | −2,4 à +10,2 pts | stable |
  | Coût par question livrée | 0,0020 $ | 0,0020 $ | +0,0001 $ | −0,0003 à +0,0004 $ | stable |
  | Latence moyenne par document | 55,6 s | 63,2 s | +7,6 s | −11,2 à +26,4 s | stable |

  (Comparaison appariée sur les 16 documents ; les valeurs sont des moyennes par document, d'où 97,7 % au lieu de 97,8 %.)
- **Pourquoi la latence touche le délai** : 8 appels de modèle ont dépassé leur délai, contre 2 dans le run de la PR #20. C'est la lenteur du fournisseur ce jour-là : le contenu et les réglages sont les mêmes.
- **Réutilisable par les rejeux** : ce run garde sa lecture de chaque document, OCR compris. Les mesures bon marché qui rejouent les questions enregistrées (vérifieur, contrôle à l'aveugle, test de réponse) peuvent donc partir de lui. Elles refusent le run de la PR #20, fait avant que les runs ne gardent leur lecture.
- **Pour comparer ensuite** : prendre ce run comme référence, et de préférence les deux runs ensemble (`--baseline …_nojudge-2.json --baseline …_nojudge-3.json`). Ce sont deux échantillons de la même configuration sur le même texte, ce qui réduit le bruit.

## Épinglage

- Manifeste : `c9233c107604dd49`, cœur `f650c78e05de4895`, SHA256SUMS `450f055f4a31a899`
- Commit : `223b2af6b29f`
- Configuration `f6d0da0a` : generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`, ocr `google/gemini-3.1-flash-lite`
- Prompts : generation 8d6bcde1eb30, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 6984f819d42d
- Graine des plans : 12 ; juge : non (désactivé par défaut, `--judge` pour l'activer)
- Début : 2026-12-04T15:36:14+00:00 ; dépense 0.373 $ pour un budget de 0.80 $
- Cache des réponses : non utilisé (`--no-cache`), chaque appel a été payé
- Ingestion : texte lu `2eb088c123fa3f4a` (16 documents) ; `compare` refuse deux runs dont le texte lu diffère

## Résultats par strate

Livraison globale : 178/182 (97.8%, IC 95 % de Wilson 94.5%-99.1%). Les intervalles par strate ignorent la corrélation entre questions d'un même document : ils sont optimistes (docs/research/BENCHMARK_STRATEGY.md §4).

| Split | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| dev | 16 | 178/182 (98%, IC 94%-99%) | 23% | 92% |

| Langue | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| en | 5 | 53/56 (95%, IC 85%-98%) | 29% | 89% |
| fr | 11 | 125/126 (99%, IC 96%-100%) | 21% | 94% |

| Contamination | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| C0 | 6 | 53/56 (95%, IC 85%-98%) | 27% | 90% |
| C1 | 1 | 8/8 (100%, IC 68%-100%) | 38% | 100% |
| C2 | 5 | 50/50 (100%, IC 93%-100%) | 14% | 98% |
| C3 | 4 | 67/68 (99%, IC 92%-100%) | 25% | 88% |

| Genre | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| course | 6 | 53/56 (95%, IC 85%-98%) | 27% | 90% |
| essay | 1 | 20/20 (100%, IC 84%-100%) | 20% | 90% |
| guide | 3 | 32/32 (100%, IC 89%-100%) | 16% | 96% |
| history_book | 1 | 20/20 (100%, IC 84%-100%) | 15% | 90% |
| lecture_notes | 2 | 18/18 (100%, IC 82%-100%) | 11% | 100% |
| popular_science | 1 | 19/20 (95%, IC 76%-99%) | 35% | 84% |
| slides | 1 | 8/8 (100%, IC 68%-100%) | 38% | 100% |
| web_page | 1 | 8/8 (100%, IC 68%-100%) | 38% | 88% |

# Évaluation QuizTonic, suite `bench-v1:dev`

> **Juge non exécuté : il est désactivé par défaut (DESIGN C-30) et `--judge` l'active. Ce rapport ne mesure ni la clé exacte ni la fidélité des citations selon le juge.**

- Date : 2026-12-04
- Configuration : `f6d0da0a`
- Modèles : blind = `deepseek/deepseek-v4-flash-0731`, embeddings = `openai/text-embedding-3-small`, generation = `anthropic/claude-haiku-5.5`, judge = `google/gemini-4-hydrogen`, ocr = `google/gemini-3.1-flash-lite`, verification = `openai/gpt-oss-120b`
- Raisonnement : generation = défaut du modèle, verification = défaut du modèle, judge = défaut du modèle, blind = low, ocr = défaut du modèle
- Prompts : difficulty_rubric = `6984f819d42d`, generation = `8d6bcde1eb30`, judge = `03b91c2fe417`, verification = `d24dc2fa7f02`
- Juge : non exécuté (désactivé par défaut, `--judge` pour l'activer)

## Synthèse

| Indicateur | Valeur |
|---|---|
| Questions livrées / demandées | 178 / 182 |
| Taux de livraison (global) | 97.8 % |
| Citations valides (moyenne) | 100.0 % |
| Couverture (moyenne) | 92.5 % |
| Taux de rejet en première passe (moyenne) | 23.5 % |
| Tentatives / régénérations / remplacements | 238 / 53 / 3 |
| Latence p50 / p95 | 58.2 s / 120.0 s |
| Coût par question livrée | 0.0021 $ |
| Coût génération / juge / total | 0.3734 $ / 0.0000 $ / 0.3734 $ |
| Cache des réponses | non utilisé : chaque appel a été payé |

## Par document

| Document | Langue | Livrées | Tentatives | Rejets 1re passe | Citations valides | Couverture | Coût | Latence | Partiel | Erreur |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-revolution-francaise | fr | 10 / 10 | 12 | 2 | 100.0 % | 90.0 % | 0.0204 $ | 43.0 s | - | - |
| mini-en-plate-tectonics | en | 10 / 10 | 14 | 3 | 100.0 % | 100.0 % | 0.0209 $ | 36.5 s | - | - |
| mini-fr-photosynthese | fr | 7 / 8 | 12 | 4 | 100.0 % | 85.7 % | 0.0145 $ | 120.0 s | deadline_exceeded | - |
| mini-en-vaccines | en | 8 / 8 | 9 | 1 | 100.0 % | 100.0 % | 0.0098 $ | 71.1 s | - | - |
| fiction-fr-archipel-kerstal | fr | 10 / 10 | 11 | 1 | 100.0 % | 90.0 % | 0.0135 $ | 25.8 s | - | - |
| fiction-en-halvren-tide-clock | en | 8 / 10 | 19 | 4 | 100.0 % | 75.0 % | 0.0299 $ | 120.0 s | deadline_exceeded | - |
| long-fr-maspero-egyptologie | fr | 20 / 20 | 24 | 4 | 100.0 % | 90.0 % | 0.0396 $ | 64.8 s | - | - |
| long-fr-thiers-revolution | fr | 20 / 20 | 23 | 3 | 100.0 % | 90.0 % | 0.0441 $ | 85.4 s | - | - |
| long-en-ball-great-astronomers | en | 19 / 20 | 32 | 7 | 100.0 % | 84.2 % | 0.0569 $ | 117.8 s | deadline_exceeded | - |
| hal-fr-magnetostatique | fr | 10 / 10 | 12 | 1 | 100.0 % | 100.0 % | 0.0212 $ | 51.8 s | - | - |
| hal-fr-pensee-economique | fr | 8 / 8 | 9 | 1 | 100.0 % | 100.0 % | 0.0132 $ | 24.4 s | - | - |
| mdn-fr-redirections | fr | 8 / 8 | 12 | 3 | 100.0 % | 87.5 % | 0.0184 $ | 43.0 s | - | - |
| zenodo-en-metadata-guide | en | 8 / 8 | 9 | 1 | 100.0 % | 87.5 % | 0.0112 $ | 31.8 s | - | - |
| halshs-fr-sociologie-recherche | fr | 8 / 8 | 11 | 3 | 100.0 % | 100.0 % | 0.0141 $ | 80.3 s | - | - |
| anssi-fr-cybersecurite-startups | fr | 12 / 12 | 16 | 3 | 100.0 % | 100.0 % | 0.0260 $ | 64.6 s | - | - |
| dinum-fr-guide-ia-agents | fr | 12 / 12 | 13 | 1 | 100.0 % | 100.0 % | 0.0195 $ | 31.3 s | - | - |

## Rejets par raison

| Raison | Total | mini-fr-revolution-francaise | mini-en-plate-tectonics | mini-fr-photosynthese | mini-en-vaccines | fiction-fr-archipel-kerstal | fiction-en-halvren-tide-clock | long-fr-maspero-egyptologie | long-fr-thiers-revolution | long-en-ball-great-astronomers | hal-fr-magnetostatique | hal-fr-pensee-economique | mdn-fr-redirections | zenodo-en-metadata-guide | halshs-fr-sociologie-recherche | anssi-fr-cybersecurite-startups | dinum-fr-guide-ia-agents |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| difficulty_matches | 26 | 0 | 2 | 2 | 0 | 0 | 4 | 2 | 2 | 6 | 2 | 0 | 1 | 1 | 1 | 3 | 0 |
| distractors_plausible | 13 | 0 | 1 | 0 | 0 | 0 | 2 | 0 | 1 | 6 | 0 | 0 | 2 | 1 | 0 | 0 | 0 |
| timeout | 8 | 0 | 0 | 3 | 1 | 0 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| key_exact | 7 | 1 | 0 | 0 | 0 | 0 | 1 | 1 | 0 | 2 | 0 | 0 | 1 | 0 | 0 | 0 | 1 |
| options_invalid | 3 | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| self_contained | 3 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 0 |
| blind_defensible | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| citation_not_found | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| duplicate | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| key_invalid | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## Rejet au premier passage par difficulté

| Difficulté | Slots initiaux | Rejetés | Taux |
|---|---|---|---|
| easy | 52 | 10 | 19.2 % |
| medium | 89 | 16 | 18.0 % |
| hard | 41 | 16 | 39.0 % |

## Rejets par motif et par difficulté

| Motif | easy | medium | hard | Total |
|---|---|---|---|---|
| blind_defensible | 1 | 0 | 0 | 1 |
| citation_not_found | 0 | 1 | 0 | 1 |
| difficulty_matches | 1 | 4 | 21 | 26 |
| distractors_plausible | 3 | 6 | 4 | 13 |
| duplicate | 0 | 0 | 1 | 1 |
| key_exact | 2 | 3 | 2 | 7 |
| key_invalid | 0 | 1 | 0 | 1 |
| options_invalid | 2 | 1 | 0 | 3 |
| self_contained | 0 | 3 | 0 | 3 |
| timeout | 3 | 4 | 1 | 8 |

## Position de la bonne réponse (réponse unique)

| Position | Questions | Part |
|---|---|---|
| A | 19 | 14.8 % |
| B | 58 | 45.3 % |
| C | 29 | 22.7 % |
| D | 22 | 17.2 % |

Bonne réponse la plus longue : 64 / 128 (50.0 %), égalités comprises.

## Juge (calibré : clé exacte, fidélité)

Juge non exécuté : désactivé par défaut (DESIGN C-30), `--judge` pour l'activer.

## Coût par tâche (génération)

| Tâche | Coût |
|---|---|
| blind | 0.0129 $ |
| embeddings | 0.0046 $ |
| generation | 0.2280 $ |
| ocr | 0.0006 $ |
| verification | 0.1272 $ |

## Tokens par tâche

| Tâche | Entrée | Sortie | Appels | Coût |
|---|---|---|---|---|
| blind | 60864 | 26665 | 33 | 0.0129 $ |
| embeddings | 228700 | 0 | 429 | 0.0046 $ |
| generation | 1116645 | 335112 | 238 | 0.2280 $ |
| ocr | 1863 | 97 | 1 | 0.0006 $ |
| verification | 532524 | 249162 | 233 | 0.1272 $ |
