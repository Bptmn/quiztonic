# Test de réponse, suite `bench-v1`

- Date : 2026-12-04
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-04_dev_f6d0da0a_nojudge`
- Graine du mélange : 0
- Appels : 271
- Erreurs : 0
- Coût total : 0.034688 $
- Coût par appel : 0.000128 $
- Plafond : 0.0600 $ (non atteint)

## Options seules

Attention : un score au-dessus du hasard mêle la devinabilité des questions et la culture générale du modèle.

Exactitude globale : 80.2 % sur 182 appels. Le hasard donne 25.0 % pour une question à réponse unique à quatre options.

### Par type

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `multiple` | 50 | 33 | 66.0 % |
| `single` | 132 | 113 | 85.6 % |

### Par difficulté

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `easy` | 52 | 40 | 76.9 % |
| `hard` | 41 | 29 | 70.7 % |
| `medium` | 89 | 77 | 86.5 % |

### Réponse unique : la bonne réponse est-elle l'option la plus longue ?

Égalités comprises dans « longest ».

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `longest` | 61 | 54 | 88.5 % |
| `not_longest` | 71 | 59 | 83.1 % |

## Un seul passage

- Questions difficiles citant au moins deux passages : 39
- Dont tous les appels ont été jugés : 39
- Résolues avec au moins un passage seul : 33
- Exactitude par appel : 73.0 % (65 / 89)
