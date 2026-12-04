# Test de réponse, suite `bench-v1`

- Date : 2026-12-03
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-03_bench-v1_rejected-candidates`
- Graine du mélange : 0
- Appels : 373
- Erreurs : 0
- Coût total : 0.060286 $
- Coût par appel : 0.000162 $
- Plafond : 0.0800 $ (non atteint)

## Options seules

Attention : un score au-dessus du hasard mêle la devinabilité des questions et la culture générale du modèle.

Exactitude globale : 83.9 % sur 373 appels. Le hasard donne 25.0 % pour une question à réponse unique à quatre options.

### Par type

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `multiple` | 76 | 45 | 59.2 % |
| `single` | 297 | 268 | 90.2 % |

### Par difficulté

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `easy` | 68 | 55 | 80.9 % |
| `hard` | 154 | 128 | 83.1 % |
| `medium` | 151 | 130 | 86.1 % |

### Réponse unique : la bonne réponse est-elle l'option la plus longue ?

Égalités comprises dans « longest ».

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `longest` | 146 | 138 | 94.5 % |
| `not_longest` | 151 | 130 | 86.1 % |

## Un seul passage

- Questions difficiles citant au moins deux passages : 0
- Dont tous les appels ont été jugés : 0
- Résolues avec au moins un passage seul : 0
- Exactitude par appel : n/d (0 / 0)
