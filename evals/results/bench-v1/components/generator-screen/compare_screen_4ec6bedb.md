# Paired comparison by document

- Baseline: `2026-12-07_dev_f529e94b_nojudge`
- Candidate: `2026-12-08_dev-screen_4ec6bedb_nojudge`
- Request profile: `mixed` (manifest options as they are (mixed difficulties and types)), the same on both sides.
- Document subset: `screen` (6 stratified dev documents, 68 questions: stage-1 screening only); 1 full-tier run(s) restricted to its documents. A screening comparison detects large effects only (docs/quality-bench.md, Screening subset).
- Read text: identical on both sides (`af14a8f3fef2ec5d`).

## Hard gates (candidate alone)

| Gate | Value | Limit | Result |
|---|---|---|---|
| citations_valid | 100.0% | 100% | ok |
| delivery_rate | 20.6% | 95% | **fail** |
| document_errors | 0 | 0 | ok |

## Paired differences

| Metric | Docs | Baseline | Candidate | Difference | 95% CI (t) | 95% CI (bootstrap) | Gate | Verdict |
|---|---|---|---|---|---|---|---|---|
| delivery_rate | 6 | 100.0% | 24.0% | -76.0 pt | -89.8 pt to -62.1 pt | -85.7 pt to -66.7 pt | 3.0 pt | **regression** |
| coverage | 6 | 96.2% | 86.1% | -10.1 pt | -36.9 pt to +16.6 pt | -30.6 pt to +7.1 pt | 5.0 pt | inconclusive |
| judge_key_exact | 0 | - | - | - | - to - | - to - | - | not measured |
| judge_faithfulness | 0 | - | - | - | - to - | - to - | - | not measured |
| first_pass_rejection_rate | 6 | 10.4% | 73.6% | +63.2 pt | +40.8 pt to +85.6 pt | +46.9 pt to +78.1 pt | 5.0 pt | regression (non-blocking) |
| cost_per_delivered_usd | 6 | 0.0022 $ | 0.0156 $ | +0.0134 $ | +0.0089 $ to +0.0178 $ | +0.0103 $ to +0.0164 $ | 0.0002 $ | regression (non-blocking) |
| latency_s | 6 | 39.8 s | 120.0 s | +80.2 s | +65.2 s to +95.2 s | +69.8 s to +90.3 s | 8.0 s | regression (non-blocking) |

## Conclusion

**Blocking**: delivery_rate, delivery_rate.
