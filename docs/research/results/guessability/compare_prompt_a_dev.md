# Comparaison appariée par document

- Référence : `2026-12-03_dev_4627ea8a_nojudge_r1`, `2026-12-03_dev_4627ea8a_nojudge_r2`
- Candidat : `2026-12-04_dev_73ad1c02_nojudge`

## Seuils durs (candidat seul)

| Seuil | Valeur | Limite | Résultat |
|---|---|---|---|
| citations_valid | 100.0% | 100% | ok |
| delivery_rate | 97.3% | 95% | ok |
| document_errors | 0 | 0 | ok |

## Écarts appariés

| Métrique | Docs | Référence | Candidat | Écart | IC 95 % (t) | IC 95 % (bootstrap) | Seuil | Verdict |
|---|---|---|---|---|---|---|---|---|
| delivery_rate | 16 | 97.7% | 96.7% | -1.0 pt | -6.7 pt à +4.7 pt | -6.8 pt à +3.0 pt | 3.0 pt | stable |
| coverage | 16 | 88.5% | 90.9% | +2.4 pt | -2.9 pt à +7.7 pt | -2.2 pt à +7.1 pt | 5.0 pt | stable |
| judge_key_exact | 0 | - | - | - | - à - | - à - | - | non mesuré |
| judge_faithfulness | 0 | - | - | - | - à - | - à - | - | non mesuré |
| first_pass_rejection_rate | 16 | 34.2% | 36.3% | +2.1 pt | -6.4 pt à +10.5 pt | -5.3 pt à +9.8 pt | 5.0 pt | stable (non bloquant) |
| cost_per_delivered_usd | 16 | 0.0028 $ | 0.0029 $ | +0.0001 $ | -0.0003 $ à +0.0006 $ | -0.0002 $ à +0.0006 $ | 0.0003 $ | stable (non bloquant) |
| latency_s | 16 | 77.1 s | 56.3 s | -20.8 s | -32.9 s à -8.7 s | -31.4 s à -9.8 s | 15.4 s | amélioration (non bloquant) |

## Conclusion

Aucun échec bloquant. « à confirmer » demande des runs supplémentaires (trois au plus par côté), pas une relance jusqu'au vert.
