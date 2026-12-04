# Comparaison appariée par document

- Référence : `2026-12-04_dev-easy-single_f6d0da0a_nojudge_r1`, `2026-12-04_dev-easy-single_f6d0da0a_nojudge_r2`
- Candidat : `2026-12-04_dev-easy-single_e8401df7_nojudge`
- Profil de requête : `easy-single` (toutes les questions faciles, à réponse unique), le même des deux côtés.
- Texte lu : identique des deux côtés (`2eb088c123fa3f4a`).

## Seuils durs (candidat seul)

| Seuil | Valeur | Limite | Résultat |
|---|---|---|---|
| citations_valid | 100.0% | 100% | ok |
| delivery_rate | 98.9% | 95% | ok |
| document_errors | 0 | 0 | ok |

## Écarts appariés

| Métrique | Docs | Référence | Candidat | Écart | IC 95 % (t) | IC 95 % (bootstrap) | Seuil | Verdict |
|---|---|---|---|---|---|---|---|---|
| delivery_rate | 16 | 100.0% | 99.1% | -0.9 pt | -2.4 pt à +0.5 pt | -2.5 pt à +0.0 pt | 3.0 pt | stable |
| coverage | 16 | 90.4% | 86.3% | -4.1 pt | -10.3 pt à +2.1 pt | -9.0 pt à +1.8 pt | 5.0 pt | stable |
| judge_key_exact | 0 | - | - | - | - à - | - à - | - | non mesuré |
| judge_faithfulness | 0 | - | - | - | - à - | - à - | - | non mesuré |
| first_pass_rejection_rate | 16 | 13.5% | 16.2% | +2.7 pt | -3.0 pt à +8.5 pt | -2.3 pt à +7.8 pt | 5.0 pt | stable (non bloquant) |
| cost_per_delivered_usd | 16 | 0.0010 $ | 0.0014 $ | +0.0004 $ | +0.0002 $ à +0.0005 $ | +0.0003 $ à +0.0005 $ | 0.0001 $ | régression (non bloquant) |
| latency_s | 16 | 23.6 s | 66.3 s | +42.7 s | +24.4 s à +61.0 s | +26.5 s à +58.8 s | 4.7 s | régression (non bloquant) |

## Conclusion

Aucun échec bloquant. « à confirmer » demande des runs supplémentaires (trois au plus par côté), pas une relance jusqu'au vert.
