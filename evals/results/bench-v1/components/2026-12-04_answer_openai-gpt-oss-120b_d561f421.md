# Test de réponse, suite `bench-v1`

- Date : 2026-12-04
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-04_dev_5a5c6f66_nojudge`
- Graine du mélange : 0
- Appels : 263
- Erreurs : 0
- Coût total : 0.032373 $
- Coût par appel : 0.000123 $
- Plafond : 0.0600 $ (non atteint)

## Options seules

Attention : un score au-dessus du hasard mêle la devinabilité des questions et la culture générale du modèle.

Exactitude globale : 79.4 % sur 180 appels. Le hasard donne 25.0 % pour une question à réponse unique à quatre options.

### Par type

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `multiple` | 50 | 27 | 54.0 % |
| `single` | 130 | 116 | 89.2 % |

### Par difficulté

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `easy` | 52 | 38 | 73.1 % |
| `hard` | 39 | 30 | 76.9 % |
| `medium` | 89 | 75 | 84.3 % |

### Réponse unique : la bonne réponse est-elle l'option la plus longue ?

Égalités comprises dans « longest ».

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `longest` | 61 | 56 | 91.8 % |
| `not_longest` | 69 | 60 | 87.0 % |

## Un seul passage

- Questions difficiles citant au moins deux passages : 38
- Dont tous les appels ont été jugés : 38
- Résolues avec au moins un passage seul : 32
- Exactitude par appel : 75.9 % (63 / 83)
