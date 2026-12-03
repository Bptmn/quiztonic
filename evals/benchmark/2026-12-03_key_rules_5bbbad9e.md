# Règles de clé : options indéterminables (recalcul hors ligne)

- Date : 2026-12-03
- Solveur à l'aveugle : `deepseek/deepseek-v4-flash-0731` (0.000445 $ par appel)

Les verdicts du vérifieur ne dépendent pas de la règle d'agrégation : chaque règle est recalculée sur les verdicts enregistrés. Pour les runs, l'historique de chaque créneau est tronqué à la première tentative acceptée par la règle ; un créneau livré plus tôt économise ses remplacements.

## Runs `mini`

- Sources : `2026-12-02_4627ea8a_nojudge_r1`, `2026-12-02_4627ea8a_nojudge_r2`, `2026-12-02_4627ea8a_nojudge_r3`
- Coût mesuré par tentative (génération + vérification) : 0.00054 $ ; embeddings : 0.0013 $

| Règle | Rejet au 1er passage | Tentatives | Livrées | dont avec une option indéterminable | Appels du solveur | Coût / question livrée |
|---|---|---|---|---|---|---|
| actuelle (stricte) | 27 / 108 (25.0 %) | 147 | 108 | 0 | 0 | 0.00075 $ |
| (a) indéterminable accepté | 17 / 108 (15.7 %) | 133 | 108 | 12 | 0 | 0.00068 $ |
| (c) selon le type | 17 / 108 (15.7 %) | 133 | 108 | 12 | 0 | 0.00068 $ |
| (b) (a) + solveur à l'aveugle | 17 / 108 (15.7 %) | 133 | 108 | 12 | 12 | 0.00073 $ |

## Runs `fiction`

- Sources : `2026-12-02_4627ea8a_nojudge_r1`, `2026-12-02_4627ea8a_nojudge_r2`, `2026-12-02_4627ea8a_nojudge_r3`
- Coût mesuré par tentative (génération + vérification) : 0.00049 $ ; embeddings : 0.0006 $

| Règle | Rejet au 1er passage | Tentatives | Livrées | dont avec une option indéterminable | Appels du solveur | Coût / question livrée |
|---|---|---|---|---|---|---|
| actuelle (stricte) | 20 / 60 (33.3 %) | 92 | 59 | 0 | 0 | 0.00078 $ |
| (a) indéterminable accepté | 13 / 60 (21.7 %) | 79 | 60 | 10 | 0 | 0.00066 $ |
| (c) selon le type | 13 / 60 (21.7 %) | 79 | 60 | 10 | 0 | 0.00066 $ |
| (b) (a) + solveur à l'aveugle | 14 / 60 (23.3 %) | 80 | 60 | 9 | 10 (1 sans verdict) | 0.00074 $ |

## Runs `long`

- Sources : `2026-12-02_4627ea8a_nojudge_r1`, `2026-12-02_4627ea8a_nojudge_r2`
- Coût mesuré par tentative (génération + vérification) : 0.00197 $ ; embeddings : 0.0041 $

| Règle | Rejet au 1er passage | Tentatives | Livrées | dont avec une option indéterminable | Appels du solveur | Coût / question livrée |
|---|---|---|---|---|---|---|
| actuelle (stricte) | 52 / 120 (43.3 %) | 191 | 110 | 0 | 0 | 0.00347 $ |
| (a) indéterminable accepté | 33 / 120 (27.5 %) | 162 | 116 | 26 | 0 | 0.00279 $ |
| (c) selon le type | 34 / 120 (28.3 %) | 166 | 116 | 23 | 0 | 0.00286 $ |
| (b) (a) + solveur à l'aveugle | 33 / 120 (27.5 %) | 162 | 116 | 26 | 26 | 0.00289 $ |

## Rejeux

### `2026-12-02_replay_long_openai-gpt-oss-120b_5c400405`

Suite `long`, preuves `top3`. Appels du solveur nécessaires : 33.

| Groupe | Jugés | actuelle (stricte) | (a) indéterminable accepté | (c) selon le type | (b) (a) + solveur à l'aveugle |
|---|---|---|---|---|---|
| `reference_accepted` | 110 | 94 | 102 | 101 | 102 |
| `reference_rejected` | 65 | 15 | 40 | 39 | 40 |

