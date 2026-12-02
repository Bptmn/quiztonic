# Benchmark de modèles QuizTonic, tâche `generation`, suite `mini`

- Date : 2026-12-02
- Candidats : `evals/benchmark/2026-12-02_generation_stage3a.toml` (empreinte `ce82e8e4`)
- Modèles de base : embeddings = `openai/text-embedding-3-small`, generation = `anthropic/claude-haiku-5.5`, judge = `google/gemini-4-hydrogen`, verification = `openai/gpt-6-luna`
- Référence : configuration `9630741d`, embeddings = `openai/text-embedding-3-small`, generation = `anthropic/claude-haiku-5.5`, judge = `google/gemini-4-hydrogen`, verification = `openai/gpt-6-luna`, 4 passes (`2026-12-01_9630741d_nojudge_r1`, `2026-12-01_9630741d_nojudge_r2`, `2026-12-01_9630741d_nojudge_r3`, `2026-12-02_9630741d`)
- Nouvelles passes par candidat : 1, juge : non (--no-judge)
- Budget : 0.2539 $ dépensés sur 0.50 $

## Configurations (triées par coût moyen par question livrée)

| Configuration | Statut | Coût / question (moyenne, min - max) | Livraison | Rejet 1re passe | Tentatives / question | p95 | Fidélité | Clé | Difficulté | Distracteurs | Garde-fous | Éligible |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `deepseek/deepseek-v4-flash-0731@low` | mesuré (1 passes) | 0.00232 $ (0.00232 - 0.00232) | 91.7 % | 30.6 % | 1.58 | 120.1 s | non mesuré | non mesuré | non mesuré | non mesuré | échec : delivery_rate, latency_p95_s ; non mesuré : faithfulness, key_exact, difficulty_matches, distractors_plausible | non |
| `thinkingmachines/inkling-2-mini@medium` | mesuré (1 passes) | 0.00241 $ (0.00241 - 0.00241) | 100.0 % | 27.5 % | 1.36 | 80.7 s | non mesuré | non mesuré | non mesuré | non mesuré | non mesuré : faithfulness, key_exact, difficulty_matches, distractors_plausible | non évalué |
| `thinkingmachines/inkling-2-mini@low` | mesuré (1 passes) | 0.00266 $ (0.00266 - 0.00266) | 94.4 % | 41.2 % | 1.85 | 76.2 s | non mesuré | non mesuré | non mesuré | non mesuré | échec : delivery_rate ; non mesuré : faithfulness, key_exact, difficulty_matches, distractors_plausible | non |
| `référence` | mesuré (4 passes) | 0.00292 $ (0.00260 - 0.00340) | 95.8 % | 34.7 % | 1.67 | 106.2 s | 100.0 % | 97.0 % | 84.8 % | 69.7 % | échec : latency_p95_s ; sans seuil : distractors_plausible | référence |

## Décision

`thinkingmachines/inkling-2-mini@medium` est la configuration éligible la moins chère (0.0024 $ par question livrée). Décision provisoire, critères du juge non mesurés pour `thinkingmachines/inkling-2-mini@medium` : faithfulness, key_exact, difficulty_matches, distractors_plausible ; la référence est jugée.

Choix : `thinkingmachines/inkling-2-mini@medium`

Objectif de coût (0.001 $ par question livrée) : non atteint.
