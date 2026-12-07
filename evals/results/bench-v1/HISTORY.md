# Historique du benchmark bench-v1

Une ligne par run, la plus récente en bas ; généré depuis `history.jsonl` par `quiztonic quality run` (ne pas éditer à la main). « Réf. » marque les runs de référence. Comparer deux runs : `quiztonic quality compare`.

| Date | Run | Version | Niveau | Profil | Config | Commit | Livraison | Rejet 1er essai | Couverture | Clé exacte (juge) | $/question | p95 (s) | Cache | Réf. |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12-03 | `2026-12-03_full_4627ea8a_nojudge` | 1.0.0 | full | mixed | `4627ea8a` | `d615b82d` | 98.6% | 30.2% | 91.7% | - | 0.0029 | 114 | - | oui |
| 2026-12-03 | `2026-12-03_dev_4627ea8a_nojudge_r1` | 1.0.0 | dev | mixed | `4627ea8a` | `1127b8ba` | 98.9% | 33.8% | 88.6% | - | 0.0028 | 111 | - |  |
| 2026-12-03 | `2026-12-03_dev_4627ea8a_nojudge_r2` | 1.0.0 | dev | mixed | `4627ea8a` | `1127b8ba` | 95.6% | 34.7% | 88.5% | - | 0.0029 | 115 | - |  |
| 2026-12-04 | `2026-12-04_dev_6d19ee12_nojudge` | 1.2.0 | dev | mixed | `6d19ee12` | `679515f4`* | 100.0% | 20.8% | 92.7% | - | 0.0023 | 90 | - |  |
| 2026-12-04 | `2026-12-04_dev_73ad1c02_nojudge` | 1.2.0 | dev | mixed | `73ad1c02` | `679515f4` | 97.3% | 36.3% | 90.9% | - | 0.0029 | 109 | - |  |
| 2026-12-04 | `2026-12-04_dev_243cce92_nojudge` | 1.2.0 | dev | mixed | `243cce92` | `fa73a891` | 100.0% | 22.0% | 92.4% | - | 0.0024 | 104 | - |  |
| 2026-12-04 | `2026-12-04_dev_243cce92_nojudge-2` | 1.2.0 | dev | mixed | `243cce92` | `fa73a891`* | 100.0% | 24.9% | 88.1% | - | 0.0026 | 103 | - |  |
| 2026-12-04 | `2026-12-04_dev_243cce92_nojudge-3` | 1.2.0 | dev | mixed | `243cce92` | `a57119e1` | 98.9% | 22.2% | 88.2% | - | 0.0025 | 116 | - |  |
| 2026-12-04 | `2026-12-04_dev_f6d0da0a_nojudge` | 1.2.0 | dev | mixed | `f6d0da0a` | `97151110` | 100.0% | 29.1% | 92.9% | - | 0.0021 | 87 | 0% |  |
| 2026-12-04 | `2026-12-04_smoke_bfed9ed6_nojudge` | 1.2.0 | smoke | mixed | `bfed9ed6` | `9dccb956`* | 96.4% | 11.7% | 96.7% | - | 0.0017 | 118 | 4% |  |
| 2026-12-04 | `2026-12-04_smoke_5a5c6f66_nojudge` | 1.2.0 | smoke | mixed | `5a5c6f66` | `9dccb956`* | 100.0% | 7.5% | 96.7% | - | 0.0013 | 36 | 16% |  |
| 2026-12-04 | `2026-12-04_dev_5a5c6f66_nojudge` | 1.2.0 | dev | mixed | `5a5c6f66` | `9dccb956`* | 98.9% | 18.8% | 90.3% | - | 0.0019 | 98 | 13% |  |
| 2026-12-04 | `2026-12-04_dev_f6d0da0a_nojudge-2` | 1.2.0 | dev | mixed | `f6d0da0a` | `8f838587` | 100.0% | 19.6% | 92.8% | - | 0.0020 | 106 | - |  |
| 2026-12-04 | `2026-12-04_dev_5a5c6f66_nojudge-2` | 1.2.0 | dev | mixed | `5a5c6f66` | `8f838587`* | 100.0% | 23.8% | 88.6% | - | 0.0020 | 112 | - |  |
| 2026-12-04 | `2026-12-04_dev_f6d0da0a_nojudge-3` | 1.2.0 | dev | mixed | `f6d0da0a` | `223b2af6` | 97.8% | 23.5% | 92.5% | - | 0.0021 | 120 | - | oui |
| 2026-12-04 | `2026-12-04_smoke-easy-single_f6d0da0a_nojudge` | 1.2.0 | smoke | easy-single | `f6d0da0a` | `63d50cde` | 100.0% | 17.5% | 82.5% | - | 0.0012 | 23 | 17% |  |
| 2026-12-04 | `2026-12-04_dev-easy-single_f6d0da0a_nojudge_r1` | 1.2.0 | dev | easy-single | `f6d0da0a` | `edbc78d7` | 100.0% | 10.8% | 89.6% | - | 0.0011 | 48 | 30% | oui |
| 2026-12-04 | `2026-12-04_dev-easy-single_f6d0da0a_nojudge_r2` | 1.2.0 | dev | easy-single | `f6d0da0a` | `edbc78d7` | 100.0% | 16.2% | 91.2% | - | 0.0010 | 44 | 0% |  |
| 2026-12-04 | `2026-12-04_smoke-easy-single_e8401df7_nojudge` | 1.2.0 | smoke | easy-single | `e8401df7` | `f1881641`* | 100.0% | 21.7% | 80.0% | - | 0.0014 | 91 | 0% |  |
| 2026-12-04 | `2026-12-04_dev-easy-single_e8401df7_nojudge` | 1.2.0 | dev | easy-single | `e8401df7` | `f1881641`* | 98.9% | 16.2% | 86.3% | - | 0.0014 | 120 | 14% |  |
| 2026-12-07 | `2026-12-07_smoke-medium-single_44748ea0_nojudge` | 1.2.0 | smoke | medium-single | `44748ea0` | `e23357f5` | 100.0% | 10.0% | 75.0% | - | 0.0019 | 79 | 0% |  |
| 2026-12-07 | `2026-12-07_dev-medium-single_44748ea0_nojudge` | 1.2.0 | dev | medium-single | `44748ea0` | `e23357f5`* | 100.0% | 18.6% | 89.3% | - | 0.0021 | 91 | 13% |  |
| 2026-12-07 | `2026-12-07_smoke-hard-single_44748ea0_nojudge` | 1.2.0 | smoke | hard-single | `44748ea0` | `3da2a20d`* | 100.0% | 14.2% | 83.3% | - | 0.0030 | 115 | 0% |  |
| 2026-12-07 | `2026-12-07_smoke-medium-single_ec54b189_nojudge` | 1.2.0 | smoke | medium-single | `ec54b189` | `2a87e106`* | 82.1% | 58.3% | 78.5% | - | 0.0046 | 119 | 0% |  |
| 2026-12-07 | `2026-12-07_smoke-medium-single_47c6db2c_nojudge` | 1.2.0 | smoke | medium-single | `47c6db2c` | `0afb4ef3`* | 100.0% | 7.5% | 86.7% | - | 0.0021 | 80 | 0% |  |
| 2026-12-07 | `2026-12-07_dev-hard-single_47c6db2c_nojudge` | 1.2.0 | dev | hard-single | `47c6db2c` | `098ed7bc` | 98.4% | 32.1% | 89.9% | - | 0.0037 | 102 | 0% |  |
| 2026-12-07 | `2026-12-07_dev_47c6db2c_nojudge` | 1.2.0 | dev | mixed | `47c6db2c` | `098ed7bc`* | 100.0% | 17.6% | 93.0% | - | 0.0023 | 97 | 25% |  |
| 2026-12-07 | `2026-12-07_smoke-hard-single_cd2a34ce_nojudge` | 1.2.0 | smoke | hard-single | `cd2a34ce` | `098ed7bc`* | 100.0% | 6.7% | 82.5% | - | 0.0028 | 59 | 0% |  |
| 2026-12-07 | `2026-12-07_smoke-hard-single_67c733bb_nojudge` | 1.2.0 | smoke | hard-single | `67c733bb` | `a841d792`* | 100.0% | 36.7% | 83.3% | - | 0.0034 | 91 | 0% |  |
| 2026-12-07 | `2026-12-07_smoke-hard-single_a1e3387f_nojudge` | 1.2.0 | smoke | hard-single | `a1e3387f` | `12e936a8`* | 100.0% | 20.8% | 79.2% | - | 0.0044 | 95 | 0% |  |
| 2026-12-07 | `2026-12-07_smoke_3349b5aa_nojudge` | 1.2.0 | smoke | mixed | `3349b5aa` | `f70bfaf4` | 100.0% | 13.3% | 86.7% | - | 0.0020 | 54 | 0% |  |
| 2026-12-07 | `2026-12-07_dev_3349b5aa_nojudge` | 1.2.0 | dev | mixed | `3349b5aa` | `0402db1f`* | 99.5% | 19.2% | 91.4% | - | 0.0021 | 107 | 16% |  |
| 2026-12-07 | `2026-12-07_dev_801e2fcf_nojudge` | 1.2.0 | dev | mixed | `801e2fcf` | `61e476f6`* | 99.5% | 18.2% | 91.7% | - | 0.0022 | 95 | - | oui |
| 2026-12-07 | `2026-12-07_dev_801e2fcf_nojudge-2` | 1.2.0 | dev | mixed | `801e2fcf` | `fd66ca00` | 100.0% | 17.3% | 89.5% | - | 0.0020 | 79 | - | oui |
| 2026-12-07 | `2026-12-07_dev_801e2fcf_nojudge-3` | 1.2.0 | dev | mixed | `801e2fcf` | `fd66ca00`* | 100.0% | 14.1% | 93.6% | - | 0.0020 | 69 | - | oui |
| 2026-12-07 | `2026-12-07_dev_801e2fcf_nojudge` | 1.2.0 | dev | mixed | `801e2fcf` | `61e476f6`* | 99.5% | 18.2% | 91.7% | - | 0.0022 | 95 | - |  |
| 2026-12-07 | `2026-12-07_smoke-hard-single_fb1649a4_nojudge` | 1.2.0 | smoke | hard-single | `fb1649a4` | `fd66ca00`* | 89.3% | 25.0% | 84.7% | - | 0.0037 | 120 | 0% |  |
| 2026-12-07 | `2026-12-07_dev-hard-single_fb1649a4_nojudge` | 1.2.0 | dev | hard-single | `fb1649a4` | `fd66ca00`* | 98.9% | 28.3% | 91.9% | - | 0.0036 | 117 | 14% |  |
| 2026-12-07 | `2026-12-07_smoke-medium-single_fb1649a4_nojudge` | 1.2.0 | smoke | medium-single | `fb1649a4` | `fd66ca00`* | 100.0% | 13.3% | 75.8% | - | 0.0022 | 70 | 0% |  |
| 2026-12-07 | `2026-12-07_dev_f529e94b_nojudge` | 1.2.0 | dev | mixed | `f529e94b` | `2bc1b033` | 100.0% | 15.6% | 94.0% | - | 0.0023 | 59 | 24% |  |

\* modifications non commitées au moment du run.

« Profil » : profil de requête du run (`--profile`). `mixed` lance les options du manifeste telles quelles ; `easy-single`, `medium-single` et `hard-single` ne demandent que des questions de ce niveau (facile, moyen, difficile), à réponse unique. Deux runs de profils différents ne se comparent pas.

« Cache » : part des appels de modèle rejoués depuis le cache des réponses (DESIGN C-30), au coût et à la durée enregistrés ; 100 % veut dire que le run copie un run déjà fait, ce n'est pas un nouvel échantillon. « - » : cache non utilisé.

« Clé exacte (juge) » : taux de questions livrées dont le juge confirme la clé, selon la définition du PRD §10.1 depuis le 2026-12-04 (avant, règle stricte : non comparable). Le juge est calibré pour la clé exacte et la fidélité des citations seulement : `evals/results/bench-v1/JUDGE_CALIBRATION.md`.
