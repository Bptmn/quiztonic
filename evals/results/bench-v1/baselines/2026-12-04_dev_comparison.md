| Mesure | `2026-12-04_dev_243cce92_nojudge-3` | `2026-12-04_dev_anthropic-claude-haiku-5.5_6f72181e` | `2026-12-04_dev_openai-gpt-6-luna_0b3e7c5f` | `2026-12-04_dev_google-gemini-3.8-flash_8e7a4831` |
|---|---|---|---|---|
| Système | QuizTonic | LLM seul | LLM seul | LLM seul |
| Modèle de génération | `anthropic/claude-haiku-5.5` | `anthropic/claude-haiku-5.5` | `openai/gpt-6-luna` | `google/gemini-3.8-flash` |
| Documents (en échec) | 16 (0) | 16 (0) | 16 (0) | 16 (1) |
| Questions livrées | 180/182 (99%) | 181/182 (99%) | 181/182 (99%) | 172/182 (95%) |
| Conformes au contrat (contrôles déterministes) | 180/182 (99%) | 180/182 (99%) | 174/182 (96%) | 154/182 (85%) |
| Citations retrouvées mot pour mot | 100.0 % | 99.6 % | 99.0 % | 93.8 % |
| Couverture du document | 88.2 % | 73.8 % | 83.8 % | 72.4 % |
| Énoncés inversés (« lequel n'est pas ») | 0.0 % | 0.0 % | 0.6 % | 0.0 % |
| Bonne réponse en 1re position (hasard 25 %) | 13.8 % | 39.3 % | 87.1 % | 24.4 % |
| Bonne réponse = option la plus longue | 42.3 % | 61.5 % | 53.0 % | 37.8 % |
| Répartition demandée respectée | - | 87.5 % | 100.0 % | 81.2 % |
| Coût par question livrée | 0.0025 $ | 0.0007 $ | 0.0003 $ | 0.0048 $ |
| Coût total | 0.452 $ | 0.134 $ | 0.059 $ | 0.821 $ |
| Temps moyen par quiz | 57 s | 53 s | 39 s | 71 s |
| Temps p95 par quiz | 116 s | 112 s | 58 s | 117 s |
| Devinable sans le document (options seules) | 77.8 % | 81.2 % | 84.5 % | 81.4 % |
| Clé exacte (juge calibré) | 95% (19/20, IC 76%-99%) | 100% (20/20, IC 84%-100%) | 100% (20/20, IC 84%-100%) | 95% (19/20, IC 76%-99%) |
| Fidélité des citations (juge calibré) | 100% (20/20, IC 84%-100%) | 100% (20/20, IC 84%-100%) | 100% (20/20, IC 84%-100%) | 85% (17/20, IC 64%-95%) |
| Texte lu (empreinte d'ingestion) | non épinglé | `c0b903afcfd4` | `c0b903afcfd4` | `c0b903afcfd4` |