### `2026-12-02_replay_long_openai-gpt-oss-120b_top8_5c400405`

Suite `long`, preuves `top8`. Appels du solveur nécessaires : 28.

| Groupe | Jugés | actuelle (stricte) | (a) indéterminable accepté | (c) selon le type | (b) (a) + solveur à l'aveugle |
|---|---|---|---|---|---|
| `reference_accepted` | 109 | 95 | 102 | 100 | 102 |
| `reference_rejected` | 65 | 20 | 41 | 40 | 41 |

### `2026-12-02_replay_long_openai-gpt-oss-120b_full_5c400405`

Suite `long`, preuves `full`. Appels du solveur nécessaires : 15.

| Groupe | Jugés | actuelle (stricte) | (a) indéterminable accepté | (c) selon le type | (b) (a) + solveur à l'aveugle |
|---|---|---|---|---|---|
| `reference_accepted` | 108 | 100 | 104 | 101 | 104 |
| `reference_rejected` | 61 | 27 | 38 | 37 | 38 |

### `2026-12-02_replay_long_openai-gpt-oss-120b_plant-true_distractor+wrong_key+wrong_passage_s0_n30_5c400405`

Suite `long`, preuves `top3`. Appels du solveur nécessaires : 2.

| Groupe | Jugés | actuelle (stricte) | (a) indéterminable accepté | (c) selon le type | (b) (a) + solveur à l'aveugle |
|---|---|---|---|---|---|
| `true_distractor` | 30 | 1 | 1 | 1 | 1 |
| `wrong_key` | 30 | 0 | 0 | 0 | 0 |
| `wrong_passage` | 30 | 23 | 25 | 25 | 25 |

### `2026-12-02_replay_long_openai-gpt-oss-120b_full_plant-true_distractor+wrong_key+wrong_passage_s0_n30_5c400405`

Suite `long`, preuves `full`. Appels du solveur nécessaires : 0.

| Groupe | Jugés | actuelle (stricte) | (a) indéterminable accepté | (c) selon le type | (b) (a) + solveur à l'aveugle |
|---|---|---|---|---|---|
| `true_distractor` | 30 | 0 | 0 | 0 | 0 |
| `wrong_key` | 30 | 0 | 0 | 0 | 0 |
| `wrong_passage` | 29 | 29 | 29 | 29 | 29 |

### `2026-12-02_replay_openai-gpt-oss-120b_6e81b206`

Suite `mini`, preuves `top3`. Appels du solveur nécessaires : 5.

| Groupe | Jugés | actuelle (stricte) | (a) indéterminable accepté | (c) selon le type | (b) (a) + solveur à l'aveugle |
|---|---|---|---|---|---|
| `reference_accepted` | 35 | 32 | 35 | 35 | 35 |
| `reference_rejected` | 13 | 5 | 7 | 7 | 7 |

### `2026-12-02_replay_openai-gpt-oss-120b_full_6e81b206`

Suite `mini`, preuves `full`. Appels du solveur nécessaires : 1.

| Groupe | Jugés | actuelle (stricte) | (a) indéterminable accepté | (c) selon le type | (b) (a) + solveur à l'aveugle |
|---|---|---|---|---|---|
| `reference_accepted` | 36 | 35 | 35 | 35 | 35 |
| `reference_rejected` | 12 | 5 | 6 | 6 | 6 |

### `2026-12-02_replay_fiction_openai-gpt-oss-120b_6e81b206`

Suite `fiction`, preuves `top3`. Appels du solveur nécessaires : 4.

| Groupe | Jugés | actuelle (stricte) | (a) indéterminable accepté | (c) selon le type | (b) (a) + solveur à l'aveugle |
|---|---|---|---|---|---|
| `reference_accepted` | 19 | 16 | 17 | 17 | 17 |
| `reference_rejected` | 14 | 5 | 8 | 8 | 8 |

### `2026-12-02_replay_fiction_openai-gpt-oss-120b_full_6e81b206`

