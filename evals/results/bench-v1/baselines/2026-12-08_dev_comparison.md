| Measure | `2026-12-07_dev_f529e94b_nojudge` | `2026-12-08_dev_anthropic-claude-opus-5.5_f84e0b8e` | `2026-12-08_dev_anthropic-claude-haiku-5.5_10e70b36` | `2026-12-08_dev_openai-gpt-6-luna_49df5d96` | `2026-12-08_dev_google-gemini-3.8-flash_9f65d3d5` |
|---|---|---|---|---|---|
| System | QuizTonic | LLM alone | LLM alone | LLM alone | LLM alone |
| Generation model | `anthropic/claude-haiku-5.5` | `anthropic/claude-opus-5.5` | `anthropic/claude-haiku-5.5` | `openai/gpt-6-luna` | `google/gemini-3.8-flash` |
| Documents (failed) | 16 (0) | 16 (1) | 16 (3) | 16 (0) | 16 (0) |
| Delivered questions | 182/182 (100%) | 162/182 (89%) | 120/182 (66%) | 180/182 (99%) | 182/182 (100%) |
| Meeting the contract (deterministic checks) | 182/182 (100%) | 160/182 (88%) | 117/182 (64%) | 165/182 (91%) | 157/182 (86%) |
| Citations found verbatim | 100.0% | 100.0% | 99.0% | 97.5% | 94.1% |
| Document coverage | 94.0% | 85.7% | 77.1% | 79.5% | 76.0% |
| Inverted stems ("which is not") | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| Correct answer in 1st position (chance 25%) | 15.9% | 19.5% | 22.5% | 48.9% | 32.6% |
| Correct answer = longest option | 33.3% | 40.7% | 43.8% | 46.6% | 40.7% |
| Requested mix met | - | 93.8% | 75.0% | 81.2% | 87.5% |
| Cost per delivered question | 0.0023 $ | 0.0282 $ | 0.0013 $ | 0.0005 $ | 0.0060 $ |
| Total cost | 0.427 $ | 4.564 $ | 0.162 $ | 0.090 $ | 1.092 $ |
| Mean time per quiz | 43 s | 105 s | 99 s | 63 s | 110 s |
| p95 time per quiz | 59 s | 215 s | 140 s | 93 s | 181 s |
| Guessable without the document (options only) | 84.1% | 74.7% | 84.2% | 84.4% | 76.4% |
| Exact key (calibrated judge) | - | 100% (20/20, CI 84%-100%) | 95% (19/20, CI 76%-99%) | 100% (20/20, CI 84%-100%) | 95% (19/20, CI 76%-99%) |
| Citation faithfulness (calibrated judge) | - | 100% (20/20, CI 84%-100%) | 95% (19/20, CI 76%-99%) | 100% (20/20, CI 84%-100%) | 90% (18/20, CI 70%-97%) |
| Read text (ingestion fingerprint) | `2eb088c123fa` | `c0b903afcfd4` | `c0b903afcfd4` | `c0b903afcfd4` | `c0b903afcfd4` |
