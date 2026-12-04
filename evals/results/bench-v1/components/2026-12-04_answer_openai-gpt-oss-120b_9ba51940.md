# Test de réponse, suite `bench-v1`

- Date : 2026-12-04
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-04_dev_6d19ee12_nojudge`
- Graine du mélange : 0
- Appels : 271
- Erreurs : 0
- Coût total : 0.035754 $
- Coût par appel : 0.000132 $
- Plafond : 0.0500 $ (non atteint)

## Options seules

Attention : un score au-dessus du hasard mêle la devinabilité des questions et la culture générale du modèle.

Exactitude globale : 80.2 % sur 182 appels. Le hasard donne 25.0 % pour une question à réponse unique à quatre options.

### Par type

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `multiple` | 50 | 31 | 62.0 % |
| `single` | 132 | 115 | 87.1 % |

### Par difficulté

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `easy` | 52 | 38 | 73.1 % |
| `hard` | 41 | 29 | 70.7 % |
| `medium` | 89 | 79 | 88.8 % |

### Réponse unique : la bonne réponse est-elle l'option la plus longue ?

Égalités comprises dans « longest ».

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `longest` | 64 | 54 | 84.4 % |
| `not_longest` | 68 | 61 | 89.7 % |

## Un seul passage

- Questions difficiles citant au moins deux passages : 40
- Dont tous les appels ont été jugés : 40
- Résolues avec au moins un passage seul : 33
- Exactitude par appel : 70.8 % (63 / 89)
