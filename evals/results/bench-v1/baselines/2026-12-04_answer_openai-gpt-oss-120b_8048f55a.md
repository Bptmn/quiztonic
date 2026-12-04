# Test de réponse, suite `bench-v1`

- Date : 2026-12-04
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-04_dev_openai-gpt-6-luna_0b3e7c5f`
- Graine du mélange : 0
- Appels : 247
- Erreurs : 0
- Coût total : 0.032627 $
- Coût par appel : 0.000132 $
- Plafond : 0.0600 $ (non atteint)

## Options seules

Attention : un score au-dessus du hasard mêle la devinabilité des questions et la culture générale du modèle.

Exactitude globale : 84.5 % sur 181 appels. Le hasard donne 25.0 % pour une question à réponse unique à quatre options.

### Par type

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `multiple` | 49 | 38 | 77.6 % |
| `single` | 132 | 115 | 87.1 % |

### Par difficulté

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `easy` | 52 | 40 | 76.9 % |
| `hard` | 40 | 38 | 95.0 % |
| `medium` | 89 | 75 | 84.3 % |

### Réponse unique : la bonne réponse est-elle l'option la plus longue ?

Égalités comprises dans « longest ».

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `longest` | 70 | 63 | 90.0 % |
| `not_longest` | 62 | 52 | 83.9 % |

## Un seul passage

- Questions difficiles citant au moins deux passages : 30
- Dont tous les appels ont été jugés : 30
- Résolues avec au moins un passage seul : 28
- Exactitude par appel : 90.9 % (60 / 66)
