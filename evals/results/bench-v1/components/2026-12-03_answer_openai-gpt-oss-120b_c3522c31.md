# Test de réponse, suite `bench-v1`

- Date : 2026-12-03
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-03_dev_4627ea8a_nojudge_r2`
- Graine du mélange : 0
- Appels : 256
- Erreurs : 0
- Coût total : 0.043849 $
- Coût par appel : 0.000171 $
- Plafond : 0.0500 $ (non atteint)

## Options seules

Attention : un score au-dessus du hasard mêle la devinabilité des questions et la culture générale du modèle.

Exactitude globale : 77.6 % sur 174 appels. Le hasard donne 25.0 % pour une question à réponse unique à quatre options.

### Par type

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `multiple` | 49 | 29 | 59.2 % |
| `single` | 125 | 106 | 84.8 % |

### Par difficulté

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `easy` | 51 | 36 | 70.6 % |
| `hard` | 39 | 29 | 74.4 % |
| `medium` | 84 | 70 | 83.3 % |

### Réponse unique : la bonne réponse est-elle l'option la plus longue ?

Égalités comprises dans « longest ».

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `longest` | 52 | 42 | 80.8 % |
| `not_longest` | 73 | 64 | 87.7 % |

## Un seul passage

- Questions difficiles citant au moins deux passages : 37
- Dont tous les appels ont été jugés : 37
- Résolues avec au moins un passage seul : 30
- Exactitude par appel : 69.5 % (57 / 82)
