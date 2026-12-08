# Paired comparison by document

- Baseline: `2026-12-07_dev_f529e94b_nojudge`
- Candidate: `2026-12-08_dev-screen_e4e249fe_nojudge`
- Request profile: `mixed` (manifest options as they are (mixed difficulties and types)), the same on both sides.
- Document subset: `screen` (6 stratified dev documents, 68 questions: stage-1 screening only); 1 full-tier run(s) restricted to its documents. A screening comparison detects large effects only (docs/quality-bench.md, Screening subset).
- Read text: identical on both sides (`af14a8f3fef2ec5d`).

## Hard gates (candidate alone)

| Gate | Value | Limit | Result |
|---|---|---|---|
| citations_valid | 100.0% | 100% | ok |
| delivery_rate | 100.0% | 95% | ok |
| document_errors | 0 | 0 | ok |

## Paired differences

| Metric | Docs | Baseline | Candidate | Difference | 95% CI (t) | 95% CI (bootstrap) | Gate | Verdict |
|---|---|---|---|---|---|---|---|---|
| delivery_rate | 6 | 100.0% | 100.0% | +0.0 pt | +0.0 pt to +0.0 pt | +0.0 pt to +0.0 pt | 3.0 pt | stable |
| coverage | 6 | 96.2% | 98.3% | +2.1 pt | -3.3 pt to +7.4 pt | +0.0 pt to +6.2 pt | 5.0 pt | stable |
| judge_key_exact | 0 | - | - | - | - to - | - to - | - | not measured |
| judge_faithfulness | 0 | - | - | - | - to - | - to - | - | not measured |
| first_pass_rejection_rate | 6 | 10.4% | 12.2% | +1.8 pt | -6.4 pt to +10.0 pt | -3.6 pt to +7.6 pt | 5.0 pt | stable (non-blocking) |
| cost_per_delivered_usd | 6 | 0.0022 $ | 0.0022 $ | +0.0000 $ | -0.0005 $ to +0.0006 $ | -0.0003 $ to +0.0004 $ | 0.0002 $ | stable (non-blocking) |
| latency_s | 6 | 39.8 s | 45.6 s | +5.8 s | -3.4 s to +14.9 s | +0.6 s to +13.1 s | 8.0 s | stable (non-blocking) |

## Conclusion

No blocking failure. "inconclusive" calls for more runs (at most three per side), not re-running until green.
