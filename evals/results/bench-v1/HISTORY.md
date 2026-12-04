# Historique du benchmark bench-v1

Une ligne par run, la plus récente en bas ; généré depuis `history.jsonl` par `quiztonic bench run` (ne pas éditer à la main). « Réf. » marque les runs de référence. Comparer deux runs : `quiztonic bench compare`.

| Date | Run | Version | Niveau | Config | Commit | Livraison | Rejet 1er essai | Couverture | Clé exacte (juge) | $/question | p95 (s) | Réf. |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12-03 | `2026-12-03_full_4627ea8a_nojudge` | 1.0.0 | full | `4627ea8a` | `d615b82d` | 98.6% | 30.2% | 91.7% | - | 0.0029 | 114 | oui |
| 2026-12-03 | `2026-12-03_dev_4627ea8a_nojudge_r1` | 1.0.0 | dev | `4627ea8a` | `1127b8ba` | 98.9% | 33.8% | 88.6% | - | 0.0028 | 111 |  |
| 2026-12-03 | `2026-12-03_dev_4627ea8a_nojudge_r2` | 1.0.0 | dev | `4627ea8a` | `1127b8ba` | 95.6% | 34.7% | 88.5% | - | 0.0029 | 115 |  |
| 2026-12-04 | `2026-12-04_dev_6d19ee12_nojudge` | 1.2.0 | dev | `6d19ee12` | `679515f4`* | 100.0% | 20.8% | 92.7% | - | 0.0023 | 90 |  |
| 2026-12-04 | `2026-12-04_dev_243cce92_nojudge` | 1.2.0 | dev | `243cce92` | `fa73a891` | 100.0% | 22.0% | 92.4% | - | 0.0024 | 104 |  |
| 2026-12-04 | `2026-12-04_dev_243cce92_nojudge-2` | 1.2.0 | dev | `243cce92` | `fa73a891`* | 100.0% | 24.9% | 88.1% | - | 0.0026 | 103 |  |

\* modifications non commitées au moment du run.
