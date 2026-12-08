| Measure | `2026-12-07_dev_f529e94b_nojudge` | `2026-12-08_dev_anthropic-claude-opus-5.5_f89f29fa` | `2026-12-04_dev_anthropic-claude-haiku-5.5_6f72181e` | `2026-12-04_dev_openai-gpt-6-luna_0b3e7c5f` | `2026-12-04_dev_google-gemini-3.8-flash_8e7a4831` |
|---|---|---|---|---|---|
| System | QuizTonic | LLM alone | LLM alone | LLM alone | LLM alone |
| Generation model | `anthropic/claude-haiku-5.5` | `anthropic/claude-opus-5.5` | `anthropic/claude-haiku-5.5` | `openai/gpt-6-luna` | `google/gemini-3.8-flash` |
| Documents (failed) | 16 (0) | 16 (0) | 16 (0) | 16 (0) | 16 (1) |
| Delivered questions | 182/182 (100%) | 182/182 (100%) | 181/182 (99%) | 181/182 (99%) | 172/182 (95%) |
| Meeting the contract (deterministic checks) | 182/182 (100%) | 176/182 (97%) | 180/182 (99%) | 174/182 (96%) | 154/182 (85%) |
| Citations found verbatim | 100.0% | 100.0% | 99.6% | 99.0% | 93.8% |
| Document coverage | 94.0% | 85.7% | 73.8% | 83.8% | 72.4% |
| Inverted stems ("which is not") | 0.0% | 0.0% | 0.0% | 0.6% | 0.0% |
| Correct answer in 1st position (chance 25%) | 15.9% | 18.9% | 39.3% | 87.1% | 24.4% |
| Correct answer = longest option | 33.3% | 49.2% | 61.5% | 53.0% | 37.8% |
| Requested mix met | - | 100.0% | 87.5% | 100.0% | 81.2% |
| Cost per delivered question | 0.0023 $ | 0.0191 $ | 0.0007 $ | 0.0003 $ | 0.0048 $ |
| Total cost | 0.427 $ | 3.474 $ | 0.134 $ | 0.059 $ | 0.821 $ |
| Mean time per quiz | 43 s | 61 s | 53 s | 39 s | 71 s |
| p95 time per quiz | 59 s | 124 s | 112 s | 58 s | 117 s |
| Guessable without the document (options only) | 84.1% | 78.0% | 81.2% | 84.5% | 81.4% |
| Exact key (calibrated judge) | - | 95% (19/20, CI 76%-99%) | 100% (20/20, CI 84%-100%) | 100% (20/20, CI 84%-100%) | 95% (19/20, CI 76%-99%) |
| Citation faithfulness (calibrated judge) | - | 100% (20/20, CI 84%-100%) | 100% (20/20, CI 84%-100%) | 100% (20/20, CI 84%-100%) | 85% (17/20, CI 64%-95%) |
| Read text (ingestion fingerprint) | `2eb088c123fa` | `c0b903afcfd4` | `c0b903afcfd4` | `c0b903afcfd4` | `c0b903afcfd4` |
