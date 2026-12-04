# Test de réponse, suite `bench-v1`

- Date : 2026-12-04
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-04_dev_243cce92_nojudge-2`
- Graine du mélange : 0
- Appels : 268
- Erreurs : 1
- Coût total : 0.039253 $
- Coût par appel : 0.000146 $
- Plafond : 0.0450 $ (non atteint)

## Options seules

Attention : un score au-dessus du hasard mêle la devinabilité des questions et la culture générale du modèle.

Exactitude globale : 78.5 % sur 181 appels. Le hasard donne 25.0 % pour une question à réponse unique à quatre options.

### Par type

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `multiple` | 50 | 32 | 64.0 % |
| `single` | 131 | 110 | 84.0 % |

### Par difficulté

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `easy` | 52 | 38 | 73.1 % |
| `hard` | 40 | 27 | 67.5 % |
| `medium` | 89 | 77 | 86.5 % |

### Réponse unique : la bonne réponse est-elle l'option la plus longue ?

Égalités comprises dans « longest ».

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `longest` | 53 | 46 | 86.8 % |
| `not_longest` | 78 | 64 | 82.1 % |

## Un seul passage

- Questions difficiles citant au moins deux passages : 37
- Dont tous les appels ont été jugés : 37
- Résolues avec au moins un passage seul : 31
- Exactitude par appel : 73.3 % (63 / 86)
