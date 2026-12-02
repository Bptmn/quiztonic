# Benchmark de modèles QuizTonic, tâche `verification`, suite `mini`

- Date : 2026-12-02
- Candidats : `evals/benchmark/2026-12-02_verification_stage7.toml` (empreinte `c212f64f`)
- Modèles de base : embeddings = `openai/text-embedding-3-small`, generation = `thinkingmachines/inkling-2-mini`, judge = `google/gemini-4-hydrogen`, verification = `openai/gpt-6-luna`
- Référence : configuration `9630741d`, embeddings = `openai/text-embedding-3-small`, generation = `anthropic/claude-haiku-5.5`, judge = `google/gemini-4-hydrogen`, verification = `openai/gpt-6-luna`, 4 passes (`2026-12-01_9630741d_nojudge_r1`, `2026-12-01_9630741d_nojudge_r2`, `2026-12-01_9630741d_nojudge_r3`, `2026-12-02_9630741d`)
- Nouvelles passes par candidat : 1, juge : oui
- Budget : 0.7036 $ dépensés sur 1.00 $

## Configurations (triées par coût moyen par question livrée)

| Configuration | Statut | Coût / question (moyenne, min - max) | Livraison | Rejet 1re passe | Tentatives / question | p95 | Fidélité | Clé | Difficulté | Distracteurs | Garde-fous | Éligible |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `openai/gpt-oss-120b` | mesuré (4 passes, dont 3 antérieures) | 0.00202 $ (0.00174 - 0.00238) | 99.3 % | 25.6 % | 1.34 | 66.5 s | 100.0 % | 100.0 % | 85.3 % | 58.8 % | échec : distractors_plausible | non |
| `référence` | mesuré (4 passes) | 0.00292 $ (0.00260 - 0.00340) | 95.8 % | 34.7 % | 1.67 | 106.2 s | 100.0 % | 97.0 % | 84.8 % | 69.7 % | échec : latency_p95_s ; sans seuil : distractors_plausible | référence |

## Décision

Aucune configuration ne respecte tous les garde-fous. La configuration actuelle `référence` est conservée.

Choix : `référence`

Objectif de coût (0.001 $ par question livrée) : non atteint.
