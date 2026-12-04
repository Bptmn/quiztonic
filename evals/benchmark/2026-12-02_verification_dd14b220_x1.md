# Benchmark de modèles QuizTonic, tâche `verification`, suite `mini`

- Date : 2026-12-02
- Candidats : `evals/benchmark/2026-12-02_verification_stage5.toml` (empreinte `dd14b220`)
- Modèles de base : embeddings = `openai/text-embedding-3-small`, generation = `anthropic/claude-haiku-5.5`, judge = `google/gemini-4-hydrogen`, verification = `openai/gpt-6-luna`
- Référence : configuration `9630741d`, embeddings = `openai/text-embedding-3-small`, generation = `anthropic/claude-haiku-5.5`, judge = `google/gemini-4-hydrogen`, verification = `openai/gpt-6-luna`, 4 passes (`2026-12-01_9630741d_nojudge_r1`, `2026-12-01_9630741d_nojudge_r2`, `2026-12-01_9630741d_nojudge_r3`, `2026-12-02_9630741d`)
- Nouvelles passes par candidat : 1, juge : oui
- Budget : 0.6948 $ dépensés sur 1.00 $

## Configurations (triées par coût moyen par question livrée)

| Configuration | Statut | Coût / question (moyenne, min - max) | Livraison | Rejet 1re passe | Tentatives / question | p95 | Fidélité | Clé | Difficulté | Distracteurs | Garde-fous | Éligible |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `openai/gpt-oss-120b` | mesuré (4 passes, dont 3 antérieures) | 0.00193 $ (0.00177 - 0.00207) | 99.3 % | 27.3 % | 1.36 | 84.4 s | 100.0 % | 97.1 % | 82.4 % | 73.5 % | tous respectés | oui |
| `référence` | mesuré (4 passes) | 0.00292 $ (0.00260 - 0.00340) | 95.8 % | 34.7 % | 1.67 | 106.2 s | 100.0 % | 97.0 % | 84.8 % | 69.7 % | échec : latency_p95_s ; sans seuil : distractors_plausible | référence |

## Décision

`openai/gpt-oss-120b` est la configuration éligible la moins chère (0.0019 $ par question livrée).

Choix : `openai/gpt-oss-120b`

Objectif de coût (0.001 $ par question livrée) : non atteint.
