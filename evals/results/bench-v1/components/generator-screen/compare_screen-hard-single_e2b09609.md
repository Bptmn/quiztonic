# Paired comparison by document

- Baseline: `2026-12-08_dev-screen-hard-single_f529e94b_nojudge`
- Candidate: `2026-12-08_dev-screen-hard-single_e2b09609_nojudge`
- Request profile: `hard-single` (every question hard, single answer), the same on both sides.
- Document subset: `screen` (6 stratified dev documents, 68 questions: stage-1 screening only). A screening comparison detects large effects only (docs/quality-bench.md, Screening subset).
- Read text: identical on both sides (`af14a8f3fef2ec5d`).

## Hard gates (candidate alone)

| Gate | Value | Limit | Result |
|---|---|---|---|
| citations_valid | 100.0% | 100% | ok |
| delivery_rate | 63.2% | 95% | **fail** |
| document_errors | 0 | 0 | ok |

## Paired differences

| Metric | Docs | Baseline | Candidate | Difference | 95% CI (t) | 95% CI (bootstrap) | Gate | Verdict |
|---|---|---|---|---|---|---|---|---|
| delivery_rate | 6 | 100.0% | 61.7% | -38.3 pt | -71.3 pt to -5.3 pt | -61.7 pt to -15.8 pt | 3.0 pt | **regression** |
| coverage | 6 | 94.6% | 96.2% | +1.6 pt | -8.4 pt to +11.7 pt | -4.2 pt to +9.7 pt | 5.0 pt | stable |
| judge_key_exact | 0 | - | - | - | - to - | - to - | - | not measured |
| judge_faithfulness | 0 | - | - | - | - to - | - to - | - | not measured |
| first_pass_rejection_rate | 6 | 25.4% | 71.8% | +46.4 pt | +20.6 pt to +72.1 pt | +28.6 pt to +63.3 pt | 5.0 pt | regression (non-blocking) |
| cost_per_delivered_usd | 6 | 0.0036 $ | 0.0208 $ | +0.0172 $ | +0.0048 $ to +0.0296 $ | +0.0092 $ to +0.0265 $ | 0.0004 $ | regression (non-blocking) |
| latency_s | 6 | 66.3 s | 62.1 s | -4.2 s | -19.6 s to +11.2 s | -14.0 s to +7.1 s | 13.3 s | stable (non-blocking) |

## Conclusion

**Blocking**: delivery_rate, delivery_rate.
