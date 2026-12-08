# Paired comparison by document

- Baseline: `2026-12-07_dev_f529e94b_nojudge`
- Candidate: `2026-12-08_dev-screen_e2b09609_nojudge`
- Request profile: `mixed` (manifest options as they are (mixed difficulties and types)), the same on both sides.
- Document subset: `screen` (6 stratified dev documents, 68 questions: stage-1 screening only); 1 full-tier run(s) restricted to its documents. A screening comparison detects large effects only (docs/quality-bench.md, Screening subset).
- Read text: identical on both sides (`af14a8f3fef2ec5d`).

## Hard gates (candidate alone)

| Gate | Value | Limit | Result |
|---|---|---|---|
| citations_valid | 100.0% | 100% | ok |
| delivery_rate | 82.4% | 95% | **fail** |
| document_errors | 0 | 0 | ok |

## Paired differences

| Metric | Docs | Baseline | Candidate | Difference | 95% CI (t) | 95% CI (bootstrap) | Gate | Verdict |
|---|---|---|---|---|---|---|---|---|
| delivery_rate | 6 | 100.0% | 82.9% | -17.1 pt | -37.4 pt to +3.3 pt | -31.7 pt to -4.2 pt | 3.0 pt | inconclusive |
| coverage | 6 | 96.2% | 88.1% | -8.2 pt | -22.5 pt to +6.1 pt | -17.8 pt to +1.8 pt | 5.0 pt | inconclusive |
| judge_key_exact | 0 | - | - | - | - to - | - to - | - | not measured |
| judge_faithfulness | 0 | - | - | - | - to - | - to - | - | not measured |
| first_pass_rejection_rate | 6 | 10.4% | 42.1% | +31.7 pt | +13.1 pt to +50.3 pt | +20.0 pt to +45.8 pt | 5.0 pt | regression (non-blocking) |
| cost_per_delivered_usd | 6 | 0.0022 $ | 0.0099 $ | +0.0077 $ | +0.0055 $ to +0.0099 $ | +0.0061 $ to +0.0092 $ | 0.0002 $ | regression (non-blocking) |
| latency_s | 6 | 39.8 s | 65.6 s | +25.8 s | -4.0 s to +55.6 s | +5.5 s to +46.7 s | 8.0 s | inconclusive (non-blocking) |

## Conclusion

**Blocking**: delivery_rate.
