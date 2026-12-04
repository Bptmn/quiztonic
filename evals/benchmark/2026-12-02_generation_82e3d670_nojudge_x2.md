# Benchmark de modèles QuizTonic, tâche `generation`, suite `mini`

- Date : 2026-12-02
- Candidats : `evals/benchmark/2026-12-02_generation_stage3b.toml` (empreinte `82e3d670`)
- Modèles de base : embeddings = `openai/text-embedding-3-small`, generation = `anthropic/claude-haiku-5.5`, judge = `google/gemini-4-hydrogen`, verification = `openai/gpt-6-luna`
- Référence : configuration `9630741d`, embeddings = `openai/text-embedding-3-small`, generation = `anthropic/claude-haiku-5.5`, judge = `google/gemini-4-hydrogen`, verification = `openai/gpt-6-luna`, 4 passes (`2026-12-01_9630741d_nojudge_r1`, `2026-12-01_9630741d_nojudge_r2`, `2026-12-01_9630741d_nojudge_r3`, `2026-12-02_9630741d`)
- Nouvelles passes par candidat : 2, juge : non (--no-judge)
- Budget : 0.2255 $ dépensés sur 0.40 $

## Configurations (triées par coût moyen par question livrée)

| Configuration | Statut | Coût / question (moyenne, min - max) | Livraison | Rejet 1re passe | Tentatives / question | p95 | Fidélité | Clé | Difficulté | Distracteurs | Garde-fous | Éligible |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `référence` | mesuré (4 passes) | 0.00292 $ (0.00260 - 0.00340) | 95.8 % | 34.7 % | 1.67 | 106.2 s | 100.0 % | 97.0 % | 84.8 % | 69.7 % | échec : latency_p95_s ; sans seuil : distractors_plausible | référence |
| `thinkingmachines/inkling-2-mini@medium` | mesuré (3 passes, dont 1 antérieure) | 0.00292 $ (0.00241 - 0.00332) | 99.1 % | 26.7 % | 1.48 | 88.6 s | non mesuré | non mesuré | non mesuré | non mesuré | non mesuré : faithfulness, key_exact, difficulty_matches, distractors_plausible | non évalué |

## Décision

Aucune configuration éligible ne coûte moins que la référence (`thinkingmachines/inkling-2-mini@medium` : 0.0029 $ contre 0.0029 $ par question). La configuration actuelle `référence` est conservée. Décision provisoire, critères du juge non mesurés pour `thinkingmachines/inkling-2-mini@medium` : faithfulness, key_exact, difficulty_matches, distractors_plausible ; la référence est jugée.

Choix : `référence`

Objectif de coût (0.001 $ par question livrée) : non atteint.
