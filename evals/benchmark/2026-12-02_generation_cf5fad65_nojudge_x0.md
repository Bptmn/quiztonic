# Benchmark de modèles QuizTonic, tâche `generation`, suite `mini`

- Date : 2026-12-02
- Candidats : `evals/benchmark/2026-12-02_generation_stage2.toml` (empreinte `cf5fad65`)
- Modèles de base : embeddings = `openai/text-embedding-3-small`, generation = `anthropic/claude-haiku-5.5`, judge = `google/gemini-4-hydrogen`, verification = `openai/gpt-6-luna`
- Référence : configuration `9630741d`, embeddings = `openai/text-embedding-3-small`, generation = `anthropic/claude-haiku-5.5`, judge = `google/gemini-4-hydrogen`, verification = `openai/gpt-6-luna`, 4 passes (`2026-12-01_9630741d_nojudge_r1`, `2026-12-01_9630741d_nojudge_r2`, `2026-12-01_9630741d_nojudge_r3`, `2026-12-02_9630741d`)
- Nouvelles passes par candidat : 0, juge : non (--no-judge)
- Budget : 0.0000 $ dépensés sur 0.01 $

## Configurations (triées par coût moyen par question livrée)

| Configuration | Statut | Coût / question (moyenne, min - max) | Livraison | Rejet 1re passe | Tentatives / question | p95 | Fidélité | Clé | Difficulté | Distracteurs | Garde-fous | Éligible |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `upstage/solar-mini-4-5` | mesuré (1 passes, dont 1 antérieure) | 0.00228 $ (0.00228 - 0.00228) | 66.7 % | 53.8 % | 2.88 | 108.7 s | non mesuré | non mesuré | non mesuré | non mesuré | échec : delivery_rate, latency_p95_s ; non mesuré : faithfulness, key_exact, difficulty_matches, distractors_plausible | non |
| `deepseek/deepseek-v4-flash-0731` | mesuré (1 passes, dont 1 antérieure) | 0.00235 $ (0.00235 - 0.00235) | 88.9 % | 38.8 % | 1.72 | 119.7 s | non mesuré | non mesuré | non mesuré | non mesuré | échec : delivery_rate, latency_p95_s ; non mesuré : faithfulness, key_exact, difficulty_matches, distractors_plausible | non |
| `upstage/solar-mini4` | mesuré (1 passes, dont 1 antérieure) | 0.00262 $ (0.00262 - 0.00262) | 66.7 % | 52.5 % | 3.00 | 94.6 s | non mesuré | non mesuré | non mesuré | non mesuré | échec : delivery_rate ; non mesuré : faithfulness, key_exact, difficulty_matches, distractors_plausible | non |
| `inclusionai/ling-3.0-flash` | mesuré (1 passes, dont 1 antérieure) | 0.00280 $ (0.00280 - 0.00280) | 75.0 % | 55.6 % | 2.59 | 120.0 s | non mesuré | non mesuré | non mesuré | non mesuré | échec : delivery_rate, latency_p95_s ; non mesuré : faithfulness, key_exact, difficulty_matches, distractors_plausible | non |
| `référence` | mesuré (4 passes) | 0.00292 $ (0.00260 - 0.00340) | 95.8 % | 34.7 % | 1.67 | 106.2 s | 100.0 % | 97.0 % | 84.8 % | 69.7 % | échec : latency_p95_s ; sans seuil : distractors_plausible | référence |
| `thinkingmachines/inkling-2-mini` | mesuré (1 passes, dont 1 antérieure) | 0.00297 $ (0.00297 - 0.00297) | 97.2 % | 26.9 % | 1.46 | 114.4 s | non mesuré | non mesuré | non mesuré | non mesuré | échec : latency_p95_s ; non mesuré : faithfulness, key_exact, difficulty_matches, distractors_plausible | non |
| `deepseek/deepseek-v4.1-flash-1017` | mesuré (1 passes, dont 1 antérieure) | 0.00299 $ (0.00299 - 0.00299) | 88.9 % | 34.4 % | 1.62 | 120.0 s | non mesuré | non mesuré | non mesuré | non mesuré | échec : delivery_rate, latency_p95_s ; non mesuré : faithfulness, key_exact, difficulty_matches, distractors_plausible | non |
| `mistralai/mistral-small-3.2-24b-instruct` | mesuré (1 passes, dont 1 antérieure) | 0.00312 $ (0.00312 - 0.00312) | 52.8 % | 67.5 % | 3.79 | 70.8 s | non mesuré | non mesuré | non mesuré | non mesuré | échec : delivery_rate ; non mesuré : faithfulness, key_exact, difficulty_matches, distractors_plausible | non |
| `nvidia/nemotron-3-nano-30b-a3b` | mesuré (1 passes, dont 1 antérieure) | 0.00470 $ (0.00470 - 0.00470) | 58.3 % | 60.0 % | 3.29 | 120.0 s | non mesuré | non mesuré | non mesuré | non mesuré | échec : delivery_rate, latency_p95_s ; non mesuré : faithfulness, key_exact, difficulty_matches, distractors_plausible | non |

## Décision

Aucune configuration ne respecte tous les garde-fous. La configuration actuelle `référence` est conservée.

Choix : `référence`

Objectif de coût (0.001 $ par question livrée) : non atteint.
