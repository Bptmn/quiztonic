# Test de réponse, suite `bench-v1`

- Date : 2026-12-04
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-04_dev_243cce92_nojudge-3`
- Graine du mélange : 0
- Appels : 263
- Erreurs : 0
- Coût total : 0.043243 $
- Coût par appel : 0.000164 $
- Plafond : 0.0600 $ (non atteint)

## Options seules

Attention : un score au-dessus du hasard mêle la devinabilité des questions et la culture générale du modèle.

Exactitude globale : 77.8 % sur 180 appels. Le hasard donne 25.0 % pour une question à réponse unique à quatre options.

### Par type

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `multiple` | 50 | 32 | 64.0 % |
| `single` | 130 | 108 | 83.1 % |

### Par difficulté

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `easy` | 52 | 34 | 65.4 % |
| `hard` | 39 | 30 | 76.9 % |
| `medium` | 89 | 76 | 85.4 % |

### Réponse unique : la bonne réponse est-elle l'option la plus longue ?

Égalités comprises dans « longest ».

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `longest` | 55 | 46 | 83.6 % |
| `not_longest` | 75 | 62 | 82.7 % |

## Un seul passage

- Questions difficiles citant au moins deux passages : 38
- Dont tous les appels ont été jugés : 38
- Résolues avec au moins un passage seul : 35
- Exactitude par appel : 72.3 % (60 / 83)
