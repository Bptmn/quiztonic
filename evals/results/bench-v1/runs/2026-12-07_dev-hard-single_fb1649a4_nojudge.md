# Benchmark bench-v1 1.2.0 : niveau dev, profil hard-single

## Épinglage

- Profil de requête : `hard-single` (toutes les questions difficiles, à réponse unique) ; `compare` et les rejeux refusent de mêler deux profils
- Manifeste : `c9233c107604dd49`, cœur `f650c78e05de4895`, SHA256SUMS `450f055f4a31a899`
- Commit : `fd66ca00ebce` (modifications non commitées)
- Configuration `fb1649a4` : generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`, ocr `google/gemini-3.1-flash-lite`
- Prompts : generation 7ab801fb1229, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 64212bacd2cd
- Graine des plans : 12 ; juge : non (désactivé par défaut, `--judge` pour l'activer)
- Début : 2026-12-07T18:49:39+00:00 ; dépense 0.563 $ pour un budget de 0.72 $
- Cache des réponses : 72/531 appels de modèle rejoués (14%), coût produit 0.655 $ pour 0.563 $ dépensés
- Ingestion : texte lu `2eb088c123fa3f4a` (16 documents) ; `compare` refuse deux runs dont le texte lu diffère

## Résultats par strate

Livraison globale : 180/182 (98.9%, IC 95 % de Wilson 96.1%-99.7%). Les intervalles par strate ignorent la corrélation entre questions d'un même document : ils sont optimistes (docs/research/BENCHMARK_STRATEGY.md §4).

| Split | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| dev | 16 | 180/182 (99%, IC 96%-100%) | 28% | 92% |

| Langue | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| en | 5 | 56/56 (100%, IC 94%-100%) | 30% | 93% |
| fr | 11 | 124/126 (98%, IC 94%-100%) | 27% | 91% |

| Contamination | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| C0 | 6 | 55/56 (98%, IC 91%-100%) | 21% | 84% |
| C1 | 1 | 8/8 (100%, IC 68%-100%) | 25% | 88% |
| C2 | 5 | 50/50 (100%, IC 93%-100%) | 30% | 97% |
| C3 | 4 | 67/68 (99%, IC 92%-100%) | 32% | 99% |

| Genre | Documents | Livrées | Rejet au 1er essai | Couverture |
|---|---|---|---|---|
| course | 6 | 55/56 (98%, IC 91%-100%) | 21% | 84% |
| essay | 1 | 20/20 (100%, IC 84%-100%) | 25% | 100% |
| guide | 3 | 32/32 (100%, IC 89%-100%) | 25% | 94% |
| history_book | 1 | 20/20 (100%, IC 84%-100%) | 30% | 100% |
| lecture_notes | 2 | 18/18 (100%, IC 82%-100%) | 39% | 100% |
| popular_science | 1 | 20/20 (100%, IC 84%-100%) | 35% | 95% |
| slides | 1 | 8/8 (100%, IC 68%-100%) | 25% | 88% |
| web_page | 1 | 7/8 (88%, IC 53%-98%) | 50% | 100% |

# Évaluation QuizTonic, suite `bench-v1:dev`

> **Juge non exécuté : il est désactivé par défaut (DESIGN C-30) et `--judge` l'active. Ce rapport ne mesure ni la clé exacte ni la fidélité des citations selon le juge.**

- Date : 2026-12-07
- Configuration : `fb1649a4`
- Modèles : blind = `deepseek/deepseek-v4-flash-0731`, embeddings = `openai/text-embedding-3-small`, generation = `anthropic/claude-haiku-5.5`, judge = `google/gemini-4-hydrogen`, ocr = `google/gemini-3.1-flash-lite`, verification = `openai/gpt-oss-120b`
- Raisonnement : generation = défaut du modèle, verification = défaut du modèle, judge = défaut du modèle, blind = low, ocr = défaut du modèle
- Prompts : difficulty_rubric = `64212bacd2cd`, generation = `7ab801fb1229`, judge = `03b91c2fe417`, verification = `d24dc2fa7f02`
- Juge : non exécuté (désactivé par défaut, `--judge` pour l'activer)

## Synthèse

| Indicateur | Valeur |
|---|---|
| Questions livrées / demandées | 180 / 182 |
| Taux de livraison (global) | 98.9 % |
| Citations valides (moyenne) | 100.0 % |
| Couverture (moyenne) | 91.9 % |
| Taux de rejet en première passe (moyenne) | 28.3 % |
| Tentatives / régénérations / remplacements | 251 / 67 / 2 |
| Latence p50 / p95 | 58.3 s / 116.9 s (appels rejoués à leur durée enregistrée) |
| Coût par question livrée | 0.0036 $ |
| Coût génération / juge / total (comme sans cache) | 0.6547 $ / 0.0000 $ / 0.6547 $ |
| Dépense réelle de ce run | 0.5629 $ |
| Appels de modèle rejoués depuis le cache | 72 / 531 (13.6 %) |

Cache des réponses (DESIGN C-30) : un appel rejoué reprend le coût, les tokens et la durée de l'appel enregistré. Les coûts et latences ci-dessus sont donc ceux du produit sans cache ; seule la dépense réelle baisse.

## Par document

| Document | Langue | Livrées | Tentatives | Rejets 1re passe | Citations valides | Couverture | Coût | Latence | Partiel | Erreur |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-revolution-francaise | fr | 10 / 10 | 13 | 2 | 100.0 % | 80.0 % | 0.0357 $ | 65.0 s | - | - |
| mini-en-plate-tectonics | en | 10 / 10 | 13 | 3 | 100.0 % | 90.0 % | 0.0318 $ | 47.1 s | - | - |
| mini-fr-photosynthese | fr | 8 / 8 | 11 | 2 | 100.0 % | 87.5 % | 0.0276 $ | 55.5 s | - | - |
| mini-en-vaccines | en | 8 / 8 | 9 | 1 | 100.0 % | 100.0 % | 0.0212 $ | 38.0 s | - | - |
| fiction-fr-archipel-kerstal | fr | 9 / 10 | 14 | 2 | 100.0 % | 66.7 % | 0.0323 $ | 120.0 s | deadline_exceeded | - |
| fiction-en-halvren-tide-clock | en | 10 / 10 | 12 | 2 | 100.0 % | 80.0 % | 0.0261 $ | 49.0 s | - | - |
| long-fr-maspero-egyptologie | fr | 20 / 20 | 28 | 5 | 100.0 % | 100.0 % | 0.0825 $ | 111.2 s | - | - |
| long-fr-thiers-revolution | fr | 20 / 20 | 27 | 6 | 100.0 % | 100.0 % | 0.0786 $ | 79.1 s | - | - |
| long-en-ball-great-astronomers | en | 20 / 20 | 28 | 7 | 100.0 % | 95.0 % | 0.0724 $ | 83.0 s | - | - |
| hal-fr-magnetostatique | fr | 10 / 10 | 15 | 4 | 100.0 % | 100.0 % | 0.0475 $ | 59.8 s | - | - |
| hal-fr-pensee-economique | fr | 8 / 8 | 12 | 3 | 100.0 % | 100.0 % | 0.0291 $ | 55.2 s | - | - |
| mdn-fr-redirections | fr | 7 / 8 | 16 | 4 | 100.0 % | 100.0 % | 0.0331 $ | 90.8 s | budget_exhausted | - |
| zenodo-en-metadata-guide | en | 8 / 8 | 13 | 4 | 100.0 % | 100.0 % | 0.0301 $ | 56.8 s | - | - |
| halshs-fr-sociologie-recherche | fr | 8 / 8 | 10 | 2 | 100.0 % | 87.5 % | 0.0232 $ | 40.3 s | - | - |
| anssi-fr-cybersecurite-startups | fr | 12 / 12 | 17 | 3 | 100.0 % | 100.0 % | 0.0522 $ | 115.9 s | - | - |
| dinum-fr-guide-ia-agents | fr | 12 / 12 | 13 | 1 | 100.0 % | 83.3 % | 0.0314 $ | 41.6 s | - | - |

## Rejets par raison

| Raison | Total | mini-fr-revolution-francaise | mini-en-plate-tectonics | mini-fr-photosynthese | mini-en-vaccines | fiction-fr-archipel-kerstal | fiction-en-halvren-tide-clock | long-fr-maspero-egyptologie | long-fr-thiers-revolution | long-en-ball-great-astronomers | hal-fr-magnetostatique | hal-fr-pensee-economique | mdn-fr-redirections | zenodo-en-metadata-guide | halshs-fr-sociologie-recherche | anssi-fr-cybersecurite-startups | dinum-fr-guide-ia-agents |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| difficulty_matches | 43 | 2 | 1 | 1 | 0 | 0 | 2 | 4 | 7 | 5 | 5 | 2 | 4 | 4 | 2 | 3 | 1 |
| key_exact | 8 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 3 | 0 | 0 | 2 | 1 | 0 | 0 | 0 |
| citation_not_found | 7 | 1 | 0 | 2 | 0 | 2 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| hard_one_passage | 7 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 1 | 3 | 0 | 0 | 1 | 0 |
| distractors_plausible | 6 | 0 | 1 | 0 | 1 | 1 | 0 | 1 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| blind_defensible | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| duplicate | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| timeout | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## Rejet au premier passage par difficulté

| Difficulté | Slots initiaux | Rejetés | Taux |
|---|---|---|---|
| hard | 182 | 51 | 28.0 % |

## Rejets par motif et par difficulté

| Motif | hard | Total |
|---|---|---|
| blind_defensible | 1 | 1 |
| citation_not_found | 7 | 7 |
| difficulty_matches | 43 | 43 |
| distractors_plausible | 6 | 6 |
| duplicate | 1 | 1 |
| hard_one_passage | 7 | 7 |
| key_exact | 8 | 8 |
| timeout | 1 | 1 |

## Ancrage des bonnes réponses par difficulté

Une question est ancrée quand au moins la moitié des mots porteurs de sa bonne réponse figurent dans une de ses citations ; entièrement ancrée quand tous y figurent. Une question facile devrait l'être : elle reprend une phrase citée. Une question moyenne reformule, et l'est moins (QUALITY_PHASE §2.3).

| Difficulté | Questions | Ancrées | Entièrement ancrées |
|---|---|---|---|
| hard | 180 | 79 (43.9 %) | 17 (9.4 %) |

## Indicateurs de niveau (gratuits)

Une question moyenne s'établit avec un passage (son voisin qui le chevauche compte avec lui) ; une difficile en combine au moins deux distincts. « Reformulée » : l'énoncé et la bonne réponse ne copient pas plus de 4 mots qui se suivent dans les citations, noms et nombres à part (l'une des quatre voies d'une question moyenne). Les passages ne sont comptés que pour les runs qui les enregistrent (docs/research/DIFFICULTY_LEVELS.md).

| Difficulté | Questions | Un passage | Deux passages distincts ou plus | Reformulées |
|---|---|---|---|---|
| hard | 180 | 0 (0.0 %) | 180 (100.0 %) | 112 (62.2 %) |

## Position de la bonne réponse (réponse unique)

| Position | Questions | Part |
|---|---|---|
| A | 24 | 13.3 % |
| B | 68 | 37.8 % |
| C | 45 | 25.0 % |
| D | 43 | 23.9 % |

Bonne réponse la plus longue : 86 / 180 (47.8 %), égalités comprises.

## Juge (calibré : clé exacte, fidélité)

Juge non exécuté : désactivé par défaut (DESIGN C-30), `--judge` pour l'activer.

## Coût par tâche (génération)

| Tâche | Coût |
|---|---|
| blind | 0.0180 $ |
| embeddings | 0.0049 $ |
| generation | 0.5065 $ |
| ocr | 0.0006 $ |
| verification | 0.1246 $ |

## Tokens par tâche

| Tâche | Entrée | Sortie | Appels | Coût |
|---|---|---|---|---|
| blind | 75190 | 38146 | 42 | 0.0180 $ |
| embeddings | 246772 | 0 | 435 | 0.0049 $ |
| generation | 1758634 | 805704 | 251 | 0.5065 $ |
| ocr | 1863 | 97 | 1 | 0.0006 $ |
| verification | 660759 | 294743 | 237 | 0.1246 $ |