Suite `fiction`, preuves `full`. Appels du solveur nécessaires : 5.

| Groupe | Jugés | actuelle (stricte) | (a) indéterminable accepté | (c) selon le type | (b) (a) + solveur à l'aveugle |
|---|---|---|---|---|---|
| `reference_accepted` | 19 | 17 | 18 | 18 | 18 |
| `reference_rejected` | 14 | 2 | 6 | 6 | 6 |

### `2026-12-03_replay_fiction_openai-gpt-oss-120b_full_plant-uncited_true_distractor_ada56fef`

Suite `fiction`, preuves `full`. Appels du solveur nécessaires : 0.

| Groupe | Jugés | actuelle (stricte) | (a) indéterminable accepté | (c) selon le type | (b) (a) + solveur à l'aveugle |
|---|---|---|---|---|---|
| `uncited_true_distractor` | 12 | 0 | 0 | 0 | 0 |

### `2026-12-03_replay_fiction_openai-gpt-oss-120b_plant-true_distractor+uncited_true_distractor+wrong_key_ada56fef`

Suite `fiction`, preuves `top3`. Appels du solveur nécessaires : 0.

| Groupe | Jugés | actuelle (stricte) | (a) indéterminable accepté | (c) selon le type | (b) (a) + solveur à l'aveugle |
|---|---|---|---|---|---|
| `true_distractor` | 18 | 0 | 0 | 0 | 0 |
| `uncited_true_distractor` | 12 | 0 | 0 | 0 | 0 |
| `wrong_key` | 50 | 0 | 0 | 0 | 0 |

### `2026-12-03_replay_long_openai-gpt-oss-120b_full_plant-uncited_true_distractor_s0_n30_5c400405`

Suite `long`, preuves `full`. Appels du solveur nécessaires : 0.

| Groupe | Jugés | actuelle (stricte) | (a) indéterminable accepté | (c) selon le type | (b) (a) + solveur à l'aveugle |
|---|---|---|---|---|---|
| `uncited_true_distractor` | 26 | 0 | 0 | 0 | 0 |

### `2026-12-03_replay_long_openai-gpt-oss-120b_plant-uncited_true_distractor_s0_n30_5c400405`

Suite `long`, preuves `top3`. Appels du solveur nécessaires : 1.

| Groupe | Jugés | actuelle (stricte) | (a) indéterminable accepté | (c) selon le type | (b) (a) + solveur à l'aveugle |
|---|---|---|---|---|---|
| `uncited_true_distractor` | 26 | 0 | 1 | 1 | 0 |

### `2026-12-03_replay_openai-gpt-oss-120b_full_plant-uncited_true_distractor_s0_n60_b8d83eea`

Suite `mini`, preuves `full`. Appels du solveur nécessaires : 3.

| Groupe | Jugés | actuelle (stricte) | (a) indéterminable accepté | (c) selon le type | (b) (a) + solveur à l'aveugle |
|---|---|---|---|---|---|
| `uncited_true_distractor` | 51 | 0 | 3 | 3 | 0 |

### `2026-12-03_replay_openai-gpt-oss-120b_plant-true_distractor+uncited_true_distractor+wrong_key_ada56fef`

Suite `mini`, preuves `top3`. Appels du solveur nécessaires : 1.

| Groupe | Jugés | actuelle (stricte) | (a) indéterminable accepté | (c) selon le type | (b) (a) + solveur à l'aveugle |
|---|---|---|---|---|---|
| `true_distractor` | 21 | 0 | 0 | 0 | 0 |
| `uncited_true_distractor` | 6 | 0 | 1 | 1 | 0 |
| `wrong_key` | 50 | 0 | 0 | 0 | 0 |

### `2026-12-03_replay_openai-gpt-oss-120b_plant-uncited_true_distractor_ae17f0ae`

Suite `mini`, preuves `top3`. Appels du solveur nécessaires : 0.

| Groupe | Jugés | actuelle (stricte) | (a) indéterminable accepté | (c) selon le type | (b) (a) + solveur à l'aveugle |
|---|---|---|---|---|---|
| `uncited_true_distractor` | 45 | 1 | 1 | 1 | 1 |
