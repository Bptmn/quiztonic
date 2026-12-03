# Benchmark bench-v1 1.0.0 : niveau full

## Épinglage

- Manifeste : `12b58f3022b5239e`, cœur `f650c78e05de4895`, SHA256SUMS `0e1463ad6ad27342`
- Commit : `d615b82d28f0`
- Configuration `4627ea8a` : generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`
- Prompts : generation 2a1524afa9e1, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 6984f819d42d
- Graine des plans : 12 ; juge : non
- Début : 2026-12-03T14:21:34+00:00 ; dépense 1.043 $ pour un budget de 1.40 $
- Raison (lecture du test) : Référence v1 : configuration par défaut (4627ea8a), avant annotation

## Résultats par strate

Livraison globale : 359/364 (98.6%, IC 95 % de Wilson 96.8%-99.4%). Les intervalles par strate ignorent la corrélation entre questions d'un même document : ils sont optimistes (docs/research/BENCHMARK_STRATEGY.md §4).

| Split | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| dev | 16 | 180/182 (99%, IC 96%-100%) | 31% | 93% |
| test | 17 | 179/182 (98%, IC 95%-99%) | 34% | 91% |

| Langue | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| en | 8 | 89/92 (97%, IC 91%-99%) | 33% | 88% |
| fr | 25 | 270/272 (99%, IC 97%-100%) | 33% | 93% |

| Contamination | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| C0 | 7 | 65/66 (98%, IC 92%-100%) | 20% | 87% |
| C1 | 8 | 79/80 (99%, IC 93%-100%) | 35% | 91% |
| C2 | 11 | 108/108 (100%, IC 97%-100%) | 31% | 95% |
| C3 | 7 | 107/110 (97%, IC 92%-99%) | 41% | 93% |

| Genre | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| article | 3 | 28/28 (100%, IC 88%-100%) | 21% | 97% |
| course | 7 | 65/66 (98%, IC 92%-100%) | 20% | 87% |
| essay | 1 | 19/20 (95%, IC 76%-99%) | 40% | 89% |
| guide | 3 | 32/32 (100%, IC 89%-100%) | 34% | 97% |
| history_book | 1 | 20/20 (100%, IC 84%-100%) | 35% | 95% |
| lecture_notes | 7 | 76/76 (100%, IC 95%-100%) | 36% | 95% |
| official | 3 | 27/28 (96%, IC 82%-99%) | 39% | 93% |
| popular_science | 1 | 20/20 (100%, IC 84%-100%) | 50% | 80% |
| report | 1 | 18/20 (90%, IC 70%-97%) | 45% | 83% |
| slides | 3 | 22/22 (100%, IC 85%-100%) | 18% | 90% |
| thesis | 2 | 24/24 (100%, IC 86%-100%) | 46% | 88% |
| web_page | 1 | 8/8 (100%, IC 68%-100%) | 25% | 100% |

# Évaluation QuizTonic, suite `bench-v1:full`

> **Juge non calibré : aucun jeu d'étiquettes humaines ne l'a encore validé, ses taux sont indicatifs et ne constituent pas un critère de sortie.**

- Date : 2026-12-03
- Configuration : `4627ea8a`
- Modèles : embeddings = `openai/text-embedding-3-small`, generation = `anthropic/claude-haiku-5.5`, judge = `google/gemini-4-hydrogen`, verification = `openai/gpt-oss-120b`
- Raisonnement : generation = défaut du modèle, verification = défaut du modèle, judge = défaut du modèle
- Prompts : difficulty_rubric = `6984f819d42d`, generation = `2a1524afa9e1`, judge = `03b91c2fe417`, verification = `d24dc2fa7f02`
- Juge calibré : non

## Synthèse

| Indicateur | Valeur |
|---|---|
| Questions livrées / demandées | 359 / 364 |
| Taux de livraison (global) | 98.6 % |
| Citations valides (moyenne) | 100.0 % |
| Couverture (moyenne) | 91.7 % |
| Taux de rejet en première passe (moyenne) | 30.2 % |
| Tentatives / régénérations / remplacements | 544 / 166 / 14 |
| Latence p50 / p95 | 57.7 s / 114.4 s |
| Coût par question livrée | 0.0029 $ |
| Coût génération / juge / total | 1.0434 $ / 0.0000 $ / 1.0434 $ |

## Par document

| Document | Langue | Livrées | Tentatives | Rejets 1re passe | Citations valides | Couverture | Coût | Latence | Partiel | Erreur |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-revolution-francaise | fr | 10 / 10 | 16 | 3 | 100.0 % | 90.0 % | 0.0313 $ | 95.3 s | - | - |
| mini-en-plate-tectonics | en | 10 / 10 | 13 | 3 | 100.0 % | 70.0 % | 0.0191 $ | 41.7 s | - | - |
| mini-fr-photosynthese | fr | 8 / 8 | 11 | 1 | 100.0 % | 100.0 % | 0.0206 $ | 64.8 s | - | - |
| mini-en-vaccines | en | 8 / 8 | 10 | 2 | 100.0 % | 100.0 % | 0.0150 $ | 28.5 s | - | - |
| fiction-fr-archipel-kerstal | fr | 10 / 10 | 10 | 0 | 100.0 % | 90.0 % | 0.0167 $ | 37.7 s | - | - |
| fiction-en-halvren-tide-clock | en | 9 / 10 | 14 | 1 | 100.0 % | 88.9 % | 0.0269 $ | 120.0 s | deadline_exceeded | - |
| long-fr-maspero-egyptologie | fr | 19 / 20 | 33 | 8 | 100.0 % | 89.5 % | 0.0621 $ | 117.2 s | deadline_exceeded | - |
| long-fr-thiers-revolution | fr | 20 / 20 | 31 | 7 | 100.0 % | 95.0 % | 0.0641 $ | 82.4 s | - | - |
| long-en-ball-great-astronomers | en | 20 / 20 | 36 | 10 | 100.0 % | 80.0 % | 0.0719 $ | 111.2 s | - | - |
| hal-fr-magnetostatique | fr | 10 / 10 | 13 | 2 | 100.0 % | 90.0 % | 0.0266 $ | 40.2 s | - | - |
| hal-fr-pensee-economique | fr | 8 / 8 | 15 | 4 | 100.0 % | 100.0 % | 0.0296 $ | 103.1 s | - | - |
| mdn-fr-redirections | fr | 8 / 8 | 12 | 2 | 100.0 % | 100.0 % | 0.0208 $ | 71.5 s | - | - |
| zenodo-en-metadata-guide | en | 8 / 8 | 12 | 2 | 100.0 % | 100.0 % | 0.0196 $ | 46.8 s | - | - |
| halshs-fr-sociologie-recherche | fr | 8 / 8 | 12 | 3 | 100.0 % | 100.0 % | 0.0190 $ | 36.6 s | - | - |
| anssi-fr-cybersecurite-startups | fr | 12 / 12 | 17 | 4 | 100.0 % | 100.0 % | 0.0309 $ | 51.9 s | - | - |
| dinum-fr-guide-ia-agents | fr | 12 / 12 | 18 | 5 | 100.0 % | 91.7 % | 0.0326 $ | 35.1 s | - | - |
| fiction-fr-glaciers-valdessie | fr | 10 / 10 | 17 | 3 | 100.0 % | 70.0 % | 0.0290 $ | 88.1 s | - | - |
| hal-fr-droit-notarial | fr | 12 / 12 | 20 | 7 | 100.0 % | 100.0 % | 0.0393 $ | 94.7 s | - | - |
| dumas-fr-grossesse-troubles | fr | 12 / 12 | 22 | 6 | 100.0 % | 91.7 % | 0.0473 $ | 79.4 s | - | - |
| hal-fr-cinetique-chimique | fr | 12 / 12 | 16 | 3 | 100.0 % | 91.7 % | 0.0320 $ | 38.2 s | - | - |
| hal-fr-financement-organisations | fr | 12 / 12 | 22 | 6 | 100.0 % | 91.7 % | 0.0395 $ | 57.2 s | - | - |
| halshs-fr-belle-epoque | fr | 10 / 10 | 13 | 3 | 100.0 % | 100.0 % | 0.0250 $ | 66.4 s | - | - |
| hal-fr-graphes-connaissances | fr | 8 / 8 | 8 | 0 | 100.0 % | 87.5 % | 0.0142 $ | 19.3 s | - | - |
| hal-fr-optimisation | fr | 12 / 12 | 16 | 2 | 100.0 % | 91.7 % | 0.0390 $ | 68.0 s | - | - |
| dumas-fr-lambert-memoire | fr | 12 / 12 | 20 | 5 | 100.0 % | 83.3 % | 0.0407 $ | 57.7 s | - | - |
| hal-fr-taln-amr | fr | 10 / 10 | 13 | 3 | 100.0 % | 90.0 % | 0.0268 $ | 76.5 s | - | - |
| datagouv-fr-si-vaccin | fr | 6 / 6 | 7 | 1 | 100.0 % | 100.0 % | 0.0112 $ | 23.6 s | - | - |
| datagouv-fr-programme-maternelle | fr | 12 / 12 | 22 | 7 | 100.0 % | 100.0 % | 0.0444 $ | 51.4 s | - | - |
| zenodo-en-model-cards | en | 6 / 6 | 7 | 1 | 100.0 % | 83.3 % | 0.0101 $ | 27.4 s | - | - |
| acl-en-bert | en | 10 / 10 | 12 | 2 | 100.0 % | 100.0 % | 0.0204 $ | 21.8 s | - | - |
| nist-en-sp1270 | en | 18 / 20 | 32 | 9 | 100.0 % | 83.3 % | 0.0682 $ | 109.7 s | deadline_exceeded | - |
| ec-fr-etat-union-2026 | fr | 9 / 10 | 15 | 3 | 100.0 % | 77.8 % | 0.0318 $ | 112.5 s | deadline_exceeded | - |
| insee-fr-micro-entrepreneurs | fr | 8 / 8 | 9 | 1 | 100.0 % | 100.0 % | 0.0177 $ | 38.2 s | - | - |

## Rejets par raison

| Raison | Total | mini-fr-revolution-francaise | mini-en-plate-tectonics | mini-fr-photosynthese | mini-en-vaccines | fiction-fr-archipel-kerstal | fiction-en-halvren-tide-clock | long-fr-maspero-egyptologie | long-fr-thiers-revolution | long-en-ball-great-astronomers | hal-fr-magnetostatique | hal-fr-pensee-economique | mdn-fr-redirections | zenodo-en-metadata-guide | halshs-fr-sociologie-recherche | anssi-fr-cybersecurite-startups | dinum-fr-guide-ia-agents | fiction-fr-glaciers-valdessie | hal-fr-droit-notarial | dumas-fr-grossesse-troubles | hal-fr-cinetique-chimique | hal-fr-financement-organisations | halshs-fr-belle-epoque | hal-fr-graphes-connaissances | hal-fr-optimisation | dumas-fr-lambert-memoire | hal-fr-taln-amr | datagouv-fr-si-vaccin | datagouv-fr-programme-maternelle | zenodo-en-model-cards | acl-en-bert | nist-en-sp1270 | ec-fr-etat-union-2026 | insee-fr-micro-entrepreneurs |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| key_exact | 106 | 4 | 2 | 0 | 2 | 0 | 3 | 9 | 10 | 12 | 1 | 2 | 1 | 2 | 1 | 4 | 4 | 2 | 2 | 7 | 1 | 5 | 2 | 0 | 3 | 4 | 1 | 1 | 6 | 0 | 1 | 10 | 4 | 0 |
| difficulty_matches | 52 | 5 | 1 | 3 | 0 | 0 | 2 | 4 | 0 | 3 | 1 | 5 | 2 | 1 | 2 | 1 | 0 | 2 | 0 | 4 | 0 | 2 | 1 | 0 | 0 | 2 | 1 | 0 | 2 | 1 | 0 | 3 | 3 | 1 |
| distractors_plausible | 30 | 2 | 0 | 0 | 1 | 0 | 0 | 1 | 3 | 5 | 0 | 0 | 0 | 0 | 0 | 1 | 3 | 1 | 0 | 2 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 3 | 0 | 0 | 3 | 4 | 0 |
| citation_not_found | 24 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 1 | 1 | 0 | 1 | 1 | 1 | 0 | 1 | 2 | 4 | 0 | 3 | 2 | 0 | 0 | 0 | 1 | 0 | 0 | 2 | 0 | 1 | 1 | 0 | 0 |
| key_invalid | 6 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 1 | 0 | 1 | 0 | 0 | 1 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| self_contained | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| timeout | 4 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |

## Rejet au premier passage par difficulté

| Difficulté | Slots initiaux | Rejetés | Taux |
|---|---|---|---|
| easy | 109 | 26 | 23.9 % |
| medium | 180 | 57 | 31.7 % |
| hard | 75 | 36 | 48.0 % |

## Rejets par motif et par difficulté

| Motif | easy | medium | hard | Total |
|---|---|---|---|---|
| citation_not_found | 4 | 14 | 6 | 24 |
| difficulty_matches | 0 | 2 | 50 | 52 |
| distractors_plausible | 14 | 10 | 6 | 30 |
| key_exact | 31 | 54 | 21 | 106 |
| key_invalid | 0 | 6 | 0 | 6 |
| self_contained | 0 | 4 | 0 | 4 |
| timeout | 2 | 0 | 2 | 4 |

## Position de la bonne réponse (réponse unique)

| Position | Questions | Part |
|---|---|---|
| A | 44 | 17.4 % |
| B | 89 | 35.2 % |
| C | 55 | 21.7 % |
| D | 65 | 25.7 % |

Bonne réponse la plus longue : 109 / 253 (43.1 %), égalités comprises.

## Juge (non calibré)

Juge non exécuté (--no-judge).

## Coût par tâche (génération)

| Tâche | Coût |
|---|---|
| embeddings | 0.0133 $ |
| generation | 0.7347 $ |
| verification | 0.2954 $ |

## Tokens par tâche

| Tâche | Entrée | Sortie | Appels | Coût |
|---|---|---|---|---|
| embeddings | 662771 | 0 | 909 | 0.0133 $ |
| generation | 2771139 | 915266 | 544 | 0.7347 $ |
| verification | 1217192 | 568731 | 510 | 0.2954 $ |
